# Evidence synthesis and meta-analysis prerequisites

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## Definitions

The Cochrane Handbook ch. 10 ("Analysing data and undertaking meta-analyses", Deeks, Higgins, Altman et al., last updated November 2026, v6.5.1) opens with these key points:

- "Meta-analysis is the statistical combination of results from two or more separate studies."
- Its potential advantages are more precision, answering questions no single study posed, and settling conflicting claims. But it can "mislead seriously" if study designs, within-study biases, variation across studies and reporting biases are not carefully considered.
- "Most meta-analysis methods are variations on a weighted average of the effect estimates from the different studies." The generic inverse-variance method weights each study's estimate Yᵢ by 1/SEᵢ².
- Heterogeneity "must be considered". Random-effects models allow for it but "must be interpreted carefully". Prediction intervals show between-study variation.
- Many judgements are needed, so sensitivity analyses should test the robustness of findings.

## Prerequisites (what must exist before pooling)

1. **A defined question per synthesis.** The "PICO for each synthesis" (ch. 3): which populations, interventions, comparators and outcomes are similar enough to combine. Grouping decisions should be made in advance and documented.
2. **An effect estimate per study** on a common metric, for example a standardised mean difference (Cohen's d, Hedges' g), odds or risk ratio, or correlation. The effect measure must suit the data type (dichotomous or continuous).
3. **Its precision**: a standard error, variance or confidence interval, or the data to compute it (group means, SDs and Ns; event counts).
4. **Independence or correct handling of dependence**: one estimate per study per synthesis, or methods for multiple outcomes or arms. Multiple reports of one study must be collated first (see `duplicate-detection.md`).
5. **Risk-of-bias assessment** per result, so that sensitivity analyses can exclude high-risk results (see `risk-of-bias-rob2-robins-i.md`).
6. **A heterogeneity plan**: fixed or random effects, I² or τ², pre-specified subgroup or moderator analyses. Ch. 10 warns that most reviews lack enough studies to investigate causes reliably.
7. **A reporting-bias assessment** (ch. 13): funnel plots and asymmetry tests, used with their limitations in mind.

## Worked examples from AI in education

- **Ma et al. (2014)** extracted 107 effect sizes (14,321 participants) and analysed them by type of comparison condition. The pooled ITS effect depended on the comparison: g = .42 against teacher-led large-group instruction, and no significant difference against individual human tutoring. This is why the comparison condition is a prerequisite and not a detail.
- **Kulik & Fletcher (2016)** reported that results depended strongly on whether outcomes used locally developed or standardised tests. Outcome-measure type must be coded before pooling.
- **Cheung & Slavin (2016)** analysed 645 studies from 12 reviews. Effect sizes were roughly twice as large for published, small-scale and experimenter-made-measure studies. Pooling without coding these features mixes very different evidence.

## Synthesis without meta-analysis

When effect sizes are missing or the studies are too diverse, the Handbook points to structured narrative synthesis (ch. 12, not read in this session). One thing is uncontroversial and stated in `docs/research-methodology.md` §2.11: **vote counting by statistical significance** (tallying "significant" vs "not significant") is invalid as a synthesis method, because it ignores effect size and precision.

## Why EDUINTEL cannot do this

| Prerequisite | Available from abstracts? |
|---|---|
| Effect size on a common metric | Occasionally stated ("d = 0.45"), usually not; often only p-values or adjectives |
| Standard error or CI | Rarely |
| Comparator and outcome definitions | Partially, as free text |
| Independence and study linkage | No (records ≠ studies) |
| Risk of bias | No |
| Reporting-bias assessment | No |

Sentiment scores, counts of "positive" abstracts or co-occurrence frequencies are **not** effect sizes. Averaging them is a disguised vote count with extra error.

## How this applies to EDUINTEL

- The data schema deliberately has no `effect_size`, `pooled_effect`, `quality_score` or `certainty` fields (`docs/research-methodology.md` §3). Keep it that way in `pipeline/export/`.
- If an abstract states an effect size, it may be extracted **as a quoted string with its sentence**, labelled "reported in abstract". It must never be pooled, averaged or plotted on a shared axis.
- The "evidence profile" (counts by design, N band and reported direction) carries the caption "Descriptive counts from abstracts. Not a quality or certainty rating."
- Point readers to genuine syntheses (Kulik & Fletcher, Ma et al.) for effect estimates, with their comparison conditions shown.

## Sources

- Deeks JJ, Higgins JPT, Altman DG, McKenzie JE, Veroniki AA, Simmonds M (eds). Chapter 10: Analysing data and undertaking meta-analyses (last updated November 2026). *Cochrane Handbook* v6.5.1. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10 (via Firecrawl)
- McKenzie JE, et al. Chapter 3 (Aug 2023) and Page MJ, Higgins JPT, Sterne JAC. Chapter 13 (Aug 2024). *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-03 · …/chapter-13 (via Firecrawl)
- Ma W, Adesope OO, Nesbit JC, Liu Q (2014). *Journal of Educational Psychology* 106(4):901–918. https://doi.org/10.1037/a0037123
- Kulik JA, Fletcher JD (2016). *Review of Educational Research* 86(1):42–78. https://doi.org/10.3102/0034654315581420
- Cheung ACK, Slavin RE (2016). How methodological features affect effect sizes in education. *Educational Researcher* 45(5):283–292. https://doi.org/10.3102/0013189X16656615
- All DOIs resolved via api.crossref.org, with abstracts via api.openalex.org, on 2026-12-03.

Verified: 2026-12-03
