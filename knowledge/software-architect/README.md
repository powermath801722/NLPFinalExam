# Knowledge base: Architect (`software-architect`)

Reference notes for EDUINTEL's static, build-time-NLP architecture: data contracts, runtime constraints, decision records, security and module boundaries. External facts were verified on **2026-12-03** (docs.netlify.com and pyodide.org via curl; web.dev, MDN, json-schema.org and cognitect.com via Firecrawl). Each note ends with "How this applies to EDUINTEL".

| Note | One line |
|---|---|
| [static-data-architecture.md](static-data-architecture.md) | Precomputed JSON layout, per-page files, lazy-loaded shards, content-hashed versions and enforced size budgets (web.dev, MDN). |
| [json-schema-data-contracts.md](json-schema-data-contracts.md) | JSON Schema draft 2020-12 basics, an example contract, build-time validation with `jsonschema` (tested), versioning conventions. |
| [netlify-build-vs-runtime.md](netlify-build-vs-runtime.md) | Summary matrix of what runs on the developer machine, Netlify build, CDN, Functions, Edge, Server and browser, with links. |
| [pyodide-constraints.md](pyodide-constraints.md) | Pyodide 314.0.8 limits (module workers only, no spaCy, no threads, no `nltk.download()`, ~7.5 MiB) and the UI/worker contract. |
| [architecture-decision-records.md](architecture-decision-records.md) | Michael Nygard's ADR format (title, context, decision, status, consequences), an EDUINTEL template and the decisions to record. |
| [static-site-security.md](static-site-security.md) | CSP directives for Pyodide (`'wasm-unsafe-eval'`, jsDelivr), Subresource Integrity and its limits, no secrets in `site/`, safe rendering. |
| [module-boundaries.md](module-boundaries.md) | Layering and one-way dependencies for `nlp/`, `pipeline/`, `site/`, `tests/`, with owners and anti-patterns. |

## Open items

- Whether Pyodide 314.0.8 runs under a CSP without `'unsafe-eval'` (test on a Deploy Preview).
- Whether SRI on a `modulepreload` protects a worker's later import of the same URL (not relied on).
- web.dev's budget figures come from a 2018 article; current web.dev metric guidance was not re-checked.
