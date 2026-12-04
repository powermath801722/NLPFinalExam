# EDUINTEL NLP evaluation: benchmark runs 1–3, dev-split error analysis and component checks

- **Questions:** How well do EDUINTEL's NLP components match the reference labels? Which kinds of error cause the gaps?
- **Owner:** Validation (`nlp-evaluator`). **Date:** 2026-12-04.
- **Label status:** **AI-assisted reference labels, not human gold.** Benchmark labels come from two AI passes, adjudicated by the pass A annotator (see `reports/annotation-agreement.md`). Dev labels are a single AI pass (pilot). Human spot-check n = 0.
- **Framing:** the scores below are **modest**, and they are measured against AI-assisted labels. They say how closely the system reproduces those labels on 80 abstracts. They do not show that any label is correct, and they say nothing about the literature itself.
- **Published figures:** run 3 on all 80 frozen records is the published primary result. Runs 1 and 2 are disclosed here.

## 1. Benchmark runs: what was measured and why each run exists

| Item | Run 1 | Run 2 | Run 3 (published) |
|---|---|---|---|
| Why it was run | First scoring of a pre-release build | Final build after the claim_cues v1.0.1 spec fix, `unclear` restored, boilerplate stripping and export fixes | Build now enforces the English inclusion criterion with a build-time language check (`inclusion_criteria v1.1`, rules A + B). The map went from 3,638 to 3,555 records. This is criterion enforcement, not tuning. |
| Predictions (sha256) | `a6d71f9a…` (03:12 build) | `bdce64f3…` (07:22 build) | `f4bd1383…` (07:56 build) |
| Frozen ids with predictions | 78 of 80 | 78 of 80 | 76 of 80 |
| Frozen ids without predictions | EJ1362547, EJ1461509 (not in the analysed corpus) | same 2 | same 2, plus W7216583169 and W7217592056 (now outside the map: non-English abstracts) |
| Spec versions | not recorded | claim_cues 1.0.1, design_rules 1.0, taxonomy 1.0 | the same, plus inclusion_criteria 1.1 |
| Scorer | `run_eval.py` as of run 1 (commit not recorded) | HEAD `1be883c` plus the uncommitted ERIC-id canonicalisation (file sha256 `1b8f889e…`) | committed scorer at `dc6c5ad`, same file sha256 `1b8f889e…` |

Common to all three runs:

- **Gold:** `gold.jsonl`, sha256 `b94cb0f6…` (`GOLD.json`), hashed before any system output was read. Dev and benchmark ids are disjoint (tested).
- **Run counting:** `RUNS.json` has `runs` = 3, and every entry has `used_for_tuning: false`. No rule was tuned on benchmark output.
- **Bootstrap:** percentile bootstrap over records, 1,000 resamples, seed 13.
- **Missing predictions:** every frozen id without a prediction is scored as an empty prediction.
- **Published result:** `data/annotations/benchmark/evaluation_result.json` holds the run 3 primary `data` payload (schema 1.2.0, with `spec_versions`, and no text, spans or offsets). The build publishes this file and does not re-score.

**Tables declared before scoring run 3.**

- **Primary:** all 80 frozen records, with out-of-map records as empty predictions. This is what is published.
- **Secondary:** the 76 in-map records that have predictions. It is labelled secondary and is shown only in this report.

Both tables were declared by Atlas before run 3 was scored. Neither was chosen after looking at the numbers. The schema has no `previous_runs` field, so the run history is disclosed here and in `RUNS.json`.

## 2. Benchmark results

### 2.0 Primary: all 80 frozen records (run 3 published)

| Component | Unit and n | Run 1 | Run 2 | Run 3 | Run 3 95% CI |
|---|---|---|---|---|---|
| Entities, exact F1 | 1,440 gold spans | 0.5911 (P 0.7157, R 0.5035) | 0.5911 (same) | **0.5870** (P 0.7221, R 0.4944) | 0.5389–0.6315 |
| Entities, overlap F1 | 1,440 | 0.6963 | 0.6963 | 0.6917 | – |
| Entities, macro-F1 | 8 labels | 0.4427 | 0.4427 | 0.4427 | – |
| Study design, accuracy | 80 records | 0.575 | 0.575 | **0.5625** | 0.45–0.675 |
| Study design, macro-F1 | 80 | 0.4326 | 0.4326 | 0.4307 | – |
| Taxonomy, micro-F1 | 152 gold labels | 0.5603 (P 0.6857, R 0.4737) | same | **0.5603** (same) | 0.4701–0.6383 |
| Taxonomy, macro-F1 | 152 | 0.4895 | 0.4895 | 0.4895 | – |
| Sentence roles, accuracy | 673 sentences | 0.4458 | 0.4517 | **0.4428** | 0.3934–0.4924 |
| Sentence roles, macro-F1 | 673 | 0.3337 | 0.339 | 0.3369 | – |
| Hedged flag, F1 | 686 sentences, 55 positives | 0.6118 | 0.6118 | 0.6118 | 0.4675–0.74 |
| Negated flag, F1 | 686 sentences, 14 positives | 0.6471 | 0.6471 | 0.6471 | 0.40–0.8095 |
| Boosters, causal language | – | not yet evaluated | not yet evaluated | not yet evaluated | – |

Notes on the counts:

- **Sentence roles:** 13 gold `unsure` sentences are excluded. The number of gold sentences with no aligned predicted sentence is 15 in runs 1–2 (the 2 records outside the corpus) and 33 in run 3 (the 4 records without predictions).

**What changed between the runs, stated plainly:**

- **Run 1 → run 2:** only the sentence roles moved, by +0.0059 accuracy (4 sentences). That is inside both confidence intervals, so it is not evidence of an improvement. All other components are identical.
- **Run 2 → run 3:** the changes come from **2 records leaving the map** and nothing else.
  - The two non-English benchmark records now have no predictions, so their gold items become false negatives.
  - Entities lose 13 true positives (725 → 712). Most are AI_SYSTEM: recall 0.8282 → 0.8085.
  - Study design loses 1 correct record (survey recall 0.7895 → 0.7368).
  - Sentence roles lose 4 correct sentences (304 → 300).
  - Taxonomy, hedges and negation are unchanged: the system had produced no true or false positives for these on the two records.
  - All deltas are inside the run 3 confidence intervals.
- **Interpretation:** the language check excludes the records as the inclusion criteria require. The primary figures drop slightly because those records stay in the frozen benchmark, as declared.

### 2.0a Secondary (declared before scoring): the 76 in-map records

This table is shown for transparency only. It is not the published figure.

| Component | Unit and n | Run 3, 76 records | 95% CI |
|---|---|---|---|
| Entities, exact F1 | 1,380 gold spans | 0.6019 (P 0.7221, R 0.5159) | 0.5564–0.642 |
| Entities, overlap F1 | 1,380 | 0.7092 | – |
| Entities, macro-F1 | 8 labels | 0.4545 | – |
| Study design, accuracy | 76 records | 0.5921 (macro-F1 0.4687) | 0.4868–0.6974 |
| Taxonomy, micro-F1 | 140 gold labels | 0.5878 (P 0.6857, R 0.5143) | 0.5022–0.6593 |
| Sentence roles, accuracy | 640 sentences | 0.4656 (macro-F1 0.3882) | 0.4173–0.5144 |
| Hedged flag, F1 | 653 sentences, 52 positives | 0.6341 | 0.481–0.7477 |
| Negated flag, F1 | 653 sentences, 13 positives | 0.6667 | 0.4286–0.8148 |

The secondary set is exactly the 76 frozen records that have predictions. The 4 excluded records are the 2 that left the map and the 2 that were never in the analysed corpus (EJ1362547, EJ1461509).

The secondary figures are higher than the primary ones only because empty predictions are removed. They are not a different system.

### 2.1 Benchmark aggregates that point to causes

These are counts only, from the scored results. Figures are from run 2 unless noted; run 3 differs only through the 2 records that left the map (see §2.0). No benchmark text was read for this section.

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

## 3b. NLTK and spaCy component checks (non-benchmark measurements; MA-007)

These checks test **engineering contracts and labelling**, not accuracy against reference labels. They do not use the benchmark.

- Unless stated otherwise, they were measured on the pre-language-check builds of 2026-12-04 (3,638 records).
- They come from other agents' reports. I cite them here and did not re-run them.

| Check | Measurement | n | Source |
|---|---|---|---|
| ADR-0002 sentence-offset contract (NLTK outputs index spaCy sentences), structural | **0 mismatches** in every check: sentence counts, rows with null tone, row counts, sorting and overlap, cue-in-sentence | all 3,638 shard records (19,834 sentence rows; 1,953 hedge, 1,187 booster and 749 negation cue rows) | `reports/review-nltk-spacy.md` §2, Finding 6 (06:53 build; `scripts/review/check_nltk_spacy_contract.py`) |
| Offset contract, recomputation | 0 / 300 records whose NLTK `[start, end)` list differs from spaCy's; 0 / 1,701 rows whose text differs; 0 / 1,701 rows whose VADER compound differs from the recomputation (tolerance 1e-4) | 300 dev-split records, 2,668 spaCy sentences | same, §2 table B |
| Build/browser parity (same code on CPython) | Same spaCy sentences: identical, 10 / 10. Browser as shipped (normalise + patched Punkt): identical, 8 / 10. The 2 differences are labelled and explained (a Punkt vs spaCy split; © boilerplate stripped in the browser). | 10 dev abstracts | `reports/review-nltk-spacy.md` §3, Finding 10 |
| Parity under Pyodide (native CPython vs worker) | 0 differing fields | 3 abstracts (5 / 4 / 5 sentences) | `reports/pyodide-performance.md` "Parity" (Chromium headless, n = 1 run) |
| VADER labelling | Confirmed as exploratory, sentence-level evaluative tone, never presented as effectiveness. The caveat string appears in the JSON and the UI ("Tone (VADER, exploratory)", "not a measure of whether anything works"). Corpus VADER sentence median 0.3182 over 30,864 spaCy sentences on the 3,638-record build; **final build (3,555 records): median 0.34 over 30,072 sentences** (`docs/nlp-nltk.md` §3.2, read from `site/data/nltk_stats.json`). | 30,072 sentences (final) | `reports/review-nltk-spacy.md` Finding 3 and Finding 16 |
| EntityRuler share of entities | Ruler 42,061 vs NER 24,095 (the NER figure counts all OntoNotes labels). That gives 63.6% if read naively, but **80.1% of emitted entities** (42,061 / 52,483). Finding 12 is **resolved**: `spacy_stats.source_counts` now counts emitted entities only. **Final build (3,555 records): ruler 41,681 vs NER 9,450, a ruler share of 81.5%** (`docs/nlp-spacy.md`, read from `site/data/spacy_stats.json`). | 3,555 records (final) | `reports/review-nltk-spacy.md` Finding 12 |
| spaCy throughput | Build stage `analysis_spacy`: 34.8 s for 3,638 records with `n_process` = 2, about 105 records/s (36.9 s in the 06:53 build). **Final build: 33.6 s for 3,555 records** (`docs/nlp-spacy.md` §2.6, from `site/data/build_info.json`). This is one machine, and load varies. | 3,555 records (final) | `reports/build-report.md` stage timings; `reports/review-nltk-spacy.md` §5, item 5 of the proposed doc edits |
| Published spaCy accuracy | `en_core_web_sm` 3.8.0 reports ents_F 0.8433 (P 0.8430, R 0.8436) on **OntoNotes 5** (news, web and broadcast text). **This does not apply to academic abstracts or to EDUINTEL's labels.** On our benchmark the full system (EntityRuler + NER) reaches exact F1 0.5870 on 8 different labels (run 3, n = 1,440 spans). The two numbers are not comparable, and the published figure must never be shown as EDUINTEL accuracy. | – | `docs/spacy-research.md` model table and domain caveat; CLAUDE.md §10 |

**What these checks do and do not show.**

- **Shown:** the layers agree on offsets, the browser computes what the build computes (with labelled exceptions), and VADER is labelled as tone.
- **Not shown:** whether any NLTK or spaCy output is correct. Correctness is only measured by the benchmark (§2) and the dev analysis (§3).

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
- **Missing records:** records without predictions lower the primary figures slightly. That is 2 records in runs 1–2 and 4 in run 3: the 2 that left the map under inclusion_criteria v1.1, plus the 2 never analysed. They are counted as empty predictions, not removed. The secondary 76-record table (§2.0a) shows the effect.
- **Scorer fix between runs:** in run 1, `run_eval` looked up predictions by the exact gold `record_id`. A dev run without `ERIC:` aliases had produced spurious "no prediction" rows. Run 1 was not affected, because Pipeline's file contained the aliases and its 2 missing records are truly absent. Before run 2, the scorer was changed to canonicalise ids (`canonical_predictions`; conflicting alias rows raise an error), with a unit test. A check on the dev labels gives identical metrics with and without alias rows. Run 2 still has the same 2 truly missing records.

## 6. Sources

- `data/annotations/benchmark/evaluation_result.json`, `RUNS.json`, `GOLD.json` (2026-12-04).
- `reports/annotation-agreement.md`; `data/annotations/GUIDELINES.md` (v1.1).
- Docs and knowledge notes: `docs/adr/` (ADR-0002, ADR-0004); `knowledge/nlp-evaluator/circular-evaluation-and-held-out-sets.md`, `knowledge/nlp-evaluator/annotation-practice.md`.
- Component checks (§3b): `reports/review-nltk-spacy.md`, `reports/pyodide-performance.md`, `reports/build-report.md`, `docs/spacy-research.md` (cited, not re-run).
- Dev measurement: `pipeline.analysis.analyze_corpus` + `nlp.evaluation.run_eval.evaluate_full` on `dev/pilot_pass_a.jsonl`, run locally 2026-12-04 (spaCy 3.8.18, `en_core_web_sm` 3.8.0, nltk 3.9.4).

## 7. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Benchmark figures (§2) | [MEASURED] runs 1–3, n as stated; run 3 primary (80 records) published |
| Component checks (§3b) | [MEASURED] by other agents; cited from their reports, not re-run by Validation |
| Dev figures and error lists (§3) | [MEASURED] on 10 dev records, single AI pass |
| Causes named in §3.2 item 2 and §3.4 (cue or lexicon contents) | [UNVERIFIED]: the evaluator did not read the cue lists; owners should confirm on dev |
| §4 recommendations | [RECOMMENDATION] |
