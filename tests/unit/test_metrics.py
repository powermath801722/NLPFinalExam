"""Unit tests for nlp/evaluation/metrics.py (hand-checked values and library cross-checks)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp.evaluation import metrics as M  # noqa: E402

# Synthetic study-design example from knowledge/nlp-evaluator/classification-metrics.md
Y_TRUE = ["rct", "survey", "qualitative", "survey", "rct", "review", "survey", "qualitative", "quasi", "survey"]
Y_PRED = ["rct", "survey", "survey", "survey", "quasi", "review", "survey", "qualitative", "quasi", "qualitative"]
DESIGN_LABELS = ["rct", "quasi", "survey", "qualitative", "review"]


# ------------------------------------------------------------------ prf_from_counts

def test_prf_from_counts_values():
    r = M.prf_from_counts(2, 1, 1)
    assert (r["p"], r["r"], r["f"]) == (0.6667, 0.6667, 0.6667)
    assert r["support"] == 3 and r["n_pred"] == 3 and r["undefined"] == []


def test_prf_from_counts_zero_denominators_flagged():
    r = M.prf_from_counts(0, 0, 0)
    assert (r["p"], r["r"], r["f"]) == (0.0, 0.0, 0.0)
    assert r["undefined"] == ["precision", "recall"]


def test_prf_from_counts_rejects_negative():
    with pytest.raises(ValueError):
        M.prf_from_counts(-1, 0, 0)


# -------------------------------------------------------------------- classification

def test_classification_matches_knowledge_note_values():
    r = M.classification_prf(Y_TRUE, Y_PRED, DESIGN_LABELS)
    assert r["n"] == 10 and r["accuracy"] == 0.7
    assert r["micro"]["f"] == 0.7  # single-label, all classes: micro F = accuracy
    assert (r["macro"]["p"], r["macro"]["r"], r["macro"]["f"]) == (0.75, 0.75, 0.7167)
    assert r["per_class"]["rct"]["p"] == 1.0 and r["per_class"]["rct"]["r"] == 0.5
    assert r["per_class"]["rct"]["support"] == 2


def test_classification_matches_sklearn():
    sk = pytest.importorskip("sklearn.metrics", reason="scikit-learn not installed")
    r = M.classification_prf(Y_TRUE, Y_PRED, DESIGN_LABELS)
    p, rc, f, s = sk.precision_recall_fscore_support(Y_TRUE, Y_PRED, labels=DESIGN_LABELS, zero_division=0)
    for i, lab in enumerate(DESIGN_LABELS):
        assert r["per_class"][lab]["p"] == round(p[i], 4)
        assert r["per_class"][lab]["r"] == round(rc[i], 4)
        assert r["per_class"][lab]["f"] == round(f[i], 4)
        assert r["per_class"][lab]["support"] == s[i]
    macro = sk.precision_recall_fscore_support(Y_TRUE, Y_PRED, labels=DESIGN_LABELS, average="macro",
                                               zero_division=0)
    assert r["macro"]["f"] == round(macro[2], 4)


def test_classification_fixed_label_list_keeps_unseen_class():
    r = M.classification_prf(["a", "a"], ["a", "a"], ["a", "b"])
    assert r["per_class"]["b"]["support"] == 0 and r["per_class"]["b"]["undefined"] == ["precision", "recall"]
    assert r["macro"]["f"] == 0.5  # unseen class counts as 0 in the unweighted mean


def test_classification_length_mismatch_raises():
    with pytest.raises(ValueError):
        M.classification_prf(["a"], ["a", "b"])


def test_confusion_matrix_rows_gold_columns_pred():
    cm = M.confusion_matrix(Y_TRUE, Y_PRED, DESIGN_LABELS)
    assert cm["labels"] == sorted(DESIGN_LABELS)
    assert cm["by_label"]["rct"]["quasi"] == 1 and cm["by_label"]["survey"]["qualitative"] == 1
    assert cm["by_label"]["qualitative"]["survey"] == 1
    assert sum(map(sum, cm["matrix"])) == 10
    sk = pytest.importorskip("sklearn.metrics", reason="scikit-learn not installed")
    assert cm["matrix"] == sk.confusion_matrix(Y_TRUE, Y_PRED, labels=cm["labels"]).tolist()


def test_confusion_matrix_adds_unlisted_labels():
    cm = M.confusion_matrix(["a"], ["zzz"], ["a"])
    assert cm["labels"] == ["a", "zzz"] and cm["by_label"]["a"]["zzz"] == 1


# ---------------------------------------------------------------------- multi-label

def test_multilabel_hand_checked():
    gold = [{"a", "b"}, {"a"}, set()]
    pred = [{"a"}, {"a", "c"}, set()]
    r = M.multilabel_prf(gold, pred, ["a", "b", "c"])
    assert r["per_class"]["a"]["tp"] == 2 and r["per_class"]["b"]["fn"] == 1 and r["per_class"]["c"]["fp"] == 1
    assert r["micro"]["p"] == 0.6667 and r["micro"]["r"] == 0.6667
    assert r["hamming_loss"] == round(2 / 9, 4)
    assert r["subset_accuracy"] == round(1 / 3, 4)
    assert r["n_empty_gold"] == 1 and r["n_empty_pred"] == 1
    assert r["cardinality_gold"] == 1.0 and r["cardinality_pred"] == 1.0


def test_multilabel_matches_sklearn():
    pre = pytest.importorskip("sklearn.preprocessing", reason="scikit-learn not installed")
    sk = pytest.importorskip("sklearn.metrics", reason="scikit-learn not installed")
    labels = ["assessment", "ethics", "feedback", "writing"]
    gold = [{"assessment"}, {"ethics", "writing"}, {"feedback"}, {"writing"}, set(), {"assessment", "feedback"}]
    pred = [{"assessment", "ethics"}, {"ethics"}, {"feedback"}, set(), {"writing"}, {"assessment"}]
    mlb = pre.MultiLabelBinarizer(classes=labels)
    yt, yp = mlb.fit_transform(gold), mlb.transform(pred)
    r = M.multilabel_prf(gold, pred, labels)
    for avg in ("micro", "macro"):
        p, rc, f, _ = sk.precision_recall_fscore_support(yt, yp, average=avg, zero_division=0)
        assert (r[avg]["p"], r[avg]["r"], r[avg]["f"]) == (round(p, 4), round(rc, 4), round(f, 4))
    assert r["hamming_loss"] == round(sk.hamming_loss(yt, yp), 4)


# --------------------------------------------------------------------------- spans

def test_span_exact_vs_overlap_skill_case():
    gold = [[(0, 7, "AI_SYSTEM"), (20, 34, "POPULATION")]]
    pred = [[(0, 7, "AI_SYSTEM"), (20, 30, "POPULATION"), (40, 45, "DATASET")]]
    ex, ov = M.span_prf(gold, pred, "exact"), M.span_prf(gold, pred, "overlap")
    assert (ex["micro"]["tp"], ex["micro"]["fp"], ex["micro"]["fn"]) == (1, 2, 1)
    assert (ov["micro"]["tp"], ov["micro"]["fp"], ov["micro"]["fn"]) == (2, 1, 0)
    assert ex["per_label"]["DATASET"]["undefined"] == ["recall"]
    assert ex["overall"] == ex["micro"]


def test_span_macro_is_mean_of_labels():
    gold = [[(0, 3, "A"), (5, 8, "B")]]
    pred = [[(0, 3, "A")]]
    r = M.span_prf(gold, pred, "exact")
    assert r["per_label"]["A"]["f"] == 1.0 and r["per_label"]["B"]["f"] == 0.0
    assert r["macro"]["f"] == 0.5 and r["micro"]["f"] == 0.6667


def test_span_label_restriction_ignores_unannotated_types():
    gold = [[(0, 7, "AI_SYSTEM"), (19, 33, "POPULATION")]]
    pred = [[(0, 7, "AI_SYSTEM"), (15, 33, "POPULATION"), (37, 41, "GPE")]]
    r = M.span_prf(gold, pred, "exact", labels=["AI_SYSTEM", "POPULATION", "DATASET"])
    assert "GPE" not in r["per_label"] and r["ignored_pred_spans"] == 1
    assert r["per_label"]["DATASET"]["support"] == 0  # listed label reported even with zero counts
    assert r["micro"]["f"] == 0.5


def test_span_exact_agrees_with_spacy_scorer():
    spacy = pytest.importorskip("spacy", reason="spaCy not installed")
    from spacy.scorer import Scorer
    from spacy.training import Example
    nlp = spacy.blank("en")
    doc = nlp("ChatGPT helped 214 undergraduates in Ohio.")
    doc.ents = [doc.char_span(0, 7, label="AI_SYSTEM"), doc.char_span(15, 33, label="POPULATION"),
                doc.char_span(37, 41, label="GPE")]
    gold = {"entities": [(0, 7, "AI_SYSTEM"), (19, 33, "POPULATION")]}
    s = Scorer.score_spans([Example.from_dict(doc, gold)], "ents")
    pred = [[(e.start_char, e.end_char, e.label_) for e in doc.ents]]
    r = M.span_prf([gold["entities"]], pred, "exact")
    assert r["micro"]["p"] == round(s["ents_p"], 4)
    assert r["micro"]["r"] == round(s["ents_r"], 4)
    assert r["micro"]["f"] == round(s["ents_f"], 4) == 0.4
    assert M.span_prf([gold["entities"]], pred, "overlap")["micro"]["f"] == 0.8


def test_overlap_prefers_largest_overlap_and_matches_gold_once():
    gold = [(0, 10, "X"), (12, 20, "X")]
    pred = [(8, 19, "X"), (0, 4, "X")]
    m, fp, fn = M.match_spans(gold, pred, "overlap")
    # (0,4) matches (0,10); (8,19) overlaps (0,10) by 2 and (12,20) by 7 -> (12,20)
    assert sorted(m) == [((0, 10, "X"), (0, 4, "X")), ((12, 20, "X"), (8, 19, "X"))]
    assert fp == [] and fn == []
    m2, fp2, _ = M.match_spans([(0, 10, "X")], [(0, 5, "X"), (5, 10, "X")], "overlap")
    assert len(m2) == 1 and len(fp2) == 1


def test_overlap_requires_same_label_and_shared_char():
    m, fp, fn = M.match_spans([(0, 5, "A")], [(5, 9, "A"), (0, 5, "B")], "overlap")
    assert m == [] and len(fp) == 2 and fn == [(0, 5, "A")]


def test_duplicate_spans_counted_once_and_invalid_rejected():
    r = M.span_prf([[(0, 3, "A")]], [[(0, 3, "A"), (0, 3, "A")]])
    assert r["micro"]["fp"] == 0 and r["micro"]["tp"] == 1
    with pytest.raises(ValueError):
        M.span_prf([[(3, 3, "A")]], [[]])
    with pytest.raises(ValueError):
        M.span_prf([[]], [])
    with pytest.raises(ValueError):
        M.span_prf([[]], [[]], mode="lenient")


# ------------------------------------------------------------------------- kappa

def test_kappa_textbook_2x2():
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    k = M.cohen_kappa(a, b)
    assert (k["p_observed"], k["p_expected"], k["kappa"], k["n"]) == (0.7, 0.5, 0.4, 50)


def test_kappa_knowledge_note_example_and_sklearn():
    a1 = ["rct", "survey", "qualitative", "survey", "rct", "review", "survey", "qualitative", "quasi", "survey"]
    a2 = ["rct", "survey", "survey", "survey", "quasi", "review", "survey", "qualitative", "rct", "survey"]
    k = M.cohen_kappa(a1, a2)
    assert (k["p_observed"], k["p_expected"], k["kappa"]) == (0.7, 0.28, 0.5833)
    sk = pytest.importorskip("sklearn.metrics", reason="scikit-learn not installed")
    assert k["kappa"] == round(sk.cohen_kappa_score(a1, a2), 4)
    assert M.cohen_kappa(a2, a1)["kappa"] == k["kappa"]  # symmetric


def test_kappa_undefined_when_single_shared_label():
    k = M.cohen_kappa(["x", "x"], ["x", "x"])
    assert k["kappa"] is None and k["undefined"] is True and k["p_observed"] == 1.0
    with pytest.raises(ValueError):
        M.cohen_kappa([], [])


def test_multilabel_kappa_per_label():
    r = M.multilabel_kappa([{"a"}, {"b"}, {"a", "b"}, set()], [{"a"}, {"b"}, {"a"}, set()], ["b", "a"])
    assert list(r) == ["a", "b"]
    assert r["a"]["kappa"] == 1.0 and r["b"]["p_observed"] == 0.75


def test_span_agreement_symmetric_f():
    a = [[(0, 7, "AI_SYSTEM"), (19, 33, "POPULATION")]]
    b = [[(0, 7, "AI_SYSTEM"), (15, 33, "POPULATION")]]
    ab, ba = M.span_agreement(a, b), M.span_agreement(b, a)
    assert (ab["exact_f"], ab["overlap_f"]) == (0.5, 1.0)
    assert (ab["exact_f"], ab["overlap_f"]) == (ba["exact_f"], ba["overlap_f"])


# ---------------------------------------------------------------------- bootstrap

def test_bootstrap_deterministic_and_brackets_point():
    pairs = list(zip(Y_TRUE, Y_PRED))
    acc = lambda items: sum(x == y for x, y in items) / len(items)
    b1 = M.bootstrap_ci(pairs, acc, n_boot=500, seed=13)
    b2 = M.bootstrap_ci(pairs, acc, n_boot=500, seed=13)
    assert b1 == b2
    assert b1["lo"] <= b1["point"] == 0.7 <= b1["hi"]
    assert b1["n"] == 10 and b1["method"] == "percentile bootstrap over documents"
    assert b1["seed"] == 13 and b1["n_boot"] == 500


def test_bootstrap_constant_statistic_gives_degenerate_interval():
    b = M.bootstrap_ci([1, 1, 1], lambda xs: sum(xs) / len(xs), n_boot=100)
    assert (b["lo"], b["point"], b["hi"]) == (1.0, 1.0, 1.0)


def test_bootstrap_percentile_indices_symmetric():
    # statistic = the single resampled value, items 0..99 -> lo/hi are order statistics
    b = M.bootstrap_ci(list(range(100)), lambda xs: xs[0], n_boot=1000, seed=1)
    assert 0 <= b["lo"] < 10 and 90 < b["hi"] <= 99


def test_bootstrap_rejects_empty_and_bad_params():
    with pytest.raises(ValueError):
        M.bootstrap_ci([], len)
    with pytest.raises(ValueError):
        M.bootstrap_ci([1], len, n_boot=1)


def test_pooled_f_pools_counts_not_mean_of_docs():
    docs = [(1, 0, 0), (0, 1, 1)]
    assert M.pooled_f(docs) == 0.5  # pooled: P = 1/2, R = 1/2
    # pooled F (P 0.9, R 9/19 -> 0.6207) differs from the mean of per-doc F ((0.9474 + 0) / 2 = 0.4737)
    assert M.pooled_f([(9, 1, 0), (0, 0, 10)]) == 0.6207
    assert M.pooled_f([(9, 1, 0), (0, 0, 10)]) == M.prf_from_counts(9, 1, 10)["f"]


def test_outputs_are_json_serialisable_and_stable():
    r = {"c": M.classification_prf(Y_TRUE, Y_PRED), "cm": M.confusion_matrix(Y_TRUE, Y_PRED),
         "s": M.span_prf([[(0, 1, "A")]], [[(0, 1, "A")]]),
         "m": M.multilabel_prf([{"a"}], [{"a"}]), "k": M.cohen_kappa(["a", "b"], ["a", "a"])}
    s1 = json.dumps(r, sort_keys=True)
    assert s1 == json.dumps(json.loads(s1), sort_keys=True)
