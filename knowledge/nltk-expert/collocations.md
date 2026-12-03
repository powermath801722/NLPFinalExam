# Collocations: finders, association measures, frequency filters, PMI vs likelihood ratio

Owner: `nltk-expert`. Verified: 2026-12-03. NLTK 3.9.2 (`.venv`), signatures checked with `inspect`.

## API

```python
from nltk.collocations import (BigramCollocationFinder, TrigramCollocationFinder,
                               BigramAssocMeasures, TrigramAssocMeasures)
BigramCollocationFinder.from_words(words, window_size=2)
BigramCollocationFinder.from_documents(documents)   # list of token lists; no pairs across documents
TrigramCollocationFinder.from_words(words, window_size=3)
finder.apply_freq_filter(min_freq)                  # drop n-grams with frequency < min_freq
finder.apply_word_filter(fn)                        # drop n-grams containing a word where fn(w) is True
finder.apply_ngram_filter(fn)                       # drop n-grams where fn(w1, w2[, w3]) is True
finder.nbest(score_fn, n)                           # top n n-grams
finder.score_ngrams(score_fn)                       # [(ngram, score), ...] sorted
finder.ngram_fd                                     # FreqDist of the n-grams
```

`BigramAssocMeasures` provides `raw_freq`, `student_t`, `chi_sq`, `pmi`, `likelihood_ratio`, `poisson_stirling`, `jaccard`, `mi_like`, `phi_sq`, `dice` and `fisher` (checked with `hasattr`). The measures take `*marginals`; pass them as `bam.pmi` etc. to `nbest`/`score_ngrams`.

## Filters matter (NLTK HOWTO)

The collocations HOWTO shows that top PMI bigrams are "highly collocated" but very infrequent. It then recommends filters, "such as ignoring all bigrams which occur less than three times", via `apply_freq_filter(3)`. It also shows `apply_word_filter(lambda w: len(w) < 3 or w.lower() in ignored_words)`.

## Measured (SYNTHETIC mini-corpus of 3 documents)

```python
bam = BigramAssocMeasures()
f = BigramCollocationFinder.from_documents(token_lists)
f.nbest(bam.pmi, 3)
# [('dropout', 'in'), ('models', 'predict'), ('policies', 'address')]   <- all hapax pairs
f.apply_freq_filter(2)
f.score_ngrams(bam.likelihood_ratio)[:4]
# generative ai 21.61, higher education 21.61, machine learning 21.61, academic integrity 16.08
f.score_ngrams(bam.pmi)[:4]
# academic integrity 4.39, generative ai 3.81, higher education 3.81, machine learning 3.81
f.ngram_fd[("higher", "education")]   # 3
```

On the 300 real abstracts (`docs/nltk-research.md` §2.6):
- Raw PMI top-10 were all hapax pairs with the same score (15.66).
- With `apply_freq_filter(5)`, `likelihood_ratio` and `student_t` ranked `artificial intelligence` (584), `machine learning`, `higher education`, `computational thinking` first.
- PMI still favoured small fixed names.
- Collocations also exposed spam text (`aiwalah com`) and non-English abstracts. This makes them a useful data-quality check.

Trigrams: `TrigramCollocationFinder` + `TrigramAssocMeasures().likelihood_ratio` with freq ≥ 3 was dominated by "artificial intelligence X". In the mini-corpus above, freq ≥ 2 left **no** trigram at all. Small corpora need lower floors or no trigram list.

## PMI vs likelihood ratio

- **PMI** (Church & Hanks 1990) compares the observed co-occurrence with what independence predicts. It rewards exclusivity, so a pair seen once whose words occur nowhere else gets the maximum score. With a frequency floor it is good for finding fixed names. Without one it is noise.
- **Log-likelihood ratio** (Dunning 1993) was proposed for rare events where χ²/t approximations break down. It rewards pairs that are both associated and frequent, which is what "key terms" views need.
- **All of these are association strengths used as ranks.** Text violates their independence assumptions (burstiness), and thousands of candidates are tested at once. Do not report them as "statistically significant" (see `docs/nltk-research.md` §2.14).

## Pitfalls

1. Use `from_documents` for multi-record corpora. `from_words` on a concatenated stream creates bogus pairs across abstract boundaries.
2. Token frequency ≠ document frequency. One record repeating a phrase passes `apply_freq_filter`. Add a document-frequency floor yourself: count records per n-gram.
3. Apply stopword/word filters **before** scoring. Do not use them on the hedging stream.
4. Scores depend on corpus size. Compare rankings, not absolute scores, across snapshots.

## How this applies to EDUINTEL

- `collocations(records, n=2, measure="likelihood_ratio", min_freq=5, min_docs=3, top_k=50)` in `nlp/nltk_layer.py`.
- Rank by LLR. Show `student_t` and `pmi` as secondary columns.
- Trigrams that contain "artificial intelligence" go to a separate list.
- `site/data/collocations.json` `meta` carries the measure, `min_freq`, `min_docs` and the note "association strength, not significance".
- `nlp-evaluator` runs the face-validity review of the top 50 per measure (meaningful / noise / data-quality artefact).

## Sources (Verified: 2026-12-03)

- NLTK collocations HOWTO: https://www.nltk.org/howto/collocations.html
- `nltk.collocations` API: https://www.nltk.org/api/nltk.collocations.html
- `nltk.metrics.association` API (measures): https://www.nltk.org/api/nltk.metrics.association.html
- Church, K. W. & Hanks, P. (1990). Word association norms, mutual information, and lexicography. *Computational Linguistics* 16(1), 22–29. https://aclanthology.org/J90-1003/ (bibliographic record checked via OpenAlex in `docs/nltk-research.md`; the URL itself was not fetched)
- Dunning, T. (1993). Accurate methods for the statistics of surprise and coincidence. *Computational Linguistics* 19(1), 61–74. https://aclanthology.org/J93-1003/ (same status: the URL was not fetched)
- Measurements: `exp/freq.py`; sample results from `docs/nltk-research.md` §2.6.
