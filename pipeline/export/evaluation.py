"""Evaluation export (``evaluation.json``) and the benchmark predictions file.

Scoring is Validation's (``nlp.evaluation.run_eval.evaluate``). This module only (a) turns the
analysed frozen-benchmark records into the predictions shape that function documents and
(b) maps ids back to the schema's ``ERIC:`` form. No gold file is opened here, and nothing is
tuned on the benchmark: the classifiers' rules come from the specs, and tuning used dev ids only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from nlp.evaluation.run_eval import evaluate
from nlp.evaluation.split import canonical_id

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


def evaluation_data(gold_dir: Path, preds: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    data = evaluate(gold_dir, preds)
    for comp in data["components"]:
        for ex in comp.get("error_examples") or []:
            ex["record_id"] = to_snapshot_id(ex["record_id"])
    return data
