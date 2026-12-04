---
name: research-taxonomy-design
description: Design and maintain EDUINTEL's multi-label classification schemes - the 18 AI-in-education research categories (taxonomy v1.0) and any facet taxonomy (population, paradigm, reported direction) - with definitions, inclusion and exclusion rules, seed terms, ambiguous cases, confidence and an explicit 'unclassified' outcome. Use when adding or changing a dimension or facet, writing nlp/classification/taxonomy rules or lexicons, preparing annotation guidelines for dimension labels, or resolving a disputed label. Never force a label; abstention is valid.
---

# Research Taxonomy Design

## Purpose

Every count, trend and gap cell on the site depends on how records are sorted into categories. A taxonomy that is vague, overlapping or forced produces confident-looking but meaningless charts. This skill turns a list of topic names into an operational scheme that a rule classifier, a human annotator and a reader can all apply the same way.

## When to use / when not to

Use it when:
- defining or revising the 18 categories, or a facet such as population (K-12 / higher education / teachers / adult & vocational) or reported direction;
- writing the spec `data/metadata/taxonomy.json` (Scholar) or its implementation `nlp/classification/taxonomy.py` (Pipeline), ADR-0004;
- writing the dimension section of the annotation guideline in `data/annotations/`;
- a reviewer disputes a label.

Do not use it for:
- the study-design label set. That has its own skill, `study-design-classification`, with precedence rules;
- NMF topics. Those are data-driven, unstable, exploratory and named by the team; they never replace the fixed dimensions.

## Procedure

1. **Start from the template** [taxonomy-template.json](taxonomy-template.json). It has the original 12-dimension draft (superseded by the 18 categories in `data/metadata/taxonomy.json`, which is now the source of truth) with `id`, `name`, `definition`, `inclusion`, `exclusion`, `seed_terms` and an `ambiguous_example`. It is a draft: refine it, do not treat it as validated.
2. **Write each definition as a test.** A good definition lets two annotators decide independently. Name the construct, the population if relevant, and what counts as "about" the dimension (a studied construct or an explicit concern, not a passing mention).
3. **Write inclusion and exclusion rules** that map to detectable text: term blocks combined with AND (e.g. a generative-AI term AND a learning-outcome term). Write exclusions for known polysemy: "policy network" (RL), "critical role", "response bias", "student retention" vs "knowledge retention".
4. **Anchor in prior syntheses.** Check the scheme against the verified anchor reviews (Zawacki-Richter et al. 2019 application taxonomy; Kulik & Fletcher 2016 and Ma et al. 2014 for tutoring; UNESCO 2023 for policy). Note where EDUINTEL departs from them and why.
5. **Allow multi-label and abstention.** A record may carry 0..n dimensions. Records matching none are `unclassified` and are shown and counted. Do not add a catch-all "other AI" dimension to hide them.
6. **Assign confidence:** high = title match or two or more distinct inclusion terms in the abstract body; medium = one inclusion match in the abstract body plus a supporting seed term; low = a single weak match. Mentions only in keywords, references or a "future research" sentence do not count on their own.
7. **Pilot.** Two people label 30 abstracts, compute per-dimension Cohen's kappa, and rewrite any definition with kappa below about 0.6 or with repeated disagreements. Record each change in a changelog.
8. **Freeze and version.** Stamp `taxonomy vX.Y` in the lexicon, the outputs and `site/data/build_info.json`. Any change after the gold set is labelled means re-labelling the affected dimension.
9. **Evaluate** on the held-out benchmark: micro and macro F1, per-label P/R/F1, Hamming loss (`docs/evaluation-and-benchmarks.md`). Publish the per-dimension retrieval count and known-item recall, because thin dimensions (equity, privacy, bias) may be under-retrieved by vocabulary.

## EDUINTEL conventions

The original 12 draft dimensions (ids from the template; superseded by taxonomy v1.0, see `docs/research-taxonomy.md` §2.2 crosswalk):

| # | id | Name |
|---|---|---|
| 1 | `genai_learning_outcomes` | Generative AI and student learning outcomes |
| 2 | `ai_vs_traditional_tutoring` | AI tutoring compared with traditional tutoring |
| 3 | `critical_thinking_creativity` | Critical thinking, creativity and independent reasoning |
| 4 | `engagement_motivation` | Student engagement, motivation and retention |
| 5 | `teacher_productivity` | Teacher productivity, workload and instructional quality |
| 6 | `equity_accessibility` | Educational equity, accessibility and socioeconomic disparities |
| 7 | `privacy_surveillance` | Student privacy, data protection and surveillance |
| 8 | `bias_fairness_transparency` | Algorithmic bias, fairness and transparency |
| 9 | `academic_integrity` | Academic integrity, plagiarism and AI-assisted cheating |
| 10 | `automated_assessment_feedback` | Automated assessment, grading and feedback |
| 11 | `long_term_consequences` | Long-term educational and cognitive consequences |
| 12 | `policy_governance` | Educational policy, governance and institutional adoption |

Per-record output:

```json
{"dimensions": [
   {"id": "academic_integrity", "confidence": "high",
    "cues": [{"text": "plagiarism", "sent": 0, "start": 41, "end": 51, "rule": "DIM_INTEGRITY_TERM"}]},
   {"id": "privacy_surveillance", "confidence": "low",
    "cues": [{"text": "proctoring", "sent": 3, "start": 402, "end": 412, "rule": "DIM_PRIVACY_TERM"}]}],
 "dimensions_status": "classified",
 "taxonomy_version": "taxonomy v1.0"}
```

`dimensions_status` is `classified` or `unclassified`. Matching is case-insensitive on lemmas, and negation is respected ("not about privacy" is not a privacy cue).

## Quality checklist

- [ ] Every category has a definition, inclusion rule, exclusion rule and at least one ambiguous example.
- [ ] No two definitions overlap without a stated tie rule (multi-label is fine; duplicate concepts are not).
- [ ] "Unclassified" exists, is counted and is visible in the UI.
- [ ] Every label carries cue spans and a confidence.
- [ ] Pilot kappa recorded per dimension; low-agreement definitions revised.
- [ ] Version stamped; changelog updated; gold set re-checked after changes.

## Common pitfalls

- Defining dimensions by topic name only ("Equity") with no rule, so annotators drift.
- Counting a passing mention ("in the age of AI, equity matters") as a studied focus.
- Forcing every record into a category, which inflates the big dimensions and hides retrieval gaps.
- Silently editing the lexicon after evaluation, so published metrics no longer describe the classifier.
- Treating a dimension count as a measure of importance or effectiveness ("N records mention X", never "research shows X").

## Who holds this skill

- ★ Expert: **Scholar** (`academic-research`) and **Method** (`methodology-expert`).
- ○ Working: **Evidence** (`evidence-expert`), **Validation** (`nlp-evaluator`), **Lex** (`nltk-expert`), **Syntax** (`spacy-expert`), **Pipeline** (`pipeline-engineer`, implements the classifier).

## Additional resources

- [taxonomy-template.json](taxonomy-template.json): the original 12-dimension draft with definition, inclusion, exclusion, seed terms and an ambiguous example each.

## References

- `docs/project-overview.md` (original dimensions; current: `docs/research-taxonomy.md`)
- `docs/research-methodology.md` §2.3 (dimension query blocks), §2.12 (anchor reviews)
- `docs/advanced-nlp-methods.md` §2.2 (NMF topics vs fixed dimensions), §2.9 (gap matrix)
- `docs/evaluation-and-benchmarks.md` (multi-label metrics)
- `docs/ethics-and-responsible-research.md` §2.7 (topic framing bias)
- `knowledge/academic-research/`, `knowledge/methodology-expert/`
- Zawacki-Richter et al. 2019: https://doi.org/10.1186/s41239-019-0171-0
- OpenAlex topics (T14414 "Artificial Intelligence in Education"): https://help.openalex.org/data/works/attributes/
