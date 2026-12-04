"""Exploratory NMF topic model (``topics.json``).

Non-negative matrix factorisation of the TF-IDF document-term matrix (``init="nndsvda"``,
fixed ``random_state``). ``k`` is chosen from a fixed candidate list by *stability*: for each
candidate k, NMF is re-fitted from several random initialisations (fixed seeds) and the mean
best-match Jaccard overlap of the top-10 terms between the main fit and each re-fit is
computed; the candidate with the highest stability wins (ties go to the smaller k). The
reconstruction error (Frobenius norm of X - WH) of every candidate is reported alongside, and
it always falls as k grows, so it is not the selection criterion. Topics are word clusters,
not research themes validated by people, and are labelled exploratory.
"""

from __future__ import annotations

import warnings
from typing import Any, Mapping, Sequence

import numpy as np
from sklearn.decomposition import NMF
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfTransformer

from nlp.advanced.matrix import CorpusMatrix

RANDOM_STATE = 20261204
CANDIDATE_K = (6, 8, 10, 12, 15)
STABILITY_SEEDS = (11, 23, 37, 41)
TOP_TERMS = 20
N_REPRESENTATIVE = 10


def _fit(x, k: int, seed: int, init: str) -> NMF:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        model = NMF(n_components=k, init=init, random_state=seed, max_iter=400, tol=1e-4)
        model.fit(x)
    return model


def _top_sets(model: NMF, n: int = 10) -> list[set[int]]:
    return [set(np.argsort(-row, kind="stable")[:n].tolist()) for row in model.components_]


def _stability(main: NMF, others: Sequence[NMF]) -> float:
    a = _top_sets(main)
    scores = []
    for o in others:
        b = _top_sets(o)
        scores.extend(max(len(s & t) / len(s | t) for t in b) for s in a)
    return float(np.mean(scores))


def topics_data(m: CorpusMatrix, *, candidates: Sequence[int] = CANDIDATE_K,
                seeds: Sequence[int] = STABILITY_SEEDS, random_state: int = RANDOM_STATE
                ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return ``(data payload, model-selection table)``; the table goes to the build report."""
    x = TfidfTransformer(sublinear_tf=True).fit_transform(m.counts).tocsr()
    table: list[dict[str, Any]] = []
    candidates = [k for k in candidates if k < min(x.shape)]
    if not candidates:
        raise ValueError(f"corpus too small for the NMF candidate list: matrix shape {x.shape}")
    best: tuple[float, int, NMF] | None = None
    for k in candidates:
        main = _fit(x, k, random_state, "nndsvda")
        others = [_fit(x, k, s, "random") for s in seeds]
        stab = _stability(main, others)
        table.append({"k": k, "reconstruction_err": round(float(main.reconstruction_err_), 4),
                      "stability": round(stab, 4)})
        if best is None or stab > best[0] + 1e-9:
            best = (stab, k, main)
    assert best is not None
    stab, k, model = best
    w = model.transform(x)
    dominant = np.argmax(w, axis=1)
    ids = np.array(m.ids, dtype=object)
    topics = []
    for t in range(k):
        comp = model.components_[t]
        top = sorted(np.nonzero(comp)[0], key=lambda j: (-round(float(comp[j]), 6), m.vocab[j]))[:TOP_TERMS]
        members = [i for i in range(len(ids)) if dominant[i] == t and w[i, t] > 0]
        members.sort(key=lambda i: (-round(float(w[i, t]), 6), ids[i]))
        topics.append({"topic_id": t,
                       "top_terms": [{"term": m.vocab[j], "score": round(float(comp[j]), 4)} for j in top],
                       "n_records_dominant": len(members),
                       "representative_records": [str(ids[i]) for i in members[:N_REPRESENTATIVE]]})
    data = {"exploratory": True, "method": "NMF", "k": k, "random_state": random_state,
            "n_docs": len(ids),
            "stability": {"n_seeds": len(seeds), "mean_best_match_jaccard": round(stab, 4)},
            "topics": topics,
            "caption": ("Exploratory word clusters from non-negative matrix factorisation of TF-IDF "
                        "(k chosen by stability across random starts). Topics are not validated "
                        "research themes; a record is assigned to the topic where it scores highest.")}
    return data, table
