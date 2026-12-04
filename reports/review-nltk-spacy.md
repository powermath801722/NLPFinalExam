# Phase 10 cross-review: Lex (NLTK) ↔ Syntax (spaCy), built outputs

**Reviewer:** Lex (`nltk-expert`). **Date:** 2026-12-04. **Scope:** `site/data` written by `python -m pipeline.build`. Both directions: Pipeline's export of the NLTK layer, the ADR-0002 sentence-offset contract, build/browser parity, Syntax's spaCy outputs seen from the NLTK side, and the two layer docs.

**Builds reviewed:**
* `built_at 2026-12-04T06:38:44Z`: first pass.
* `built_at 2026-12-04T06:53:04Z`: a rebuild started by another session at 06:50. It already contains the two NLTK fixes from this review (F1, F7). All checks were re-run on it, and the numbers below are from it unless stated otherwise.
* Both builds: 3,638 records, 30,864 spaCy sentences, 73 shards; nltk 3.9.4, spaCy 3.8.18, en_core_web_sm 3.8.0, Pyodide 314.0.8 (`build_info.versions`).

**Consulted:**
* `knowledge/nltk-expert/{README,vader,tokenizers,pyodide-compatibility}.md` (Verified 2026-12-03);
* `docs/adr/0002-shared-contracts.md` and `docs/adr/0006-json-contracts-and-file-set.md` (Accepted 2026-12-04);
* `docs/nlp-nltk.md`, `docs/nlp-spacy.md`;
* `reports/pyodide-performance.md`;
* skills `vader-evaluative-language`, `hedging-negation-analysis`, `statistical-text-analysis`.

**Reproduce:** `.venv/bin/python scripts/review/check_nltk_spacy_contract.py --n 300 --parity 10`. The script is read-only on `site/` and `data/`, uses dev-split records only (Validation's `split_of`) and prints JSON.

## Summary

| # | Severity | Area | Status |
|---|---|---|---|
| 1 | major | `nltk_stats`: `suppressed` flags and the query-trigram list were missing | **fixed** in `nlp/nltk_layer.py`; verified in the 06:53 build; Pipeline cleanup pending |
| 2 | minor | Year suppression on `tone_by_year` is a flag, not nulled shares | confirmed as designed; documented |
| 3 | — | VADER labelling | confirmed: exploratory, sentence-level, never effectiveness |
| 4 | minor | KWIC: 33 of 50 candidate lines dropped by the licensing filter | open (Lex + Pipeline) |
| 5 | minor | `kwic.lines[].start/end` schema description is stale | open (Architect) |
| 6 | — | ADR-0002 offset contract | confirmed: **0 mismatches** |
| 7 | major | Curly apostrophes lost the `n't` negation cue at build time | **fixed** (`fold_chars` in `nlp/nltk_core.py`); verified in the 06:53 build |
| 8 | minor | Shard `hedged`/`negated` flags are claim-layer filtered, but cue rows are not | open (Evidence + Interface: caption) |
| 9 | minor | Boilerplate and bracket notes scored as abstract sentences | open (Curator) |
| 10 | — | Build/browser parity and labelling | confirmed; 2 expected differences out of 10 |
| 11 | — | spaCy `n_mentions` sanity | confirmed |
| 12 | minor | `source_counts.ner` counts all OntoNotes labels; the ruler share uses mixed denominators | open (Syntax) |
| 13 | — | Privacy guard (PERSON / `other_org`) | confirmed |
| 14 | minor | displaCy captions and synthetic labels | confirmed; one wording suggestion |
| 15 | — | `entity_patterns.json` vs `entity_patterns.jsonl` (818) | confirmed identical |
| 16 | minor | `docs/nlp-nltk.md` stale | **fixed** |
| 17 | minor | `docs/nlp-spacy.md` stale numbers and status | open (Syntax); fix list below |

There are no blocking findings. Both majors are fixed in code and confirmed in the rebuilt data.

## 1. `nltk_stats.json`: Pipeline's mapping vs the NLTK layer's intent

**Finding 1 (major, fixed). The adapter omitted the 1.1.0 fields, and Pipeline's re-mapping missed three of them.**

`to_nltk_stats_data` targeted schema 1.0.0. `pipeline/build.py` (lines 249–258 at review time) added four fields itself:
* `kwic`;
* `min_records_per_year`;
* `tone_by_year`;
* `domain_term_categories`.

Those four were mapped correctly: values are equal to `corpus_stats`, and the caveat was passed through. Three schema-1.1.0 fields that the NLTK layer computes were still absent from the 06:38 build:
* `suppressed` on `terms_by_year` rows;
* `suppressed` on `cue_rates` rows. `site/js/views/trends.js` therefore printed hedge, booster and negation **rates** for 2015 (n = 7 records), 2016 (n = 10) and 2017 (n = 8) instead of "suppressed";
* `trigrams_with_query_bigram`. The query trigrams were merged into `trigrams`, so the top 8 trigrams all contained "artificial intelligence".

Fix (`nlp/nltk_layer.py`): `to_nltk_stats_data(stats, *, kwic=None)` now emits every 1.1.0 field:
* `min_records_per_year`;
* `suppressed` on all three year tables;
* two separate trigram lists;
* `tone_by_year` (`{rows, caveat}`);
* `domain_term_categories`;
* `kwic`, but **only** when the caller passes the payload that has already been through `pipeline/export/quotes.filter_kwic`. Raw KWIC context, which is abstract text, is never copied, so a forgotten filter cannot leak restricted text.

Verification:
* Unit tests: 5 new tests in `tests/unit/test_nltk_layer.py`, including a non-vacuous trigram-split fixture, the 19/20-record suppression boundary, and schema-1.1.0 validation with `kwic`.
* Compatibility: on the test corpus, the adapter's output is byte-identical (sorted JSON) to the output produced by Pipeline's current override lines applied on top of it. Pipeline's code therefore keeps working unchanged.
* Rebuilt data: the 06:53 build has `suppressed` on all 12 `terms_by_year` and 12 `cue_rates` rows (`true` for 2015–2017), and 50 `trigrams` plus 46 `trigrams_with_query_bigram`.

**Action for `pipeline-engineer` (cleanup, not urgent):** replace the `nltk_stats` block in `pipeline/build.py` (lines 288–299 in the tree at 06:58; 249–258 at review start) with:

```python
nstats = nltk_layer.corpus_stats(nrecs)
kwic, kwic_dropped = quotes.filter_kwic(nstats["kwic"], displays, restricted)
nltk_data = nltk_layer.to_nltk_stats_data(nstats, kwic=kwic)
```

**Finding 2 (minor, confirmed as designed). Min-N suppression on `tone_by_year` is applied as a flag.**

Rows with fewer than 20 records (2015, 2016, 2017) carry `suppressed: true`. Their counts and shares stay in the JSON. `trends.js` renders "suppressed (too few)" for them, and `charts.js` never plots suppressed points. This matches the schema description ("show greyed, never as a trend point"). Anyone reading the JSON directly must honour the flag. This is now stated in `docs/nlp-nltk.md` §5.

**Finding 3 (confirmed). VADER is labelled as exploratory sentence-level tone and never as effectiveness.**

In the data:
* `vader.caveat` and `tone_by_year.caveat` read: "VADER evaluative tone is exploratory and sentence-level. It describes wording, not finding direction, research quality or whether an intervention works."
* The schema enforces `pattern: "exploratory"`, `unit` is `"sentence"`, and `thresholds` are `[-0.05, 0.05]`.
* No whole-abstract compound is stored anywhere.

In the UI, every panel that shows tone is marked `exploratory: true` and carries the caveat:
* `methodology.js`: histogram caption "Exploratory tone; not whether an intervention works";
* `trends.js`: "Evaluative tone by year (VADER)";
* `record.js`: "Tone (VADER, exploratory)" and "not a measure of whether anything works";
* `analyze.js`: "It does not measure whether an intervention works".

Tone does not feed `evidence_profile`, `gap_matrix` or `conflicts`. The record view's "Sentence roles" panel shows tone next to the classifier's roles, but with its own exploratory caption.

**Finding 4 (minor, open). KWIC lines are mostly dropped by the licensing filter.**

`corpus_stats` offers the first 10 matching records per term, in `record_id` order. The filter keeps 17 of the 50 candidate lines:

| Term | Lines kept | Records with the term |
|---|---|---|
| chatgpt | 2 | 869 |
| generative_ai | 7 | 1,016 |
| critical_thinking | 2 | 392 |
| academic_integrity | 2 | 317 |
| intelligent_tutoring_systems | 4 | 146 |

The cause: low record ids are mostly restricted-tier ERIC/OpenAlex abstracts. Suggested fix:
* Lex adds a `kwic_candidates` parameter so `corpus_stats` returns, for example, 50 candidates per term.
* Pipeline's filter truncates to `max_lines` after filtering.

This needs both owners, so it was not changed in this review.

**Finding 5 (minor, open; `software-architect`). The `kwic.lines[].start/end` description is stale.**

The schema says the offsets index "the full abstract". In practice:
* open-tier lines index the full abstract, which equals the displayed text;
* restricted lines are rebased onto the excerpt by `filter_kwic`.

Both therefore index `abstract_display.text`. Suggested wording: "offsets into the record's `abstract_display.text`".

## 2. ADR-0002 sentence-offset contract

**Finding 6 (confirmed, no defect). NLTK per-sentence outputs index exactly the spaCy sentences.**

Measured on the 06:53 build with `scripts/review/check_nltk_spacy_contract.py`.

*A. Structural checks on all 3,638 shard records (19,834 sentence rows; 1,953 hedge, 1,187 booster and 749 negation cue rows)*

| Check | Mismatches |
|---|---|
| `n_sentences_total` (spaCy) ≠ `nltk.tone.n_sents` (NLTK) | 0 |
| Sentence row with `tone = null` (the tone join is keyed on the exact `(start, end)`, so null means NLTK and spaCy offsets differ) | 0 |
| Full-display records (1,149) whose row count ≠ `n_sentences_total` | 0 |
| Bad or duplicate `sent` index; unsorted or overlapping rows; row beyond the displayed text | 0 / 0 / 0 |
| Hedge/booster/negation cue whose `sent` has no row, or that lies outside its sentence's `[start, end)` | 0 / 0 |

*B. Recomputation on a sample of n = 300 dev-split records (evenly spaced in `record_id` order; 2,668 spaCy sentences; 1,701 displayed rows)*

spaCy was re-run (`spacy_layer.process_records`), then `nltk_layer.record_nlp` on those offsets.

| Check | Mismatches |
|---|---|
| spaCy sentence count ≠ shard `n_sentences_total` | 0 / 300 |
| NLTK sentence count ≠ spaCy count | 0 / 300 |
| NLTK `[start, end)` list ≠ spaCy list | 0 / 300 |
| Shard row text ≠ spaCy sentence text (excerpts included) | 0 / 1,701 |
| Shard row offsets ≠ spaCy offsets (full-display records) | 0 |
| Shard `tone` ≠ recomputed VADER compound (tolerance 1e-4) | 0 / 1,701 |
| Shard cue positions not produced by NLTK `hedge_negation` | hedge 0 / 70, booster 0 / 44, negation 0 / 31 |

NLTK cues absent from the shard: boosters 1 / 45 and negations 4 / 35. These are dropped by design by the claim layer: statistical "significant", "without", and "no control group".

**Finding 7 (major, fixed). Curly apostrophes cost the build its `n't` negation cue.**

The cause:
* The build analyses the abstract exactly as stored, because spaCy offsets index it. That text is not `normalize_text`-ed.
* `word_tokenize("didn’t")` gives `didn`, `’`, `t`, so `hedge_negation` found no negation. VADER's negation rule also missed it.
* The browser normalises first and found it.

Measured on the 3,638 analysed abstracts:
* 8 `n’t` occurrences in 6 records;
* 1,160 records contain curly quotes and 420 contain Unicode dashes;
* 1,392 differ from `normalize_text` in some way.

The fix, `nltk_core.fold_chars`, is a one-for-one character fold (dashes and minus → `-`, curly quotes and primes → straight). It keeps the string length, so every offset is still valid. It is applied inside `_sentence_tokens`, `sentence_tone` and cue alignment.

Regression tests in `tests/unit/test_nltk_core.py`:
* `didn’t` gives the `n't` cue, with offsets pointing at `n’t` in the original text;
* VADER scores the curly and straight forms the same;
* analysing the raw text and the normalised text with shared sentence offsets gives identical counts, terms, measures and tone.

`site/py/nltk_core.py` was re-synced and is byte-identical to `nlp/nltk_core.py` (`cmp`).

Effect in the rebuilt data:
* shard negation cues 748 → 749 and hedge cues 1,956 → 1,953;
* `nltk_stats.n_tokens` 714,722 → 714,173;
* negated sentences 1,338 → 1,343 of 30,864.

**Finding 8 (minor, open; `evidence-expert` and `frontend-engineer`). Two hedge/negation measures share the same sentences.**

The shard `sentences` columns `hedged`, `boosted` and `negated` come from `nlp/classification/claims.py`. It calls `nltk_core.hedge_negation` per spaCy sentence and then filters:
* `hedged` is true only for finding, interpretation and recommendation sentences;
* `significant(ly)` is dropped from boosters in statistical contexts;
* some negators are dropped.

The `hedge`/`booster`/`negation` cue rows and `nltk.hedge_rate_per_sent` are unfiltered.

In the sample, 41 of the 129 sentences that NLTK marks hedged are `hedged: false` in the shard, as are 12 of 56 negated and 3 of 101 boosted. The record view ("Wording flags" column, `site/js/views/record.js` line 87) can therefore show a highlighted hedge cue in a sentence whose flags say "none". Both measures index the same sentences (Finding 6), so this is a labelling issue, not a contract break.

Suggested fix: a caption such as "hedged = hedge cue in a finding, interpretation or recommendation sentence (claim layer)". Alternatively, add an NLTK-unfiltered column at the end of the row table, which is a minor schema bump.

**Finding 9 (minor, open; `dataset-expert`). Boilerplate and bracket notes are analysed as abstract sentences.**

Examples:
* W2984451610 ends "© 2019 Association for Computing Machinery. All rights reserved.". spaCy splits this into 2 sentences, which are scored for tone (record mean 0.3691 vs 0.6151 without them).
* 4 analysed ERIC abstracts end with a bracketed note such as "[This paper was presented at ...]".

Boilerplate removal changes offsets, so it must happen in cleaning, before spaCy, not in the NLTK layer.

## 3. Build/browser parity

**Finding 10 (confirmed). Same code, same data, labelled differences.**

Method:
* 10 dev-split abstracts (evenly spaced), using the 06:53 build.
* The browser entry point `site/py/live_nltk.analyze` was run natively on CPython 3.13 with nltk 3.9.4. The `/nltk_data` mount was redirected to `nlp/nltk_data`, whose checksums were verified first.
* Its output was compared with the shard `nltk` fields.

| Comparison | Result |
|---|---|
| Browser copy of the core on the **same spaCy sentences** vs shard (tone mean, token count, hedge cues) | identical, 10 / 10 |
| Browser as shipped (normalise + patched Punkt) vs shard: sentences, tone mean, share positive, tokens, TTR, MTLD, hedge cues | identical, 8 / 10 |
| ERIC:ED618705 | 15 spaCy vs 14 Punkt sentences: spaCy splits the trailing "[This paper was presented ... (2nd, Afyonkarahisar-Turkey, May 20-22, 2014).]" in two. Tone mean 0.2441 vs 0.2616 |
| W2984451610 | 5 vs 3 sentences: the browser's `normalize_text` strips the © boilerplate (Finding 9). Tone mean 0.3691 vs 0.6151; tokens 79 vs 71 |
| W7213464157 (06:38 build, before Finding 7) | en dashes: 314 build tokens vs 312 browser tokens; 312 in both after the fix |

Under Pyodide itself, `pyodide-engineer` measured native-vs-worker parity on 3 abstracts with 0 differing fields (`reports/pyodide-performance.md`, 2026-12-04).

Labelling:
* The worker result carries `method_label: "computed in your browser"`, plus `parity_note` with the exact ADR-0002 §4 wording ("Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus uses spaCy sentence boundaries, so results can differ slightly."). `analyze.js` line 101 displays it.
* The page's About list adds a paraphrase, and the sentence count is labelled "sentences (NLTK Punkt)".
* The tone panel caption says VADER does not measure whether an intervention works.

## 4. Syntax's spaCy outputs, from the NLTK side

**Finding 11 (confirmed). `n_mentions` values are sensible.**

Internal consistency (`site/data/spacy_stats.json`):
* every `entity_counts_by_label` row has `n_mentions ≥ n_records` and `n_records ≤ 3,638`;
* the label sum, 52,483, equals `build_info.counts.n_entity_mentions`;
* ORG 5,420 = 58 educational institutions + 358 universities + 5,004 other_org;
* AI_SYSTEM 26,032 = 18,365 `ai_system` + 7,667 `generative_ai_model`.

Cross-layer check: ChatGPT has 2,855 mentions in 865 records (spaCy ruler) and 2,875 matches in 869 records (NLTK domain-term regex). The two matchers differ, so a gap of 4 records is expected. This is a plausibility check, not an accuracy figure.

**Finding 12 (minor, open; `spacy-expert`). `source_counts.ner` and the ruler share use different denominators.**

* `source_counts = {ruler: 42,061, ner: 24,095}`. The NER figure sums `ner_label_counts`, which covers *all* OntoNotes labels, including PERSON (2,579) and the numeric types that are never emitted.
* Of the emitted entities, NER contributes 52,483 − 42,061 = 10,422.
* The "ruler produced 63.6%" reading (42,061 / 66,156) therefore mixes denominators. Among emitted entities the ruler share is 80.1% (42,061 / 52,483).

Suggested fix: either count only emitted NER entities, or rename the field to `ner_all_labels` and state what it covers.

**Finding 13 (confirmed). No person or `other_org` surface text appears.**

* `spacy_stats`: a walk over every field found names only as counts (`person.{n_mentions, n_records, note}` and `institution_subtypes.*`). `top_entities` (50) contains only the 6 custom labels, with no ORG or PERSON. The 50 `concepts` are common nouns (manual read). The 3 real displaCy entity markups contain only `AI_SYSTEM`, `LEARNING_OUTCOME`, `POPULATION` and `RESEARCH_METHOD` marks.
* Shards: 0 PERSON entity rows. The 299 ORG rows are universities and education bodies (for example "Sultan Qaboos University", "Ministry of Education"); none of the 25 most frequent is an `other_org`.

**Finding 14 (minor, confirmed). displaCy samples are captioned, and synthetic samples are labelled.**

* 14 markup items:
  * 3 corpus sentences × 2 styles;
  * 4 synthetic sentences × 2 styles.
* All 14 have a non-empty caption.
* The 8 synthetic items have `synthetic: true`, `record_id: null` and `sent: null`, and their captions begin "Synthetic sentence."
* The 6 corpus items carry `record_id` and `sent`. Their captions end "model output, may be wrong; surface phrasing, not causal evidence."

Suggestion: corpus captions could say "Sentence from record <id>" so the attribution link is visible next to the caption. This applies equally if Interface renders the link from `record_id`.

**Finding 15 (confirmed). `entity_patterns.json` matches `nlp/patterns/entity_patterns.jsonl`.**

* 789 phrase + 29 token patterns = 818, equal to the 818 JSONL lines.
* Set-equal on (label, id, lower-cased phrase) and on (label, id, token pattern).
* 206 ids, all snake_case. 7 custom labels. No phrase maps to two ids.
* `patterns_version 1.0.0+sha256.6ae7cc1c3ecb` matches the first 12 hex digits of the JSONL's SHA-256.
* 11 `gates` with 2 `gate_contexts`.
* `note` is the contract string "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
* The JS matcher keeps `ORTH` token patterns case-sensitive (`site/js/pattern-matcher.js` line 45), so "its" does not match `ITS` (intelligent tutoring system).

## 5. Documentation

**Finding 16 (minor, fixed). `docs/nlp-nltk.md` updated:**
* adds `fold_chars`;
* describes `to_nltk_stats_data` with 1.1.0 coverage and the `kwic` parameter;
* adds a new §3.2 with the published build numbers (3,638 records, 30,864 spaCy sentences, VADER median 0.3182, n = 30,864);
* the old Punkt-based §3.1 is marked superseded;
* §4 gets the measured parity results and the exact UI labelling;
* §5 covers flag-only suppression, the two hedge/negation views (Finding 8) and corpus-text normalisation (Findings 7 and 9);
* the "not yet run in Pyodide" item is replaced by Pyodide's measured parity (n = 3);
* the §7 table is updated.

Versions in the doc (nltk 3.9.4, Pyodide 314.0.8) match `build_info.versions`.

**Finding 17 (minor, open; `spacy-expert`). Fixes needed in `docs/nlp-spacy.md`.**

Versions are correct: spaCy 3.8.18 and en_core_web_sm 3.8.0 match `build_info.versions`. The following need changes:

1. **Header:** "ADR-0006 (Proposed)" → Accepted 2026-12-04 (`docs/adr/README.md`).
2. **§2.4 claims:** the counts are dev-split only (659 claims). Add the published full-corpus figures from `spacy_stats.claims`:
   * 1,063 claims in 656 records;
   * by pattern: SVO_ACTIVE 836, SVO_CONJ 95, ASSOC_WITH 77, SURFACE_SEQ 50, SVO_PASSIVE 5;
   * `ai_to_outcome` 240;
   * hedged 75, negated 23, attributed 29.
3. **§2.7 counts:** add the full-corpus record counts from `spacy_stats.categories`:

   | Category | Records |
   |---|---|
   | ai_systems | 3,208 |
   | generative AI models | 1,659 |
   | research methods | 2,130 |
   | learning outcomes | 1,874 |
   | populations | 1,827 |
   | EDU_TECH | 493 |
   | DATASET | 198 |
   | POLICY_FRAMEWORK | 85 |
   | universities | 258 |
   | educational institutions | 54 |
   | PERSON-type spans | 692 |

4. **§2.7 ruler share:** "The ruler produced 63.5% (26,471 vs 15,201 NER)". Explain the denominator (Finding 12). Built: ruler 42,061 vs NER (all labels) 24,095, or 80.1% of emitted entities.
5. **§2.6 throughput:** replace the extrapolated "about 76–78 s single-process" with the measured build stage `analysis_spacy`: 36.9 s for 3,638 records with `n_process = 2` (`build_info.durations`, 06:53 build; 34.8 s in the 06:38 build).
6. **§5 generic terms:** "`artificial_intelligence` appears in 1,880 of 2,337 dev records". Add the published figure: 3,027 of 3,638 records (`top_entities`).
7. **§2.5 size:** "data is 108,239 bytes". The built file is 108,607 bytes including the envelope; say which is meant.
8. **§2.1 "Text processed ... unchanged":** add that the text is not Unicode-normalised (curly quotes in 1,160 and Unicode dashes in 420 of 3,638 records; © boilerplate and ERIC bracket notes kept). Cross-reference NLTK's `fold_chars` (Finding 7) and Curator's cleaning (Finding 9).

## 6. Observed outside this review's scope (not caused by this review)

The full suite now gives `8 failed, 775 passed, 2 skipped` (`.venv/bin/python -m pytest -q`, 2026-12-04, after the 06:53 build).

* `tests/unit/test_claims.py::test_case[TC14-role|TC14-direction|TC26-role]`: strict XPASS. These also fail with the pre-review `nlp/nltk_core.py`/`nltk_layer.py` from `d6298fb^` (checked), so they are not caused by `fold_chars`. They follow a `data/metadata/claim_cues.json` change. Owner: `evidence-expert`.
* `tests/integration/test_licensing.py` (3 tests: 25-word runs, shared runs, 276 restricted records over 100 distinct words). Owner: `research-ethics` / `pipeline-engineer`.
* `tests/schema/test_schemas.py::test_built_nltk_data_paths_resolve`: `build_info.nltk_data[].path` is `nltk_data/stopwords.zip`, but the staged file and the worker's fetch path are `nltk_data/corpora/stopwords.zip`. Same for the other two zips. The worker is unaffected; only the metadata is wrong. Owner: `pipeline-engineer`.
* `tests/schema/test_schemas.py::test_built_gap_cells_name_their_grid`. Owner: `pipeline-engineer` / `evidence-expert`.
