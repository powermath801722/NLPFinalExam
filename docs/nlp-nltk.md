# NLTK layer: functions, outputs, limitations and build/browser parity

**Owner:** Lex (`nltk-expert`). **Date:** 2026-12-04 (updated after the Phase 10 Lex↔Syntax cross-review, `reports/review-nltk-spacy.md`). **Code:** `nlp/nltk_core.py` (core 1.0.0), `nlp/nltk_layer.py` (layer 1.0.0), `nlp/lexicons/*.json`, `scripts/nltk_data/provision.py`, `nlp/nltk_data/`.

## 1. Question this document answers

What does the NLTK layer compute, with which parameters and output shapes? Where does it mislead? How do the Netlify build and the Pyodide "Analyze Your Own Research" panel give the same answer?

## 2. Findings: modules and functions

### 2.1 Two modules, one implementation

| Module | Runs in | May use | Purpose |
|---|---|---|---|
| `nlp/nltk_core.py` | build (CPython 3.13, nltk 3.9.4) **and** browser (Pyodide 314.0.8, CPython 3.14, nltk 3.9.4) | stdlib + `nltk` only; no file or network I/O except NLTK data lookup | single-document functions, embedded lexicons |
| `nlp/nltk_layer.py` | build only | `nlp.nltk_core`, NLTK collocations, file I/O for data setup and lexicon export | per-record features from spaCy offsets, corpus statistics |

Pipeline copies `nlp/nltk_core.py` to `site/py/nltk_core.py` unchanged (ADR-0004). A unit test parses its imports and fails if anything other than `__future__, collections, nltk, os, re, statistics, typing, unicodedata` is imported.

### 2.2 `nlp/nltk_core.py`: public functions

| Function | Parameters | Output |
|---|---|---|
| `configure_nltk_data(data_dir)` | directory in NLTK layout, or `None` | Restricts all lookups to that directory and clears cached resources. Auto-called with `<module dir>/nltk_data` if it exists. |
| `fold_chars(text)` | any string | One-for-one fold of Unicode dashes/minus to `-` and curly quotes/primes to straight quotes. Length and therefore every offset is unchanged. Applied inside tokenisation, `sentence_tone` and cue alignment, so un-normalised corpus text (spaCy offsets index the raw abstract) is read exactly like the normalised browser text: `didn’t` keeps its `n't` negation cue. Added in Phase 10 (regression test). |
| `normalize_text(text)` | raw string | NFKC; soft hyphens removed; Unicode dashes and minus to `-`; curly quotes to straight; whitespace collapsed; trailing `©`/`(c)`/`copyright` + year or "the author(s)" removed. No words removed. |
| `split_sentences(text)` | string | `[(start, end), ...]`. NLTK Punkt (English `punkt_tab`) plus extra abbreviation types `al, approx, cf, e.g, eq, etc, fig, i.e, vs`. Browser and build fallback only: spaCy owns corpus sentences (ADR-0002). |
| `tokenize(text, sentences=None)` | string, optional offsets | `word_tokenize(fold_chars(sentence), preserve_line=True)` per sentence. Case and punctuation are kept, and `didn't` becomes `did` + `n't`. |
| `word_tokens(tokens)` | tokens | lower-cased tokens containing a letter or digit (the denominator for per-1,000 rates and lexical diversity) |
| `content_tokens(tokens, exclude_query_terms=False)` | tokens | Lower-cased alphabetic (hyphen allowed) words of length 2 or more, not on the stoplist. The stoplist is NLTK English (198 words) minus `not, no, nor, against` (and other negators), plus `domain_stopwords.words`. Query terms (`ai, artificial, intelligence, education, educational`) are excluded only on request. |
| `sentence_tone(sentence)` | one sentence | `{compound, pos, neg, neu, label}`, 4 dp. `label`: `evaluative_positive` if compound >= 0.05, `evaluative_negative` if <= -0.05, otherwise `neutral_descriptive`. |
| `hedge_negation(sentence)` | one sentence | `{hedges, boosters, negations, hedged, negated}`; each cue `{cue, text, token_index, start, end}` (sentence-relative char offsets); negations add `scope` (tokens) and `scope_end`. |
| `lexical_diversity(tokens, window=50, threshold=0.72)` | tokens (caller lower-cases) | `{n_tokens, n_types, ttr, mattr, mattr_window, mattr_is_ttr, mtld, mtld_threshold, comparable}`. `comparable` is false below 100 tokens. Values are `None` for empty input; `mtld` is `None` when undefined. |
| `analyze_text(text, sentences=None)` | text; optional `[[start, end], ...]` | The full single-document result (2.4). With no offsets, the text is normalised and split by patched Punkt. With offsets, the text is used as-is. |
| `analyze_sentences(text, sentences)` | text, offsets | The engine behind `analyze_text`/`record_nlp`. It also returns a private `_tokens` key that callers drop. |
| `to_live_result(result)` | output of `analyze_text` | A payload valid against `schemas/live_result.schema.json` v1.0.0 (text not echoed). This form is lossy; see 5. |

Constants: `POS_THRESHOLD = 0.05`, `NEG_THRESHOLD = -0.05`, `MATTR_WINDOW = 50`, `MTLD_THRESHOLD = 0.72`, `LEXDIV_MIN_TOKENS = 100`, `CAVEATS` (5 strings), `PARITY_NOTE` (ADR-0002 §4 wording), `LEXICONS` (the five embedded lexicons).

### 2.3 Hedge, booster and negation matching

- Lexicons are embedded in `nltk_core.py` and exported verbatim to `nlp/lexicons/{hedges,boosters,negators,domain_stopwords,domain_terms}.json` by `nltk_layer.export_lexicons()`. A unit test fails if the two differ.
- **Hedges (20 entries)** and **boosters (9 entries)** are a *Hyland-informed EDUINTEL seed*. They follow Hyland's categories (modals, epistemic verbs, adverbs/adjectives, approximators, boosters). They are **not** Hyland's published inventory, which was not reproduced (`knowledge/nltk-expert/hedging.md`).
- Matching:
  - Done on lower-cased `word_tokenize` tokens of the *unfiltered* sentence.
  - Multiword phrases are matched first ("to some extent", "it is possible that").
  - Single forms are then matched with context rules:
    - month "May" is excluded when Title-case and not sentence-initial, or when followed by a number;
    - noun "potential" is excluded when followed by *of/for/to/in/and/punctuation* or preceded by *great/vast/full/...*;
    - "as suggested by" is excluded;
    - booster "show" counts only as "show that" or "results/findings/data/evidence/analysis show".
  - There is **no POS tagging** (no spaCy in the browser). `pos_required` documents the intended build-time gate, which is not yet applied.
- **Negation:**
  - cues: `not, n't, no, never, none, nor, nothing, neither, nowhere, without, cannot`;
  - matching is case-insensitive;
  - scope runs to the next `. , ; : ! ?`, *but*, *however*, *although*, *whereas*, *while*, or the next negator;
  - "not only" and "not just" are skipped.
  - This deliberately differs from `nltk.sentiment.util.mark_negation`, which is case-sensitive and does not stop at commas (`docs/nltk-research.md` §2.10).

### 2.4 `analyze_text` output (the browser panel and the per-record shape)

| Key | Content |
|---|---|
| `text` | Text the offsets index into (normalised if no offsets were given) |
| `sentence_source` | `"nltk_punkt"` or `"provided"` |
| `counts` | `n_chars, n_sentences, n_tokens, n_word_tokens, n_content_tokens, n_empty_spans_skipped` |
| `top_terms` | up to 20 `{term, count, per_1k}`; per 1,000 word tokens; sorted by count desc, then term |
| `bigrams` | up to 15 `{ngram, count}`: adjacent content words within a sentence, count >= 2. These are frequencies, not association scores. |
| `lexical_diversity` | as in 2.2 |
| `sentences` | rows `{start, end, tone, hedged, negated, boosted, hedges, boosters, negations}`; cue offsets are document-level |
| `measures` | the five project-lead measures, each `{label, n_sentences, share, definition}` (+ `n_cues` for hedging/negation): `positive_evaluative`, `negative_evaluative`, `neutral_descriptive`, `hedging`, `negation`. The three tone measures partition sentences; hedging and negation overlap with them. |
| `boosters` | `{label, n_sentences, share, n_cues}` |
| `tone` | `{model, unit: "sentence", label_thresholds, mean_compound, median_compound, caveat}` |
| `caveats` | 5 strings: VADER is exploratory, sentence-level and not evidence of effectiveness; cue matching is approximate; the negation scope rule; lexical diversity depends on length |
| `meta` | `core_version, nltk_version, tokenizer, lexicons, tone_thresholds, per_1k_denominator, cue_matching, sentence_splitter` |

### 2.5 `nlp/nltk_layer.py`: public functions

| Function | Output |
|---|---|
| `setup_nltk_data(data_dir="nlp/nltk_data")` | Verifies each zip against `SHA256SUMS` (raises `RuntimeError` on mismatch, `FileNotFoundError` if missing), then calls `configure_nltk_data`. Returns `{path: sha256}` for `build_info.json`. |
| `nltk_data_checksums(data_dir)` | `{path: sha256}` from `SHA256SUMS` |
| `record_nlp(record_id, text, sentences)` | `analyze_text` shape without `text`, plus `record_id`; `sentence_source: "provided"`. Invalid offsets raise `ValueError` naming the record. |
| `corpus_stats(records, *, top_k=50, min_freq=5, min_docs=3, kwic_terms=DEFAULT_KWIC_TERMS, kwic_context=40, kwic_max_lines=10)` | See below |
| `to_nltk_stats_data(stats, *, kwic=None)` | The complete `data` payload of `schemas/nltk_stats.schema.json` **1.1.0**: all 1.0.0 fields plus `min_records_per_year`, `suppressed` on every `terms_by_year`, `cue_rates` and `tone_by_year` row, `trigrams` (without) and `trigrams_with_query_bigram` (with *artificial intelligence*) as two lists, `tone_by_year`, `domain_term_categories`. `kwic` is copied only when the caller passes the payload that has already been through Pipeline's licensing filter (`pipeline/export/quotes.filter_kwic`); raw KWIC context from `corpus_stats` is never copied. |
| `export_lexicons(out_dir="nlp/lexicons")` | Writes the five lexicon JSON files |

`corpus_stats` input: dicts with `record_id`, `abstract` (or `text`), `publication_year` (or `year`) and `sentences` (spaCy offsets). If `sentences` is missing, the layer falls back to Punkt and counts the record in `meta.n_records_punkt_fallback`. Records without text are skipped and counted. Duplicate ids raise `ValueError`. Records are sorted by id first, so input order does not matter (tested).

| Output key | Content |
|---|---|
| `meta` | versions, `n_records_input/analyzed/skipped_no_text/punkt_fallback/no_year`, `n_word_tokens`, `years`, denominators |
| `top_terms` | FreqDist of content tokens (query terms excluded): `{term, count, per_1k, docs}`, top 50 |
| `terms_by_year` | ConditionalFreqDist (year → tracked domain term): per year `{year, n_records, n_word_tokens, suppressed, terms: {id: {count, per_1k, docs}}}` |
| `collocations` | `bigrams`, `trigrams` and `trigrams_with_query_bigram` (those containing *artificial intelligence*). Each row is `{ngram, llr, pmi, t_score, freq, docs}`, ranked by likelihood ratio. Filters: `from_documents` over sentences (no pair crosses a sentence or a record), word filter = content words, `apply_freq_filter(min_freq)`, and record frequency >= `min_docs`. `meta.note`: association strength used as a rank, not a significance test. |
| `domain_terms` | per category `{category, label, n_records_any, share_records_any, terms: [{id, label, count, per_1k, docs, share_records}]}` (from `domain_terms.json`; hyphenated tokens split for matching) |
| `lexical_diversity` | `{min_tokens: 100, n_records_excluded_short, ttr, mattr, mtld}`; each is a distribution `{n, min, q1, median, q3, max, mean, histogram}` over records with at least 100 word tokens |
| `hedging_negation_by_year` | rows `{year, n_records, n_sentences, n_word_tokens, suppressed, hedged/boosted/negated_sentences and _share, *_cues_per_1k}` |
| `tone_by_year` | rows `{year, n_records, n_sentences, suppressed, n_/share_positive/negative/neutral, compound}` plus `overall_compound`, `label_thresholds`, `unit: "sentence"`, `caveat` |
| `kwic` | for 5 terms (`chatgpt, generative_ai, critical_thinking, academic_integrity, intelligent_tutoring_systems`): `{term, label, n_matches, n_records, lines: [{record_id, start, end, left, match, right}]}`; first match per record, records in id order, at most 10 lines, 40 characters of context |

Determinism: lists are sorted with explicit tie-breakers, floats are rounded to 4 dp, and nothing time-dependent is included. On the real snapshot, two runs produced byte-identical JSON (3.1).

## 3. Measurements

### 3.1 On the snapshot `data/raw/snapshot-2026-12-04.json`, before the build [MEASURED, superseded by 3.2 for published numbers]

Setup:
- Snapshot sha256 `9a35ead3...ddf08b`; 3,802 records, all with an abstract from `abstracts-2026-12-04.json`.
- Run on 2026-12-04, `.venv`, Python 3.13.18, nltk 3.9.4, vendored data, 4 CPUs.
- **Sentences came from the Punkt fallback** (3,802 of 3,802), because spaCy offsets did not exist yet. The numbers will shift slightly once spaCy offsets are used.
- Scripts are scratch files (not in the repo): `measure.py` and `measure2.py` in the session scratchpad.

| Measure | Value |
|---|---|
| Word tokens | 746,271 |
| Sentences (records with a year) | 31,801 |
| `corpus_stats` wall time | 29.4 s (twice); second run byte-identical |
| VADER sentence compound: median / IQR / mean | **0.3182** / 0.0 to 0.5994 / 0.2984 (n = 31,801 sentences) |
| Sentence tone shares | positive 0.6038, neutral 0.3143, negative 0.0819 |
| Median of per-record sentence-mean compound | 0.3096 (n = 3,802 records) |
| Whole-abstract compound, for comparison only (never exported) | median **0.9567**; 72.17% have \|compound\| > 0.9 (n = 3,802) |
| Hedged / boosted / negated sentences | 3,031 / 1,858 / 1,419 of 31,801 |
| Most frequent hedge cues | indicate 894, suggest 627, potential 492, may 482, could 269 |
| Most frequent booster cues | show 700, significantly 547, demonstrate 475 |
| Cue offsets that failed to align | 0 of 6,859 |
| Lexical diversity (3,556 records with 100+ tokens; 246 excluded) | TTR median 0.6287; MATTR median 0.8241; MTLD median 97.8155 |
| Top LLR bigrams | artificial intelligence (freq 4,655, docs 2,778), higher education, critical thinking, generative ai, generative artificial |
| `nltk_stats` payload incl. envelope | 36,806 bytes (budget 500,000); 0 schema errors |
| Full `corpus_stats` JSON | 70,276 bytes |

How to read this:
- Whole-abstract VADER saturates on this corpus as it did on the earlier 300-abstract sample (median 0.9524 there, `docs/nltk-research.md` §2.9). That is why only sentence-level tone is exported.
- Even at sentence level, about 60% of sentences are "positive". This reflects the promotional vocabulary of abstracts (`effective`, `improve`, `support`). It does not show that the interventions work.

### 3.2 Published build output (`site/data/nltk_stats.json`, build of 2026-12-04T06:53:04Z) [MEASURED]

This is what the site shows. It uses spaCy sentence offsets for every record (its sentence total equals spaCy's `build_info.counts.n_sentences`, and the Phase 10 contract check found 0 count or offset mismatches), covers the 3,638 records left after the build's exclusions (3.1 used all 3,802 snapshot records), and includes `fold_chars`. Read from the built file during the Phase 10 cross-review.

| Measure | Value |
|---|---|
| Records analysed / word tokens | 3,638 / 714,173 |
| Sentences (spaCy) | 30,864 (equals `build_info.counts.n_sentences`) |
| VADER sentence compound: median / IQR / mean | 0.3182 / 0.0 to 0.5994 / 0.2981 (n = 30,864 sentences) |
| Sentence tone shares | positive 0.6008, neutral 0.3187, negative 0.0806 |
| Hedged / boosted / negated sentences (NLTK lexicon, unfiltered) | 2,893 / 1,781 / 1,343 of 30,864 |
| Lexical diversity (3,396 records with 100+ word tokens) | TTR median 0.6296; MATTR median 0.8253; MTLD median 99.0943 |
| Top LLR bigrams | artificial intelligence (freq 4,618, docs 2,747), higher education (1,449, 843), critical thinking (594, 388), generative ai (1,039, 532), generative artificial (699, 609) |
| Trigrams | 50 without and 46 with *artificial intelligence* (separate lists) |
| Years below 20 records (`suppressed: true`) | 2015 (7), 2016 (10), 2017 (8) |
| KWIC lines kept after the licensing filter | chatgpt 2, generative_ai 7, critical_thinking 2, academic_integrity 2, intelligent_tutoring_systems 4 (of at most 10 each) |
| `nltk_stats.json` size | 60,344 bytes (budget 500,000) |

The sentence-level tone distribution is essentially unchanged from 3.1 (median 0.3182 in both). About 60% "positive" sentences describes the evaluative vocabulary of abstracts, not whether any intervention works.

### 3.3 Vendored NLTK data [MEASURED]

`scripts/nltk_data/provision.py` was run on 2026-12-04 with nltk 3.9.4. Re-running it produced identical SHA-256 sums.

| File (under `nlp/nltk_data/`) | Bytes | Upstream bytes | SHA-256 |
|---|---|---|---|
| `tokenizers/punkt_tab.zip` (README + `english/` only) | 102,846 | 4,319,076 | `5133bbf79c50682894d7228b8caa969de1b65830bac6d105903bd4543f527a7f` |
| `corpora/stopwords.zip` (README + `english` only) | 1,173 | 37,733 | `512cdc1e7fc91dd106695be68af9b3a08a8a15c174531f126c61dc165bb9ebb2` |
| `sentiment/vader_lexicon.zip` | 90,424 | 90,486 | `b977bdf34074ac385e3587345a5156c880d502492e44af3e44fdd89041cc324b` |

`nlp/nltk_data/MANIFEST.json` records the upstream zip checksums and member lists, and `SHA256SUMS` holds the three sums above.

## 4. Build and browser parity

1. **Same code.** `site/py/nltk_core.py` is a byte copy of `nlp/nltk_core.py`. `record_nlp` and `analyze_text` share `analyze_sentences`, so the shapes are equal (tested).
2. **Same library and data.** Both sides run nltk 3.9.4 (build pin; Pyodide 314.0.8 lockfile, `knowledge/nltk-expert/pyodide-compatibility.md`). Both use the same three zips: Pipeline copies `nlp/nltk_data/**.zip` to `site/nltk_data/`.
3. **Explicit data location.** NLTK's `find` prefers an *unzipped* copy anywhere on `nltk.data.path` (for example `~/nltk_data`) over a zip earlier on the path. We measured this on 2026-12-04: with our directory first, `tokenizers/punkt_tab/english/` still resolved to `/root/nltk_data`. The core therefore looks up resources by explicit zip name, restricted to the configured directory, and falls back to the unzipped name inside that same directory. The worker should call `nltk_core.configure_nltk_data("/nltk_data")` after writing the files. It may keep the zips as zips (`/nltk_data/tokenizers/punkt_tab.zip`, ...) or unpack them into the same layout.
4. **Expected difference.** The corpus uses spaCy sentence boundaries. The browser normalises the text and uses patched Punkt. The live result carries `PARITY_NOTE` (ADR-0002 §4 wording, verbatim) and `method_label: "computed in your browser"`; the Analyze page states the same in its own words ("Sentences are split by NLTK Punkt here, while the corpus uses spaCy sentence boundaries, so results can differ slightly from the corpus view.") and labels the sentence count "sentences (NLTK Punkt)".
6. **Measured parity (Phase 10)** [MEASURED, `scripts/review/check_nltk_spacy_contract.py`, 10 dev-split abstracts, native CPython running `site/py/live_nltk.py`]. With the same spaCy sentences, the browser copy of the core reproduced the shard values exactly (tone mean, token count, hedge cues: 10/10). With Punkt as in the browser, 8/10 abstracts were identical in every compared field (sentences, tone mean, share positive, tokens, TTR, MTLD, hedge cues). 2 differed: spaCy split a trailing bracketed conference note into two sentences (15 vs 14 sentences; tone mean 0.2441 build vs 0.2616 browser), and `normalize_text` removed a trailing "© 2019 ... All rights reserved." that the build scored as two extra sentences (5 vs 3; tone mean 0.3691 vs 0.6151). Before `fold_chars`, a third abstract differed by en dashes (314 vs 312 tokens); after it, the build gives 312 too. Under Pyodide itself, `pyodide-engineer` measured native-vs-worker parity on 3 abstracts with 0 differing fields (`reports/pyodide-performance.md`, 2026-12-04).
5. **VADER construction.** The analyzer is built from the located lexicon file, mirroring `SentimentIntensityAnalyzer.__init__`. A test checks that the lexicon (7,502 entries) and the scores equal those from the default constructor.

## 5. Limitations and uncertainties

- **VADER on academic text** [VERIFIED in docs, MEASURED here]: VADER is a microblog lexicon. Measured on synthetic sentences:
  - "No significant differences were found." scores -0.1027 (`evaluative_negative`);
  - "The chatbot reduced cheating." scores -0.5574;
  - hedges are ignored (`docs/nltk-research.md` §2.9).
  - Tone is exploratory and never evidence that an intervention works. Its agreement with human labels is a limitation for `nlp-evaluator` to report, not an accuracy figure.
- **Cue lexicons are unevaluated seeds.** Precision has not been measured. "potential" still matches 492 times on the corpus after the noun heuristics, and "show"/"indicate" are borderline reporting verbs. Browser output is approximate by design. A build-time spaCy POS gate is not implemented in this layer.
- **Negation scope** is a heuristic (punctuation and connectives). It misses matrix-clause negation ("found no evidence that X improved").
- **MTLD** follows the common description of McCarthy and Jarvis (2010). It has not been validated against a reference tool. MATTR matches a brute-force computation (tested).
- **Abbreviation patch** uses the private `_params` attribute (pinned to 3.9.4; a regression test shows stock Punkt splits after "et al."). Adding "al" could merge a real sentence that ends in "al.".
- **Collocation scores** are ranks, not significance tests. Trigrams are dominated by "higher education X" and "artificial intelligence X". Only the latter goes to a separate list.
- **Schema gaps.** `to_live_result` still emits the 1.0.0 subset of `live_result` and drops the five-measure block, negation positions, bigrams and caveats (1.1.0 optional fields exist; open item). `to_nltk_stats_data` fills every `nltk_stats` 1.1.0 field since Phase 10.
- **Year suppression is a display flag.** Year rows below 20 records keep their counts and shares and carry `suppressed: true`; the front end (`site/js/views/trends.js`) shows "suppressed" instead of the share. Anyone reading the JSON directly must honour the flag.
- **Two hedge/negation views per record.** The shard `sentences` columns `hedged`/`boosted`/`negated` and the `hedge`/`booster`/`negation` cue rows come from the claim classifier (`nlp/classification/claims.py`), which calls `nltk_core.hedge_negation` on each spaCy sentence and then filters: `hedged` only for finding/interpretation/recommendation sentences, statistical "significant(ly)" removed from boosters, some negators ("without", "no control group") dropped. The shard `nltk.hedge_rate_per_sent` is the unfiltered NLTK count. Both index the same spaCy sentences (Phase 10 check: 0 offset mismatches), but they are different measures.
- **Boilerplate and Unicode in corpus text.** The build analyses the abstract exactly as stored (spaCy offsets index it). 1,392 of 3,638 analysed abstracts differ from `normalize_text` (curly quotes 1,160, Unicode dashes 420, copyright boilerplate 1). `fold_chars` removes the token-level effect of quotes and dashes; boilerplate removal is a cleaning step for `dataset-expert`.
- **Pyodide parity is a small sample.** Native-vs-worker parity was measured on 3 abstracts (`reports/pyodide-performance.md`); the build-vs-browser comparison in §4 ran the browser module natively, not under Pyodide.

## 6. Sources

- `docs/nltk-research.md` §2.2, §2.3, §2.6, §2.7, §2.9–2.14 (Verified 2026-12-03).
- `docs/evaluation-and-benchmarks.md` §2.1 (VADER not scored as accuracy) (Verified 2026-12-03).
- `docs/adr/0001`, `0002`, `0004` (Accepted 2026-12-04).
- `knowledge/nltk-expert/{tokenizers,stopwords,vader,hedging,lexical-diversity,collocations,freqdist-and-text,nltk-data-and-security,pyodide-compatibility}.md` (Verified 2026-12-03).
- vaderSentiment README (±0.05 thresholds): https://github.com/cjhutto/vaderSentiment (Verified 2026-12-03 via `docs/nltk-research.md`).
- Hutto and Gilbert (2014): https://doi.org/10.1609/icwsm.v8i1.14550; Hyland (1996): https://doi.org/10.1093/applin/17.4.433; Hyland (1998): https://doi.org/10.1075/pbns.54; Covington and McFall (2010): https://doi.org/10.1080/09296171003643098; McCarthy and Jarvis (2010): https://doi.org/10.3758/BRM.42.2.381 (all verified 2026-12-03 per the knowledge notes).
- NLTK collocations HOWTO: https://www.nltk.org/howto/collocations.html (Verified 2026-12-03).
- Measurements in §3 and §4.3: this task, 2026-12-04 (method and n stated in each row).

## 7. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Stock Punkt splits after "et al."; the patched tokenizer does not | [MEASURED] unit test |
| NLTK `find` prefers an unzipped copy elsewhere on the path over our zip | [MEASURED] 2026-12-04 |
| Sentence-level VADER median 0.3182 vs whole-abstract 0.9567 on 3,802 abstracts (Punkt sentences) | [MEASURED] |
| Vendored zips: sizes and SHA-256 in §3.3, deterministic re-pack | [MEASURED] |
| `nltk_stats` adapter output is schema-valid on the real corpus: 36,806 bytes in 3.1; 60,344 bytes as built with the 1.1.0 fields (3.2) | [MEASURED] |
| Published NLTK numbers in 3.2 | [MEASURED] read from `site/data/nltk_stats.json`, build 2026-12-04T06:53:04Z |
| Hedge/booster precision | [UNVERIFIED]: pending `nlp-evaluator` on the dev split |
| Browser parity under Pyodide | [MEASURED] by `pyodide-engineer`: 3 abstracts, 0 differing fields (`reports/pyodide-performance.md`) |
| Build/browser parity on 10 dev abstracts with shared spaCy sentences: identical; with Punkt: 7/10 identical | [MEASURED] Phase 10, `scripts/review/check_nltk_spacy_contract.py` |
| NLTK per-sentence outputs index exactly the spaCy sentences (0 mismatches) | [MEASURED] Phase 10, all 3,638 shard records + 300 recomputed |
| Export only sentence-level tone, always with the caveat | [RECOMMENDATION] (binding per CLAUDE.md §10) |
| Collocation floors min_freq 5, min_docs 3, LLR rank | [RECOMMENDATION] (`docs/nltk-research.md` §4.4) |
