# Semantic Scholar and Crossref: terms, licences, etiquette, abstracts

Verified: 2026-12-03 (S2 licence and product pages read with curl; Crossref docs via Firecrawl; one S2 call and two Crossref calls)

## Semantic Scholar (S2)

### API License Agreement (last updated 17 May 2023)

- Grants a limited, non-exclusive, terminable licence to use the API. Use is "at will" and AI2 may throttle or suspend it, for example for excessive bandwidth use.
- **S2 data licensing:** use of S2 Data accessed through the API is "separately governed by the licenses that accompany such S2 Data, such as CC BY-NC or ODC-BY". S2 Data includes third-party content.
- **Attribution is required.** The licensee must attribute "Semantic Scholar" on its website or in published materials. Scientific publications must cite *The Semantic Scholar Open Data Platform*.

### Bulk datasets (release `2026-11-24`)

The READMEs of the `abstracts` and `papers` datasets state: "This collection is licensed under ODC-BY". Downloading them requires a key.

### Rate limits (product page)

- Unauthenticated requests share a pool of 1,000 requests/s across all users and "may also be further throttled".
- The introductory rate for an API key is **1 RPS on all endpoints**.

### Live check (2026-12-03)

```
GET https://api.semanticscholar.org/graph/v1/paper/DOI:10.1007/s10639-023-12245-y?fields=title,year,externalIds,isOpenAccess,openAccessPdf,abstract
```

- Returned HTTP 200 with `abstract: null`.
- `openAccessPdf.disclaimer` said the publisher had **elided** the `abstract` field. It pointed to Unpaywall or the DOI and noted the content is subject to the author's or copyright owner's licence.
- `year` was **2023**. ERIC lists the same paper (EJ1430124) under **2024**. Year disagreements of ±1 between sources are real and must be allowed for in deduplication.

## Crossref

### Reuse statement (REST API page)

- No sign-up is required.
- "almost none of the metadata is subject to copyright, and you may use it for any purpose."
- "Some abstracts contained in the metadata may be subject to copyright by publishers or authors."

### Access pools and limits (Access and authentication page, last updated 16 Oct 2025)

| Pool | How | DOI lookup (req/s, concurrency) | Filters/queries (req/s, concurrency) |
|---|---|---|---|
| Public | anonymous | 5, 1 | 1, 1 |
| Polite | `mailto=` parameter or `agent` header | 10, 3 | 3, 3 |
| Metadata Plus | paid key, `crossref-api-key: Bearer ...` | 150, none | 150, none |

- Exceeding the limits returns **429**: wait and retry at a lower rate.
- A manually blocked user gets **403**. Crossref "strongly recommend[s]" a `mailto` on all requests so it can make contact before blocking.

**Best practice from the same page:**

- cache responses and do not repeat identical requests;
- send `mailto` and a `User-Agent` that identifies the script;
- watch response times and back off if they increase.

### Live checks (2026-12-03)

- **DOI lookup with a placeholder `mailto`:** response headers `x-api-pool: polite-single`, `x-rate-limit-limit: 10`, `x-rate-limit-interval: 1s`, `x-concurrency-limit: 3`. No `abstract` field. Two `license` entries (`tdm` and `vor`) both pointed to the publisher's text-and-data-mining terms, not to a CC licence.
- **Query without `mailto`** (`query.bibliographic=intelligent tutoring`, filter `has-abstract:true,from-pub-date:2024-01-01`): headers `x-api-pool: public-array`, `x-rate-limit-limit: 1`, `x-concurrency-limit: 1`. `total-results` 53,716. The first abstract was markup (`<title>Abstract</title><p>…`) without the `jats:` prefix seen in earlier samples, so **abstract markup varies by depositor**.

### Abstract availability

The Initiative for Open Abstracts (I4OA) site:

- calls on publishers to submit abstracts to Crossref;
- states that abstracts are submitted for only about 7% of the publications Crossref records. The page gives no date for that figure.

I4OA's copyright view is in `../research-ethics/copyright-licensing-abstracts-vs-metadata.md`.

## How this applies to EDUINTEL

- **Semantic Scholar is optional and secondary:**
  - use it only to fill abstract gaps by DOI;
  - expect elided abstracts on closed papers;
  - add "Semantic Scholar" attribution and the Open Data Platform citation to `reports/dataset-report.md` if any S2 field is used;
  - keep S2 calls serial (1 RPS with a key) and handle 429.
- **Crossref is for DOI validation only** (dates, type, licence URLs, update and retraction relations):
  - use singleton lookups in the polite pool, at concurrency ≤ 3 and ≤ 10 req/s;
  - put the team contact address in `mailto` from an environment variable, never hard-coded;
  - strip JATS/HTML from any abstract and record `abstract_source = "crossref_jats"`.
- **A Crossref `license` URL is not permission to republish the abstract.** In our live check it pointed to TDM terms. Store it as metadata only.

## Sources

- Semantic Scholar API License Agreement: https://www.semanticscholar.org/product/api/license (Verified: 2026-12-03)
- Semantic Scholar API product page: https://www.semanticscholar.org/product/api (Verified: 2026-12-03)
- S2 datasets release (READMEs, ODC-BY): https://api.semanticscholar.org/datasets/v1/release/latest (Verified: 2026-12-03)
- Crossref REST API overview: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ (Verified: 2026-12-03)
- Crossref Access and authentication: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/ (Verified: 2026-12-03)
- I4OA: https://i4oa.org/ (Verified: 2026-12-03)
- Live APIs: https://api.semanticscholar.org/graph/v1/ and https://api.crossref.org/works (Verified: 2026-12-03)
