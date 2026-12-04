# spaCy layer (`nlp/spacy_layer.py`)

**Owner:** Syntax (`spacy-expert`) · **Status:** implemented 2026-12-04 · **Reviewer:** Validation (`nlp-evaluator`) · **Defers to:** ADR-0001, ADR-0002, ADR-0004, ADR-0005, ADR-0006 (Accepted 2026-12-04, `docs/adr/README.md`) and `docs/technical-recommendations.md`

## 1. Research question

What does EDUINTEL's spaCy layer extract from each abstract at build time? How are the project lead's entity categories produced? How fast does it run? And what must readers **not** conclude from its output?

## 2. Detailed findings

### 2.1 Pipeline

| Step | Component | Notes |
|---|---|---|
| 1 | `en_core_web_sm` 3.8.0 (`tok2vec, tagger, parser, attribute_ruler, lemmatizer`) | Parser sentences are the canonical sentence boundaries (ADR-0002) |
| 2 | `entity_ruler`, **before `ner`** | `phrase_matcher_attr="LOWER"` (case-insensitive), `validate=True`. Patterns load inside `select_pipes(enable="entity_ruler")`, so there is no W012 warning (tested) |
| 3 | `eduintel_ambiguity_gate` (custom component) | Drops ruler spans for bare ambiguous names (`claude`, `gemini`, `bard`, `copilot`, `llama`, `mistral`, `grok`, `alexa`, `siri`, `canvas`, `blackboard`) unless the same text matches a context regex (AI or LMS terms). `ner` may then label the span, for example "Claude Monet" as PERSON |
| 4 | `ner` | Plans around the ruler spans |

Final order (asserted in `tests/unit/test_spacy_layer.py`): `tok2vec, tagger, parser, attribute_ruler, lemmatizer, entity_ruler, eduintel_ambiguity_gate, ner`.

**Text processed:** the **abstract only** (`record["abstract"]`), unchanged, so every offset indexes that exact string. The spaCy layer applies **no Unicode normalisation**: curly quotes, Unicode dashes, © boilerplate and ERIC bracket notes stay in the text it parses. The NLTK layer reads the same raw text through `fold_chars` (a length-preserving fold, so offsets still match; `docs/nlp-nltk.md`). Cleaning the stored abstracts is Curator's responsibility (`dataset-expert`). Titles are not processed. A missing or blank abstract yields an empty output with `text_source: null`. Curator's snapshot keeps abstracts in `data/raw/abstracts-<date>.json`; `load_snapshot_records()` joins them by `record_id`.

[MEASURED] Without the ruler, `en_core_web_sm` tags "GPT-4" as PERSON and "K-12" as PRODUCT, and misses "ChatGPT" (regression test `test_baseline_model_errors_are_what_the_ruler_fixes`, synthetic sentence).

### 2.2 Labels and the project lead's entity categories

| Lead's category | Produced by | Output field |
|---|---|---|
| Researchers | NER `PERSON`, plus NER `ORG` spans containing "et al." (author citations) | **Counted only**: `person_count`, `ner_label_counts.PERSON`. PERSON spans and names are never emitted (ADR-0005, CLAUDE.md §7) |
| Universities | NER `ORG` with `kind = "university"` | `ents[].kind` |
| Educational institutions | NER `ORG` with `kind = "educational_institution"` | `ents[].kind` |
| AI systems | Ruler `AI_SYSTEM` whose id has `kind = "ai_system"` | `ents[]` |
| Generative AI models | Ruler `AI_SYSTEM` whose id has `kind = "generative_ai_model"` | `ents[]` |
| Educational technologies | Ruler `EDU_TECH` | `ents[]` |
| Research datasets | Ruler `DATASET` (assessments such as PISA/NAEP/TIMSS, NLP benchmarks, bibliographic databases) | `ents[]` |
| Research methodologies | Ruler `RESEARCH_METHOD` (designs, analyses, review types, TAM/UTAUT/TPACK frameworks) | `ents[]`, `method_mentions` |
| Learning outcomes | Ruler `LEARNING_OUTCOME` | `ents[]`, `outcome_mentions` |
| Student populations | Ruler `POPULATION` (K-12 levels, higher education, teachers, EFL/ESL, disabilities, disciplines) | `ents[]`, `population_mentions` |
| Policy frameworks | Ruler `POLICY_FRAMEWORK` (EU AI Act, GDPR, FERPA, UNESCO guidance, academic integrity policies, ...) | `ents[]` |

**ORG subtype rule** (`org_subtype()`, documented here because it is rule-based):

1. `university`: the text matches `universit(y|ies|é|e|at|ät|ad|à|eit|as)`, `college`, `polytechnic` or `institute of technology`.
2. `educational_institution`: otherwise, the text matches `school(s)`, `school district`, `district`, `(ministry|department|board|office|bureau) (of|for) [word] education`, `education (bureau|authority|department|ministry)` or `kindergarten(s)`.
3. `other_org`: everything else, for example UNESCO, OpenAI and many mis-tagged acronyms.

**Pattern files:**

* `nlp/patterns/entity_patterns.jsonl`: 818 patterns (789 phrase, 29 token) with 206 canonical ids. Every line has exactly `label`, `pattern` and `id`. Phrases are lower case. Token patterns use only `ORTH`/`LOWER`, for case-sensitive acronyms (`ITS`, `ML`, `GAI`, `SEM`, `ERIC`, ...) where the lower-case form collides with an ordinary word.
* `nlp/patterns/entity_kinds.json`: `id → {label, kind, display, generic}`. For AI_SYSTEM, `kind` is `generative_ai_model` (25 ids) or `ai_system` (24 ids). For the other labels it names the category (`educational_technology`, `research_methodology`, ...). `generic: true` marks umbrella terms (`artificial_intelligence`, `generative_ai`, `large_language_model`, `ai_chatbot`, ...), which the UI may hide from "top systems" views.
* Patterns version: `1.0.0+sha256.<first 12 hex of the JSONL>`, stamped in `nlp.meta["eduintel"]` and in every export.

### 2.3 Normalisation

* Canonical ids are lower-case snake_case (ADR-0002 §3), for example `gpt_4`, `k12` and `randomized_controlled_trial`. Several surface forms map to one id ("GPT-4", "gpt4", "GPT 4" → `gpt_4`). Counts, co-occurrence and timelines use `id`; `text` is for display only.
* Phrase patterns are tokenised by the pipeline tokenizer, so hyphenated forms match consistently ("meta-analysis" = 3 tokens, "K-12" = 1 token). `test_every_phrase_pattern_matches_its_own_text` checks that all 789 phrases match themselves with their own id.
* Concepts (`concepts`) come from noun chunks. The key is up to 3 lower-cased modifier **texts** plus the head **lemma**, so "higher education" stays as it is and "data" is not turned into "datum". Chunks are dropped when they are headed by a pronoun, a number, a stopword, a generic head (`study`, `paper`, `use`, `role`, ...) or any named entity. Custom entities are counted by id instead.

### 2.4 Relation extraction (claim phrasing, non-causal)

`extract_claims()` records **how a sentence is phrased**: `AI_SYSTEM/EDU_TECH → verb → object`.

* **DependencyMatcher patterns:**
  * `SVO_ACTIVE` (nsubj + dobj);
  * `SVO_CONJ` (a conjoined verb inherits the subject);
  * `SVO_PASSIVE` (nsubjpass + `by` agent);
  * `ASSOC_WITH` (`associate/correlate/link/relate` + `with/to`).
  The subject must link to an AI_SYSTEM or EDU_TECH entity, through its head phrase or one `of`/`with` hop ("the use **of** ChatGPT"). For `ASSOC_WITH`, either side may link.
* **`SURFACE_SEQ` fallback.** [MEASURED] `en_core_web_sm` often parses "<Product> improved X" with *improved* as an adjective (`amod`/ADJ). This happens in "ChatGPT improved students' writing performance." and "Khanmigo increased engagement among K-12 students.", so the DependencyMatcher finds nothing. The fallback accepts an AI_SYSTEM/EDU_TECH entity, then optional auxiliaries, negators or adverbs, then an inflected target verb, then a custom entity within 6 tokens and before any clause boundary. It prefers a LEARNING_OUTCOME that a population only modifies ("undergraduates' writing performance").
* **Repairs and filters:**
  * the known mis-parse "increase K-12 learning outcomes" (K-12 as dobj) is extended to the outcome entity;
  * research questions (sentences ending in "?") are skipped;
  * objects with no alphabetic content word (for example "0.633" from a statistics bracket) are skipped.
* **Flags:**
  * `negated`: a `neg` child, a negator in the fallback gap, a matrix-clause negator ("found **no** evidence that") or a `fail` ancestor.
  * `hedged`: `may/might/could`, a hedge adverb, or a `suggest/seem/appear/tend` ancestor.
  * `attributed`: an ancestor such as `fear/claim/believe/perceive/argue`.
* **Fixed values on every claim:** `causal: false`, `confidence: "low"` and `note: "surface phrasing, not causal evidence"`. No code path sets `causal` to true.
* **Other fields:** `verb_class` is `causal_wording` (improve, increase, enhance, ...), `associational` (associate, ..., predict) or `comparative` (outperform). It classifies **wording**, not study design. `claim_type` is `ai_to_outcome` or `ai_to_other`.

[MEASURED, published full corpus; `site/data/spacy_stats.json` and `site/data/build_info.json`, build 2026-12-04T07:56:48Z, n = 3,555 records] 1,063 claims in 656 records: SVO_ACTIVE 836, SVO_CONJ 95, ASSOC_WITH 77, SURFACE_SEQ 50, SVO_PASSIVE 5. 240 are `ai_to_outcome`. 23 are negated, 75 hedged and 29 attributed (`claims.by_pattern_class`). These are counts of phrasing, **not** evidence that AI improves anything.

[MEASURED, dev split only, n = 2,337 abstracts, used during development] 659 claims in 412 records: SVO_ACTIVE 507, SVO_CONJ 61, ASSOC_WITH 56, SURFACE_SEQ 31, SVO_PASSIVE 4. 142 are `ai_to_outcome`. 16 are negated, 53 hedged and 18 attributed (from `claim_patterns`). These are counts of phrasing, **not** evidence that AI improves anything. Precision has **not** been measured; a hand check of 30 dev claims was used only to find error types (it produced the "?" and numeric-object filters).

### 2.5 displaCy

* `render_displacy_samples(nlp, sentences)` renders entity HTML and a compact dependency SVG with `displacy.render(..., page=False, jupyter=False)`. It never uses `serve`.
* Determinism: displaCy's random uuid is replaced by `dx-<sha256(text)[:12]>`, so two builds are byte-identical (tested).
* CSP: inline `style` attributes are replaced by classes (`entity entity-<LABEL>`, `entity-label`, `displacy-label-text`), and the SVG gets a `viewBox`. The label text stays in the markup, so colour is not the only carrier of meaning. `LABEL_COLORS` in the module lists the intended colours for Visual's CSS.
* Sample selection: `select_displacy_sentences()` picks up to 4 short (≤ 20 words) open-tier sentences from Validation's **dev split**, in `record_id` order. Categories: AI → outcome claim, negated claim, hedged/attributed claim, ≥ 3 custom labels. On the full 2026-12-04 dev split it found 3; no open-tier dev sentence of ≤ 20 words carried a negated claim.
* **Restricted-tier sentences are excluded on purpose**, because they count toward the 100-word per-record display budget (`docs/data-licensing.md`). An empty result is therefore valid. For example, the first 200 dev records in snapshot order are all restricted, so they yield 0 samples. Records passed without the abstracts join raise `ValueError`.
* The four built-in synthetic sentences (`DISPLACY_SAMPLES`) cover negation and the known sm errors. In `spacy_stats` 1.1.0 they are exported with `record_id: null`, `sent: null`, `synthetic: true` and a caption beginning "Synthetic sentence."
* [MEASURED, 2026-12-04] Text is HTML-escaped in both styles (`<script>` becomes `&lt;script&gt;`), and no `style=` attribute remains (unit test). Each real sample is about 15–16 KB (entity HTML plus SVG). The `data` payload alone (no envelope) measured 108,239 bytes on the dev split with 3 corpus and 4 synthetic samples, i.e. 14 markup items (schema budget 600,000). The built `site/data/spacy_stats.json` (full corpus, with envelope) is **108,755 bytes** (11,029 gzip; budget 600,000; `build_info.json` `files`), with 14 markup items, 8 of them synthetic.

### 2.6 Throughput [MEASURED]

Command: `python -m nlp.spacy_layer throughput data/raw/snapshot-2026-12-04.json`. It runs `process_records` end to end (spaCy plus all extraction) on the dev split only: n = 2,337 abstracts, 461,855 words (about 198 words per abstract). Environment: 4 vCPU container, Python 3.13 `.venv`, spaCy 3.8.18, en_core_web_sm 3.8.0, batch_size 64. Date 2026-12-04.

| Setting | Runs | docs/s | words/s |
|---|---|---|---|
| `n_process=1` | 2 | 48.7, 49.9 | 9,622, 9,860 |
| `n_process=2` | 1 | 89.5 | 17,694 |

Model load: 0.39 s. Output with `n_process=2` was byte-identical to `n_process=1` on 300 dev records. In the published build the spaCy stage (`analysis_spacy`) measured **33.6 s** for 3,555 records with `n_process = 2` (`build_info.json` `durations`, build 2026-12-04T07:56:48Z). An earlier build measured 34.8 s for 3,638 records (`reports/build-report.md`); stage times vary between builds. This is slower than the synthetic 63–77 docs/s in `docs/spacy-research.md` §2.11, because real abstracts are longer and the layer also extracts claims, concepts and counts.

### 2.7 Corpus-level descriptive counts (published corpus and dev split; descriptive only) [MEASURED]

**Published full corpus** [MEASURED; `site/data/spacy_stats.json` and `site/data/build_info.json`, build 2026-12-04T07:56:48Z, n = 3,555 records], from `categories` (records with ≥ 1 mention / mentions):

| Category | Records | Mentions |
|---|---|---|
| ai_systems | 3,162 | 18,128 |
| educational_institutions | 54 | 58 |
| educational_technologies | 492 | 916 |
| generative_ai_models | 1,633 | 7,553 |
| learning_outcomes | 1,873 | 5,297 |
| policy_frameworks | 85 | 120 |
| research_datasets | 197 | 407 |
| research_methodologies | 2,119 | 5,233 |
| researchers | 608 | 1,390 |
| student_populations | 1,827 | 4,027 |
| universities | 258 | 358 |

`researchers` is the noisy PERSON-type span count (counted only, never listed; §5). Ruler share of emitted entities (`source_counts`): ruler 41,681 vs NER 9,450, i.e. **81.5%**. `artificial_intelligence` appears in 2,982 of 3,555 records (15,754 mentions, `top_entities`).

The development figures below were measured earlier on the dev split and are kept for traceability.

These counts come from `corpus_spacy_stats` on the 2,337 dev abstracts. Records with ≥ 1 mention:

* AI systems (kind `ai_system`): 2,025
* generative AI models: 1,009
* research methods: 1,356
* learning outcomes: 1,181
* populations: 1,135
* EDU_TECH: 332
* DATASET: 131
* POLICY_FRAMEWORK: 64
* universities: 154
* educational institutions: 31
* records with ≥ 1 PERSON-type span: 463

**Ruler share, with explicit denominators** (dev split, re-measured 2026-12-04 after the Phase 10 review, Finding 12):

* Among **emitted** entities (what `ents` and the site show): ruler 26,471 vs NER 6,651, so the ruler share is **79.9%**. `spacy_stats.source_counts` uses this definition.
* Among **all** NER spans, including PERSON and numeric/temporal labels that are counted but never emitted: NER 15,201, so the ruler share is 63.5%. This figure is in `corpus_spacy_stats()['ner_vs_ruler']` as `ner_all_labels` and `ruler_share_all_labels` only.

The earlier revision of this document quoted 63.5% without saying it used the all-label denominator. These counts are not accuracy figures and not findings about the literature.

## 3. Technical implications

* The browser never runs spaCy. Pasted text gets only `site/js/pattern-matcher.js`. It applies the exported phrase and token patterns (lower case, token boundaries, longest match first), and every hit carries `source: "js-pattern-matcher"`. Its tokenizer is not spaCy's (it splits every hyphen), so browser and corpus results can differ.
* `entity_patterns` schema 1.1.0 carries the optional `gates`/`gate_contexts`, which `export_patterns_for_browser()` now emits by default. The JS matcher therefore applies the same ambiguity gate as the build.
* Per-record outputs are rich intermediates. `shard_fields()` and `spacy_stats_data()` project them onto `records_shard` and `spacy_stats` (schema 1.1.0, including the optional `categories`, `person`, `institution_subtypes`, `ai_system_kinds`, `dep_label_distribution` and `claims` blocks). The projections are validated in tests.

## 4. Implementation reference

| Function | Purpose |
|---|---|
| `load_nlp(patterns_path=PATTERNS_PATH, model="en_core_web_sm") -> Language` | Build the pipeline (fails loudly on a missing pattern file or model) |
| `get_nlp() -> Language` | Process-wide cached `load_nlp()` |
| `process_records(records, batch_size=64, *, nlp=None, n_process=1, max_concepts=25) -> Iterator[dict]` | Per-record outputs, in input order |
| `corpus_spacy_stats(per_record_outputs, *, top_n=50, top_n_per_label=15) -> dict` | Corpus aggregates |
| `render_displacy_samples(nlp, sentences=None, *, max_bytes_per_sample=20000, strip_styles=True) -> list[dict]` | displaCy markup |
| `select_displacy_sentences(records, outputs, *, eligible=None, max_words=20, open_tier_only=True) -> list[dict]` | Deterministic corpus sample choice |
| `export_patterns_for_browser(patterns_path=PATTERNS_PATH, *, include_extensions=True) -> dict` | `data` of `site/data/entity_patterns.json` |
| `spacy_stats_data(stats, displacy_samples=(), *, max_top_entities=200, max_concepts=300) -> dict` | `data` of `site/data/spacy_stats.json` |
| `shard_fields(output, max_concepts=15) -> dict` | Entity rows, concepts and claims for shards |
| `load_snapshot_records(path) -> list[dict]` | Snapshot plus the sibling abstracts file |
| `python -m nlp.spacy_layer throughput [snapshot] [--repeat N] [--n-process K]` | Throughput measurement (dev split only) |

Tests: `.venv/bin/python -m pytest -q tests/unit/test_spacy_layer.py` and `node tests/js/test_pattern_matcher.mjs [export.json]`.

## 5. Limitations and uncertainties

* **OntoNotes accuracy does not transfer.** The published `en_core_web_sm` figures (ents_F 0.8433, LAS 0.8992; `docs/spacy-research.md`) are OntoNotes news/web numbers and say nothing about academic abstracts. Per-label P/R/F1 on this corpus now exist: held-out benchmark (n = 80 records, AI-assisted reference labels, not human gold) in `site/data/evaluation.json` `components[entities].per_label` and `reports/nlp-evaluation.md` (Updated 2026-12-04 by Meta, audit MA-011: was "No P/R/F1 on this corpus exists yet"). Every custom label needs a measured P/R/F1 from Validation's held-out benchmark (`site/data/evaluation.json`) before any accuracy is shown.
* **PERSON is counted, never shown.** Researcher names are personal data (ADR-0005). PERSON spans, and ORG spans containing "et al.", are only counted. NER still labels some author surnames as `ORG` (for example single surnames cited in method sentences) and some non-names as PERSON (Likert, Cronbach and non-English words were seen in the dev split). The count is therefore a noisy count of name-like spans, not a count of researchers, and consumers must not list `other_org` texts as institutions.
* **Claims are surface phrasing, not causal evidence.** A triple says how a sentence is worded. It does not say whether the claim is true, what the design was, or how large any effect is. Do not aggregate claims into "N papers show AI improves X". Negation scope beyond the verb or matrix clause, comparisons ("than controls") and most attribution are not modelled. The fallback can attach the wrong object in long sentences. Claim precision is not yet measured.
* **Generic terms dominate counts.** `artificial_intelligence` appears in 2,982 of 3,555 published records (`top_entities`; 1,880 of 2,337 on the dev split) and partly reflects the search query. It is flagged `generic` in `entity_kinds.json`.
* **Gazetteer coverage.** Patterns were written from the task's term list, the skill examples and a dev-split error analysis (no benchmark records). New AI product names appear constantly, and forms such as "GPT-4-based" (one spaCy token) are missed. Bare `survey`, `interview`, `retention` and `achievement` can over-match.
* **The ORG subtype is rule-based** and keyword-driven. A "Graduate School of Education" without a university keyword becomes `educational_institution`. ROR-based institution data from OpenAlex (ADR-0005) remains the authoritative source for institutions.
* **Non-English text** in the dev split (for example Indonesian sentences) produces NER noise. Language filtering is upstream (Curator).
* **Throughput** varies from run to run (about ±15% per `docs/spacy-research.md` §2.11). The Netlify build machine was not measured.

## 6. Sources

* spaCy EntityRuler API (placement, `phrase_matcher_attr`, overlap rule, JSONL): https://spacy.io/api/entityruler (verified 2026-12-03 per `docs/spacy-research.md`; not re-fetched here)
* spaCy rule-based matching and DependencyMatcher: https://spacy.io/usage/rule-based-matching, https://spacy.io/api/dependencymatcher (verified 2026-12-03 per `docs/spacy-research.md`)
* displaCy `render` API: https://spacy.io/api/top-level#displacy (verified 2026-12-03 per `docs/spacy-research.md`); random uuid ids confirmed in the installed `spacy/displacy/render.py` (line 328, 2026-12-04)
* en_core_web_sm 3.8.0 meta (OntoNotes accuracy): https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json (verified 2026-12-03 per `docs/spacy-research.md`)
* Knowledge notes: `knowledge/spacy-expert/{entity-ruler,pos-lemmas-noun-chunks,dependency-parsing,displacy,model-limitations-domain-shift,rule-based-matchers,named-entities-ontonotes}.md` (verified 2026-12-03)
* Measurements: this document, §2.4–2.7, run on 2026-12-04 in `/home/user/NLPFinalExam/.venv` on `data/raw/snapshot-2026-12-04.json` (dev split, Validation's `nlp.evaluation.split.split_of`)

## 7. Verified facts vs. recommendations

| Item | Status |
|---|---|
| Ruler before `ner` fixes GPT-4→PERSON and K-12→PRODUCT on the test sentence | [MEASURED] unit test |
| `en_core_web_sm` parses "ChatGPT improved X" with *improved* as `amod` | [MEASURED] synthetic sentences |
| 48.7–49.9 docs/s single-process and 89.5 docs/s with 2 processes, n = 2,337 dev abstracts | [MEASURED] |
| OntoNotes scores do not apply to abstracts | [VERIFIED] `docs/spacy-research.md`, `docs/evaluation-and-benchmarks.md` |
| P/R/F1 per custom label | [MEASURED] by Validation on the held-out benchmark; values in `site/data/evaluation.json` (AI-assisted reference labels, not human gold) (Updated 2026-12-04 by Meta, audit MA-011: was "Not yet measured") |
| Ambiguity gate, ORG subtype rules, `SURFACE_SEQ` fallback | [RECOMMENDATION] design choices, evaluate on the benchmark |
| `gates`/`gate_contexts` in `entity_patterns`; categories/person/subtypes/dep distribution/claims in `spacy_stats` | Implemented against schema 1.1.0 (Architect, 2026-12-04) |
