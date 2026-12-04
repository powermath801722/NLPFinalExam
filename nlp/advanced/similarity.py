"""Top-k most similar records by TF-IDF cosine (shown in the record view as ``similar``).

Descriptive text similarity only: it says two abstracts use similar words, not that their
findings agree. Ties are broken by record id, so output is deterministic.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfTransformer

from nlp.advanced.matrix import CorpusMatrix

TOP_K = 5
CHUNK = 400


def top_similar(m: CorpusMatrix, k: int = TOP_K, min_score: float = 0.05) -> dict[str, list[dict[str, float | str]]]:
    """``{record_id: [{"record_id", "score"}...]}`` with at most ``k`` neighbours (score >= min_score)."""
    tf = TfidfTransformer(sublinear_tf=True).fit_transform(m.counts).tocsr().astype(np.float32)
    n = tf.shape[0]
    order = np.argsort(np.array(m.ids, dtype=object), kind="stable")
    rank = np.empty(n, dtype=np.int64)
    rank[order] = np.arange(n)
    out: dict[str, list[dict[str, float | str]]] = {}
    tft = tf.T.tocsc()
    for lo in range(0, n, CHUNK):
        hi = min(lo + CHUNK, n)
        sims = (tf[lo:hi] @ tft).toarray()
        for r in range(hi - lo):
            i = lo + r
            sims[r, i] = -1.0
            cand = np.argpartition(-sims[r], min(k + 8, n - 1))[: k + 8]
            cand = sorted((int(j) for j in cand if sims[r, j] >= min_score),
                          key=lambda j: (-round(float(sims[r, j]), 4), rank[j]))[:k]
            out[m.ids[i]] = [{"record_id": m.ids[j], "score": min(1.0, round(float(sims[r, j]), 4))} for j in cand]
    return out
