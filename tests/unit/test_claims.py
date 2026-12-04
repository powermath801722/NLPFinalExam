"""Claim analyzer: claim_cues test_cases, record_direction_cases and the interpretation case."""
from __future__ import annotations

import pytest

from nlp.classification.claims import ClaimAnalyzer
from nlp.classification.common import analyze_text, load_spec
from nlp.classification.study_design import DesignClassifier
from nlp.classification.populations import PopulationDetector

SPEC = load_spec("claim_cues")
CASES = SPEC["test_cases"]["cases"]

# Spec inconsistencies reported to the spec owner (Evidence). Each reason is exact.
XFAIL = {
    ("TC14", "role"): "claim_cues finding role has no cue for 'performed worse on ...': 'performed worse' is only a "
                      "finding_direction unfavourable phrase and the finding cue lists do not contain it (owner: Evidence).",
    ("TC14", "direction"): "direction is computed for finding sentences only and TC14 is not assigned finding (see TC14 role).",
    ("TC26", "role"): "positional fallback gives background for i == 0, n == 1 (r < 0.35) but TC26 expects objective; "
                      "'discusses' is not an objective cue (owner: Evidence).",
}


@pytest.fixture(scope="module")
def ca():
    return ClaimAnalyzer(SPEC, load_spec("design_rules"))


def _analyse(nlp, ca, case):
    doc = analyze_text(nlp, case["text"], whole_text_is_one_sentence=True)
    kw = {"design": case["design"]} if case.get("design") else {}
    return doc, ca.analyze_record(doc, **kw)


def _params():
    for c in CASES:
        for k, v in c["expected"].items():
            if k == "note":
                continue
            marks = []
            if (c["id"], k) in XFAIL:
                marks.append(pytest.mark.xfail(strict=True, reason=XFAIL[(c["id"], k)]))
            yield pytest.param(c, k, v, id=f"{c['id']}-{k}", marks=marks)


@pytest.mark.parametrize("case,key,want", list(_params()))
def test_case(pipeline_nlp, ca, case, key, want):
    doc, out = _analyse(pipeline_nlp, ca, case)
    sent, rec = out["sentences"][0], out["record"]
    if key == "measure_type_cues":
        assert sorted({m["type"] for m in sent[key]}) == sorted(want)
    elif key == "population_counts_for_record":
        det = PopulationDetector(load_spec("gap_matrix_spec"))
        r = det.detect_record(None, doc, [sent["role"]])
        assert (len(r["populations"]) > 0) == want
    elif key in ("sample_sizes", "n_band"):
        dc = DesignClassifier(load_spec("design_rules"))
        ss = dc.extract_sample_sizes(doc)
        if key == "sample_sizes":
            assert [(m["value"], m["unit"]) for m in ss if m["unit_family"] == "human_participants"] == \
                   [(w["n"], w["unit"]) for w in want]
        else:
            from nlp.classification.claims import n_band
            assert n_band(max(m["value"] for m in ss), "empirical") == want
    elif key in sent:
        assert sent[key] == want
    else:
        assert rec[key] == want


@pytest.mark.parametrize("case", SPEC["test_cases"]["record_direction_cases"],
                         ids=lambda c: "-".join(c["sentence_directions"]) or "empty")
def test_record_direction(case):
    assert ClaimAnalyzer.record_direction(case["sentence_directions"]) == case["expected"]


def test_interpretation_direction_differs_flag(pipeline_nlp, ca):
    text = ("Results showed no significant difference between groups. "
            "These results suggest that the tool improves learning.")
    doc = analyze_text(pipeline_nlp, text)
    out = ca.analyze_record(doc)
    assert out["record"]["record_direction"] == "null"
    assert "interpretation_direction_differs" in out["record"]["record_flags"]


def test_no_forbidden_fields(pipeline_nlp, ca):
    doc = analyze_text(pipeline_nlp, "Results showed that the tool significantly improved scores (p < .01).")
    out = ca.analyze_record(doc)
    blob = repr(out).lower()
    for bad in ("quality_score", "certainty", "effect_size", "evidence_score", "risk_of_bias"):
        assert bad not in blob
