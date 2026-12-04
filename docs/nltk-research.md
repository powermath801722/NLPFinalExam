# NLTK in EDUINTEL — verified research note

*EDUINTEL — The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform*
Date verified: **2026-12-03**. Local environment used for experiments: Python venv at `.venv` with **NLTK 3.9.2**, spaCy 3.8.x; NLTK data in `~/nltk_data` (`punkt_tab`, `stopwords`, `vader_lexicon`, `wordnet`). Pyodide experiments: **Pyodide 314.0.8** (npm package) under Node 22, with the CDN wheels checked against `pyodide-lock.json` sha256 hashes.

Experiment corpus: **300 real OpenAlex abstracts** retrieved on 2026-12-03 with the query `search=artificial intelligence education&filter=has_abstract:true` (pages 1–3, 100 per page), with abstracts rebuilt from `abstract_inverted_index`. That is 51,875 alphabetic tokens and 2,311 `sent_tokenize` sentences, mostly from 2020–2026. This is a convenience sample used to check behaviour. It is **not** the EDUINTEL corpus, and none of the numbers below are corpus findings.

Scratch scripts (not part of the repo) are in `/tmp/claude-0/s/026955201255/scratchpad/exp/`: `vader_exp.py`, `nltk_exp.py`, `ld_exp.py`, `hedge_exp.py`. The Pyodide test is in `/tmp/claude-0/s/026955201255/scratchpad/pyo/test.mjs`.

---

## 1. Research question

What should NLTK do in EDUINTEL, and how, so that its outputs are reproducible at Netlify build time (Python → static JSON) and in the browser (Pyodide "Analyze your own abstract" box)? Which NLTK components hold up on academic abstracts about AI in education, and where do they mislead? The weakest points are VADER sentiment on hedged or negated scientific prose and the fact that NLTK has no hedging resource.

## 2. Detailed findings

### 2.1 Versions (important context)

- **PyPI**: the latest NLTK is **3.10.4** (uploaded 2026-10-21). The 3.10.x line started with 3.10.0 (PyPI upload 2026-07-08; the ChangeLog heading says 2026-06-11). NLTK now requires Python ≥ 3.10. Its runtime dependencies are `defusedxml, click, joblib, regex>=2021.8.3, tqdm` (PyPI JSON `requires_dist`).
- **nltk.org release-notes page** still lists 3.9.2 (October 2025) as the newest release. The website is behind PyPI and the GitHub `ChangeLog`. Use PyPI and the ChangeLog as the source of truth.
- **Our venv has 3.9.2.** Pyodide 314.0.8 ships **3.9.4**. Build and browser therefore run different NLTK versions unless we pin (see §4.7).
- **3.10.x is a large security-hardening release.** It introduces a `nltk.pathsec` sandbox, a restricted unpickler, a ReDoS guard on every regex including `RegexpTokenizer` patterns, and downloader changes. Two items in the 3.10.4 ChangeLog matter for us:
  - *Network*: the downloader "refuses a proxied fetch unless `NLTK_ALLOW_PROXIED_URLOPEN=1`". This could matter in CI or build environments that sit behind a proxy.
  - *Data roots*: resources are read only from inside `nltk.data.path`, and "`/tmp` is not a data root". Directories that other accounts can write to are skipped with a warning.
  - 3.10.4 also adds `stopwords.words("english-extended")` (PR #3747). It is **not** available with our 3.9.2 and current stopwords data (measured: `OSError`). Not tested on 3.10.4.
  - The unreleased 3.10.5 entry says `nltk.data.load()` will refuse the retired pickle `punkt` package with a `ValueError` that names `punkt_tab`.

### 2.2 Tokenization

- **punkt → punkt_tab.** NLTK **3.9** (released 2024-08-18) fixed CVE-2024-39705 by replacing pickled models with pickle-free `_tab` packages: "Replace pickled models (punkt, chunker, taggers) by new pickle-free '_tab' packages" (ChangeLog). The ChangeLog contributor line for that block says "3.8.2", but the 3.8.2 PyPI release has **no uploaded files**, so in practice the change arrives with 3.9.
  - From 3.9 on, `sent_tokenize`/`word_tokenize` need `nltk.download("punkt_tab")`. The API docs show `PunktTokenizer()` as the direct class.
  - 3.10.4 also makes a request for `punkt` download `punkt_tab` (PR #3505).
- **Measured `sent_tokenize` on academic text.** The input was: `"Large language models (LLMs), e.g. ChatGPT-4o, were used in K-12 settings (n = 1,245; p < .05). Results et al. 2023 showed gains vs. baseline. AI-based tutors didn't help."`
  - The output split wrongly after **"e.g."** and after **"et al."**. These abbreviations are very common in abstracts.
  - "vs." was handled correctly.
  - **Implication:** sentence counts and per-sentence scores will include fragments unless we add abbreviations (e.g. via `PunktParameters.abbrev_types`, an untested option) or use spaCy sentence boundaries at build time.
- **Measured `word_tokenize` (Treebank-style).**
  - It keeps `ChatGPT-4o`, `K-12`, `AI-based`, `1,245`, `.05` and `vs.` as single tokens.
  - It splits `didn't` → `did`, `n't`.
  - It splits `(LLMs)` into parentheses plus the word.
  - This is good for negation handling and VADER-style processing.
- **`RegexpTokenizer`.** The pattern `[A-Za-z][A-Za-z\-]+[A-Za-z]|[A-Za-z]{2,}` keeps hyphenated words (`AI-based`), drops numbers and punctuation, and splits `ChatGPT-4o` → `ChatGPT`. It also turns `didn't` into `didn`, which **destroys the negation cue**.
  - Use it only for frequency and collocation features, never before negation or sentiment.
  - In NLTK ≥ 3.10.4, every pattern passed to `RegexpTokenizer` goes through `nltk.redos`. Patterns over the size and complexity limits are refused, and matches that run longer than 5 s raise `TimeoutError` (ChangeLog).

### 2.3 Stopwords and a domain extension

- Measured: `stopwords.words('english')` has **198** words in our data package (the same count in Pyodide). It **contains `not`, `no` and `against`**. Removing standard stopwords before negation or hedging analysis therefore deletes the evidence.
- Top non-stopword tokens on the sample: `ai, education, intelligence, artificial, learning, research, students, study, educational, development, …, using, results, paper`. Adding a domain list (`study, studies, paper, research, results, findings, article, using, used, based, approach, propose, …`) removes the genre words and brings up content words (`curriculum, future, content, knowledge, design`).
- The query terms themselves (`ai`, `artificial`, `intelligence`, `education`) dominate every list. They should be a separate "query-term" stoplist for display, because every record in the corpus matches them.

### 2.4 Normalization: WordNetLemmatizer vs PorterStemmer (measured)

| word | WNL (noun default) | WNL pos='v' | Porter |
|---|---|---|---|
| studies | study | study | studi |
| studying | studying | study | studi |
| analyses | analysis | analyse | analys |
| learning | learning | learn | learn |
| generative | generative | generative | gener |
| education / educational | education / educational | — | educ / educ |
| universities | university | universities | univers |
| evaluated | evaluated | evaluate | evalu |

- `WordNetLemmatizer` defaults to POS = noun, so it needs a POS tag to lemmatize verbs.
- Porter produces non-words (`studi`, `gener`) and merges `generative`/`general`-type stems. Those are unacceptable for user-facing term lists.
- **Recommendation:** use **spaCy lemmas** (POS-aware, real words) for the build-time term index, topics and n-grams. Use lowercasing plus optional `WordNetLemmatizer` with a cheap POS heuristic only in the browser box, where spaCy is not available.
  - WordNet is a 10+ MB unzipped resource; this size was not measured and is to be checked.
  - Simpler option: skip lemmatization in the browser and show surface forms.

### 2.5 FreqDist / ConditionalFreqDist

- Measured: `ConditionalFreqDist` keyed by year bucket. Relative frequency per 1,000 non-stopword tokens:

  | bucket | N | chatgpt | generative | intelligent | ethical |
  |---|---|---|---|---|---|
  | ≤2022 | 10,421 | 0.0 | 0.0 | 2.4 | 2.3 |
  | ≥2023 | 23,523 | 0.3 | 0.89 | 2.0 | 2.0 |

  This is the right shape for "terms by year/topic" charts. Always **normalize by `cfd[c].N()`**, because bucket sizes differ more than 2×.

### 2.6 Collocations (measured on 300 abstracts)

- **Raw PMI without a frequency filter is useless here.** All of the top 10 are hapax pairs with the same PMI of 15.66 (`abay kazakh`, `acquisire specifiche`, `adverse repercussions` …).
  - This matches the NLTK collocations HOWTO: the top PMI bigrams are "highly collocated" but "very infrequent. Therefore it is useful to apply filters, such as ignoring all bigrams which occur less than three times."
  - PMI's upper bound grows as counts shrink, so rare pairs win (Church & Hanks 1990 introduced the measure; its bias toward low frequencies is standard textbook knowledge and not re-derived here).
- **With `apply_freq_filter(5)`:**
  - `likelihood_ratio` and `student_t` rank frequent, meaningful terms first: `artificial intelligence` (584), `machine learning`, `higher education`, `elementary school`, `computational thinking`.
  - PMI still favours small fixed names (`guangzhou academy`, `liberal arts`).
  - `chi_sq` mixes both: its top score of 51,875.0 equals N for a pair whose words appear only together.
- **The sample contains noise that collocations expose.**
  - Spam or advertisement text: `aiwalah com`, `link https`, `price description`. This comes from one record.
  - Non-English abstracts (Spanish and Italian pairs in the PMI list).
  - Collocations work as a **data-quality detector** as well as a feature.
  - Recommendation: language-filter and dedupe/spam-filter before NLP. Use the record-level "document frequency ≥ k" filter, not only token frequency.
- **Trigram LLR** (`TrigramCollocationFinder`, freq ≥ 3) was dominated by `artificial intelligence X`. Every top-10 trigram contains the strongest bigram. Trigram LLR largely re-ranks the dominant bigram, so filter trigrams that contain the query bigram or report them separately.
- The finder was built with `BigramCollocationFinder.from_documents(docs)`, which keeps pairs from spanning document boundaries.

### 2.7 Lexical diversity (measured)

- TTR on growing prefixes of the token stream:

  | prefix (tokens) | 50 | 100 | 200 | 500 | 1,000 | 5,000 | 20,000 |
  |---|---|---|---|---|---|---|---|
  | TTR | 0.840 | 0.740 | 0.655 | 0.528 | 0.449 | 0.264 | 0.155 |

  TTR is strongly length-dependent.
- Per-abstract results over 249 abstracts with ≥ 100 tokens:

  | measure | Pearson r with length | median |
  |---|---|---|
  | TTR | **−0.399** | 0.598 |
  | MATTR (window 50, hand-written) | **0.083** | 0.781 |
  | MTLD (hand-written, threshold 0.72, bidirectional average) | **0.087** | 68.9 |

- NLTK has no MTLD/MATTR functions (not found in the 3.9.2 API we used). Our implementations are simplified: the MTLD partial-factor handling follows the common description and has **not** been validated against a reference implementation. Abstract lengths: median 158.5 tokens, maximum 1,686, and some records have 0 tokens.

### 2.8 Text / concordance

- `nltk.Text(tokens).concordance("ethical", width=90, lines=5)` printed 5 of 71 matches.
- `concordance_list()` returns objects with `.line`, `.left`, `.right` and others, which can be serialized to JSON for keyword-in-context (KWIC) views.
- `concordance()` *prints* rather than returns, so use `concordance_list()` in the pipeline.

### 2.9 VADER: how it works (verified in source and README) and how it behaves on academic text (measured)

**How it works**

- The lexicon has **7,502 entries** (measured `len(sia.lexicon)`). Each entry is a mean valence on a −4…+4 scale from 10 pre-screened human raters. Features with a non-zero mean and SD < 2.5 were kept (vaderSentiment README).
- The paper abstract describes a lexicon "specifically attuned to sentiment in microblog-like contexts" plus "five general rules that embody grammatical and syntactical conventions for expressing and emphasizing sentiment intensity". Tweets: F1 0.96 for VADER vs 0.84 for individual human raters (Hutto & Gilbert 2014).
- Rule constants as implemented in NLTK `nltk/sentiment/vader.py` (3.9.2):
  - booster increment `B_INCR = 0.293`
  - ALL-CAPS increment `C_INCR = 0.733`
  - negation scalar `N_SCALAR = -0.74`, applied when a negator from `NEGATE` appears within the 3 preceding tokens, with decay ×0.95 / ×0.9 for distance 2 / 3
  - "but" rule: sentiment before the first "but" ×0.5, after it ×1.5
  - "!" amplifier 0.292 per mark, capped at 4
  - idiom and "least" checks
- **Compound normalization:** `score / sqrt(score² + alpha)` with **`alpha = 15`**. This saturates quickly: a raw sum of about 4 already gives ≈ 0.72.
- **Thresholds** (vaderSentiment README, "Typical threshold values (used in the literature cited on this page)"): positive ≥ 0.05; neutral strictly between −0.05 and 0.05; negative ≤ −0.05.
- The README also says VADER can process longer texts by "decomposing paragraphs, articles/reports/publications … into sentence-level analyses". In other words, the authors' own guidance is to score sentences.

**Lexicon lookups relevant to the domain (measured):**

- `significant` 0.8 (`significantly` is absent)
- `improve` 1.9, `improved` 2.1
- `positive` **2.6**, `negative` **−2.7**
- `effective` 2.1, `ethical` 2.3, `engagement` 2.0, `success` 2.7, `support` 1.7, `promising` 1.7, `integrity` 1.6
- `risk` −1.1, `bias` −0.4, `limited` −0.9, `lack` −1.3, `cheating` −2.6, `harm` −2.5, `no` −1.2
- absent: `effect`, `outcomes`, `suggest`, `modest`, `plagiarism`, `concern(s)`, `hallucination`, `enhance(d)`

**Measured `polarity_scores()['compound']`** (NLTK 3.9.2; identical −0.3412 for the first sentence in Pyodide/NLTK 3.9.4):

| sentence | compound | reading |
|---|---|---|
| The intervention did not significantly improve outcomes. | **−0.3412** | negation flips "improve"; plausible as "negative result" |
| The intervention significantly improved outcomes. | 0.4767 | |
| Results suggest a modest positive effect. | **0.5574** | hedge ("suggest", "modest") ignored; "positive" drives it |
| No significant differences were found. | **−0.1027** | a null result labelled *negative* |
| No significant differences … between the experimental and control groups. | −0.1027 | |
| There was a significant negative correlation between anxiety and achievement. | **−0.5574** | statistical sign read as sentiment |
| There was a significant positive correlation between anxiety and dropout. | **0.5719** | an undesirable finding scored positive |
| ChatGPT may pose risks to academic integrity. | **0.128** | an ethics warning scored *positive* ("integrity" +1.6 > "risks") |
| Students … reported higher engagement, but learning gains were not significant. | 0.4959 | "but" rule does not rescue it |
| AI-generated feedback reduced students' anxiety. | −0.1779 | a good outcome scored negative |
| The chatbot reduced cheating. | **−0.5574** | a good outcome scored strongly negative |
| Concerns about bias and privacy remain. | −0.1027 | only "bias" counts |
| This study examines the use of large language models in higher education. | 0.0 | |
| Findings indicate … effective for at-risk students. | 0.4767 | |
| The results were mixed. / Further research is needed. | 0.0 / 0.0 | |
| We found no evidence that the tool harmed learning. | **−0.6486** | a reassuring finding scored strongly negative |
| The effect was not statistically significant (p = .34). | −0.1511 | |
| AI tutoring substantially improved test scores! | 0.5697 | |

**Corpus-level saturation (300 abstracts):**

| how VADER is applied | positive | neutral | negative | median compound | share with \|compound\| > 0.9 |
|---|---|---|---|---|---|
| whole abstract | 272 | 25 | 3 | **0.9524** | **66%** |
| mean of sentence compounds | 267 | 32 | 1 | 0.3114 | 0.3% |

- Whole-document VADER compresses almost every abstract into "very positive". Sentence-level averaging removes the saturation but is still ~89% "positive".
- Academic abstracts use promotional and evaluative vocabulary (`effective`, `improve`, `support`, `success`) that VADER reads as sentiment.

**Conclusion.** VADER measures *lexical evaluative polarity*, not the direction or strength of a research finding. Do not present it as "sentiment of the research" or "does AI work". At most present it as "evaluative tone (lexicon-based, uncalibrated for academic prose)".

### 2.10 Negation

- `nltk.sentiment.util.mark_negation(tokens, double_neg_flip=False, shallow=False)` appends `_NEG` to every token after a negator until clause punctuation `^[.:;!?]$`. The negator set is `never, no, nothing, nowhere, noone, none, not, havent, …, didnt, isnt, arent, aint` or `n't`.
- Measured behaviours:
  1. The regex is **case-sensitive**. `"No significant differences …"` with a capital N was *not* marked; the lowercase version was.
  2. **Commas do not end scope.** In `no significant differences were found , but engagement increased .` everything up to the period was marked, including `but_NEG engagement_NEG increased_NEG`.
  3. A semicolon does end scope.
  4. `"Not only did the tool help"` was not marked: capitalized `Not` (and "not only" is not a real negation anyway).
  5. It works with `word_tokenize` output (`n't` → `help_NEG`).
- **Implication:** lowercase first, end scope at commas and "but"/"however", and whitelist "not only". Use it only as a feature generator (e.g. counting negated evaluative terms), not as a sentiment model.
- VADER's own negation (above) is a separate mechanism: a 3-token look-back with the −0.74 scalar.

### 2.11 Hedging and boosting: no NLTK resource exists

- Nothing in NLTK's data index or API provides a hedging or uncertainty lexicon. This is a negative finding: we found none in the modules we used or on the data page. VADER has a few dampeners ("kind of", "sort of", "somewhat"-type `B_DECR` items) but they scale sentiment; they do not flag hedges.
- The theory basis (citations verified via DOI / OpenAlex):
  - Hyland, K. (1996), *Writing without conviction? Hedging in science research articles*, Applied Linguistics 17(4):433–454.
  - Hyland, K. (1998), *Hedging in Scientific Research Articles*, John Benjamins (Pragmatics & Beyond NS 54).
  - Hyland, K. (1998), *Boosting, hedging and the negotiation of academic knowledge*, Text 18(3).
  - Hedges (may, might, suggest, appear, likely, possibly) withhold full commitment. Boosters (clearly, demonstrate, show, confirm) express certainty.
- **Measured prototype** (27 seed hedges, 20 seed boosters, token match, 2,311 sentences):
  - 7.4% of sentences contain ≥ 1 hedge; 5.0% contain ≥ 1 booster.
  - Top hedges: `potential` (62), `may` (31), `could` (17), `suggest` (14), `indicate` (10).
  - Top boosters: `showed` (28), `show` (27), `significantly` (15).
  - **Precision problem:** "potential" is mostly the noun ("the potential of AI"), not epistemic hedging. "show" is often neutral reporting ("we show how…"). Only 1 capitalized "May" token appeared (the month risk is small but real).
  - This is why the lexicon must be POS-aware (spaCy at build time) and validated by hand (§7).

### 2.12 NLTK data and reproducibility

- nltk.org/data says to set **`NLTK_DATA`** when data is not in a standard location, and documents `python -m nltk.downloader -d <dir> <pkg>`.
- `nltk.download` fetches the *current* package from the data index; packages are not versioned by NLTK release. 3.9.2 notes "Update download checksums to use SHA256 in built index".
- Reproducibility therefore needs vendoring or checksumming the data we use, not just pinning `nltk`.

### 2.13 NLTK in Pyodide (verified)

- **Current stable Pyodide is 314.0.8.** Evidence:
  - pyodide.org/en/stable page title "Version 314.0.8"
  - npm `pyodide` latest 314.0.8
  - jsdelivr `pyodide/v314.0.8/full/pyodide-lock.json`: Python **3.14.2**, `abi_version` 2026_0, emscripten 5.0.3, 357 packages
  - The versioning scheme changed from 0.x to 314.x; earlier locks seen: 0.26.4, 0.27.7, 0.28.3, 0.29.3.
- **`nltk` is included.** Version **3.9.4**, `depends: ['regex']` (regex 2026.3.32 wasm wheel), wheel 1.24 MB, regex wheel 0.20 MB. The `pyodide-recipes` `meta.yaml` agrees (3.9.4, run requirement `regex`).
  - Version history: 0.26.4 and 0.27.7 shipped nltk 3.8.1 (deps `regex, sqlite3`); 0.28.3 and 0.29.3 shipped 3.9.1.
- **Executed in Pyodide 314.0.8 under Node 22** with `loadPackage("nltk")`, NLTK data copied into the Emscripten FS at `/home/pyodide/nltk_data`:
  - `nltk.__version__` = 3.9.4 on Python 3.14.2
  - `joblib`, `click` and `tqdm` are **not installed** (ModuleNotFoundError), yet the tested modules all work: `SentimentIntensityAnalyzer` (compound −0.3412, the same as native), `sent_tokenize` (punkt_tab), `word_tokenize`, stopwords (198), `BigramCollocationFinder` + `likelihood_ratio`.
  - **`nltk.download("vader_lexicon")` failed** with `RuntimeError: TLS not supported in this environment`, after a `Security Violation [pathsec.urlopen]` warning.
  - Pyodide docs agree: no raw sockets, CORS limits, use `pyodide.http.pyfetch`; `FetchResponse.unpack_archive()` can unpack a zip into the FS.
  - **Not tested in a real browser.** Under Node the cause is the stub `ssl` module. In browsers, urllib has no socket path. The conclusion (do not call `nltk.download` in the browser) is the same in both cases, but the browser error message is unverified.
- Download weight (measured file sizes):
  - `pyodide.asm.wasm` 9.6 MB, `python_stdlib.zip` 2.5 MB, nltk + regex wheels ≈ 1.45 MB
  - `vader_lexicon.zip` 90 KB, `stopwords.zip` 38 KB
  - `punkt_tab.zip` is 4.3 MB (all languages), but `punkt_tab/english/` is only 248 KB, so ship only English.

### 2.14 Statistical interpretation

- Collocation scores (PMI, t, χ², LLR) measure **association strength** and rank candidates. They are not evidence of a scientific effect.
- t and χ² have significance-test forms, but their independence assumptions are violated by text (burstiness, non-independent tokens). With thousands of candidate pairs, any p-value-style cutoff faces massive **multiple comparisons**.
- Dunning (1993) introduced LLR precisely because χ²/t approximations break down for rare events. Treat the scores as **ranks** and present them as "strongly associated pairs", never as "statistically significant".
- The same applies to year-over-year term-frequency differences: report effect sizes such as rate per 1,000 tokens or log-ratio, with document counts. Any test must state its correction (e.g. Benjamini–Hochberg) or carry no significance claim.

## 3. Technical implications

1. **Two NLTK versions in play.** Build is CPython with our pinned NLTK; the browser is Pyodide 314.0.8 with NLTK 3.9.4. Pin the build to **`nltk==3.9.4`** so the browser and build outputs match. Moving to 3.10.x requires re-checking the stricter data-root and proxy rules on Netlify.
2. **Sentence splitting quality limits sentence-level metrics.** "e.g." and "et al." cause false splits. Prefer spaCy sentences at build time, and apply an abbreviation patch in the browser.
3. **Tokenizer choice depends on the task.** Use `word_tokenize` for negation, VADER and hedging; use `RegexpTokenizer` or spaCy for frequency and collocations.
4. **VADER cannot be headline analytics.** Whole-abstract scores saturate (median 0.95). Sentence-level scores remain domain-misaligned (null results, statistical "negative/positive", "reduced cheating").
5. **Hedging needs our own resource plus POS filtering**, with an evaluation.
6. **Browser data must be shipped as static files** and written into the Pyodide FS. `nltk.download` must not be used there.
7. **Data cleaning comes before NLTK**: language identification, dedupe, and spam detection. Collocations exposed ad text in a 300-record sample.

## 4. Implementation recommendations

### 4.1 Module layout (build time, Python)

> **Superseded in part by ADR-0002 (2026-12-04):** NLTK consumes spaCy sentence offsets as `{"record_id", "sentences": [[start, end], ...]}`; any `"sents"` key below is the original proposal. Pure functions shared with the browser live in `nlp/nltk_core.py` (ADR-0004).


```
pipeline/nlp_nltk.py
  setup_nltk_data(data_dir: str) -> None          # sets NLTK_DATA / nltk.data.path; verifies sha256 of vendored zips
  tokenize_record(text) -> {"sents": [...], "tokens": [...]}   # word_tokenize, lowercased copy kept separately
  build_stoplists() -> {"base": [...], "domain": [...], "query": [...], "keep": ["not","no","nor","never","against"]}
  term_freqs(records, by="year") -> ConditionalFreqDist        # uses spaCy lemmas when available
  collocations(records, n=2, measure="likelihood_ratio", min_freq=5, min_docs=3, top_k=50)
  lexical_diversity(tokens) -> {"ttr":..,"mattr50":..,"mtld":..,"n_tokens":..}
  vader_tone(sents) -> per-sentence compound + summary
  hedge_boost(sents, lexicon) -> counts + matched spans
  negation_spans(tokens) -> patched mark_negation (lowercase, comma/"but" scope end)
  kwic(term, tokens, width=80, lines=20) -> concordance_list → JSON
```

### 4.2 JSON outputs (static, written to `site/data/`)

`terms_by_year.json`

```json
{"meta":{"nltk":"3.9.4","stoplists":"stoplists-v1","lemmatizer":"spacy-en_core_web_sm-<ver>","generated":"<iso>"},
 "years":{"2023":{"n_tokens":23523,"n_docs":46,"top":[{"term":"generative","count":21,"per_1k":0.89,"docs":14}]}}}
```

`collocations.json`

```json
{"meta":{"measure":"likelihood_ratio","min_freq":5,"min_docs":3,"window":2,"note":"association strength, not significance"},
 "bigrams":[{"ngram":["machine","learning"],"score":358.18,"freq":39,"docs":31,"pmi":7.9}]}
```

- Include `pmi` only as a secondary column. Sort by LLR (or t), not by PMI.
- The `pmi` and `docs` values above are illustrative placeholders. Only `score` and `freq` for "machine learning" were measured.

`record_nlp/<id>.json` (per abstract)

```json
{"id":"W...","n_tokens":158,"n_sents":7,
 "lexdiv":{"ttr":0.60,"mattr50":0.78,"mtld":68.9},
 "tone":{"model":"vader-nltk","sent_compound":[0.0,0.4767,-0.1027],"mean":0.12,"label_thresholds":[-0.05,0.05],"caveat":"lexicon tone, not finding direction"},
 "hedging":{"hedges":[{"sent":2,"cue":"suggest","pos":"VERB"}],"boosters":[],"hedge_rate_per_sent":0.14,"lexicon":"eduintel-hedge-v1"},
 "negation":{"negated_evaluatives":[{"sent":1,"cue":"not","scope":["significantly","improve","outcomes"]}]}}
```

### 4.3 Stoplists

- Version the stoplists as JSON (`stoplists-v1.json`).
- The base list is NLTK English (198) **minus** `{not, no, nor, never, against}` for any negation-aware feature.
- Domain list: `study, studies, paper, research, results, result, findings, article, also, using, used, use, based, however, may*, approach, propose, proposed, provide, provides, among, within, furthermore, moreover`.
  - (*) Do **not** drop `may`/`might`/`could` before hedging analysis. Keep a separate list per task.
- Query list: `ai, artificial, intelligence, education, educational`. Hide these from "top terms" views but keep them in collocations.

### 4.4 Collocations

- Use `BigramCollocationFinder.from_documents(token_lists)`.
- Filters: `apply_word_filter(stop or len<3)`, `apply_freq_filter(5)`, plus a **document-frequency filter** (≥ 3 records; compute it ourselves). The document-frequency filter stops one spam or long record from dominating.
- Rank by `likelihood_ratio`, and show `student_t` and `pmi` as columns.
- For trigrams, drop candidates that contain the bigram `artificial intelligence`, or show them in a separate list.

### 4.5 VADER policy

- Score **sentences only** and report the distribution: share of sentences ≥ 0.05 / ≤ −0.05, and the mean.
- Call it **"evaluative tone (VADER, experimental)"** in the UI.
- Add an optional **domain neutralization list**: set `positive`, `negative`, `significant`, `correlation`-adjacent terms and `integrity` to 0 by editing a copy of `sia.lexicon`, and document the changes.
- Never aggregate tone into "evidence that AI works".

### 4.6 Hedging lexicon (`eduintel-hedge-v1.json`)

- Entries: `{cue, type: hedge|booster, pos_required, pattern, source: "Hyland 1996/1998 category", notes}`.
- Seed it from Hyland's categories (modal verbs, epistemic lexical verbs, adverbs, adjectives) and expand it from the corpus with concordance review.
- Require POS filtering at build time: e.g. `potential` only as ADJ (and even then it is mostly not epistemic), `show` only with a finding complement.
- Multi-word cues: "to some extent", "it is possible that", "in line with".
- In the browser, apply token-only matching and label it as approximate.

### 4.7 Reproducibility

- `requirements.txt`: `nltk==3.9.4` (to match Pyodide 314.0.8). Optionally document a planned move to 3.10.x after testing.
- Vendor the NLTK data zips we use (`punkt_tab` English only, `stopwords`, `vader_lexicon`, optionally `wordnet`) into `nlp_data/nltk_data/` with a `SHA256SUMS` file.
  - Alternatively download them at build time with `python -m nltk.downloader -d $NLTK_DATA punkt_tab stopwords vader_lexicon` and verify the checksums afterwards.
  - Set `NLTK_DATA` in `netlify.toml` `[build.environment]`.
- Record `nltk.__version__`, data checksums and the Pyodide version in every JSON `meta`.

### 4.8 Browser (Pyodide)

- Pin `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` and call `await pyodide.loadPackage("nltk")`.
- Fetch our own `/nlp_data/vader_lexicon.zip`, `stopwords.zip`, `punkt_tab_en.zip` and the hedge JSON with `pyfetch(...)`, then `await resp.unpack_archive(extract_dir="/home/pyodide/nltk_data/...")`. Alternatively write the bytes via `pyodide.FS.writeFile`.
- Then `nltk.data.path.insert(0, "/home/pyodide/nltk_data")`.
- Never call `nltk.download` in the browser.
- Run the analysis in a Web Worker so the UI stays responsive. Pyodide documents that threading and sockets are unavailable, and blocking work on the main thread freezes the UI.
- The browser box returns the same `record_nlp` shape as the build, so the UI can show "your abstract vs corpus distribution".

## 5. Limitations and uncertainties

- The VADER and collocation numbers come from **NLTK 3.9.2** (venv). Only one VADER sentence was re-checked on 3.9.4 in Pyodide, and it was identical. Small differences across versions are possible.
- The 300-abstract sample is a convenience sample from one OpenAlex search. Its frequencies, collocations and saturation rates are **illustrations**, not EDUINTEL results.
- Pyodide was tested **under Node**, not in a browser. Browser behaviour of `nltk.download`, memory and timing are **untested hypotheses**.
- Absent `joblib`/`click`/`tqdm` did not break the tested modules, but other NLTK modules (e.g. downloader UI, CLI) may fail.
- The `punkt_tab` abbreviation-patch approach (`PunktParameters.abbrev_types` / `PunktTokenizer` customization) is **not tested**.
- `english-extended` stopwords (3.10.4) are not tested.
- The effect of the 3.10.x `pathsec` rules (data roots, proxied fetch refusal) on Netlify builds is **not tested**.
- The MTLD/MATTR implementations are simplified and not validated against a reference tool.
- The hedge/booster seed lists are ours, *inspired by* Hyland's categories. They are not Hyland's published lists; we did not reproduce his inventory, and its exact contents were not verified here. Precision is known to be poor without POS filtering ("potential").
- Hyland 1998 *Text* 18(3) page range was not verified. The 2005 first edition of Hyland's *Metadiscourse* was not verified; only a 2018 Bloomsbury record (DOI 10.5040/9781350063617) was seen.
- We read the VADER paper's **abstract and metadata** (AAAI OJS page). The full PDF was not retrieved: the GitHub copy returned 404. Rule constants were verified in NLTK source, not in the paper.

## 6. Sources (all verified 2026-12-03)

- NLTK ChangeLog (develop): https://github.com/nltk/nltk/blob/develop/ChangeLog — 3.9 punkt_tab and CVE-2024-39705; 3.9.3/3.9.4 notes; 3.10.0–3.10.4 security changes; english-extended stopwords; 3.10.5 unreleased.
- NLTK on PyPI (versions, upload dates, requires_dist): https://pypi.org/project/nltk/
- NLTK release notes page (lags PyPI): https://www.nltk.org/news.html
- NLTK data installation (`NLTK_DATA`, `python -m nltk.downloader -d`): https://www.nltk.org/data.html
- NLTK Punkt API (`PunktTokenizer`): https://www.nltk.org/api/nltk.tokenize.punkt.html
- NLTK collocations HOWTO (frequency filters, measures): https://www.nltk.org/howto/collocations.html
- NLTK sentiment HOWTO (`mark_negation` usage): https://www.nltk.org/howto/sentiment.html
- NLTK VADER source (constants, `normalize(alpha=15)`, rules): https://github.com/nltk/nltk/blob/develop/nltk/sentiment/vader.py (read from installed 3.9.2)
- NLTK `mark_negation` source: https://github.com/nltk/nltk/blob/develop/nltk/sentiment/util.py (read from installed 3.9.2)
- vaderSentiment README (thresholds ±0.05, lexicon construction, sentence-level guidance): https://github.com/cjhutto/vaderSentiment
- Hutto, C. & Gilbert, E. (2014). VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text. *Proc. ICWSM* 8(1), 216–225. https://doi.org/10.1609/icwsm.v8i1.14550 (abstract page: https://ojs.aaai.org/index.php/ICWSM/article/view/14550)
- Pyodide stable docs (version 314.0.8): https://pyodide.org/en/stable/ ; Python compatibility / WASM constraints: https://pyodide.org/en/stable/usage/wasm-constraints.html ; `pyodide.http` (pyfetch, unpack_archive, network limitations): https://pyodide.org/en/stable/usage/api/python-api/http.html
- Pyodide lock file: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json (also v0.26.4, v0.27.7, v0.28.3, v0.29.3)
- Pyodide nltk recipe: https://github.com/pyodide/pyodide-recipes/blob/main/packages/nltk/meta.yaml
- Hyland, K. (1996). Writing without conviction? Hedging in science research articles. *Applied Linguistics* 17(4), 433–454. https://doi.org/10.1093/applin/17.4.433
- Hyland, K. (1998). *Hedging in Scientific Research Articles*. John Benjamins (Pragmatics & Beyond NS 54). https://doi.org/10.1075/pbns.54
- Hyland, K. (1998). Boosting, hedging and the negotiation of academic knowledge. *Text* 18(3). https://doi.org/10.1515/text.1.1998.18.3.349
- McCarthy, P. M. & Jarvis, S. (2010). MTLD, vocd-D, and HD-D: A validation study of sophisticated approaches to lexical diversity assessment. *Behavior Research Methods* 42(2), 381–392. https://doi.org/10.3758/BRM.42.2.381
- Covington, M. A. & McFall, J. D. (2010). Cutting the Gordian Knot: The Moving-Average Type–Token Ratio (MATTR). *Journal of Quantitative Linguistics* 17(2), 94–100. https://doi.org/10.1080/09296171003643098
- Dunning, T. (1993). Accurate methods for the statistics of surprise and coincidence. *Computational Linguistics* 19(1), 61–74. (bibliographic record via OpenAlex; ACL Anthology: https://aclanthology.org/J93-1003/ — URL not fetched)
- Church, K. W. & Hanks, P. (1990). Word association norms, mutual information, and lexicography. *Computational Linguistics* 16(1), 22–29. (bibliographic record via OpenAlex; ACL Anthology: https://aclanthology.org/J90-1003/ — URL not fetched)
- OpenAlex API (experiment sample): https://api.openalex.org/works

## 7. Verified facts vs. recommendations

| # | Statement | Status | How verified |
|---|---|---|---|
| 1 | Latest NLTK on PyPI is 3.10.4 (2026-10-21); requires Python ≥ 3.10 | Verified | PyPI JSON |
| 2 | punkt_tab replaced pickled punkt in 3.9 (CVE-2024-39705); 3.8.2 has no PyPI files | Verified | ChangeLog + PyPI JSON |
| 3 | 3.10.4 sandbox: proxied fetch refused unless `NLTK_ALLOW_PROXIED_URLOPEN=1`; `/tmp` not a data root; regex guard | Verified (docs only) | ChangeLog; not exercised on 3.10.x |
| 4 | Pyodide stable = 314.0.8, Python 3.14.2, includes nltk 3.9.4 (dep: regex) | Verified | pyodide.org page, npm, pyodide-lock.json, recipe |
| 5 | NLTK 3.9.4 tokenizers, VADER, stopwords, collocations run in Pyodide with data written to the FS | Verified (Node only) | Executed `test.mjs` |
| 6 | `nltk.download` fails in Pyodide | Verified under Node (`TLS not supported`); browser untested | Experiment + Pyodide docs |
| 7 | VADER: 7,502 lexicon entries; alpha = 15; N_SCALAR −0.74; B_INCR 0.293; but-rule 0.5/1.5 | Verified | NLTK 3.9.2 source + runtime |
| 8 | Thresholds ±0.05 are the authors' typical values | Verified | vaderSentiment README |
| 9 | VADER numbers in §2.9 tables | Verified (measured) | `vader_exp.py`, `nltk_exp.py` |
| 10 | Whole-abstract VADER saturates (median 0.9524; 66% \|c\| > 0.9) on the 300-abstract sample | Verified (sample only) | `nltk_exp.py` |
| 11 | `sent_tokenize` splits after "e.g." and "et al." | Verified (measured) | `nltk_exp.py` |
| 12 | NLTK English stopwords = 198 and include not/no/against | Verified | runtime |
| 13 | `mark_negation` is case-sensitive; commas don't end scope | Verified | runtime + source regex |
| 14 | Raw PMI top-10 = hapaxes; LLR/t with freq ≥ 5 give meaningful terms | Verified (sample) | `nltk_exp.py`; consistent with HOWTO |
| 15 | TTR r = −0.399 with length; MATTR 0.083; MTLD 0.087 | Verified (sample, own implementations) | `ld_exp.py` |
| 16 | NLTK has no hedging lexicon | Verified as far as checked (API/data used); absence claim | Inspection |
| 17 | Hyland 1996/1998 citations exist as given | Verified | DOI/OpenAlex |
| 18 | Pin build to `nltk==3.9.4` to match Pyodide | Recommendation | — |
| 19 | Use spaCy lemmas and sentences at build time; NLTK for counts, collocations, VADER, negation, hedging, KWIC | Recommendation | — |
| 20 | LLR ranking + freq ≥ 5 + doc-freq ≥ 3; PMI secondary | Recommendation | — |
| 21 | VADER sentence-level only, labelled "evaluative tone (experimental)", domain-neutralized lexicon copy | Recommendation | — |
| 22 | Custom `eduintel-hedge-v1` lexicon with POS constraints | Recommendation | — |
| 23 | Vendor NLTK data with SHA256SUMS; set `NLTK_DATA`; ship only English punkt_tab to browser | Recommendation | — |
| 24 | Pyodide: pyfetch + `unpack_archive` into FS, Web Worker | Recommendation (pyfetch/unpack_archive API verified in docs; flow not browser-tested) | — |
| 25 | Treat association scores as ranks; no significance claims without multiple-comparison correction | Recommendation | — |

## Evaluation plan

1. **Hedging/booster lexicon.**
   - Draw a stratified random sample of ~300 sentences from the EDUINTEL corpus.
   - Two annotators label hedge/booster/none per cue, using a short guideline based on Hyland's categories. Report Cohen's κ.
   - Report **precision per cue** (to prune cues like "potential") and recall on the sample. Repeat with and without spaCy POS constraints.
2. **VADER vs human "evaluative tone".**
   - On ~200 sentences, humans label tone (positive / neutral / negative evaluation of AI in education) and, separately, *finding direction* (positive / null / negative result).
   - Report the confusion matrix, macro-F1 and Spearman correlation for VADER (default and domain-neutralized lexicon) against both labels. We expect agreement with finding direction to be poor; §2.9 sentences are seed test cases.
3. **Collocations: face validity.**
   - Two reviewers rate the top 50 bigrams per measure (LLR, t, PMI with freq ≥ 5) as meaningful term / noise / data-quality artefact.
   - Report the share of meaningful terms per measure. Use the artefacts to improve cleaning.
4. **Sentence segmentation.** Count false splits on 100 abstracts for NLTK punkt_tab vs spaCy. This decides which segmenter feeds the sentence-level metrics.
5. **Build/browser parity.** Run a fixed test set of abstracts through the build pipeline and the Pyodide box. All JSON fields must match exactly (same NLTK version and data checksums). Run this check in CI.
