---
name: dataset-acquisition-provenance
description: Acquire EDUINTEL's literature corpus from OpenAlex (primary) and ERIC (supplement) with a developer-run script, within documented rate limits and budgets, and produce a dated, versioned snapshot in data/raw/ with a manifest recording exact query strings, query ids, timestamps, page hashes, counts and per-source licences - with API keys stripped. Use when writing or running pipeline/acquisition, refreshing the snapshot, adding a source or query, writing data/metadata/manifest.json or the coverage report, or checking that a record can be traced to its source. Never fabricate or hand-insert records.
---

# Dataset Acquisition and Provenance

## Purpose

EDUINTEL's credibility rests on being able to say exactly which records it analysed, where each came from, when, and under which terms. The Netlify build never calls the APIs: a developer runs acquisition, and the dated snapshot committed to `data/raw/` is the reproducible artefact. Live API counts drift between calls, so the query alone is not reproducible; the snapshot plus its manifest is.

## When to use / when not to

Use it when:
- writing or running `pipeline/acquisition/openalex.py`, `pipeline/acquisition/eric.py` or the snapshot writer;
- refreshing or versioning the snapshot;
- adding a source (Crossref DOI validation, Semantic Scholar gap-filling) or changing a query;
- writing `data/metadata/manifest.json`, `queries.json` or `coverage_report.json`.

Do not use it for:
- the search-strategy design itself (terms, blocks, known-item recall). That is `academic-literature-search`;
- merging duplicates (`deduplication-record-linkage`) or deciding what may be displayed (`research-ethics-licensing`).

## Procedure

1. **Read the current docs before each pull.** OpenAlex pricing and limits changed during 2026. Documented budgets (help.openalex.org, read 2026-12-03): no key USD 0.10/day, free key USD 1/day; search calls USD 1 per 1,000; 10 req/s without a key, 30 req/s with one; `per_page` ≤ 100; cursor paging past page 1 needs a key. ERIC: `rows` ≤ 2000, no key, **no documented rate limit**, so throttle to about 1 request/s.
2. **Keys come from the environment only:** `OPENALEX_API_KEY` (and `S2_API_KEY` if used), from the shell or a git-ignored `.env`. Never hard-code, log or commit them. Strip `api_key` from every URL before it is written anywhere.
3. **Register queries** in `data/metadata/queries.json` with a `query_id` (`oa-core-v1`, `oa-broad-v1`, `eric-v1`), the exact URL template and a description. Bump the version on any term or filter change.
4. **Fetch serially** with exponential backoff on 429 and `Retry-After` honoured. Record the HTTP status of every page and the retry count.
5. **Keep raw pages** as `data/raw/<YYYY-MM-DD>/<source>/<query_id>/page-<k>.json.gz`. They may be gitignored for size or licensing reasons, but their sha256 always goes in the manifest.
6. **Normalise into the record schema** (`academic-datasets.md` §4.4): reconstruct OpenAlex abstracts from `abstract_inverted_index` and set `abstract_source = "openalex_inverted_index"`; unescape ERIC HTML entities; ERIC dates are year-only (`date_precision = "year"`, `publication_date = null`); map ERIC `abstractor` to `abstract_provenance`; keep `is_retracted`, `cited_by_count` "as of retrieved_at", `query_id` and `retrieved_at` on every record.
7. **Dedup and screen**, then write `data/raw/snapshot-<YYYY-MM-DD>.json` and the manifest `data/metadata/manifest.json`, valid against [manifest-schema.json](manifest-schema.json).
8. **Write the coverage report** `data/metadata/coverage_report.json` by source and year: `n_records`, `n_with_abstract` by `abstract_source`, `n_metadata_only`, `n_with_doi`, `n_with_ror_institution`, `n_peer_reviewed_flag_known`, `n_oa`, `n_fulltext_link` ("full text available at publisher/repository (not stored)").
9. **Commit** the snapshot, manifest, query log, dedup log and coverage report together, with a message naming the snapshot id. A refresh is a deliberate new version, never an in-place edit.

## EDUINTEL conventions

- **Always add `&include_pulled=true`** (verified 2026-12-03): without it OpenAlex hides retracted works, so they could not be counted and excluded. ADR-0003 fixes the corpus target (about 3,000 OpenAlex records, seeded per-year `sample`/`seed`, minimum 50 per year, no citation floor) and the ERIC supplement (about 1,000, seeded).

- OpenAlex precision query (`oa-core-v1`; 5,478 records with a `cited_by_count:>9` floor on 2026-12-03):
  `https://api.openalex.org/works?filter=title.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),primary_topic.id:T14414,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article|review&per-page=100&cursor=*&select=id,doi,title,abstract_inverted_index,publication_year,publication_date,publication_date_precision,language,type,primary_location,open_access,authorships,topics,primary_topic,keywords,study_designs,cited_by_count,is_retracted,updated_date`
- OpenAlex broad frame (`oa-broad-v1`; 66,476 on 2026-12-03): `title_and_abstract.search:(...)` with `primary_topic.subfield.id:3304`. Sample with `sample=N&seed=<int>` (max 10,000), stratified by `publication_year`; record the seed. A citation floor biases against 2025–2026 papers; state the choice.
- ERIC (`eric-v1`; 11,549 on 2026-12-03): `https://api.ies.ed.gov/eric/?search=("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring") AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]&format=json&rows=2000&start={0,2000,…}&fields=id,title,author,description,subject,publicationdateyear,publicationtype,peerreviewed,educationlevel,audience,source,sourceid,issn,language,url,e_fulltextauth,e_yearadded,publisher,abstractor,authorxlink,identifiersgeo,ieswwcreviewed`
- Snapshot ids: `YYYY-MM-DD-vN`. The site footer shows "Data snapshot YYYY-MM-DD · pipeline vX.Y.Z".
- Attribution text kept in the manifest and README: "Data from OpenAlex (openalex.org), CC0"; an ERIC acknowledgement; Semantic Scholar attribution if used.

## Quality checklist

- [ ] `grep -ri "api_key=" data/` and a secrets scan return nothing; the manifest records only `api_key_used: true/false`.
- [ ] Every record has `source`, `source_id`, `retrieved_at`, `query_id`; the build fails otherwise.
- [ ] Manifest validates against the schema; page hashes match stored pages.
- [ ] Reported totals and retrieved counts are recorded per query, with sampling seed and cap.
- [ ] Coverage report regenerated; counts reported as measured, not as targets.
- [ ] No record was typed in, edited or "fixed up" by hand. Corrections go through code with a logged reason.

## Common pitfalls

- Calling the APIs from `pipeline/build.py` or from Netlify.
- Treating a live `meta.count` as stable or reproducible.
- Losing provenance at merge time (keep `source_ids` and `query_ids`).
- Assuming OpenAlex's old `mailto` polite pool still matters; current docs do not mention it (unverified).
- Trusting OpenAlex `study_designs` or ERIC `publicationtype` as study design labels.
- Inventing placeholder records to reach the ADR-0003 target. Report the real count.

## Who holds this skill

- ★ Expert: **Curator** (`dataset-expert`).
- ○ Working: **Pipeline** (`pipeline-engineer`, consumes the snapshot in the build), **Ethics** (`research-ethics`, licences and attribution).

## Additional resources

- [manifest-schema.json](manifest-schema.json): JSON Schema (draft 2020-12) for `data/metadata/manifest.json`, including a pattern that rejects credential parameters in URLs.

## References

- `docs/academic-datasets.md` §2.1–2.2 (live counts, limits), §3, §4.2 (queries), §4.4 (record schema), §4.5 (provenance), §4.6 (coverage)
- `docs/technical-recommendations.md` §4.1, §4.5
- `docs/ethics-and-responsible-research.md` §2.3 (FAIR, provenance fields), §2.10 (reproducibility)
- `knowledge/dataset-expert/`, `knowledge/pipeline-engineer/`
- OpenAlex authentication and limits: https://help.openalex.org/api/authentication/ · work attributes: https://help.openalex.org/data/works/attributes/ (docs.openalex.org redirects to help.openalex.org)
- ERIC API spec: https://eric.ed.gov/api/eric-api.yaml · FAQ: https://eric.ed.gov/?faq
- FAIR principles: https://doi.org/10.1038/sdata.2016.18
