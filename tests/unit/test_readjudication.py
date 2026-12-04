"""Tests for the third-party re-adjudication sample and scorer."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from nlp.evaluation.readjudication import score, third_party_side, wilson

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data/annotations/readjudication"


def test_side_mapping_respects_blinding() -> None:
    assert third_party_side("1", "A") == "A"
    assert third_party_side("2", "A") == "B"
    assert third_party_side("1", "B") == "B"
    assert third_party_side("2", "B") == "A"
    assert third_party_side("Neither", "A") == "neither"
    with pytest.raises(ValueError):
        third_party_side("maybe", "A")


def test_score_counts_agreement_and_bias_split() -> None:
    key = [{"item": "R1", "option_1_is": "A", "adjudicator_outcome": "A"},
           {"item": "R2", "option_1_is": "B", "adjudicator_outcome": "A"},
           {"item": "R3", "option_1_is": "A", "adjudicator_outcome": "B"}]
    rows = [{"item": "R1", "component": "taxonomy", "your_choice (1/2/neither)": "1"},   # A: agrees
            {"item": "R2", "component": "taxonomy", "your_choice (1/2/neither)": "1"},   # B: disagrees
            {"item": "R3", "component": "entities", "your_choice (1/2/neither)": "2"}]   # B: agrees
    res = score(rows, key)
    assert res["agreement_with_adjudicator"]["k"] == 2 and res["n_answered"] == 3
    assert res["agreement_when_adjudicator_chose"]["A"]["k"] == 1
    assert res["agreement_when_adjudicator_chose"]["A"]["n"] == 2
    assert res["third_party_sides"] == {"A": 1, "B": 2, "neither": 0}


def test_wilson_interval_bounds() -> None:
    lo, hi = wilson(45, 60)
    assert 0.62 < lo < 0.75 < hi < 0.86
    assert wilson(0, 0) is None


@pytest.mark.skipif(not (DIR / "SAMPLE.json").exists(), reason="sample not generated")
def test_committed_sample_is_blind_and_text_free() -> None:
    sample = json.loads((DIR / "SAMPLE.json").read_text(encoding="utf-8"))
    assert sample["n"] == 60 and len(sample["blinding_key"]) == 60
    with open(DIR / "worksheet.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 60
    header = " ".join(rows[0].keys()).lower()
    assert "adjudicat" not in header and "pass" not in header  # no column reveals who chose what
    sides = [k["option_1_is"] for k in sample["blinding_key"]]
    assert 15 <= sides.count("A") <= 45  # option order is randomised
    for r in rows:
        assert set(r["guideline_section"]) <= set("§0123456789.- ")  # section number only, no rule text
        assert r["your_choice (1/2/neither)"] == ""  # shipped unanswered
