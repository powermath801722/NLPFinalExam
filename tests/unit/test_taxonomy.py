"""Taxonomy classifier: every spec example's ``matcher_expected`` (data/metadata/taxonomy.json)."""
from __future__ import annotations

import pytest

from nlp.classification.common import analyze_text, load_spec
from nlp.classification.taxonomy import TaxonomyClassifier

SPEC = load_spec("taxonomy")
EXAMPLES = [(c["id"], i, e) for c in SPEC["categories"] for i, e in enumerate(c.get("examples", []))]


@pytest.fixture(scope="module")
def clf(lemmatizer):
    return TaxonomyClassifier(SPEC, lemmatizer)


@pytest.mark.parametrize("cat,idx,ex", EXAMPLES, ids=[f"{c}-{i}" for c, i, _ in EXAMPLES])
def test_spec_example(pipeline_nlp, clf, cat, idx, ex):
    doc = analyze_text(pipeline_nlp, ex["text"])
    out = clf.classify(None, doc)
    got = {c["id"]: c["confidence"] for c in out["categories"]}
    assert got == ex["matcher_expected"]


def test_output_is_deterministic_and_sorted(pipeline_nlp, clf):
    doc = analyze_text(pipeline_nlp, EXAMPLES[0][2]["text"])
    a, b = clf.classify(None, doc), clf.classify(None, doc)
    assert a == b
    ids = [c["id"] for c in a["categories"]]
    assert ids == sorted(ids)
    assert a["taxonomy_version"] == SPEC["version"]


def test_empty_text_abstains(pipeline_nlp, clf):
    out = clf.classify(None, None)
    assert out["categories"] == []
