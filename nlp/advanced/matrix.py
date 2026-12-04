"""Shared document-term matrix for TF-IDF, topics, trends and similarity (scikit-learn, offline).

One ``CountVectorizer`` fit over title + abstract of every analysed record. The stop list is the
NLTK English list plus the project's domain stop words (``nltk_core.content_stoplist``), so the
query terms themselves ("artificial intelligence", "education") do not dominate every result.
All parameters are fixed constants; the vocabulary is sorted by scikit-learn, so the result is
deterministic for a given corpus.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer

MIN_DF = 5
MAX_DF = 0.5
NGRAM_RANGE = (1, 2)
TOKEN_PATTERN = r"(?u)\b[a-z][a-z-]{2,}\b"


@dataclass
class CorpusMatrix:
    ids: list[str]
    counts: sparse.csr_matrix
    vocab: list[str]
    params: dict[str, Any]


def build_matrix(ids: Sequence[str], texts: Sequence[str], stop_words: Sequence[str], *,
                 min_df: int = MIN_DF, max_df: float = MAX_DF,
                 ngram_range: tuple[int, int] = NGRAM_RANGE) -> CorpusMatrix:
    """Count matrix of ``texts`` (rows in the order of ``ids``)."""
    if len(ids) != len(texts):
        raise ValueError("ids and texts differ in length")
    if not ids:
        raise ValueError("empty corpus")
    cv = CountVectorizer(lowercase=True, stop_words=sorted(set(stop_words)), token_pattern=TOKEN_PATTERN,
                         ngram_range=ngram_range, min_df=min_df, max_df=max_df, dtype=np.int32)
    x = cv.fit_transform(texts).tocsr()
    vocab = cv.get_feature_names_out().tolist()
    return CorpusMatrix(list(ids), x, vocab, {"min_df": min_df, "max_df": max_df,
                                              "ngram_range": list(ngram_range), "n_terms": len(vocab)})
