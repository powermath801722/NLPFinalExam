# Copyright vs licensing: abstracts vs metadata, and what CC0 does and does not do

Verified: 2026-12-03 (CC0 legal code via Firecrawl; OpenAlex, ERIC, Crossref and I4OA re-read). This is not legal advice.

## Two kinds of material in one record

- **Metadata** (title, authors, venue, year, identifiers, subject terms) is largely factual.
  - Crossref: "almost none of the metadata is subject to copyright, and you may use it for any purpose."
  - I4OA: bibliographic metadata and references are "collections of facts that cannot be copyrighted".
- **The abstract** is different. I4OA describes it as "the literary textual creation of the authors", under the copyright of the author or their institution, which may be transferred to the publisher. "In this regard, the abstract is no different from the full text."

## What the CC0 1.0 legal code says (summary)

From the CC0 1.0 Universal legal code:

- **Statement of Purpose.** Some owners wish to relinquish their rights permanently so that the public can reuse a Work "for any purposes, including without limitation commercial purposes". A "Work" can be an original work of authorship and/or a database.
- **§1 Copyright and Related Rights.** Covers reproduction, adaptation and distribution rights, moral rights, publicity and privacy rights, data-extraction rights, and **database rights**, including those under EU Directive 96/9/EC.
- **§2 Waiver.** The affirmer waives all their copyright and related rights in the Work, worldwide and for any purpose, "to the greatest extent permitted by" law.
- **§3 Public License Fallback.** Where a waiver is legally ineffective, the affirmer instead grants an unconditional, irrevocable, royalty-free licence.
- **§4 Limitations:**
  - (a) no trademark or patent rights are waived;
  - (b) the work is offered as-is, with no warranties, including of accuracy;
  - **(c) the affirmer "disclaims responsibility for clearing rights of other persons"**, including other people's copyright in the Work.

**Consequence.** OpenAlex's CC0 dedication waives *OpenAlex's* rights in its data. It cannot waive a publisher's or author's copyright in an abstract that OpenAlex holds. OpenAlex is consistent with this: it "does not ship plaintext abstracts for legal reasons" and offers only an inverted index.

## Publisher and author copyright in abstracts: what each source says

| Source | Statement |
|---|---|
| ERIC | Authors or publishers retain copyright to the indexed works; ERIC "does not retain copyright" and cannot grant permission. U.S.-government works are public domain; contractor works "are not necessarily". `abstractor` = "As Provided" marks publisher- or author-supplied abstracts. |
| Crossref | "Some abstracts contained in the metadata may be subject to copyright by publishers or authors." |
| Semantic Scholar | S2 Data includes third-party content; the API elided an abstract "by the publisher" in our live check. |
| I4OA | Text mining of abstracts is permitted in academic use under copyright directives (I4OA's summary). Republishing the text is not permitted unless the original licence allows it. |

## Licensing vs copyright in practice

- **Copyright** arises automatically in the abstract text.
- **A licence** is a permission the rights-holder grants, for example CC BY on a gold open-access article.
- **Where a work-level licence is CC BY**, republishing the abstract with attribution is consistent with it.
- **Where there is no open licence**, republication relies on an exception (such as quotation or fair use, which depend on jurisdiction and the facts) or on permission.

## How this applies to EDUINTEL

- **Store and publish metadata freely.** Attribute OpenAlex with "Data from OpenAlex (openalex.org), CC0" and acknowledge ERIC.
- **Treat every reconstructed or "As Provided" abstract as third-party copyrighted text.** Recommended display policy (cautious):
  - show the matched sentence(s) as quotations, with full citation and a DOI/landing-page link;
  - show full abstracts only where the work-level `license` is CC BY or CC0;
  - offer **no bulk abstract download**;
  - publish NLP-derived labels, counts and features, which are EDUINTEL's own output.
- **Record per item:** `abstract_source`, `abstract_provenance` and the work-level `license`, so the UI can choose the right notice.
- **Takedown:** provide a contact and act on requests (see `takedown-notice-policy.md`).
- **Status:** this is a design stance for a course project, not legal advice. If the site is made public beyond the course, check it with the institution.

## Sources

- Creative Commons, CC0 1.0 Universal legal code: https://creativecommons.org/publicdomain/zero/1.0/legalcode.en (Verified: 2026-12-03)
- OpenAlex, Pricing / free data (CC0): https://help.openalex.org/access/pricing/ (Verified: 2026-12-03)
- OpenAlex, Works attributes ("legal reasons"): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- ERIC Copyright Policy: https://eric.ed.gov/?copyright (Verified: 2026-12-03)
- ERIC API spec (`abstractor` field): https://eric.ed.gov/api/eric-api.yaml (Verified: 2026-12-03)
- Crossref REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ (Verified: 2026-12-03)
- I4OA FAQ ("What about copyright?"): https://i4oa.org/ (Verified: 2026-12-03)
