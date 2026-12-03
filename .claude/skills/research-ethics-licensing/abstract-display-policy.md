# EDUINTEL abstract display policy (working rules)

Status: project design stance, not legal advice. Source analysis: `docs/academic-datasets.md` §2.3 and §4.6, `docs/ethics-and-responsible-research.md` §2.1. Re-check before any public launch beyond the course submission.

## Rights tiers in the data model

| Tier | Examples | Rights | Where it may appear |
|---|---|---|---|
| `metadata` | title, authors (as citation), venue, year, DOI, ids, topics | OpenAlex CC0; Crossref "any purpose"; ERIC "freely available metadata" (no explicit licence found) | Anywhere, including downloads |
| `abstract_text` | reconstructed OpenAlex abstract, ERIC `description` | Third-party text; copyright usually stays with the publisher or author. OpenAlex does not ship plaintext abstracts "for legal reasons"; 98.5% of sampled ERIC abstracts were "As Provided" by publishers/authors | Record card and excerpts only, with attribution and link-back; never in bulk exports |
| `derived` | dimension labels, design labels, cue spans, tokens, counts, topics | EDUINTEL's own output, licensed by the team | Anywhere |

## Display rules

1. **Prefer excerpts.** Lists, search results, conflict views and gap cells show the matched sentence(s) only, in quotation styling, with a "Read the full abstract at the source" link.
2. **Full abstract on a record card** only with all of:
   - full citation (authors, title, venue, year);
   - DOI link (or landing page if no DOI);
   - source database(s) and retrieval date;
   - notice: "© the authors/publisher; displayed for scholarly analysis; see source for terms".
3. **Never bulk-export abstracts.** No `abstracts.csv`, no "download all" containing `abstract_text`. Exports carry metadata, ids, derived labels and features only. Users can re-fetch abstracts with the published acquisition script.
4. **Unit test:** the export builder strips `abstract_text`; a test asserts that no file in `site/data/exports/` (or any download) contains an abstract field or a full abstract string from the snapshot.
5. **Gold sets** are published as ids + labels; abstract text omitted.
6. **Takedown:** a contact in the footer; on request, remove the abstract text (keep CC0 metadata) in the next build and log the removal.
7. **Licence-aware option (b, conservative):** commit full abstracts only from CC0/CC BY sources (arXiv metadata is CC0; OA works whose `license` is CC BY) and show other abstracts as short excerpts only. The team chooses (a) or (b) and documents it in the README.
8. **Never imply endorsement** by authors or publishers, and never alter quoted text (no paraphrase presented as a quote).

## Attribution strings

- "Data from OpenAlex (openalex.org), CC0"
- ERIC: acknowledge "ERIC (Education Resources Information Center), Institute of Education Sciences, U.S. Department of Education", link https://eric.ed.gov/
- Semantic Scholar (only if used): attribution to "Semantic Scholar" and cite *The Semantic Scholar Open Data Platform*.
- PubMed (only if used): show the NCBI disclaimer and copyright notice.

## Sources (Verified: 2026-12-03, as recorded in the research docs)

- OpenAlex work attributes: https://help.openalex.org/data/works/attributes/
- OpenAlex licences / CC0: https://help.openalex.org/data/licenses/
- ERIC copyright policy: https://eric.ed.gov/?copyright
- Crossref REST API reuse statement: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Semantic Scholar API licence: https://www.semanticscholar.org/product/api/license
- arXiv API Terms of Use: https://info.arxiv.org/help/api/tou.html
- Initiative for Open Abstracts: https://i4oa.org/
