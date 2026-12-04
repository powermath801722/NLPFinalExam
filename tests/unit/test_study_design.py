"""Study-design classifier: design_rules test_cases and sample-size test_examples."""
from __future__ import annotations

import pytest

from nlp.classification.common import analyze_text, load_spec
from nlp.classification.study_design import DesignClassifier

SPEC = load_spec("design_rules")
CASES = SPEC["test_cases"]["cases"]
SS = SPEC["extraction"]["sample_size"]["test_examples"]


@pytest.fixture(scope="module")
def clf():
    return DesignClassifier(SPEC)


def _run(nlp, clf, title, abstract):
    doc = analyze_text(nlp, abstract) if abstract else None
    ss = clf.extract_sample_sizes(doc) if doc else []
    return clf.classify(title or None, doc, sample_matches=ss)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_spec_case(pipeline_nlp, clf, case):
    out = _run(pipeline_nlp, clf, case["title"], case["abstract"])
    if "expected_primary" in case:
        assert out["design_primary"] == case["expected_primary"]
    labels = {x["label"] for x in out["design_labels"]}
    for lab in case.get("expected_labels_include", []):
        assert lab in labels
    for lab in case.get("expected_absent", []):
        assert lab not in labels
    if "expected_confidence" in case:
        assert out["design_confidence"] == case["expected_confidence"]
    if "expected_status" in case:
        assert out["design_status"] == case["expected_status"]


@pytest.mark.parametrize("ex", SS, ids=[f"ss{i}" for i in range(len(SS))])
def test_sample_size_examples(pipeline_nlp, clf, ex):
    doc = analyze_text(pipeline_nlp, ex["text"])
    got = clf.extract_sample_sizes(doc)
    for want in ex["expected"]:
        assert any(g["value"] == want["value"] and g["rule"] == want["rule"]
                   and ("unit" not in want or g["unit"] == want["unit"]) for g in got), (want, got)
    if not ex["expected"]:
        assert got == []
