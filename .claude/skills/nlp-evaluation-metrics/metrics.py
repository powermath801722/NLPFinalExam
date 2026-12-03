"""Plain-Python evaluation helpers for EDUINTEL (no third-party dependencies).

Reference implementation for nlp/evaluation/: class-level P/R/F1 with micro
and macro averages, span-level P/R/F1 (exact and overlap), a confusion matrix,
Cohen's kappa, and a percentile bootstrap CI over documents.

Run `python metrics.py` to execute the self-tests.

Definitions (state them in every report):
  precision = TP / (TP + FP), recall = TP / (TP + FN),
  F1 = 2PR / (P + R); a 0/0 ratio is reported as 0.0 and flagged in "undefined".
  kappa = (p_o - p_e) / (1 - p_e) (Cohen 1960, doi:10.1177/001316446002000104).
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Callable, Hashable, Iterable, Sequence

Span = tuple[int, int, str]  # (start_char, end_char, label)


def _prf(tp: int, fp: int, fn: int) -> dict:
    undefined = []
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    if tp + fp == 0:
        undefined.append("precision")
    if tp + fn == 0:
        undefined.append("recall")
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"p": round(p, 4), "r": round(r, 4), "f": round(f, 4),
            "tp": tp, "fp": fp, "fn": fn, "support": tp + fn, "undefined": undefined}


def classification_prf(gold: Sequence[Hashable], pred: Sequence[Hashable],
                       labels: Iterable[Hashable] | None = None) -> dict:
    """Single-label classification. Returns per-class, micro and macro P/R/F1 and n."""
    if len(gold) != len(pred):
        raise ValueError("gold and pred differ in length")
    labels = sorted(set(labels) if labels is not None else set(gold) | set(pred), key=str)
    per = {}
    for c in labels:
        tp = sum(g == c and p == c for g, p in zip(gold, pred))
        fp = sum(g != c and p == c for g, p in zip(gold, pred))
        fn = sum(g == c and p != c for g, p in zip(gold, pred))
        per[str(c)] = _prf(tp, fp, fn)
    macro_f = sum(v["f"] for v in per.values()) / len(per) if per else 0.0
    acc = sum(g == p for g, p in zip(gold, pred)) / len(gold) if gold else 0.0
    return {"n": len(gold), "accuracy": round(acc, 4), "macro_f": round(macro_f, 4),
            "per_class": per}


def confusion_matrix(gold: Sequence[Hashable], pred: Sequence[Hashable]) -> dict:
    """{gold_label: {pred_label: count}} with every label as row and column."""
    labels = sorted(set(gold) | set(pred), key=str)
    m = {str(g): {str(p): 0 for p in labels} for g in labels}
    for g, p in zip(gold, pred):
        m[str(g)][str(p)] += 1
    return m


def cohen_kappa(a: Sequence[Hashable], b: Sequence[Hashable]) -> dict:
    """Cohen's kappa for two annotators' labels on the same n items."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty label lists")
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    p_e = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    kappa = 1.0 if p_e == 1 else (p_o - p_e) / (1 - p_e)
    return {"n": n, "kappa": round(kappa, 4), "p_observed": round(p_o, 4),
            "p_expected": round(p_e, 4)}


def span_prf(gold_docs: Sequence[Iterable[Span]], pred_docs: Sequence[Iterable[Span]],
             mode: str = "exact") -> dict:
    """Span-level P/R/F1 per label and overall (micro) across documents.

    mode="exact": same start, end and label (what spaCy Scorer.score_spans counts).
    mode="overlap": same label and character overlap; each gold span matches at most once.
    """
    if mode not in ("exact", "overlap"):
        raise ValueError("mode must be 'exact' or 'overlap'")
    counts: dict[str, Counter] = {}
    for gold, pred in zip(gold_docs, pred_docs):
        gold, pred = list(dict.fromkeys(gold)), list(dict.fromkeys(pred))
        used = set()
        for ps in pred:
            hit = None
            for gi, gs in enumerate(gold):
                if gi in used or gs[2] != ps[2]:
                    continue
                if (mode == "exact" and gs[:2] == ps[:2]) or \
                   (mode == "overlap" and ps[0] < gs[1] and gs[0] < ps[1]):
                    hit = gi
                    break
            c = counts.setdefault(ps[2], Counter())
            if hit is None:
                c["fp"] += 1
            else:
                used.add(hit)
                c["tp"] += 1
        for gi, gs in enumerate(gold):
            if gi not in used:
                counts.setdefault(gs[2], Counter())["fn"] += 1
    per = {lab: _prf(c["tp"], c["fp"], c["fn"]) for lab, c in sorted(counts.items())}
    tot = Counter()
    for c in counts.values():
        tot.update(c)
    return {"mode": mode, "n_docs": len(gold_docs),
            "overall": _prf(tot["tp"], tot["fp"], tot["fn"]), "per_label": per}


def bootstrap_ci(items: Sequence, statistic: Callable[[Sequence], float],
                 n_boot: int = 1000, alpha: float = 0.05, seed: int = 13) -> dict:
    """Percentile bootstrap over items (resample DOCUMENTS, not spans or tokens)."""
    if not items:
        raise ValueError("no items")
    rng = random.Random(seed)
    stats = sorted(statistic([items[rng.randrange(len(items))] for _ in items])
                   for _ in range(n_boot))
    lo = stats[int((alpha / 2) * n_boot)]
    hi = stats[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return {"point": round(statistic(items), 4), "lo": round(lo, 4), "hi": round(hi, 4),
            "n": len(items), "n_boot": n_boot, "alpha": alpha, "seed": seed,
            "method": "percentile bootstrap over documents"}


def _self_test() -> None:
    # Classification: hand-checked counts.
    g = ["rct", "survey", "survey", "qual", "rct", "survey"]
    p = ["rct", "survey", "qual", "qual", "survey", "survey"]
    r = classification_prf(g, p)
    assert r["n"] == 6 and r["accuracy"] == round(4 / 6, 4)
    assert r["per_class"]["rct"] == _prf(1, 0, 1)
    assert r["per_class"]["survey"]["p"] == round(2 / 3, 4)
    assert r["per_class"]["qual"]["r"] == 1.0 and r["per_class"]["qual"]["p"] == 0.5
    assert confusion_matrix(g, p)["survey"]["qual"] == 1
    # Kappa: perfect agreement = 1; textbook 2x2 example
    # (a=20 yes/yes, b=5, c=10, d=15 -> p_o=0.70, p_e=0.50, kappa=0.40).
    assert cohen_kappa(["y", "n"], ["y", "n"])["kappa"] == 1.0
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    k = cohen_kappa(a, b)
    assert (k["p_observed"], k["p_expected"], k["kappa"]) == (0.7, 0.5, 0.4), k
    # Spans: exact vs overlap.
    gold = [[(0, 7, "AI_SYSTEM"), (20, 34, "POPULATION")]]
    pred = [[(0, 7, "AI_SYSTEM"), (20, 30, "POPULATION"), (40, 45, "DATASET")]]
    ex, ov = span_prf(gold, pred, "exact"), span_prf(gold, pred, "overlap")
    assert ex["overall"]["tp"] == 1 and ex["overall"]["fp"] == 2 and ex["overall"]["fn"] == 1
    assert ov["overall"]["tp"] == 2 and ov["overall"]["fp"] == 1 and ov["overall"]["fn"] == 0
    assert ex["per_label"]["DATASET"]["undefined"] == ["recall"]
    # Bootstrap is deterministic with a seed and brackets the point estimate.
    acc = lambda pairs: sum(x == y for x, y in pairs) / len(pairs)
    pairs = list(zip(g, p))
    b1, b2 = bootstrap_ci(pairs, acc, n_boot=500), bootstrap_ci(pairs, acc, n_boot=500)
    assert b1 == b2 and b1["lo"] <= b1["point"] <= b1["hi"]
    print("metrics.py self-test: OK")


if __name__ == "__main__":
    _self_test()
