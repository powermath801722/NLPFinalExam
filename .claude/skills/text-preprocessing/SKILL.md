---
name: text-preprocessing
description: Normalise EDUINTEL abstract text safely before any NLP. Use when rebuilding OpenAlex abstracts from abstract_inverted_index, cleaning ERIC descriptions, removing Unicode noise, whitespace and trailing copyright lines, filtering non-English or spam records, or deciding which tokenizer and stoplist a downstream analysis may use. Also use when reviewing code that lowercases, strips stopwords or punctuation, because negations (not, no, n't) and hedges (may, might, suggest) must survive until the negation, hedging and VADER steps have run.
---

# Text Preprocessing

## Purpose
Turn raw snapshot records (`data/raw/snapshot-*.json`) into clean, reproducible text that every later layer (NLTK, spaCy, classifiers, Pyodide box) can share, without deleting the cues that the claim, hedging and negation analyses depend on.

## When to use / when not to
- Use: building `data/processed/` text fields; writing `pipeline/acquisition/*` post-processing; choosing stoplists or tokenizers; investigating odd collocations (they often expose dirty text).
- Do not use for: deduplication and record linkage (see `deduplication-record-linkage`), licensing decisions about displaying abstracts (`research-ethics-licensing`), or lemmatisation (spaCy owns lemmas; see `spacy-pipeline-engineering`).

## Procedure
1. **Reconstruct** OpenAlex abstracts from `abstract_inverted_index` by sorting `(position, word)` pairs. Record `abstract_source = "openalex_inverted_index"`; the rebuild loses original spacing and paragraph breaks, so analyses may need to stratify on it.
2. **Normalise Unicode**: NFKC, remove soft hyphens, map Unicode dashes to `-` and curly quotes to straight ones (so `didn’t` tokenises as `did` + `n't`), collapse whitespace.
3. **Strip trailing boilerplate** (copyright and publisher lines) only when the marker is followed by a year or "the author(s)". Never delete a sentence just because it contains the word "copyright".
4. **Filter**: keep English records using the source language field (OpenAlex `language`, ERIC `language`); drop empty abstracts; flag spam (URLs, prices) for review. Log every exclusion with a reason and count it for the PRISMA-style flow.
5. **Keep two views**: the cleaned original-case text (for spaCy, VADER, display) and, only inside an analysis, lowercased tokens. Never store a destructively filtered text as the canonical field.
6. **Choose stoplists per task** (`nlp/lexicons/stoplists-v1.json`): `base` = NLTK English minus `{not, no, nor, never, against}`; `domain` (study, paper, results, using, ...); `query` (ai, artificial, intelligence, education, educational) hidden from top-term views only.
7. **Write** cleaned text plus provenance (`abstract_source`, `clean_version`, removed-boilerplate flag) to `data/processed/`.

## EDUINTEL conventions
- Module: `pipeline/acquisition/` produces the snapshot; cleaning functions live in `nlp/nltk_layer.py` (`normalize_text`, `reconstruct_abstract`) so the Pyodide box (`site/py/live_nltk.py`) can import the same logic.
- Record fields: `{"id", "abstract", "abstract_source", "language", "clean": {"version": "clean-v1", "boilerplate_removed": true, "excluded_reason": null}}`.
- Tokenizers: `word_tokenize` before negation/VADER/hedging; `RegexpTokenizer` or spaCy only for frequency and collocations.

## Tested code (nltk 3.9.2 / Python 3.13 venv)
```python
import re, unicodedata

def reconstruct_abstract(inv: dict | None) -> str | None:
    """Rebuild an OpenAlex abstract from abstract_inverted_index."""
    if not inv:
        return None
    pos = [(i, w) for w, idxs in inv.items() for i in idxs]
    return " ".join(w for _, w in sorted(pos))

# Trailing publisher boilerplate: a marker followed by a year or "the author(s)",
# through to the end. Requiring the year keeps "Copyright law and AI tools ...".
COPYRIGHT_RE = re.compile(
    r"\s*(?:©|\(c\)|copyright\s*©?)\s*(?:\d{4}|the authors?\b).*$",
    re.IGNORECASE | re.DOTALL)

def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("­", "")              # soft hyphen
    s = re.sub(r"[‐-―]", "-", s)    # Unicode dashes -> ASCII hyphen
    s = re.sub(r"[‘’]", "'", s)     # curly apostrophes (keeps n't intact)
    s = re.sub(r"[“”]", '"', s)
    s = re.sub(r"\s+", " ", s).strip()
    return COPYRIGHT_RE.sub("", s).strip()

print(reconstruct_abstract({"AI": [0], "tutors": [1], "did": [2], "not": [3], "help.": [4]}))
print(normalize_text("ChatGPT‑based tutors didn’t help  students. © 2024 Elsevier Ltd. All rights reserved."))
print(normalize_text("Copyright law and AI tools were studied. Results were mixed."))  # unchanged
```
Output: `AI tutors did not help.` / `ChatGPT-based tutors didn't help students.` / the third sentence unchanged. A first draft of the regex without the year requirement deleted that whole third abstract, so keep the regression test.

```python
from nltk.tokenize import word_tokenize, RegexpTokenizer
from nltk.corpus import stopwords
print(word_tokenize("AI-based tutors didn't help."))   # [..., 'did', "n't", 'help', '.']
print(RegexpTokenizer(r"[A-Za-z][A-Za-z\-]+[A-Za-z]|[A-Za-z]{2,}").tokenize("tutors didn't help"))  # 'didn' - cue lost
base = set(stopwords.words("english"))
print(len(base), {"not", "no", "against"} <= base)    # 198 True
NEG_SAFE_STOP = base - {"not", "no", "nor", "never", "against"}
```

## Quality checklist
- [ ] Reconstruction tested on an index with repeated words (one word, several positions).
- [ ] Regression tests: `didn’t` (curly) still yields `n't`; "Copyright law ..." abstract unchanged; `©`-year line removed.
- [ ] No stopword, punctuation or lowercase step runs before negation, hedging or VADER.
- [ ] Every excluded record has a logged reason; counts feed `data/metadata/manifest.json`.
- [ ] Clean version string stored in each record and in build meta.

## Common pitfalls
- NLTK's English stopword list (198 words) **contains `not`, `no` and `against`**; standard stopword removal deletes negation evidence.
- `RegexpTokenizer` turns `didn't` into `didn`, destroying the cue; `word_tokenize` keeps `n't`.
- Hedging cues `may`, `might`, `could` are often put on domain stoplists; keep a separate list per task.
- Collocations on the 300-abstract sample surfaced spam (`aiwalah com`, `link https`) and Spanish/Italian pairs: clean and language-filter before NLP.
- Inverted-index rebuilds lose punctuation spacing, which can change sentence segmentation; do not compare segmentation across `abstract_source` values without stratifying.
- Reconstructed abstracts are third-party text (OpenAlex withholds plaintext "for legal reasons"): cleaning does not change their licence.

## Who holds this skill
- Expert: Lex (`nltk-expert`), Curator (`dataset-expert`).
- Working: Syntax (`spacy-expert`), Pipeline (`pipeline-engineer`), Pyodide (`pyodide-engineer`).

## References
- `docs/nltk-research.md` §2.2–2.3, §2.6 (tokenizers, stopwords, spam in collocations); `docs/academic-datasets.md` (inverted index, licences, language fields); `docs/research-methodology.md` (exclusion logging).
- `knowledge/nltk-expert/`, `knowledge/dataset-expert/` (agent notes, when present).
- OpenAlex work attributes: https://help.openalex.org/data/works/attributes/ · NLTK tokenize API: https://www.nltk.org/api/nltk.tokenize.html · Python `unicodedata`: https://docs.python.org/3/library/unicodedata.html (sources verified 2026-12-03 via the docs above; the Python docs URL is a standard reference not re-fetched in this step).
