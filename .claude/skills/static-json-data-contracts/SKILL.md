---
name: static-json-data-contracts
description: Design, version and validate the static JSON files in site/data/ that connect EDUINTEL's Python build to the vanilla-JS front end and the Pyodide worker - schemas, field naming, provenance fields, size budgets and lazy-loading splits. Use when adding or changing any exported JSON file, its schema, or front-end code that reads one.
when_to_use: Adding a site/data file; renaming or adding a field; splitting a large file into shards; writing a JSON Schema; a front-end view needs new data; checking size budgets; reviewing export code in pipeline/export/.
---

# Static JSON Data Contracts

## Purpose

EDUINTEL has no runtime server or database. The versioned JSON files in `site/data/` *are* the API and the database: the Python build writes them, and the browser (Explorer, charts, graph, evaluation page, Pyodide worker, JS entity matcher) reads them. A silent shape change breaks the site without any server error. This skill makes each file an explicit, versioned, validated contract with provenance and a size budget.

## When to use / when not to

Use it whenever a JSON file crosses the build/browser boundary, or when `data/processed/` files are consumed by another agent's module. Do not use it for transient debug output, and do not invent a "backend API": there are no endpoints, only static files.

## Procedure

1. **Start from the consumer.** Write down which view or worker reads the file, which fields it needs, and when it loads (on page load vs. lazily on click).
2. **Pick or extend a file.** Reuse an existing file if the data belongs there. New files go in `site/data/<name>.json` (or `site/data/<name>/<shard>.json` for shards).
3. **Write the schema first.** Add `schemas/<name>.schema.json` (JSON Schema draft 2020-12), starting from [json-contract-template.json](json-contract-template.json). Mark required fields; set `additionalProperties: false` on records so typos fail.
4. **Use the standard envelope.** Every file has `schema` (name), `schema_version` (semver), `provenance` and `data` (see conventions).
5. **Name fields consistently.** `snake_case`; ids as `record_id`; counts as `n_*` or `count`; shares as `share` (0–1, not percent); years as integers; character offsets as `start`/`end` (end exclusive); labels as the canonical upper-case spaCy labels (`AI_SYSTEM`, `EDU_TECH`, `RESEARCH_METHOD`, `LEARNING_OUTCOME`, `POPULATION`, `POLICY_FRAMEWORK`, `DATASET`).
6. **Budget the size.** Keep the Explorer index under about 1.5 MB; total site data within the ADR-0006 budget (25 MB raw; measured 18.6 MB, 4.2 MB gzip on 2026-12-04); put per-record detail in shards of 50 records (ADR-0006) loaded on demand. Measure bytes after export and record them in `site/data/build_info.json`.
7. **Validate in the build.** `pipeline/export/` validates every file against its schema before writing; the build fails loudly on any violation.
8. **Version changes.** Additive optional field: minor bump. Rename, removal, type or meaning change: major bump, update all consumers in the same change, and announce it in a structured handoff.
9. **Test it.** Schema tests in `tests/integration/` load each exported file and validate it; front-end smoke tests in `tests/browser/` check the views render with the real files.

## EDUINTEL conventions

Envelope (binding, ADR-0001):

```json
{
  "schema": "eduintel/records-index",
  "schema_version": "1.0.0",
  "provenance": {
    "snapshot": "data/raw/snapshot-YYYY-MM-DD.json",
    "snapshot_date": "YYYY-MM-DD",
    "corpus_sha256": "<hex>",
    "pipeline_version": "<semver or git sha>",
    "sources": ["OpenAlex (CC0 metadata)", "ERIC"],
    "generated_by": ["NLTK", "spaCy", "rule-based classifier"]
  },
  "data": []
}
```

- Volatile values (build timestamp, durations) live only in `site/data/build_info.json`, so other files stay byte-identical across rebuilds of the same snapshot.
- Known files (planned): `records_index.json`, `records/<shard>.json`, `aggregates.json` (counts with n), `trends.json`, `gap_matrix.json` and `future_work.json` ("potential gaps requiring human verification"), `graph.json` (nodes, edges with `records` (supporting record ids), `n_records` and weights), `entity_patterns.json` (exported EntityRuler patterns with canonical `id`, for the JS matcher), `evaluation.json` (metrics with n and definitions), `build_info.json`.
- Every record that shows an abstract carries `source`, `source_id`, `url` (link-back) and a licence/attribution note.
- Methodological caveats travel with the data where the UI needs them (for example `"caption": "Co-occurrence is not causation"` in `graph.json`; `"label_provenance": "AI-assisted reference labels, not human gold"` in `evaluation.json` when applicable).
- Front-end fetch paths are absolute from the site root: `/data/<name>.json`.

## Quality checklist

- [ ] Schema file exists and the build validates against it.
- [ ] Envelope fields present; `schema_version` bumped correctly.
- [ ] Field names follow the conventions; no percent/share ambiguity; units documented.
- [ ] Output is deterministic (sorted keys and arrays, rounded floats).
- [ ] Size measured and within budget; large data is sharded and lazy-loaded.
- [ ] Provenance and attribution present.
- [ ] All consumers updated and told (handoff) for breaking changes.
- [ ] No personal data beyond public bibliographic metadata; no user-submitted text.

## Common pitfalls

- Shipping the full corpus with abstracts in one file that the home page loads.
- Encoding meaning in position (arrays of arrays) without a schema; prefer objects or documented tuples.
- Changing a field name in Python and forgetting the JS reader.
- Writing timestamps into every file, so caches and diffs churn.
- Percent in one file and 0–1 share in another.
- Emitting `NaN`/`Infinity` (invalid JSON for browsers' `JSON.parse`); use `null` with a reason.

## Who holds this skill

- **Expert ★:** Architect (`software-architect`), Pipeline (`pipeline-engineer`).
- **Working:** Interface (`frontend-engineer`), Visual (`visualization-expert`), Graph (`knowledge-graph-expert`), Pyodide (`pyodide-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`), Quality (`qa-engineer`).

## References

- Template: [json-contract-template.json](json-contract-template.json)
- Project: [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) §4.3–4.4, [docs/netlify-architecture.md](../../../docs/netlify-architecture.md) §4.2, §4.4 and §3 (file counts, caching), [docs/advanced-nlp-methods.md](../../../docs/advanced-nlp-methods.md), [docs/evaluation-and-benchmarks.md](../../../docs/evaluation-and-benchmarks.md) §3, [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md)
- Knowledge: `knowledge/software-architect/`, `knowledge/pipeline-engineer/`
- Related skills: `structured-handoff`, `python-build-pipelines`, `software-architecture-design`
- Official (Verified: 2026-12-03): [Understanding JSON Schema](https://json-schema.org/understanding-json-schema); [jsonschema for Python](https://python-jsonschema.readthedocs.io/en/stable/); [Python json module](https://docs.python.org/3/library/json.html); [Netlify custom headers](https://docs.netlify.com/manage/routing/headers/)
