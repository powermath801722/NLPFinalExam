# Static-site data architecture: precomputed JSON, page splits, lazy loading, size budgets

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 (web.dev and MDN via Firecrawl; Netlify docs via curl)

## The pattern

EDUINTEL has no runtime server. Every corpus-level result (NLTK statistics, spaCy entities, classifications, topics, similarity, trends, gaps, evaluation scores) is computed once by `python -m pipeline.build` and written as **static JSON** into `site/data/`. The browser only fetches files and renders them. This means:

- the data model is a **set of files with contracts**, not tables behind an API;
- every query the UI supports must either be answerable from a precomputed file or be cheap enough to compute in JavaScript over a small index;
- file boundaries are performance boundaries: how we split the JSON decides what each page downloads.

## Guidance we rely on

**Performance budgets (web.dev).** "A performance budget is a set of limits imposed on metrics that affect site performance", for example page weight, load time on mobile or the number of HTTP requests ([web.dev, Performance budgets 101](https://web.dev/articles/performance-budgets-101)). The article recommends combining quantity-based budgets (bytes, request counts) early in a project with user-centric timings, and suggests starting points of under **5 s Time to Interactive** and under **170 KB** of compressed critical-path resources on a baseline mobile device over 3G. It also says budgets should differ per page type and be enforced in the build. Caveat: the article is dated 2018 ("Last updated 2018-11-05") and is built around TTI; we did not re-check which metrics web.dev recommends today (for example Core Web Vitals). We use its *method* and treat its numbers as conservative defaults, not current standards.

**Lazy loading (MDN).** Lazy loading is "a strategy to identify resources as non-blocking (non-critical) and load these only when needed", which shortens the critical rendering path; it typically happens on interactions such as scrolling and navigation ([MDN, Lazy loading](https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Lazy_loading)). MDN's example (do not download a cart page's resources until the user navigates there) maps directly onto our record-detail views and the Pyodide panel.

**Netlify constraints.** No more than 54,000 files per directory; single files above about 10 MB may fail to upload; default browser caching is `max-age=0, must-revalidate` (see `knowledge/netlify-engineer/static-publishing-and-deploys.md` and `headers-and-caching.md`).

## Proposed file layout

```text
site/data/
  build_info.json            # tiny, revalidated: {"data_version": "<hash>", "snapshot": "2026-12-01",
                             #   "pipeline": "0.3.0", "python": "3.13.x", "nltk": "3.9.4", "spacy": "3.8.18",
                             #   "model": "en_core_web_sm-3.8.0", "context": "production", "built_at": "..."}
  v/<hash>/                  # immutable, cached for a year
    overview.json            # home page: counts, top concepts, PRISMA-style flow numbers
    index.json               # Explorer list: one compact row per record (id, title, year, source,
                             #   taxonomy codes, design, shard)
    facets.json              # filter vocabularies with counts (taxonomy, design, population, year)
    trends.json              # per-year normalised counts, partial-year flagged
    topics.json              # NMF topics: terms + per-topic record ids
    gaps.json                # "potential gaps requiring human verification" matrix
    graph.json               # co-occurrence nodes/edges above frequency floors
    evaluation.json          # P/R/F1, kappa, benchmark size, label provenance
    entity_patterns.json     # exported EntityRuler patterns for the JS matcher
    records/shard-000.json   # full record details incl. NLP fields, ~100 records per shard
    records/shard-001.json ...
site/nltk_data/3.9.4/        # English-only NLTK zips for Pyodide
```

Rules:

1. **One file per page view, plus shards on demand.** Each route fetches at most one or two "page" files on entry; record details come from the shard named in `index.json`, fetched when the user opens a record.
2. **Compact keys and no duplicated abstract text** in list files; full text lives only in shards.
3. **Version by content hash.** `build_info.json` points to `v/<hash>/`; everything under it is immutable. A new build writes a new folder, and the atomic deploy swaps them together.
4. **Every file carries provenance**: `schema_version`, `data_version`, and where relevant the method label (for example `"method": "spaCy en_core_web_sm 3.8.0 + EntityRuler"`).
5. **Deterministic output.** Sorted keys and stable ordering, so two builds of the same snapshot produce byte-identical files and the same hash.

## Budgets (our targets; enforced by the build)

| Asset | Budget (gzip/brotli on the wire) | Rationale |
|---|---|---|
| HTML + CSS + app JS for first view | ≤ 170 KB | web.dev starting point for critical-path resources |
| `overview.json` | ≤ 50 KB | needed for first paint of the home page |
| `index.json` + `facets.json` | ≤ 400 KB (≤ 1.5 MB raw) | Explorer list and client-side filtering over ~3,000 rows |
| Any single shard | ≤ 150 KB (≤ 1 MB raw) | one record view should be one small request |
| Any single file, raw | < 5 MB | far below Netlify's ~10 MB CDN warning |
| Pyodide + NLTK (jsDelivr) | ~7.5 MiB, **only** after the user opens the panel | measured in `docs/netlify-architecture.md` §2.5 |

`pipeline/export/` should compute raw and gzip sizes for every file and fail the build when a budget is exceeded, writing a `site/data/v/<hash>/sizes.json` report for QA. (Netlify's own compression of responses is not documented on the pages we read, so we budget with our own gzip estimate.)

## How this applies to EDUINTEL

- `pipeline/export/` owns the layout above; `site/js/data.js` owns fetching it (one `fetchJSON()` helper with error handling, see `knowledge/frontend-engineer/fetch-json-error-handling.md`).
- The Explorer must not load record shards to filter; every filterable field must be in `index.json`/`facets.json`.
- Pyodide is never on the critical path: it loads in a module worker only when "Analyze Your Own Research" is opened.
- A 404 on a shard after a deploy means the tab is stale (the hash changed): show "EDUINTEL was updated; reload" rather than an error.
- Changing a file's shape is a contract change: bump `schema_version` and update the JSON Schema (`json-schema-data-contracts.md`).

## Sources

- web.dev, Performance budgets 101 (Milica Mihajlija; last updated 2018-11-05): https://web.dev/articles/performance-budgets-101 (Verified: 2026-12-03 via Firecrawl)
- MDN, Lazy loading: https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Lazy_loading (Verified: 2026-12-03 via Firecrawl)
- Netlify Deploy overview (54,000 files per directory): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
- Netlify Build troubleshooting tips (files over 10 MB): https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- Netlify Caching overview (default Cache-Control): https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03)
- Project sizes and measurements: `docs/technical-recommendations.md` §4.3, `docs/netlify-architecture.md` §2.4–2.5, §4.4
