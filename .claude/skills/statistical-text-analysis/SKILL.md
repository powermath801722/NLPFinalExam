---
name: statistical-text-analysis
description: Compute and interpret corpus statistics for EDUINTEL - term frequencies normalised per 1,000 tokens, collocation association measures (likelihood ratio, t-score, PMI) with frequency and document floors, TF-IDF distinctive terms, NMF exploratory themes, and year trends with shares, partial-year marking and minimum-N suppression. Use when building terms_by_year, collocations, distinctive-term, topic or trend JSON, when choosing a ranking measure, or when someone wants to call a score significant or a rising term a finding.
---

# Statistical Text Analysis

## Purpose
Produce corpus statistics that are reproducible, comparable across groups of different size, and described honestly: association scores are **ranks**, trends are **descriptive shares**, topics are **exploratory**.

## When to use / when not to
- Use: `nlp/advanced/tfidf.py`, `topics.py`, `trends.py`, collocations in `nlp/nltk_layer.py`, and any chart that shows counts over time or "top terms".
- Do not use for: entity co-occurrence graphs (`knowledge-graph-modeling`), classifier accuracy (`nlp-evaluation-metrics`), or causal claims of any kind.

## Procedure
1. **Input** = preprocessed token lists (spaCy lemmas, task stoplists applied; see `text-preprocessing`). Sort records by id before any vectorising so outputs are deterministic.
2. **Frequencies**: use `ConditionalFreqDist` keyed by year/group and always divide by `cfd[c].N()`; report `per_1k` plus `docs` (document frequency). Bucket sizes in the sample differed by more than 2x.
3. **Collocations**: `BigramCollocationFinder.from_documents` (no pairs across record boundaries), word filter (stopwords, length below 3, non-alpha), `apply_freq_filter(5)`, plus our own **document-frequency floor of 3 records**. Rank by `likelihood_ratio`; show `student_t` and `pmi` as secondary columns. Report trigrams containing the query bigram `artificial intelligence` separately.
4. **TF-IDF distinctive terms**: `min_df=3`, sublinear tf, uni+bigrams. Planned build call (scikit-learn, not installed in the local venv, so not run here): `TfidfVectorizer(sublinear_tf=True, min_df=3, max_df=0.8, ngram_range=(1, 2))`. The hand-rolled version below is tested and dependency-free.
5. **NMF themes** (exploratory panel only): one fixed k, `init="nndsvda"`, fixed `random_state`; report a seed-stability check (Jaccard of top-10 terms over 5 seeds). LDA is Future.
6. **Trends**: plot counts **and** shares of that year's records; mark the latest (partial) year; suppress shares when a year has fewer than about 20 records; never extrapolate. Use log-ratio or rate per 1,000 tokens for year comparisons.
7. **Write JSON** with method metadata (measure, floors, k, seed, versions) so the UI can show definitions.

## EDUINTEL conventions
- Outputs: `site/data/terms_by_year.json`, `site/data/collocations.json`, `site/data/topics.json`, `site/data/trends.json`.
- Shapes below are `data` payloads inside the ADR-0001 envelope (added by `pipeline/export`).
- `collocations.json`: `{"meta": {"measure": "likelihood_ratio", "min_freq": 5, "min_docs": 3, "note": "association strength, not significance"}, "bigrams": [{"ngram": ["machine", "learning"], "score": 358.18, "freq": 39, "docs": 31, "pmi": 7.9}]}` (score/freq measured on the sample; pmi/docs illustrative).
- Trend row: `{"year", "n_records", "k", "share", "suppressed", "partial"}`.

## Tested code
```python
import math
from collections import Counter

def tfidf_top_terms(group_docs, all_docs, top_k=10, min_df=3):
    """Distinctive terms of one group (e.g. a year band) vs the whole corpus."""
    n = len(all_docs)
    df = Counter(t for d in all_docs for t in set(d))
    tf = Counter(t for d in group_docs for t in d)
    gdf = Counter(t for d in group_docs for t in set(d))
    scores = {t: (1 + math.log(c)) * math.log((1 + n) / (1 + df[t]))
              for t, c in tf.items() if df[t] >= min_df}
    return [{"term": t, "tfidf": round(s, 3), "count": tf[t], "docs": gdf[t]}
            for t, s in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:top_k]]

def yearly_share(records, term_docs_by_year, partial_year, min_n=20):
    out = []
    for y in sorted(records):
        n, k = records[y], term_docs_by_year.get(y, 0)
        out.append({"year": y, "n_records": n, "k": k,
                    "share": round(k / n, 3) if n >= min_n else None,
                    "suppressed": n < min_n, "partial": y == partial_year})
    return out

def log_ratio(a, n_a, b, n_b, eps=0.5):
    """log2 of the ratio of per-token rates, +0.5 smoothing for zero counts."""
    return round(math.log2(((a + eps) / n_a) / ((b + eps) / n_b)), 3)

docs = [["chatgpt", "writing"], ["chatgpt", "integrity"], ["tutoring", "algebra"],
        ["tutoring", "writing"], ["chatgpt", "writing"], ["tutoring", "integrity"]]
print(tfidf_top_terms([docs[0], docs[1], docs[4]], docs, min_df=2))
print(yearly_share({2022: 140, 2023: 310, 2026: 12}, {2023: 41, 2026: 5}, partial_year=2026))
print(log_ratio(21, 23523, 0, 10421))   # "generative", >=2023 vs <=2022 sample buckets
```

```python
from nltk.collocations import BigramCollocationFinder, BigramAssocMeasures
from nltk.corpus import stopwords
stop = set(stopwords.words("english"))
token_docs = [["machine", "learning", "supports", "teachers"],
              ["machine", "learning", "in", "higher", "education"],
              ["higher", "education", "uses", "machine", "learning"],
              ["abay", "kazakh", "pedagogy"]]                       # a one-off pair
m = BigramAssocMeasures()
raw = BigramCollocationFinder.from_documents(token_docs)
print(raw.score_ngrams(m.pmi)[:2])            # hapax pairs win on raw PMI
f = BigramCollocationFinder.from_documents(token_docs)
f.apply_word_filter(lambda w: w in stop or len(w) < 3 or not w.isalpha())
f.apply_freq_filter(2)                        # use 5 (plus docs >= 3) on the real corpus
print(f.score_ngrams(m.likelihood_ratio))
```

## Quality checklist
- [ ] Every frequency shown with its denominator (`n_tokens` or `n_records`) and per-1k rate.
- [ ] Collocations use both a token floor and a document floor; PMI never the primary sort.
- [ ] No "significant" wording for association scores; if a test is ever used, the multiple-comparison correction (e.g. Benjamini-Hochberg) is stated.
- [ ] Partial year marked; low-N years suppressed; no extrapolated lines.
- [ ] NMF/TF-IDF parameters, seeds and library versions in `meta`.

## Common pitfalls
- **Raw PMI over-rewards hapaxes**: on 300 abstracts all top-10 raw-PMI bigrams were one-off pairs with identical PMI 15.66 (`abay kazakh`, ...). With `apply_freq_filter(5)`, LLR and t-score surfaced `artificial intelligence`, `machine learning`, `higher education`.
- `chi_sq` scored 51,875.0 (= N) for a pair whose words only occur together: not a meaningful ranking.
- Query terms (`ai`, `artificial`, `intelligence`, `education`) dominate every frequency list because every record matched them.
- t and chi-square assume independent tokens; text is bursty, and thousands of candidates mean massive multiple comparisons. Scores are ranks, not p-values.
- Raw yearly counts rise with publishing volume; the latest year is always incomplete (indexing lag).
- NMF topics change with seed and k; topic labels are team judgements, not categories.

## Who holds this skill
- Expert: Lex (`nltk-expert`).
- Working: Graph (`knowledge-graph-expert`), Validation (`nlp-evaluator`), Scholar (`academic-research`), Visual (`visualization-expert`), Pipeline (`pipeline-engineer`, implements `nlp/advanced/{tfidf,topics,trends}.py`).

## References
- `docs/nltk-research.md` §2.5, §2.6, §2.14, §4.2–4.4; `docs/advanced-nlp-methods.md` §2.1, §2.2, §2.6 (TF-IDF, NMF, trends, measured runtimes).
- `knowledge/nltk-expert/`, `knowledge/knowledge-graph-expert/` (when present).
- NLTK collocations HOWTO: https://www.nltk.org/howto/collocations.html · scikit-learn TF-IDF: https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting · decomposition (NMF): https://scikit-learn.org/stable/modules/decomposition.html · Dunning 1993: https://aclanthology.org/J93-1003/ · Church and Hanks 1990: https://aclanthology.org/J90-1003/ (verified 2026-12-03 as recorded in the docs above; the ACL Anthology URLs were not fetched).
