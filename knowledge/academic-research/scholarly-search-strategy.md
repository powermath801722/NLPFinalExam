# Scholarly search strategy: concept blocks, Boolean logic, field restriction, documentation

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

The search string decides what EDUINTEL can ever see. A map built from a narrow or undocumented query describes the query, not the literature. Systematic-review guidance gives a tested vocabulary for building and reporting searches, even though EDUINTEL itself is not a systematic review.

## Core guidance (Cochrane Handbook, Chapter 4)

Chapter 4, "Searching for and selecting studies" (Lefebvre et al., last updated March 2025, Handbook version 6.5.1), is the main reference.

**Structure the search around concepts.** The starting point is the main concepts of the question, usually framed with PICO (population, intervention, comparison, outcomes). The MECIR expectation C32 asks reviewers to structure searches around the main PICO concepts and study design, to "maximize sensitivity whilst striving for reasonable precision", and to "Ensure correct use of the 'AND' and 'OR' operators". In practice:

- synonyms **within** a concept are joined with `OR`;
- concepts are joined **with each other** using `AND`;
- not every PICO element needs to be searched. Comparators and outcomes are often poorly described in titles and abstracts, so searching them can lose relevant records (section 4.4.2).

The chapter explicitly lists alternatives when PICO does not fit, including breaking a compound concept into parts. Its own example is relevant to us: "computer-assisted instruction" can be split into a *computer-assisted* concept and an *instruction* concept.

**Sensitivity vs precision.** Section 4.4.3 defines sensitivity (recall) as relevant reports retrieved divided by all relevant reports in the resource, and precision as relevant reports retrieved divided by all reports retrieved. Raising sensitivity usually lowers precision.

**Text words and controlled vocabulary.** Databases can be searched by *text words* (terms in the title, abstract or other fields) and by *controlled vocabulary* (thesaurus terms assigned by indexers, such as MeSH or Emtree). Cochrane expects both, with spelling variants, synonyms, acronyms, truncation and proximity operators (MECIR C33, section 4.4.4). For education, the ERIC Thesaurus descriptors play the controlled-vocabulary role.

**Restrictions.** Section 4.4.5 says searches "should not be restricted by language", warns that date fields differ between providers, advises against excluding document formats such as letters, and treats preprints as potentially relevant but practically awkward to search.

**Retractions and errata.** Section 4.4.6 (MECIR C48) asks reviewers to examine retraction notices and errata and to download the fields that carry this information.

**Documenting the search.** MECIR C36 is mandatory: "Document the search process in enough detail to ensure that it can be reported correctly in the review", meaning which sources were searched, when, by whom and with which terms. Section 4.5 also advises saving local copies of web information that may disappear.

**Peer review of strategies.** Section 4.4.8 strongly recommends peer review of search strategies before they are run, because errors in published strategies are common.

## Reporting standard: PRISMA-S

PRISMA-S (Rethlefsen et al., 2021, *Systematic Reviews*) is a 16-item checklist for reporting literature searches, developed through a 3-stage Delphi survey, a consensus conference and public review. Its stated aim is that "each component of a search is completely reported and therefore reproducible". Rethlefsen & Page (2022, *JMLA*) add that PRISMA-S recommends reporting the number of records from each information source and full strategies for all databases, registries and websites.

## Field-restricted search in our sources

- **OpenAlex** offers `title.search` and `title_and_abstract.search` filters alongside structured filters (`primary_topic.id`, `publication_year`, `type`, `language`, `has_abstract`). The live queries and counts are in `docs/academic-datasets.md` (OA-1 to OA-5).
- **ERIC** accepts field-qualified queries such as `peerreviewed:T` and `publicationdateyear:[2015 TO 2026]`.
- Phrase handling, stemming and Boolean parsing differ between APIs, so the "same" string can retrieve different sets. `docs/academic-datasets.md` notes that OpenAlex counts drift slightly between calls.

## Practical checklist

1. Write the concept blocks (AI block, education block, optional dimension blocks) as tables before writing any query.
2. Join synonyms with OR and blocks with AND. Avoid `NOT` unless it is tested, because it silently removes relevant records that mention both terms.
3. Record per run: source, endpoint, exact string, filters, date and time, `meta.count`, records fetched.
4. Run a known-item test: check that a list of key papers (see `prior-ai-in-education-reviews.md`) is retrieved, and report the recall.
5. Treat language and document-type limits as decisions with bias implications and log them.

## How this applies to EDUINTEL

- The acquisition script in `pipeline/acquisition/` must write every query verbatim (minus any `api_key`) to the manifest (`data/metadata/manifest.json`) with its date and reported count. This is our equivalent of MECIR C36 and PRISMA-S.
- Our English-only filter (criterion I3 in `docs/research-methodology.md`) contradicts Cochrane's advice against language limits. We keep it for NLP reasons (English NLTK and spaCy models), but it must be logged as an exclusion reason and named as a bias on the methodology page.
- The known-item recall check is our substitute for search peer review. Report it in `reports/dataset-report.md`.
- OpenAlex leaves retracted ("pulled") works out of list queries by default (see `source-evaluation.md`). The search log must state whether `include_pulled=true` was used.

## Sources

- Lefebvre C, Glanville J, Briscoe S, et al. Chapter 4: Searching for and selecting studies (last updated March 2025). In: Higgins JPT, Thomas J, et al. (eds). *Cochrane Handbook for Systematic Reviews of Interventions* version 6.5.1. Cochrane, 2025. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (read via Firecrawl; www.cochrane.org is not reachable directly from this environment)
- Rethlefsen ML, Kirtley S, Waffenschmidt S, et al. (2021). PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews* 10:39. https://doi.org/10.1186/s13643-020-01542-z (Crossref and OpenAlex abstract checked)
- Rethlefsen ML, Page MJ (2022). PRISMA 2020 and PRISMA-S: common questions on tracking records and the flow diagram. *JMLA* 110(2):253–257. https://doi.org/10.5195/jmla.2022.1449 (Crossref and OpenAlex abstract checked)
- PRISMA-S page: https://www.prisma-statement.org/prisma-search
- Project data: `docs/academic-datasets.md` (live OpenAlex and ERIC queries, 2026-12-03)

Verified: 2026-12-03
