"""Plain-Python evaluation metrics for EDUINTEL (standard library only).

Derived from the tested reference implementation in
``.claude/skills/nlp-evaluation-metrics/metrics.py`` and extended with
micro/macro span averages, label restriction, multi-label scores, per-label
kappa and a pooled-count bootstrap. Every function is deterministic and
returns JSON-serialisable built-ins (dict, list, str, int, float, bool, None).

Definitions (state them in every report):

* precision = TP / (TP + FP); recall = TP / (TP + FN); F1 = 2PR / (P + R).
  A 0/0 ratio is reported as 0.0 and named in the ``"undefined"`` list.
* micro average: P/R/F1 from counts pooled over all labels.
* macro average: unweighted mean of per-label P, R and F1.
* kappa = (p_o - p_e) / (1 - p_e) (Cohen 1960,
  https://doi.org/10.1177/001316446002000104). Undefined (``None``) when
  p_e == 1, i.e. both annotators used one and the same label for every item.
* bootstrap: percentile interval over resampled DOCUMENTS with a fixed seed.

All floats are rounded to 4 decimals at the point of return.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from typing import Callable, Hashable, Iterable, Sequence

Span = tuple[int, int, str]  # (start_char, end_char, label); end exclusive

ROUND = 4


def _r(x: float) -> float:
    return round(float(x), ROUND)


def _raw_prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    """Unrounded (p, r, f); used for averages so rounding never accumulates."""
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def prf_from_counts(tp: int, fp: int, fn: int) -> dict:
    """P/R/F1 from raw counts.

    Returns ``{"p", "r", "f", "tp", "fp", "fn", "support", "n_pred", "undefined"}``
    where ``support`` = TP + FN (gold count) and ``n_pred`` = TP + FP.
    """
    if min(tp, fp, fn) < 0:
        raise ValueError(f"negative count: tp={tp} fp={fp} fn={fn}")
    undefined: list[str] = []
    p, r, f = _raw_prf(tp, fp, fn)
    if tp + fp == 0:
        undefined.append("precision")
    if tp + fn == 0:
        undefined.append("recall")
    return {"p": _r(p), "r": _r(r), "f": _r(f), "tp": tp, "fp": fp, "fn": fn,
            "support": tp + fn, "n_pred": tp + fp, "undefined": undefined}


def _averages(per: dict[str, dict]) -> dict:
    """Micro (pooled counts) and macro (unweighted mean) over per-label results."""
    tp = sum(v["tp"] for v in per.values())
    fp = sum(v["fp"] for v in per.values())
    fn = sum(v["fn"] for v in per.values())
    k = len(per)
    raw = [_raw_prf(v["tp"], v["fp"], v["fn"]) for v in per.values()]
    macro = {"p": _r(sum(x[0] for x in raw) / k) if k else 0.0,
             "r": _r(sum(x[1] for x in raw) / k) if k else 0.0,
             "f": _r(sum(x[2] for x in raw) / k) if k else 0.0,
             "n_labels": k}
    return {"micro": prf_from_counts(tp, fp, fn), "macro": macro}


# --------------------------------------------------------------------------- spans


def match_spans(gold: Iterable[Span], pred: Iterable[Span], mode: str = "exact"
                ) -> tuple[list[tuple[Span, Span]], list[Span], list[Span]]:
    """Match predicted to gold spans in ONE document.

    mode="exact": same start, end and label (what spaCy ``Scorer.score_spans`` counts).
    mode="overlap": same label and at least one shared character; each gold span
    is matched at most once, preferring the largest character overlap, then the
    earliest gold span (deterministic).

    Returns ``(matches, false_positives, false_negatives)`` with matches as
    ``(gold_span, pred_span)`` pairs. Duplicate spans are counted once.
    """
    if mode not in ("exact", "overlap"):
        raise ValueError("mode must be 'exact' or 'overlap'")
    g = sorted(set(_check_span(s) for s in gold))
    p = sorted(set(_check_span(s) for s in pred))
    used: set[int] = set()
    matches: list[tuple[Span, Span]] = []
    fps: list[Span] = []
    for ps in p:
        best, best_ov = None, 0
        for gi, gs in enumerate(g):
            if gi in used or gs[2] != ps[2]:
                continue
            if mode == "exact":
                if gs[:2] == ps[:2]:
                    best = gi
                    break
            else:
                ov = min(gs[1], ps[1]) - max(gs[0], ps[0])
                if ov > best_ov:
                    best, best_ov = gi, ov
        if best is None:
            fps.append(ps)
        else:
            used.add(best)
            matches.append((g[best], ps))
    fns = [gs for gi, gs in enumerate(g) if gi not in used]
    return matches, fps, fns


def _check_span(s: Sequence) -> Span:
    if len(s) != 3:
        raise ValueError(f"span must be (start, end, label): {s!r}")
    start, end, label = int(s[0]), int(s[1]), str(s[2])
    if start < 0 or end <= start:
        raise ValueError(f"invalid span offsets: {s!r}")
    return (start, end, label)


def span_prf(gold_docs: Sequence[Iterable[Span]], pred_docs: Sequence[Iterable[Span]],
             mode: str = "exact", labels: Iterable[str] | None = None) -> dict:
    """Span-level P/R/F1 per label, micro and macro, across documents.

    ``labels`` restricts scoring to the label types the gold standard covers;
    predicted spans of other labels are ignored (and counted in
    ``"ignored_pred_spans"``), which avoids un-annotated types such as CARDINAL
    becoming false positives. Labels listed but absent from both gold and
    prediction are reported with zero counts.
    """
    if len(gold_docs) != len(pred_docs):
        raise ValueError(f"{len(gold_docs)} gold docs but {len(pred_docs)} pred docs")
    keep = set(labels) if labels is not None else None
    counts: dict[str, Counter] = {lab: Counter() for lab in (keep or ())}
    ignored = 0
    for gold, pred in zip(gold_docs, pred_docs):
        gold, pred = list(gold), list(pred)
        if keep is not None:
            n_before = len(set(map(tuple, pred)))
            gold = [s for s in gold if s[2] in keep]
            pred = [s for s in pred if s[2] in keep]
            ignored += n_before - len(set(map(tuple, pred)))
        m, fps, fns = match_spans(gold, pred, mode)
        for gs, _ in m:
            counts.setdefault(gs[2], Counter())["tp"] += 1
        for s in fps:
            counts.setdefault(s[2], Counter())["fp"] += 1
        for s in fns:
            counts.setdefault(s[2], Counter())["fn"] += 1
    per = {lab: prf_from_counts(c["tp"], c["fp"], c["fn"]) for lab, c in sorted(counts.items())}
    av = _averages(per)
    return {"mode": mode, "n_docs": len(gold_docs), "overall": av["micro"],
            "micro": av["micro"], "macro": av["macro"], "per_label": per,
            "ignored_pred_spans": ignored}


# --------------------------------------------------------------- classification


def classification_prf(gold: Sequence[Hashable], pred: Sequence[Hashable],
                       labels: Iterable[Hashable] | None = None) -> dict:
    """Single-label classification: per-class, micro and macro P/R/F1, accuracy, n.

    ``labels`` fixes the class list (classes never seen still get a zero row).
    For single-label data scored over every class, micro P = R = F1 = accuracy.
    """
    if len(gold) != len(pred):
        raise ValueError(f"gold ({len(gold)}) and pred ({len(pred)}) differ in length")
    labs = sorted({str(x) for x in labels} if labels is not None
                  else {str(x) for x in gold} | {str(x) for x in pred})
    g, p = [str(x) for x in gold], [str(x) for x in pred]
    per = {}
    for c in labs:
        tp = sum(a == c and b == c for a, b in zip(g, p))
        fp = sum(a != c and b == c for a, b in zip(g, p))
        fn = sum(a == c and b != c for a, b in zip(g, p))
        per[c] = prf_from_counts(tp, fp, fn)
    av = _averages(per)
    acc = sum(a == b for a, b in zip(g, p)) / len(g) if g else 0.0
    return {"n": len(g), "accuracy": _r(acc), "micro": av["micro"], "macro": av["macro"],
            "macro_f": av["macro"]["f"], "per_class": per}


def confusion_matrix(gold: Sequence[Hashable], pred: Sequence[Hashable],
                     labels: Iterable[Hashable] | None = None) -> dict:
    """Confusion matrix with rows = gold, columns = predicted.

    Returns ``{"labels": [...], "matrix": [[int]], "by_label": {gold: {pred: n}}}``.
    Any label seen in the data is added to ``labels`` so no count is lost.
    """
    if len(gold) != len(pred):
        raise ValueError(f"gold ({len(gold)}) and pred ({len(pred)}) differ in length")
    g, p = [str(x) for x in gold], [str(x) for x in pred]
    labs = sorted(({str(x) for x in labels} if labels is not None else set()) | set(g) | set(p))
    idx = {lab: i for i, lab in enumerate(labs)}
    m = [[0] * len(labs) for _ in labs]
    for a, b in zip(g, p):
        m[idx[a]][idx[b]] += 1
    by = {a: {b: m[idx[a]][idx[b]] for b in labs} for a in labs}
    return {"labels": labs, "matrix": m, "by_label": by, "rows": "gold", "columns": "predicted"}


def multilabel_prf(gold: Sequence[Iterable[Hashable]], pred: Sequence[Iterable[Hashable]],
                   labels: Iterable[Hashable] | None = None) -> dict:
    """Multi-label P/R/F1 per class, micro and macro, plus Hamming loss.

    Each item is a set of labels; an empty set means "no label" (gold 'none' or
    a system abstention). Reported extras: subset (exact-set) accuracy, label
    cardinality for gold and prediction, and the number of empty gold and pred sets.
    """
    if len(gold) != len(pred):
        raise ValueError(f"gold ({len(gold)}) and pred ({len(pred)}) differ in length")
    gs = [frozenset(str(x) for x in s) for s in gold]
    ps = [frozenset(str(x) for x in s) for s in pred]
    labs = sorted({str(x) for x in labels} if labels is not None
                  else set().union(*gs, *ps) if gs else set())
    per = {}
    for c in labs:
        tp = sum(c in a and c in b for a, b in zip(gs, ps))
        fp = sum(c not in a and c in b for a, b in zip(gs, ps))
        fn = sum(c in a and c not in b for a, b in zip(gs, ps))
        per[c] = prf_from_counts(tp, fp, fn)
    av = _averages(per)
    n = len(gs)
    lab_set = set(labs)
    wrong = sum(len((a ^ b) & lab_set) for a, b in zip(gs, ps))
    return {"n": n, "micro": av["micro"], "macro": av["macro"], "per_class": per,
            "hamming_loss": _r(wrong / (n * len(labs))) if n and labs else 0.0,
            "subset_accuracy": _r(sum(a == b for a, b in zip(gs, ps)) / n) if n else 0.0,
            "cardinality_gold": _r(sum(len(a) for a in gs) / n) if n else 0.0,
            "cardinality_pred": _r(sum(len(b) for b in ps) / n) if n else 0.0,
            "n_empty_gold": sum(not a for a in gs), "n_empty_pred": sum(not b for b in ps)}


# --------------------------------------------------------------------- agreement


def cohen_kappa(a: Sequence[Hashable], b: Sequence[Hashable]) -> dict:
    """Cohen's kappa for two annotators' labels on the same n items (pre-adjudication).

    Returns ``{"n", "kappa", "p_observed", "p_expected", "undefined"}``; ``kappa``
    is ``None`` and ``undefined`` True when p_e == 1.
    """
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty label lists")
    n = len(a)
    sa, sb = [str(x) for x in a], [str(x) for x in b]
    p_o = sum(x == y for x, y in zip(sa, sb)) / n
    ca, cb = Counter(sa), Counter(sb)
    p_e = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if math.isclose(p_e, 1.0):
        return {"n": n, "kappa": None, "p_observed": _r(p_o), "p_expected": _r(p_e),
                "undefined": True}
    return {"n": n, "kappa": _r((p_o - p_e) / (1 - p_e)), "p_observed": _r(p_o),
            "p_expected": _r(p_e), "undefined": False}


def multilabel_kappa(a: Sequence[Iterable[Hashable]], b: Sequence[Iterable[Hashable]],
                     labels: Iterable[Hashable]) -> dict:
    """Per-label yes/no Cohen's kappa for multi-label annotation (one entry per label)."""
    sa = [frozenset(str(x) for x in s) for s in a]
    sb = [frozenset(str(x) for x in s) for s in b]
    return {str(c): cohen_kappa([str(c) in x for x in sa], [str(c) in y for y in sb])
            for c in sorted(str(x) for x in labels)}


def span_agreement(a_docs: Sequence[Iterable[Span]], b_docs: Sequence[Iterable[Span]],
                   labels: Iterable[str] | None = None) -> dict:
    """Pairwise span F1 between two annotators (symmetric in F1), exact and overlap."""
    labs = list(labels) if labels is not None else None
    ex = span_prf(a_docs, b_docs, "exact", labs)
    ov = span_prf(a_docs, b_docs, "overlap", labs)
    return {"n_docs": len(a_docs), "exact_f": ex["micro"]["f"], "overlap_f": ov["micro"]["f"],
            "n_spans_a": ex["micro"]["support"], "n_spans_b": ex["micro"]["n_pred"],
            "per_label_exact_f": {k: v["f"] for k, v in ex["per_label"].items()}}


# --------------------------------------------------------------------- bootstrap


def bootstrap_ci(items: Sequence, statistic: Callable[[Sequence], float],
                 n_boot: int = 1000, alpha: float = 0.05, seed: int = 13) -> dict:
    """Percentile bootstrap CI; ``items`` must be DOCUMENTS (not spans or sentences).

    Draws ``n_boot`` resamples of size len(items) with replacement using
    ``random.Random(seed)``, sorts the statistics and takes the order statistics
    at indices floor(alpha/2 * n_boot) and n_boot - 1 - floor(alpha/2 * n_boot)
    (symmetric nearest-rank percentiles). Deterministic for a given seed.
    """
    if not items:
        raise ValueError("no items to bootstrap")
    if n_boot < 2 or not 0 < alpha < 1:
        raise ValueError("need n_boot >= 2 and 0 < alpha < 1")
    rng = random.Random(seed)
    n = len(items)
    stats = sorted(float(statistic([items[rng.randrange(n)] for _ in range(n)]))
                   for _ in range(n_boot))
    k = int(math.floor(alpha / 2 * n_boot))
    return {"point": _r(statistic(items)), "lo": _r(stats[k]), "hi": _r(stats[n_boot - 1 - k]),
            "n": n, "n_boot": n_boot, "alpha": alpha, "seed": seed,
            "method": "percentile bootstrap over documents"}


def pooled_f(doc_counts: Sequence[Sequence[int]]) -> float:
    """Micro F1 from per-document (tp, fp, fn) triples; use as a bootstrap statistic."""
    tp = sum(c[0] for c in doc_counts)
    fp = sum(c[1] for c in doc_counts)
    fn = sum(c[2] for c in doc_counts)
    return prf_from_counts(tp, fp, fn)["f"]
