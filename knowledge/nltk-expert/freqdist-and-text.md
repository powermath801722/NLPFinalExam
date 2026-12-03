# FreqDist, ConditionalFreqDist, the Text class and concordance

Owner: `nltk-expert`. Verified: 2026-12-03. NLTK 3.9.2 in `.venv`. All snippets below were run there on SYNTHETIC sentences.

## FreqDist

`nltk.probability.FreqDist` is a `Counter` subclass for sample counts. Useful members (API page):

| member | meaning |
|---|---|
| `N()` | total number of sample outcomes (tokens) |
| `B()` | number of bins (types) |
| `freq(x)` | relative frequency |
| `most_common(n)` | top n samples |
| `hapaxes()` | samples seen once |
| `tabulate()`, `plot()` | display; `plot` needs matplotlib, so never use it in the build |

```python
from nltk import FreqDist
fd = FreqDist(w for ts in toks.values() for w in ts)
fd.N(), fd.B(), fd.most_common(3), fd.freq("chatgpt")
# (42, 25, [('machine', 3), ('learning', 3), ('higher', 3)], 0.0714...)
```

## ConditionalFreqDist

`ConditionalFreqDist` maps each condition to a `FreqDist`. Build it from `(condition, sample)` pairs:

```python
from nltk import ConditionalFreqDist
cfd = ConditionalFreqDist((year, w) for year, ts in toks.items() for w in ts)
cfd.conditions()                    # [2021, 2023, 2024]
cfd[2023]["chatgpt"], cfd[2023].N() # (2, 16)
cfd.tabulate(conditions=[2021, 2023, 2024], samples=["chatgpt", "generative", "learning"])
#         chatgpt generative   learning
# 2021          0          0          2
# 2023          2          1          1
# 2024          1          2          0
```

**Always normalise by `cfd[c].N()`** (for example per 1,000 tokens). Raw counts compare corpus sizes, not usage.

In the 300-abstract sample (`docs/nltk-research.md` §2.5), the ≥2023 bucket had 23,523 tokens versus 10,421 for ≤2022, a difference of more than 2×. Also report **document frequency** (how many records contain the term) next to token counts. One long or spammy record can dominate the token count.

## The Text class

`nltk.text.Text(tokens)` wraps a token list for exploration. Methods include `concordance`, `concordance_list`, `collocation_list`, `similar`, `common_contexts`, `count` and `dispersion_plot`.

- `concordance(word, width=79, lines=25)` **prints** a KWIC view.
- `concordance_list(word, width=79, lines=25)` **returns** `ConcordanceLine` named tuples with fields `left, query, right, offset, left_print, right_print, line`.

```python
from nltk.text import Text
T = Text(word_tokenize(all_text))
T.concordance("ChatGPT", width=50, lines=2)
# Displaying 2 of 3 matches:
#  . Generative AI and ChatGPT change higher educat
# e higher education . ChatGPT raises academic inte
c = T.concordance_list("ChatGPT", width=50, lines=2)[0]
c.line, c.offset     # (' . Generative AI and ChatGPT change higher educat', 18)
```

Matching is case-insensitive (measured: the query `ChatGPT` matched `Chatgpt`, `CHATGPT` and `chatgpt`, 3 lines). KWIC lines cut words mid-way at the width limit.

The NLTK Book (ch. 1) defines `lexical_diversity(text)` as `len(set(text)) / len(text)`, i.e. TTR (see `lexical-diversity.md` for why that is length-biased).

## Pitfalls

1. `concordance()` returns `None`. Use `concordance_list()` in pipeline code.
2. `Text` concatenates whatever you give it. Building one `Text` from all abstracts lets contexts span record boundaries, so the KWIC left context may come from the previous abstract. For per-record KWIC, build one `Text` per record or filter by offset.
3. `FreqDist.plot()`/`tabulate()` are for notebooks, not the JSON build.
4. Frequencies of `word_tokenize` output include punctuation. Filter with `str.isalpha()` or a regex before counting.

## How this applies to EDUINTEL

- `nlp/nltk_layer.py::term_freqs(records, by="year")` returns a `ConditionalFreqDist` keyed by year or dimension. The exporter writes `site/data/terms_by_year.json` with `count`, `per_1k`, `n_tokens` and `docs` per term. Use spaCy lemmas when the contract provides them.
- Partial years (the current year in the snapshot) are flagged in `meta` so charts do not imply a decline.
- `kwic(term, ...)` serialises `concordance_list()` lines (`left_print`, `query`, `right_print`, `record_id`) for the Explorer's keyword-in-context panel. Abstract text is shown with attribution and a link-back (see `docs/ethics-and-responsible-research.md`).
- Frequency changes are described as descriptive differences with n, never as trends "proven" by a test.

## Sources (Verified: 2026-12-03)

- `nltk.probability` API (FreqDist, ConditionalFreqDist): https://www.nltk.org/api/nltk.probability.html
- NLTK probability HOWTO: https://www.nltk.org/howto/probability.html
- `nltk.text` API (Text, concordance_list): https://www.nltk.org/api/nltk.text.html
- NLTK Book ch. 1 (concordance, `lexical_diversity`): https://www.nltk.org/book/ch01.html
- Measurements: `exp/freq.py` (venv); sample figures from `docs/nltk-research.md` §2.5, §2.8.
