# EDUINTEL evidence framework

**What the evidence views show, what they do not show, and the rules for describing them**
Version 1.0 (2026-12-04) · Owner: Evidence (`evidence-expert`) · Specs: `data/metadata/claim_cues.json` (claim_cues v1.0.0), `data/metadata/evidence_profile_spec.json` (v1.0.0), `data/metadata/gap_matrix_spec.json` (v1.0.0) · Implementer: Pipeline (ADR-0004)

---

## 1. Research question

How can EDUINTEL describe the evidence in an abstract-only corpus about AI in education without saying what works, without treating every paper as equally convincing, and without presenting association as causation?

Sub-questions:

1. Which sentence-level facts can rule-based NLP extract from abstracts, such as a reported finding, the authors' interpretation, a limitation or a call for future work?
2. How should EDUINTEL describe a body of records (the evidence profile), findings reported in different directions (the conflict view) and sparse areas (the gap matrix)?
3. Which words are allowed, and which are forbidden?
4. Which limits of abstract-only evidence must every view state?

---

## 2. Detailed findings

### 2.1 The views and what each one answers

| View | Answers | Does not answer | Spec |
|---|---|---|---|
| Sentence roles on a record card | "What did the authors report, how did they interpret it, and what limits did they state?" | Whether the study is sound, or whether its conclusion follows from its results | `claim_cues.json` `sentence_roles` |
| Evidence profile per category | "How were the records in this category studied (design, sample size, year), and what directions do their authors report?" | Whether an intervention works, how large an effect is, or how certain the evidence is | `evidence_profile_spec.json` |
| Causal-wording cue | "Does this abstract use cause-and-effect wording although its design was classified as non-experimental?" | Whether the authors are wrong, or whether the classifier is right | `claim_cues.json` `flags` |
| Conflict view | "Which records report favourable results, and which report no difference or unfavourable results, for the same category and outcome? How do they differ?" | Which side is correct, or what the net result is | `claim_cues.json` `conflict_detection` |
| Gap matrix | "Where does this corpus have few records relative to its row and column totals?" | Whether the literature lacks research on a topic | `gap_matrix_spec.json` |

### 2.2 Separating findings from interpretations [RECOMMENDATION, based on VERIFIED sources]

Abstracts are compressed and often promotional. Boutron et al. (2010) examined 72 randomised trials with non-significant primary outcomes. They found "spin" in the conclusions section of 42 abstracts (58.3%) and in the results section of 27 (37.5%) [VERIFIED, `knowledge/evidence-expert/causal-language-and-spin.md`]. These figures come from biomedical trials published in 2006. They are not an estimate for AI-in-education abstracts, so EDUINTEL transfers the pattern and not the percentages.

The claim layer therefore gives every sentence exactly one role: background, objective, method, finding, interpretation, recommendation, limitation or future work. Only **finding** sentences contribute a reported direction. Interpretation sentences carry a separate `interpretation_direction`. It is used only for the cue "the authors' conclusion is more favourable than the reported result sentences" and never enters counts. A sentence with both a result and a reading ("Scores rose, suggesting AI improves learning") is tagged by its main clause, and the secondary role is stored. Without a cue or a RESULTS heading, a sentence never falls back to "finding".

### 2.3 Reported direction [RECOMMENDATION]

| Label | UI text (always attributed) | Example (constructed) |
|---|---|---|
| positive | Authors report a favourable result | "The intervention significantly reduced test anxiety." |
| negative | Authors report an unfavourable result | "The control group outperformed the AI-assisted group." |
| null | Authors report no difference or no effect | "No significant differences were found." / "did not improve" |
| mixed | Authors report more than one direction | "Engagement increased, but achievement did not differ." |
| unclear | Direction unclear | "Cognitive load decreased." (desirability ambiguous) |
| not_stated | No result sentence found | Abstract without a detectable result sentence |

Key rules from `claim_cues.json`:

- Negated improvement is **null**, not negative ("did not improve", "no evidence that the tool harmed learning").
- Direction depends on what the outcome is. A decrease in an undesirable outcome (anxiety, cheating, workload) is favourable. This fixes a documented failure of lexicon sentiment: VADER scores "The chatbot reduced cheating." at −0.5574 [MEASURED, `vader-evaluative-language` skill, nltk 3.9.2].
- "Positive correlation" is a statistical sign, not a favourable result.
- Hedges never change the direction. They add a "hedged wording" badge.
- VADER tone is never an input to direction, profiles, conflicts or gaps (CLAUDE.md §10).

### 2.4 Causal language [VERIFIED basis, RECOMMENDED rule]

Association is not causation. Confounding arises "when there are common causes of the choice of intervention and the outcome of interest" (Cochrane Handbook ch. 25, via `knowledge/evidence-expert/correlation-causation-confounding.md`). Sumner et al. (2014) found that 33% of 462 university press releases made causal claims from correlational research that went beyond the paper [VERIFIED, same note].

Rule (`claim_cues.json` `flags.causal_language_nonexperimental`): a finding, interpretation or recommendation sentence that uses non-negated causal wording (improve, increase, enhance, reduce, lead to, result in, cause, effect of … on), in a record with no experimental or review design label and a high- or medium-confidence non-experimental design, gets the display warning **"Causal wording in an abstract classified as non-experimental"**. Related information cues cover three other cases: unclassified or low-confidence designs, before-after comparisons with no comparison group, and causal wording reported by a review.

This is **a reading cue about wording, not a verdict**. Some designs that are not randomised (regression discontinuity, credible natural experiments) can support causal inference, and the classifier cannot judge how a study was carried out. It never appears as an error, a red badge or a "misleading" label. Causal verbs in objective sentences ("examines the effect of…") state a question and are not flagged. SEM path language ("a significant effect on perceived usefulness") is flagged, with a note that statistical path language is not evidence of a causal effect.

### 2.5 Evidence profile [RECOMMENDATION]

For each category, the profile gives counts by label confidence, design (every design id plus `unclassified`), design group, paradigm, sample-size band (fewer than 30, 30–99, 100–499, 500 or more, not reported, not applicable), reported direction and publication year (2015–2026, with 2026 partial). Two cross-tables (N band × direction and design group × direction) appear only for categories with at least 20 records. A reporting-cues panel adds causal-wording flags, before-after comparisons with no comparison group, self-report-only measures, and limitation sentences present per design group.

There is **no** single score, no GRADE-like or WWC-like label, no percentage favourable, no net direction, no pooled sample size and no colour coding of direction. The fixed caption is: *"Descriptive counts from abstracts. Not a quality or certainty rating."* The reason is that GRADE rates the certainty of a body of evidence for one outcome, using risk of bias, inconsistency, indirectness, imprecision and publication bias. All five need effect estimates and full-text appraisal, which EDUINTEL does not have (`knowledge/evidence-expert/grade-evidence-certainty.md`).

### 2.6 Conflicts [RECOMMENDATION]

A **reported conflict** exists for a (category × outcome) pair when at least 2 distinct primary-study records report a favourable result and at least 2 report no difference or an unfavourable result. These are per-outcome directions from finding sentences, at high or medium confidence. Reviews are listed in a separate band. Entries are shown side by side, each with:

- a verbatim quote;
- design;
- stated N with its unit;
- population;
- comparator;
- measure type;
- year;
- a link to the source.

The view lists which of these fields differ between the two sides. It shows no totals, no ratios and no winner. Conflict is expected: verified reviews show that results depend on the comparator and the outcome measure. For example, intelligent tutoring systems compared with teacher-led large-group instruction gave g ≈ .42, but showed no significant difference against individual human tutoring (Ma et al. 2014). In Kulik & Fletcher (2016), results depended strongly on locally developed versus standardised tests [VERIFIED, `docs/research-methodology.md` §2.12]. Vote counting is an invalid synthesis method, because it ignores effect size and precision (`docs/research-methodology.md` §2.11).

### 2.7 Gaps [RECOMMENDATION]

The Research Gap Observatory has two grids:

- category × population: K-12, higher education, teachers, adult/professional, special needs/disability, unspecified;
- category × design group.

Each cell holds a record count, with multi-label records counted in every matching cell. A cell is marked **"Potential gap in this corpus, requires human verification."** in either case:

- it has 2 or fewer records while at least 5 are expected from its row and column totals;
- it has 0 records while at least 3 are expected.

In both cases the row must have at least 20 records. Cells are never flagged when they are hatched (mostly low-confidence labels), when they sit in the unspecified or unclassified columns, or when their row is unreliable. A person verifies each candidate outside the build, and the status is shown as text. Authors' own future-work sentences are attached to cells and quoted verbatim. They are never treated as proof that research is missing. An empty cell can come from the search terms, English-only or abstract-only coverage, or classifier errors (CLAUDE.md §10; `docs/advanced-nlp-methods.md` §2.9).

### 2.8 Language rules [RECOMMENDATION, enforced by the validity audit]

| Use | Never use |
|---|---|
| "N records in this corpus report a favourable result for X (authors' words)" | "Research shows X", "studies prove", "AI improves X", "AI works" |
| "Reported finding (authors' words)", "authors' interpretation" | "Finding" alone for an interpretation; "EDUINTEL found" |
| "Associated with" (unless the design is experimental and it is the authors' claim) | "Causes", "leads to" in EDUINTEL's own voice |
| "Design and reporting cues detected in the abstract" | "Quality", "risk of bias: low/high", "strong/moderate/weak evidence", "high certainty" |
| "Findings reported in both directions" | "The evidence is contradictory", "most studies show", "consensus" |
| "Potential gap in this corpus, requires human verification" | "Research gap discovered", "no one has studied", "the literature ignores" |
| "Evaluative tone (VADER, exploratory)" | "Sentiment of the research", tone as effectiveness |
| "Citations as of {snapshot date}" | "Most influential", "most trusted" |

### 2.9 Limitations of abstract-only evidence [VERIFIED sources]

- **Publication bias.** Non-reporting bias arises "when decisions about how, when or where to report results … are influenced by the P value, magnitude or direction of the results" (Cochrane Handbook ch. 13). The corpus is published, indexed, English-language and abstract-available, so it likely over-represents favourable results. EDUINTEL cannot test for publication bias, because funnel-plot methods need effect sizes and standard errors (Egger et al. 1997; Sterne et al. 2011).
- **Small-study effects.** Cheung & Slavin (2016) analysed 645 education studies. Effect sizes were roughly twice as large in published, small-scale and experimenter-measured studies, and higher in quasi-experiments than in randomised experiments.
- **Promotional abstracts.** Conclusions can be more favourable than results (Boutron et al. 2010). Selective outcome reporting cannot be detected without a protocol or the full text.
- **Omitted limitations.** Abstracts often omit limitations, so "no limitation sentence detected" is not a sign of a sound study (`knowledge/evidence-expert/research-limitations.md`).
- **Retractions.** Retracted records are removed before screening and listed (ADR-0003). Retraction status is a point-in-time check. Wang & Fan (2025), a ChatGPT meta-analysis, was retracted on 2026-04-22 and had 806 OpenAlex citations on 2026-12-03 (`knowledge/evidence-expert/retractions.md`). Studies that relied on it are not themselves retracted, and EDUINTEL cannot trace that dependency.
- **Citations measure attention, not validity.** The retracted example above shows this.

---

## 3. Technical implications

1. `nlp/classification/claims.py` (Pipeline) implements `claim_cues.json`. It depends on spaCy sentence offsets (ADR-0002), Lex's hedge lexicon, Method's `design_rules.json`, Scholar's `taxonomy.json` and Syntax's LEARNING_OUTCOME entity ids.
2. `nlp/advanced/gaps.py` (Pipeline) implements `gap_matrix_spec.json`. The aggregation step implements `evidence_profile_spec.json`.
3. Outputs: `site/data/evidence_profiles.json`, `site/data/conflicts.json`, `site/data/gap_matrix.json` and `site/data/future_work.json`, all in the ADR-0001 envelope. Schemas are owned by Architect.
4. The schemas must not contain `effect_size`, `quality_score`, `risk_of_bias`, `certainty`, `evidence_score`, `works` or any of the forbidden fields listed in the specs. Tests assert this.
5. Every count is traceable to record ids.

---

## 4. Implementation recommendations

1. Pipeline implements the specs and the constructed test cases in `claim_cues.json` (`test_cases`, 27 sentence cases plus record-direction cases) as `tests/unit/test_claims.py`, plus the `tests_required` items of the two other specs.
2. Validation scores roles, directions and flags on the held-out benchmark. Evidence is never the sole annotator. Until scores exist, every view shows "Accuracy not yet evaluated".
3. Visual and Interface use the captions in the specs verbatim, with no red or traffic-light colours, and with neutral, fixed ordering.
4. Each dimension page carries a "What EDUINTEL cannot tell you" box (caption `cannot_tell`).
5. Evidence runs the validity audit (`reports/validity-audit.md`) in Phase 10, and Scholar reviews it.

---

## 5. Limitations and uncertainties

- Every cue list is a seed, and no precision or recall has been measured yet. Thresholds (2 + 2 conflict support; ≤ 2 vs expected ≥ 5; row ≥ 20; hatch at 0.5) are heuristics chosen for interpretability, not values derived statistically.
- Direction depends on outcome desirability lists, which cannot cover every outcome. Ambiguous outcomes (cognitive load, time on task) are deliberately left "unclear".
- `record_direction` collapses different outcomes and comparisons within one record. It is a descriptor of wording, not of the study.
- Category ids (18 in the current brief, 12 in older skills) and design ids are owned by Scholar and Method. The specs must be reconciled with `taxonomy.json` and `design_rules.json` once those files are published.
- Structured abstracts make cues easier to detect, which is a measurement bias by venue and field.
- English-only lexicons.

---

## 6. Sources

- Boutron I, et al. (2010). *JAMA* 303(20):2058. https://doi.org/10.1001/jama.2010.651 — spin in abstracts of trials with non-significant primary outcomes. Verified: 2026-12-03 (via `knowledge/evidence-expert/causal-language-and-spin.md`)
- Sumner P, et al. (2014). *BMJ* 349:g7015. https://doi.org/10.1136/bmj.g7015 — causal claims from correlational research in press releases. Verified: 2026-12-03 (knowledge note)
- Cheung ACK, Slavin RE (2016). *Educational Researcher* 45(5):283–292. https://doi.org/10.3102/0013189X16656615 — methodological features and effect sizes. Verified: 2026-12-03 (`docs/research-methodology.md` §2.10)
- Egger M, et al. (1997). *BMJ* 315:629–634. https://doi.org/10.1136/bmj.315.7109.629 — funnel-plot asymmetry test needs effect sizes and SEs. Verified: 2026-12-03
- Sterne JAC, et al. (2011). *BMJ* 343:d4002. https://doi.org/10.1136/bmj.d4002 — asymmetry is not proof of publication bias. Verified: 2026-12-03
- Ma W, et al. (2014). *J Educ Psychol* 106(4). https://doi.org/10.1037/a0037123 · Kulik JA, Fletcher JD (2016). *RER* 86(1). https://doi.org/10.3102/0034654315581420 — comparator and outcome measure as moderators. Verified: 2026-12-03 (`docs/research-methodology.md` §2.12)
- Cochrane Handbook ch. 13 (non-reporting bias): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-13 · ch. 14 (GRADE): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14 · ch. 25 (confounding): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-25 — Verified: 2026-12-03 (knowledge notes)
- Arksey H, O'Malley L (2005). https://doi.org/10.1080/1364557032000119616 — scoping studies and identifying gaps. Verified: 2026-12-03 (`docs/research-methodology.md` §6)
- Wang J, Fan W (2025), **retracted**. https://doi.org/10.1057/s41599-025-04787-y · Retraction note https://doi.org/10.1057/s41599-026-07310-z — cited only as a cautionary example. Verified: 2026-12-03 (`knowledge/evidence-expert/retractions.md`)
- Project: CLAUDE.md §§1, 7, 9, 10; ADR-0001, ADR-0002, ADR-0003, ADR-0004; `docs/research-methodology.md` §§2.9–2.12, 4, 5; `docs/advanced-nlp-methods.md` §§2.8–2.10.

---

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| Spin was found in 58.3% of abstract conclusions among 72 biomedical RCTs with non-significant primary outcomes | Verified fact (biomedical, 2006 reports; not transferable as a rate) | Boutron et al. 2010 |
| Education effect sizes are roughly twice as large in published, small-scale and experimenter-measured studies | Verified fact (as reported by the authors) | Cheung & Slavin 2016 |
| GRADE needs outcome-level effect estimates and full-text appraisal | Verified fact | Cochrane Handbook ch. 14 |
| VADER scores "The chatbot reduced cheating." at −0.5574 | Measured (nltk 3.9.2, one sentence) | `vader-evaluative-language` skill |
| Wang & Fan (2025) is retracted and had 806 OpenAlex citations on 2026-12-03 | Verified fact | `knowledge/evidence-expert/retractions.md` |
| The 12 constructed regex checks in this task passed (statistic, negated change, future work, recommendation, heading) | Measured (Python 3, `re`, 12 checks on spec test sentences, 2026-12-04) | Evidence handoff |
| Eight sentence roles, five directions plus not_stated, causal-wording flag rule | Recommendation | `claim_cues.json` |
| Conflict minimum support of 2 + 2 records | Recommendation (heuristic) | `claim_cues.json` |
| Gap thresholds (≤ 2 vs expected ≥ 5; 0 vs ≥ 3; row ≥ 20; hatch ≥ 0.5; corpus ≥ 200) | Recommendation (heuristic) | `gap_matrix_spec.json` |
| No single score, no GRADE-like labels, no vote counting | Recommendation (project stance) and CLAUDE.md rule | `docs/research-methodology.md` §2.11 |
