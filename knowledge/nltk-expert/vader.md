# VADER in NLTK: API, compound score, thresholds, lexicon, and limits on academic text

Owner: `nltk-expert`. Verified: 2026-12-03. Versions: NLTK 3.9.2 (`.venv`) and 3.9.4 (Pyodide 314.0.8); `vader_lexicon` data package.

## The paper

Hutto, C. & Gilbert, E. (2014). *VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text.* Proc. ICWSM 8(1), 216–225. DOI 10.1609/icwsm.v8i1.14550.

What the abstract says (AAAI page, read 2026-12-03):
- It builds a validated lexicon "specifically attuned to sentiment in microblog-like contexts".
- It adds "five general rules that embody grammatical and syntactical conventions for expressing and emphasizing sentiment intensity".
- On tweets, VADER beat individual human raters (F1 0.96 vs 0.84).

Academic abstracts are **not** the domain it was built or validated for. Only the abstract page was read; the full PDF was not retrieved.

## API (checked with `inspect` on 3.9.2)

```python
from nltk.sentiment.vader import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()   # (lexicon_file='sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt')
sia.polarity_scores("The intervention did not significantly improve outcomes.")
# {'neg': 0.286, 'neu': 0.714, 'pos': 0.0, 'compound': -0.3412}
```

- Requires `nltk.download("vader_lexicon")`. NLTK reads it directly from the zip.
- `polarity_scores(text)` returns `neg`, `neu`, `pos` and `compound`. The README calls `neg`/`neu`/`pos` "ratios for proportions of text that fall in each category".
- `sia.lexicon` is a plain per-instance dict: **7,502** entries (measured).
- `sia.constants` is a `VaderConstants`.

## How compound works

The README describes `compound` as a "normalized, weighted composite score": the sum of word valences after the rules, mapped to [−1, 1].

In NLTK's source this is `VaderConstants.normalize(score, alpha=15)`, i.e. `score / sqrt(score² + 15)`. It saturates fast:

| raw sum | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| compound | 0.25 | 0.4588 | 0.7184 | 0.9001 |

(measured). Long texts sum many words, so they drift toward ±1.

Rule constants in NLTK 3.9.2 source:
- booster `B_INCR = 0.293`
- ALL-CAPS `C_INCR = 0.733`
- negation `N_SCALAR = -0.74`, applied when a word from `NEGATE` (59 entries) appears in the 3 preceding tokens
- "but" rule: ×0.5 before, ×1.5 after

## Thresholds

The vaderSentiment README gives "typical threshold values (used in the literature cited on this page)":
- positive: compound ≥ 0.05
- neutral: −0.05 < compound < 0.05
- negative: compound ≤ −0.05

These are conventions, not calibrated cut-offs for scholarly prose.

## Lexicon

From the README:
- ratings came from 10 pre-screened raters on a −4…+4 scale
- features with a non-zero mean and SD < 2.5 were kept ("just over 7,500")
- the authors advise the same 10-rater process when adding tokens

Measured domain entries:

| word | valence |
|---|---|
| `positive` | 2.6 |
| `negative` | −2.7 |
| `significant` | 0.8 |
| `integrity` | 1.6 |
| `cheating` | −2.6 |
| `suggest` | absent |

## Measured limits on academic text (from `docs/nltk-research.md` §2.9, re-run 2026-12-03)

| sentence (synthetic) | compound | problem |
|---|---|---|
| Results suggest a modest positive effect. | 0.5574 | hedge ignored; "positive" is statistical |
| No significant differences were found. | −0.1027 | null result scored negative |
| The chatbot reduced cheating. | −0.5574 | good outcome scored negative |
| ChatGPT may pose risks to academic integrity. | 0.128 | ethics warning scored positive |
| This study examines the use of large language models in higher education. | 0.0 | neutral |

On 300 real OpenAlex abstracts (a convenience sample, not the EDUINTEL corpus):
- **whole-abstract** scoring: 272 positive, 25 neutral, 3 negative; median compound **0.9524**; 66% had |compound| > 0.9
- mean of **sentence** scores: median 0.3114; 267 still positive

Same −0.1027 / −0.3412 values were obtained in Pyodide (NLTK 3.9.4).

## Domain neutralisation (documented copy, measured)

```python
sia2 = SentimentIntensityAnalyzer()
for w in ["positive", "negative", "significant", "integrity"]:
    sia2.lexicon[w] = 0.0
sia2.polarity_scores("Results suggest a modest positive effect.")["compound"]       # 0.0
sia2.polarity_scores("ChatGPT may pose risks to academic integrity.")["compound"]  # -0.2732
```

Edits are per-instance. Store the edit list in `nlp/lexicons/vader-neutralise-v1.json` and report results with and without it.

## How this applies to EDUINTEL

- **Sentence level only**, on spaCy sentence offsets at build time (the authors' README also suggests decomposing long texts into sentences).
- UI label: "evaluative tone (VADER, exploratory)". Never "sentiment of the research", never "does AI work".
- Output per record: sentence compounds, the thresholds used `[-0.05, 0.05]`, and a caveat string (see the `record_nlp` shape in `docs/nltk-research.md` §4.2).
- No corpus-level "positivity" headline.
- `nlp-evaluator` scores VADER against human tone labels and finding-direction labels as a documented *limitation*, not as accuracy (see `docs/evaluation-and-benchmarks.md`).
- The build pins `nltk==3.9.4` so browser and build scores match. A parity test compares them.

## Sources (Verified: 2026-12-03)

- Hutto & Gilbert 2014, abstract page: https://ojs.aaai.org/index.php/ICWSM/article/view/14550 ; DOI https://doi.org/10.1609/icwsm.v8i1.14550 (metadata confirmed via Crossref)
- vaderSentiment README (thresholds, compound, lexicon construction): https://github.com/cjhutto/vaderSentiment
- NLTK VADER API: https://www.nltk.org/api/nltk.sentiment.vader.html
- NLTK VADER source (constants, `normalize`): https://github.com/nltk/nltk/blob/develop/nltk/sentiment/vader.py (read from installed 3.9.2)
- Measurements: `exp/sw_vader.py`; corpus figures from `docs/nltk-research.md` §2.9.
- Not verified: the full paper PDF (only the abstract page was read).
