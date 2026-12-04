# Evidence certainty: the GRADE approach (and why EDUINTEL must not imitate it)

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## What GRADE rates

GRADE (Grading of Recommendations Assessment, Development and Evaluation) rates the **certainty of a body of evidence for one outcome**, not the quality of a single study or a paper. Guyatt et al. (2008, *BMJ* 336:924–926) introduced it to a wide audience, noting that guidelines were "inconsistent in how they rate the quality of evidence and the strength of recommendations" and that GRADE was "increasingly being adopted by organisations worldwide". Cochrane has adopted it (Handbook ch. 14, Schünemann et al., last updated August 2023).

## The four levels

Cochrane ch. 14: "four levels of the certainty for a body of evidence for a given outcome: **high, moderate, low and very low**". In Summary of findings tables they are shown as ⊕⊕⊕⊕, ⊕⊕⊕◯, ⊕⊕◯◯ and ⊕◯◯◯.

## Starting point

- A body of evidence from **randomized trials** begins as **high** certainty.
- A body of evidence from **non-randomized studies (NRSI)** begins as **low**, "the result of the potential bias induced by the lack of randomization (i.e. confounding and selection bias)".
- If NRSI are assessed with **ROBINS-I**, which covers bias from lack of randomisation, they may start at high. Ch. 14 notes that sound NRSI are still generally rated low certainty even with ROBINS-I.

## Five domains for rating down

Ch. 14 §14.2.2: **risk of bias**, **inconsistency**, **indirectness**, **imprecision** and **publication bias**. Each concern is classified as "serious" (down one level) or "very serious" (down two). For NRSI assessed with ROBINS-I, three levels down is "extremely serious".

| Domain | Question it asks (paraphrased) | Needs |
|---|---|---|
| Risk of bias | Do limitations of the contributing studies undermine the estimate? | RoB 2 / ROBINS-I per result |
| Inconsistency | Do effect estimates vary unexplainably? | Effect sizes, CIs, I² (see `conflicting-results-heterogeneity.md`) |
| Indirectness | Do the population, intervention, comparator or outcome differ from the question? | Detailed PICO of each study |
| Imprecision | Is the confidence interval wide, or the sample or event count small? | Pooled estimate and CI |
| Publication bias | Are results likely missing selectively? | Search completeness, funnel analysis, registries (see `publication-bias-small-study-effects.md`) |

## Three domains for rating up

Ch. 14, Figure 14.2.a. "Usually applicable to non-randomized studies only (but exceptions exist)":

1. **Large effect** (the table guidance mentions reporting whether the relative effect is >2 or >5);
2. **Dose-response** gradient;
3. **All plausible confounding and bias** would reduce a demonstrated effect, or would suggest a spurious effect if none was observed.

Ch. 14 also requires all up- and downgrading to be justified and documented (MECIR expectation listed in the chapter).

## What GRADE requires that EDUINTEL lacks

Every GRADE step presupposes a defined outcome, a pooled or summarised effect with a confidence interval, risk-of-bias assessments of the contributing results, and a judgement about indirectness against a specific question. EDUINTEL has abstracts, design cues, stated Ns and finding sentences. **None of the five downgrading domains can be assessed from that.** Upgrading needs effect magnitudes and dose-response data that abstracts rarely provide.

## Education counterpart

The WWC (Handbook v5.0) gives intervention-level **effectiveness ratings** (strong evidence, Tier 1; moderate, Tier 2; promising, Tier 3; uncertain effects; negative effects). They are based on effect direction, significance, sample size and multisite samples, and the study ratings. They are also computed from full study reviews, not abstracts (see `education-evidence-standards-wwc.md`).

## How this applies to EDUINTEL

- **No GRADE-like labels anywhere**: no "high/moderate/low certainty", no "strong evidence", no ⊕ symbols, no traffic-light colours implying certainty (`docs/research-methodology.md` §2.11; the fixed stance "No single evidence score").
- The permitted substitute is the **evidence profile**: counts by design, N band, paradigm and reported direction. Caption: "Descriptive counts from abstracts. Not a quality or certainty rating."
- The Evidence agent may explain GRADE on the methodology page, as *what a full review would do*, and link to genuine GRADE-rated syntheses where they exist.
- QA should search `site/` for the strings "certainty", "strong evidence", "high quality" and "GRADE" outside the methodology page.

## Sources

- Schünemann HJ, Higgins JPT, Vist GE, Glasziou P, Akl EA, Skoetz N, Guyatt GH. Chapter 14: Completing 'Summary of findings' tables and grading the certainty of the evidence (last updated August 2023). *Cochrane Handbook* v6.5, 2024. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14 (via Firecrawl)
- Guyatt GH, Oxman AD, Vist GE, Kunz R, Falck-Ytter Y, et al. (2008). GRADE: an emerging consensus on rating quality of evidence and strength of recommendations. *BMJ* 336(7650):924–926. https://doi.org/10.1136/bmj.39489.470347.AD (Crossref and OpenAlex abstract checked)
- Balshem H, Helfand M, Schünemann HJ, Oxman AD, et al. (2011). GRADE guidelines: 3. Rating the quality of evidence. *J Clin Epidemiol* 64(4):401–406. https://doi.org/10.1016/j.jclinepi.2010.07.015 (Crossref metadata checked; no abstract available, cited as background only)
- What Works Clearinghouse (2022). *Procedures and Standards Handbook, Version 5.0*. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf (via Firecrawl)

Verified: 2026-12-03
