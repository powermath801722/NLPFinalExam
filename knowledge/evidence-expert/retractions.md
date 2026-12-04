# Retractions: what they mean, how to detect them, and the Wang & Fan (2025) case

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## What a retraction is

The Cochrane Handbook ch. 4 (§4.4.6) quotes the COPE retraction guidelines: a retraction is "a mechanism for correcting the literature and alerting readers to articles that contain such seriously flawed or erroneous content or data that their findings and conclusions cannot be relied upon". Causes range from honest error to misconduct. **Errata** correct errors that do not invalidate conclusions. **Expressions of concern** flag unresolved doubts. Cochrane's MECIR C48 makes examining retraction notices and errata mandatory, both for new studies and for studies already included when a review is updated. Including fraudulent or erroneous studies "can have an impact on the overall estimates in systematic reviews".

## Detection infrastructure

- **Crossref + Retraction Watch.** Crossref acquired the Retraction Watch database in September 2023 and made it public. It is updated every working day, and includes corrections and expressions of concern less comprehensively. REST API: retraction notices carry `update-to`, retracted items carry `updated-by`, each with `source: publisher` or `source: retraction-watch`. CSV: `gitlab.com/crossref/retraction-watch-data`, with fields such as RetractionDate, RetractionDOI, OriginalPaperDOI, RetractionNature (Retraction, Correction, Expression of concern, Reinstatement) and Reason.
- **OpenAlex.** `is_retracted` is true if Retraction Watch lists the DOI as retracted and not reinstated, or Crossref or PubMed records a retraction, or the title begins "Retracted". OpenAlex reads Retraction Watch daily. Retracted works are also `is_pulled`, with notices in `pull_notice_works`. **Pulled works are excluded from list and search results unless `include_pulled=true`.** A paper without a DOI is flagged only via Crossref, PubMed or its title.

## The Wang & Fan (2025) case (checked live on 2026-12-03)

| Fact | Value | Source |
|---|---|---|
| Work | Wang J, Fan W (2025). "The effect of ChatGPT on students' learning performance, learning perception, and higher-order thinking: insights from a meta-analysis". *Humanities and Social Sciences Communications* 12, Article 621 | Crossref |
| Current Crossref title | Prefixed "RETRACTED ARTICLE:" | Crossref |
| Retraction notice | "Retraction Note: …" doi:10.1057/s41599-026-07310-z, update date 2026-04-22; note text refers to the original published online 6 May 2025 | Crossref `updated-by` (sources: publisher; retraction-watch record 70475); OpenAlex abstract of the note |
| OpenAlex | W4410129808, `type: review`, `is_retracted: true`, `is_pulled: true` | OpenAlex API |
| Citations | **806** (OpenAlex, 2026-12-03); the notice itself had 12 | OpenAlex API |
| Visibility | A title search returned 0 results by default and 1 with `include_pulled=true` | OpenAlex API |
| What it had claimed | Meta-analysis of 51 studies (Nov 2022–Feb 2025): g = 0.867 on learning performance, 0.456 on learning perception, 0.457 on higher-order thinking; recommended 4–8 weeks of continuous use | OpenAlex abstract |

**Lessons.**

1. A retracted meta-analysis on exactly EDUINTEL's topic is highly cited. Citation-weighted views would promote it.
2. Its reported "large positive impact" matches what tone analysis rewards. Rhetoric cannot detect retraction.
3. Retraction came about 11 months after online publication (6 May 2025 → 22 April 2026). Any snapshot is a point-in-time check.
4. Primary studies that cite it, and later reviews that pooled it, are **not** retracted. Their claims that rely on it may still be affected. EDUINTEL cannot trace that dependency from abstracts.

The reason for the retraction was not retrieved in this session (the notice text was not fully read). Do not state a reason.

## Evidence-agent rules

- **Exclude retracted works from all analyses** (counts, topics, trends, networks, conflict views). List them in a "Retracted records" panel with title, DOI, the retraction-notice DOI and "retracted per OpenAlex/Crossref as of <snapshot date>".
- Never use a retracted work as an anchor, example of a finding, or comparison.
- Corrections and expressions of concern are not exclusions, but they should be flagged on the record card when Crossref provides them.
- Cite retracted works only in APA's retracted-article form (see `../academic-research/citation-practices.md`).

## How this applies to EDUINTEL

- Acquisition (`pipeline/acquisition/`, developer-run): query OpenAlex **with** `include_pulled=true` (or a separate `is_retracted:true` pass over the same filters), so retracted records are captured, counted in `flow.json` as "retracted (removed before screening)" and listed. Without it, the panel and the count silently read zero.
- Cross-check DOIs against Crossref `updated-by` and store `retraction_source[]` and `retraction_notice_doi`. The build reads only the committed snapshot.
- The provenance schema field `is_retracted` (`docs/academic-datasets.md`) should be accompanied by `is_pulled` and `retraction_checked_at`.

## Sources

- Lefebvre C, et al. Chapter 4, §4.4.6 and MECIR C48 (last updated March 2025). *Cochrane Handbook* v6.5.1. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (via Firecrawl)
- Crossref, Retraction Watch documentation: https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/ (via Firecrawl)
- OpenAlex Works attributes (`is_retracted`, `is_pulled`, `pull_notice_works`): https://help.openalex.org/data/works/attributes/ (via Firecrawl)
- Wang J, Fan W (2025), retracted: https://doi.org/10.1057/s41599-025-04787-y · Retraction Note: https://doi.org/10.1057/s41599-026-07310-z
- Live checks: https://api.crossref.org/works/10.1057/s41599-025-04787-y · https://api.openalex.org/works/doi:10.1057/s41599-025-04787-y (2026-12-03)

Verified: 2026-12-03
