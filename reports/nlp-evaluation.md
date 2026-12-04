# EDUINTEL NLP evaluation: benchmark runs 1 and 2, and dev-split error analysis

- **Questions:** How well do EDUINTEL's NLP components match the reference labels? Which kinds of error cause the gaps?
- **Owner:** Validation (`nlp-evaluator`). **Date:** 2026-12-04.
- **Label status:** **AI-assisted reference labels, not human gold.** Benchmark labels come from two AI passes, adjudicated by the pass A annotator (see `reports/annotation-agreement.md`). Dev labels are a single AI pass (pilot). Human spot-check n = 0.
- **Framing:** the scores below are **modest**, and they are measured against AI-assisted labels. They say how closely the system reproduces those labels on 80 abstracts. They do not show that any label is correct, and they say nothing about the literature itself.
- **Published figures:** run 2 is the final, published run. Run 1 is disclosed here.

## 1. Benchmark runs: what was measured

| Item | Run 1 | Run 2 (final, published) |
|---|---|---|
| Benchmark | 80 held-out records (`FROZEN.json`); dev and benchmark ids are disjoint (tested) | same |
| Gold | `gold.jsonl`, sha256 `b94cb0f6…` (`GOLD.json`); hashed before any system output was read | same file and hash |
| Predictions | copy of `build/predictions/benchmark_predictions.json` from 03:12, sha256 `a6d71f9a…` | final build, 07:22, sha256 `bdce64f3…` |
| Spec versions | not recorded | `claim_cues v1.0.1`, `design_rules v1.0`, `taxonomy v1.0`, read from `data/metadata/*.json` |
| Scorer | `run_eval.py` as of run 1 (scorer commit not recorded in `RUNS.json`) | HEAD `1be883c` **plus an uncommitted change** to `nlp/evaluation/run_eval.py` (file sha256 `1b8f889e…`; recorded in `RUNS.json`). The change canonicalises ERIC ids and alias rows and records run metadata. No metric definition changed. |
| Missing predictions | 2 (EJ1362547, EJ1461509), scored as empty predictions | 2, the same records |
| Run count | `RUNS.json` `runs` = 2; `benchmark_used_for_tuning: false` | |
| Bootstrap | percentile bootstrap over records, 1,000 resamples, seed 13 | same |
| Published result | – | `data/annotations/benchmark/evaluation_result.json`: the `data` payload, schema 1.2.0, with `spec_versions` and no text, spans or offsets. The build publishes this file and does not re-score. |

**Why run 2 exists.** Run 1 scored a pre-release build. Between the two runs, the system received changes that Atlas listed:

- the claim_cues v1.0.1 spec fix;
- restoring the `unclear` direction;
- boilerplate stripping;
- export fixes.

These were developed without looking at benchmark output. No rule was tuned on the benchmark. Run 2 scores the final build and is the last scoring run.

The schema does not allow a `previous_runs` field, so the run 1 disclosure lives in this report and in `RUNS.json` only.

## 2. Benchmark results (n = 80 records), run 1 vs run 2

| Component | Unit and n | Run 1 | Run 2 (published) | Run 2 95% CI | Delta |
|---|---|---|---|---|---|
| Entities, exact match | 1,440 gold spans | F1 0.5911 (P 0.7157, R 0.5035) | F1 0.5911 (P 0.7157, R 0.5035) | 0.5442–0.6349 | 0 |
| Entities, overlap match | 1,440 gold spans | F1 0.6963 | F1 0.6963 | – | 0 |
| Entities, macro-F1 | 8 labels | 0.4427 | 0.4427 | – | 0 |
| Study design | 80 records | accuracy 0.575, macro-F1 0.4326 | accuracy 0.575, macro-F1 0.4326 | 0.4625–0.675 | 0 |
| Taxonomy, micro | 152 gold labels | F1 0.5603 (P 0.6857, R 0.4737); macro-F1 0.4895 | same | 0.4701–0.6383 | 0 |
| Sentence roles | 673 sentences (13 `unsure` excluded; 15 gold sentences unaligned with the predicted sentences, all in the 2 missing records) | accuracy 0.4458, macro-F1 0.3337 | accuracy 0.4517, macro-F1 0.339 | 0.4032–0.497 | +0.0059 (+4 sentences) |
| Hedged flag | 686 sentences, 55 gold positives | F1 0.6118 | F1 0.6118 | 0.4675–0.74 | 0 |
| Negated flag | 686 sentences, 14 gold positives | F1 0.6471 | F1 0.6471 | 0.40–0.8095 | 0 |
| Boosters, causal language | – | not yet evaluated | not yet evaluated | – | – |

**What changed between the runs.**

- The only measurable change is sentence roles: 4 more sentences correct.
  - Objective recall rose from 0.2542 to 0.2881.
  - Objective→background fell from 62 to 60.
  - Method precision rose from 0.6914 to 0.7089.
- The +0.0059 change lies well inside both runs' confidence intervals. **It is not evidence of an improvement.**
- Every other scored component is identical between the runs, although the predictions file changed (different sha256).
- The run 2 changes therefore did not move entities, design, taxonomy or the flags on this benchmark.
- Finding *direction* (where `unclear` was restored) is not a scored component of `run_eval` yet. Run 2 therefore cannot show any effect of that fix.

### 2.1 Benchmark aggregates that point to causes

These are counts only, taken from `evaluation_result.json` (run 2; identical to run 1 except where noted). No benchmark text was read for this section.

**Entities: recall by label.**

| Label | Recall | Gold spans | Precision |
|---|---|---|---|
| AI_SYSTEM | 0.8282 | 611 | 0.8605 |
| DATASET | 0.75 | 16 | – |
| ORG | 0.3226 | 31 | 0.0943 (96 false positives) |
| RESEARCH_METHOD | 0.3282 | 195 | 0.5079 |
| LEARNING_OUTCOME | 0.2973 | 222 | – |
| EDU_TECH | 0.2258 | 31 | – |
| POPULATION | 0.1804 | 327 | – |
| POLICY_FRAMEWORK | 0.1429 | 7 | – |

Overall entity recall (0.50) is held up by AI_SYSTEM. Every other high-frequency label has recall below one third.

**Roles.** Rows are gold labels and columns are predictions.

- The largest cells are method→background 73, objective→background 60 (62 in run 1) and finding→background 49. Background has recall 0.8673 but precision only 0.2993 (0.2972 in run 1).
- Next come recommendation→interpretation 37 and finding→interpretation 37.
- Recommendation recall is 0.087 (n = 46).

**Design.**

- `unclassified` is predicted 12 times but is correct only once (precision 0.0833).
- conceptual→unclassified: 5 records. position→unclassified: 3 records.
- Per-class recall: conceptual 0.3333 (n = 9), position 0.25 (n = 8), literature review 0.25 (n = 4).
- systematic_review, survey and mixed_methods do well: F1 1.0 (n = 7), 0.8108 (n = 19) and 0.7692 (n = 7).
- Several classes have n of 6 or less, so their per-class figures cannot be interpreted.

## 3. Dev-split error analysis (where the failure categories come from)

**Data.**

- The 10 pilot records (`data/annotations/dev/PILOT.json`, which lie inside `SAMPLE.json`) are labelled in `dev/pilot_pass_a.jsonl`. They are a single AI pass made while the guidelines were being finalised.
- The system was run on the dev sample in-process on 2026-12-04, with the same `pipeline.analysis.analyze_corpus` the build uses.
- Scoring is `run_eval.evaluate_full` on the dev split. This is not a benchmark run.
- With n = 10, the dev figures only show where to look. The categories below come from reading every dev error. Quotes are limited to ids and short spans.

| Dev component | n | Figure |
|---|---|---|
| Entities, exact | 177 gold spans | P 0.6484, R 0.4689, F1 0.5443 |
| Entities, overlap | 177 gold spans | F1 0.6426 |
| Design | 10 records | accuracy 0.6 (CI 0.3–0.9), macro-F1 0.4407 |
| Roles | 81 sentences | accuracy 0.4568 (CI 0.3404–0.5844), macro-F1 0.2886 |
| Taxonomy | 17 gold labels | micro-F1 0.5714 |
| Hedged | 4 gold positives | F1 0.8889 |
| Negated | 1 gold positive | F1 0.6667 |

The dev pattern matches the benchmark aggregates: entity recall is near 0.5, roles fall to `background`, and non-empirical design labels are weak.

### 3.1 Entities: why recall is about 0.50

Counts are dev false negatives (FN) and false positives (FP) from the 10 pilot records.

1. **Bare group nouns are not matched** (largest category, about 25 of 41 POPULATION FN).
   - "students", "teachers", "learners", "faculty" and "language lecturers" are missed: W4415521814, W7215258612, W7124175010, W4412361194, W7204479880.
   - The guidelines label bare group nouns as POPULATION. The ruler does not, apparently by design, because these nouns are ambiguous.
   - This single mismatch explains most of the POPULATION recall of 0.18 on the benchmark.
   - Decision needed (Syntax and Method): either add gated patterns, or report POPULATION with bare nouns excluded and say so.
2. **Education-level acronyms and variants.**
   - Missed: "HE" and "HEIs" (W4320926820); "HLIs" (W7140224158, where the NER labels it GPE); "SWDs" (EJ1501927).
   - "higher education institutions" is cut to "higher education". This gives 3 FP and 3 FN on exact match.
3. **Boundary disagreements on modifier + head.** These are counted as both an FP and an FN on exact match, and are recovered by overlap (dev F1 0.54→0.64; benchmark 0.59→0.70). Examples, gold vs predicted:

   | Gold | Predicted |
   |---|---|
   | "stepwise multiple regression" | "multiple regression" |
   | "descriptive qualitative approach" | "qualitative approach" |
   | "open-ended questionnaires" | "questionnaires" |
   | "mixed-methods research design" | "mixed-methods" |
   | "generative AI models" | "generative AI" |
   | "LLM agents" | "LLM" |
   | "Education Copilot" | "Copilot" |

   These follow guideline rules §3.1 r3, r10 and r11. The patterns stop at the shorter form.
4. **Outcome constructs missing from the lexicon** (16 LEARNING_OUTCOME FN). Examples: "job satisfaction", "technological competency", "agency", "comprehension", "originality", "AI awareness" (W4412361194, W7204479880, EJ1501927, W7215258612, W7140224158). Benchmark LEARNING_OUTCOME recall is 0.30.
5. **Statistical NER as ORG produces false positives** (22 dev FP; benchmark ORG precision 0.0943).
   - Theory and framework names are tagged ORG: "Cultural-Historical Activity Theory" and "CHAT" (EJ1501927); the PRISMA expansion (W4320926820).
   - Parts of product names: "Smart" in "Smart UEnglish" (EJ1444235).
   - Excluded office tools: "Google Forms", "WhatsApp" (W4412361194).
   - Acceptance-model constructs: "Perceived Usefulness", "PEU" (W7124175010).
   - A statistic: "Pearson" in "Pearson's r" (W7204479880).
6. **Non-English abstract.** W7139954065 is Spanish. It produces 11 of the 22 dev ORG FP (Spanish noun phrases tagged ORG), and its tool names are missed ("ChatPDF", "Roshi", "Conker").
7. **Smaller categories:**
   - Methods named by generic nouns ("correlation", "regression", "stratified random sampling"; W4412361194) are missed.
   - "experimental group" and "control group" are predicted as RESEARCH_METHOD, but the guidelines exclude group names (EJ1444235).
   - Named apps introduced by the paper ("Smart UEnglish") and "blockchain" are missed as EDU_TECH: 0 of 6 found on dev, and benchmark recall is 0.23.

### 3.2 Sentence roles: why accuracy is about 0.45

Dev confusion, rows = gold: method→background 14 of 22, finding→background 7 of 21, finding→interpretation 7, objective→background 4 of 10, recommendation→interpretation 3 of 5.

1. **`background` is the fallback, and method sentences lack the cues that would trigger `method`.**
   - Procedural sentences fall to background when they have no cue verb from the list: "were categorized", "were designed", "instruments were utilized", "the study was quantitative", "the approach includes", "data were analyzed".
   - Examples: EJ1444235 S1–S2; W4412361194 S1–S2; W7140224158 S3–S4; W7215258612 S1–S2; W7204479880 S2.
   - This is the largest benchmark cell (73).
2. **Objective cues fail on common aim frames.**
   - "This research aims to" (W7215258612 S0), "This systematic literature review aims to" (W7140224158 S2) and "This study introduced an app" (EJ1444235 S0) all came out as background.
   - Benchmark objective recall is 0.2881 in run 2 (0.2542 in run 1). The aim cue probably does not fire when the subject is "This research/review", or a later rule overrides it. **Unverified:** I did not read `claim_cues.json`'s cue lists; Syntax/Evidence should check on dev.
3. **Findings without an explicit "results show" frame.**
   - Review findings enumerated with "Firstly/Secondly/Thirdly" (W4320926820 S5–S7).
   - "Three theme categories were thematically identified" (W7140224158 S6).
   - Correlation and regression results stated directly (EJ1444235 S4–S5).
   - Even "Findings show that no …" became background (W7140224158 S7), possibly because a negation or scope rule suppressed the finding cue.
4. **Hedged findings are pushed to interpretation.**
   - Findings that contain "indicating", "would", "may" or "reveal … but" become interpretation (W7124175010 S4, W7140224158 S9, W7215258612 S6).
   - The guidelines (§6.2 r1–r3) keep the main-clause result as a finding.
5. **Recommendations framed as a need.**
   - "results suggest the need for …" (W7204479880 S6), "recommends that … need to …" (W7140224158 S11) and "highlights the need" (W7139954065 S7) become interpretation.
   - The guidelines (§6.2 r3) call these recommendation. Benchmark recommendation recall is 0.087.
6. **Future-work false positives:**
   - A relative clause ("which can be validated in future research", W7140224158 S10; gold: interpretation, §6.2 r6).
   - "implications for future research, practice and policy" (EJ1501927 S4; gold: recommendation).
7. **Non-English:** all role cues fail on W7139954065. Its 4 method sentences fall to background.

### 3.3 Study design: why macro-F1 is about 0.43

There are 4 dev errors in 10 records:

1. **Non-empirical papers have no positive cue, so the system abstains or picks a weak empirical cue.**
   - EJ1501927 (conceptual) was labelled design_based_research at low confidence from one indirect cue ("design principles").
   - On the benchmark this is the dominant pattern: conceptual→unclassified 5, position→unclassified 3, and `unclassified` precision 0.08.
   - Conceptual and position papers rarely say "this conceptual paper". Their signal is the absence of data plus argumentative framing, which a cue matcher does not capture.
2. **Systematic review read as literature review.**
   - W4320926820 reports a PRISMA-based search, and the system's own cue list includes the PRISMA cue. The primary label was still literature_review, at high confidence.
   - Precedence ranks systematic_review above literature_review, so this looks like a resolution or confidence problem. Pipeline/Method should check it on this dev record.
3. **Open-ended questionnaire read as survey.**
   - W7215258612 is a self-described descriptive qualitative study using "open-ended questionnaires". It was labelled survey.
   - `design_rules` names open-ended items as a confusion for survey. The counter-cue did not cancel "questionnaires", and survey outranks qualitative.
4. **Non-English:** W7139954065 (Spanish, a qualitative design stated in Spanish) → unclassified.

### 3.4 Taxonomy and flags (brief)

- **Taxonomy:** dev micro-F1 is 0.5714 (n = 17 labels); benchmark recall is 0.4737. Long-term consequences has benchmark recall 0 (n = 9), and teacher productivity has recall 0.29 (n = 17). On dev:
  - "job satisfaction" was mapped to institutional_governance instead of teacher_workload (W4412361194);
  - W7139954065 got no category.
- **Hedges:** benchmark recall is 0.4727 against precision 0.8667. The gold applies the §7 list, including "indicate/indicating". Adjudication found this was the most common cue missed even by one annotation pass (reports/annotation-agreement.md §2). Whether the lexicon includes it is **unverified**, because I did not open the lexicon.
- **Negation:** precision 0.55 on 14 gold positives. That n is too small to diagnose.

## 4. Recommendations, ordered by expected gain

| # | Recommendation | Owner | Expected effect |
|---|---|---|---|
| 1 | Decide how bare group nouns (POPULATION) are handled: gated patterns, or a scoring scope that excludes them and says so | Syntax, Method | Largest recall gain |
| 2 | Extend patterns to the guideline boundaries (modifier + head for methods; AI + system head) | Syntax | Turns overlap-only matches into exact matches (+0.10 F1 between exact and overlap on both splits) |
| 3 | Suppress NER ORG on theory, framework and statistic names, and on non-English text | Syntax | Fixes most ORG false positives |
| 4 | Role cues: add procedural passives and aim frames; keep the main-clause result as finding under hedges; map "need for / need to" frames to recommendation | Evidence, Syntax | Targets the 3 largest confusion cells |
| 5 | Design: add a non-empirical rule (no data + argumentative framing → conceptual/position at low confidence); check systematic vs literature review resolution and the open-ended-questionnaire counter-cue | Method, Pipeline | Targets conceptual/position recall |
| 6 | Language gate: flag non-English abstracts and report them separately rather than run English cues on them | Pipeline | Removes a whole error class |

Every change must be developed and checked on the dev split. The benchmark is re-scored once, at the next release, as run 2, with before and after figures reported.

## 5. Limitations

- **Labels:** all labels are AI-assisted reference labels, not human gold. The benchmark adjudicator also wrote pass A. Dev labels are a single AI pass made before the guidelines were frozen, so a few dev "errors" may be label errors (for example, the pilot labels "AI functions" as one AI_SYSTEM span).
- **Dev sample size:** n = 10 labelled records. The failure categories are qualitative, and the dev rates are imprecise (design accuracy CI 0.3–0.9).
- **Rare classes:** benchmark classes with n ≤ 5 (case study, observational, design-based research, limitation, knowledge retention, policy framework) cannot support per-class claims.
- **Missing records:** the 2 benchmark records missing from the predictions lower every benchmark figure slightly. They are counted as empty predictions, not removed.
- **Scorer fix between runs:** in run 1, `run_eval` looked up predictions by the exact gold `record_id`. A dev run without `ERIC:` aliases had produced spurious "no prediction" rows. Run 1 was not affected, because Pipeline's file contained the aliases and its 2 missing records are truly absent. Before run 2, the scorer was changed to canonicalise ids (`canonical_predictions`; conflicting alias rows raise an error), with a unit test. A check on the dev labels gives identical metrics with and without alias rows. Run 2 still has the same 2 truly missing records.

## 6. Sources

- `data/annotations/benchmark/evaluation_result.json`, `RUNS.json`, `GOLD.json` (2026-12-04).
- `reports/annotation-agreement.md`; `data/annotations/GUIDELINES.md` (v1.1).
- Docs and knowledge notes: `docs/adr/` (ADR-0002, ADR-0004); `knowledge/nlp-evaluator/circular-evaluation-and-held-out-sets.md`, `knowledge/nlp-evaluator/annotation-practice.md`.
- Dev measurement: `pipeline.analysis.analyze_corpus` + `nlp.evaluation.run_eval.evaluate_full` on `dev/pilot_pass_a.jsonl`, run locally 2026-12-04 (spaCy 3.8.18, `en_core_web_sm` 3.8.0, nltk 3.9.4).

## 7. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Benchmark figures (§2) | [MEASURED] run 1, n as stated |
| Dev figures and error lists (§3) | [MEASURED] on 10 dev records, single AI pass |
| Causes named in §3.2 item 2 and §3.4 (cue or lexicon contents) | [UNVERIFIED]: the evaluator did not read the cue lists; owners should confirm on dev |
| §4 recommendations | [RECOMMENDATION] |
