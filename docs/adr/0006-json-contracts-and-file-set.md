# ADR-0006: JSON contracts, file set, record ids and compact layout

**Status:** Proposed, 2026-12-04 (Pipeline may implement against it now; acceptance by the orchestrator pending, because item 5 departs from the brief) · **Deciders:** software-architect (owner); orchestrator for the budget trade-off · **Builds on:** ADR-0001 (envelope, flat layout), ADR-0002 (offsets, worker protocol), ADR-0005 (privacy, graph scope)
**Consulted:** `knowledge/software-architect/{json-schema-data-contracts,static-data-architecture,module-boundaries,static-site-security}.md`, `knowledge/pyodide-engineer/security-csp.md`, `docs/technical-recommendations.md` §4.3–4.4, `docs/netlify-architecture.md` §2.3–2.5, `docs/advanced-nlp-methods.md` §2.5–2.9

## Context
Step 6 needs one schema per file in `site/data/` (ADR-0001) so that Pipeline, Interface, Visual, Graph and Pyodide can work in parallel. The brief set these budgets: records index ≤ 1.5 MB, each shard ≤ 500 KB, all of `site/data/` ≤ 25 MB. It also asked for about 250 records per shard. Several skills had proposed shapes that disagree with each other (record id format, file names, field names).

**Measurements** [MEASURED, 2026-12-04]: a throwaway generator in the Architect's session scratchpad (not committed) produced synthetic sizing fixtures. They contain realistic field lengths and no research records, are valid against the schemas, and were never committed. Pipeline must re-measure on the real snapshot. Two profiles were used. *Moderate*: 8 sentences of 26 words, 8 entities, 10 cues, 12 concepts and 1 claim per record, 90-character titles. *Pessimistic*: 9 × 24 words, 12 entities, 15 cues, 15 concepts, 2 claims, 110-character titles. All files were written with `json.dumps(sort_keys=True, separators=(",", ":"))`, and sizes are raw bytes (gzip −9 in brackets).

| Layout | Index, 4,000 records | Shard bytes per record |
|---|---|---|
| One object per row and per sentence/cue/entity, all fields in both files | 2,663,354 (153,317 gzip) | 8,426 (pessimistic) |
| Row tables (column header + tuple rows) | 1,883,570 | 6,611 (pessimistic) |
| + venue lookup, top-3 entities in the index, each field in exactly one file, licence note per shard | **1,507,012 moderate / 1,588,397 pessimistic** (157,275 / 148,280 gzip) | **4,612 moderate / 6,020 pessimistic** |

With 250 records per shard, even the final layout gives 1.15–1.5 MB per shard, which breaks the 500 KB budget.

## Options considered
| Option | Pros | Cons |
|---|---|---|
| A. Objects everywhere, 250 records per shard | Most readable | Measured 2.66 MB index, about 2.1 MB shards and 34 MB total at 4,000 records: fails all three budgets |
| B. Budgets counted in gzip bytes | Objects stay readable | Reinterprets the brief's numbers; raw size still drives parse time and memory on phones |
| C. Row tables for the four high-volume arrays, each field in one file, 50 records per shard (**chosen**) | Meets the budgets up to about 3,750–4,000 records (moderate) or about 3,300–3,500 (pessimistic). Still strictly validated (`prefixItems`, `columns` is a `const`) | The JS converts rows to objects once, and positions are part of the contract |

## Decision
1. **Record ids.** `record_id` is the OpenAlex work id (`W…`) or the native ERIC id (`ED…`/`EJ…`): pattern `^(W[0-9]+|E[DJ][0-9]+)$`, with no prefix or URL. A record merged across sources keeps its OpenAlex id. Sentence references are `<record_id>#s<index>`. This supersedes `ERIC:EJ…` in the `python-engineering` skill and matches the router pattern in `knowledge/frontend-engineer/hash-routing.md`.
2. **Schemas.** `schemas/<name>.schema.json` (draft 2020-12, `$id` `https://eduintel.invalid/schemas/<name>.schema.json`). Each file schema is `allOf: [{"$ref": "_envelope.schema.json"}]` and fixes `schema` to `"eduintel/<name>"`. Shared definitions live in `_envelope.schema.json#/$defs`. Each schema carries `x-eduintel` (`file`, `budget_bytes`, owners, consumers, load trigger) and one illustrative `examples` instance. The build and `tests/schema/test_schemas.py` resolve refs offline with a `referencing.Registry` keyed by `$id`.
3. **File set** (22 files plus shards; `docs/architecture.md` §4). Changes from the brief and the skills:
   * **merged:** `similarity` goes into each shard record (`similar`, at most 5), because its only consumer is the record view, which already loads the shard. `performance` goes into `build_info.json`, because timings are volatile and ADR-0001 keeps volatile values there only. `displacy_samples.json` (displaCy skill) goes into `spacy_stats.json` (brief).
   * **split:** `author_index.json` is split from `institutions.json`. It is the only file outside record citations that holds author names, so Ethics can audit it alone, and it loads only on the first author search.
   * **added:** `lexicons.json`, the build's hedge/booster/negator lexicons, stoplists, `claim_cues` and `design_rules`, so the in-browser analyser applies the same rules.
   * **renamed or retargeted:** `evidence_profile.json` (not `evidence_profiles.json`). `taxonomy.json` holds all controlled vocabularies, including canonical entity display names (moved out of `entity_patterns.json`). `live_result.schema.json` (named in ADR-0002) is the worker's result shape. It has no envelope and is not a `site/data` file.
4. **Compact layout.**
   * `records_index.json` is a row table (`data.columns` plus tuple rows in `data.records`) with a `data.venues` lookup table and at most 3 entities per row.
   * In shards, `sentences`, `cues` and `entities` are row tables whose columns are given once in `data.columns`.
   * **Each field lives in exactly one file.** List fields (title, year, venue, DOI, categories, primary design, populations, citation counts) are only in the index, and the record view joins the index row with the shard record.
   * All other arrays stay objects.
5. **Shards.** `site/data/records/shard-NNN.json`, at **50 records per shard** (a constant in `pipeline/export`), assigned in `record_id` order. Measured maximum: 230,618–301,009 B per shard (budget 500,000). This replaces the brief's "about 250".
6. **One cue mechanism.** Every "why this label?" highlight (sentence role, hedge, booster, negation, verb class, design evidence passage, category, population, sample size) is a row in the record's `cues` table (`kind`, `label`, `sent`, `start`, `end`, `rule`). Text is always sliced from `abstract.text`.
7. **Vocabularies.**
   * Fixed enums only where the value set is fixed project-wide: `source`, `confidence` (high/medium/low), `direction` (positive/mixed/null/negative/not_stated), the 7 custom entity labels.
   * Category, design, population, role and verb-class ids are validated as snake_case. Their allowed values live in the owners' specs (`data/metadata/*.json`) and are exported in `taxonomy.json`.
   * Taxonomy dimensions are called **categories** in every `site/data` file.
8. **Privacy and honesty guards in the schemas.**
   * `PERSON` entities are never exported.
   * No field anywhere may be named `quality_score`, `certainty`, `effect_size`, `evidence_score`, `works`, `risk_of_bias`, `rank`/`ranking`, `author_count` or `h_index` (tested).
   * `graph.json` requires `n_records ≥ 5`, `causal: false` and the ADR-0005 caption.
   * `institutions.json` requires `ordering: "alphabetical"`.
   * `author_index.json` has no counts.
   * `evaluation.json` requires the text "AI-assisted reference labels, not human gold" whenever labels are AI-assisted.
   * `flow.json` requires "EDUINTEL is not a PRISMA-compliant systematic review".
   * `build_info.json` pins `nltk` 3.9.4, `en_core_web_sm` 3.8.0 and Pyodide 314.0.8.

## Consequences
* **Positive:** budgets fit the ADR-0003 target corpus. Contracts are machine-checked in the build and in pytest. Owners can implement in parallel.
* **Negative:** tuple rows are less self-describing, so the front end needs one `rowsToObjects(columns, rows)` helper in `site/js/data.js`. Adding a column is a **minor** bump only when it is appended at the end; reordering or removing one is **major**.
* **Risk:** at more than about 3,750 included records (moderate profile) the index exceeds 1.5 MB, and the build fails loudly. The reduction order (`docs/architecture.md` §6.3) is an Architect decision and needs a schema bump, not a silent change.
* **Follow-ups:** Pipeline implements export and validation. The owners of the skills and notes listed in `docs/architecture.md` §13 align their examples. Meta reviews.
