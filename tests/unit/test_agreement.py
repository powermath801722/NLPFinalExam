"""Unit tests for nlp/evaluation/agreement.py and nlp/evaluation/adjudicate.py (synthetic data only)."""
from __future__ import annotations

import hashlib

import pytest
from nltk.metrics.agreement import AnnotationTask
from nltk.metrics.distance import masi_distance as nltk_masi

from nlp.evaluation import agreement as G
from nlp.evaluation.adjudicate import build_gold, disagreements, item_key, outcome, outcome_summary


@pytest.mark.parametrize("a,b", [({1, 2}, {1, 2, 3, 4}), ({1}, {2}), ({1, 2}, {2, 3}), ({"x"}, {"x"})])
def test_masi_distance_matches_nltk(a, b):
    assert G.masi_distance(a, b) == pytest.approx(nltk_masi(a, b))


def test_masi_distance_two_empty_sets_is_zero():
    assert G.masi_distance(set(), set()) == 0.0


def test_krippendorff_alpha_matches_nltk_on_sets_and_nominal():
    a = [frozenset({"x"}), frozenset({"x", "y"}), frozenset({"z"}), frozenset({"none"}), frozenset({"y"})]
    b = [frozenset({"x"}), frozenset({"y"}), frozenset({"z", "x"}), frozenset({"none"}), frozenset({"x"})]
    ours = G.krippendorff_alpha(a, b, G.masi_distance)["alpha"]
    task = AnnotationTask(data=[("A", i, s) for i, s in enumerate(a)] + [("B", i, s) for i, s in enumerate(b)],
                          distance=nltk_masi)
    assert ours == pytest.approx(task.alpha(), abs=1e-4)
    na = ["s", "q", "s", "r", "q", "s"]
    nb = ["s", "q", "r", "r", "s", "s"]
    task = AnnotationTask(data=[("A", i, s) for i, s in enumerate(na)] + [("B", i, s) for i, s in enumerate(nb)])
    assert G.krippendorff_alpha(na, nb)["alpha"] == pytest.approx(task.alpha(), abs=1e-4)


def test_krippendorff_alpha_undefined_when_one_value():
    assert G.krippendorff_alpha(["s", "s"], ["s", "s"])["alpha"] is None


def test_kappa_with_ci_textbook_case_and_determinism():
    # 2x2 textbook case: p_o 0.70, p_e 0.50 -> kappa 0.40, split over 5 documents of 2 items
    pairs = [("y", "y")] * 35 + [("y", "n")] * 15 + [("n", "y")] * 15 + [("n", "n")] * 35
    docs = [pairs[i:i + 20] for i in range(0, 100, 20)]
    r1 = G.kappa_with_ci(docs, n_boot=200, seed=13)
    r2 = G.kappa_with_ci(docs, n_boot=200, seed=13)
    assert r1["kappa"] == 0.4 and r1["p_observed"] == 0.7 and r1["p_expected"] == 0.5 and r1["n"] == 100
    assert r1 == r2


def test_bootstrap_docs_counts_undefined_resamples():
    docs = [[("a", "a")], [("b", "b")]]
    res = G.bootstrap_docs(docs, G._kappa_stat, n_boot=100, seed=1)
    assert res["n_undefined"] > 0  # resamples with one label only have undefined kappa
    assert res["point"] == 1.0


TEXT = "Alpha beta. Gamma delta e.g. here. Final one."


def _s(start, end, **kw):
    return {"start": start, "end": end, "role": "method", "hedged": False, "negated": False, **kw}


def test_map_sentences_one_to_one_and_merges():
    ref = [_s(0, 11), _s(12, 29), _s(30, 34), _s(35, 45)]
    other = [_s(0, 11), _s(12, 34), _s(35, 45)]  # other merges ref 1 and 2
    mp = G.map_sentences(TEXT, ref, other)
    assert mp["one_to_one"] == [0, None, None, 2]
    assert mp["max_overlap"] == [0, 1, 1, 2]
    assert mp["kinds"]["other_sentence_spans_several_ref_sentences"] == 2


def test_map_sentences_ignores_whitespace_only_overlap():
    ref = [_s(0, 11), _s(12, 45)]
    other = [_s(0, 12), _s(12, 45)]  # other includes the trailing space of sentence 0
    assert G.map_sentences(TEXT, ref, other)["one_to_one"] == [0, 1]


def _rec(rid, ents, tax, design, sents):
    return {"record_id": rid, "text": TEXT, "text_sha256": hashlib.sha256(TEXT.encode()).hexdigest(),
            "title": "t", "guidelines": "guidelines-v1.1", "entities": ents, "taxonomy": tax,
            "study_design": design, "sentences": sents}


def _passes():
    a = [_rec("W1", [[0, 5, "AI_SYSTEM", "x"], [12, 17, "POPULATION", "new:p"]], ["privacy"], "survey",
              [_s(0, 11), _s(12, 34, role="finding", direction="positive"), _s(35, 45)])]
    b = [_rec("W1", [[0, 5, "AI_SYSTEM", "y"], [12, 23, "POPULATION", "new:q"]], ["privacy", "creativity"],
              "qualitative", [_s(0, 11), _s(12, 34, role="finding", direction="null", hedged=True), _s(35, 45)])]
    return a, b


def test_disagreement_queue_covers_every_component():
    a, b = _passes()
    q = disagreements(a, b)
    assert sorted(d["component"] for d in q) == ["entities", "entity_id", "sentence", "study_design", "taxonomy"]
    sent = next(d for d in q if d["component"] == "sentence")
    assert sent["fields"] == ["direction", "hedged"]


def _log(q, overrides):
    decs = []
    for d in q:
        dec = overrides.get(d["component"], d["a"])
        decs.append({**d, "decision": dec})
    return {"decisions": decs, "guidelines_sha256": "0" * 64,
            "label_provenance": "AI-assisted reference labels, not human gold (test)"}


def test_build_gold_applies_decisions_and_refuses_missing_ones():
    a, b = _passes()
    q = disagreements(a, b)
    sent_b = next(d for d in q if d["component"] == "sentence")["b"]
    log = _log(q, {"study_design": "qualitative", "sentence": sent_b})
    gold = build_gold(a, b, log)[0]
    assert gold["study_design"] == "qualitative"
    assert gold["taxonomy"] == ["privacy"]
    assert gold["entities"] == [[0, 5, "AI_SYSTEM", "x"], [12, 17, "POPULATION", "new:p"]]
    assert gold["sentences"][1] == {"start": 12, "end": 34, "role": "finding", "direction": "null",
                                    "hedged": True, "negated": False}
    assert gold["adjudicated"] is True and gold["annotators"] == ["A", "B"]
    log["decisions"] = log["decisions"][1:]
    with pytest.raises(ValueError, match="out of sync"):
        build_gold(a, b, log)


def test_build_gold_rejects_overlapping_decided_spans():
    a, b = _passes()
    q = disagreements(a, b)
    log = _log(q, {"entities": [[12, 17, "POPULATION", "p"], [14, 23, "POPULATION", "q"]]})
    with pytest.raises(ValueError, match="overlapping"):
        build_gold(a, b, log)


def test_outcome_and_summary_count_per_field():
    a, b = _passes()
    q = disagreements(a, b)
    sent = next(d for d in q if d["component"] == "sentence")
    mixed = {**sent["a"], "hedged": True}  # direction from A, hedged from B
    log = _log(q, {"sentence": mixed})
    summ = outcome_summary(log, q)
    assert summ["sentence.direction"] == {"A": 1}
    assert summ["sentence.hedged"] == {"B": 1}
    assert outcome(next(d for d in q if d["component"] == "study_design"), "case_study") == "neither"
    assert item_key(sent) == ("W1", "sentence", 12, 34)
