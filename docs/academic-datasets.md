# Academic data sources for EDUINTEL

*Evaluation of bibliographic APIs for the AI-in-education literature corpus. Research and live measurements done 2026-12-03.*

> **Scope reminder.** EDUINTEL stores **abstracts and metadata only** and links out to full text. A public API does **not** make the full text underneath it free to reuse. In several cases it does not even make the abstracts free to reuse (see §2.3). Nothing in this document is legal advice.

---

## 1. Research question

Which openly accessible scholarly-metadata sources can give us a **reproducible, versioned snapshot of 2,500+ records** about AI in education (title, abstract, authors, institutions, venue, dates, identifiers, topics)? The snapshot is built by a developer-run Python script and processed at Netlify build time with NLTK and spaCy. Sub-questions:

1. What does each source cost, how is it accessed (keys, rate limits), and what does its licence allow us to redistribute in a public repo and static site?
2. How many relevant records does each source return, and what share of them have abstracts? Measured live, not estimated.
3. Which source should be primary? How do we search, deduplicate, record provenance and report coverage so the corpus can be reproduced?

---

## 2. Detailed findings

### 2.1 Live measurements (2026-12-03)

All counts below are the exact values returned by the APIs on 2026-12-03 (UTC ≈ 21:40–21:50). Raw sample responses (3 records each) are saved **outside the repo** in `/tmp/claude-0/s/026955201255/scratchpad/datasets/`:
`openalex_sample_raw.json`, `eric_sample_raw.json`, `semanticscholar_sample_raw.json`, `crossref_sample_raw.json`, `pubmed_esearch_count_via_firecrawl.json`.

#### OpenAlex (`https://api.openalex.org/works`, no API key used)

The search string used throughout is `S = "artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"`. The education restriction is the OpenAlex subfield **Education** (`subfields/3304`, field *Social Sciences*). The live topic lookup also found topic **T14414 "Artificial Intelligence in Education"** (subfield 3304, works_count 147,140).

| ID | Query (exact URL, URL-encoded) | `meta.count` |
|---|---|---|
| OA-1 | `https://api.openalex.org/works?filter=title_and_abstract.search:(%22artificial%20intelligence%22%20OR%20ChatGPT%20OR%20%22generative%20AI%22%20OR%20%22intelligent%20tutoring%22),primary_topic.subfield.id:3304,has_abstract:true,from_publication_date:2015-01-01&per-page=1&select=id` | **114,795** |
| OA-2 | `…title_and_abstract.search:(S),primary_topic.subfield.id:3304,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article\|review` | **66,476** |
| OA-2b | same as OA-2 **without** `has_abstract:true` | 70,496 |
| OA-2c | OA-2 + `has_doi:true` | 57,692 |
| OA-2d | OA-2 + `is_oa:true` | 58,776 |
| OA-2e | OA-2 with `type:review` only | 2,616 |
| OA-2f | OA-2 + `primary_topic.id:T14414` | 43,759 |
| OA-3 | `…title_and_abstract.search:(S),topics.id:T14414,has_abstract:true,from_publication_date:2015-01-01,language:en,type:article\|review` | 70,504 |
| OA-4 | `…title.search:(S),primary_topic.subfield.id:3304,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article\|review` | 36,086 |
| OA-5 | `https://api.openalex.org/works?filter=title.search:(%22artificial%20intelligence%22%20OR%20ChatGPT%20OR%20%22generative%20AI%22%20OR%20%22intelligent%20tutoring%22),primary_topic.id:T14414,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article\|review,cited_by_count:%3E9` | **5,478** |

Distribution of OA-2 by year (`group_by=publication_year`): 2015: 36 · 2016: 37 · 2017: 64 · 2018: 137 · 2019: 246 · 2020: 555 · 2021: 650 · 2022: 1,039 · 2023: 3,313 · 2024: 9,277 · 2025: 19,728 · 2026: 31,394. **The corpus is heavily concentrated after ChatGPT's release.** Any "trend" chart must account for this, and for the fact that 2026 is not yet over.

Two quirks were observed:

- **Counts drift slightly between calls.** OA-2 plus `is_retracted:false` returned 66,481, which is more than OA-2 itself (66,476). Record `meta.count` at retrieval time and do not expect exact reproducibility from the live API.
- **The rate-limit headers did not match the documented keyless budget.** No key was sent, yet the headers reported `x-ratelimit-limit: 5000000`, `x-ratelimit-limit-usd: 500` and `x-ratelimit-credits-used: 10` per search call. The `/rate-limit` endpoint answered `"Authentication required"`. This is probably an artefact of this session's network egress. **Do not plan around it; use the documented budgets in §2.2.**

**Abstract-coverage sample (unbiased).** OA-2b (no `has_abstract` filter) with `sample=200&seed=42&per-page=100&page=1..2` returned 200 unique works:

| Property in random sample of 200 | Count | % |
|---|---|---|
| `abstract_inverted_index` non-null | **186** | **93.0%** |
| `doi` present | 179 | 89.5% |
| `open_access.is_oa` true | 171 | 85.5% |
| `primary_location.license` non-null | 126 | 63.0% |
| ≥1 authorship institution with a ROR ID | 149 | 74.5% |
| `has_fulltext` true | 140 | 70.0% |
| `publication_date_precision == "day"` | 175 | 87.5% |
| `study_designs` non-empty | 62 | 31.0% |
| type article / review | 192 / 8 | — |
| publication year 2026 / 2025 / 2024 | 101 / 53 / 29 | — |

The top-cited 200 of OA-2b (`sort=cited_by_count:desc`) gave 184/200 (92.0%) with abstracts and 196/200 with a DOI.

#### ERIC (`https://api.ies.ed.gov/eric/`, no key)

| ID | `search=` value (exact) | `numFound` |
|---|---|---|
| ER-1 | `artificial intelligence` (unquoted) | 42,490 |
| ER-2 | `artificial intelligence AND peerreviewed:T` | 28,909 |
| ER-3 | `"artificial intelligence"` | 13,695 |
| ER-4 | `"artificial intelligence" AND peerreviewed:T` | **11,533** |
| ER-5 | `artificial AND intelligence AND peerreviewed:T` (phrase syntax recommended by the API spec) | 11,557 |
| ER-6 | `ChatGPT` | 1,952 |
| ER-7 | `ChatGPT AND peerreviewed:T` | **1,870** |
| ER-8 | `("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring") AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` | **11,549** |
| ER-8b | ER-8 without `peerreviewed:T` | 12,797 |
| ER-8c | ER-8 `AND publicationtype:"Journal Articles"` | 10,235 |
| ER-8d | ER-8 `AND language:English` | 11,469 |
| ER-9 | `subject:"Artificial Intelligence" AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` (thesaurus descriptor) | 9,987 |
| ER-10 | `subject:"Intelligent Tutoring Systems" AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` | 1,390 |
| ER-11 | `ieswwcreviewed:Y` (What Works Clearinghouse "meets standards", whole ERIC) | 774 |

The full URL for ER-8 with an explicit field list was:
`https://api.ies.ed.gov/eric/?search=(%22artificial%20intelligence%22%20OR%20ChatGPT%20OR%20%22generative%20AI%22%20OR%20%22intelligent%20tutoring%22)%20AND%20peerreviewed:T%20AND%20publicationdateyear:%5B2015%20TO%202026%5D&format=json&rows=200&start=0&fields=id,title,author,description,subject,publicationdateyear,publicationtype,peerreviewed,educationlevel,audience,source,sourceid,isbn,issn,language,url,e_fulltextauth,e_yearadded,publisher,sponsor,institution,ies_funded,identifiersgeo,doi,abstractor,authorxlink`

**Fields actually returned (live).**

- Default response, no `fields=`: `id, title, author, description, subject, publicationtype, publicationdateyear, language, publisher, peerreviewed`.
- With the explicit list above, the 200 records contained these fields (number of records with the field in brackets): `id, title, author, description, subject, e_fulltextauth, source, publicationtype, publicationdateyear, language, abstractor, peerreviewed, e_yearadded` (200 each), `authorxlink` (199), `sourceid` (196), `publisher` (196), `url` (149), `issn` (139), `educationlevel` (136), `identifiersgeo` (64), `sponsor` (8), `audience` (4), `isbn` (2), `institution` (2).
- **There is no `doi` field.** DOIs appear only inside `url` (e.g. `http://dx.doi.org/10.1177/...`), in 145/200 records (72.5%).
- The **descriptor field is called `subject`**, not "descriptors".

| Property in ERIC sample (first 200 of ER-8, API default order) | Count | % |
|---|---|---|
| `description` (abstract) non-empty | **200** | **100%** |
| `abstractor` = "As Provided" (publisher/author-supplied) / "ERIC" | 197 / 3 | 98.5% / 1.5% |
| `educationlevel` present | 136 | 68.0% |
| DOI recoverable from `url` | 145 | 72.5% |
| `e_fulltextauth` = 1 (full text hosted by ERIC) | 50 | 25.0% |
| EJ (journal) / ED (non-journal) | 192 / 8 | — |

Top `publicationtype` values: Journal Articles 193, Reports - Research 138, Information Analyses 24, Reports - Descriptive 24, Reports - Evaluative 22, Tests/Questionnaires 19. Top `educationlevel` values: Postsecondary Education 117, Higher Education 115, Secondary Education 14, Elementary Education 11.

Titles contain HTML entities (e.g. `Teachers&apos; Attitudes`), so they must be unescaped.

#### Semantic Scholar (`https://api.semanticscholar.org/graph/v1/paper/search/bulk`, no key)

URL: `https://api.semanticscholar.org/graph/v1/paper/search/bulk?query=(%22artificial%20intelligence%22%20%7C%20ChatGPT%20%7C%20%22generative%20AI%22%20%7C%20%22intelligent%20tutoring%22)%20%2B%20(education%20%7C%20students%20%7C%20learning)&year=2015-2026&fieldsOfStudy=Education&fields=paperId,externalIds,title,abstract,year,publicationDate,venue,publicationTypes,openAccessPdf,isOpenAccess,citationCount,authors,s2FieldsOfStudy`

- The first attempt returned **HTTP 429** ("Too Many Requests … apply for a key"). An immediate retry returned 200.
- `total` = **94,636**. That figure is not comparable with OpenAlex: it uses a broader `learning` term and the model-assigned Education field of study.
- The first 200 records (bulk results are ordered by paperId, so effectively arbitrary): **abstract 173/200 (86.5%)**, DOI 198/200 (99%), non-empty `openAccessPdf.url` 138/200 (69%).
- Closed records carry a `disclaimer` that points to the publisher and Unpaywall and states that the content "is subject to the license by the author or copyright owner".

#### Crossref (`https://api.crossref.org/works`)

| ID | URL | `total-results` |
|---|---|---|
| CR-1 | `https://api.crossref.org/works?query.bibliographic=artificial+intelligence+education&filter=from-pub-date:2015-01-01,until-pub-date:2026-12-31,type:journal-article&rows=0` | 2,141,144 |
| CR-2 | CR-1 + `has-abstract:true` | 1,231,503 |

Crossref `query.*` is relevance ranking over any matching term, **not a boolean filter**. These totals therefore mean little as corpus sizes.

In the top 200 relevance-ranked items of CR-1 (`rows=100`, `offset=0,100`, `select=DOI,title,abstract,license,author,published,container-title,type`):

- **abstract 6/200 (3.0%)**
- `license` 183/200 (91.5%)
- ≥1 ORCID 130/200 (65%)
- ≥1 affiliation 8/200 (4%)

Abstracts, where present, are JATS XML (`<jats:p>…`). `select=language` is rejected on this route (validation error).

#### PubMed (E-utilities)

`eutils.ncbi.nlm.nih.gov` is **blocked by this session's egress proxy**, so the count was obtained through a Firecrawl scrape of the same URL:
`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=("artificial intelligence"[tiab] OR ChatGPT[tiab] OR "generative AI"[tiab] OR "intelligent tutoring"[tiab]) AND (education[tiab] OR students[tiab] OR "Education"[mh]) AND 2015:2026[dp] AND english[la]&retmode=json&retmax=0`
→ `count` **15,627**.

This set is dominated by medical and health-professions education. No abstract-coverage sample was taken.

#### arXiv, CORE, DOAJ, Europe PMC

`export.arxiv.org`, `arxiv.org`, `api.core.ac.uk`, `doaj.org` and `www.ebi.ac.uk` were all **refused by the session proxy** (HTTP 403 at CONNECT). No live counts are available. The terms below come from the documentation pages only (§2.3).

### 2.2 Access, authentication and rate limits (from docs read 2026-12-03)

**OpenAlex.** Source: help.openalex.org Authentication page (last updated 29 Nov 2026), Example costs (15 Nov 2026) and Pricing (29 Nov 2026).

- **Usage-based budget model.** Requests are priced in USD credits:
  - single-entity GET: free
  - list + filter: $0.10 per 1,000 calls
  - search (`search=` or any `.search` filter): $1 per 1,000 calls
  - group-by on a search: $1 per 1,000 calls
  - content (PDF) download: $10 per 1,000 calls
- **Daily budgets.** No key: **$0.10/day**. Free key: **$1/day**, which is "10×". Budgets reset at midnight UTC. A new free account spends its first $1 at no more than $0.10 per 5 minutes. Accounts created before 3 Nov 2026 are exempt.
- **Per-second limits.** No key: 10 req/s per IP. Free key: 30 req/s. Searches with more than 5 boolean operators: 1/s without a key, 2/s with a free key. The docs note that the limit was 100 req/s for everyone until 27 Jun 2026.
- **Paging.** `per_page` max 100. Basic paging stops at 10,000 results. `sample` max 10,000. Cursor paging past the first page **requires a key**.
- **Sending the key.** `api_key=` query parameter or `Authorization: Bearer`. The docs say to keep it in an `OPENALEX_API_KEY` env var or a git-ignored `.env`.
- **The old "polite pool" `mailto` parameter is not mentioned anywhere in the current authentication docs.** The key model replaces it. Whether `mailto` still has any effect is **unverified**.
- **Cost of our pull.** OA-2 is 66,476 records, or about 665 search calls at $0.001, about **$0.67**. That exceeds the keyless $0.10/day but fits the free-key $1/day. OA-5 (5,478 records) is about 55 calls, roughly $0.055, which fits even without a key.

**ERIC.** Source: `https://eric.ed.gov/api/eric-api.yaml`, the OpenAPI spec behind `eric.ed.gov/?api`.

- One GET endpoint, `https://api.ies.ed.gov/eric/`, with parameters `search`, `format` (xml default, json, csv), `start`, `rows` (default 20, **max 2000**) and `fields`.
- No key and no registration ("There is no membership, registration, or subscription required" – ERIC FAQ).
- **No rate limit is documented** in the spec or FAQ pages read. Treat it as unknown and throttle politely (for example, 1 request/s).
- **Phrase search caveat.** The spec says: "To search on a phrase … across core fields, use the AND operator", e.g. `Blended AND Learning`. Field searches accept quotes, e.g. `title:"Blended Learning"`. Quoted phrases in core-field searches did behave differently from unquoted terms (ER-1 vs ER-3), and ER-4 ≈ ER-5. **Prefer explicit field searches.**

**Semantic Scholar.** Source: semanticscholar.org/product/api and the Graph API swagger.

- Unauthenticated access is "rate-limited to 1000 requests per second shared among all unauthenticated users", may be throttled further, and **did throttle us (429)**.
- The introductory rate for an API key is **1 RPS on all endpoints**.
- `/paper/search` returns at most 1,000 relevance-ranked results and limit ≤ 100. `/paper/search/bulk` returns up to 1,000 per call through a `token` and up to 10,000,000 papers in total.
- Full dataset downloads (S2AG) require an API key. The latest release on the check date was `2026-11-24`.

**Crossref.** Source: crossref.org "Access and authentication" and "Tips"; the live headers matched the docs.

| Pool | How to get it | Limits |
|---|---|---|
| **Public** | anonymous | DOI lookup 5/s, concurrency 1; filters/queries **1/s**, concurrency 1 |
| **Polite** | `mailto=` or agent header | DOI lookup 10/s, concurrency 3; filters/queries **3/s**, concurrency 3 |
| **Metadata Plus** | paid | 150/s |

`rows` max 1,000; use `cursor=*` for deep paging. Live headers: `x-api-pool: public-array`, `x-rate-limit-limit: 1` for an anonymous query; `polite-array`, `3` with `mailto`.

**PubMed / E-utilities.** Source: NCBI Bookshelf NBK25497.

- Without an API key, more than **3 requests/s** per IP returns an error. With a key the default limit is **10/s**.
- Registering `tool` and `email` is encouraged. Unregistered heavy users may be blocked.

**arXiv.** Source: the arXiv API Terms of Use. Legacy API and OAI-PMH: "no more than one request every three seconds", one connection at a time.

**CORE v3.** Source: search excerpt of api.core.ac.uk/docs/v3; page not fully read.

- "Access to the CORE API is free and requires no authentication."
- Registered personal users get 1,000 tokens/day (max 25/min). Registered academic users get 5,000/day (max 10/min).

### 2.3 Licensing and permitted reuse

| Source | What the terms say (quoted or paraphrased from the page read) | Verdict for EDUINTEL |
|---|---|---|
| **OpenAlex** | "Every record is released under a CC0 public-domain license … You may store it, index it, display it … and redistribute it, commercially or not." The Terms of Service govern the service, not reuse of the data. Abstracts: "`abstract_inverted_index` … The abstract as an inverted index … **OpenAlex does not ship plaintext abstracts for legal reasons**; reconstruct the abstract from the index." | **Metadata is CC0 (verified).** The abstract text originates with publishers and authors. OpenAlex itself declines to serve it as plain text "for legal reasons", so treat **reconstructed abstracts as third-party text** whose copyright CC0 cannot clear. Attribution "Data from OpenAlex (openalex.org), CC0" is suggested but not required. |
| **ERIC (IES)** | FAQ: ERIC is "offered free for public use"; "IES also makes the ERIC metadata available to the public"; the API serves "ERIC's freely available metadata". Copyright Policy: "authors or publishers retain copyright to these works … ERIC does not retain copyright to the works indexed … cannot grant permission". US-government-authored works "reside in the public domain"; contractor works "are not necessarily". Field `abstractor`: "As Provided" means supplied by the publisher or author; "ERIC" means written by ERIC staff. | **No explicit open licence for the metadata was found**; reuse appears intended ("freely available", third parties redistribute it) but is **unverified as a formal licence**. **98.5% of sampled abstracts were "As Provided"**, i.e. publisher/author text: treat them as copyrighted third-party text. ERIC-written abstracts (1.5%) may be US-government work; that is unverified. |
| **Semantic Scholar** | API License Agreement (last updated 17 May 2023): a "limited, non-exclusive, non-transferable … terminable license to use the API … to access and display" S2 Data. S2 Data is "separately governed by the licenses that accompany such S2 Data, such as CC BY-NC or ODC-BY". Third-party content "may be subject to separate license terms". **Attribution to "Semantic Scholar" is required**, and scientific publications must cite *The Semantic Scholar Open Data Platform*. The swagger says the `abstract` field "may be missing even if we display an abstract on the website" "due to legal reasons". Datasets `abstracts`, `papers` and `s2orc` READMEs: "licensed under ODC-BY". | API-derived data can be used under the agreement with attribution, but **a redistributable licence for API abstracts is not clearly stated**. The licence varies (CC BY-NC or ODC-BY). The **bulk `abstracts` dataset is ODC-BY** (attribution required) but needs a key and is about 100M records. **Use as a supplementary gap-filler only, with attribution.** |
| **Crossref** | "almost none of the metadata is subject to copyright, and you may use it for any purpose. **Some abstracts contained in the metadata may be subject to copyright by publishers or authors.**" | Bibliographic "facts" can be reused freely. Abstracts are publisher-deposited and possibly copyrighted. Coverage in our sample was very low (3%). |
| **PubMed** | NBK25497: "abstracts in PubMed may incorporate material that may be protected by U.S. and foreign copyright laws … reproduction … beyond fair use requires the written permission of the copyright owners". NCBI's Disclaimer and Copyright notice "must be evident to users of your product". | Metadata is fine. Abstracts are possibly copyrighted. Display the NCBI notice if used. |
| **arXiv** | "You are free to use descriptive metadata … under … CC0 1.0". The footnote defines descriptive metadata as including "title, **abstract**, authors". E-prints themselves are copyrighted; "Store and serve arXiv e-prints … from your servers" is prohibited without permission. | **Abstracts are CC0**, the most permissive of any source here. PDFs: link only. |
| **DOAJ** | Terms: journal- and article-level metadata "is available with a CC0 waiver". | CC0 metadata (from a search excerpt of doaj.org/terms; the page was not fully read). |
| **CORE** | Not verified. | Do not use without reading its terms. |

**Bottom line.** Metadata from OpenAlex, Crossref, arXiv and DOAJ is in the public domain, CC0 or "any purpose". **Abstract text is the legally weakest part of the corpus everywhere except arXiv**, and full text should never be stored. See §4.6 for how to handle it.

### 2.4 Comparison table

| Criterion | OpenAlex | ERIC (IES API) | Semantic Scholar | Crossref | PubMed | arXiv / DOAJ / CORE |
|---|---|---|---|---|---|---|
| Cost | Free data; usage budget $0.10/day no key, $1/day free key | Free | Free; key on request | Free (Plus is paid) | Free | Free |
| Auth | Optional free key; required for cursor paging | None | Optional key; required for dataset downloads | None; `mailto` gives the polite pool | Optional key | None; CORE registration tiers |
| Rate limit (documented) | 10/s no key, 30/s key, plus $ budget | **Not documented** | 1 RPS with key; shared unauthenticated pool (got 429) | 1/s public, 3/s polite for queries | 3/s, 10/s with key | arXiv 1 per 3 s |
| Live AI-in-education count | 66,476 (OA-2) / 5,478 (OA-5) | 11,549 (ER-8) | 94,636 (broader query) | n/a (relevance only) | 15,627 | not measured (blocked) |
| Abstract coverage (sample of 200) | **93.0%** (random) | **100%** | **86.5%** | **3.0%** (top-relevance) | not measured | — |
| Abstract format | Inverted index → reconstruct | Plain text, HTML entities | Plain text | JATS XML | XML/text | Plain text |
| Full text | `has_fulltext` 70%; cached PDFs are a paid content API | 25% hosted PDFs (`e_fulltextauth=1`) | OA PDF links 69%; S2ORC (ODC-BY) | Links only | PMC subset | arXiv PDFs (link only) |
| DOI coverage | 89.5% | 72.5% (parsed from `url`) | 99% | 100% by definition | partial (not measured) | partial |
| Publication date | Full date, 87.5% day precision | **Year only** (`publicationdateyear`) | year + `publicationDate` | date parts | date | date |
| Authors / institutions | ORCID, institutions with **ROR** (74.5%), country codes, raw affiliation strings | Author names; ORCID links (`authorxlink`); rarely `institution` | Author IDs and names | ORCID 65%, affiliations 4% | Affiliations | Varies |
| Topics / classification | topics / subfields / fields, concepts (legacy), keywords, MeSH, SDGs | **ERIC Thesaurus descriptors (`subject`)**, `educationlevel`, `audience`, `identifiersgeo` | `s2FieldsOfStudy` (model) | Subjects (sparse) | **MeSH** | arXiv categories |
| Methodology / study design | `study_designs` field (observed; 31% non-empty; values like Observational Study, Systematic Review, Clinical Trial; **validity not documented in pages read**) | `publicationtype` (e.g. "Reports - Research", "Information Analyses"), `peerreviewed`, **`ieswwcreviewed`** (WWC rating) | `publicationTypes` (e.g. Review, Conference) | `type` only | Publication types and MeSH | none |
| Peer-review flag | no | **yes** (`peerreviewed`) | no | no | no | no |
| Metadata licence | **CC0** | No explicit licence found; "freely available" | Agreement + CC BY-NC / ODC-BY | "any purpose" (except some abstracts) | NLM terms | arXiv CC0, DOAJ CC0 |
| Reproducibility | Quarterly CC0 snapshot on S3 (`--no-sign-request`); API counts drift | Live only (no versioning found) | Dated dataset releases (key) | Annual public data file | Annual baseline (not verified here) | OAI-PMH |
| Domain fit for education | Broad, multidisciplinary | **Education-specific, curated** | Broad | Broad | Health/medical-ed bias | CS-heavy (arXiv) |

---

## 3. Technical implications

1. **OpenAlex abstracts need reconstruction.** Sort the `(word, position)` pairs from `abstract_inverted_index` and join the words with spaces. The result loses the original punctuation spacing, case nuances and paragraph breaks, which can affect spaCy sentence segmentation. Record `abstract_source = "openalex_inverted_index"` so analyses can stratify on it.
2. **ERIC dates are year-only.** Monthly or quarterly trend analysis needs OpenAlex or Crossref dates. For ERIC-only records, set `publication_date = null` and `date_precision = "year"`.
3. **ERIC text needs HTML-entity unescaping** (`&apos;`, `&quot;`) before tokenising. Crossref abstracts need **JATS tag stripping**.
4. **The volume is far above 2,500.** The broad OpenAlex query returns about 66k records with abstracts, mostly from 2024–2026. A static Netlify build running spaCy over 66k abstracts could hit build-time limits; this was not measured, so test the time budget. Either use a precision-oriented query (OA-5: 5,478) or apply **documented, seeded, year-stratified sampling** and state the sampling frame.
5. **Live counts are not stable.** OA-2 differed by a handful of records between calls. The committed snapshot, not the query, is the reproducible artefact. Re-running the script later produces a new snapshot version.
6. **Keys must never be committed.** Read `OPENALEX_API_KEY` / `S2_API_KEY` / `NCBI_API_KEY` from the environment, and **strip `api_key` from URLs before writing them to provenance**.
7. **Rate-limit handling.** Use exponential backoff on 429 and honour `Retry-After` (OpenAlex documents it). Run serially: Crossref's public pool allows concurrency 1, and Semantic Scholar unauthenticated returned 429 on the first call.
8. **Methodology tags are heterogeneous.** ERIC `publicationtype` describes document format and content type, not study design. OpenAlex `study_designs` is undocumented in the pages read and uses labels that look biomedical (e.g. "Clinical Trial" on education papers). **Treat both as weak signals.** Present any EDUINTEL "evidence type" classifier as an NLP inference, not ground truth.

---

## 4. Implementation recommendations

### 4.1 Source roles

- **Primary: OpenAlex.** It has CC0 metadata, the best combination of abstract coverage (93%), DOIs (89.5%), full dates, ROR-linked institutions and countries, a hierarchical topic taxonomy, and a downloadable CC0 snapshot for reproducibility.
- **Supplementary 1: ERIC.** It is education-specific and curated, and is the only source with a **peer-review flag, ERIC Thesaurus descriptors, education level and WWC ratings**. Abstract coverage was 100%. Use it to add education-specific records OpenAlex misses and to **enrich** OpenAlex records matched by DOI or title (descriptors, `educationlevel`, `peerreviewed`, `publicationtype`).
- **Supplementary 2 (optional): Crossref**, for DOI-based metadata validation only (dates, type, licence URLs, retraction/update relations). Not for discovery or abstracts.
- **Optional: Semantic Scholar** to fill abstract gaps by DOI, with "Semantic Scholar" attribution and per-record licence notes. **Optional: arXiv** for CC0 abstracts of CS-side AIED preprints, but only if the host becomes reachable. **Not recommended: PubMed** (medical-education skew; at most a sensitivity check).

### 4.2 Reproducible search strategy (exact queries)

Common parameters:

- **Date range:** 2015-01-01 to 2026-12-31
- **Language:** English
- **Types:** article and review
- **Snapshot frozen at:** retrieval date

**Q-OA-core (precision, ≈5.5k).** This is the recommended main pull.

```
https://api.openalex.org/works?filter=title.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),primary_topic.id:T14414,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article|review&per-page=100&cursor=*&select=id,doi,title,abstract_inverted_index,publication_year,publication_date,publication_date_precision,language,type,primary_location,open_access,authorships,topics,primary_topic,keywords,study_designs,cited_by_count,is_retracted,updated_date
```

The live count on 2026-12-03 was 5,478 with `cited_by_count:>9` added (OA-5). Without the citation floor it is higher (not measured). Pick one variant and record it. A citation floor biases the corpus against 2025–2026 papers; prefer no floor plus year-stratified sampling if recency matters.

**Q-OA-broad (recall, 66,476).** Used for counts, trends and the sampling frame:

```
https://api.openalex.org/works?filter=title_and_abstract.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),primary_topic.subfield.id:3304,has_abstract:true,from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,type:article|review
```

If sampling is needed, use `sample=N&seed=<int>` (max 10,000), stratified per `publication_year`, and record the seed.

**Q-ERIC:**

```
https://api.ies.ed.gov/eric/?search=("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring") AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]&format=json&rows=2000&start={0,2000,…}&fields=id,title,author,description,subject,publicationdateyear,publicationtype,peerreviewed,educationlevel,audience,source,sourceid,issn,language,url,e_fulltextauth,e_yearadded,publisher,abstractor,authorxlink,identifiersgeo,ieswwcreviewed
```

The live count was 11,549, about 6 requests. A descriptor-based alternative with higher precision is `subject:"Artificial Intelligence" AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]` (9,987). Post-filter `language` to include English.

**Q-CR-enrich (DOI lookups only):**

```
https://api.crossref.org/works/{doi}?mailto=<team address from env>
```

These are polite-pool singletons at 10/s. Run them serially or at concurrency ≤ 3.

**Query versioning.** Store every query in `data/queries.json` with a `query_id` (e.g. `oa-core-v1`, `eric-v1`), the exact URL template, and a human-readable description. Bump the version whenever a term or filter changes.

### 4.3 Deduplication (in order)

1. **DOI normalisation.** Lower-case the DOI and strip `https://doi.org/`, `http://dx.doi.org/` and the `doi:` prefix. Trim whitespace and trailing punctuation. For ERIC, take the DOI from `url` only when it contains `doi.org/10.`. Exact match on the normalised DOI merges records.
2. **Title + year fuzzy match** for records without a DOI match:
   - Normalise the title: HTML-unescape, Unicode NFKC, casefold, strip punctuation and collapse whitespace, drop a leading "the/a/an".
   - Candidate pairs must have |year difference| ≤ 1, because preprint and online-first dates vary.
   - (Binding thresholds: ADR-0003.) Match when the similarity (e.g. `difflib.SequenceMatcher` ratio × 100) is ≥ 95. Pairs between 90 and 95 go to a manual-review list where the first-author surname must also match. These thresholds are recommendations and should be validated on a hand-labelled sample.
3. **Merge policy.**
   - Keep one canonical record (OpenAlex if present). Store all `source_ids`.
   - Take ERIC-only fields: `peerreviewed`, `subject` descriptors, `educationlevel`, `publicationtype`, `ieswwcreviewed`.
   - Abstract preference: arXiv (CC0) > ERIC plain text > OpenAlex reconstructed > Semantic Scholar. This preference is debatable. Always record which source supplied the abstract.
   - Log every merge decision to `dedup_log.json`.

### 4.4 Proposed snapshot record schema (JSON Schema, draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://eduintel.example/schema/record-v1.json",
  "title": "EDUINTEL literature record v1",
  "type": "object",
  "required": ["id", "source", "source_id", "title", "year", "retrieved_at", "query_id", "coverage_level"],
  "properties": {
    "id":            {"type": "string", "description": "Stable EDUINTEL id, e.g. 'edu:' + sha1(normalised DOI or source:source_id)"},
    "source":        {"enum": ["openalex", "eric", "semanticscholar", "crossref", "arxiv", "pubmed"]},
    "source_id":     {"type": "string", "description": "e.g. W4417477841, EJ1457281"},
    "source_ids":    {"type": "object", "additionalProperties": {"type": "string"}, "description": "All ids after dedup merge"},
    "doi":           {"type": ["string", "null"], "pattern": "^10\\..+/.+$", "description": "normalised, lower-case, no URL prefix"},
    "title":         {"type": "string"},
    "abstract":      {"type": ["string", "null"]},
    "abstract_source": {"enum": ["openalex_inverted_index", "eric_description", "semanticscholar", "crossref_jats", "arxiv", "pubmed", null]},
    "abstract_provenance": {"enum": ["publisher_or_author", "eric_staff", "unknown", null], "description": "ERIC 'abstractor' maps here"},
    "year":          {"type": "integer", "minimum": 1900},
    "publication_date": {"type": ["string", "null"], "format": "date"},
    "date_precision": {"enum": ["day", "month", "year"]},
    "venue":         {"type": ["string", "null"]},
    "issn":          {"type": "array", "items": {"type": "string"}},
    "type":          {"type": "string", "description": "source type, e.g. article/review (OpenAlex) or ERIC publicationtype list joined"},
    "publication_types": {"type": "array", "items": {"type": "string"}, "description": "ERIC publicationtype / S2 publicationTypes verbatim"},
    "peer_reviewed": {"type": ["boolean", "null"], "description": "ERIC peerreviewed only; null when unknown"},
    "education_level": {"type": "array", "items": {"type": "string"}},
    "descriptors":   {"type": "array", "items": {"type": "string"}, "description": "ERIC Thesaurus 'subject'"},
    "study_designs_source": {"type": "array", "items": {"type": "string"}, "description": "OpenAlex study_designs display names, unvalidated"},
    "language":      {"type": ["string", "null"]},
    "authors": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "orcid": {"type": ["string", "null"]},
        "position": {"type": ["string", "null"]},
        "institution_ids": {"type": "array", "items": {"type": "string"}}}}},
    "institutions": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "ror": {"type": ["string", "null"]},
        "name": {"type": "string"}, "country_code": {"type": ["string", "null"]},
        "type": {"type": ["string", "null"]}}}},
    "countries":     {"type": "array", "items": {"type": "string", "pattern": "^[A-Z]{2}$"}},
    "topics":        {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "name": {"type": "string"}, "score": {"type": ["number", "null"]},
        "scheme": {"enum": ["openalex_topic", "openalex_concept", "openalex_keyword", "eric_descriptor", "s2_fos", "mesh"]}}}},
    "open_access":   {"type": "object", "properties": {
        "is_oa": {"type": ["boolean", "null"]}, "oa_status": {"type": ["string", "null"]},
        "oa_url": {"type": ["string", "null"]}}},
    "license":       {"type": ["string", "null"], "description": "licence of the publication version (e.g. cc-by) as reported by source; NOT a licence for our copy of the abstract"},
    "cited_by_count": {"type": ["integer", "null"], "description": "as of retrieved_at; source-specific"},
    "is_retracted":  {"type": ["boolean", "null"]},
    "url":           {"type": ["string", "null"], "description": "landing page for link-out (DOI URL preferred)"},
    "fulltext_url":  {"type": ["string", "null"], "description": "link-out only; never stored"},
    "coverage_level": {"enum": ["abstract", "metadata_only"], "description": "what EDUINTEL actually holds; full text is never stored"},
    "fulltext_available_elsewhere": {"type": ["boolean", "null"]},
    "retrieved_at":  {"type": "string", "format": "date-time"},
    "source_updated_date": {"type": ["string", "null"], "description": "OpenAlex updated_date / ERIC e_datemodified"},
    "query_id":      {"type": "string"},
    "query_ids":     {"type": "array", "items": {"type": "string"}}
  }
}
```

### 4.5 Provenance

> **Superseded in part by ADR-0001 (2026-12-04):** the snapshot is `data/raw/snapshot-YYYY-MM-DD.json` and the manifest is `data/metadata/manifest.json`. The directory layout below is kept as the original research proposal.

Each snapshot is written to `data/snapshots/<YYYY-MM-DD>-v<n>/` and contains:

- `records.json`: the deduplicated, schema-valid records.
- `raw/<source>/<query_id>/page-<k>.json.gz`: raw pages. These are optional and should be **gitignored** if size or abstract licensing is a concern; keep at least their hashes.
- `manifest.json`, with one entry per query: `query_id`, exact request URL template (**`api_key` removed**), parameters, `retrieved_at` (UTC), the reported total (`meta.count` / `numFound` / `total`), records retrieved, pages, sha256 of each raw page, HTTP status counts (including 429 retries), API version or headers of note, script git commit, Python and library versions, and a licence/attribution statement per source.
- `dedup_log.json` and `coverage_report.json` (see §4.6).
- The `CITATION`/README text must include:
  - "Data from OpenAlex (openalex.org), CC0"
  - an ERIC acknowledgement
  - "Semantic Scholar" attribution and the Open Data Platform citation, if S2 is used
  - the NCBI disclaimer, if PubMed is used

### 4.6 Coverage reporting and the abstract policy

**Coverage report.** Publish `coverage_report.json` and render it on the site, broken down by source and by year:

- `n_records`
- `n_with_abstract` broken down by `abstract_source`
- `n_metadata_only`
- `n_with_doi`
- `n_with_ror_institution`
- `n_peer_reviewed_flag_known`
- `n_oa` and `n_fulltext_link`, labelled **"full text available at publisher/repository (not stored)"**

Never report "full-text analysis". All NLP runs on titles and abstracts.

**Abstract policy.** This is a recommendation for the team to decide, not legal advice. Abstracts are third-party text, and the snapshot is public (repo plus static site). Choose one of:

- **(a)** Commit the abstracts used for NLP, show each with source attribution and a link-out, and add a takedown contact.
- **(b)** Commit only derived features (tokens, lemmas, entities, topic weights) plus abstracts from CC0 or CC-BY sources (arXiv, OA works whose `license` is CC BY), and show other abstracts only as short excerpts with a link-out.

**(b) is the conservative choice.** Whichever is chosen, document it in the README.

---

## 5. Limitations and uncertainties

- **Blocked hosts.** `eutils.ncbi.nlm.nih.gov`, `export.arxiv.org`, `arxiv.org`, `api.core.ac.uk`, `doaj.org` and `www.ebi.ac.uk` were blocked by the session proxy. The PubMed count came from a Firecrawl scrape. arXiv, CORE and DOAJ were assessed from documentation only, and the DOAJ and CORE terms only from search-result excerpts.
- **Bot-protected docs.** `docs.openalex.org` and `developers.openalex.org` redirect to `help.openalex.org`, which this proxy blocked; those pages were read through Firecrawl. The OpenAlex docs also describe a pricing model that changes often (per-second limits changed 27 Jun 2026; the new-account pacing applies from 3 Nov 2026). **Re-check before each pull.**
- **OpenAlex rate-limit headers.** Unauthenticated calls reported a $500 / 5,000,000-credit limit, which contradicts the documented $0.10/day keyless budget. The cause is unknown (likely the session's egress). Plan with the documented numbers.
- **Polite pool.** Whether OpenAlex still honours `mailto` is **unverified**: the current docs do not mention it.
- **Undocumented fields.** OpenAlex `study_designs` was observed in responses but its definition and accuracy were not found in the pages read. `has_content` / `content_urls` were also observed; the content API is paid at $10 per 1,000 downloads.
- **Sample representativeness.**
  - OpenAlex used `sample` with a seed, which is close to random.
  - ERIC used API default order; the ordering is undocumented.
  - Semantic Scholar's bulk endpoint returns results in paperId order.
  - Crossref used **top-relevance** order, so its 3% abstract rate may not represent all Crossref records (CR-2 shows 1.23M records with abstracts for that loose query).

  All samples are n = 200, roughly ±7 percentage points at 95% confidence for proportions near 50%, and less near 90–100%.
- **Live counts drift** (OA-2 vs OA-2 + `is_retracted:false`) and depend on query syntax. ERIC phrase handling differs between core-field and field-specific searches.
- **Undocumented ERIC limits.** No rate limit and no formal metadata licence were found. ERIC-written abstracts may be public domain as US-government work; this is unverified.
- **Semantic Scholar licensing.** The licence of individual API records (CC BY-NC vs ODC-BY) is not stated per record in the response we saw.
- **Language.** The language filter relies on source-detected language (OpenAlex `language`; ERIC "Defaults to English").
- **Recency skew.** 2026 is incomplete, and indexing lag affects the most recent months differently in each source.

---

## 6. Sources (all verified 2026-12-03)

**OpenAlex**
- Authentication & rate limits: https://help.openalex.org/api/authentication/ (redirect target of https://developers.openalex.org/how-to-use-the-api/rate-limits-and-authentication)
- Example costs: https://help.openalex.org/access/example-costs/
- Pricing / CC0 "free data, paid services": https://help.openalex.org/access/pricing/
- Work attributes (`abstract_inverted_index`): https://help.openalex.org/data/works/attributes/
- Snapshot download: https://help.openalex.org/tutorials/download-the-snapshot/
- Live API: https://api.openalex.org/works

**ERIC**
- API spec: https://eric.ed.gov/api/eric-api.yaml (UI: https://eric.ed.gov/?api)
- Live API: https://api.ies.ed.gov/eric/
- Copyright policy: https://eric.ed.gov/?copyright
- FAQ (general and copyright): https://eric.ed.gov/?faq and https://eric.ed.gov/?faq-copyright

**Semantic Scholar**
- API overview and rate limits: https://www.semanticscholar.org/product/api
- API License Agreement (last updated 17 May 2023): https://www.semanticscholar.org/product/api/license
- Graph API swagger: https://api.semanticscholar.org/graph/v1/swagger.json
- Dataset release (2026-11-24) and READMEs: https://api.semanticscholar.org/datasets/v1/release/latest

**Crossref**
- REST API overview and reuse statement: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Access & authentication (pools, limits): https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/
- Tips: https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/

**PubMed / NCBI**
- E-utilities usage guidelines and API keys: https://www.ncbi.nlm.nih.gov/books/NBK25497/

**arXiv, DOAJ, CORE**
- arXiv API Terms of Use: https://info.arxiv.org/help/api/tou.html
- DOAJ terms (excerpt only): https://doaj.org/terms/
- CORE API v3 docs (excerpt only): https://api.core.ac.uk/docs/v3

---

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| OpenAlex data is CC0; storing and redistributing it is allowed, commercially too | **Verified** | help.openalex.org/access/pricing |
| OpenAlex serves abstracts only as `abstract_inverted_index` "for legal reasons" | **Verified** | help.openalex.org/data/works/attributes |
| OpenAlex budgets: $0.10/day no key, $1/day free key; search = $1 per 1k calls; 10/s no key, 30/s key; cursor paging needs a key | **Verified (docs)** | help.openalex.org authentication + example-costs |
| OpenAlex `mailto` polite pool still applies | **Unverified** | Not mentioned in current docs |
| OA-2 count 66,476; OA-5 5,478; OA-1 114,795 | **Verified (live)** | API `meta.count`, 2026-12-03 |
| OpenAlex abstract coverage 93.0% (186/200 random) | **Verified (live sample)** | sample=200, seed=42 |
| ERIC ER-8 numFound 11,549; "artificial intelligence" + peer-reviewed 11,533; ChatGPT + peer-reviewed 1,870 | **Verified (live)** | API `numFound` |
| ERIC fields include `peerreviewed`, `publicationtype`, `educationlevel`, `subject` (descriptors), `abstractor`, `e_fulltextauth`; no `doi` field | **Verified (live + spec)** | API response + eric-api.yaml |
| ERIC abstract coverage 100% (200/200); 98.5% "As Provided" | **Verified (live sample)** | first 200 of ER-8 |
| ERIC `rows` max 2000; no key required | **Verified (docs)** | eric-api.yaml, FAQ |
| ERIC rate limit | **Unknown** | Not documented in pages read |
| ERIC metadata has a formal open licence | **Unverified / not found** | Only "freely available metadata" wording |
| Semantic Scholar: attribution required; S2 Data under licences "such as CC BY-NC or ODC-BY"; datasets ODC-BY; API abstract may be missing "due to legal reasons" | **Verified (docs)** | S2 license page, swagger, dataset READMEs |
| S2 total 94,636; abstract coverage 86.5% (173/200) | **Verified (live)** | bulk search |
| Crossref: metadata usable "for any purpose", some abstracts copyrighted; public 1/s, polite 3/s for queries | **Verified (docs + headers)** | crossref.org REST API pages; live headers |
| Crossref abstract coverage 3% in top-200 relevance sample | **Verified (live), not representative** | CR-1 sample |
| PubMed count 15,627; 3/s without key, 10/s with key; abstracts may be copyrighted | **Verified** (count via Firecrawl scrape) | E-utilities + NBK25497 |
| arXiv metadata incl. abstracts is CC0; 1 request per 3 s | **Verified (docs)** | arXiv API ToU |
| DOAJ article metadata CC0; CORE free with registration tiers | **Partly verified** (search excerpts only) | doaj.org/terms; api.core.ac.uk/docs/v3 |
| OpenAlex `study_designs` is a reliable study-design label | **Unverified** | Observed in data only (31% non-empty) |
| Use OpenAlex as primary, ERIC as supplement, Crossref for DOI validation | **Recommendation** | §4.1 |
| Exact queries Q-OA-core / Q-OA-broad / Q-ERIC; 2015–2026, en, article\|review | **Recommendation** | §4.2 |
| Dedup by normalised DOI, then title + year (±1) fuzzy ≥95 | **Recommendation** (thresholds to validate) | §4.3 |
| Snapshot schema, manifest, coverage report | **Recommendation** | §4.4–4.6 |
| Store abstracts and metadata only; link out to full text; prefer the conservative abstract-display policy | **Recommendation** (not legal advice) | §2.3, §4.6 |

## Errata and updates (verified 2026-12-04)

1. **Retracted ("pulled") works are hidden by default.** OpenAlex omits retracted works from list and search results unless `include_pulled=true` is set. A live check found that a title search for the retracted Wang & Fan (2025) ChatGPT meta-analysis (doi:10.1057/s41599-025-04787-y) returned 0 results by default and 1 with the flag. The acquisition script therefore **must** query with `include_pulled=true` and then exclude and count works with `is_retracted: true`. Otherwise the PRISMA-style "retracted" count is silently zero. The retraction notice for that paper is doi:10.1057/s41599-026-07310-z (Crossref, 2026-04-22). Details: `knowledge/academic-research/source-evaluation.md`, `knowledge/evidence-expert/retractions.md`.
2. **OpenAlex `study_designs` is now documented.** OpenAlex help pages describe it as automated tagging with seven biomedical-style labels, which corrects the "undocumented" statement above. EDUINTEL does not rely on it, because the labels are not designed for education research. Its own study-design classifier (`docs/research-methodology.md`) remains the source of design labels.
