"""TF-IDF distinctive terms per category and per publication period (``tfidf.json``).

Each group (a category, or a period) is one pseudo-document: the summed term counts of its
records. Terms are then scored with TF-IDF across the groups (sublinear tf, smoothed idf), so a
high score means the term is *characteristic of that group relative to the other groups*, not
that it is frequent or important. Exploratory vocabulary description, not evidence.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfTransformer

from nlp.advanced.matrix import CorpusMatrix

TOP_N = 20
PERIODS: tuple[tuple[str, int, int], ...] = (
    ("2015-2019", 2015, 2019), ("2020-2022", 2020, 2022), ("2023", 2023, 2023),
    ("2024", 2024, 2024), ("2025", 2025, 2025), ("2026", 2026, 2026))


def _group_terms(m: CorpusMatrix, groups: Mapping[str, Sequence[int]], top_n: int,
                 min_group_docs: int) -> list[dict[str, Any]]:
    keys = sorted(groups)
    rows = []
    for key in keys:
        idx = list(groups[key])
        rows.append(sparse.csr_matrix(m.counts[idx].sum(axis=0)) if idx else sparse.csr_matrix((1, m.counts.shape[1])))
    g = sparse.vstack(rows).tocsr()
    t = TfidfTransformer(sublinear_tf=True, smooth_idf=True).fit_transform(g).tocsr()
    out = []
    for r, key in enumerate(keys):
        n_docs = len(groups[key])
        terms: list[dict[str, Any]] = []
        if n_docs >= min_group_docs:
            row = t[r].toarray().ravel()
            top = sorted(np.nonzero(row)[0], key=lambda j: (-round(float(row[j]), 6), m.vocab[j]))[:top_n]
            terms = [{"term": m.vocab[j], "score": round(float(row[j]), 4)} for j in top]
        out.append({"key": key, "n_docs": n_docs, "terms": terms})
    return out


def tfidf_data(m: CorpusMatrix, rows: Sequence[Mapping[str, Any]], *, top_n: int = TOP_N,
               min_group_docs: int = 10) -> dict[str, Any]:
    """Build the ``tfidf.json`` payload. ``rows`` align with ``m.ids`` (keys: ``categories``, ``year``)."""
    cat_groups: dict[str, list[int]] = {}
    per_groups: dict[str, list[int]] = {}
    for i, r in enumerate(rows):
        for c in r["categories"]:
            cat_groups.setdefault(c, []).append(i)
        for key, lo, hi in PERIODS:
            if r["year"] is not None and lo <= r["year"] <= hi:
                per_groups.setdefault(key, []).append(i)
    return {
        "params": {"min_df": m.params["min_df"], "max_df": m.params["max_df"],
                   "ngram_range": m.params["ngram_range"], "top_n": top_n},
        "periods": [{"key": k, "from_year": lo, "to_year": hi} for k, lo, hi in PERIODS],
        "by_category": _group_terms(m, cat_groups, top_n, min_group_docs),
        "by_period": _group_terms(m, per_groups, top_n, min_group_docs),
        "caption": ("Terms that are characteristic of each group relative to the other groups "
                    "(TF-IDF over group pseudo-documents; exploratory). A record can appear in several "
                    "categories. Term scores describe vocabulary, not importance or effectiveness; "
                    "2026 is a partial year."),
    }
