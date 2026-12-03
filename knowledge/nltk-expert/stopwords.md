# NLTK stopwords: corpus contents, negations, and a domain extension

Owner: `nltk-expert`. Verified: 2026-12-03. Data: the `stopwords` package in `~/nltk_data` (fetched with `nltk.download`); NLTK 3.9.2 in `.venv`.

## Key facts

- `from nltk.corpus import stopwords` gives a `LazyCorpusLoader`. Nothing is read from disk until first use.
- `stopwords.words("english")` returns a list. The NLTK Book (ch. 2, "Stopwords Corpus") presents it as high-frequency words to filter out before further processing.
- Measured: our data package has **33 language files** (`stopwords.fileids()`). English has **198 words** (the same count in Pyodide 314.0.8).
- **The English list contains negations and quantifiers**: `not`, `no`, `nor`, `against`, `very`, `few`, `more`, `most`, `only`, and contracted negatives such as `don't`, `didn't`, `shouldn't`, `won't` (all measured as members). `never` is **not** in the list.
- NLTK **3.10.4** adds `stopwords.words("english-extended")` (PR #3747, ChangeLog). With 3.9.2 and our current data it raises `OSError` (measured). It is untested on 3.10.4, and our build pin (3.9.4) does not have it.
- Stopword data, like all NLTK data, is not versioned with the NLTK release. `nltk.download` fetches the current index entry (see `nltk-data-and-security.md`), so the list must be checksummed or vendored.

## Measured snippet

```python
from nltk.corpus import stopwords
sw = stopwords.words("english")
len(sw)                                   # 198
[w for w in ["not","no","nor","against","never"] if w in sw]
# ['not', 'no', 'nor', 'against']
```

## Why removing standard stopwords is dangerous here

Removing NLTK's English stopwords before negation, hedging or VADER analysis deletes the evidence:
- "did **not** improve" becomes "improve".
- "**no** significant difference" becomes "significant difference".
- "**only** partially supported" loses its restriction.

Hedging cues such as `may`, `might` and `could` are not in the NLTK list, but many custom domain lists add them. Keep them for hedging.

## A three-layer stoplist design

Version the lists as JSON in `nlp/lexicons/stoplists-v1.json`:

```python
import json
from nltk.corpus import stopwords
KEEP = {"not", "no", "nor", "never", "against", "only", "few"}       # negation/limitation cues
base = sorted(set(stopwords.words("english")) - KEEP)
domain = ["study", "studies", "paper", "research", "results", "result", "findings",
          "article", "also", "using", "used", "use", "based", "approach", "propose",
          "proposed", "provide", "provides", "among", "within", "furthermore", "moreover"]
query = ["ai", "artificial", "intelligence", "education", "educational"]
json.dump({"version": "stoplists-v1", "base": base, "domain": domain,
           "query": query, "keep": sorted(KEEP)}, open("stoplists-v1.json", "w"), indent=1)
```

- **base**: NLTK English minus the cues we must keep.
- **domain**: genre words of abstracts. On the 300-abstract sample in `docs/nltk-research.md` §2.3, they crowd out content words (`study`, `paper`, `results`, `using`).
- **query**: the search terms every record matches. Hide them in "top terms" views, but keep them in collocations ("artificial intelligence" is a real term).
- Do **not** put `may`, `might`, `could`, `suggest` in any list used before hedging analysis. Use separate lists per task.

## Pitfalls

1. Case: the NLTK list is lower-case. Lower-case tokens before lookup, but keep the original tokens for VADER (VADER uses capitalisation).
2. Contractions: with `word_tokenize`, "didn't" becomes `did` + `n't`. `n't` is **not** in the list (the list has the full form `didn't`), so a filter applied to `word_tokenize` output keeps `n't` but removes `did`. Decide which you want and test it.
3. Language: the list is English. Non-English abstracts in the corpus (seen in the sample) must be language-filtered first.

## How this applies to EDUINTEL

- `nlp/nltk_layer.py::build_stoplists()` writes `nlp/lexicons/stoplists-v1.json`. The same file is copied to `site/data/` so the Pyodide box uses exactly the same lists.
- FreqDist and "top terms" views use base + domain + query. Collocations use base + domain. VADER, negation and hedging use **no** stopword removal.
- The methodology page states which list each chart used, with its version.
- A unit test asserts `{"not", "no", "nor", "against"}` ⊂ `keep` and ∉ `base`.

## Sources (Verified: 2026-12-03)

- NLTK Book, ch. 2 "Accessing Text Corpora and Lexical Resources", Stopwords Corpus: https://www.nltk.org/book/ch02.html
- NLTK corpus HOWTO: https://www.nltk.org/howto/corpus.html
- NLTK ChangeLog (3.10.4: `english-extended`, PR #3747): https://github.com/nltk/nltk/blob/develop/ChangeLog
- NLTK data list: https://www.nltk.org/nltk_data/ (linked from https://www.nltk.org/data.html)
- Measurements: `exp/sw_vader.py` (venv); Pyodide count from `pyo/kbtest.mjs`; `docs/nltk-research.md` §2.3.
