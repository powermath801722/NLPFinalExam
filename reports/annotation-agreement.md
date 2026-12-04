# Benchmark annotation agreement and adjudication

- **Question:** How far do the two benchmark annotation passes agree before adjudication? How was each disagreement resolved, and how far can the resulting reference labels be trusted?
- **Owner:** Validation (`nlp-evaluator`). **Date:** 2026-12-04.
- **Label status:** **AI-assisted reference labels, not human gold.** Two AI agent sessions made the two passes: pass A by Validation and pass B by Quality. The agreement below is agreement between two AI-assisted passes. It is **not** human inter-annotator agreement. No human has checked any label (human spot-check n = 0).
- **Machine-readable sources** (no abstract text): `data/annotations/benchmark/agreement.json`, `adjudication_log.json`, `GOLD.json` and `PROVENANCE.json`. Every number in this report is copied from those files.

## 1. What was compared

| Item | Value |
|---|---|
| Benchmark | `data/annotations/benchmark/FROZEN.json`, n = 80 records (ids sha256 `9aff3747…`) |
| Guidelines | `guidelines-v1.1`, sha256 `365dc982…` (`data/annotations/GUIDELINES.md`) |
| Pass A | `pass_a.jsonl`, sha256 `87cad1f4…`; Validation; AI (model id `claude-opus-5-5`) |
| Pass B | `pass_b.jsonl`, sha256 in `agreement.json`; Quality; AI agent session. Quality reports that it drafted under v1.0 and then rebuilt the pass from scratch under the frozen v1.1. All 80 records carry the v1.1 sha256 (checked by Atlas). |
| Sentence units | Pass A uses spaCy `en_core_web_sm` 3.8.0 parser sentences (ADR-0002): 686 sentences. Pass B used a regex split: 675 sentences. |
| Bootstrap | Percentile bootstrap over **records** (documents), 1,000 resamples, seed 13 |

**Sentence re-keying (ADR-0002).** Pass B sentences were mapped onto the spaCy sentences by shared non-whitespace characters. A pair counts as one to one only when each sentence overlaps the other and nothing else.

- 661 of 686 spaCy sentences map one to one, and all 661 have identical offsets.
- 25 spaCy sentences do not map one to one:
  - 24 sit inside a pass B sentence that spans two or more spaCy sentences (mostly headings and splits inside a phrase);
  - 1 spaCy sentence is split in two in pass B.
- These 25 are **excluded** from the role, direction and flag agreement. Their record ids and offsets are listed in `agreement.json` under `not_one_to_one`.
- For adjudication only, pass B's label was projected onto them from the pass B sentence with the largest overlap.

## 2. Agreement before adjudication

Definitions:

- Cohen's kappa is (p_o − p_e) / (1 − p_e) ([Cohen 1960](https://doi.org/10.1177/001316446002000104)).
- Span F1 uses pass A as the reference. F1 is symmetric, so the choice does not change it.
- "Overlap" F1 requires the same label and at least one shared character. All gold spans align to spaCy tokens, so this is label-match at the token-overlap level.
- Krippendorff's alpha uses the MASI set distance with NLTK 3.9.4's weights (1 / 0.67 / 0.33 / 0). Our implementation was cross-checked against `nltk.metrics.agreement.AnnotationTask.alpha` and gave 0.6672 against NLTK's 0.66718. A unit test pins the match.

| Component | Measure | n | Value | 95% CI | p_o / p_e |
|---|---|---|---|---|---|
| Entities | exact-span F1 (8 labels) | 1,397 A spans / 1,381 B spans, 80 records | 0.9042 | 0.8840–0.9253 | – |
| Entities | label-match, token-overlap F1 | same | 0.9374 | 0.9219–0.9520 | – |
| Entities | exact F1, unlabelled | same | 0.9050 | – | – |
| Entities | canonical-id agreement on exact matches | 1,256 matches | 0.7787 same id | – | – |
| Study design | Cohen's kappa (15 labels + `unclassified`) | 80 records | 0.8327 | 0.7313–0.9155 | 0.85 / 0.1036 |
| Taxonomy | macro kappa (mean per-category yes/no kappa; 17 of 18 categories defined) | 80 records | 0.7640 | 0.6620–0.8243 | – |
| Taxonomy | Krippendorff's alpha, MASI | 80 records | 0.6672 | 0.5709–0.7527 | D_o 0.306 / D_e 0.9194 |
| Taxonomy | exact-set agreement | 80 records | 0.60 | – | – |
| Sentence role | Cohen's kappa (8 roles + `unsure`) | 661 sentences, 80 records | 0.9244 | 0.8961–0.9490 | 0.938 / 0.1791 |
| Sentence role | kappa, sentences where either pass says `unsure` excluded | 654 | 0.9309 | 0.9054–0.9534 | 0.9434 / 0.1817 |
| Finding direction | Cohen's kappa, sentences both passes call `finding` | 162 sentences, 55 records | 0.8401 | 0.7486–0.9127 | 0.8951 / 0.3436 |
| Hedged flag | Cohen's kappa | 661 | 0.8073 | 0.7197–0.8853 | 0.9743 / 0.8665 |
| Negated flag | Cohen's kappa (2 pass B `null` flags excluded) | 659 | 0.8866 | 0.6961–1.0000 | 0.9954 / 0.9599 |

**Finding role.** Pass A alone calls 3 mapped sentences `finding`, and pass B alone calls 4.

**Entities per label.** Values are exact F1 and overlap F1, with the span counts A / B.

| Label | Exact F1 | Overlap F1 | Spans A / B |
|---|---|---|---|
| AI_SYSTEM | 0.9427 | 0.9804 | 612 / 610 |
| POPULATION | 0.9233 | 0.9452 | 320 / 319 |
| RESEARCH_METHOD | 0.8659 | 0.9050 | 176 / 182 |
| ORG | 0.8525 | 0.9836 | 31 / 30 |
| LEARNING_OUTCOME | 0.8510 | 0.8702 | 211 / 205 |
| DATASET | 0.8276 | 0.8966 | 16 / 13 |
| EDU_TECH | 0.5909 | 0.5909 | 25 / 19 |
| POLICY_FRAMEWORK | 0.4444 | 0.4444 | 6 / 3 |

EDU_TECH and POLICY_FRAMEWORK have fewer than 30 spans each, so their F1 values are unstable.

**Non-English records (§3.4).** Excluding the 2 records with non-English abstracts (W7216583169, W7217592056) gives n = 78. Exact F1 is then 0.9031 and overlap F1 is 0.9366.

**Taxonomy, per-category kappa** (n = 80 records; counts are records labelled by pass A / pass B):

| Category | Kappa | A / B |
|---|---|---|
| knowledge_retention | 1.0 | 2 / 2 |
| student_engagement | 1.0 | 12 / 12 |
| teacher_workload | 0.8824 | 4 / 5 |
| academic_integrity | 0.8614 | 7 / 9 |
| motivation | 0.8209 | 10 / 9 |
| teacher_productivity | 0.8172 | 17 / 18 |
| institutional_governance | 0.8026 | 9 / 8 |
| learning_achievement | 0.8000 | 15 / 16 |
| algorithmic_bias | 0.7872 | 4 / 6 |
| long_term_consequences | 0.7727 | 8 / 12 |
| creativity | 0.7368 | 4 / 4 |
| personalized_learning | 0.7277 | 15 / 23 |
| none | 0.6878 | 17 / 15 |
| critical_thinking | 0.6721 | 7 / 10 |
| ai_tutoring | 0.6491 | 3 / 6 |
| privacy | 0.6471 | 4 / 5 |
| automated_assessment | 0.5410 | 7 / 10 |
| educational_equity | 0.4702 | 3 / 9 |
| accessibility | undefined (neither pass used it) | 0 / 0 |

Categories with 10 or fewer positives in both passes have very wide intervals. The interval for privacy is −0.0169 to 1.0, for example (see `agreement.json`).

**Where the passes differed most:**

- **Taxonomy.** Pass B assigned categories from list-like or single closing sentences far more often (mean labels per record, `none` counted as a label: B 2.24, A 1.85). Pass A treated such mentions as passing.
- **Study design.** Most disagreements are position vs conceptual papers and declared mixed methods vs the main design (system evaluation, action research, survey).
- **Hedges.** Pass A did not flag "results indicate …" as a hedge, although §7 lists `indicate`. Pass B did.

## 3. Adjudication

**Who adjudicated.** Validation adjudicated. Validation is also the pass A annotator and the author of the guidelines and the evaluation code. **This is a bias toward pass A**, and the shares below should be read with that in mind. The guidelines (§9 step 5) prefer a third-party adjudicator, and none was available. Every decision cites the guideline section, the spec definition or a written convention it relies on.

**Procedure.**

1. `nlp.evaluation.adjudicate.disagreements` lists every disagreement:
   - 12 design;
   - 67 taxonomy category decisions;
   - 210 entity clusters;
   - 278 canonical-id differences on exactly matching spans;
   - 103 sentences: 78 mapped sentences with at least one differing field, plus all 25 sentences that do not map one to one.

   That makes 670 items in total.
2. Each item was decided against the GUIDELINES v1.1 text and the definitions in `taxonomy.json` and `design_rules.json`.
3. Labels on which both passes agreed were not reopened.
4. Where v1.1 is silent, a written convention was applied to every queue item it touches. The 12 conventions (C1–C12) are in `adjudication_log.json` and are proposed for guidelines v1.2. Examples:
   - a named instrument is one RESEARCH_METHOD span;
   - a heading-only sentence is `unsure`;
   - reported barriers in findings have negative direction;
   - occupational group nouns are POPULATION.
5. `build_gold` rebuilds `gold.jsonl` from the two passes plus the log. It refuses to run if any disagreement is undecided. A test rebuilds gold and compares it byte for byte.

**Outcomes** (from `adjudication_log.json` `outcome_summary`):

| Component | Decided as A | Decided as B | Neither | Not counted |
|---|---|---|---|---|
| Study design (12) | 9 | 3 | 0 | – |
| Taxonomy category decisions (67) | 38 | 29 | 0 | – |
| Entity clusters (210) | 147 | 61 | 2 | – |
| Canonical ids (278) | 197 | 12 | 0 | 69 naming-only (two different `new:` keys for one concept; A's key kept) |
| Sentence role, mapped (41 fields) | 29 | 12 | 0 | – |
| Finding direction, mapped (24) | 16 | 8 | 0 | – |
| Hedged, mapped (17) | 3 | 14 | 0 | – |
| Negated, mapped (5) | 4 | 1 | 0 | – |
| Sentence role, not one to one (25) | 0 | 1 | 2 | 22 where the projected B label equals A |
| Direction and flags, not one to one | 0 | 0 | 0 | 24 each, projected B label equals A |

**Totals** (excluding the naming-only and projected-agree items, n = 588):

- A 443 (75.3%), B 141 (24.0%), neither 4 (0.7%).
- Without the canonical-id items, n = 379: A 246 (64.9%), B 129 (34.0%), neither 4 (1.1%).

The id decisions follow one rule (§3.3: use the `entity_kinds.json` concept when it matches the mention). Pass A had resolved bare nouns such as "students" to context concepts such as `undergraduate_students`, and pass B had given them `new:` keys. Most of the A share among the ids comes from that rule.

**Reading the counts:**

- "Neither" covers two new spans: the full name of a system named by its paper, and a named questionnaire title with its acronym. It also covers two heading-only sentences that both passes had labelled `objective`/`method`.
- Two entity clusters inside that questionnaire title count as "A", because the decision drops pass B's inner spans. That decision is really part of the "neither" construct.

**Gold that results** (`GOLD.json`; `gold.jsonl` is git-ignored because it holds third-party abstract text):

| Item | Count |
|---|---|
| Records | 80 |
| Entity spans | 1,440 |
| Sentences | 686 |
| `gold.jsonl` sha256 | `b94cb0f6752d0455c5e19d3f86f910a01983c5e942b81227b7c366bf945d84d0` |

The hash was recorded before any EDUINTEL system output for the benchmark was opened. The adjudicator did not read `nlp/patterns/entity_patterns.jsonl` or any classifier output while adjudicating. Gold contains:

- 15 `none` taxonomy records;
- 6 `unclassified` designs;
- 13 `unsure` sentences, which are excluded from role scoring and counted;
- 167 finding sentences;
- 55 hedged and 14 negated sentences.

## 4. Limitations and open risks

- **No human gold.** Both passes are AI-assisted, and so is the adjudication. The kappas measure the consistency of two AI sessions working from the same guidelines. They cannot show that the labels are correct. Two sessions of related models may share systematic errors, which would inflate agreement. A human spot-check (GUIDELINES §9 step 7) has not been run.
- **Adjudicator = pass A annotator.** 75.3% of the counted decisions went to A. Part of that is the §3.3 id rule, but part may be the adjudicator's own bias. A third-party re-adjudication of a random sample of decisions would measure this.
- **Pass B history.** Quality reports a v1.0 draft that was rebuilt under v1.1. We cannot verify how independent the rebuild was from the draft.
- **Small classes.**
  - Design: observational has n = 1 in gold; case_study and design_based_research have n = 1 each.
  - Taxonomy: accessibility has 0 positives.
  - Roles: limitation has n = 1.

  Per-class figures for these cannot be interpreted.
- **Conventions C1–C12** were written during adjudication, after both passes. They are not yet in the guidelines. If v1.2 adopts them, records outside the adjudication queue may need re-checking for consistency.
- **Excluded sentences.** The 25 sentences that do not map one to one are outside the sentence agreement figures. They are mostly headings and phrase-internal splits, which is not a random subset.

## 5. Sources

- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1). https://doi.org/10.1177/001316446002000104. Cited per `docs/evaluation-and-benchmarks.md`; verified 2026-12-03.
- Passonneau, R. (2006), MASI. Cited through the NLTK 3.9.4 `masi_distance` docstring, run locally in `.venv` on 2026-12-04.
- NLTK 3.9.4 `nltk.metrics.agreement.AnnotationTask.alpha` and `nltk.metrics.distance.masi_distance`: local source read and executed on 2026-12-04.
- Project files:
  - `data/annotations/GUIDELINES.md` (v1.1);
  - `docs/adr/` ADR-0002 (sentence offsets) and ADR-0004 (held-out benchmark);
  - `knowledge/nlp-evaluator/annotation-practice.md` and `knowledge/nlp-evaluator/circular-evaluation-and-held-out-sets.md`.

## 6. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| All figures in §2 and §3 | [MEASURED] by `python -m nlp.evaluation.agreement` and `python -m nlp.evaluation.adjudicate`, 2026-12-04, with n as stated |
| Our alpha matches NLTK's `AnnotationTask.alpha` | [MEASURED] 0.6672 vs 0.66718 on these data; unit test `tests/unit/test_agreement.py` |
| The labels are AI-assisted reference labels, not human gold | [VERIFIED] provenance of both passes and the adjudication |
| Run a human spot-check (random 20 records), stratified by component | [RECOMMENDATION] |
| Have a third party re-adjudicate a random sample of decisions to estimate adjudicator bias | [RECOMMENDATION] |
| Adopt conventions C1–C12 in guidelines v1.2 | [RECOMMENDATION] |
