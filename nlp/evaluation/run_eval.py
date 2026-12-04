"""Score EDUINTEL NLP components against reference labels.

``evaluate(gold_dir, predictions)`` returns the ``data`` payload for
``site/data/evaluation.json`` (the ADR-0001 envelope is added by
``pipeline/export``). Nothing here invents a number: a component without
reference labels is reported as ``"not_evaluated"`` with the message
"Accuracy not yet evaluated".

Gold directory layout (see ``data/annotations/GUIDELINES.md`` §8):

* ``gold.jsonl``: one adjudicated record per line::

    {"record_id": "W1", "text_sha256": "<hex>", "text": "<abstract>", "title": "...",
     "entities": [[0, 7, "AI_SYSTEM"]],              # null = not annotated
     "taxonomy": ["assessment"],                     # ["none"] = no category applies
     "study_design": "survey",                       # "unsure" is excluded and counted
     "sentences": [{"start": 0, "end": 80, "role": "background",
                    "hedged": false, "negated": false}]}

* ``PROVENANCE.json``: ``{"split": "benchmark" | "dev", "guidelines_version": "...",
  "components": {"<component>": {"label_provenance": "...", "agreement": {...},
  "labels": [...]}}}``. A component with gold labels but no ``label_provenance``
  string is an error: provenance is never left undisclosed.

* ``RUNS.json`` (benchmark only; created on the first recorded run): the
  benchmark run counter. It is incremented only when ``record_run=True``.

Predictions: ``{record_id: {"entities": [[s, e, label]] | [{"start", "end", "label"}],
"taxonomy": [...], "study_design": "...", "sentences": [{"start", "end", "role",
"hedged", "negated"}]}}``. A missing record counts as an empty prediction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from nlp.evaluation import metrics as M
from nlp.evaluation.split import canonical_id, file_sha256, load_snapshot_records

COMPONENTS: tuple[str, ...] = ("entities", "taxonomy", "study_design", "sentence_roles",
                               "hedge_negation")
CUSTOM_ENTITY_LABELS: tuple[str, ...] = ("AI_SYSTEM", "DATASET", "EDU_TECH", "LEARNING_OUTCOME",
                                         "POLICY_FRAMEWORK", "POPULATION", "RESEARCH_METHOD")
# Gold covers the 7 custom labels plus ORG (GUIDELINES.md §3). PERSON is never
# annotated (author names are personal data), so predicted PERSON spans are
# not scored; they appear only in the label-confusion table.
SCORED_ENTITY_LABELS: tuple[str, ...] = tuple(sorted(CUSTOM_ENTITY_LABELS + ("ORG",)))
SENTENCE_ROLES: tuple[str, ...] = ("background", "finding", "future_work", "interpretation",
                                   "limitation", "method", "objective")
UNSURE = "unsure"
# Gold 'none' and the classifier's abstain label 'unclassified' both mean "no category".
EMPTY_TAXONOMY = frozenset({"none", "unclassified"})
NO_PRED = "__no_prediction__"
LOW_SUPPORT = 5
NOT_EVALUATED = "Accuracy not yet evaluated"
AI_DISCLOSURE = "AI-assisted reference labels, not human gold"
CONTEXT_CHARS = 40
SENT_EXCERPT_CHARS = 240

DEFINITIONS = {
    "precision": "TP / (TP + FP); 0/0 reported as 0.0 and listed under 'undefined'",
    "recall": "TP / (TP + FN); 0/0 reported as 0.0 and listed under 'undefined'",
    "f1": "2PR / (P + R)",
    "micro": "computed from counts pooled over all labels",
    "macro": "unweighted mean over labels in the label list",
    "exact_match": "same start, end (character offsets, end exclusive) and label",
    "overlap_match": "same label and at least one shared character; each gold span matched once",
    "hamming_loss": "wrong label decisions / (n_docs * n_labels)",
    "low_support": f"labels with gold support < {LOW_SUPPORT} are flagged 'too few to estimate'",
    "ci95": "percentile bootstrap over documents (resampling abstracts, not spans or sentences)",
}


# ----------------------------------------------------------------------------- I/O


def _read_jsonl(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"{path}:{i}: invalid JSON ({e})") from e
    return rows


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _strip_prefix(h: str) -> str:
    return h.split(":", 1)[1] if h.startswith("sha256:") else h


def load_gold(gold_dir: str | Path) -> tuple[list[dict], dict]:
    """Load and validate ``gold.jsonl`` and ``PROVENANCE.json`` from ``gold_dir``.

    Checks: unique record ids, text hash matches the text when both are given,
    span offsets inside the text, and sentence offsets sorted and inside the text.
    """
    gold_dir = Path(gold_dir)
    gold_path = gold_dir / "gold.jsonl"
    if not gold_path.exists():
        return [], _read_provenance(gold_dir)
    rows = _read_jsonl(gold_path)
    seen: set[str] = set()
    for row in rows:
        rid = row.get("record_id")
        if not rid:
            raise ValueError(f"{gold_path}: a line has no record_id")
        if rid in seen:
            raise ValueError(f"{gold_path}: duplicate record_id {rid}")
        seen.add(rid)
        text = row.get("text")
        if text is not None and row.get("text_sha256"):
            if _sha256_text(text) != _strip_prefix(row["text_sha256"]):
                raise ValueError(f"{rid}: text does not match text_sha256 (offsets would be corrupt)")
        limit = len(text) if isinstance(text, str) else None
        for s in row.get("entities") or []:
            if not (0 <= s[0] < s[1]) or (limit is not None and s[1] > limit):
                raise ValueError(f"{rid}: entity span {s} outside the text")
        prev_end = 0
        for s in row.get("sentences") or []:
            if not (prev_end <= s["start"] < s["end"]) or (limit is not None and s["end"] > limit):
                raise ValueError(f"{rid}: sentence {s.get('start')}-{s.get('end')} invalid or overlapping")
            prev_end = s["end"]
    rows.sort(key=lambda r: r["record_id"])
    return rows, _read_provenance(gold_dir)


def _read_provenance(gold_dir: Path) -> dict:
    p = gold_dir / "PROVENANCE.json"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _read_runs(path: Path) -> dict:
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"runs": 0, "used_for_tuning": False, "history": []}


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, indent=1)
        f.write("\n")


# ------------------------------------------------------------------------ helpers


def _spans(raw: Sequence | None) -> list[tuple[int, int, str]]:
    out = []
    for s in raw or []:
        if isinstance(s, Mapping):
            out.append((int(s["start"]), int(s["end"]), str(s["label"])))
        else:
            out.append((int(s[0]), int(s[1]), str(s[2])))
    return out


def _excerpt(text: str | None, start: int, end: int) -> dict:
    if not isinstance(text, str):
        return {"text": None, "context": None}
    lo, hi = max(0, start - CONTEXT_CHARS), min(len(text), end + CONTEXT_CHARS)
    ctx = ("…" if lo > 0 else "") + text[lo:hi] + ("…" if hi < len(text) else "")
    return {"text": text[start:end], "context": ctx}


def _sentence_text(text: str | None, start: int, end: int) -> str | None:
    if not isinstance(text, str):
        return None
    s = text[start:end]
    return s if len(s) <= SENT_EXCERPT_CHARS else s[:SENT_EXCERPT_CHARS] + "…"


def _pick_errors(fps: list[dict], fns: list[dict], k: int) -> list[dict]:
    """Up to k examples, half FP and half FN when both exist (stable order)."""
    fps, fns = sorted(fps, key=_err_key), sorted(fns, key=_err_key)
    half = k // 2
    take_fp = min(len(fps), max(half, k - len(fns)))
    take_fn = min(len(fns), k - take_fp)
    return fps[:take_fp] + fns[:take_fn]


def _err_key(e: dict) -> tuple:
    return (e.get("record_id", ""), e.get("start", -1), e.get("end", -1), e.get("label", ""),
            str(e.get("gold", "")), str(e.get("pred", "")))


def _low_support(per: Mapping[str, Mapping]) -> list[str]:
    return sorted(k for k, v in per.items() if v["support"] < LOW_SUPPORT)


def _provenance(prov: Mapping, comp: str) -> dict:
    c = (prov.get("components") or {}).get(comp) or {}
    lp = c.get("label_provenance")
    if not lp:
        raise ValueError(f"gold labels for '{comp}' have no label_provenance in PROVENANCE.json; "
                         "provenance must be disclosed (human / AI-assisted)")
    return {"labels_provenance": lp, "agreement": c.get("agreement")}


def _not_evaluated(comp: str) -> dict:
    return {"component": comp, "status": "not_evaluated", "message": NOT_EVALUATED, "n_docs": 0}


def canonical_predictions(predictions: Mapping[str, Mapping]) -> dict[str, Mapping]:
    """Key predictions by ``canonical_id`` (``ERIC:EJ1`` and ``EJ1`` are one record).

    Alias rows (the same record under both forms) are accepted only when they are
    identical; conflicting rows for one record raise ``ValueError``. Scoring then
    no longer depends on whether a producer wrote alias rows.
    """
    out: dict[str, Mapping] = {}
    for key in sorted(predictions):
        cid = canonical_id(key)
        if cid in out and out[cid] != predictions[key]:
            raise ValueError(f"conflicting predictions for {cid} (alias {key!r})")
        out[cid] = predictions[key]
    return out


# --------------------------------------------------------------------- components


def _eval_entities(gold: list[dict], pred: Mapping, prov: Mapping, k: int,
                   n_boot: int, seed: int) -> dict:
    rows = [r for r in gold if r.get("entities") is not None]
    if not rows:
        return _not_evaluated("entities")
    labels = list(SCORED_ENTITY_LABELS)
    g_docs = [_spans(r["entities"]) for r in rows]
    p_all = [_spans((pred.get(canonical_id(r["record_id"])) or {}).get("entities")) for r in rows]
    exact = M.span_prf(g_docs, p_all, "exact", labels)
    overlap = M.span_prf(g_docs, p_all, "overlap", labels)

    per_doc: dict[str, list[tuple[int, int, int]]] = {"exact": [], "overlap": []}
    fps, fns, confusion, unscored = [], [], Counter(), Counter()
    for r, g, p in zip(rows, g_docs, p_all):
        gold_by_off = {(s[0], s[1]): s[2] for s in g}
        for s in p:
            if s[2] not in SCORED_ENTITY_LABELS:
                unscored[s[2]] += 1
            gl = gold_by_off.get((s[0], s[1]))
            if gl is not None and gl != s[2]:
                confusion[(gl, s[2])] += 1
        gk = [s for s in g if s[2] in SCORED_ENTITY_LABELS]
        pk = [s for s in p if s[2] in SCORED_ENTITY_LABELS]
        for mode in ("exact", "overlap"):
            m, fp, fn = M.match_spans(gk, pk, mode)
            per_doc[mode].append((len(m), len(fp), len(fn)))
            if mode == "exact":
                text = r.get("text")
                fps += [{"record_id": r["record_id"], "type": "FP", "start": s[0], "end": s[1],
                         "label": s[2], **_excerpt(text, s[0], s[1])} for s in fp]
                fns += [{"record_id": r["record_id"], "type": "FN", "start": s[0], "end": s[1],
                         "label": s[2], **_excerpt(text, s[0], s[1])} for s in fn]
    ci = {mode: M.bootstrap_ci(per_doc[mode], M.pooled_f, n_boot=n_boot, seed=seed)
          for mode in ("exact", "overlap")}
    id_agree = _id_agreement(rows, pred)
    return {"component": "entities", "status": "evaluated", "system": "spaCy EntityRuler + en_core_web_sm NER",
            "n_docs": len(rows), "n_gold_spans": exact["micro"]["support"],
            "n_pred_spans": exact["micro"]["n_pred"], "scored_labels": labels,
            "exact": exact, "overlap": overlap,
            "ci95": {"f_exact": ci["exact"], "f_overlap": ci["overlap"]},
            "canonical_id_agreement": id_agree,
            "label_confusion": [{"gold": a, "pred": b, "n": n} for (a, b), n in sorted(confusion.items())],
            "unscored_pred_labels": dict(sorted(unscored.items())),
            "low_support_labels": _low_support(exact["per_label"]),
            "errors": _pick_errors(fps, fns, k), "n_fp": len(fps), "n_fn": len(fns),
            **_provenance(prov, "entities")}


def _ids(raw: Sequence | None) -> dict[tuple[int, int, str], str | None]:
    """(start, end, label) -> canonical id (4th list element or dict key "id")."""
    out = {}
    for s in raw or []:
        if isinstance(s, Mapping):
            out[(int(s["start"]), int(s["end"]), str(s["label"]))] = s.get("id")
        else:
            out[(int(s[0]), int(s[1]), str(s[2]))] = s[3] if len(s) > 3 else None
    return out


def _id_agreement(rows: list[dict], pred: Mapping) -> dict:
    """Among exact-match spans whose gold span has a canonical id, share with the same predicted id."""
    n = same = 0
    for r in rows:
        g = _ids(r["entities"])
        p = _ids((pred.get(canonical_id(r["record_id"])) or {}).get("entities"))
        for key, gid in g.items():
            if gid and key in p:
                n += 1
                same += p[key] == gid
    return {"n_exact_spans_with_gold_id": n, "n_same_id": same,
            "share": round(same / n, 4) if n else None}


def _eval_taxonomy(gold: list[dict], pred: Mapping, prov: Mapping, k: int,
                   n_boot: int, seed: int) -> dict:
    rows = [r for r in gold if r.get("taxonomy") is not None]
    if not rows:
        return _not_evaluated("taxonomy")
    comp_prov = (prov.get("components") or {}).get("taxonomy") or {}
    g = [frozenset(x for x in r["taxonomy"] if x not in EMPTY_TAXONOMY) for r in rows]
    p = [frozenset(x for x in ((pred.get(canonical_id(r["record_id"])) or {}).get("taxonomy") or [])
                   if x not in EMPTY_TAXONOMY) for r in rows]
    labels = sorted(set(comp_prov.get("labels") or []) - EMPTY_TAXONOMY) or sorted(set().union(*g, *p))
    res = M.multilabel_prf(g, p, labels)
    pairs = list(zip(g, p))
    stat = lambda items: M.multilabel_prf([a for a, _ in items], [b for _, b in items], labels)["micro"]["f"]
    fps, fns = [], []
    for r, a, b in zip(rows, g, p):
        for c in sorted(b - a):
            fps.append({"record_id": r["record_id"], "type": "FP", "label": c, "title": r.get("title")})
        for c in sorted(a - b):
            fns.append({"record_id": r["record_id"], "type": "FN", "label": c, "title": r.get("title")})
    return {"component": "taxonomy", "status": "evaluated", "system": "rule-based classifier",
            "n_docs": len(rows), "labels": labels, "metrics": res,
            "ci95": {"micro_f": M.bootstrap_ci(pairs, stat, n_boot=n_boot, seed=seed)},
            "low_support_labels": _low_support(res["per_class"]),
            "errors": _pick_errors(fps, fns, k), "n_fp": len(fps), "n_fn": len(fns),
            **_provenance(prov, "taxonomy")}


def _single_label(comp: str, rows: list[dict], gold_vals: list[str], pred_vals: list[str],
                  labels: list[str], groups: list[str], prov: Mapping, k: int, n_boot: int,
                  seed: int, extra_err: Callable[[int], dict], system: str) -> dict:
    res = M.classification_prf(gold_vals, pred_vals, labels)
    cm = M.confusion_matrix(gold_vals, pred_vals, labels)
    # Bootstrap over documents: group item indices by document id.
    by_doc: dict[str, list[int]] = {}
    for i, d in enumerate(groups):
        by_doc.setdefault(d, []).append(i)
    docs = [by_doc[d] for d in sorted(by_doc)]

    def flat(sample: Sequence[list[int]]) -> tuple[list[str], list[str]]:
        idx = [i for d in sample for i in d]
        return [gold_vals[i] for i in idx], [pred_vals[i] for i in idx]

    acc = lambda s: M.classification_prf(*flat(s), labels)["accuracy"]
    mf = lambda s: M.classification_prf(*flat(s), labels)["macro_f"]
    errs = sorted(({"record_id": groups[i], "type": "misclassified", "gold": gold_vals[i],
                    "pred": pred_vals[i], **extra_err(i)}
                   for i in range(len(gold_vals)) if gold_vals[i] != pred_vals[i]), key=_err_key)
    return {"component": comp, "status": "evaluated", "system": system,
            "n_docs": len(docs), "n_items": len(gold_vals), "labels": labels, "metrics": res,
            "confusion": cm,
            "ci95": {"accuracy": M.bootstrap_ci(docs, acc, n_boot=n_boot, seed=seed),
                     "macro_f": M.bootstrap_ci(docs, mf, n_boot=n_boot, seed=seed)},
            "low_support_labels": _low_support(res["per_class"]),
            "errors": errs[:k], "n_errors": len(errs), **_provenance(prov, comp)}


def _eval_design(gold: list[dict], pred: Mapping, prov: Mapping, k: int,
                 n_boot: int, seed: int) -> dict:
    rows = [r for r in gold if r.get("study_design") is not None]
    n_unsure = sum(r["study_design"] == UNSURE for r in rows)
    rows = [r for r in rows if r["study_design"] != UNSURE]
    if not rows:
        return _not_evaluated("study_design")
    comp_prov = (prov.get("components") or {}).get("study_design") or {}
    g = [r["study_design"] for r in rows]
    p = [str((pred.get(canonical_id(r["record_id"])) or {}).get("study_design") or NO_PRED) for r in rows]
    labels = sorted(set(comp_prov.get("labels") or []) | set(g) | set(p))
    out = _single_label("study_design", rows, g, p, labels, [r["record_id"] for r in rows], prov, k,
                        n_boot, seed, lambda i: {"title": rows[i].get("title")}, "rule-based classifier")
    out["n_excluded_unsure"] = n_unsure
    out["share_pred_unclassified"] = round(sum(x == "unclassified" for x in p) / len(p), 4)
    return out


def _aligned_sentences(gold: list[dict], pred: Mapping) -> tuple[list[tuple[dict, dict, dict]], int]:
    """(row, gold_sentence, pred_sentence_or_{}) triples, matched by exact offsets."""
    out, unaligned = [], 0
    for r in gold:
        if r.get("sentences") is None:
            continue
        ps = {(s["start"], s["end"]): s for s in (pred.get(canonical_id(r["record_id"])) or {}).get("sentences") or []}
        for s in r["sentences"]:
            m = ps.get((s["start"], s["end"]))
            if m is None:
                unaligned += 1
            out.append((r, s, m or {}))
    return out, unaligned


def _eval_roles(gold: list[dict], pred: Mapping, prov: Mapping, k: int,
                n_boot: int, seed: int) -> dict:
    trip, unaligned = _aligned_sentences(gold, pred)
    n_unsure = sum(gs.get("role") in (None, UNSURE) for _, gs, _ in trip)
    trip = [t for t in trip if t[1].get("role") not in (None, UNSURE)]
    if not trip:
        return _not_evaluated("sentence_roles")
    g = [gs["role"] for _, gs, _ in trip]
    p = [str(ps.get("role") or NO_PRED) for _, _, ps in trip]
    labels = sorted(set(SENTENCE_ROLES) | set(g) | set(p))
    out = _single_label(
        "sentence_roles", [], g, p, labels, [r["record_id"] for r, _, _ in trip], prov, k, n_boot, seed,
        lambda i: {"start": trip[i][1]["start"], "end": trip[i][1]["end"],
                   "text": _sentence_text(trip[i][0].get("text"), trip[i][1]["start"], trip[i][1]["end"])},
        "spaCy sentences + rule-based cues")
    out["n_excluded_unsure"] = n_unsure
    out["n_unaligned_gold_sentences"] = unaligned
    return out


def _eval_hedge_negation(gold: list[dict], pred: Mapping, prov: Mapping, k: int,
                         n_boot: int, seed: int) -> dict:
    trip, unaligned = _aligned_sentences(gold, pred)
    flags = {}
    for flag in ("hedged", "negated"):
        items = [(r, gs, ps) for r, gs, ps in trip if isinstance(gs.get(flag), bool)]
        if not items:
            continue
        per_doc: dict[str, list[int]] = {}
        fps, fns = [], []
        for r, gs, ps in items:
            gv, pv = gs[flag], bool(ps.get(flag, False))
            c = per_doc.setdefault(r["record_id"], [0, 0, 0])
            c[0] += gv and pv
            c[1] += (not gv) and pv
            c[2] += gv and not pv
            if gv != pv:
                e = {"record_id": r["record_id"], "type": "FP" if pv else "FN", "start": gs["start"],
                     "end": gs["end"], "label": flag,
                     "text": _sentence_text(r.get("text"), gs["start"], gs["end"])}
                (fps if pv else fns).append(e)
        tp, fp, fn = (sum(c[i] for c in per_doc.values()) for i in range(3))
        docs = [tuple(per_doc[d]) for d in sorted(per_doc)]
        flags[flag] = {"n_sentences": len(items), "n_docs": len(docs),
                       "metrics": M.prf_from_counts(tp, fp, fn),
                       "ci95": {"f": M.bootstrap_ci(docs, M.pooled_f, n_boot=n_boot, seed=seed)},
                       "low_support": tp + fn < LOW_SUPPORT,
                       "errors": _pick_errors(fps, fns, k), "n_fp": len(fps), "n_fn": len(fns)}
    if not flags:
        return _not_evaluated("hedge_negation")
    return {"component": "hedge_negation", "status": "evaluated",
            "system": "NLTK tokens + EDUINTEL hedge lexicon / negation scope rules",
            "n_docs": max(v["n_docs"] for v in flags.values()), "flags": flags,
            "n_unaligned_gold_sentences": unaligned, **_provenance(prov, "hedge_negation")}


_EVALUATORS = {"entities": _eval_entities, "taxonomy": _eval_taxonomy,
               "study_design": _eval_design, "sentence_roles": _eval_roles,
               "hedge_negation": _eval_hedge_negation}


# --------------------------------------------------------------------- dataset hook


def dataset_completeness(records: Sequence[Mapping]) -> dict:
    """Dataset completeness metrics computed directly from snapshot records.

    Reports n, abstract / DOI / year coverage (share of records with a
    non-empty value), and counts per source. Shares are rounded to 4 decimals.
    """
    n = len(records)

    def share(pred: Callable[[Mapping], bool]) -> float | None:
        return round(sum(1 for r in records if pred(r)) / n, 4) if n else None

    has = lambda f: (lambda r: r.get(f) not in (None, "", [], {}))
    return {"n_records": n,
            "abstract_coverage": share(lambda r: isinstance(r.get("abstract"), str) and bool(r["abstract"].strip())),
            "doi_coverage": share(has("doi")),
            "year_coverage": share(has("publication_year")),
            "title_coverage": share(has("title")),
            "by_source": dict(sorted(Counter(str(r.get("source") or "unknown") for r in records).items()))}


# --------------------------------------------------------------------------- main


def evaluate_full(gold_dir: str | Path, predictions: Mapping[str, Mapping], *, record_run: bool = False,
             runs_path: str | Path | None = None,
             dataset_metrics: Mapping | Callable[[], Mapping] | None = None,
             system: Mapping | None = None, run_label: str | None = None,
             n_boot: int = 1000, seed: int = 13, max_examples: int = 10,
             run_meta: Mapping | None = None) -> dict:
    """Score every component and return the DETAILED result (dev or benchmark).

    The detailed result keeps everything ``reports/nlp-evaluation.md`` needs
    (overlap view, label confusion, canonical-id agreement, dataset metrics,
    exclusion counts). ``evaluate`` converts it to the schema-valid payload.

    Args:
        gold_dir: directory with ``gold.jsonl`` and ``PROVENANCE.json``
            (``data/annotations/benchmark`` or ``data/annotations/dev``).
        predictions: per-record system output keyed by ``record_id``.
        record_run: increment the benchmark counter in ``RUNS.json``. Only
            allowed for the benchmark split; do this once per release.
        runs_path: counter file (default ``<gold_dir>/RUNS.json`` for the
            benchmark, ``<gold_dir>/../benchmark/RUNS.json`` otherwise).
        dataset_metrics: dict, or zero-argument callable returning one (e.g.
            ``lambda: dataset_completeness(records)``), reported under ``dataset``.
        system: versions / hashes of the scored system (spaCy, model, patterns).
        run_label: label stored in the run history (e.g. a release tag).
        n_boot, seed: bootstrap settings (fixed seed => deterministic output).
        max_examples: error examples kept per component (or per flag).

    Raises:
        ValueError: invalid gold, undisclosed provenance, gold ids outside
            FROZEN.json, or ``record_run`` on a non-benchmark split.
    """
    gold_dir = Path(gold_dir)
    gold, prov = load_gold(gold_dir)
    split = prov.get("split", gold_dir.name if gold_dir.name in ("benchmark", "dev") else "unknown")

    frozen_path = gold_dir / "FROZEN.json"
    if split == "benchmark" and gold and frozen_path.exists():
        with open(frozen_path, encoding="utf-8") as f:
            frozen = {canonical_id(i) for i in json.load(f)["ids"]}
        outside = sorted(r["record_id"] for r in gold if canonical_id(r["record_id"]) not in frozen)
        if outside:
            raise ValueError(f"{len(outside)} gold records are not in FROZEN.json, e.g. {outside[:3]}")

    if runs_path is None:
        runs_path = gold_dir / "RUNS.json" if split == "benchmark" else gold_dir.parent / "benchmark" / "RUNS.json"
    runs_path = Path(runs_path)
    runs = _read_runs(runs_path)
    gold_sha = file_sha256(gold_dir / "gold.jsonl") if gold else None
    if record_run:
        if split != "benchmark":
            raise ValueError("record_run=True is only allowed when scoring the benchmark split")
        runs["runs"] = int(runs.get("runs", 0)) + 1
        entry = {**dict(run_meta or {}), "run": runs["runs"], "gold_sha256": gold_sha, "label": run_label}
        runs.setdefault("history", []).append(entry)
        runs.setdefault("used_for_tuning", False)
        _write_json(runs_path, runs)

    predictions = canonical_predictions(predictions)
    components = {c: _EVALUATORS[c](gold, predictions, prov, max_examples, n_boot, seed)
                  for c in COMPONENTS}
    provs = sorted({v["labels_provenance"] for v in components.values() if "labels_provenance" in v})
    n_missing = sum(1 for r in gold if canonical_id(r["record_id"]) not in predictions)

    ds = dataset_metrics() if callable(dataset_metrics) else dataset_metrics
    return {
        "split": split,
        "guidelines_version": prov.get("guidelines_version"),
        "gold_sha256": gold_sha,
        "n_gold_records": len(gold),
        "n_missing_predictions": n_missing,
        "benchmark_runs": int(runs.get("runs", 0)),
        "benchmark_used_for_tuning": bool(runs.get("used_for_tuning", False)),
        "labels_provenance": provs,
        "error_examples_note": ("Benchmark errors are published for transparency; rules are changed "
                                "only after error analysis on the dev split." if split == "benchmark"
                                else "Dev-split errors; dev results are not benchmark results."),
        "bootstrap": {"n_boot": n_boot, "seed": seed, "alpha": 0.05,
                      "method": "percentile bootstrap over documents"},
        "definitions": DEFINITIONS,
        "system": dict(system) if system else None,
        "dataset": dict(ds) if ds is not None else {"status": "not_provided"},
        "components": components,
    }


# ------------------------------------------------- schema payload (evaluation.json)

SCHEMA_DEFINITIONS = {
    "p": "precision = TP / (TP + FP); null when TP + FP = 0",
    "r": "recall = TP / (TP + FN); null when TP + FN = 0",
    "f1": "2PR / (P + R), from counts pooled over labels (micro); for entities exact span match "
          "(same start, end and label); null when P or R is undefined",
    "macro_f1": "unweighted mean of per-label F1 over the fixed label list",
    "support": "number of gold items (spans, documents or sentences) for the label",
}
SYSTEMS = {
    "entities": "spaCy en_core_web_sm NER + EntityRuler (before ner)",
    "taxonomy": "rule-based taxonomy classifier (data/metadata/taxonomy.json)",
    "study_design": "rule-based design classifier (data/metadata/design_rules.json)",
    "sentence_roles": "spaCy sentences + rule-based role cues",
    "hedges": "EDUINTEL hedge lexicon on NLTK tokens",
    "negation": "EDUINTEL negation scope rules on NLTK tokens",
    "boosters": "EDUINTEL booster lexicon on NLTK tokens",
    "causal_language": "rule-based causal-language cues (data/metadata/claim_cues.json)",
}
UNITS = {"entities": "span", "taxonomy": "document", "study_design": "document",
         "sentence_roles": "sentence", "hedges": "sentence", "negation": "sentence",
         "boosters": "sentence", "causal_language": "sentence"}
PLANNED_PROVENANCE = ("No reference labels yet. Planned: AI-assisted reference labels, not human gold "
                      "(Validation pass + independent second pass, adjudicated; human spot-check size to be recorded).")


def _num(prf: Mapping, key: str) -> float | None:
    und = prf.get("undefined") or []
    if key == "p" and "precision" in und or key == "r" and "recall" in und:
        return None
    if key == "f" and und:
        return None
    return prf[key]


def _overall(prf: Mapping) -> dict:
    return {"p": _num(prf, "p"), "r": _num(prf, "r"), "f1": _num(prf, "f"),
            "tp": prf["tp"], "fp": prf["fp"], "fn": prf["fn"], "support": prf["support"]}


def _per_label(per: Mapping[str, Mapping]) -> list[dict]:
    return [{"label": lab, **_overall(v)} for lab, v in sorted(per.items())]


def _ci(ci: Mapping, metric: str) -> dict:
    return {"metric": metric, "lo": ci["lo"], "hi": ci["hi"], "method": ci["method"],
            "n_boot": ci["n_boot"], "seed": ci["seed"]}


def _schema_provenance(prov: Mapping, comp: str, text: str | None) -> dict:
    c = (prov.get("components") or {}).get(comp) or {}
    if text is None:
        return {"kind": "ai_assisted", "text": PLANNED_PROVENANCE, "human_spot_check_n": None}
    kind = c.get("kind") or ("ai_assisted" if AI_DISCLOSURE in text else "human")
    return {"kind": kind, "text": text, "human_spot_check_n": c.get("human_spot_check_n")}


def _schema_agreement(raw: Mapping | None) -> dict | None:
    if not raw or not {"metric", "value", "n", "between"} <= set(raw):
        return None
    return {k: raw[k] for k in ("between", "metric", "n", "value")}


def _schema_errors(errs: Sequence[Mapping], gold_key: str = "gold", pred_key: str = "pred") -> list[dict]:
    out = []
    for e in errs:
        text = e.get("text") or e.get("title")
        if not text:
            continue  # the schema needs a text excerpt; examples without one are not published
        t = e.get("type")
        kind = "fp" if t == "FP" else "fn" if t == "FN" else "confusion"
        if kind == "confusion":
            gold, pred = e.get(gold_key), e.get(pred_key)
        else:
            gold = e.get("label") if kind == "fn" else None
            pred = e.get("label") if kind == "fp" else None
        out.append({"record_id": canonical_id(e["record_id"]), "kind": kind, "gold": gold, "predicted": pred,
                    "start": e.get("start", 0), "end": e.get("end", 0), "text": text})
    return out


def _empty_component(comp: str, used_for_tuning: bool) -> dict:
    return {"component": comp, "status": "not_yet_evaluated", "system": SYSTEMS[comp], "unit": UNITS[comp],
            "match": "exact" if comp == "entities" else None, "n_docs": None, "n_items": None,
            "overall": None, "macro_f1": None, "per_label": [], "ci95": None, "confusion": None,
            "agreement": None, "label_provenance": _schema_provenance({}, comp, None),
            "benchmark_used_for_tuning": used_for_tuning, "error_examples": []}


def to_schema_payload(full: Mapping, prov: Mapping, *, frozen: Mapping | None,
                      dev_benchmark_disjoint: bool) -> dict:
    """Convert an ``evaluate_full`` result to the ``data`` object of schemas/evaluation.schema.json."""
    tuned = bool(full["benchmark_used_for_tuning"])
    comps = []
    for name, c in full["components"].items():
        if name == "hedge_negation":
            flags = c.get("flags") or {}
            for flag, comp in (("hedged", "hedges"), ("negated", "negation")):
                f = flags.get(flag)
                if c["status"] != "evaluated" or f is None:
                    comps.append(_empty_component(comp, tuned))
                    continue
                m = f["metrics"]
                tn = f["n_sentences"] - m["tp"] - m["fp"] - m["fn"]
                comps.append({**_empty_component(comp, tuned), "status": "evaluated",
                              "n_docs": f["n_docs"], "n_items": f["n_sentences"],
                              "overall": _overall(m), "per_label": [{"label": flag, **_overall(m)}],
                              "ci95": _ci(f["ci95"]["f"], "f1"),
                              "confusion": {"labels": ["false", "true"], "matrix": [[tn, m["fp"]], [m["fn"], m["tp"]]]},
                              "agreement": _schema_agreement((c.get("agreement") or {}).get(flag)
                                                             if isinstance(c.get("agreement"), Mapping) else None),
                              "label_provenance": _schema_provenance(prov, "hedge_negation", c["labels_provenance"]),
                              "error_examples": _schema_errors(f["errors"])})
            continue
        if c["status"] != "evaluated":
            comps.append(_empty_component(name, tuned))
            continue
        base = {**_empty_component(name, tuned), "status": "evaluated", "n_docs": c["n_docs"],
                "agreement": _schema_agreement(c.get("agreement")),
                "label_provenance": _schema_provenance(prov, name, c["labels_provenance"])}
        if name == "entities":
            ex = c["exact"]
            base.update(n_items=c["n_gold_spans"], overall=_overall(ex["micro"]), macro_f1=ex["macro"]["f"],
                        per_label=_per_label(ex["per_label"]), ci95=_ci(c["ci95"]["f_exact"], "f1"),
                        error_examples=_schema_errors(c["errors"]))
        elif name == "taxonomy":
            m = c["metrics"]
            base.update(n_items=c["n_docs"], overall=_overall(m["micro"]), macro_f1=m["macro"]["f"],
                        per_label=_per_label(m["per_class"]), ci95=_ci(c["ci95"]["micro_f"], "f1"),
                        error_examples=_schema_errors(c["errors"]))
        else:  # study_design, sentence_roles: single-label; micro F1 = accuracy
            m = c["metrics"]
            base.update(n_items=c["n_items"], overall=_overall(m["micro"]), macro_f1=m["macro"]["f"],
                        per_label=_per_label(m["per_class"]), ci95=_ci(c["ci95"]["accuracy"], "accuracy"),
                        confusion={"labels": c["confusion"]["labels"], "matrix": c["confusion"]["matrix"]},
                        error_examples=_schema_errors(c["errors"]))
        comps.append(base)
    for extra in ("boosters", "causal_language"):
        comps.append(_empty_component(extra, tuned))
    comps.sort(key=lambda x: x["component"])
    return {"benchmark": {"split": "benchmark", "n_docs": int(frozen["n"]) if frozen else 0,
                          "frozen_sha256": frozen["ids_sha256"] if frozen else None,
                          "n_benchmark_runs": int(full["benchmark_runs"]),
                          "dev_benchmark_disjoint": dev_benchmark_disjoint},
            "definitions": dict(SCHEMA_DEFINITIONS), "components": comps}


def _dev_ids(ann_dir: Path) -> set[str]:
    ids: set[str] = set()
    for name in ("SAMPLE.json", "PILOT.json"):
        p = ann_dir / "dev" / name
        if p.exists():
            with open(p, encoding="utf-8") as f:
                ids |= {canonical_id(i) for i in json.load(f)["ids"]}
    gold = ann_dir / "dev" / "gold.jsonl"
    if gold.exists():
        ids |= {canonical_id(r["record_id"]) for r in _read_jsonl(gold)}
    return ids


def evaluate(gold_dir: str | Path, predictions: Mapping[str, Mapping], *, record_run: bool = False,
             runs_path: str | Path | None = None, run_label: str | None = None,
             n_boot: int = 1000, seed: int = 13, max_examples: int = 10,
             run_meta: Mapping | None = None) -> dict:
    """Score the BENCHMARK and return the ``data`` payload of ``site/data/evaluation.json``.

    The payload validates against ``schemas/evaluation.schema.json``. Components
    without reference labels are ``"not_yet_evaluated"`` with null metrics.
    ``record_run=True`` increments ``RUNS.json`` (once per release, ADR-0004).
    Dev-split scoring uses :func:`evaluate_full`; this function raises on it.
    """
    gold_dir = Path(gold_dir)
    full = evaluate_full(gold_dir, predictions, record_run=record_run, runs_path=runs_path,
                         run_label=run_label, n_boot=n_boot, seed=seed, max_examples=max_examples,
                         run_meta=run_meta)
    if full["split"] != "benchmark":
        raise ValueError(f"evaluation.json reports the benchmark only; got split={full['split']!r} "
                         "(use evaluate_full for dev)")
    _, prov = load_gold(gold_dir)
    frozen_path = gold_dir / "FROZEN.json"
    frozen = None
    if frozen_path.exists():
        with open(frozen_path, encoding="utf-8") as f:
            frozen = json.load(f)
    bench_ids = {canonical_id(i) for i in (frozen or {}).get("ids", [])}
    disjoint = not (_dev_ids(gold_dir.parent) & bench_ids)
    return to_schema_payload(full, prov, frozen=frozen, dev_benchmark_disjoint=disjoint)


def _main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score predictions against EDUINTEL reference labels.")
    ap.add_argument("--gold", required=True, help="gold directory (data/annotations/benchmark or dev)")
    ap.add_argument("--pred", required=True, help="JSON file {record_id: prediction}")
    ap.add_argument("--snapshot", help="snapshot file for dataset completeness metrics")
    ap.add_argument("--record-run", action="store_true", help="count this benchmark run (once per release)")
    ap.add_argument("--run-label")
    ap.add_argument("--run-meta", help="JSON file merged into the RUNS.json history entry (hashes, versions)")
    ap.add_argument("--full", action="store_true",
                    help="detailed result for reports/nlp-evaluation.md instead of the schema payload")
    ap.add_argument("--out", help="write the payload here (default: stdout)")
    a = ap.parse_args(argv)
    with open(a.pred, encoding="utf-8") as f:
        preds = json.load(f)
    meta = json.loads(Path(a.run_meta).read_text(encoding="utf-8")) if a.run_meta else None
    ds = (lambda: dataset_completeness(load_snapshot_records(a.snapshot))) if a.snapshot else None
    if a.full:
        payload = evaluate_full(a.gold, preds, record_run=a.record_run, dataset_metrics=ds,
                                run_label=a.run_label, run_meta=meta)
    else:
        payload = evaluate(a.gold, preds, record_run=a.record_run, run_label=a.run_label, run_meta=meta)
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
