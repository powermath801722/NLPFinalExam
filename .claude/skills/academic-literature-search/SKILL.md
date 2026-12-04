---
name: academic-literature-search
description: Design, document and test reproducible scholarly search strategies for EDUINTEL - concept blocks with Boolean logic, OpenAlex filter syntax and ERIC search syntax, date/language/type limits, versioned query ids, known-item recall checks - and interpret scholarly metadata (OpenAlex topics, ERIC descriptors, peer-review flags, citation counts, retraction status). Use when writing or changing the OpenAlex/ERIC queries, adding a dimension query block, checking whether thin dimensions are under-retrieved, or explaining what a metadata field means.
---

# Academic Literature Search

## Purpose

The search strings shape the research map more than any NLP step: a dimension whose vocabulary the query misses will look like a gap. This skill makes the search explicit, versioned, testable and reportable (PRISMA-S style), so readers can see exactly what was searched and what that implies.

## When to use / when not to

Use it when:
- designing or revising `oa-core`, `oa-broad`, `eric` or per-dimension queries;
- running a known-item recall check;
- verifying a candidate gap with a targeted search;
- interpreting OpenAlex or ERIC metadata fields.

Do not use it for:
- running the production pull, paging, hashing and manifests (see `dataset-acquisition-provenance`);
- screening criteria after retrieval (see `prisma-flow-reporting`).

## Procedure

1. **Write the question and concept blocks.** Blocks are combined with AND; synonyms inside a block with OR.
   - AI block: "artificial intelligence" OR "machine learning" OR "intelligent tutoring system*" OR "generative AI" OR ChatGPT OR "large language model*" OR chatbot OR "learning analytics" OR "automated essay scoring" OR "adaptive learning".
   - Education block: education OR student* OR teacher* OR classroom OR school OR universit* OR "higher education" OR learner*. In OpenAlex the education restriction is the subfield filter (`primary_topic.subfield.id:3304`) or topic `T14414` "Artificial Intelligence in Education".
   - Optional dimension blocks (e.g. "academic integrity" OR plagiarism OR cheating) so thin dimensions are retrieved.
2. **Translate per source.** OpenAlex: `filter=title_and_abstract.search:(...)` or `title.search:(...)`, comma-separated filters (AND), `|` for OR inside a filter value (`type:article|review`). ERIC: `search=` with `AND`/`OR`, field searches like `subject:"Artificial Intelligence"`, `peerreviewed:T`, `publicationdateyear:[2015 TO 2026]`. ERIC's spec recommends `AND` between words for core-field phrase searching; prefer explicit field searches because quoted core-field phrases behaved differently in live tests.
3. **Fix limits:** 2015-01-01 to 2026-12-31, English, article and review, `has_abstract:true` (OpenAlex). Record that English-only is a known bias.
4. **Measure before committing.** Use `per-page=1&select=id` (OpenAlex) or `rows=0` style calls to record `meta.count` / `numFound`; use `group_by=publication_year` to see the year distribution. Live counts drift, so record the date and time.
5. **Known-item check.** Assemble 20–40 known relevant works (anchor reviews: Zawacki-Richter et al. 2019, Kulik & Fletcher 2016, VanLehn 2011, Ma et al. 2014, Kasneci et al. 2023, plus per-dimension items). Report recall = found / known. Investigate misses and adjust blocks; recall below about 0.8 for a dimension means its counts must carry a warning.
6. **Version and log.** Each query gets a `query_id` (`oa-core-v1`) in `data/metadata/queries.json` with the exact URL template, description, date and counts. Bump the version on any change.
7. **Report** the strings verbatim on the methodology page and in `reports/dataset-report.md`, with the sampling ceiling or citation floor if used (a `cited_by_count:>9` floor biases against recent papers).

## EDUINTEL conventions

Shared AI string `S` = `"artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"`.

- OpenAlex precision (`oa-core-v1`): `https://api.openalex.org/works?filter=title.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),primary_topic.id:T14414,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article|review` (5,478 with `cited_by_count:>9`, 2026-12-03).
- OpenAlex broad frame (`oa-broad-v1`): `https://api.openalex.org/works?filter=title_and_abstract.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),primary_topic.subfield.id:3304,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article|review` (66,476 on 2026-12-03).
- ERIC (`eric-v1`): `search=("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring") AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` (11,549); descriptor alternative `subject:"Artificial Intelligence" AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` (9,987).
- OpenAlex queries must include `&include_pulled=true`, or retracted works are silently hidden and cannot be counted (verified 2026-12-03; ADR-0003).
- Metadata meanings: OpenAlex `is_retracted` (removed before screening and counted, ADR-0003; listed separately); `cited_by_count` = attention as of retrieval, not validity; `study_designs` = observed, undocumented, weak signal; ERIC `subject` = Thesaurus descriptors; `peerreviewed` = ERIC's flag; `publicationtype` = document type, not study design; `abstractor` "As Provided" = publisher/author text.
- Never put an API key in a query string that is saved, logged or committed.

## Quality checklist

- [ ] Concept blocks written out; synonyms justified.
- [ ] Exact strings, endpoint, filters and run date recorded per query id.
- [ ] Counts recorded with timestamp; year distribution checked.
- [ ] Known-item recall reported overall and for thin dimensions.
- [ ] Biases of limits stated (English-only, citation floor, caps).
- [ ] Queries reproducible from `queries.json` alone.

## Common pitfalls

- Using Crossref `query.*` as if it were a Boolean filter (it is relevance ranking).
- Silent changes to a query without a version bump.
- A citation floor that removes almost all 2025–2026 work.
- Treating ERIC `publicationtype` or OpenAlex `study_designs` as study design.
- Under-retrieving privacy/equity/bias dimensions because their vocabulary differs ("proctoring" vs "surveillance").

## Who holds this skill

- ★ Expert: **Scholar** (`academic-research`).
- ○ Working: **Curator** (`dataset-expert`), **Method** (`methodology-expert`).

## References

- `docs/academic-datasets.md` §2.1 (live counts), §2.2 (syntax, limits), §4.2 (exact queries)
- `docs/research-methodology.md` §2.3 (search strategy), §2.12 (anchor reviews)
- `knowledge/academic-research/`, `knowledge/dataset-expert/`
- OpenAlex filter and search docs: https://help.openalex.org/ (docs.openalex.org redirects here)
- ERIC API spec: https://eric.ed.gov/api/eric-api.yaml
- PRISMA-S (reporting literature searches): https://doi.org/10.1186/s13643-020-01542-z
