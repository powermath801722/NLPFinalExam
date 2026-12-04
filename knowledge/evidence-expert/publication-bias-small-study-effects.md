# Publication bias and small-study effects

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## Concepts

- **Non-reporting bias** (Cochrane ch. 13, Page, Higgins & Sterne, last updated August 2024) arises "when decisions about how, when or where to report results of eligible studies are influenced by the P value, magnitude or direction of the results". It covers whole studies going unpublished (**publication bias**) and selective reporting of results within published studies. The chapter says there is "convincing evidence" for several types, and that available evidence then "differs systematically from missing evidence".
- **Small-study effects** is the tendency of smaller studies to report larger effects. Publication bias is one possible cause, but not the only one. Sterne et al. (2011) stress that funnel-plot asymmetry has "a number of other possible causes", and Cheung & Slavin (below) show that design and measurement features also go with larger effects.

## Education evidence: Cheung & Slavin (2016)

Cheung & Slavin (2016, *Educational Researcher* 45(5):283–292) analysed **645 studies from 12 reviews** of evaluations of preschool, reading, mathematics and science programmes. Effect sizes were "roughly twice as large" for:

- **published articles** compared with unpublished documents;
- **small-scale trials** compared with large-scale studies;
- **experimenter-made measures** compared with independent measures.

Effect sizes were also significantly higher in **quasi-experiments than in randomized experiments**. These effects held in regression analyses controlling for all the other factors. For AI in education, where many studies are small, single-course, researcher-measured and quasi-experimental, the implication is direct: a typical published effect is probably an overestimate.

Kraft (2020, *Educational Researcher* 49(4):241–253) adds an interpretive point. Cohen's conventional benchmarks are misleading for education interventions, because effects that are "small" by Cohen's standards "are large relative to the impacts of most field-based interventions". Kraft proposes empirical benchmarks for causal studies with standardised achievement outcomes that account for study features, costs and scalability. A large effect from a small, researcher-measured study should therefore be met with more suspicion, not more enthusiasm.

## Detecting it, and why EDUINTEL cannot

- **Funnel plots and Egger's test.** Egger et al. (1997, *BMJ* 315:629–634) introduced a regression test of funnel-plot asymmetry (standard normal deviates regressed on precision). It needs effect sizes and standard errors for each study, and the authors caution that its power is limited when a meta-analysis rests on a few small trials.
- **Asymmetry is not proof.** Sterne et al. (2011, *BMJ* 343:d4002): "Funnel plot asymmetry should not be equated with publication bias, because it has a number of other possible causes". They describe how to interpret asymmetry and choose tests. Cochrane ch. 13 agrees: funnel plots "have well-documented limitations", and asymmetry should prompt a search for its source.
- **Better than funnel plots:** checking protocols and registries for unreported outcomes (ch. 13).
- **Context:** Ioannidis (2005, *PLoS Medicine*) argued that a finding is less likely to be true when studies are smaller, effect sizes smaller, designs, outcomes and analyses more flexible, and when "more teams are involved in a scientific field in chase of statistical significance". That description fits the rapid post-2023 growth of GenAI-in-education studies.

EDUINTEL has neither effect sizes with standard errors nor registries, so it **cannot test for publication bias** (`docs/research-methodology.md` §2.11).

## What EDUINTEL can say

1. **The corpus is a filtered sample.** It is published, indexed, English-language and abstract-available. Its tone partly measures *what gets published*.
2. **Descriptive proxies, clearly labelled:** distribution of stated N (small vs large) by reported direction; share of records with researcher-made or self-report measures; share of designs that are quasi-experimental. These describe the *reporting landscape* and support Cheung & Slavin-style caution. They are not bias estimates.
3. **"Positive findings dominate" is expected, not informative.** A chart showing mostly positive abstracts must carry the caption that positive results are more likely to be published.

## How this applies to EDUINTEL

- The evidence profile includes N bands (<30, 30–99, 100–499, ≥500, not stated) crossed with reported direction. The caption cites Cheung & Slavin and says "Smaller and published studies tend to report larger effects. This chart shows reporting patterns, not bias estimates."
- Never compute or display a funnel plot, a "publication bias score" or an asymmetry test.
- The Evidence agent's validity audit checks that no headline (for example "AI improves learning in 78% of studies") appears anywhere. That would be a vote count over a biased sample.

## Sources

- Page MJ, Higgins JPT, Sterne JAC. Chapter 13: Assessing risk of bias due to missing evidence in a meta-analysis (last updated August 2024). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-13 (via Firecrawl)
- Cheung ACK, Slavin RE (2016). How methodological features affect effect sizes in education. *Educational Researcher* 45(5):283–292. https://doi.org/10.3102/0013189X16656615 (Crossref and OpenAlex abstract checked)
- Kraft MA (2020). Interpreting effect sizes of education interventions. *Educational Researcher* 49(4):241–253. https://doi.org/10.3102/0013189X20912798 (Crossref and OpenAlex abstract checked)
- Egger M, Davey Smith G, Schneider M, Minder C (1997). Bias in meta-analysis detected by a simple, graphical test. *BMJ* 315(7109):629–634. https://doi.org/10.1136/bmj.315.7109.629
- Sterne JAC, Sutton AJ, Ioannidis JPA, Terrin N, Jones DR, et al. (2011). Recommendations for examining and interpreting funnel plot asymmetry in meta-analyses of randomised controlled trials. *BMJ* 343:d4002. https://doi.org/10.1136/bmj.d4002 (Crossref and OpenAlex abstract checked)
- Ioannidis JPA (2005). Why most published research findings are false. *PLoS Medicine* 2(8):e124. https://doi.org/10.1371/journal.pmed.0020124

Verified: 2026-12-03
