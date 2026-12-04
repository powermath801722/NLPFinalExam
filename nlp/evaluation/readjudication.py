"""Score a third party's re-adjudication worksheet against the original adjudication (adjudicator-bias check).

Inputs: data/annotations/readjudication/worksheet.csv (filled in) and SAMPLE.json (blinding key).
Output: data/annotations/readjudication/RESULT.json, which holds counts only (no text), plus a printed summary.

What it measures (all on the sampled items the reviewer answered with 1, 2 or neither):
* agreement: the share of items where the third party chose the same option as the original adjudicator,
  with a Wilson 95% interval;
* side-taking: how often the third party sided with pass A, pass B or neither, compared with the adjudicator
  on the same items (the original log sided with A in 75.3% of counted decisions);
* bias signal: agreement on items the adjudicator resolved for A versus items resolved for B. If the third
  party agrees much less often on A-items, that suggests the adjudicator (who also wrote pass A) favoured A.
  With about 60 items this is a screening signal, not a significance test.

Usage: python -m nlp.evaluation.readjudication
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data/annotations/readjudication"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Wilson score interval for a proportion; None when n == 0."""
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(centre - half, 4), round(centre + half, 4))


def third_party_side(choice: str, option_1_is: str) -> str:
    """Map the reviewer's '1'/'2'/'neither' to pass A, pass B or neither."""
    c = choice.strip().lower()
    if c == "1":
        return option_1_is
    if c == "2":
        return "B" if option_1_is == "A" else "A"
    if c == "neither":
        return "neither"
    raise ValueError(f"choice must be 1, 2 or neither, got {choice!r}")


def score(rows: list[dict[str, str]], key: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare the reviewer's sides with the adjudicator's outcomes; counts and proportions only."""
    k_by_item = {k["item"]: k for k in key}
    answered = [(r, k_by_item[r["item"]]) for r in rows if r.get("your_choice (1/2/neither)", "").strip()]
    per_comp: dict[str, dict[str, int]] = {}
    agree = 0
    tp_sides = {"A": 0, "B": 0, "neither": 0}
    adj_sides = {"A": 0, "B": 0, "neither": 0}
    by_adj = {"A": [0, 0], "B": [0, 0], "neither": [0, 0]}  # [agreements, n]
    for r, k in answered:
        tp = third_party_side(r["your_choice (1/2/neither)"], k["option_1_is"])
        adj = k["adjudicator_outcome"]
        same = tp == adj
        agree += same
        tp_sides[tp] += 1
        adj_sides[adj] += 1
        by_adj[adj][0] += same
        by_adj[adj][1] += 1
        c = per_comp.setdefault(r["component"], {"n": 0, "agree": 0})
        c["n"] += 1
        c["agree"] += same
    n = len(answered)
    return {
        "n_items_in_sample": len(rows), "n_answered": n,
        "agreement_with_adjudicator": {"k": agree, "n": n, "share": round(agree / n, 4) if n else None, "wilson95": wilson(agree, n)},
        "third_party_sides": tp_sides, "adjudicator_sides_on_same_items": adj_sides,
        "agreement_when_adjudicator_chose": {o: {"k": v[0], "n": v[1], "share": round(v[0] / v[1], 4) if v[1] else None, "wilson95": wilson(v[0], v[1])} for o, v in by_adj.items()},
        "per_component": {c: {**v, "share": round(v["agree"] / v["n"], 4)} for c, v in sorted(per_comp.items())},
        "note": "Screening check of adjudicator bias on a stratified sample; not a significance test. Counts only, no abstract text.",
    }


def main() -> None:
    sample = json.load(open(DIR / "SAMPLE.json", encoding="utf-8"))
    with open(DIR / "worksheet.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    res = score(rows, sample["blinding_key"])
    res["sample_seed"] = sample["seed"]
    (DIR / "RESULT.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
