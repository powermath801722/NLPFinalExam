# PRISMA 2020 (and PRISMA-S): what it is, the 27 items, the flow diagram

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## What PRISMA 2020 is and is not

PRISMA 2020 (Page et al., *BMJ* 2021;372:n71) is a **reporting guideline** for systematic reviews. It tells authors what to report, not how to conduct a review. The statement paper says it was "designed primarily for systematic reviews of studies that evaluate the effects of health interventions, irrespective of the design of the included studies". It consists of a 27-item checklist, an expanded checklist, the PRISMA 2020 for Abstracts checklist and revised flow diagrams. It replaces PRISMA 2009, "which should no longer be used". The PRISMA website recommends reading it together with the explanation and elaboration paper.

## The 27 items at a high level

Read from Table 1 of the statement (PMC full text). Some items have sub-items (e.g. 10a/10b, 13a–f, 16a/b, 20a–d, 23a–d, 24a–c).

| Section | Items |
|---|---|
| Title | 1 Identify the report as a systematic review |
| Abstract | 2 Follow the PRISMA 2020 for Abstracts checklist |
| Introduction | 3 Rationale · 4 Objectives |
| Methods | 5 Eligibility criteria · 6 Information sources (with the date each was last searched) · 7 Search strategy (full strategies, filters, limits) · 8 Selection process (how many reviewers, independence, automation tools) · 9 Data collection process · 10 Data items · 11 Study risk of bias assessment · 12 Effect measures · 13 Synthesis methods · 14 Reporting bias assessment · 15 Certainty assessment |
| Results | 16 Study selection (ideally with a flow diagram) · 17 Study characteristics · 18 Risk of bias in studies · 19 Results of individual studies · 20 Results of syntheses · 21 Reporting biases · 22 Certainty of evidence |
| Discussion | 23 Interpretation, limitations of evidence and of review processes, implications |
| Other information | 24 Registration and protocol · 25 Support · 26 Competing interests · 27 Availability of data, code and other materials |

## The flow diagram

The PRISMA site says the diagram "depicts the flow of information through the different phases of a systematic review" and "maps out the number of records identified, included and excluded, and the reasons for exclusions". There are four templates: new or updated reviews, each either for databases and registers only or also including other sources. The templates are CC BY 4.0. A Shiny app can generate diagrams.

The stages, as summarised in `docs/research-methodology.md` §2.2:

1. **Identification:** records per database or register, and records removed *before* screening (duplicates, records marked ineligible by automation tools, other reasons).
2. **Screening:** records screened and excluded; reports sought for retrieval and not retrieved; reports assessed for eligibility and excluded, with reasons.
3. **Included:** studies (and reports of those studies) included in the review.

Rethlefsen & Page (2022, *JMLA*) answer common questions about tracking records through these boxes. They also note that PRISMA-S recommends reporting the number of records identified from each source.

## PRISMA-S (searching extension)

PRISMA-S (Rethlefsen et al., 2021, *Systematic Reviews* 10:39) has **16 reporting items**. It was built through a 3-stage Delphi survey, a consensus conference and public review. Its aim is for each component of a search to be "completely reported and therefore reproducible". It complements PRISMA 2020 items 6–7 and 16. See `../academic-research/scholarly-search-strategy.md`.

## Which items EDUINTEL can and cannot honestly address

| Can report (adapted) | Cannot report |
|---|---|
| 3–4 rationale and objectives; 5 eligibility (automated criteria I1–I8); 6–7 sources and full query strings with dates; 8 selection process, described as **automated, rule-based, single pass, no human screeners**; 10 data items (extracted fields); 16 flow counts; 17 descriptive characteristics; 25–27 support, interests, data and code availability | 11/18 risk of bias; 12 effect measures; 13/20 synthesis of effects; 14/21 reporting bias; 15/22 certainty; 24 registration (no protocol registered); 9 independent dual data collection (except on the gold sample) |

## How this applies to EDUINTEL

- `python -m pipeline.build` writes `flow.json` from per-record `inclusion_status` and `exclusion_reason` fields and never from hand-edited numbers. The diagram reuses the PRISMA layout. The mandatory honesty statement in `docs/research-methodology.md` §2.2 sits next to it.
- The methodology page gets an **item-by-item table** like the one above ("reported / adapted / not applicable, because…") rather than a claim of "partial compliance".
- "Records removed before screening" must include the retracted count. OpenAlex hides pulled works from list queries unless `include_pulled=true` (see `../academic-research/source-evaluation.md`), so this count requires a separate query.
- Count per source (OpenAlex, ERIC) separately before de-duplication, as PRISMA-S recommends.

## Sources

- Page MJ, McKenzie JE, Bossuyt PM, et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ* 372:n71. https://doi.org/10.1136/bmj.n71 · Full text with Table 1: https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/ (via Firecrawl)
- PRISMA website: https://www.prisma-statement.org/prisma-2020 · flow diagram page: https://www.prisma-statement.org/prisma-2020-flow-diagram · PRISMA-S page: https://www.prisma-statement.org/prisma-search (curl)
- Rethlefsen ML, et al. (2021). PRISMA-S. *Systematic Reviews* 10:39. https://doi.org/10.1186/s13643-020-01542-z
- Rethlefsen ML, Page MJ (2022). PRISMA 2020 and PRISMA-S: common questions on tracking records and the flow diagram. *JMLA* 110(2):253–257. https://doi.org/10.5195/jmla.2022.1449
- DOIs resolved via api.crossref.org, with abstracts via api.openalex.org.

Verified: 2026-12-03
