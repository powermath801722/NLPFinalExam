# Study designs and their textual cues in abstracts

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## Principle: classify by design features, not design labels

The Cochrane Handbook (ch. 3, MECIR C9, mandatory) asks review authors to define eligible designs "with a focus on features of a study's design rather than design labels". Labels are ambiguous. Its examples: "double blind" may not say who was blinded, and a "prospective" study may be prospective only in part. The same applies to education abstracts. "Experiment" often means a non-randomised comparison of intact classes, and "case study" can mean anything from one lesson to a district evaluation.

For an abstract-level classifier, the key **features** are:

1. **Assignment.** Was the intervention assigned by the researcher? If so, randomly or not?
2. **Comparison.** Is there a control or comparison group, a pre-test, or neither?
3. **Data type.** Numbers, text or both.
4. **Unit and sample.** Students, classes, schools; N.
5. **Synthesis.** Does the paper analyse other studies (review, meta-analysis) rather than collect primary data?

## Design definitions from an education standards body

The What Works Clearinghouse (WWC) Handbook v5.0 (2022) defines group designs by how assignment happens:

- **RCT:** assignment to intervention and comparison conditions "determined through random assignment before the intervention begins". The highest possible WWC rating is *Meets Standards Without Reservations*.
- **Regression discontinuity design (RDD):** conditions created using a forcing variable, such as a test score, measured before the intervention.
- **Quasi-experimental design (QED):** assignment by mechanisms other than random assignment or a forcing variable (e.g. teacher referral). The highest possible rating is *With Reservations*.
- **Single-case design (SCD):** researchers control when a participant receives the intervention and observe change within participants.

## Cue table (abstract wording)

Adapted from `docs/research-methodology.md` §2.7, with counter-cues added.

| Label | Positive cues | Counter-cues and confusions |
|---|---|---|
| RCT | "randomized controlled trial", "randomly assigned/allocated", "random assignment", "cluster-randomized" | "random sample" or "randomly selected" (sampling, not assignment); "non-randomized"; "future RCTs" |
| Quasi-experimental | "quasi-experimental", "non-equivalent control group", "intact classes", "experimental and control groups" without randomisation, "difference-in-differences", "regression discontinuity", "propensity score" | One-group pre/post (weaker: no comparison) |
| One-group pre/post | "pre-test and post-test" with no comparison group | Often self-labelled "experimental" |
| Correlational / observational | "associated with", "predicted", "regression", "structural equation model", "PLS-SEM", "log data" | Causal verbs on cross-sectional data (see `../evidence-expert/correlation-causation-confounding.md`) |
| Survey (cross-sectional) | "questionnaire", "Likert", "survey of N", "self-reported", "TAM", "UTAUT" | Open-ended survey items are not a qualitative design |
| Qualitative | "semi-structured interviews", "focus groups", "thematic analysis", "grounded theory", "phenomenological" | "Qualitative feedback" inside a quantitative study |
| Mixed methods | "mixed-methods", "explanatory/convergent sequential" | Label only on an explicit cue |
| Case study | "case study", "single institution", "one course" | Loose use of "case" |
| Design-based research | "design-based research", "iterative design cycles" | System papers with a usability test |
| System development / technical evaluation | "we propose a model", "accuracy", "F1", "outperforms baseline" | Algorithm performance is not a learning outcome |
| Systematic review / meta-analysis | "systematic review", "PRISMA", "meta-analysis", "Hedges' g", "random-effects", "I²" | Primary studies that report effect sizes |
| Scoping / bibliometric | "scoping review", "bibliometric", "VOSviewer", "CiteSpace" | Overlaps with systematic review |
| Conceptual / position / editorial | "position paper", "we argue", "framework", "commentary", "editorial" | "Theoretical framework guided the survey" in an empirical paper |

Worked example of a position paper: Kasneci et al. (2023) describes itself as "This position paper" (see `../academic-research/prior-ai-in-education-reviews.md`).

## Decision rules

- **Multi-label with precedence** (meta-analysis > systematic review > scoping > RCT > quasi-experimental > mixed > correlational/survey > qualitative > case > DBR > technical > conceptual > position), as in `docs/research-methodology.md` §2.7. Store all labels with their matched spans.
- **Confidence:** high for an explicit design term, medium for two or more indirect cues, low for a single indirect cue, otherwise *unclassified*. Never guess.
- **Negation and scope:** suppress cues inside negation ("no control group"), future or recommendation clauses ("future randomized trials should…") and references to other work ("unlike previous RCTs"). Use spaCy dependency `neg` children and sentence role.
- **Boundary rule from the roster:** "Must not classify a design from a single keyword when context is required" (`docs/expert-roster.md`, Method).

## External automated tags

OpenAlex `study_designs` provides automated tags (Randomized Controlled Trial, Clinical Trial, Observational Study, Case Report, Systematic Review, Meta-Analysis, Study Protocol), with parent labels included. It is biomedical in orientation, has no quasi-experimental or qualitative classes, and was non-empty for only 31% of a sample (`docs/academic-datasets.md`). Use it only as a comparison signal in evaluation.

## How this applies to EDUINTEL

- The lexicon lives in `nlp/patterns/` and the classifier in `nlp/classification/` (study design). Each label carries cues, counter-cues and an ambiguous example (the roster quality standard).
- Patterns are spaCy `Matcher` / `PhraseMatcher` rules at build time. In the browser, the exported patterns run in the JS matcher labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
- Evaluate on the held-out benchmark (60–100 abstracts) with per-class P/R/F1 and κ. Report *unclassified* as a class, and disclose AI-assisted labels.
- Show design as a facet, not a quality rank. The WWC "highest possible rating" by design concerns causal questions only.

## Sources

- McKenzie JE, et al. Chapter 3: Defining the criteria for including studies… (last updated August 2023). *Cochrane Handbook* v6.5, 2024. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-03 (via Firecrawl)
- What Works Clearinghouse (2022). *Procedures and Standards Handbook, Version 5.0* (WWC 2022008REV). IES/NCEE. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf (via Firecrawl, first 80 of 234 pages read)
- OpenAlex Works attributes (`study_designs`): https://help.openalex.org/data/works/attributes/ (via Firecrawl)
- Kasneci E, et al. (2023). https://doi.org/10.1016/j.lindif.2023.102274
- Project docs: `docs/research-methodology.md` §2.7, `docs/academic-datasets.md`, `docs/expert-roster.md`

Verified: 2026-12-03
