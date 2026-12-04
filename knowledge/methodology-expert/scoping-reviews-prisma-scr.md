# Scoping reviews and PRISMA-ScR: the closest established relative of EDUINTEL

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## What a scoping review is

- **Arksey & O'Malley (2005, *International Journal of Social Research Methodology* 8(1):19–32)** proposed the first methodological framework for scoping studies. It is commonly summarised as five stages (research question; identifying studies; study selection; charting the data; collating, summarising and reporting) plus an optional consultation stage. The paper is cited here as the origin of the framework. Only its metadata were re-checked in this session, so the stage list is given as the common summary, not a quotation.
- **Tricco et al. (2018, *Annals of Internal Medicine* 169(7):467–473)**, which introduced PRISMA-ScR, describes scoping reviews as a type of knowledge synthesis that follows "a systematic approach to map evidence on a topic and identify main concepts, theories, sources, and knowledge gaps". It notes that their methodological and reporting quality "need improvement".
- **Munn et al. (2018, *BMC Medical Research Methodology* 18:143)** give the indications for a scoping review: to identify knowledge gaps, scope a body of literature, clarify concepts or investigate research conduct. They add that scoping reviews "still require rigorous and transparent methods" and can be precursors to systematic reviews.

## PRISMA-ScR

- Developed by a 24-member expert panel and 2 research leads following EQUATOR Network guidance. The final checklist has **20 essential reporting items and 2 optional items** (Tricco et al., 2018; the PRISMA-ScR page agrees).
- The checklist PDF (fillable version, 11 Sept 2019) numbers 22 items: 1 title; 2 structured summary; 3 rationale (including why a scoping approach fits); 4 objectives; 5 protocol and registration; 6 eligibility criteria; 7 information sources; 8 search (full strategy for **at least one** database); 9 selection of sources of evidence; 10 data charting process; 11 data items; 12 critical appraisal of individual sources; 13 synthesis of results; 14 selection of sources (results, ideally with a flow diagram); 15 characteristics of sources; 16 critical appraisal within sources; 17 results of individual sources; 18 synthesis of results; 19 summary of evidence; 20 limitations; 21 conclusions; 22 funding.
- Items 12 and 16 begin "If done". These are the critical-appraisal items, consistent with scoping reviews usually not appraising quality. The checklist uses "critical appraisal" rather than "risk of bias" so that it covers qualitative research, expert opinion and policy documents.
- PRISMA-ScR uses "sources of evidence" rather than "studies", which fits maps that include policy documents, position papers and conceptual work.

## Systematic vs scoping vs EDUINTEL

| Feature | Systematic review | Scoping review | EDUINTEL |
|---|---|---|---|
| Question | Focused (e.g. effect of X on Y) | Broad (what exists, gaps, concepts) | Broad, 18 categories (taxonomy v1.0) |
| Protocol | Pre-registered | Recommended | Criteria fixed in code; no registration |
| Search | Comprehensive, multi-database | Comprehensive within scope | Two APIs, English only, capped |
| Selection | Dual, independent | Usually dual | Automated rules plus audit sample |
| Data | Full-text extraction | "Charting" of key features | NLP extraction from abstracts |
| Appraisal | Required (RoB) | Usually not | Not done |
| Synthesis | Meta-analysis or structured narrative | Descriptive mapping | Descriptive counts, topics, networks |
| Output | Effect and certainty | Map and gaps | Map and "potential gaps requiring human verification" |

EDUINTEL shares the **purpose** of a scoping review (mapping, finding gaps) and the **descriptive output**. It lacks the **human processes** (dual selection, full-text charting, consultation). It should borrow PRISMA-ScR's reporting discipline without claiming to *be* a scoping review.

## Charting and EDUINTEL's extracted fields

Scoping-review "data charting" corresponds to our extracted fields: year, country (from affiliations), education level and population, AI system, outcome, design cues, stated N, dimension labels. The difference is that charting is done by trained humans reading the source. Ours is done by NLP on abstracts, with error rates measured only on the benchmark.

## How this applies to EDUINTEL

- Recommended self-description for the About page: *"An automated, abstract-level research map of AI-in-education literature, informed by scoping-review methods (PRISMA-ScR) but not itself a scoping or systematic review."*
- Use the PRISMA-ScR items as a **reporting checklist** for the methodology page and `reports/research-analysis.md`. Mark each item reported, adapted (explain) or not applicable.
- "Gaps" must keep the project's wording: "potential gaps requiring human verification". Scoping reviews identify gaps with human judgement. Our gap cells are low-count cells of an automated classification.
- A scoping-style "consultation" step can be approximated by asking a domain expert to review the taxonomy (`data/metadata/taxonomy.json`) before the final build. Document it if done.

## Sources

- Tricco AC, Lillie E, Zarin W, O'Brien KK, Colquhoun H, et al. (2018). PRISMA Extension for Scoping Reviews (PRISMA-ScR): Checklist and Explanation. *Annals of Internal Medicine* 169(7):467–473. https://doi.org/10.7326/M18-0850 (Crossref and OpenAlex abstract checked)
- PRISMA-ScR page: https://www.prisma-statement.org/scoping (curl) · Checklist PDF: https://www.prisma-statement.org/s/PRISMA-ScR-Fillable-Checklist_11Sept2019.pdf (via Firecrawl)
- Arksey H, O'Malley L (2005). Scoping studies: towards a methodological framework. *International Journal of Social Research Methodology* 8(1):19–32. https://doi.org/10.1080/1364557032000119616 (Crossref metadata checked)
- Munn Z, Peters MDJ, Stern C, Tufanaru C, McArthur A, et al. (2018). *BMC Medical Research Methodology* 18:143. https://doi.org/10.1186/s12874-018-0611-x (Crossref and OpenAlex abstract checked)
- Project doc: `docs/research-methodology.md` §2.1

Verified: 2026-12-03
