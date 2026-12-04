# Inclusion and exclusion criteria: PICO/PICOS framing and EDUINTEL's automated rules

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## What the guidance says

**Pre-specification.** The Cochrane Handbook ch. 3 (McKenzie et al., last updated August 2023) says that what distinguishes a systematic review from a narrative review is that authors "pre-specify criteria for including and excluding studies". Decisions about inclusion and grouping should be documented and justified in the protocol.

**PICO.** The scope of a review is defined by the Population, Intervention(s), Comparator(s) and Outcomes. The population, intervention and comparison, plus the types of study, "form the basis of the pre-specified eligibility criteria". Chapter 3 separates three uses: the **review PICO** (eligibility), the **PICO for each synthesis**, and the **PICO of the included studies** (what was actually done). Chapter 4 (§4.4.2) cites Richardson et al. (1995, *ACP Journal Club*, "The well-built clinical question: a key to evidence-based decisions") for PICO.

**Outcomes are rarely eligibility criteria.** Chapter 3: "It is rare to use outcomes as eligibility criteria". Studies should be included whether or not they report outcome data, though they may be excluded if they did not *measure* the outcomes of interest. Chapter 4 (MECIR C40) repeats this, because excluding by reporting creates selective-outcome-reporting bias.

**Study design criteria** should be defined by features, not labels, and justified (MECIR C9, C11).

**Publication status and language.** MECIR C12 says include studies "irrespective of their publication status, unless exclusion is explicitly justified", because unpublished studies can reduce publication bias. Chapter 3 §3.4 asks authors to consider bias and equity before restricting to one language (usually English).

**PICOS and alternatives.** Methley et al. (2014, *BMC Health Services Research*) compared PICO, a modified PICO with added qualitative search terms (PICOS), and SPIDER (a tool for qualitative research) across MEDLINE, Embase and CINAHL. PICO was the most sensitive. SPIDER was the most specific but risked missing relevant papers. They recommend PICO for fully comprehensive searches and PICOS where time and resources are limited. Cochrane ch. 4 adds that PICO is generally unsuitable for questions about diagnostic accuracy, prognosis, qualitative data or methods.

## Translating PICO to AI in education

| Element | EDUINTEL meaning | Operationalisation |
|---|---|---|
| P: population | Learners, teachers, institutions at any education level | Education-block terms; spaCy POPULATION entity (facet, not filter) |
| I: intervention / exposure | Any AI system or AI-supported practice | AI-block terms; AI_SYSTEM / EDU_TECH entities |
| C: comparator | Rarely stated in abstracts | **Not** a criterion; recorded when detected |
| O: outcomes | Learning, engagement, integrity, equity, etc. | **Not** a criterion (Cochrane ch. 3); LEARNING_OUTCOME is a facet |
| S: study type | Research documents of any design, including conceptual | Document type filter only; design is a facet, not an eligibility rule |

EDUINTEL is a map, not an effectiveness review, so it deliberately has broad P and I criteria and **no C, O or design restrictions**. That matches scoping-review practice (see `scoping-reviews-prisma-scr.md`).

## EDUINTEL's criteria (from `docs/research-methodology.md` §2.4)

| # | Include if | Exclude if | Note |
|---|---|---|---|
| I1 | Abstract ≥ 50 words | No or short abstract | Practical; biases against venues without abstracts |
| I2 | Year in the window | Outside the window | — |
| I3 | English | Non-English | **Known bias**; contrary to Cochrane advice; logged |
| I4 | Research document types | Errata, notices, paratext, datasets | Preprints flagged, not excluded |
| I5 | AI term and education term in title/abstract | Keyword-only match | — |
| I6 | AI is central (title, or ≥ 2 abstract mentions) | AI mentioned in passing | Threshold τ to be tuned; borderline flagged |
| I7 | Not retracted | `is_retracted = true` | **Removed before screening** and counted (ADR-0003); requires `include_pulled=true` to count them (OpenAlex) |
| I8 | Not a duplicate | Duplicate | See `duplicate-detection.md` |

**First failing criterion** is stored as `exclusion_reason`, which feeds the flow diagram.

## Good criteria are…

1. **Operational.** Each rule maps to fields or text patterns and can be unit-tested.
2. **Ordered.** The evaluation order is fixed so that exclusion reasons are reproducible.
3. **Logged.** Every record carries its status and reason.
4. **Audited.** A random sample of excluded records (especially I5/I6 borderline cases) is checked by a person. The false-exclusion rate is reported.
5. **Honest about bias.** Language, abstract-length and document-type exclusions are named as limitations.

## How this applies to EDUINTEL

- Deliverable `data/metadata/inclusion_criteria.json` holds each criterion's ID, description, field or pattern, threshold and order. `pipeline/build.py` reads it rather than hard-coding the rules.
- Tests in `tests/unit/` should include a fixture record for each criterion (pass, fail and borderline).
- The I6 threshold τ is tuned on a labelled relevance sample, and its precision and recall are reported on the methodology page.
- Outcomes and comparators are extracted as facets for the map. Their absence must never exclude a record.

## Sources

- McKenzie JE, Brennan SE, Ryan RE, Thomson HJ, Johnston RV, Thomas J. Chapter 3 (last updated August 2023). *Cochrane Handbook* v6.5, 2024. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-03 (via Firecrawl)
- Lefebvre C, et al. Chapter 4 (last updated March 2025), §4.4.2 and MECIR C40. *Cochrane Handbook* v6.5.1. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (via Firecrawl)
- Richardson WS, et al. (1995). The well-built clinical question: a key to evidence-based decisions. *ACP Journal Club* 123(3):A12. https://doi.org/10.7326/ACPJC-1995-123-3-A12 (Crossref confirms title, venue and year; Crossref lists no authors, so the first author is taken from the Cochrane ch. 4 reference "Richardson et al 1995")
- Methley AM, Campbell S, Chew-Graham C, McNally R, et al. (2014). PICO, PICOS and SPIDER: a comparison study of specificity and sensitivity in three search tools for qualitative systematic reviews. *BMC Health Services Research* 14:579. https://doi.org/10.1186/s12913-014-0579-0 (Crossref and OpenAlex abstract checked)
- Project doc: `docs/research-methodology.md` §2.4

Verified: 2026-12-03
