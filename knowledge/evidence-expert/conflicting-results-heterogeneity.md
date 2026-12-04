# Conflicting results and heterogeneity

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## Conflict is normal

Studies of "the same" AI intervention differ in population, comparator, outcome measure, dose, implementation and design. Different results are therefore expected. The Evidence agent must neither hide conflict (averaging it away) nor overstate it ("the evidence is contradictory" when the studies answer different questions).

## Heterogeneity in formal synthesis (Cochrane ch. 10 and Higgins et al. 2003)

- **Statistical heterogeneity** is variation in true effects across studies beyond chance. Cochrane ch. 10 (last updated November 2026) says it "must be considered". Most reviews do not have enough studies to investigate its causes reliably.
- **Visual check:** poor overlap of confidence intervals generally indicates heterogeneity.
- **Chi² test:** low power with few or small studies. A non-significant result "must not be taken as evidence of no heterogeneity".
- **I²:** Higgins, Thompson, Deeks & Altman (2003, *BMJ* 327:557–560, "Measuring inconsistency in meta-analyses") introduced I² to help readers assess consistency. Cochrane ch. 10 gives a **rough** guide while warning that thresholds "can be misleading":
  - 0–40%: might not be important;
  - 30–60%: may represent moderate heterogeneity;
  - 50–90%: may represent substantial heterogeneity;
  - 75–100%: considerable heterogeneity.
  The importance depends on the magnitude and direction of effects and on the strength of evidence for heterogeneity. I² is very uncertain when there are few studies.
- **Responses:** check the data first (extraction errors cause apparent heterogeneity), explore it with pre-specified subgroups or meta-regression, use random-effects models with care, and present prediction intervals.
- In GRADE, unexplained **inconsistency** is one of five reasons to downgrade certainty (see `grade-evidence-certainty.md`).

## Explaining conflict: the usual suspects in AI-in-education research

| Source of difference | Example from verified reviews |
|---|---|
| **Comparator** | Ma et al. (2014): ITS g = .42 vs teacher-led large-group instruction, but no significant difference vs individual human tutoring (g = −.11) |
| **Outcome measure** | Kulik & Fletcher (2016): improvement depended strongly on locally developed vs standardised tests |
| **Design and scale** | Cheung & Slavin (2016): larger effects in quasi-experiments, small trials and published studies |
| **Implementation** | Kulik & Fletcher: small effects in evaluations with flawed ITS implementations |
| **Received wisdom vs data** | VanLehn (2011): human tutoring d = 0.79 rather than the commonly believed 2.0 |
| Population, level, subject, duration | Moderators routinely examined in meta-analyses (e.g. Ma et al. found positive effects across levels and domains) |

Before calling findings "conflicting", ask: same population? same comparator? same outcome construct and measure? same design? If any differ, the honest description is "different findings under different conditions".

## Invalid ways to resolve conflict

- **Vote counting** by significance or direction ignores effect size and precision. A "62% positive" summary is not evidence (`docs/research-methodology.md` §2.11).
- **Averaging sentiment** across abstracts measures rhetoric, not effects.
- **Picking the most cited.** Citation counts measure attention. The retracted Wang & Fan (2025) meta-analysis had 806 OpenAlex citations on 2026-12-03 (`retractions.md`).

## EDUINTEL's conflict view (design)

1. Group records by dimension, then by outcome construct (LEARNING_OUTCOME entity) and comparator (when detected).
2. Within a group, list **finding sentences** whose reported direction differs (positive, null, negative, mixed), **side by side**. Each carries design label and confidence, N with unit, population, comparator text and year.
3. No netting, no totals across directions, no winner.
4. Caption: "Findings reported in both directions. Differences in comparator, outcome measure, design and context may explain them. This view does not weigh evidence."
5. Direction is derived from finding sentences with negation and hedging handled. "Did not significantly improve" is null, not positive.

## How this applies to EDUINTEL

- Direction classification is a separate, evaluated classifier (P/R/F1 per class on the benchmark), not a VADER threshold. VADER is exploratory and sentence-level only.
- The gap and conflict outputs are labelled "potential, requiring human verification".
- The schema records `comparator_text` and `outcome_measure_type` (standardised, researcher-made, self-report, not stated) when detectable. These are exactly the moderators the verified reviews show matter.

## Sources

- Deeks JJ, Higgins JPT, Altman DG, et al. (eds). Chapter 10 (last updated November 2026), §10.10. *Cochrane Handbook* v6.5.1. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10 (via Firecrawl)
- Higgins JPT, Thompson SG, Deeks JJ, Altman DG (2003). Measuring inconsistency in meta-analyses. *BMJ* 327(7414):557–560. https://doi.org/10.1136/bmj.327.7414.557 (Crossref and OpenAlex abstract checked)
- Ma W, et al. (2014). https://doi.org/10.1037/a0037123 · Kulik JA, Fletcher JD (2016). https://doi.org/10.3102/0034654315581420 · VanLehn K (2011). https://doi.org/10.1080/00461520.2011.611369 · Cheung ACK, Slavin RE (2016). https://doi.org/10.3102/0013189X16656615 (abstracts via OpenAlex)
- Project doc: `docs/research-methodology.md` §2.11

Verified: 2026-12-03
