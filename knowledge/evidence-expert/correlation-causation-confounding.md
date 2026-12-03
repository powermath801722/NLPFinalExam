# Correlation vs causation, and confounding

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## The core distinction

An **association** says that X and Y vary together in the data. A **causal effect** says what would happen to Y if X were changed. Most of the AI-in-education literature (surveys of ChatGPT use, technology-acceptance models, learning-analytics correlations) measures associations. Its abstracts often describe them with causal verbs.

## Confounding (definitions from verified sources)

- The Cochrane Handbook ch. 25 (Sterne, Hernán et al.): confounding occurs "when there are common causes of the choice of intervention and the outcome of interest". In that case the association differs from the causal effect, and the difference is **confounding bias**. Confounding can be addressed by design (restriction, randomisation) or by statistical adjustment. In practice **residual confounding** remains when a confounding domain is unmeasured, mismeasured or mis-modelled.
- Randomisation (ch. 25 §25.2) avoids the influence of known *and unknown* prognostic factors. That is why randomised trials, if unbiased, estimate causal effects.
- Hernán & Robins, *Causal Inference: What If* (Chapman & Hall/CRC, 2020; free, continually revised PDF on the authors' site), is the standard text on counterfactual reasoning, confounding, selection bias, directed acyclic graphs and **target-trial emulation**. The target-trial idea also anchors ROBINS-I.
- Hernán (2018, *AJPH*, "The C-Word") argues that authors and editors often avoid saying "causal" and present causal estimates as associational. Being explicit about the causal goal reduces ambiguity in the question, errors in the analysis and "excesses in the interpretation of the results". The lesson cuts both ways. Hiding causal intent behind "association" language is also a problem. What matters is whether the design and analysis can support the causal question.

## Typical confounders in AI-in-education studies

| Claim | Plausible common causes |
|---|---|
| Students who use ChatGPT more have higher grades | Prior achievement, motivation, digital access, course type |
| Schools adopting adaptive platforms improved scores | Funding, leadership, concurrent reforms, teacher selection |
| Learners with high tutor engagement learned more | Conscientiousness, prior knowledge, time on task |
| Positive attitude predicts intention to use AI (TAM/UTAUT) | Common-method variance (same survey), social desirability |

Novelty effects, teacher enthusiasm and differential attrition can also mimic causal effects in non-randomised comparisons.

## How causal language travels

Sumner et al. (2014, *BMJ*) studied 462 university press releases, their papers and 668 news stories. 33% of press releases contained causal statements drawn from correlational research that went beyond the paper. When a press release exaggerated this way, 81% of the related news stories did too, against 18% when it did not. Exaggeration can therefore start close to the source. Abstracts are one step earlier still (see `causal-language-and-spin.md`).

## Design-to-claim compatibility (EDUINTEL rule set)

| Design (from the classifier) | Causal wording ("improved", "led to", "effect of X on Y") | Associational wording ("associated", "predicted", "related") |
|---|---|---|
| RCT | Compatible, for the tested population, comparison and outcome | Fine |
| Quasi-experimental with comparison | Compatible with caveats (confounding possible) | Fine |
| One-group pre/post | **Flag**: no counterfactual | Fine |
| Correlational, survey, SEM | **Flag**: "causal wording in a non-experimental design" | Fine |
| Qualitative | **Flag** if prevalence or effect is implied | Fine |
| Review or meta-analysis | Depends on the included designs; label as "reported by review" | Fine |
| Unclassified | **Flag** (cannot check) | Fine |

The flag is a **reading cue, not a verdict**. Some observational designs (well-conducted regression discontinuity, credible natural experiments) can support causal inference, and the WWC rates RDDs on a par with RCTs. Our classifier cannot judge execution.

## Linguistic cues (for `nlp/classification/` claims rules)

- **Causal:** improve(d), increase(d), enhance(d), reduce(d), lead(s) to, result(s) in, cause(s), effect of … on, impact of … on, contribute(s) to, boost(ed), foster(ed).
- **Associational:** associated with, correlated with, related to, predicted, linked to, relationship between, was a significant predictor.
- **Traps:** "significant effect" in SEM path language (statistical, not causal). "Influence" and "impact" used loosely. Nominalisations ("the improvement in…"). Negated causal claims ("did not improve"). Hedged causal claims ("may enhance"), which keep the causal flag but get the hedge tag.

## How this applies to EDUINTEL

- The claim layer gives each finding or interpretation sentence a `verb_class` (causal, associational, descriptive). It is combined with `design_primary` to compute the flag above. Both tags carry the matched spans so the UI can show *why*.
- Co-occurrence graphs and topic trends are associations about the **literature**, not about learning. Caption: "Co-occurrence is not causation" (fixed project stance).
- Benchmark evaluation must include hard negatives (SEM "effects", negations, hedges) so precision is not overstated.

## Sources

- Sterne JAC, Hernán MA, McAleenan A, Reeves BC, Higgins JPT. Chapter 25 (last updated October 2019), §25.2–25.2.1. *Cochrane Handbook* v6.5. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-25 (via Firecrawl)
- Hernán MA, Robins JM (2020). *Causal Inference: What If*. Boca Raton: Chapman & Hall/CRC. Book page and free PDF: https://miguelhernan.org/whatifbook (via Firecrawl; book page and citation verified, book text not re-read in this session)
- Hernán MA (2018). The C-word: scientific euphemisms do not improve causal inference from observational data. *American Journal of Public Health* 108(5):616–619. https://doi.org/10.2105/AJPH.2018.304337 (Crossref and OpenAlex abstract checked)
- Sumner P, Vivian-Griffiths S, Boivin J, Williams A, Venetis CA, et al. (2014). The association between exaggeration in health related science news and academic press releases: retrospective observational study. *BMJ* 349:g7015. https://doi.org/10.1136/bmj.g7015 (Crossref and OpenAlex abstract checked)
- What Works Clearinghouse (2022). *Procedures and Standards Handbook, Version 5.0*. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf (via Firecrawl)
- Project doc: `docs/research-methodology.md` §2.9

Verified: 2026-12-03
