# Validity audit (pre-registration)

**Status:** initial version, pre-registered on 2026-12-04 before any classifier output, aggregate or UI copy exists. · **Auditor:** Evidence (`evidence-expert`) · **Reviewer:** Scholar (`academic-research`) · **Audit run:** Phase 10

## 1. Purpose and question

Do EDUINTEL's analytical conclusions, data files and interface wording stay within what an abstract-only, rule-based research map can support? The audit checks for overclaiming, for causal or evaluative wording in EDUINTEL's own voice, for vote counting and hidden scores, and for gap or conflict views that read as verdicts.

The checklist below is fixed **before** the outputs exist, so the audit cannot be tuned to pass. Any later change to it is logged in §7, with the reason and date. Changes made after the Phase 10 run started are reported separately.

## 2. Scope and inputs (to be recorded at audit time)

| Input | Record at audit time |
|---|---|
| Snapshot | `data/raw/snapshot-YYYY-MM-DD.json`, `corpus_sha256` |
| Build | `site/data/build_info.json` (pipeline_version, library versions) |
| Spec versions | claim_cues, evidence_profile_spec, gap_matrix_spec, taxonomy, design_rules |
| Evaluation | `site/data/evaluation.json` (benchmark run count, per-component metrics, label provenance) |
| Files audited | `site/data/*.json`, `site/index.html`, `site/js/**`, `site/css/**`, `docs/*.md` shown or linked from the site, `README.md` |
| Rendered pages | Every view at 360 px and desktop width (screenshots by qa-engineer) |

## 3. Method

1. **Automated string scan** over `site/` (HTML, JS, JSON) and the user-facing docs, using the forbidden-term lists in §4.1. Each hit is reviewed in context. A hit on the methodology page that *explains* a term (for example "GRADE rates certainty…") is allowed and noted.
2. **Automated data checks** (§4.2–4.5), run as scripts or pytest against `site/data/`. The command and its exact result are recorded.
3. **Manual review** of every rendered view against §4.3–4.8. Each item is marked pass, fail or n/a, with a file reference.
4. **Sample check of claims:** take 20 conflict entries, 20 causal-wording flags, 20 flagged gap cells and 20 profile counts, sampled with a recorded seed. Check each against its source records. Numbers must match, quotes must be verbatim, and the sentence role must be plausible. These are audit samples, not benchmark scores, and are reported with n.
5. **Findings** are numbered and marked blocking, major or minor, each with a file reference and a suggested fix. Blocking findings stop the release.

## 4. Checklist

### 4.1 Language in EDUINTEL's own voice

Blocking if any of these appears outside a quotation or an explanatory methodology passage:

- [ ] "research shows", "studies show", "evidence shows", "studies prove", "proves", "demonstrates that AI"
- [ ] "AI improves", "AI works", "AI is effective", "AI harms", "effective / ineffective" as EDUINTEL's judgement
- [ ] "strong evidence", "moderate evidence", "weak evidence", "promising evidence", "high/low certainty", "high/low quality", "risk of bias: low/high"
- [ ] "most studies", "the majority of studies", "N% of studies", "consensus", "the literature agrees", "the evidence is contradictory"
- [ ] "research gap discovered", "no one has studied", "the literature ignores", "understudied" without "in this corpus"
- [ ] "EDUINTEL found", "our analysis shows that X causes Y"
- [ ] "causes", "leads to", "impact of X on Y" in EDUINTEL's own sentences, unless quoting an author
- [ ] "sentiment of the research", "positive research", or tone used as an effectiveness word

Major if missing:

- [ ] Counts are phrased "N records in this corpus …" (not "N studies", "N papers show").
- [ ] Quotes are labelled "reported finding (authors' words)", "authors' interpretation", "limitation stated by the authors" or "future research suggested by the authors".
- [ ] Direction labels use the attributed display strings ("Authors report a favourable result"), never bare "positive/negative".

### 4.2 No hidden scores or vote counts (data files)

Blocking:

- [ ] No key named `effect_size`, `quality_score`, `risk_of_bias`, `certainty`, `evidence_score`, `evidence_strength`, `works`, `verdict`, `score`, `grade`, `rating`, `rank`, `share_positive`, `percent_positive`, `net_direction`, `pooled_n`, `total_participants`, `gap_score`, `importance`, `priority`, `confirmed_gap` in any `site/data/*.json`.
- [ ] No percentage, ratio or net value computed over reported directions anywhere in data or UI.
- [ ] No sum or mean of extracted sample sizes anywhere.
- [ ] VADER tone does not appear in the evidence profiles, conflicts, gap matrix or design labels, and is not an input to them (code read of `nlp/classification/claims.py`, `nlp/advanced/gaps.py` and the profile aggregation).

### 4.3 Evidence profiles

- [ ] The caption "Descriptive counts from abstracts. Not a quality or certainty rating." is present verbatim on every profile (blocking).
- [ ] Every facet shows all values, including `unclassified`, `unclear`, `not_stated`, `not_reported` and zeros (major).
- [ ] Direction bars use one neutral colour, in fixed order, and are not sorted by count (major).
- [ ] The partial year is marked (minor).
- [ ] Each facet sums to `n_records` (major; automated).
- [ ] Every count opens exactly the counted records (major; 20-count sample).
- [ ] The "What this profile cannot tell you" box is present (major).
- [ ] The N band × direction table carries the Cheung & Slavin reporting-pattern caption (major).
- [ ] The design facet does not imply a hierarchy, either visually (no colour ramp by design) or in wording (major).

### 4.4 Causal-wording cues

- [ ] Flags are worded as cues about the text: "Causal wording in an abstract classified as non-experimental" (blocking if worded as an accusation, error, or "misleading").
- [ ] No red, error-style or warning-triangle styling that implies fault (major).
- [ ] The tooltip shows the matched cue, the sentence role and the design label with its confidence (major).
- [ ] Negated causal sentences and objective or background sentences are not flagged (major; 20-flag sample).
- [ ] The display gate is respected: "Accuracy not yet evaluated" is shown until precision is published (major).

### 4.5 Conflict view

- [ ] Every entry links its source (DOI or landing page) and its record card, on both sides (blocking).
- [ ] Minimum support of at least 2 records on each side is applied, and the rule is shown on the page (major).
- [ ] Column headers carry no counts. There are no totals, ratios, bars or winner (blocking if any vote-count display exists).
- [ ] Entries are ordered by year then id, never by citations or tone (minor).
- [ ] The caption is present verbatim, and "differences to check" is shown (major).
- [ ] Quotes are verbatim (20-entry sample; blocking if any quote is altered).
- [ ] Retracted records never appear (blocking; automated).

### 4.6 Gap matrix and future work

- [ ] The title is "Apparent gaps in this corpus". The flag text is "Potential gap in this corpus, requires human verification." (blocking).
- [ ] The flagging rule and thresholds are stated on the page (major).
- [ ] Unspecified and unclassified columns, unclassified rows, sparse rows and hatched cells are never flagged (major; automated).
- [ ] No red or alarm colours, and counts are printed in cells (major).
- [ ] Verification status is shown as text, and nothing reads as confirmed without a recorded human check (blocking).
- [ ] Future-work sentences are verbatim, attributed and linked, and are never summarised into "the literature needs…" (major).
- [ ] There is no "top gaps" list and no sorting by gap (minor).
- [ ] The design grid carries the caveat that few experimental records is not a shortcoming for non-causal questions (major).

### 4.7 Corpus-level honesty

- [ ] Statements that the site is "not a systematic review" and "a seeded sample, not a census" are present (owner Method; checked here) (blocking).
- [ ] The retracted-records panel exists and its count matches the flow counts (major).
- [ ] Citation counts carry "as of {snapshot date}", and there is no citation-weighted ranking of evidence (major).
- [ ] The publication-bias caveat appears on any chart of reported directions (major).
- [ ] Anchor syntheses are labelled correctly: Kasneci et al. 2023 as a position paper, and no retracted work listed (major).
- [ ] AI-assisted labels are disclosed as "AI-assisted reference labels, not human gold" wherever metrics are shown (blocking).
- [ ] Every number in the UI comes from generated JSON, with none typed by hand (major; grep for digits in HTML and copy strings).

### 4.8 Spec-to-implementation fidelity

- [ ] The rules_version stamps in outputs match the spec versions in `data/metadata/` (major).
- [ ] All `test_cases` in `claim_cues.json` are implemented as tests and their actual results are reported. Failures are listed, not hidden (major).
- [ ] `tests_required` in the profile and gap specs are implemented (major).
- [ ] Rule files contain no benchmark text (ADR-0004; automated by Validation) (blocking).

## 5. Pre-registered decision rules

- Release is blocked while any blocking item fails.
- Major items need a fix, or a written acceptance by Atlas with the reason, before release.
- Minor items are logged for the next version.
- Audit sample results are reported as "k of n checked items passed" with the seed. They are never extrapolated to an accuracy claim.

## 6. Results

Run on 2026-12-04. See "Phase 10 audit of built outputs (2026-12-04)" at the end of this file. The checklist above was not changed.

## 7. Change log

| Date | Change | Reason |
|---|---|---|
| 2026-12-04 | Initial pre-registration | Step 6, Phases 2 and 5 |

## Sources

- Specs audited against: `data/metadata/claim_cues.json`, `data/metadata/evidence_profile_spec.json`, `data/metadata/gap_matrix_spec.json`, `docs/evidence-framework.md`
- Project rules: CLAUDE.md §§1, 7, 8, 9, 10; ADR-0001, ADR-0003, ADR-0004
- `docs/research-methodology.md` §§2.11, 4.2 (language rules, no GRADE-like labels)
- `knowledge/evidence-expert/grade-evidence-certainty.md` (QA string search suggestion), `publication-bias-small-study-effects.md` (no vote-count headlines), `causal-language-and-spin.md` (tag, do not judge). Verified: 2026-12-03

---

## Phase 10 audit of built outputs (2026-12-04)

**Auditor:** Evidence (`evidence-expert`), with Scholar's (`academic-research`) view on the taxonomy · **Reviewer:** Scholar · **Status:** completed; the release gate in §5 is **not met** (5 blocking findings open, 1 resolved during the audit).

### A. Inputs and what was audited

| Item | Value |
|---|---|
| Build report | `reports/build-report.md` (Pipeline, 2026-12-04) |
| Snapshot | `data/raw/snapshot-2026-12-04.json`, `corpus_sha256` 9a35ead3e2e5…, 3,638 records analysed, 6 retracted excluded |
| Builds audited | (1) build written 06:38 UTC with `claim_cues v1.0.0` (all measurements below were taken on it first); (2) build written 06:53:04 UTC with `claim_cues v1.0.1`, started by another agent at 06:50:03, after this audit changed the spec at 06:47:58 (§E). Key numbers were re-measured on build 2 and are given for both where they differ. |
| Spec versions | `claim_cues` v1.0.0 → v1.0.1 (this audit), `evidence_profile_spec v1.0.0`, `gap_matrix_spec v1.0.0`, `design_rules v1.0` |
| Front end | `site/index.html` and `site/js/**` at commit 004a9e4 (Interface's Phase 9 fixes, 06:53:55 UTC). The first scan ran at 94ea450; every finding below was re-checked at 004a9e4, and line numbers refer to 004a9e4. |
| Evaluation | `site/data/evaluation.json` (benchmark run 1; label provenance "AI-assisted reference labels, not human gold", human spot-check n = 0) |

**Method.** (1) Scripted regex scan of every user-facing string in `site/index.html`, `site/js/**/*.js` and `site/data/*.json` (record text fields excluded because they are the authors' words), with each hit read in context. (2) Scripted data checks on `evidence_profile.json`, `conflicts.json`, `gap_matrix.json`, `records_index.json` and the record shards. (3) Code read of `nlp/advanced/evidence.py`, `nlp/advanced/gaps.py`, `nlp/classification/claims.py` and `pipeline/export/records.py`. (4) `pytest`. Samples use fixed seeds and are reported as "k of n checked". They are never extrapolated to an accuracy claim (§5).

### B. Findings

Severity follows the pre-registered §4 checklist and §5 decision rules. "Owner" is the agent who should make the fix.

#### Blocking

**P10-01 (blocking, resolved at 004a9e4 by Interface): the Gap Observatory could not read the built gap matrix.** At 94ea450, `site/js/views/gaps.js` looked up cells by category × population × design group. The build exports two 2-D grids and puts the sentinel `"all"` on the other axis (`nlp/advanced/gaps.py:158`). The heatmap therefore printed "n/a" in every cell, the population grid was never drawn, and the inspector always said "This combination is not in the matrix." Interface's commit 004a9e4 now draws both grids (`gaps.js` `AXES`, lines 19-37). It also stops claiming "No records fall in this cell" when a cell holds more than 12 records whose ids the build does not list. **Re-check:** code read only. Quality must confirm the rendered counts in the browser.

**P10-02 (blocking, open): conflict columns carry counts.** `site/js/views/shared.js:62-63` puts `(n)` in each direction column's heading and in its `aria-label`. This is a side-by-side tally, which pre-registered §4.5 and `claim_cues.json` `conflict_detection.display_rules` forbid ("Column headers carry no counts"). The counts are also truncated: `nlp/advanced/evidence.py:22,94` keeps at most 30 sentences per side. In learning_achievement (all populations) the heading would read "(30)" for favourable results while `n_records` is 66. **Fix (Interface):** remove the count from the `h4` and the `aria-label`. Keep the neutral summary line, but make it say "M sentences shown of N records". **Fix (Pipeline):** export a `truncated: true` flag per group.

**P10-03 (blocking, open): conflict entries do not link their sources.** Each entry links only to the EDUINTEL record card (`shared.js:71`). There is no DOI or landing-page link, and no citation (authors, year). `conflicts.json` items have no `doi` or `source_url` field (`evidence.py:79-82`), and `records_index.json` has no DOI column. The spec requires `doi_or_source_url` and a citation on both sides (`claim_cues.json` `conflict_detection.entry_fields`). Evidence's own quality criterion is that every conflicting-findings view links both sources. **Fix:** Pipeline adds `doi` or `source_url` and a short citation to each item (from the shard's `doi` and `source_records[].url`). Interface renders "Source: doi.org/…" beside "Open record" on both sides.

**P10-04 (blocking, open): the "seeded sample, not a census" statement is not shown anywhere.** The sentence exists only in `site/data/trends.json` `data.caption`, and no view renders that caption (`site/js/views/trends.js:34` uses a hard-coded caption). "Not a systematic review" is present (`site/index.html:33`, `site/js/labels.js:26`). **Fix (Interface):** render `d.trends.caption` on Temporal Research Trends, and add "The corpus is a seeded sample of indexed literature, not a census." to `NOT_A_REVIEW` (`labels.js:26`) or to the banner (`index.html:33`).

**P10-05 (blocking per pre-registration, open; one-line fix): the gap page has no "Apparent gaps in this corpus" title.** The h1 is the section name "Research Gap Observatory" (`gaps.js:77`), and the panels are titled "Category by population" and "Category by design group" (`gaps.js:79-80`). The flag label is present and acceptable: "Potential gap in this corpus, requiring human verification" (`gaps.py:15`), with "Potential gaps …" in `labels.js:30`. It differs from the spec wording "requires human verification." in form only. **Fix (Interface):** h1 "Research Gap Observatory: apparent gaps in this corpus", or panel titles "Apparent gaps in this corpus: category by population / by design group".

**P10-06 (blocking, open): the profile label "No result sentence found" is false for at least 597 records.** Pipeline maps the spec direction `unclear` to `not_stated` (`pipeline/export/records.py:243`, `nlp/advanced/evidence.py:36-38`), and `not_stated` is displayed as "No result sentence found" (`taxonomy.json` directions). Measured on build 2 (build 1 in brackets):
- 2,917 (2,918) records are `not_stated`. At least 597 (597) of them show one or more finding sentences in their own record card. This is a lower bound, because 2,343 records display only part of their sentences.
- 1,091 of 1,787 (1,785) displayed finding sentences have no direction.

The page therefore states something untrue about those records. I raised this from the pre-registered "major" (§4.3 item 2) to blocking, because a false factual statement shown to users is worse than a missing facet. **Decision on the deviation: rejected.** **Fix:**
1. Architect adds `unclear` to the direction enum in `schemas/evidence_profile.schema.json` and the record and conflict schemas (schema_version bump).
2. Pipeline restores `unclear` in records, the index and profiles. The spec display text is "Direction unclear".
3. Interim, if the schema cannot change before release: Pipeline changes the `not_stated` display in `taxonomy.json` to "No direction detected (no result sentence found, or direction unclear)".

#### Major

**P10-07 (major): `by_n_band` merges `not_reported` and `not_applicable` into `not_stated`.** **Decision: rejected.** "Not reported" is a reporting cue for empirical studies. "Not applicable" covers reviews and conceptual papers, which have no participant sample. Merging them makes reviews look like empirical studies that omitted N. In learning_achievement, up to 108 of the 356 `not_stated` records carry a review or non-empirical design label (literature 21, meta-analysis 13, scoping 7, systematic 40, conceptual 25, position 2). **Fix:** Architect adds both values to the enum; Pipeline stops collapsing them (`evidence.py:19,30-33`); Interface adds both labels to `N_BAND` (`labels.js:77`).

**P10-08 (major): conflicts are grouped by category × population, not by category × outcome.** `claim_cues.json` `conflict_detection.unit` is (category, LEARNING_OUTCOME entity). The build groups by (category, population) (`evidence.py:83-86`), so the two sides often answer different questions. In a read of 18 sentences (6 per direction, seed 7, build 1), the null and unfavourable side included:
- a gender difference with "no significant differences";
- adoption levels compared across roles;
- "reduced the correction time", labelled unfavourable (ERIC:EJ1299795).

One favourable item, ERIC:EJ1507239, reports that the AI-unrestricted group was the condition outperformed, so its direction relative to the AI condition is reversed. These are observations, not an error rate.

**Framing check (question 2):** the 26 groups are framed as reported differences, not resolved contradictions. The caption says "never netted, averaged or voted … not a verdict on which side is right", and no winner, ratio or net value appears. The heading counts in P10-02 are the exception. However, the caption is not the spec caption verbatim, and there is no `differences_to_check` line, no `mixed` column and no reviews band. Quotes are not labelled "Reported finding (authors' words)" (pre-registered §4.1, major item).

**Fix:**
- Pipeline implements the outcome unit, `differences_to_check`, the mixed column and the reviews band.
- Minimum before release (Interface): retitle the panel "Findings worded in different directions within a category". Add: "Sentences in a group can concern different outcomes, comparisons or questions; they are not necessarily about the same effect." Label each quote "Reported finding (authors' words)".

**P10-09 (major): 0 flagged gap cells is plausible but not explained to users.** At the spec thresholds, 0 cells are flagged in both builds. Measured on `gap_matrix.json` (234 cells):
- 36 cells are in excluded columns.
- 11 cells are in a sparse row (knowledge_retention, 14 records).
- 163 of the remaining 198 cells (82%) are hatched (low_conf_share ≥ 0.5).
- 24 cells are plain.
- 4 cells meet the count rule, and all 4 are hatched with low_conf_share 1.00:
  - creativity × special needs and disability (n 2, expected 8.0);
  - accessibility × experimental (n 1, expected 5.4);
  - privacy × experimental (n 2, expected 19.6);
  - algorithmic_bias × experimental (n 1, expected 9.6).
- Row reliability needs fewer than 50% low-confidence category labels. Only 4 of 18 categories pass (from `records_index.json`): accessibility 0.33, motivation 0.43, institutional_governance 0.46, educational_equity 0.47.

So "0 flags" is a property of this corpus, its classifier confidence and these heuristic thresholds. It is not evidence that the corpus has no thin areas. The page states the rule (`gaps.js:78`) but never says that 0 cells are marked, or why. **Fix:** Pipeline adds a computed summary to `gap_matrix.json` (`n_flagged`, `n_meeting_count_rule`, `n_hatched`, `n_sparse_rows`, `rows_reliable`). Interface renders, for example: "In this build 0 cells are marked. 4 cells have far fewer records than expected, but most of their labels are low-confidence, so they are hatched instead of marked. This reflects this corpus, its rule-based classifiers and these thresholds; it is not evidence that no gaps exist." The 4 cells are queued for manual verification by Evidence and Scholar (status `not_checked`). Note that 3 of the 4 are experimental-design cells in ethics-type categories, where the design-grid caveat (P10-10) applies.

**P10-10 (major): the design-grid caveat is missing.** `taxonomy.json` has no `question_type` field, so `gap_matrix_spec.flag_rules.design_grid_caveat` requires the caption to say that few experimental records is not a shortcoming for experience, implementation or ethics questions. No view shows it. **Fix (Interface):** add `gap_matrix_spec.captions.design_grid` under the design-group grid (`gaps.js:80`). Optionally Pipeline exports the captions in `gap_matrix.json`.

**P10-11 (major): the evidence profile implements 4 of the specified facets and none of the boxes.**
- **Present:** by_design, by_paradigm, by_n_band, by_direction, the causal count and the limitation counts. All four facets sum to `n_records` (18 of 18 profiles, both builds).
- **Absent:**
  - label_confidence, by_design_confidence, by_design_group, by_year with the partial year;
  - the n_band × direction table with the Cheung & Slavin caption, and design_group × direction;
  - reporting_cues, including causal_language_design_uncertain;
  - anchor syntheses, the "What this profile cannot tell you" box, the unclassified profile, and the chartable / cross_tables_shown flags.
- **Zeros:** `_keyed` (`evidence.py:26`) drops facet values whose count is 0. The spec requires every value, including zeros.
- **Publication-bias caveat:** it appears only in the Evidence Landscape limitations list (`evidence.js:47`). It is not on the direction chart (`shared.js:42`) or the topic-section limitations (`category.js:50-54`) (pre-registered §4.7 item 4).

**Fix:** UI text Interface can add now: the `cannot_tell` caption from `evidence_profile_spec.captions`, and the sentence "Favourable results are more likely to be published, so this corpus likely over-represents them" in the direction-chart caption. Pipeline adds the data facets in a schema bump.

**P10-12 (major): direction and causal-wording counts are shown without an accuracy gate or traceability.**
- `evaluation.json` has `causal_language` status `not_yet_evaluated`, and has no finding-direction component.
- Sentence roles have finding precision 0.897 and recall 0.311 (support 167, AI-assisted labels).
- The profile still shows "N records use causal wording …" (`shared.js:47`) and the direction chart without "Accuracy not yet evaluated" (pre-registered §4.4 item 5).
- Low finding recall means part of "No result sentence found" is classifier recall, not author behaviour.
- No profile count opens its records (spec `traceability`; pre-registered §4.3 item 6).
- The causal flag is not shown on any record card, so no tooltip with the matched cue is possible (§4.4 item 3; the 20-flag sample could not be drawn). Code read: `claims.py` raises the flag only for finding, interpretation or recommendation sentences that are not negated.

**Fix:**
- Interface adds "Accuracy not yet evaluated" beside both, plus the note "Low recall of result sentences means many records with results are counted as 'no direction'".
- Pipeline exports per-record flags.
- Interface links each facet bar to an Explorer filter (Explorer needs direction and flag filters).

**P10-13 (major): taxonomy validity (Scholar's view).**
- **Distribution** (`aggregates.json`, 3,638 records): personalized_learning 673, institutional_governance 553, learning_achievement 552, critical_thinking 464, motivation 453, academic_integrity 406, automated_assessment 383, educational_equity 342, privacy 342, student_engagement 321, long_term_consequences 290, ai_tutoring 246, teacher_productivity 240, creativity 224, algorithmic_bias 158, accessibility 100, teacher_workload 33, knowledge_retention 14.
- **Unclassified:** 1,075 (29.5%) records have no category. Multi-labelling is heavy: 449 records carry 3 categories and up to 9 occur.
- **Low-confidence share** (from `records_index.json`): 0.43 to 0.79 for 17 of 18 categories; only accessibility is lower (0.33).
- **Too thin for a dedicated view:**
  - **knowledge_retention:** 14 records; confidence high 0 / medium 3 / low 11; benchmark support 2, recall 0.0.
  - **teacher_workload:** 33 records, 76% low confidence; benchmark F1 0.33 on support 4.
  - Both are still offered as full profiles and section bars.
- **long_term_consequences:** 290 records but benchmark F1 0.0 (support 9), 67% low confidence. Any section reading of it is unsupported.
- **Is "unclassified" shown honestly?** Partly.
  - It is stated in the dashboard caption (`dashboard.js`, "N records have no category") and on record cards ("none assigned (unclassified)").
  - The gap page now lists records with no category by column (fixed at 004a9e4).
  - But there is no "unclassified" bar on the category chart and no unclassified evidence profile.
  - The category × population heatmap has no "Population not stated" column, although 1,567 records (43%) have no population (`aggregates.json` `by_population` omits it).

**Fix:**
- Interface marks knowledge_retention and teacher_workload "few records in this corpus" (counts only, no charts), adds an "Unclassified" bar and a "Population not stated" column, and shows per-category confidence mixes.
- Scholar decides whether to merge or rename knowledge_retention and teacher_workload in taxonomy v1.1. That needs a version bump and re-labelling of the affected gold (ADR-0004).

**P10-14 (major): the evaluation result is not tied to a rules version.** `data/annotations/benchmark/evaluation_result.json` stores the benchmark hash but no spec versions. After the v1.0.1 change (§E), the published sentence-role metrics describe `claim_cues v1.0.0`, while builds started after 06:47:58 UTC use v1.0.1. **Fix:** Validation stamps the spec versions in the result. Until a counted run 2 (ADR-0004), the methodology page states "Evaluated with claim_cues v1.0.0; the site uses v1.0.1 (adds 6 cue phrases)". Pre-registered §4.8 item 1.

#### Minor

- **P10-15 (minor):** the direction chart passes `multiLabel: true` (`shared.js:41`). That adds the caveat "Records can carry several labels…", which is false here because each record has one record-level direction. Remove it.
- **P10-16 (minor):** facet order. Directions are ordered positive, mixed, null, negative (`evidence.py:20`), while the spec order is positive, null, negative, mixed, unclear, not_stated. `by_design` is alphabetical, not in precedence order. I accept alphabetical (it implies no hierarchy). The direction order should follow the spec.
- **P10-17 (minor, latent):** the minimum-N rules are not implemented. The profile rule (n < 5: tables only) and the cross-table rule (n ≥ 20) are absent from the data and from `profileCard`. `chartbridge.barSpecFromEvidenceProfile` has the logic but is unused. There is no effect in this build (smallest category: 14). The conflict minimum of 2 + 2 and the gap row minimum of 20 are implemented.
- **P10-18 (minor):** gap verification wording. `gaps.js:9` "Confirmed by a person in the corpus and a fresh search" can read as "confirmed gap". Use the spec text: "Checked by a person: few records also found with a targeted search on {date}". Latent, because all cells are `not_checked`.
- **P10-19 (minor):** the empty conflict state (`shared.js:55`) lacks the spec caveat "This does not mean the findings agree: many result sentences have no detectable outcome or direction."
- **P10-20 (minor):** the design group id is `qualitative` in `taxonomy.json` but `qualitative_or_mixed` in `gap_matrix.json` (`gaps.py:30-32`), so `groupName` falls back to a humanised id. Use one id.
- **P10-21 (minor):** naming in `nltk_stats.json`:
  - `tone_by_year[].share_positive` is a VADER tone share, not a share of directions. It collides with a pre-registered forbidden key name; rename it to `share_tone_positive` at the next schema bump.
  - The `score` keys (bigram association, TF-IDF cosine, NMF term weight) are not evidence scores. No change needed.
- **P10-22 (minor):** `n_value` takes the largest participant count from method, finding **and objective** sentences (`claims.py:657-658`). The spec says method or finding sentences only.
- **P10-23 (minor):** Analyze Your Own Research says "…% of sentences positive, …% negative (VADER)" (`analyze.js:109`). Say "positive tone" and "negative tone".
- **P10-24 (minor, spec backlog for claim_cues v1.1, dev split only):** `outcome_desirability` treats unlisted outcomes as desirable, so "reduced the correction time" is read as unfavourable. Add time and effort terms after a dev-only check (ADR-0004).
- **P10-25 (minor):** text-only panels carry no method badge: `analyze.js` "What runs where", `category.js:50`, `dashboard.js` "Where to go next", `evidence.js:42`, `record.js` "Source and attribution". They show no computed output, so this is acceptable. Every data panel and chart is labelled.

### C. Language scan (question 1)

- **Patterns searched:** research shows, studies show, prove(s/n), effective, cause(s), leads to, improve(s), evidence score, quality rating or score, rank(ing), proven, confirmed, research gap, not studied, understudied, sentiment, causation, causal, certainty, majority, consensus, verdict, works.
- **Results:**
  - **No hit in EDUINTEL's own voice** states an effect, a proof, a ranking, a proven gap, an effect measure from VADER, or causation from co-occurrence.
  - **Every hit is a negation or disclaimer**, for example: "not whether any intervention works" (`index.html:33`); "Not a quality or certainty rating" (`labels.js`, `evidence_profile.json`); "co-occurrence in abstracts, not causation" (`labels.js`, `graph.js`, `graph.json`); "VADER … does not measure whether an intervention works" (`analyze.js:87`, shard captions, `nltk_stats.json` caveats); "not a verdict" (`category.js:53`, `shared.js:42,47`); "never a finding that research is missing" (`gaps.js:78`).
  - **Benign or term-of-art uses:** `gaps.js:9` "caused by retrieval" describes artefacts; `lexicons.json` lists "prove/proven/confirmed" as booster cues; `resources.json` names the "VADER sentiment analyser" (an API title, with the tone caveat); "Beijing Consensus" is an entity name.
  - **Rankings:** none. Explorer sorts by year or title only, and `category.js` "Example records" is captioned "not a ranking of quality or importance". Citation counts are dated "as reported by the source at the snapshot date" (`record.js`).
- **Forbidden data keys** (pre-registered §4.2): none of `effect_size`, `quality_score`, `risk_of_bias`, `certainty`, `evidence_score`, `evidence_strength`, `works`, `verdict`, `grade`, `rating`, `rank`, `net_direction`, `pooled_n`, `total_participants`, `gap_score`, `importance`, `priority`, `confirmed_gap` or `severity` appears in any `site/data` file. For `score` and `share_positive`, see P10-21.
- **VADER isolation (code read):** `evidence.py` and `gaps.py` take no tone input, and conflict items carry no tone. VADER never feeds the profiles, conflicts or gaps.

### D. Pipeline's spec deviations (question 3)

| Deviation | Decision | Reason |
|---|---|---|
| `direction` enum lacks `unclear` (mapped to `not_stated` / null) | **Rejected** | It makes "No result sentence found" false for ≥ 597 records (P10-06) |
| Gap matrix as one cell list with an `"all"` sentinel | **Accepted** | Equivalent to the spec's two grids, and stated in `flag_rule`. Condition: the schema documents the sentinel, and consumers filter on it (Interface now does, P10-01). |
| `by_n_band` merges `not_reported` and `not_applicable` into `not_stated` | **Rejected** | It hides the difference between an unreported sample and a design with no sample (P10-07) |
| N band from the largest sample size (`design_rules`: first) | **Accepted** | This is what `evidence_profile_spec` (Evidence's spec) prescribes, and `design_rules.extraction.sample_size.authority` defers banding to it. The objective-sentence scope is a minor deviation (P10-22). The record card should say which value it shows. |
| Design group `qualitative` → `qualitative_or_mixed` | **Accepted** | Same members (qualitative, mixed_methods) and the gap spec's own id. Use one id across files (P10-20). |

### E. The three strict xfails in the claims tests (question 4)

**Decision: the spec was wrong in both cases; the code follows the spec.**

- **TC14** ("Students who used the AI tutor performed worse on the delayed post-test.", expected role `finding`, direction `negative`). `performed worse` was already a `finding_direction` unfavourable cue, but no finding cue matched the sentence, so the spec could not satisfy its own test case. The sentence is plainly a reported comparative result.
- **TC26** ("This paper discusses the limitations of large language models for assessment.", expected `objective`). The limitation cue is correctly cancelled by the counter-cue "limitations of large language models", and "discusses" was not an objective cue. Changing the positional fallback would be unprincipled: a fallback should not invent an aim. The missing piece is the standard aim phrase of conceptual and position papers.

**Change made:** `data/metadata/claim_cues.json`, `claim_cues v1.0.1`.
- Finding phrase cues gain "performed better" and "performed worse".
- Objective phrase cues gain "this paper discusses", "this article discusses", "this study discusses" and "we discuss".
- The conflict caption's version string is updated, and a changelog entry is added.
- **Source of the change:** the spec's own constructed test cases. No benchmark or dev text was used. No test, benchmark or gold file was touched.

**Tests (local `.venv`, Python 3.13):**

| Run | Command | Result |
|---|---|---|
| Before the change | `pytest -q tests/unit/test_claims.py` | 85 passed, 3 xfailed |
| After the change | `pytest -q tests/unit/test_claims.py` | 85 passed, 3 failed |
| After the change, full suite | `pytest -q` | 4 failed, 758 passed, 1 skipped |

- The 3 failures are `XPASS(strict)` on TC14-role, TC14-direction and TC26-role: the expected values now hold. The 3 `XFAIL` entries in `tests/unit/test_claims.py` (lines 15-21) must be removed by the test owner (Pipeline). Removing them makes the tests stricter, not weaker.
- The 4th failure in the full suite is the known `test_licensing.py::test_no_25_word_run_of_a_restricted_abstract_outside_its_excerpt`, pending the lead's decision.

**Effect on the built data (build 1 → build 2):**
- 1 record moved from `not_stated` to `positive`: records_index not_stated 2,918 → 2,917, positive 490 → 491.
- Displayed finding sentences: 1,785 → 1,787.
- Conflict groups: 26 → 26. Gap signals unchanged.

**Coordination notes:**
- The edit was swept into commit d6298fb ("Phase 10: Ethics licensing/provenance review"), which I did not make.
- Any build started after 06:47:58 UTC uses v1.0.1. A determinism comparison between a v1.0.0 build and a v1.0.1 build will show this one-record difference, which is not nondeterminism.

### F. Panel method labels (question 6)

- Every chart passes through `charts.js` `frame()`, which throws without a `method`.
- Every data panel sets `method` from `provenance.generated_by` or a literal: "NLTK", "spaCy", "rule-based classifier", "NLTK (in your browser)", "spaCy patterns applied in-browser by a JS matcher — not the spaCy model", "scikit-learn", "source metadata", "curated specification", "benchmark scoring", or "spaCy sentence boundaries + rule-based classifier roles + NLTK VADER tone (exploratory)".
- The extra labels go beyond CLAUDE.md §6's five, but they are accurate: scikit-learn, source metadata, curated specification and benchmark scoring are what produced those panels. **Accepted.**
- Only text-only panels lack a badge (P10-25).

### G. Pre-registered checklist results (k of n checked items passed)

| §4 section | Passed | Failed | Not checked | Failed or unchecked items |
|---|---|---|---|---|
| 4.1 Language (11) | 10 | 1 | 0 | Quotes in the conflict view are not labelled "Reported finding (authors' words)" (P10-08) |
| 4.2 Hidden scores (4) | 4 | 0 | 0 | — (see P10-21 on naming) |
| 4.3 Evidence profiles (9) | 4 | 5 | 0 | All values incl. unclear and zeros (P10-06, P10-07, P10-11); partial year; traceability (P10-12); cannot-tell box; N × direction table (P10-11) |
| 4.4 Causal cues (5) | 2 | 2 | 1 | Tooltip; accuracy gate (P10-12). 20-flag sample not drawn because flags are not exported per record; code read confirms the exclusions. |
| 4.5 Conflicts (7) | 4 | 3 | 0 | Source links (P10-03); header counts (P10-02); verbatim caption and differences to check (P10-08). Passed: 2+2 rule stated; order year then id; quotes verbatim 20 of 20 (seed 20261204, both builds; all 221 distinct quotes found verbatim in their record text on build 2); 0 of 221 records retracted |
| 4.6 Gap matrix (8) | 5 | 3 | 0 | Title (P10-05); design-grid caveat (P10-10); "0 flags" not explained (P10-09, recorded under the rule-stated item). Counts printed: passes at 004a9e4 (code read) |
| 4.7 Corpus honesty (7) | 5 | 2 | 0 | "Seeded sample, not a census" (P10-04); publication-bias caveat on direction charts (P10-11). Retracted 6 = flow 6; citation counts dated; AI-assisted disclosure present on the methodology page; anchor syntheses not implemented (none mislabelled; Zawacki-Richter et al. 2019 correctly described in `resources.json`). Hand-typed versions: `labels.js` attribution strings now come from `resources.json` (004a9e4); `analyze.js:84` still types "NLTK 3.9.4" (minor) |
| 4.8 Spec fidelity (4) | 1 | 1 | 2 | Rules version not stamped in the evaluation result (P10-14). Not checked by me: `tests_required` of the profile and gap specs (Quality), and benchmark text in rule files (Validation's automated test). |

### H. Sources

- Project rules: CLAUDE.md §§1, 6, 7, 9, 10; ADR-0001, ADR-0003, ADR-0004, ADR-0006 (`docs/adr/README.md`).
- Specs: `data/metadata/claim_cues.json` (v1.0.0, v1.0.1), `evidence_profile_spec.json` v1.0.0, `gap_matrix_spec.json` v1.0.0, `design_rules.json` v1.0.
- Knowledge (Verified 2026-12-03):
  - `knowledge/evidence-expert/conflicting-results-heterogeneity.md`: comparator and outcome as moderators (P10-08).
  - `publication-bias-small-study-effects.md`: N × direction caption, no vote counts (P10-02, P10-11).
  - `causal-language-and-spin.md`: causal flag as a cue reported with its measured precision (P10-12).
  - `grade-evidence-certainty.md`: string search for certainty labels (§C).
- Docs: `docs/research-methodology.md` §§2.10-2.12; `docs/advanced-nlp-methods.md` §2.9.
- Measurements: `site/data/*.json` from builds 1 (06:38 UTC) and 2 (06:53:04 UTC), snapshot 2026-12-04; `site/data/evaluation.json` (benchmark run 1, n = 80 documents, AI-assisted reference labels, not human gold).

---

## Gate re-check (2026-12-04)

**Auditor:** Evidence (`evidence-expert`) · **Requested by:** Atlas (`orchestrator`), following Meta's MA-005 · **Reviewer:** Scholar (`academic-research`) · **Pre-registered checklist (§4) and decision rules (§5): unchanged.**

### R.1 Inputs

| Item | Value |
|---|---|
| Build | `site/data/build_info.json` `built_at` 2026-12-04T07:56:48Z, `n_records` 3,555 (English criterion, `inclusion_criteria v1.1`), 6 retracted excluded, corpus_sha256 9a35ead3e2e5… |
| Schemas | `evidence_profile`, `conflicts`, `gap_matrix` 1.2.0; `records_index` and shards 1.1.0 |
| Spec versions in the build | `claim_cues v1.0.1`, `design_rules v1.0`, `evidence_profile_spec v1.0.0`, `gap_matrix_spec v1.0.0`, `taxonomy v1.0` (`build_info.json` and `evaluation.json` `spec_versions` agree) |
| Front end | `site/js/**` and `site/index.html` at HEAD dc6c5ad, plus one uncommitted edit in `site/js/views/record.js` made by another agent while this re-check ran (adds tone shares to the Lexical profile line; see R.4). Line numbers below refer to the working tree at the time of the check. |
| Method | (1) Scripted data checks on `site/data/*.json` and all 72 record shards (Python 3, no network). (2) Code read of `site/js/views/{shared,evidence,category,gaps,record,trends,explorer,analyze}.js` and `site/js/labels.js`. (3) Playwright (Chromium, `/opt/node-tools` playwright 1.63.0) against `python -m http.server -d site 8765`: `#/evidence`, `#/gaps`, `#/trends`, `#/outcomes`, `#/tutoring` and one record page (`ERIC:ED565460`), with page errors and console errors captured. (4) `pytest`. |

### R.2 Status of every Phase 10 finding

Status values: **closed** (verified fixed), **open** (not fixed), **accepted-as-limitation** (needs or has Atlas's written acceptance under §5).

| Id | Severity | Status | Evidence (current build) |
|---|---|---|---|
| P10-01 | blocking | **closed** | Rendered: population grid prints 108 numeric cell labels (18 × 6) and design grid 126 (18 × 7), 0 "n/a", 0 page errors. |
| P10-02 | blocking | **closed** (residual R-01, minor) | `shared.js:138` column heading is `h3` with the direction name only. Rendered: 72 columns, 0 headings and 0 `aria-label`s containing a digit. Truncation exported as `sides[].n_shown` / `n_total`; 7 sides are truncated. |
| P10-03 | blocking | **closed** | `conflicts.json`: 411 of 411 items have `doi` or `source_url` (357 DOI, 411 URL) and a `citation`. Rendered: 411 of 411 quotes carry a record-card link, an external source link and a citation line (`shared.js:142-151`). |
| P10-04 | blocking | **closed** | `labels.js:26` `NOT_A_REVIEW` and the `index.html` banner both say "a seeded sample of indexed literature, not a census"; `trends.js` renders `t.caption`. Rendered on `#/evidence` (5 hits) and `#/trends`. |
| P10-05 | blocking | **closed** | `gaps.js:80,82` panel titles "Apparent gaps in this corpus: category by population / by design group" (rendered). Flag label "Potential gap in this corpus, requiring human verification" (`gap_matrix.json` `label`). |
| P10-06 | blocking | **closed** | `unclear` restored: `taxonomy.json` direction `unclear` = "Direction unclear". Measured over all 3,555 records: 2,173 `not_stated`, **0** of which display a finding sentence (was ≥ 597); 0 of 1,779 displayed finding sentences lack a direction. (70 `unclear` records show no finding sentence because only an excerpt is displayed; that is consistent, not false.) |
| P10-07 | major | **closed** | Every profile has `not_reported` and `not_applicable` (learning_achievement: 249 and 104); `labels.js:80` labels both. |
| P10-08 | major | **accepted-as-limitation recommended** (UI minimum closed; data unit open) | Done: panel retitled "Findings worded in different directions within a category" (`evidence.js:43`, `category.js:96`); scope note "Sentences in a group can concern different outcomes…" (`shared.js:100`); 411 of 411 quotes labelled "Reported finding (authors' words)"; the data caption states the unit "(and population)". Open: grouping is still category × population, not category × outcome; no `differences_to_check`, no `mixed` column (0 review items appear, so the missing reviews band has no effect: 26 of 26 groups meet 2 + 2 on primary studies alone). Quotes verbatim 411 of 411; ordering year-desc then id in 78 of 78 sides. The reversed-reference item ERIC:EJ1507239 is still on the favourable side (P10-24 backlog). |
| P10-09 | major | **closed** | `gap_matrix.json` `summary`: 0 flagged, 187 eligible, 4 meeting the count rule, 163 hatched, 4 reliable rows. Rendered note: "In this build 0 of 234 cells are marked … zero marked cells is not evidence that no gaps exist." The 4 count-rule cells remain `not_checked` (234 of 234 cells `not_checked`), which is honest. |
| P10-10 | major | **closed** | `gaps.js:83` design-grid caption "few experimental records is not a shortcoming for such questions" (rendered; `gap_matrix.json` has no `captions`, so the JS fallback is the text shown). |
| P10-11 | major | **closed except anchor syntheses → accepted-as-limitation recommended** | Facets present in all 19 profiles (incl. `unclassified`): label_confidence, by_design_confidence, by_design_group, by_year with `partial`, n_band × direction and design_group × direction, reporting_cues, chartable, cross_tables_shown. All facets sum to `n_records` (19 of 19 × 6 facets). Zeros kept. "What this profile cannot tell you" box rendered (`shared.js:95`). Publication-bias sentence on the direction chart caption (`shared.js:58`, rendered). Not done: anchor syntheses (`captions.anchor` exists, no view renders it; `resources.json` has no anchor-review group). Nothing is mislabelled, so this is a missing aid, not a misleading one. |
| P10-12 | major | **accepted-as-limitation by Atlas (MA-012); disclosure condition only half met → open until one copy line is added** | Accuracy gate met: rendered direction caption ends "Accuracy not yet evaluated." and "Causal-wording cue: Accuracy not yet evaluated." (`shared.js:58,90`; `evaluation.json` has `causal_language: not_yet_evaluated` and no `finding_direction` component). "Low recall of result sentences…" line present (`shared.js:93`). Not disclosed: that profile counts do not open their records. `evidence.js:42` says "Open the Research Explorer to read the records behind these counts", but Explorer filters only by category, design, population, source, type and year (`explorer.js:44-51`), so direction and causal-wording counts cannot be reproduced there. See R.3. |
| P10-13 | major | **closed** (Scholar's taxonomy v1.1 decision logged for next version) | Thin notice rendered for knowledge_retention (n = 14, 0 high) and shown by rule for teacher_workload (n = 33 < 50, `shared.js:111-118`); "Unclassified (no category)" bar (`dashboard.js:19`); "Population not stated" column (`evidence.js:16-19`); per-category confidence facet; `unclassified` profile (1,004 records). |
| P10-14 | major | **closed** | `evaluation.json` `spec_versions.claim_cues` = "claim_cues v1.0.1", matching the build; `n_benchmark_runs` 2. |
| P10-15 | minor | **closed** | Direction facet passes no `multiLabel` (`shared.js:57-58`); `multiLabel: true` remains only on category charts, where it is true. |
| P10-16 | minor | **closed** | `by_direction` order is positive, null, negative, mixed, unclear, not_stated in 19 of 19 profiles. |
| P10-17 | minor | **closed** | `chartable` / `cross_tables_shown` exported and honoured (`shared.js:47,66`); knowledge_retention (n 14) has cross tables off. |
| P10-18 | minor | **closed** | `gaps.js:9` "Checked by a person: few records also found with a targeted search" (latent: all cells `not_checked`). |
| P10-19 | minor | **closed** | `shared.js:129` empty state includes "This does not mean the findings agree…". |
| P10-20 | minor | **open** (next version) | `taxonomy.json` id `qualitative` vs `gap_matrix.json` `qualitative_or_mixed`; renders as the humanised "Qualitative or mixed", which is readable. |
| P10-21 | minor | **open** (next version) | `nltk_stats.json` `tone_by_year.rows[].share_positive` / `share_negative` not renamed. The block carries the VADER caveat and feeds no evidence view. |
| P10-22 | minor | **open** (next version) | `nlp/classification/claims.py:657` still admits `objective` sentences for `n_value`. |
| P10-23 | minor | **closed** | `analyze.js:109` "positive in tone", "negative in tone". |
| P10-24 | minor | **open** (spec backlog, claim_cues v1.1, dev split only) | Unchanged; owner Evidence. |
| P10-25 | minor | **closed** (accepted in Phase 10) | Text-only panels; no computed output. |

New in this re-check:

- **R-01 (minor): per-side totals under each conflict column.** `shared.js:122-125,139` prints "12 records shown of 12" under each heading, which puts a per-side count next to each column. It is not in the heading and there is no ratio, total across sides or winner, so the blocking rule in §4.5 is not triggered, and the number is needed to disclose truncation in 7 sides. **Fix (Interface, next version):** show the line only when `n_shown < n_total`, worded "Not all records on this side are shown (20 of N)"; fix the plural "1 records".
- **R-02 (minor, observed, not mine):** `pytest -q` → 1 failed, 829 passed, 1 skipped. The failure is `tests/integration/test_licensing.py::test_cumulative_restricted_text_per_record_stays_within_the_budget` (350 restricted records over 100 distinct words), with uncommitted edits in `data/metadata/licences.json` in the tree. This is a licensing gate for Ethics and Pipeline, not a validity finding, but it must be resolved before release under CLAUDE.md §8.

### R.3 Task 2: does the UI disclose the accepted P10-12 / MA-012 limitation?

**Partly.** The "Accuracy not yet evaluated" half is disclosed wherever direction and causal-wording counts appear (rendered: 3 times on `#/evidence`, 15 on `#/outcomes`, 6 on `#/tutoring`). The "no record drill-down" half is not disclosed, and `evidence.js:42` implies the opposite. **Condition for the acceptance to hold (Interface, one line):** replace `evidence.js:42` with: "Profile counts do not link to their records in this version. The Research Explorer filters by category, design, population, source, type and year, but not by reported direction or causal-wording cue, so those counts cannot be reproduced there." Add the same sentence to the profile panel in `category.js:94-95`. No data change needed.

### R.4 Task 3: MA-018, the per-record "mean VADER sentence tone"

**Decision: acceptable as shown. No change required.** Reasons:
1. It is a mean of sentence-level compounds, which is the summary the team's VADER convention specifies (`vader-evaluative-language` skill: `n_sents`, `mean`, `share_pos`, `share_neg`, "never a single per-abstract verdict"). It is not the whole-abstract compound that saturates (median 0.9524 on 300 abstracts, `docs/nltk-research.md`), which is what R4 in `knowledge/meta-agent/project-rules-summary.md` targets.
2. It is isolated from evidence: no tone key in `records_index.json` or `conflicts.json`, so it cannot be sorted, filtered or grouped by; `nlp/advanced/evidence.py` and `gaps.py` take no tone input (grep, this re-check); it sits in the "Lexical profile" panel (`record.js:100-101`), not beside design, direction or the conflict quotes.
3. It carries its caveat in the same sentence ("exploratory; not a measure of whether anything works"), and the sentence rows with per-sentence tone are shown in the Sentence roles table (`record.js:84-90`).

Conditions that keep it acceptable: keep the wording "Mean VADER sentence tone" and "positive/negative in tone" (the uncommitted `record.js:101` edit complies; rendered: "Mean VADER sentence tone 0.33 over 6 sentences (50% of sentences positive in tone, 0% negative in tone) (exploratory; …)", 0 page errors); never add it to the records index, Explorer sorting, profiles, conflicts or gap cells; never call it "abstract tone" or "sentiment of the study". MA-018 asks Lex to co-sign; this is Evidence's half.

### R.5 Release-gate verdict (§5)

- **Blocking (§5 rule 1): met.** P10-01 to P10-06 are closed, verified in data and in the rendered site. No new blocking finding.
- **Major (§5 rule 2): not yet fully met.** Closed: P10-07, P10-09, P10-10, P10-13, P10-14. Remaining, each needing Atlas's written acceptance or a fix:
  - P10-12: accepted by Atlas, **conditional** on the one-line disclosure in R.3 (Interface).
  - P10-08 (outcome unit, `differences_to_check`, `mixed` column): Evidence recommends acceptance as a disclosed limitation for this release, because the UI now states that sentences in a group may concern different outcomes, and the caption names the category × population unit.
  - P10-11 (anchor syntheses only): Evidence recommends acceptance; nothing is mislabelled.
- **Minor (§5 rule 3):** P10-20, P10-21, P10-22, P10-24, R-01 logged for the next version.

**Verdict: CONDITIONAL PASS.** The validity gate passes once (a) Interface adds the R.3 disclosure sentence and (b) Atlas records written acceptance of the P10-08 and P10-11 residuals. Separately, release still needs the licensing test in R-02 to pass (not a validity-gate item). MA-005 can be closed: the "5 blocking findings open" status at the top of the Phase 10 section is superseded by this section.

### R.6 Sources

- Knowledge (Verified 2026-12-03): `knowledge/evidence-expert/README.md`, `conflicting-results-heterogeneity.md` (outcome and comparator as moderators, P10-08), `publication-bias-small-study-effects.md` (no vote counts, R-01), `causal-language-and-spin.md` (VADER is not spin, R.4); `knowledge/meta-agent/project-rules-summary.md` R4.
- Docs: `docs/nltk-research.md` (VADER saturation, measured n = 300); `docs/research-methodology.md` §§2.10-2.12; `docs/advanced-nlp-methods.md` §2.9; ADR-0001, ADR-0004 (`docs/adr/README.md`).
- Specs: `data/metadata/claim_cues.json` v1.0.1 `conflict_detection.display_rules`; `evidence_profile_spec v1.0.0`; `gap_matrix_spec v1.0.0`.
- Measurements: `site/data/*.json` from the 07:56:48Z build (n = 3,555 records, 72 shards, 411 conflict items, 234 gap cells, 19 profiles); Playwright run on 2026-12-04 as described in R.1; `pytest -q` (local `.venv`, Python 3.13) → 1 failed, 829 passed, 1 skipped; `pytest -q tests/unit/test_claims.py` → 88 passed.
