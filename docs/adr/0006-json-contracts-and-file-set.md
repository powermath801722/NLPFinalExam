# ADR-0006: JSON contracts, file set, record ids, abstract display and compact layout

**Status:** Accepted, 2026-12-04, by Atlas (orchestrator). Items 4–5 (50 records per shard; DOI in the shard, not the index) are accepted on measured evidence: about 250 per shard breaks the 500 KB shard budget, and keeping the DOI in the index measured 1,533,482 B, over the 1.5 MB index budget. DOI links are still shown on every record card.
**Deciders:** software-architect (owner); orchestrator for the budget trade-offs.
**Builds on:** ADR-0001 (envelope, flat layout), ADR-0002 (offsets, worker protocol), ADR-0005 (privacy, graph scope).
**Inputs:** orchestrator decisions of 2026-12-04 (ERIC id form; abstract display policy from Ethics, `docs/data-licensing.md`; evaluation fields from Validation; live/NLTK fields from Lex).
**Consulted:**
* `knowledge/software-architect/{json-schema-data-contracts,static-data-architecture,module-boundaries,static-site-security}.md`, `knowledge/pyodide-engineer/security-csp.md`;
* `docs/technical-recommendations.md` §4.3–4.4, `docs/netlify-architecture.md` §2.3–2.5;
* `nlp/nltk_core.py`, `nlp/nltk_layer.py`, `nlp/evaluation/run_eval.py`.

## Context
Step 6 needs one schema per file in `site/data/` (ADR-0001) so that Pipeline, Interface, Visual, Graph, Lex, Validation and Pyodide can work in parallel. The brief set these budgets: records index ≤ 1.5 MB, each shard ≤ 500 KB, all of `site/data/` ≤ 25 MB. It also asked for about 250 records per shard. Skills had proposed shapes that disagree with each other and with the code the specialists then wrote.

**Measurements** [MEASURED, 2026-12-04, all with the export serialisation `sort_keys=True, separators=(",", ":")`, raw bytes, gzip −9 in brackets]:

| Input | Layout | Index | Shard |
|---|---|---|---|
| Synthetic sizing fixture, 4,000 records, pessimistic profile | objects everywhere, all fields in both files | 2,663,354 (153,317) | 8,426 B/record |
| Same | row tables + venue lookup + top-3 entities + one field one file | 1,588,397 | 6,020 B/record |
| **Real snapshot `data/raw/snapshot-2026-12-04.json` (n = 3,802; 2,653 restricted-tier abstracts)**: real titles (mean 109.4 chars), venues, sources, abstracts and excerpt rule; NLP fields synthetic at moderate density | final layout, DOI in the index | 1,533,482: **over budget** | — |
| Same | **final layout (DOI in the shard)** | **1,426,927 (217,540)** | max 191,918 B per 50-record shard; index + 77 shards = 13,689,697 B |

The fixtures and the measuring script live in the Architect's session scratchpad and were not committed. All generated files validated against the schemas (`tests/schema`, 229 passed on the real-data run).

## Options considered (layout)
| Option | Pros | Cons |
|---|---|---|
| A. Objects everywhere, 250 records per shard | Most readable | Fails the index, shard and total budgets (measured) |
| B. Count the budgets in gzip bytes | Keeps objects | Reinterprets the brief; raw size still drives parse time and memory on phones |
| C. Row tables for the four high-volume arrays, each field in one file, 50 records per shard (**chosen**) | Meets every budget on the real corpus; still strictly validated (`prefixItems`, `columns` is a `const`) | The JS converts rows once, and positions become part of the contract |

## Decision
1. **Record ids follow the snapshot** (the source of truth, orchestrator 2026-12-04).
   * `record_id` matches `^(W[0-9]+|ERIC:E[DJ][0-9]+)$`. A merged record keeps its OpenAlex id.
   * Sentence refs are `<record_id>#s<n>`, where `n` is the global spaCy sentence index.
   * Published files never use the prefix-stripped "canonical" ERIC id. Validation may keep it internally for its split hash.
2. **Schemas.**
   * Location and id: `schemas/<name>.schema.json`, draft 2020-12, `$id` `https://eduintel.invalid/schemas/<name>.schema.json`.
   * Each file schema is `allOf: [{"$ref": "_envelope.schema.json"}]`, fixes `schema` to `"eduintel/<name>"` and fixes the **major** of `schema_version`. Shared definitions live in `_envelope.schema.json#/$defs`.
   * `x-eduintel` records the file, `budget_bytes`, owners, consumers, load trigger and the current `schema_version`.
   * Each schema embeds one illustrative `examples` instance.
   * The build and `tests/schema/test_schemas.py` resolve refs offline with a `referencing.Registry` keyed by `$id`.
3. **File set** (22 files plus shards; `docs/architecture.md` §4). Changes from the brief and the skills:
   * **merged:**
     * `similarity` goes into shard records (`similar`, at most 5). Its only consumer is the record view, which already loads the shard.
     * `performance` goes into `build_info.json`. Timings are volatile, and ADR-0001 keeps volatile values there only.
     * displaCy samples go into `spacy_stats.json` (as the brief says; not `displacy_samples.json`).
   * **split:** `author_index.json` is split from `institutions.json`. It is the only file outside record citations that holds author names, so it can be audited alone, and it loads only on the first author search.
   * **added:** `lexicons.json` (the build's lexicons and rule specs, so the browser applies the same rules).
   * **retargeted:**
     * `evidence_profile.json` (not `evidence_profiles.json`).
     * `taxonomy.json` holds every controlled vocabulary, including entity display names.
     * `live_result.schema.json` is the worker result (no envelope).
4. **Compact layout.**
   * `records_index.json` is a row table (`data.columns` + tuple rows) with a `data.venues` lookup and at most 3 entities per row.
   * Shard `sentences`, `cues` and `entities` are row tables whose columns are given once in `data.columns`.
   * **Each field lives in exactly one file.** List fields (title, year, venue, categories, primary design, populations, citation counts) live in the index. **DOI and abstract display live in the shard**: DOI moved there because the real corpus put the index 33 KB over budget with it.
5. **Shards.** `site/data/records/shard-NNN.json` at **50 records** (a constant in `pipeline/export`), in `record_id` order. This replaces the brief's "about 250", which would give shards of about 0.8–1.5 MB.
6. **Abstract display** (Ethics policy, `docs/data-licensing.md`, `data/metadata/licences.json`). No raw `abstract` field exists in `site/data`. Each shard record carries `abstract_display = {text, is_excerpt, rights_tier, attribution, source_url}`.
   * **Open tier:** the full abstract.
   * **Restricted tier:** `is_excerpt: true` and at most 100 words, enforced by the schema pattern.
   * **Offsets:** `sentences`, `cues` and `entities` offsets index the displayed text. For excerpts, only spans inside the excerpt are listed. Sentence rows carry their global index (`sent`), and `n_sentences_total` gives the full count. The analysis itself always uses the full abstract.
   * **Display budget:** the budget is per record across all files (excerpt, conflict and future-work sentences, claim fragments, KWIC lines, evaluation error excerpts, displaCy samples). Pipeline enforces it in export, and `tests/schema` checks it on built data.
   * **`source_url`:** the first available of the DOI resolver, an http(s) `landing_url`, or the source record page.
7. **One cue mechanism.** Every "why this label?" highlight is a row in the record's `cues` table (`kind`, `label`, `sent`, `start`, `end`, `rule`).
8. **Vocabularies.**
   * Enums only where the set is fixed project-wide: `source`, `confidence`, `direction` (positive/mixed/null/negative/not_stated), the 7 custom entity labels, and the evaluation components (entities, taxonomy, study_design, sentence_roles, hedges, negation, boosters, causal_language, finding_direction).
   * Category, design, population, role and verb-class ids are validated as snake_case. Their members are defined in the owners' specs and exported in `taxonomy.json`.
   * Taxonomy dimensions are called **categories** in `site/data`.
9. **Versions on 2026-12-04:** all files 1.0.0, except `nltk_stats` 1.1.0 (optional `kwic`, `tone_by_year`, `trigrams_with_query_bigram`, `domain_term_categories`, `suppressed` flags, `min_records_per_year`), `evaluation` 1.1.0 (optional `overlap`, `label_confusion`, `canonical_id_agreement`, `excluded`, `level`, nullable error offsets, top-level `dataset_quality`, component `finding_direction`), `spacy_stats` 1.1.0 (optional `categories` with per-category `source`, `person` as counts only, `institution_subtypes` as counts only, `dep_label_distribution`, `claims.by_verb`/`by_pattern_class`/`by_claim_type`, `ai_system_kinds`; displaCy samples may have `record_id: null` only when `synthetic: true`; no field lists `other_org` surface texts), `entity_patterns` 1.1.0 (optional `gates` plus `gate_contexts`, the first requiring the second) and `live_result` 1.1.0 (optional `measures`, `boosters`, `caveats`, `bigrams`, `sentence_source`, `entities`, per-sentence `hedged`/`boosted`/`negations` with scope, `tone_label`). The records shard is still 1.0.0 because nothing had been built against `abstract` before it was replaced.
   **Phase 10 amendment (2026-12-04, software-architect; from Pipeline's build handoff).** All changes are additive, so they are minor bumps. Files built at 1.0.0 still validate (`tests/schema`: 284 passed, 3 skipped, before Pipeline's 06:53 rebuild). Because export stamps `schema_version` from the schema, a rebuild declares 1.1.0 at once, and the gated checks then fail until Pipeline emits the new fields.
   * `build_info` **1.1.0**. `nltk_data[].path` may be nested (`^nltk_data/[a-z0-9_]+(/[a-z0-9_]+)*\.zip$`). It must equal `"nltk_data/" + package + ".zip"`, for example `nltk_data/corpora/stopwords.zip`, which is the URL the worker fetches. `package` now has the matching pattern. This is stricter than the proposed `[a-z0-9_/]+`, which would also accept `//` and a trailing `/`.
   * Shared `direction` enum gains **`unclear`**: a finding sentence whose direction cannot be resolved. It is the label from Evidence's `claim_cues.json` and `evidence_profile_spec.json`. `not_stated` now means only "no finding sentence". The files that reference the enum move to **1.1.0**: `records_index`, `records_shard`, `evidence_profile`, `conflicts` and `taxonomy`. Mapping `unclear` to `not_stated` or to `null` is withdrawn, because it changes the meaning. `null` means "no difference reported".
   * `gap_matrix` **1.1.0**. The data has **two 2-D grids** (category × population and category × design group, per `gap_matrix_spec.json`), not a cube. Each cell carries `grid`, and the axis that grid does not use holds the sentinel `"all"`. Both rules are enforced with `if`/`then`. `record_ids` is listed only when `n ≤ 12`. `row_unclassified` is the "no category" row of each grid, not a per-category count. Its keys are `population:<id>` or `design:<id>`, enforced by a pattern since 1.1.0, and `n` is the number of records with no category in that column. Interface's view already reads this shape. A 2.0.0 split into `grids.{category_by_population, category_by_design_group}` is deferred; it would need a coordinated front-end change.
   * `flow` **1.1.0**. Adds optional `screening.stages[]` (`id`, `applied_by` acquisition|build, `applies_to`, `method`, `records_screened`, `excluded`). `screening.excluded` stays the per-key sum over the stages, and `tests/schema` checks this.
   * `future_work` **1.1.0**. Adds optional `named_by_authors` (boolean) and `named_cues` (the population and design-cue ids the sentence itself names). Each requires the other: `true` needs at least one cue, and `false` needs none.
   * Version-gated built-data checks in `tests/schema` apply each rule once a built file declares 1.1.0.

   **Phase 10 amendment 2 (2026-12-04, software-architect; from Evidence's audit P10-03, -07, -09, -11 and -14 in `reports/validity-audit.md`).** These are all minor bumps to **1.2.0**. Every new field is optional, so files built at 1.1.0 still validate. The rules for complete data apply once a file declares 1.2.0.
   * `nltk_stats` **1.2.0** (Pipeline, from Interface): optional `kwic.n_dropped` (count of KWIC lines removed by the restricted-excerpt licensing filter), so the UI can state it; additive, so a minor bump.
   * `evidence_profile` **1.2.0**.
     * **`by_n_band`:** `not_reported` and `not_applicable` are separate values again (P10-07). `not_stated` stays in the enum only for files before 1.2.0, and tests reject it from 1.2.0 on.
     * **New per-profile fields (P10-11), all from `evidence_profile_spec`:**
       * `label_confidence`, `by_design_confidence` and `by_design_group`;
       * `by_year`, as `{year, n, partial}`;
       * `n_band_by_direction` and `design_group_by_direction`, as `{row, col, n}` cells;
       * `reporting_cues`, with the 6 cue counts plus `limitation_by_design_group` `{design_group, with_limitation, records}` (two counts, never a rate);
       * `chartable` (n ≥ 5) and `cross_tables_shown` (n ≥ 20);
       * `anchor_syntheses`, as `{citation, url, doi, kind}`. These are hand-curated by Scholar and not computed from the corpus.
     * **New top-level fields:** `captions` (the spec caption templates, including `cannot_tell`) and `spec_versions`.
     * **Unclassified profile:** a profile with `category: "unclassified"` is allowed and sorts last.
     * **Completeness rule from 1.2.0 (tested):**
       * every facet lists every value, zeros included, in the spec order;
       * directions are in the order positive, null, negative, mixed, unclear, not_stated;
       * each facet sums to `n_records`;
       * the cross tables are complete.
     * **Kept for 1.x consumers:** the old `causal_wording_non_experimental` and `limitation_*` fields. They must agree with `reporting_cues`.
     * **Budget:** raised from 100,000 B to **200,000 B**. The simulation on the 2026-12-04 build measured 123,885 B for 18 profiles.
     * **Traceability:** each count must open exactly its records (spec `traceability`). This is **not** solved here, because `records_index` has no n-band or design-group column. It is open for a later decision, either index columns or a filter over shard data.
   * `conflicts` **1.2.0**.
     * **Items (P10-03):** `doi` (nullable), `source_url` (http(s)) and `citation` (the `docs/data-licensing.md` §2.5 short form; author names appear only here). The three fields require each other.
     * **Groups:** `sides[]` as `{direction, n_total, n_shown}`. `n_total` counts finding sentences before truncation, and `n_shown` counts the items listed. These numbers are for a neutral "M shown of N" line only, never for column headings (P10-02).
   * `gap_matrix` **1.2.0**. Optional `summary` (P10-09) with `cells_eligible`, `cells_meeting_count_rule`, `cells_hatched_low_confidence`, `cells_flagged` and `rows_reliable` (category ids). `cells_flagged` was added so the UI can state "0 cells are marked" from data. Tests check it against the cells' signals.
   * `evaluation` **1.2.0**. Optional `spec_versions` (P10-14): the rule versions the scored predictions used, copied from the frozen result. Tests require it to be non-empty from 1.2.0.
10. **Privacy and honesty guards** (tested):
    * no `PERSON` entities;
    * no field named `quality_score`, `certainty`, `effect_size`, `evidence_score`, `works`, `risk_of_bias`, `rank`/`ranking`, `author_count` or `h_index`;
    * graph edges have `n_records ≥ 5`, `causal: false` and the ADR-0005 caption;
    * institutions are `alphabetical`, and the author index has no counts;
    * AI-assisted evaluation labels must carry "AI-assisted reference labels, not human gold";
    * `flow` must state "EDUINTEL is not a PRISMA-compliant systematic review";
    * `build_info` pins `nltk` 3.9.4, `en_core_web_sm` 3.8.0 and Pyodide 314.0.8.

## Consequences
* **Positive.** Budgets are met on the real corpus with a 5% margin on the index. Contracts are machine-checked in the build and in pytest, and the specialists' actual outputs validate (Validation `evaluate()`; Lex `analyze_text`/`corpus_stats` mapped to the 1.1.0 fields).
* **Negative.**
  * The front end needs one `rowsToObjects(columns, rows)` helper.
  * Adding a column is minor only when it is appended at the end; reordering or removing one is major.
  * DOI search needs the shard.
* **Risks.**
  * The index margin is about 73 KB. More categories per record, or a larger corpus, can break it. The build then fails loudly, and the reduction order in `docs/architecture.md` §6.3 applies.
  * 219 snapshot records have neither a DOI nor an http landing URL, so `source_url` falls back to the source record page.
* **Follow-ups.**
  * Pipeline implements export, the excerpt rule and the budget checks.
  * Validation stops canonicalising `record_id` in published error examples.
  * Lex extends `to_live_result`/`to_nltk_stats_data` to fill the 1.1.0 fields.
  * Skill and note owners align (`docs/architecture.md` §13).
  * Meta reviews.
