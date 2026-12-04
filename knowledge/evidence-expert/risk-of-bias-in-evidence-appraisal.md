# Risk of bias for the evidence appraiser: bias types, direction, and what abstracts can hint at

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

This note complements `../methodology-expert/risk-of-bias-rob2-robins-i.md` (tool structure). It focuses on what each bias does to a reported finding, so the Evidence agent can ask the right "compared with what? how many?" questions, and on which faint cues an abstract may carry.

## The bias map (Cochrane RoB 2 and ROBINS-I domains)

| Bias (domain) | What goes wrong | Usual direction in education studies | Possible abstract cues (weak) |
|---|---|---|---|
| **Confounding** (ROBINS-I) | Common causes of receiving the intervention and the outcome | Often favours the intervention (motivated, better-resourced adopters) | "volunteered", "elected to use", "intact classes", "existing groups", no mention of a pre-test |
| **Selection of participants** (ROBINS-I) | Exclusions or follow-up start related to both intervention and outcome | Unpredictable | "students who completed", "active users" |
| **Randomisation process** (RoB 2) | Non-random or unconcealed allocation; baseline imbalance | Favours the intervention if allocation is predictable | "randomly assigned" alone (concealment never reported in abstracts) |
| **Classification of interventions** (ROBINS-I) | Misclassifying who received what | Often towards the null if non-differential | "usage logs", "self-reported use" |
| **Deviations from intended interventions** | Co-interventions, contamination, poor fidelity | Either way; Kulik & Fletcher found small effects in flawed ITS implementations | "implementation challenges", "teachers adapted" |
| **Missing outcome data** | Attrition related to outcome | Usually favours the intervention if strugglers drop out | "N completed the post-test" lower than the initial N |
| **Measurement of the outcome** | Assessors aware of condition; measures aligned with the intervention | Favours the intervention; Cheung & Slavin: experimenter-made measures give larger effects | "researcher-developed test", "self-reported learning", "perceived" |
| **Selection of the reported result** | Choosing among outcomes and analyses by result | Favours the intervention | Many outcomes, but only significant ones reported in the abstract |

Sources for the domains: Cochrane Handbook ch. 8 (RoB 2, Table 8.2.a) and ch. 25 (ROBINS-I, Table 25.3.a). The "usual direction" column is our reasoned expectation, supported where cited, and **not** a rule from the tools.

## Two education-specific quantities: attrition and baseline equivalence

The WWC Handbook v5.0 makes these concrete:

- **Attrition.** WWC defines **high attrition** as potential bias of at least 0.05 SD and **low attrition** as potential bias below 0.05 SD. It assesses this using overall and differential attrition boundaries (an "optimistic" or a "cautious" boundary; under v5.0 the teams conducting WWC reviews choose which boundary applies to a review).
- **Baseline equivalence.** For QEDs (and high-attrition RCTs), baseline differences in the analytic sample must be no greater than **0.25 SD**. Differences between **0.05 and 0.25 SD** require statistical adjustment. Differences of 0.05 SD or less satisfy the standard without adjustment.

Abstracts almost never report attrition rates or baseline effect sizes. A stated pre-test ("groups did not differ at pre-test") is the strongest hint they can give.

## Non-reporting bias across studies

Cochrane ch. 13 defines **non-reporting bias** as arising "when decisions about how, when or where to report results of eligible studies are influenced by the P value, magnitude or direction of the results". This concerns the *body* of evidence, not one study (see `publication-bias-small-study-effects.md`).

## Interpretive rules for the Evidence agent

1. **Bias ≠ wrong.** A high-risk result may still be right. It is less trustworthy as an estimate.
2. **Direction matters.** If every plausible bias favours the intervention, a small positive effect is weak support. A null result under the same conditions is more informative.
3. **Results, not papers.** One paper can have a low-risk achievement outcome and a high-risk self-reported attitude outcome.
4. **Unknown ≠ low.** "No information" is the default state of an abstract.

## How this applies to EDUINTEL

- The cue column feeds **reporting and design cue** tags (`nlp/classification/`). The UI phrase is "cues detected in the abstract", never "risk of bias: low/high".
- The evidence-profile spec may show the share of records with self-report-only outcomes or no stated comparison group, by dimension. These are descriptive reporting features.
- When an abstract states attrition or a baseline difference, extract the sentence verbatim. Do **not** apply WWC thresholds automatically: WWC computes them from full data, and abstract numbers are insufficient.

## Sources

- Higgins JPT, Savović J, Page MJ, Elbers RG, Sterne JAC. Chapter 8 (last updated October 2019). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-08 (via Firecrawl)
- Sterne JAC, Hernán MA, McAleenan A, Reeves BC, Higgins JPT. Chapter 25 (last updated October 2019). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-25 (via Firecrawl)
- Page MJ, Higgins JPT, Sterne JAC. Chapter 13 (last updated August 2024). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-13 (via Firecrawl)
- What Works Clearinghouse (2022). *Procedures and Standards Handbook, Version 5.0*, attrition and baseline equivalence standards. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf (via Firecrawl, pages 1–80)
- Kulik JA, Fletcher JD (2016). https://doi.org/10.3102/0034654315581420 · Cheung ACK, Slavin RE (2016). https://doi.org/10.3102/0013189X16656615

Verified: 2026-12-03
