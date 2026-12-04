# ADR-0001: Static data layout, schemas, envelope and caching

**Status:** Accepted, 2026-12-04 · **Deciders:** project lead (via Atlas) · **Supersedes:** content-hashed layouts in some knowledge notes

## Context
The Meta audit (TV-001) found three incompatible layouts:
* (A) flat `site/data/*.json` with schemas in `schemas/` (CLAUDE.md);
* (B) schemas in `pipeline/export/schemas/` (several skills);
* (C) content-hashed `site/data/v/<hash>/` and `site/nltk_data/v1/` with one-year `immutable` caching (Architect, Netlify, Frontend and Pyodide notes).

A one-year immutable cache on un-hashed URLs would serve stale data for a year after a redeploy. Netlify's default for static files is `Cache-Control: public, max-age=0, must-revalidate`, with the CDN cache invalidated on every deploy (`docs/netlify-architecture.md` §2.3, verified 2026-12-03).

## Decision
1. **Layout (A), flat:**
   * build output in `site/data/<name>.json` (large collections may be sharded as `site/data/<name>/<shard>.json`);
   * NLTK data zips in `site/nltk_data/<category>/<package>.zip` (NLTK's own layout: `tokenizers/punkt_tab.zip`, `corpora/stopwords.zip`, `sentiment/vader_lexicon.zip`; amended 2026-12-04, because NLTK resolves resources by this path, as verified in Pyodide 314.0.8);
   * JSON Schemas in the repo-root `schemas/<name>.schema.json`.
   There are no content-hashed directories in V1.
2. **Caching:** keep Netlify's default revalidating cache for `/data/*`, `/nltk_data/*`, `/js/*`, `/css/*` and `/py/*`. **No `immutable` header on any un-hashed path.** Pyodide itself is loaded from the version-pinned jsDelivr URL (`/pyodide/v314.0.8/full/`), which is immutable by construction.
3. **Envelope** (as in the `static-json-data-contracts` skill): every JSON file in `site/data/` is an object with:
   ```json
   {"schema": "eduintel/<name>", "schema_version": "1.0.0",
    "provenance": {"snapshot": "data/raw/snapshot-YYYY-MM-DD.json", "snapshot_date": "YYYY-MM-DD",
                   "corpus_sha256": "<hex>", "pipeline_version": "<semver>",
                   "sources": ["OpenAlex (CC0 metadata)", "ERIC"], "generated_by": ["NLTK", "spaCy", "rule-based classifier"]},
    "data": ...}
   ```
   Volatile values (build timestamp, durations) appear only in `site/data/build_info.json`.
   `corpus_sha256` is the sha256 of the bytes of the single file `data/raw/snapshot-YYYY-MM-DD.json`, and equals the manifest's `snapshot_sha256` (not a hash of the `data/raw/` folder, whose raw pages may be git-ignored).
   `site/data/build_info.json` additionally holds the corpus hash, library versions and build timestamp.
4. **Data paths before the build:**
   * snapshot in `data/raw/snapshot-YYYY-MM-DD.json`;
   * manifest in `data/metadata/manifest.json`;
   * dedup log in `data/metadata/dedup_log.json`;
   * flow counts in `data/metadata/flow_counts.json`;
   * annotations in `data/annotations/{dev,benchmark}/`.
   The acquisition command is `python -m pipeline.acquisition`. The build command is `python -m pipeline.build`. There is no `data/snapshots/` directory and no `python -m acquire`.
5. **Architecture docs:** `docs/technical-recommendations.md` remains the architecture of record. `docs/architecture.md` (written in Step 6) is the implementation-level description and defers to it and to these ADRs (TV-019).

## Consequences
* The design is simpler and safe after redeploys, at the cost of a revalidation request (normally 304) per file on repeat visits. A hashed layout is a documented future optimisation.
* Schemas live in one place that tests and the front end can both read.
