# Risk of bias: RoB 2 and ROBINS-I, and why abstract-level NLP cannot do them

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## Risk of bias is not "quality"

Risk-of-bias tools ask whether a specific **result** is likely to be systematically wrong because of how the study was designed, conducted, analysed or reported. They are not general quality scores. They do not rate writing or importance, and they are applied per result, not per paper.

## RoB 2 (randomised trials)

Sources: Sterne et al. (2019, *BMJ* 366:l4898) and Cochrane Handbook ch. 8 (Higgins, Savović, Page, Elbers, Sterne; last updated October 2019).

- RoB 2 is "structured into a fixed set of domains of bias". Five domains: bias **arising from the randomization process**, **due to deviations from intended interventions**, **due to missing outcome data**, **in measurement of the outcome**, and **in selection of the reported result**.
- "Each assessment using the RoB 2 tool focuses on a specific result from a randomized trial."
- Within each domain, **signalling questions** elicit facts about the trial (answer options: yes, probably yes, probably no, no, no information). An algorithm proposes a domain judgement of **Low**, **Some concerns** or **High**.
- "The overall risk of bias for the result is the least favourable assessment across the domains of bias." Reviewers may override the algorithm with justification, and every answer should be justified in writing.
- The deviations domain depends on whether the review wants the effect of **assignment** (intention-to-treat) or of **adhering** to the intervention. The same trial can therefore receive different judgements for different questions.
- What the randomisation domain checks (ch. 8, Table 8.2.a): whether the allocation sequence was random, whether it was adequately concealed, and whether baseline differences suggest a problem.

## ROBINS-I (non-randomised studies of interventions)

Sources: Sterne et al. (2016, *BMJ* 355:i4919) and Cochrane Handbook ch. 25 (Sterne, Hernán, McAleenan, Reeves, Higgins; last updated October 2019).

- Assessment starts by describing a **target trial**: "a hypothetical pragmatic randomized trial of the interventions compared in the study, conducted on the same participant group and without features putting it at risk of bias".
- Review authors should **pre-specify important confounding domains and co-interventions** in the protocol, using subject-matter knowledge.
- Seven domains (ch. 25, Table 25.3.a):
  - *pre-intervention:* bias due to **confounding**; bias in **selection of participants** into the study;
  - *at intervention:* bias in **classification of interventions**;
  - *post-intervention:* bias due to **deviations from intended interventions**; due to **missing data**; in **measurement of outcomes**; in **selection of the reported result**.
- Judgements are **Low**, **Moderate**, **Serious** or **Critical**, with an option to predict the direction of bias.
- Ch. 25 defines confounding as present "when there are common causes of the choice of intervention and the outcome of interest". It notes that **residual confounding** remains when confounders are unmeasured or mismeasured.
- The chapter points to www.riskofbias.info for the full guidance and newer variants. Newer versions were not reviewed in this session.

## Education-specific parallel

The WWC Handbook v5.0 applies related ideas to education studies, such as attrition thresholds and baseline equivalence. A QED can reach at most *Meets WWC Standards With Reservations* (see `../evidence-expert/education-evidence-standards-wwc.md`).

## Why abstract-level NLP cannot perform these assessments

1. **The facts are missing.** Allocation concealment, deviations, attrition by arm, outcome-assessor blinding, pre-registered analysis plans and confounder adjustment sets are reported in methods sections, supplements and registries, if at all. CONSORT for Abstracts (Hopewell et al., 2008) recommends only a few design items in trial abstracts.
2. **Results, not papers.** Both tools judge one result for one outcome. Abstracts rarely identify which result is primary, or report all of them.
3. **Judgement, not text features.** Signalling questions such as whether a deviation was "likely to have affected the outcome" or which confounding domains matter need subject-matter reasoning and a target-trial specification.
4. **Absence of evidence.** A missing limitation sentence in an abstract tells us nothing about bias. Treating silence as "low risk" would reward selective reporting.
5. **Standard practice is dual, calibrated assessment** of full texts. A keyword rule cannot meet that standard.

## What EDUINTEL does instead

- Surfaces **design cues** ("randomly assigned", "control group", "pre-test") and **reporting cues** (N stated or not, limitation sentence present or not, self-report measures) as "design and reporting cues detected in the abstract".
- Never computes, colours or sorts by anything named "risk of bias", "quality" or "rigour".

## How this applies to EDUINTEL

- Boundary from `docs/expert-roster.md` (Method): "Must not imply risk-of-bias assessment was done". QA should grep UI strings and `site/data/*.json` keys for `bias`, `quality` and `rigor`/`rigour`, and flag any hit.
- Cue extraction rules live in `nlp/classification/` and are evaluated like any other classifier (P/R/F1 on the benchmark).
- The methodology page's "What EDUINTEL cannot tell you" box names RoB 2 and ROBINS-I explicitly and links to the tools.

## Sources

- Sterne JAC, Savović J, Page MJ, Elbers RG, et al. (2019). RoB 2: a revised tool for assessing risk of bias in randomised trials. *BMJ* 366:l4898. https://doi.org/10.1136/bmj.l4898
- Higgins JPT, Savović J, Page MJ, Elbers RG, Sterne JAC. Chapter 8: Assessing risk of bias in a randomized trial (last updated October 2019). *Cochrane Handbook* v6.5, 2024. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-08 (via Firecrawl)
- Sterne JAC, Hernán MA, Reeves BC, Savović J, et al. (2016). ROBINS-I: a tool for assessing risk of bias in non-randomised studies of interventions. *BMJ* 355:i4919. https://doi.org/10.1136/bmj.i4919
- Sterne JAC, Hernán MA, McAleenan A, Reeves BC, Higgins JPT. Chapter 25: Assessing risk of bias in a non-randomized study (last updated October 2019). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-25 (via Firecrawl)
- Hopewell S, Clarke M, Moher D, et al. (2008). CONSORT for abstracts. *PLoS Medicine* 5(1):e20. https://doi.org/10.1371/journal.pmed.0050020
- DOIs resolved via api.crossref.org on 2026-12-03.

Verified: 2026-12-03
