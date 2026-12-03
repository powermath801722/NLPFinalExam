# Systematic review procedures (Cochrane Handbook) and where EDUINTEL departs from them

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## Why this note exists

EDUINTEL borrows systematic-review vocabulary: criteria, screening, flow diagram, design labels. The Method agent must know the full procedure well enough to say exactly which steps EDUINTEL performs, which it automates, and which it does not do at all. The reference is the *Cochrane Handbook for Systematic Reviews of Interventions* (current edition v6.5/6.5.1). Chapters were read via Firecrawl on 2026-12-03. Each chapter carries its own "last updated" date.

## The procedure, chapter by chapter

| Step | Handbook chapter (last updated) | Core expectation | EDUINTEL status |
|---|---|---|---|
| Define scope and question | Ch. 2–3 (ch. 3: Aug 2023) | Pre-specify PICO and eligibility, and plan how studies will be grouped | **Adapted**: broad descriptive question; criteria I1–I8 fixed in `data/metadata/inclusion_criteria.json` before the final run, but no registered protocol |
| Search | Ch. 4 (Mar 2025) | Multiple databases, text words plus controlled vocabulary, no language limits, document everything, peer-review strategies | **Adapted**: two sources (OpenAlex, ERIC); English only; full logging |
| Select studies | Ch. 4 §4.6 | De-duplicate, screen titles and abstracts, retrieve full texts, link reports to studies, use "(at least) two people working independently" | **Automated**: rule-based single pass on titles and abstracts; no full texts; no dual screening |
| Collect data | Ch. 5 | Structured extraction, usually in duplicate | **Automated NLP extraction** of entities, design cues, N and claims; validated only on a gold sample |
| Assess risk of bias | Ch. 7–8, 25 (RoB 2, ROBINS-I; Oct 2019) | Per-result, domain-based judgements with signalling questions | **Not done.** Impossible from abstracts (see `risk-of-bias-rob2-robins-i.md`) |
| Synthesise | Ch. 9–12 (ch. 10: Nov 2026) | Meta-analysis when data allow, otherwise structured synthesis without meta-analysis | **Not done.** Descriptive counts only (see `evidence-synthesis-meta-analysis-prerequisites.md`) |
| Missing evidence | Ch. 13 (Aug 2024) | Assess non-reporting bias | **Not done.** Acknowledge corpus bias |
| Certainty and summary | Ch. 14 (Aug 2023) | GRADE per outcome, "Summary of findings" tables | **Not done.** No certainty labels |
| Report | PRISMA 2020 | Full reporting | PRISMA-*style* flow plus honesty statement |

## Selected requirements worth knowing verbatim

- **Dual selection.** Ch. 4 §4.6.4: "Use (at least) two people working independently to determine whether each study meets the eligibility criteria", and define disagreement resolution in advance. The Handbook says duplicating selection reduces the risk of missing relevant studies.
- **Document every decision.** MECIR C41 (mandatory): document selection in enough detail to complete a flow diagram and a "Characteristics of excluded studies" table.
- **Study, not report.** MECIR C42: each study, rather than each report, is the unit of interest.
- **Do not exclude for missing usable data.** MECIR C40: reviews "must not exclude studies solely on the basis of reporting of the outcome data", because that invites selective-reporting bias.
- **Errata and retractions.** MECIR C48 (mandatory): examine retraction notices and errata.
- **Machine learning is allowed but positioned.** Ch. 4 §4.4.2 lists machine-learning prioritisation of broad, sensitive searches, and even AI chatbots for suggesting search structures, as *aids* to human-led searching and screening.

## Systematic vs scoping vs EDUINTEL

Munn et al. (2018, *BMC Medical Research Methodology*) say scoping reviews fit when the purpose is to identify knowledge gaps, scope a body of literature, clarify concepts or investigate research conduct. They add that scoping reviews still need rigorous, transparent methods and can be precursors to systematic reviews. EDUINTEL's questions (what is studied, with which designs, populations and outcomes, where the gaps are) are scoping-type questions. Its methods are automated and abstract-only, so the honest label is an **automated, abstract-level research map**, not a systematic or scoping review (see `scoping-reviews-prisma-scr.md`).

## Where automation helps and where it misleads

| Automation is defensible for | Automation is not a substitute for |
|---|---|
| Logging, counting, de-duplication by identifiers | Judging relevance in borderline cases without audit |
| Applying explicit, testable criteria (year, type, language) | Dual independent screening |
| Flagging design and reporting *cues* | Risk-of-bias judgement |
| Extracting stated N and named entities | Effect-size extraction and synthesis |
| Surfacing sentences that report findings | Deciding what the evidence shows |

## How this applies to EDUINTEL

- The methodology page (Method's deliverable) reproduces the status column of the table above. Every "Not done" row is stated plainly.
- The only human dual coding in EDUINTEL is the held-out benchmark (60–100 abstracts, κ reported). Describe it as *validation of the NLP*, not as screening.
- A random audit of automated exclusions (especially relevance criterion I6) is the cheapest way to approximate the error-catching role of dual screening. Publish the audit size and error rate.
- Words to avoid in UI and docs: "systematic review", "included studies" (use "included records"), "quality", "certainty", "evidence shows".

## Sources

- Higgins JPT, Thomas J, Chandler J, et al. (eds). *Cochrane Handbook for Systematic Reviews of Interventions* v6.5 (2024) / v6.5.1 (2025–2026). Chapters read: 3 (McKenzie et al.), 4 (Lefebvre et al.), 8 (Higgins et al.), 10 (Deeks et al.), 13 (Page et al.), 14 (Schünemann et al.), 25 (Sterne et al.). https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (and the same pattern for `chapter-03`, `-08`, `-10`, `-13`, `-14`, `-25`; via Firecrawl, since www.cochrane.org is blocked for direct fetch here). Chapters 2, 5, 7, 9, 11 and 12 were **not** read in this session and are cited only by title and role.
- Munn Z, Peters MDJ, Stern C, Tufanaru C, McArthur A, et al. (2018). Systematic review or scoping review? Guidance for authors when choosing between a systematic or scoping review approach. *BMC Medical Research Methodology* 18:143. https://doi.org/10.1186/s12874-018-0611-x (Crossref and OpenAlex abstract checked)

Verified: 2026-12-03
