# Data licensing summary: what each source lets EDUINTEL do

Verified: 2026-12-03 (every row re-checked at the source on this date; this is not legal advice)

## The core distinction

There are two different legal objects in every record:

1. **Bibliographic metadata:** identifiers, title, authors, venue, dates, topics and links. Mostly facts. Every source below either dedicates it to the public domain, says it may be used "for any purpose", or makes it freely available.
2. **The abstract text:** a literary text written by the authors. I4OA states that it "falls naturally under the copyright of the author or their institution", which may later be transferred to the publisher. Republishing it needs a licence that allows republication.

A permissive licence on the *database* does not clear the copyright of a *third party's* text inside it. The CC0 legal code itself says the affirmer "disclaims responsibility for clearing rights of other persons" (§4(c)).

## Summary table

| Source | Metadata terms (verified wording) | Abstract text | Attribution | What EDUINTEL may do |
|---|---|---|---|---|
| **OpenAlex** | CC0. You may store, index, display and redistribute, commercially or not, with no permission needed. ToS governs the service, not the data. | Served only as `abstract_inverted_index`; OpenAlex "does not ship plaintext abstracts for legal reasons". | Welcome, not required ("Data from OpenAlex (openalex.org), CC0"). | Commit metadata freely. Treat reconstructed abstracts as third-party text. |
| **ERIC (IES)** | "freely available metadata"; IES makes the metadata "available to the public". **No formal licence found.** | Copyright stays with authors or publishers; ERIC cannot grant permission. `abstractor` "As Provided" = publisher/author text. U.S.-government works are public domain. | Not specified; acknowledge ERIC as good practice. | Use the metadata with acknowledgement. Treat "As Provided" abstracts as copyrighted. |
| **Semantic Scholar** | API licence (17 May 2023). S2 Data under accompanying licences "such as CC BY-NC or ODC-BY". Datasets `abstracts`/`papers` are ODC-BY. | API may elide abstracts at the publisher's request (observed live). | **Required**: "Semantic Scholar" attribution; cite the Open Data Platform paper in publications. | Gap-filler only, with attribution. Check the licence per record. |
| **Crossref** | "almost none of the metadata is subject to copyright … use it for any purpose." | "Some abstracts … may be subject to copyright by publishers or authors." | Not required by the statement read. | Use for DOI validation. Do not republish abstracts on the strength of the metadata statement. |

Details of these sources are in `openalex-*.md`, `eric-api.md` and `semantic-scholar-and-crossref.md`. Sources assessed only in `docs/academic-datasets.md` (PubMed, arXiv, DOAJ, CORE) were not re-checked for this note.

## What a work-level `license` field means

- OpenAlex `primary_location.license` and Crossref `license[]` describe the licence of a **publication version**, such as `cc-by` on a gold OA article.
  - **Where it is CC BY**, republishing the abstract with attribution is consistent with that licence.
  - **Where it is a publisher TDM URL** (as seen live on a Springer DOI), it grants no republication right.
- Record the value. Do not infer permission from the mere presence of a licence field.

## Text mining vs republication

I4OA's FAQ says copyright directives permit free academic use of abstracts for text mining and fact extraction without separate permission. It adds that third parties "are not permitted to republish the text of an abstract" unless the original licence permits it.

This is I4OA's summary and varies by jurisdiction. It supports a split:

- **Analysing** abstracts at build time is lower risk.
- **Publishing the full text of abstracts** in the static site or repo is the higher-risk act.

## How this applies to EDUINTEL

- **Committed snapshot** (`data/raw/snapshot-*.json`):
  - always: CC0 OpenAlex metadata, ERIC metadata, IDs and links;
  - abstract text only under the team's documented policy.
- **Conservative option (recommended in `docs/academic-datasets.md` §4.6):**
  - keep full abstracts in a gitignored cache used by the developer-run pipeline;
  - publish derived features plus abstracts whose work-level licence is CC BY or CC0;
  - publish short matched sentences with a link-out for the rest.
- **The build** (`python -m pipeline.build`) needs whatever text the team commits. If abstracts are not committed, the build can process only what is in the repo. Decide this together with the pipeline engineer and record it in `reports/dataset-report.md`.
- **Per record**, carry `source`, `abstract_source`, `abstract_provenance` (from ERIC `abstractor`) and the work-level `license`, so the site can show the right notice.
- **The README and site footer** must contain:
  - the OpenAlex CC0 line;
  - an ERIC acknowledgement;
  - S2 attribution, if S2 is used;
  - a takedown contact (see `../research-ethics/takedown-notice-policy.md`).

## Sources

- OpenAlex, Pricing / free data (CC0): https://help.openalex.org/access/pricing/ (Verified: 2026-12-03)
- OpenAlex, Works attributes: https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- ERIC FAQ: https://eric.ed.gov/?faq and Copyright Policy: https://eric.ed.gov/?copyright (Verified: 2026-12-03)
- ERIC API spec: https://eric.ed.gov/api/eric-api.yaml (Verified: 2026-12-03)
- Semantic Scholar API License Agreement: https://www.semanticscholar.org/product/api/license (Verified: 2026-12-03)
- S2 datasets READMEs: https://api.semanticscholar.org/datasets/v1/release/latest (Verified: 2026-12-03)
- Crossref REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ (Verified: 2026-12-03)
- CC0 1.0 legal code: https://creativecommons.org/publicdomain/zero/1.0/legalcode.en (Verified: 2026-12-03)
- I4OA FAQ (copyright of abstracts): https://i4oa.org/ (Verified: 2026-12-03)
