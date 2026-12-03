# NLTK tokenizers: word_tokenize, sent_tokenize, punkt_tab, RegexpTokenizer

Owner: `nltk-expert` (Lex). Verified: 2026-12-03. Versions: NLTK 3.9.2 in `.venv` (build pin is 3.9.4); NLTK 3.9.4 in Pyodide 314.0.8.

## Key facts

- `sent_tokenize(text, language='english')` returns sentences using NLTK's "recommended sentence tokenizer (currently PunktSentenceTokenizer ...)" (API docs).
- `word_tokenize(text, language='english', preserve_line=False)` uses "an improved TreebankWordTokenizer along with PunktSentenceTokenizer" (API docs). It first splits sentences unless `preserve_line=True`.
- Since NLTK 3.9 (2024-08-18) Punkt parameters come from the pickle-free **`punkt_tab`** package. The ChangeLog entry reads: "Replace pickled models (punkt, chunker, taggers) by new pickle-free '_tab' packages" (fix for CVE-2024-39705). You therefore need `nltk.download("punkt_tab")`, not `punkt`.
- `PunktTokenizer(lang='english')` is the direct class. It "loads/saves its parameters from/to data files" (punkt API page).
- `RegexpTokenizer(pattern, gaps=False, discard_empty=True, flags=re.UNICODE|re.MULTILINE|re.DOTALL)`. The pattern "must not contain capturing parentheses", so use `(?:...)` (regexp API page).
- In NLTK ≥ 3.10.4 every `RegexpTokenizer` pattern goes through `nltk.redos` (size, nesting and time limits). See `nltk-data-and-security.md`.

Signatures above were checked with `inspect.signature` on the installed 3.9.2.

## Measured behaviour on academic text (run 2026-12-03, `.venv`, NLTK 3.9.2)

```python
from nltk.tokenize import sent_tokenize, word_tokenize, RegexpTokenizer, PunktTokenizer
t = ("Large language models (LLMs), e.g. ChatGPT-4o, were used in K-12 settings "
     "(n = 1,245; p < .05). Results et al. 2023 showed gains vs. baseline. "
     "AI-based tutors didn't help.")
sent_tokenize(t)
# ['Large language models (LLMs), e.g.',
#  'ChatGPT-4o, were used in K-12 settings (n = 1,245; p < .05).',
#  'Results et al.', '2023 showed gains vs. baseline.', "AI-based tutors didn't help."]
```

Known abbreviation errors: the English Punkt model **splits after "e.g." and "et al."**, and handles "vs." correctly. Checking the loaded parameters confirms it: `abbrev_types` has 156 entries, contains `vs`, and does not contain `e.g` or `al`.

### Abbreviation patch (tested in `.venv` and in Pyodide 314.0.8 under Node)

```python
pt = PunktTokenizer("english")
pt._params.abbrev_types.update({"e.g", "i.e", "al", "cf"})
pt.tokenize(t)
# ['Large language models (LLMs), e.g. ChatGPT-4o, were used in K-12 settings (n = 1,245; p < .05).',
#  'Results et al. 2023 showed gains vs. baseline.', "AI-based tutors didn't help."]
```

Caveats:
- `_params` is a private attribute, so pin NLTK and test it.
- The patch affects only this instance. `sent_tokenize()` keeps using its own cached tokenizer, so call `pt.tokenize` explicitly.
- "al" as an abbreviation could merge a real sentence ending in "al."; that is rare in English abstracts but possible, so check with the segmentation evaluation.

### word_tokenize vs RegexpTokenizer

```python
word_tokenize("AI-based tutors didn't help (LLMs), n = 1,245.")
# ['AI-based', 'tutors', 'did', "n't", 'help', '(', 'LLMs', ')', ',', 'n', '=', '1,245', '.']
RegexpTokenizer(r"[A-Za-z][A-Za-z\-]+[A-Za-z]|[A-Za-z]{2,}").tokenize("ChatGPT-4o and AI-based tutors didn't help.")
# ['ChatGPT', 'and', 'AI-based', 'tutors', 'didn', 'help']
```

- `word_tokenize` keeps hyphenated words and numbers, and splits `didn't` into `did` + `n't`, so the negation survives.
- The regexp pattern above drops `n't`, which **destroys the negation cue**. It also cuts `ChatGPT-4o` into `ChatGPT`.
- `PlaintextCorpusReader` defaults to `WordPunctTokenizer`, which gives `['AI', '-', 'based', ..., 'didn', "'", 't', ...]` (measured). Do not mix it with `word_tokenize` output (see `corpus-management.md`).

## Pitfalls

1. A `LookupError` for `punkt` on NLTK ≥ 3.9 means: download `punkt_tab`. NLTK 3.10.4 makes `download('punkt')` fetch `punkt_tab` (PR #3505). The unreleased 3.10.5 makes `nltk.data.load()` refuse the old pickle with a `ValueError` (ChangeLog).
2. Sentence counts include fragments unless you patch abbreviations or use spaCy sentences.
3. Tokenizer choice is task-specific. Never feed regexp tokens into negation, hedging or VADER.

## How this applies to EDUINTEL

- `nlp/nltk_layer.py` keeps two token streams per record. One is `word_tokenize` (case kept) for VADER, negation and hedging. The other is a lower-cased content stream for FreqDist and collocations.
- At build time, sentence boundaries come from spaCy offsets (the agreed contract with `spacy-expert`). In the Pyodide box, use the patched `PunktTokenizer` and label the sentence count as approximate.
- Add unit tests in `tests/unit/` with the "e.g." and "et al." sentence above, so an NLTK upgrade that changes Punkt behaviour fails loudly.
- Record which tokenizer produced each JSON field in `meta`.

## Sources (Verified: 2026-12-03)

- NLTK tokenize API: https://www.nltk.org/api/nltk.tokenize.html
- Punkt API (`PunktTokenizer`): https://www.nltk.org/api/nltk.tokenize.punkt.html
- RegexpTokenizer API: https://www.nltk.org/api/nltk.tokenize.regexp.html
- NLTK ChangeLog (3.9 punkt_tab, 3.10.4 redos and PR #3505, 3.10.5 unreleased): https://github.com/nltk/nltk/blob/develop/ChangeLog
- Measurements: scratch scripts `exp/tok.py` (venv) and `pyo/kbtest.mjs` (Pyodide under Node). See also `docs/nltk-research.md` §2.2.
- Note: the nltk.org API pages are labelled 3.9.2. They lag PyPI (3.10.4).
