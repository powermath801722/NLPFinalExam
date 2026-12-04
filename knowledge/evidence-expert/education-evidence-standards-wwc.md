# Education-specific evidence standards: the What Works Clearinghouse (WWC)

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## What the WWC is

The What Works Clearinghouse is part of the U.S. Department of Education's Institute of Education Sciences (IES), National Center for Education Evaluation and Regional Assistance (NCEE). Its current rulebook is the **WWC Procedures and Standards Handbook, Version 5.0** (August 2022, revised December 2022, WWC 2022008REV). It replaced the separate Version 4.1 procedures and standards handbooks. The Handbook is public domain. It was read via Firecrawl (pages 1–80 of 234) on 2026-12-03.

## Study-level research ratings

Eligible findings receive one of three ratings (Handbook Table 3):

| Rating | Meaning (paraphrased, short quotes) |
|---|---|
| **Meets WWC Standards Without Reservations** | Highest rating, for "a strong research design that is well-executed"; the highest confidence that the intervention caused the observed effect |
| **Meets WWC Standards With Reservations** | Design limitations or execution problems mean findings "do not sufficiently rule out that something other than the intervention caused the observed effect" |
| **Does Not Meet WWC Standards** | Not accompanied by sufficient evidence that the intervention caused the effect |

The Handbook says these ratings "focus primarily on the validity of education study findings for causal inferences".

## Highest rating possible by design

| Design | Assignment (WWC wording, condensed) | Highest possible rating |
|---|---|---|
| RCT | Random assignment before the intervention begins | Without Reservations |
| Regression discontinuity (RDD) | Forcing variable (e.g. a test score) measured before the intervention | Without Reservations |
| Quasi-experimental design (QED) | Other mechanisms, e.g. teacher referral | **With Reservations** |
| Single-case design (SCD) | Researcher controls when a participant receives the intervention | Without Reservations |

RCTs and RDDs with a high risk of bias from compositional change (for example high attrition) are also capped at *With Reservations*.

## Two key standards

- **Attrition.** WWC estimates potential bias from overall and differential attrition. **High attrition** means potential bias ≥ 0.05 SD and **low attrition** < 0.05 SD. Under v5.0, review teams choose an optimistic or a cautious attrition boundary for each review.
- **Baseline equivalence.** QEDs (and high-attrition RCTs or RDDs) must show baseline equivalence on relevant covariates such as an outcome pre-test. Differences ≤ 0.05 SD satisfy the standard. Differences between 0.05 and 0.25 SD require statistical adjustment. Differences > 0.25 SD fail the standard. The Handbook notes that adjustment reduces, "but likely do[es] not eliminate", bias from group assignment.

## Intervention-level effectiveness ratings

For intervention reports, WWC combines findings that meet standards into an average effect per outcome domain. It then assigns an **effectiveness rating**, based on effect direction, statistical significance, whether samples are large and multisite, and the study ratings: **strong evidence (Tier 1)**, **moderate evidence (Tier 2)**, **promising evidence (Tier 3)**, **uncertain effects** or **negative effects**. Practice guides rate recommendations Tier 1–3, or note when evidence only "demonstrates a rationale" (Tier 4).

WWC also distinguishes its ratings from the broader IES **Standards for Excellence in Education Research** (preregistration, documentation of the intervention and counterfactual, sample description, cost reporting).

## Relation to other frameworks

| | Unit rated | Inputs | EDUINTEL can replicate? |
|---|---|---|---|
| WWC study rating | A finding | Full study: design, attrition, baseline equivalence, outcome measures | No |
| WWC effectiveness tier | Intervention × outcome domain | Pooled findings meeting standards | No |
| RoB 2 / ROBINS-I | A result | Full text, signalling questions | No |
| GRADE | Body of evidence per outcome | Pooled estimate plus five domains | No |

All of them need full-text information and numerical results. The WWC adds education-specific thresholds (0.05 and 0.25 SD), which make it the most relevant benchmark for the claims EDUINTEL users will want to make.

## Using WWC information legitimately

- **ERIC field.** `docs/academic-datasets.md` records that ERIC exposes WWC-related information (`ieswwcreviewed`) on records reviewed by the WWC. Where present, it is an **external expert rating** that EDUINTEL may display *as such*, with its source and date. It must not be extrapolated to other records.
- **Linking.** For dimensions with WWC intervention reports or practice guides, link to them as "external evidence reviews".
- **Vocabulary.** "Strong evidence", "moderate evidence" and "promising evidence" are WWC terms with defined meanings. EDUINTEL must not use them for its own outputs.

## How this applies to EDUINTEL

- The design classifier's labels (RCT, RDD or "regression discontinuity" cue, quasi-experimental) may be explained with WWC definitions on the methodology page, but the **WWC rating cap must not be shown** per record as if we had assessed it.
- When an abstract reports a pre-test difference or attrition, extract the sentence verbatim. Do not apply the 0.05/0.25 SD thresholds, because abstracts rarely give the necessary statistics.
- The evidence profile's design facet can include a note: "Education standards bodies (WWC) treat RCTs and RDDs as able to meet standards without reservations, and QEDs at most with reservations. EDUINTEL has not assessed any record against these standards."

## Sources

- What Works Clearinghouse (2022). *What Works Clearinghouse procedures and standards handbook, version 5.0* (WWC 2022008REV). U.S. Department of Education, IES, NCEE. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf (via Firecrawl; pages 1–80 of 234 read: Table 3, design table, attrition definitions, baseline-equivalence thresholds, effectiveness ratings)
- WWC Handbooks page: https://ies.ed.gov/ncee/wwc/Handbooks · Summary of changes in v5.0: https://ies.ed.gov/ncee/wwc/Docs/referenceresources/Final_HandbookSummary-v5-0-508.pdf (search excerpts via Firecrawl)
- Project doc: `docs/academic-datasets.md` (ERIC fields)

Verified: 2026-12-03
