"""Evaluation export (``evaluation.json``) and the benchmark predictions file.

Scoring is Validation's (their release run writes ``evaluation_result.json``). This module only (a) turns the
analysed frozen-benchmark records into the predictions shape that function documents and
(b) maps ids back to the schema's ``ERIC:`` form. No gold file is opened here, and nothing is
tuned on the benchmark: the classifiers' rules come from the specs, and tuning used dev ids only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from nlp.evaluation.run_eval import SYSTEMS, UNITS
from nlp.evaluation.split import canonical_id, split_of

_NATIVE_ERIC = re.compile(r"^E[DJ][0-9]+$")


def to_snapshot_id(rid: str) -> str:
    """``EJ123`` -> ``ERIC:EJ123``; other ids unchanged."""
    return f"ERIC:{rid}" if _NATIVE_ERIC.match(rid) else rid


def frozen_ids(gold_dir: Path) -> list[str]:
    path = gold_dir / "FROZEN.json"
    if not path.is_file():
        return []
    return list(json.loads(path.read_text(encoding="utf-8"))["ids"])


def predictions_for(bundles: Sequence[Mapping[str, Any]], ids: Sequence[str]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Predictions keyed by the ids in ``ids`` (and ``ERIC:`` aliases); also the ids with no analysed record."""
    want = {canonical_id(i) for i in ids}
    preds: dict[str, dict[str, Any]] = {}
    for b in bundles:
        rid = b["rec"]["record_id"]
        if canonical_id(rid) not in want:
            continue
        claims = b["claims"]["sentences"] if b["claims"] else []
        entry = {
            "entities": [[e["start"], e["end"], e["label"]] for e in b["out"]["ents"] if e["label"] != "PERSON"],
            "taxonomy": [c["id"] for c in b["tax"]["categories"]],
            "study_design": b["design"]["design_primary"],
            "sentences": [{"start": s["start"], "end": s["end"], "role": s["role"],
                           "hedged": bool(s["hedged"]), "negated": bool(s["negated"])} for s in claims],
        }
        preds[canonical_id(rid)] = entry
        preds[rid] = entry
    missing = sorted(i for i in want if i not in preds)
    return preds, missing


RESULT_NAME = "evaluation_result.json"
NOT_EVALUATED_TEXT = ("No reference labels scored yet. Planned: AI-assisted reference labels, not human gold "
                      "(two independent passes, adjudicated; human spot-check size to be recorded).")


def not_yet_evaluated(gold_dir: Path) -> dict[str, Any]:
    """The schema's "not yet evaluated" state, built without reading any label file."""
    frozen = json.loads((gold_dir / "FROZEN.json").read_text(encoding="utf-8")) if (gold_dir / "FROZEN.json").is_file() else {}
    ids = frozen.get("ids", [])
    comps = []
    for comp in sorted(SYSTEMS):
        comps.append({"component": comp, "status": "not_yet_evaluated", "system": SYSTEMS[comp], "unit": UNITS[comp],
                      "match": "exact" if comp == "entities" else None, "n_docs": None, "n_items": None,
                      "overall": None, "macro_f1": None, "per_label": [], "ci95": None, "confusion": None,
                      "agreement": None,
                      "label_provenance": {"kind": "ai_assisted", "text": NOT_EVALUATED_TEXT, "human_spot_check_n": None},
                      "benchmark_used_for_tuning": False, "error_examples": []})
    return {"benchmark": {"split": "benchmark", "n_docs": len(ids), "frozen_sha256": frozen.get("ids_sha256"),
                          "n_benchmark_runs": 0, "dev_benchmark_disjoint": all(split_of(i) == "benchmark" for i in ids)},
            "definitions": {"p": "precision = TP / (TP + FP); null when TP + FP = 0",
                            "r": "recall = TP / (TP + FN); null when TP + FN = 0",
                            "f1": "2PR / (P + R); null when P or R is undefined",
                            "macro_f1": "unweighted mean of per-label F1 over the fixed label list",
                            "support": "number of gold items for the label"},
            "components": comps}


def evaluation_data(gold_dir: Path) -> tuple[dict[str, Any], str]:
    """``(data payload, source)``: the frozen ``evaluation_result.json`` or the not-evaluated state.

    ADR-0004: the build never reads the benchmark gold and never scores. Validation writes
    ``evaluation_result.json`` (numbers only) in a counted release run; the build only copies it
    (the envelope validation in the writer checks it against ``schemas/evaluation``).
    """
    path = gold_dir / RESULT_NAME
    if not path.is_file():
        return not_yet_evaluated(gold_dir), "missing"
    doc = json.loads(path.read_text(encoding="utf-8"))
    data = doc["data"] if isinstance(doc, dict) and "schema" in doc and "data" in doc else doc
    for comp in data.get("components", []):
        for ex in comp.get("error_examples") or []:
            ex["record_id"] = to_snapshot_id(ex["record_id"])
    return data, "evaluation_result.json"
