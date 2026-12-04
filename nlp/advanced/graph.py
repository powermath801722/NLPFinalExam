"""Entity co-occurrence graph (ADR-0005, ``schemas/graph.schema.json``).

Pure Python, no extra dependencies. Nodes are canonical EntityRuler ids; an edge means two
entities are *mentioned in the same abstract* in at least ``MIN_SUPPORT`` records. It is
never evidence that one affects the other.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

MIN_SUPPORT = 5
EGO_TOP_N = 15
EGO_MAX_NEIGHBOURS = 20
CAPTION = "co-occurrence in abstracts, not causation"
EDGE_TYPE = "co_occurs_in_abstract"
CUSTOM_LABELS = frozenset({"AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME",
                           "POPULATION", "POLICY_FRAMEWORK", "DATASET"})
KINDS_PATH = Path(__file__).resolve().parents[1] / "patterns" / "entity_kinds.json"


def npmi(k: int, n_a: int, n_b: int, n_docs: int) -> float | None:
    """Normalised PMI (Bouma 2009) from document counts; ``None`` if undefined.

    ``k`` docs contain both, ``n_a``/``n_b`` contain each, ``n_docs`` is the total.
    Result is in [-1, 1]; 1.0 when the two always occur together.
    """
    if k <= 0 or n_docs <= 0:
        return None
    p_ab = k / n_docs
    if p_ab >= 1.0:
        return 1.0
    pmi = math.log(p_ab / ((n_a / n_docs) * (n_b / n_docs)))
    return max(-1.0, min(1.0, pmi / -math.log(p_ab)))


def _load_kinds(path: Path = KINDS_PATH) -> dict[str, dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build_graph(per_record_spacy: Sequence[Mapping[str, Any]],
                records: Sequence[Mapping[str, Any]],
                *, kinds: Mapping[str, Mapping[str, Any]] | None = None,
                min_support: int = MIN_SUPPORT) -> dict[str, Any]:
    """Build the ``data`` payload of ``graph.schema.json``.

    Args:
        per_record_spacy: outputs of ``nlp.spacy_layer.process_records`` (needs ``record_id``,
            ``ents`` and, optionally, ``text_source``).
        records: snapshot records (``record_id``); every spaCy output must belong to one of
            them when ``records`` is non-empty.
        kinds: id -> {label, display, generic}; defaults to ``entity_kinds.json``.
        min_support: minimum records per edge (>= 5 per ADR-0005).

    Choices: nodes are ruler entities only (``source == "ruler"``, one of the 7 custom labels),
    so PERSON and NER ORG never appear. Ids flagged ``generic`` are excluded entirely (they
    co-occur with everything). Each pair counts once per abstract. Nodes without an edge are
    dropped. ``n_docs`` counts records with an abstract (the NPMI denominator).
    """
    if min_support < MIN_SUPPORT:
        raise ValueError(f"min_support must be >= {MIN_SUPPORT} (ADR-0005)")
    kinds = kinds if kinds is not None else _load_kinds()
    known = {r["record_id"] for r in records} if records else None

    n_docs = 0
    node_docs: dict[str, set[str]] = defaultdict(set)
    pair_docs: dict[tuple[str, str], set[str]] = defaultdict(set)
    for out in per_record_spacy:
        rid = out["record_id"]
        if known is not None and rid not in known:
            raise ValueError(f"spaCy output for unknown record_id {rid!r}")
        if out.get("text_source", "abstract") is None:
            continue
        n_docs += 1
        ids = set()
        for e in out.get("ents", []):
            cid = e.get("id")
            if not cid or e.get("source") != "ruler" or e.get("label") not in CUSTOM_LABELS:
                continue
            info = kinds.get(cid)
            if info is None or info.get("generic") or info.get("label") != e["label"]:
                continue
            ids.add(cid)
        for cid in ids:
            node_docs[cid].add(rid)
        for a, b in combinations(sorted(ids), 2):
            pair_docs[(a, b)].add(rid)

    edges = []
    for (a, b), recs in sorted(pair_docs.items()):
        k = len(recs)
        if k < min_support:
            continue
        v = npmi(k, len(node_docs[a]), len(node_docs[b]), n_docs)
        edges.append({"source": a, "target": b, "type": EDGE_TYPE, "weight": k,
                      "npmi": None if v is None else round(v, 3),
                      "n_records": k, "records": sorted(recs)})
    used = sorted({x for e in edges for x in (e["source"], e["target"])})
    nodes = [{"id": i, "label": kinds[i]["label"], "display": kinds[i]["display"],
              "n_records": len(node_docs[i])} for i in used]

    ranked = sorted(nodes, key=lambda n: (-n["n_records"], n["id"]))[:EGO_TOP_N]
    egos = []
    for c in ranked:
        cid = c["id"]
        nbrs = [(e["weight"], e["target"] if e["source"] == cid else e["source"], e)
                for e in edges if cid in (e["source"], e["target"])]
        nbrs.sort(key=lambda t: (-t[0], t[1]))
        nbrs = nbrs[:EGO_MAX_NEIGHBOURS]
        egos.append({"center": cid, "rank_basis": "n_records",
                     "node_ids": sorted({cid, *(n for _, n, _ in nbrs)}),
                     "edges": sorted([e["source"], e["target"]] for _, _, e in nbrs)})
    return {"unit": "abstract", "n_docs": n_docs, "min_support": min_support, "causal": False,
            "caption": CAPTION, "nodes": nodes, "edges": edges, "ego_networks": egos}
