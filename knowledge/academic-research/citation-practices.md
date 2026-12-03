# Citation practices: APA 7 basics, DOIs, retracted works, and citing datasets

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

EDUINTEL is both a citer and a citable object. Its pages cite papers (record cards, the anchor-reviews panel, the methodology page). Its derived dataset should be citable in turn. The team-wide skill `evidence-based-citation` (`docs/skill-matrix.md`) requires every claim to point to a named, linkable source with a verification date. This note fixes the format.

## APA 7: journal articles

From the APA Style journal-article reference page (7th edition guidance, page last updated August 2025):

- Pattern: Author, A. A., & Author, B. B. (Year). Title of article. *Journal Name*, *volume*(issue), pages. https://doi.org/xxxx
- "If a journal article has a DOI, include the DOI in the reference."
- "Always include the issue number for a journal article."
- Articles with an article number instead of pages use "Article" plus the number, e.g. *13*(3), Article e0193972.
- Without a DOI and from an academic database, end the reference after the page range. Without a DOI but with a resolvable URL, give the URL.
- In-text: parenthetical (Grady et al., 2019; Pope & Wall, 2025) or narrative Grady et al. (2019) and Pope and Wall (2025). The page's examples give both names for two-author works and "et al." for the multi-author ones.

**DOI format** (APA "DOIs and URLs" page): present DOIs as `https://doi.org/...` and standardise older forms (`http://dx.doi.org/`, `doi:`). "Do not add a period after the DOI or URL because this may interfere with link functionality."

**Retracted articles** (same APA page, examples 4 and 5). To discuss a retracted article, give the original reference followed by retraction details in parentheses, e.g. "(Retraction published 2012, *Journal*, *38*[10], 1378)". A retraction notice is cited as its own work, with its title reproduced as shown (e.g. "Retraction Note: …").

**Abstract-only sources** (example 6): APA allows citing an abstract when it is the only source available, with a bracketed description such as "[Abstract from Sociological Abstracts]". This is the honest form for EDUINTEL record cards, which are based on abstracts.

## Citing datasets

**APA 7 data set references** (guidance new in the 7th edition, Publication Manual §10.9):

- Example: O'Donohue, W. (2017). *Content analysis of undergraduate psychology textbooks* (ICPSR 36966; Version V1) [Data set]. ICPSR. https://doi.org/10.3886/ICPSR36966.v1
- Cite a data set when you did secondary analysis of archived data or archived your own data. The date is the year of the version used. Give identifier and version in parentheses. The bracketed description is flexible ("[Data set]").

**FORCE11 Joint Declaration of Data Citation Principles** (Data Citation Synthesis Group, ed. Martone, FORCE11, 2014; https://doi.org/10.25490/a97f-egyk). Eight principles:

1. **Importance.** Data are "legitimate, citable products of research".
2. **Credit and Attribution** to all contributors.
3. **Evidence.** Whenever a claim relies on data, the data should be cited.
4. **Unique Identification.** A persistent identifier that is machine-actionable, globally unique and widely used.
5. **Access** to the data and the metadata, documentation and code needed to use them.
6. **Persistence** of identifiers and metadata, "even beyond the lifespan of the data they describe".
7. **Specificity and Verifiability.** Provenance and fixity sufficient to verify that the "specific timeslice, version and/or granular portion" is the one cited.
8. **Interoperability and Flexibility** across communities.

Principle 7 matters most for us. OpenAlex is a live, changing database. Citing "OpenAlex" without a snapshot date and query is not verifiable.

## How sources should be cited inside EDUINTEL

| Object | Citation form |
|---|---|
| A paper on a record card | APA-style reference built from metadata, DOI link, plus "[Abstract via OpenAlex/ERIC, retrieved <date>]" |
| A retracted paper (retracted panel) | APA retracted-article form with the retraction-notice DOI |
| OpenAlex data | "Data from OpenAlex (openalex.org), CC0, snapshot <date>, query <query_id>" (attribution suggested, not required, per `docs/academic-datasets.md`) |
| ERIC data | "ERIC, Institute of Education Sciences, retrieved <date>"; abstracts remain the authors' or publishers' text |
| EDUINTEL's own derived dataset | APA data-set form with version and, if the team publishes one, a release DOI |

## Rules for agents

- Never cite a DOI you have not resolved (Crossref `api.crossref.org/works/<doi>` or OpenAlex). Copy title, year and venue from the resolved record, not from memory.
- When the metadata lists only some authors, write "et al." instead of guessing names or initials.
- Quote fewer than about 25 words, in quotation marks, from the source you actually read. Otherwise paraphrase.
- Give a date with every count drawn from a live database ("806 OpenAlex citations on 2026-12-03").

## How this applies to EDUINTEL

- `pipeline/export/` should generate a `citation` string per record (APA-like, DOI as `https://doi.org/...`, no trailing period) so the frontend never assembles citations itself.
- The derived dataset in `site/data/` and `data/processed/` needs a `CITATION` block in the manifest naming the snapshot date, query IDs, pipeline version and licence notes. This meets FORCE11 principles 4, 6 and 7, and the FAIR "Findable" principle already adopted in `docs/ethics-and-responsible-research.md`.
- The retracted-records panel uses the APA retracted-article format, so readers see both the work and its notice.

## Sources

- APA Style, Journal article references (last updated August 2025): https://apastyle.apa.org/style-grammar-guidelines/references/examples/journal-article-references (via Firecrawl)
- APA Style, DOIs and URLs: https://apastyle.apa.org/style-grammar-guidelines/references/dois-urls (search excerpt via Firecrawl)
- APA Style, Data set references (created 2020): https://apastyle.apa.org/style-grammar-guidelines/references/examples/data-set-references (via Firecrawl)
- Data Citation Synthesis Group (2014). *Joint Declaration of Data Citation Principles*. Martone M. (ed.). San Diego, CA: FORCE11. https://doi.org/10.25490/a97f-egyk. Page: https://force11.org/info/joint-declaration-of-data-citation-principles-final/ (via Firecrawl. The DOI is a DataCite DOI. Crossref cannot resolve it and doi.org is blocked here, so the DOI is taken from the FORCE11 page's "Cite as" line)
- Project docs: `docs/academic-datasets.md`, `docs/ethics-and-responsible-research.md`, `docs/skill-matrix.md`

Verified: 2026-12-03
