# EDUINTEL research analysis: what this corpus shows, and what it cannot show

- **Question:** What does the EDUINTEL corpus (snapshot 2026-12-04) show about what AI-in-education research studies, how it studies it, what its authors report, and where the evidence in this corpus is thin, conflicting or missing?
- **Owner:** Scholar (`academic-research`). **Date:** 2026-12-04. **Phase:** 13.
- **Status of this document:** descriptive analysis of a research map. It is **not** a systematic review, a meta-analysis, or a verdict on whether any AI intervention works.
- **How the numbers were produced:** every number below was read from `site/data/*.json` (build written 2026-12-04T07:36:49Z, `pipeline_version` 1.0.0, `corpus_sha256` 9a35ead3e2e5…) or from a named report, by a read-only Python script run on 2026-12-04 (see Appendix A). No number was typed from memory. Percentages are of the 3,638 records in the map unless another denominator is named.
- **Wording:** following CLAUDE.md §9–§10 and `docs/evidence-framework.md` §2.8: "N records in this corpus …", "authors report", "associated with". A count of records is never a count of studies, participants or effects.

---

## 1. The corpus and how to read this report

### 1.1 Scope, sources and record flow [MEASURED]

| Item | Value | Source |
|---|---|---|
| Window, language, types | 2015–2026 (2026 partial), English, article and review | `data/metadata/manifest.json` `window`; ADR-0003 |
| OpenAlex precision query `oa-core-v1` | 3,000 records sampled of 28,725 reported by the API (about 10.4%) | `flow.json` `identification.sources` |
| ERIC peer-reviewed query `eric-v1` | 1,000 records sampled of 11,549 reported (about 8.7%) | `flow.json` |
| Identified | 4,000 | `flow.json` |
| Removed before screening | 25 duplicates (11 same DOI, 14 same or near-identical title), 6 retracted, 0 without abstract | `flow.json`; `retracted.json` (`n_retracted` 6) |
| Screened (automated, titles and abstracts) | 3,969 | `flow.json` `screening.records_screened` |
| Excluded at acquisition (metadata rules) | 115 not an article or review, 47 abstract under 50 words, 5 not in English | `flow.json` `screening.stages[0]` |
| Excluded at build (ERIC only, AI-relevance rule, tau = 2, untuned) | 84 no AI term in title or abstract, 80 AI mentioned only in passing | `flow.json` `screening.stages[1]` |
| Borderline records flagged for human audit | 94 (not excluded) | `flow.json` `screening.borderline_flagged` |
| **Records in the map** | **3,638** (OpenAlex 2,945, ERIC 693; article 3,494, review 144) | `flow.json` `included`; `aggregates.json` `by_source`, `by_type`; `build_info.json` `counts` |
| Sentences / entity mentions analysed | 30,855 / 52,477 | `build_info.json` `counts` |
| Toolchain | Python 3.13.18, nltk 3.9.4, spaCy 3.8.18, `en_core_web_sm` 3.8.0, scikit-learn 1.9.1; taxonomy v1.0, design_rules v1.0, claim_cues v1.0.1 | `build_info.json` `versions`, `spec_versions` |

The flow diagram uses the PRISMA 2020 layout only so readers can follow the selection. In the words of `flow.json` `honesty_statement`, EDUINTEL "is not a PRISMA-compliant systematic review": it had no protocol, screening was automated and rule-based on titles and abstracts, no full texts were read, and no risk-of-bias or certainty assessment was done.

### 1.2 A seeded sample, not a census [MEASURED + interpretation]

The corpus is a **seeded sample** of indexed literature (seed 20261204 for both sources, `manifest.json` `seeds`). It is not the field. Two sampling properties matter for every count below:

1. **Unequal sampling fractions by year.** OpenAlex was sampled per year with a minimum of 50 records per year (ADR-0003). Computed from the generated table in `reports/dataset-report.md` §3: the OpenAlex fraction is 1.000 for 2015–2018, 0.391 for 2020, 0.157 for 2022 and 0.098 for 2023–2026. ERIC was sampled proportionally (0.083–0.087 every year). Early years are therefore over-represented relative to the indexed population. Yearly record counts in this corpus describe the sample, not publishing volume.
2. **Recent-heavy composition.** 3,336 of 3,638 records (91.7%) are from 2023–2026, and 1,475 (40.5%) are from the partial year 2026 (`trends.json` `year_totals`). Anything said about "the corpus" is mainly a statement about generative-AI-era publications.

Known-item spot check (not a recall measurement): of four anchor syntheses checked by OpenAlex work id in `records_index.json`, one is in the corpus (Zawacki-Richter et al. 2019, W2981863007) and three are not (VanLehn 2011 and Ma et al. 2014 fall before the window; Kulik & Fletcher 2016 was not retrieved). A sample of about 10% is not expected to contain any given paper.

### 1.3 Classifier accuracy bounds every count [MEASURED]

All category, design, population, direction and cue labels come from rule-based classifiers applied to abstracts. Their accuracy was measured once, on a held-out benchmark (run 2, final, n = 80 abstracts, `benchmark_used_for_tuning: false`). The labels are **AI-assisted reference labels, not human gold** (two AI-assisted passes, adjudicated by the pass A annotator; human spot-check n = 0). Source: `site/data/evaluation.json`; `reports/nlp-evaluation.md` §2.

| Component | Benchmark result (run 2) | 95% CI (bootstrap, 1,000 resamples) | What it bounds below |
|---|---|---|---|
| Taxonomy (18 categories) | micro-F1 0.5603 (P 0.6857, R 0.4737), macro-F1 0.4895; 152 gold labels | 0.4701–0.6383 | §2 category counts |
| Study design | accuracy 0.575, macro-F1 0.4326; 80 records | 0.4625–0.675 | §3 design mix |
| Sentence roles | accuracy 0.4517, macro-F1 0.339; 673 sentences. Finding: P 0.8966, **R 0.3114** (support 167) | 0.4032–0.497 | §4 directions, §5 future work |
| Entities (exact span) | F1 0.5911 (P 0.7157, R 0.5035); 1,440 spans. AI_SYSTEM F1 0.844; POPULATION R 0.1804 | 0.5442–0.6349 | §6 entity landscape |
| Hedged / negated flags | F1 0.6118 (55 positives) / 0.6471 (14 positives) | 0.4675–0.74 / 0.40–0.8095 | hedge and null cues |
| Causal-language cue, boosters | **not yet evaluated** | – | §3.3 causal-wording counts |
| Finding direction, population facet | **not scored components** of the benchmark | – | §2.2, §4 |

**How to read this.** A taxonomy recall of 0.47 means that, on the benchmark, the classifier found under half of the reference category labels; a precision of 0.69 means about three in ten of its labels did not match the reference. Every category count in this report is therefore an approximate count of records whose abstract wording matched the rules, not a measurement of how much research exists on a topic. A finding-sentence recall of 0.31 means that most result sentences are not detected, which drives the large "no direction detected" counts in §4.

---

## 2. What the corpus studies

### 2.1 Distribution over the 18 categories (taxonomy v1.0) [MEASURED]

Source: `aggregates.json` `by_category`, `n_unclassified_category`; label confidence from `evidence_profile.json` `label_confidence`; per-category benchmark scores from `evaluation.json` (taxonomy `per_label`). Records can carry several categories, so counts do not sum to 3,638.

| Category | Records | % of 3,638 | Low-confidence share of labels | Benchmark F1 (support) |
|---|---|---|---|---|
| personalized_learning | 673 | 18.5% | 0.54 | 0.7429 (19) |
| institutional_governance | 553 | 15.2% | 0.46 | 0.6 (10) |
| learning_achievement | 552 | 15.2% | 0.54 | 0.5714 (18) |
| critical_thinking | 464 | 12.8% | 0.56 | 0.7143 (8) |
| motivation | 453 | 12.5% | 0.43 | 0.6316 (11) |
| academic_integrity | 406 | 11.2% | 0.58 | 0.6667 (8) |
| automated_assessment | 383 | 10.5% | 0.54 | 0.25 (10) |
| educational_equity | 342 | 9.4% | 0.47 | 0.5 (6) |
| privacy | 342 | 9.4% | 0.75 | 0.4444 (4) |
| student_engagement | 321 | 8.8% | 0.62 | 0.5556 (12) |
| long_term_consequences | 290 | 8.0% | 0.67 | **0.0** (9) |
| ai_tutoring | 246 | 6.8% | 0.55 | 0.75 (4) |
| teacher_productivity | 240 | 6.6% | 0.62 | 0.4348 (17) |
| creativity | 224 | 6.2% | 0.56 | 0.7273 (5) |
| algorithmic_bias | 158 | 4.3% | 0.65 | 0.8889 (5) |
| accessibility | 100 | 2.7% | 0.33 | not defined (0 gold) |
| teacher_workload | 33 | 0.9% | 0.76 | 0.3333 (4) |
| knowledge_retention | 14 | 0.4% | 0.79 | not defined (2 gold, recall 0.0) |
| **unclassified (no category)** | **1,075** | **29.5%** | – | – |

Observations:

- **Unclassified is the single largest group.** 1,075 records (29.5%) match no category rule. They are counted and have their own evidence profile (`evidence_profile.json`, category `unclassified`). They are not hidden in an "other" bucket.
- **Multi-labelling is heavy.** Of the 2,563 classified records, 1,565 (61.1%) carry two or more categories; 5 records carry 9 (`records_index.json`). Overlap between, for example, critical_thinking, academic_integrity and institutional_governance is large, so category counts are not independent.
- **Most labels are low-confidence.** 3,205 of 5,794 category labels (55.3%) are low-confidence (`records_index.json`). Only accessibility has a low-confidence share below 0.43.
- **Thin categories.** knowledge_retention (14 records; 0 high-confidence labels) and teacher_workload (33 records; 76% low confidence) are too thin to support any reading of their profile. accessibility (100) and algorithmic_bias (158) are small. Thinness here may come from vocabulary (retention and workload are often described in other words), from the sample, or from the classifier, not necessarily from the literature.
- **long_term_consequences has 290 records but benchmark F1 0.0** on 9 gold labels. Its count should be read as "records with long-term wording cues", not as records that study long-term consequences. The Phase 10 audit reached the same conclusion (`reports/validity-audit.md` P10-13).
- **automated_assessment** has benchmark F1 0.25 (support 10) despite 383 records; its count is weakly supported.

### 2.2 Populations studied [MEASURED]

Source: `records_index.json` `populations` (rule-based, from the title and from objective, method and finding sentences; `nlp/classification/populations.py`). The population facet is **not a scored benchmark component**; the related POPULATION entity recall is 0.1804 (`evaluation.json`).

| Population | Records | % of 3,638 |
|---|---|---|
| Higher education | 1,153 | 31.7% |
| Teachers and teacher education | 936 | 25.7% |
| K-12 (school) | 348 | 9.6% |
| Special needs and disability | 83 | 2.3% |
| Adult, vocational and professional | 71 | 2.0% |
| **Population not stated (no population cue)** | **1,560** | **42.9%** |

483 records carry two or more populations. "Population not stated" is a property of the abstract wording and the rules (generic "students" never sets a population), not evidence that the study had no defined population. `aggregates.json` `by_population` omits this group; it is computed here from empty `populations` lists. Per category, the share with no population ranges from 0.23 (teacher_productivity) to 0.53 (ai_tutoring, algorithmic_bias) (`aggregates.json` `category_by_population`, column `unspecified`).

The corpus is weighted toward higher education and teachers. K-12, special-needs and adult or vocational settings are comparatively thin **in this corpus**; whether this reflects the literature is not established here (see §7.1).

### 2.3 Trends over time (2026 is a partial year) [MEASURED]

Source: `trends.json` (`year_totals`, `series`, `partial_years` [2026], shares suppressed below 15 records per year).

| Year | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (partial) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Records | 7 | 10 | 8 | 30 | 51 | 61 | 59 | 76 | 199 | 587 | 1,075 | 1,475 |

Because the sampling fraction differs by year (§1.2), the rise in records per year is **not** a measure of growth in the field. Within-year **shares** are more interpretable, because they compare categories inside one year's sample. Selected shares of each year's records (`trends.json` `series`, dimension `category`):

| Category | 2022 (n = 76) | 2023 (n = 199) | 2024 (n = 587) | 2025 (n = 1,075) | 2026 partial (n = 1,475) |
|---|---|---|---|---|---|
| academic_integrity | 0.0132 (1) | 0.1106 (22) | 0.0988 (58) | 0.1033 (111) | 0.1451 (214) |
| critical_thinking | 0.0263 (2) | 0.0955 (19) | 0.0988 (58) | 0.1191 (128) | 0.1702 (251) |
| institutional_governance | 0.0395 (3) | 0.0352 (7) | 0.0971 (57) | 0.1516 (163) | 0.2122 (313) |
| long_term_consequences | 0.0132 (1) | 0.0101 (2) | 0.0545 (32) | 0.0763 (82) | 0.1173 (173) |
| educational_equity | 0.0395 (3) | 0.0452 (9) | 0.0647 (38) | 0.1116 (120) | 0.1139 (168) |
| ai_tutoring | 0.1053 (8) | 0.0452 (9) | 0.0494 (29) | 0.0614 (66) | 0.0732 (108) |
| learning_achievement | 0.1447 (11) | 0.0955 (19) | 0.1295 (76) | 0.1609 (173) | 0.1688 (249) |

In this sample, academic_integrity and critical_thinking labels appear in a larger share of records from 2023 onward than in 2022, and institutional_governance labels rise in share through 2025 and the partial 2026. The 2022 column rests on 76 records and is noisy. These are descriptive shares of a sample labelled by a classifier with the accuracy in §1.3; they are not trends in research attention, and the partial 2026 year must not be read as a full year. No line is extrapolated.

---

## 3. How the corpus studies it

### 3.1 Study-design mix [MEASURED]

Source: `aggregates.json` `by_design` (one primary design per record); groups from `taxonomy.json` `design_groups`; confidence from `records_index.json` `design_confidence`.

| Design group (members) | Records | % |
|---|---|---|
| Experimental (randomized_controlled_trial 15, quasi_experimental 170) | 185 | 5.1% |
| Non-experimental quantitative or case-based (survey 620, observational 225, case_study 127, design_based_research 18) | 990 | 27.2% |
| Qualitative or mixed (qualitative 413, mixed_methods 232) | 645 | 17.7% |
| Reviews (systematic 235, literature 161, scoping 92, meta-analysis 27) | 515 | 14.2% |
| Conceptual and position papers (conceptual_theoretical 268, position_editorial 120) | 388 | 10.7% |
| System development and evaluation | 220 | 6.0% |
| **Design not detected (unclassified)** | **695** | **19.1%** |

- **Experimental versus survey, conceptual and review.** 185 records (5.1%) carry an experimental label (RCT or quasi-experimental). Survey alone accounts for 620 (17.0%), conceptual and position papers for 388 (10.7%), and reviews for 515 (14.2%). Of the 185 experimental labels, 82 are high-, 26 medium- and 77 low-confidence.
- **Design confidence overall:** high 1,438 (39.5%), medium 495 (13.6%), low 1,010 (27.8%), unclassified 695 (19.1%); 1,933 records have a medium- or high-confidence design (`flow.json` `included`).
- **Benchmark caution.** Design accuracy is 0.575. Survey (F1 0.8108, n = 19), systematic review (F1 1.0, n = 7) and mixed methods (F1 0.7692, n = 7) are the better-measured labels; conceptual (recall 0.3333, n = 9) and position (recall 0.25, n = 8) are often missed, and on the benchmark, `unclassified` was correct for only 1 of 12 predictions (precision 0.0833). Many of the 695 unclassified records are therefore likely to be non-empirical papers, and the conceptual and position counts are probably undercounts. The benchmark contained no RCT and 4 quasi-experimental records (F1 0.75), so the experimental count is weakly validated.
- **Experimental share by category** (`evidence_profile.json` `by_design_group`): learning_achievement has the highest experimental share (114 of 552, 0.207). Ethics- and governance-type categories have very few: privacy 2 of 342, algorithmic_bias 1 of 158, accessibility 1 of 100, institutional_governance 8 of 553. For experience, implementation and ethics questions, qualitative and conceptual work is appropriate evidence, so a low experimental share there is **not** a shortcoming in itself (`docs/evidence-framework.md` §2.7; `evidence_profile.json` caption `design`).

### 3.2 Sample-size bands [MEASURED]

Largest participant count stated in the abstract, banded with the project's own `n_band` function (`nlp/classification/claims.py`) applied to `sample_size.n` in the 73 record shards and the design group from `records_index.json`. Sample sizes are never summed.

| Band | Records | % |
|---|---|---|
| fewer than 30 | 170 | 4.7% |
| 30–99 | 230 | 6.3% |
| 100–499 | 386 | 10.6% |
| 500 or more | 88 | 2.4% |
| Not reported (empirical or unclassified design, no count found) | 1,894 | 52.1% |
| Not applicable (review or non-empirical design) | 870 | 23.9% |

A participant count was detected for 874 records, 31.6% of the 2,768 records that are not reviews or non-empirical papers. The most frequent units are "students" (435), "teachers" (182) and "participants" (71). "Not reported" mixes abstracts that omit N with counts the extractor missed; it is a reporting cue, not a judgement of the study.

### 3.3 Reporting cues (design and reporting cues detected in the abstract) [MEASURED]

Source: `evidence_profile.json` `reporting_cues`, `limitation_stated` (per category; records count in each of their categories). These describe wording, not quality.

| Category | n | Causal wording, non-experimental design | Causal wording, design uncertain | Self-report-only measures | Limitation sentence detected |
|---|---|---|---|---|---|
| learning_achievement | 552 | 142 | 120 | 198 | 54 |
| personalized_learning | 673 | 150 | 215 | 137 | 84 |
| motivation | 453 | 152 | 106 | 233 | 29 |
| institutional_governance | 553 | 147 | 87 | 165 | 58 |
| critical_thinking | 464 | 128 | 114 | 153 | 48 |
| academic_integrity | 406 | 126 | 67 | 150 | 47 |
| unclassified | 1,075 | 176 | 226 | 278 | 74 |

- **Causal wording in non-experimental abstracts** (for example "improves", "leads to" in result, interpretation or recommendation sentences of a record classified non-experimental) is common in every large category. This is a reading cue about the text. The causal-language detector is **not yet evaluated** (`evaluation.json`), so these counts have unknown precision.
- **Limitation sentences** are detected in few records (for example 54 of 552 in learning_achievement). Abstracts often omit limitations and the limitation role had 1 benchmark example (recall 0.0), so "no limitation detected" says nothing about study soundness.
- **Structured abstracts** are almost absent (between 0 and 2 records per category), so the strong heading cues that help role detection in medical abstracts rarely apply here.
- **Longitudinal cues** are rare: 10 records in long_term_consequences, 7 in student_engagement, 6 in learning_achievement.

---

## 4. What authors report

### 4.1 Direction of finding sentences [MEASURED]

Each record has one record-level direction, derived only from sentences classified as **finding** (`taxonomy.json` `directions`; `docs/evidence-framework.md` §2.3). Source: `aggregates.json` `by_direction`; per category `evidence_profile.json` `by_direction`.

Across the 3,638 records:

- 491 records contain at least one sentence classified as reporting a positive (favourable) direction, and no finding sentence classified in another resolved direction (rule: `record_direction` in `nlp/classification/claims.py`);
- 99 records contain finding sentences classified in more than one direction, or a single sentence reporting two directions (mixed);
- 79 records contain a sentence classified as reporting no difference or no effect (null);
- 52 records contain a sentence classified as reporting an unfavourable direction (negative);
- 663 records contain finding sentences whose direction could not be resolved (unclear);
- **2,254 records (62.0%) have no finding sentence detected** (not stated).

Only 721 records (19.8%) have a detected favourable, null, unfavourable or mixed direction at all.

By category (counts only; no favourable share is computed, by design):

| Category | n | Favourable | No difference | Unfavourable | Mixed | Unclear | No result sentence found |
|---|---|---|---|---|---|---|---|
| learning_achievement | 552 | 139 | 19 | 4 | 34 | 110 | 246 |
| motivation | 453 | 92 | 21 | 9 | 29 | 125 | 177 |
| personalized_learning | 673 | 83 | 9 | 6 | 14 | 75 | 486 |
| critical_thinking | 464 | 82 | 8 | 12 | 23 | 92 | 247 |
| institutional_governance | 553 | 66 | 6 | 8 | 14 | 96 | 363 |
| academic_integrity | 406 | 58 | 5 | 8 | 12 | 79 | 244 |
| student_engagement | 321 | 56 | 3 | 6 | 16 | 70 | 170 |
| long_term_consequences | 290 | 56 | 3 | 6 | 21 | 60 | 144 |
| automated_assessment | 383 | 52 | 8 | 8 | 18 | 59 | 238 |
| creativity | 224 | 49 | 2 | 3 | 6 | 33 | 131 |
| teacher_productivity | 240 | 44 | 7 | 9 | 3 | 45 | 132 |
| educational_equity | 342 | 38 | 3 | 2 | 11 | 46 | 242 |
| ai_tutoring | 246 | 31 | 5 | 3 | 9 | 34 | 164 |
| privacy | 342 | 31 | 3 | 2 | 5 | 52 | 249 |
| algorithmic_bias | 158 | 13 | 0 | 2 | 3 | 13 | 127 |
| accessibility | 100 | 11 | 1 | 1 | 1 | 17 | 69 |
| teacher_workload | 33 | 3 | 0 | 1 | 0 | 4 | 25 |
| knowledge_retention | 14 | 3 | 0 | 0 | 0 | 1 | 10 |
| unclassified | 1,075 | 98 | 25 | 12 | 16 | 172 | 752 |

Read this table as: "in this corpus, 139 records labelled learning_achievement contain a sentence classified as reporting a favourable direction". It does **not** say that AI improves achievement, and the columns must not be compared as votes. The direction concerns whatever outcome and comparison each sentence reports; one record's favourable sentence may be about perceived usefulness and another's null sentence about test scores. In the experimental design group (185 records), 63 records have a favourable, 7 a null, 2 an unfavourable and 22 a mixed direction, and 91 have unclear or no detected direction (`records_index.json`, design × direction).

### 4.2 Why the favourable column is larger, and why that is not evidence of effect

1. **Detection limits.** Finding-sentence recall is 0.31 (§1.3), and direction itself is not a scored component. Most result sentences are not seen at all, and negated or hedged results are harder to detect than positive "significantly improved" phrasing. Null results may be under-detected more than favourable ones (UNVERIFIED: the benchmark does not score direction per class).
2. **Publication bias.** The corpus is published, indexed, English-language and abstract-available. Non-reporting bias arises when reporting depends on the direction or size of results (Cochrane Handbook ch. 13, via `docs/evidence-framework.md` §2.9). Education studies that are published, small or experimenter-measured report effect sizes about twice as large (Cheung & Slavin 2016, as reported by the authors). EDUINTEL has no effect sizes or standard errors and cannot test for this bias.
3. **Spin.** Abstract conclusions can be more favourable than the results; Boutron et al. (2010) found spin in the conclusions of 58.3% of 72 biomedical trial abstracts with non-significant primary outcomes. That rate is from medicine and is not transferred here, but the pattern is why only finding sentences, not interpretations, feed the direction count.
4. **Comparator and outcome matter.** Verified syntheses show that results depend on the comparison condition and outcome measure (Ma et al. 2014: ITS vs large-group instruction g = .42, no significant difference vs individual human tutoring; Kulik & Fletcher 2016: results depended strongly on locally developed vs standardised tests). An abstract-level direction carries neither.

---

## 5. Where evidence in this corpus is thin, conflicting or missing

Everything in this section is a **potential** signal in this corpus that requires human verification. None of it shows that research is missing from the literature.

### 5.1 The 26 conflict groups: reported differences, not settled contradictions [MEASURED]

Source: `conflicts.json`. A group exists when, within one category (all populations, or one population), at least 2 records contain a finding sentence classified favourable and at least 2 contain one classified null or unfavourable. Entries are shown side by side; nothing is netted.

- **26 groups** across 12 categories: accessibility, institutional_governance and teacher_productivity have 3 groups each; academic_integrity, ai_tutoring, automated_assessment, critical_thinking, learning_achievement, motivation, personalized_learning and student_engagement 2 each; educational_equity 1.
- The groups hold 411 quoted sentences from 200 distinct records; all 411 entries carry a DOI or source URL. The most frequent designs among them are survey (101 entries), qualitative (66), observational (62), mixed methods (59) and quasi-experimental (54).
- Largest groups (all populations): learning_achievement 66 records (60 favourable, 6 no difference, 0 unfavourable); motivation 53 (41 / 10 / 2); critical_thinking 36 (31 / 3 / 2); institutional_governance 31 (25 / 3 / 3); personalized_learning 30 (26 / 3 / 1). The per-direction numbers are given only so readers know how many entries exist (display is capped at 20 per side); they are not a tally of which side wins.

**How to read a conflict group.** The groups are formed by category × population, not by category × outcome as the spec intends (`reports/validity-audit.md` P10-08, still the case in this build: groups carry a `population` field and no outcome). Two sentences in one group can concern different outcomes, comparators, designs and samples. The Phase 10 audit read 18 sentences and found, for example, a gender-difference null result and a "reduced the correction time" sentence on the null-or-unfavourable side, and a favourable entry (ERIC:EJ1507239) in which the outperformed condition was the unrestricted-AI group. A conflict group is therefore "findings worded in different directions within a category", a prompt to read both sides, and never a contradiction that EDUINTEL has established.

### 5.2 The gap matrix: 0 flagged cells, and why [MEASURED]

Source: `gap_matrix.json` (`summary`, `cells`, `flag_rule`). The matrix has 234 cells in two grids: 18 categories × 6 populations (108 cells) and 18 categories × 7 design groups (126 cells).

Flag rule (verbatim in `gap_matrix.json` `flag_rule`, gap_matrix_spec v1.0.0): a cell is marked when it has 2 or fewer records while at least 5 are expected from its row and column totals (or 0 while at least 3 are expected), in a reliable row of at least 20 records; hatched cells, sparse rows and the unspecified and unclassified columns are never marked.

| Cell status | Cells |
|---|---|
| Excluded column (unspecified population, unclassified design) | 36 |
| Sparse row (knowledge_retention) | 11 |
| Hatched: low-confidence share of labels 0.5 or more | 163 |
| Plain (no signal) | 24 |
| **Meeting the count rule** | **4** (all hatched, low-confidence share 1.0) |
| **Flagged** | **0** |

The four cells that meet the count rule but are hatched (verification status `not_checked` for all 234 cells):

| Category | Other axis | n | Expected |
|---|---|---|---|
| creativity | special needs and disability | 2 | 8.0 |
| accessibility | experimental design | 1 | 5.4 |
| privacy | experimental design | 2 | 19.6 |
| algorithmic_bias | experimental design | 1 | 9.6 |

**Why 0 flags.** Only 4 of 18 rows pass the reliability rule (accessibility, educational_equity, institutional_governance, motivation; `summary.rows_reliable`), because most category labels are low-confidence (§2.1). "0 flagged" is therefore a property of this corpus, its classifiers and these heuristic thresholds. It is not evidence that the corpus has no thin areas. Three of the four count-rule cells are experimental-design cells in ethics-type categories, where few experiments is expected and not by itself a shortcoming (§3.1).

### 5.3 What authors say future research should do [MEASURED]

Source: `future_work.json`. 305 sentences classified as future work, from 294 records. This covers only sentences inside the displayed abstract excerpt, and the future-work role has benchmark F1 0.5333 on only 8 examples, so the set is incomplete.

- **By category** (a sentence counts in each category of its record): personalized_learning 78, institutional_governance 46, learning_achievement 45, automated_assessment 42, critical_thinking 42, motivation 40, educational_equity 35, academic_integrity 34, long_term_consequences 34, privacy 32; 74 sentences come from unclassified records.
- **Population or design named in the sentence by the authors** (90 of 305 sentences): teachers 38, **longitudinal 36**, higher education 13, K-12 5, qualitative or mixed 5, experimental 3, adult or professional 3, special needs 1.
- **Most frequent content words and word pairs** (number of sentences containing them; computed with a fixed stoplist, Appendix A): "diverse" 26, "ethical" 24, "long-term" 22, "contexts" 21, "empirical" 18, "longitudinal" 15; pairs "educational contexts" 13, "learning outcomes" 10, "long-term impacts" 9, "diverse educational" 9, "long-term effects" 6, "sample size" 5, "teacher training" 5, "professional development" 5, "ethical considerations" 5.

The recurring themes in authors' calls are **longer-term and longitudinal study, more diverse educational contexts, more empirical work, ethical considerations, and teacher training or professional development.** These are what authors call for. They are not evidence that such research does not exist; authors routinely write such sentences regardless of the state of the field.

### 5.4 Thin areas in this corpus (potential gaps requiring human verification)

Taking §2–§5 together, the areas with few records or weak signals **in this corpus** are:

1. knowledge_retention (14 records) and teacher_workload (33): too thin to profile; possibly a vocabulary or taxonomy artefact.
2. Experimental designs in privacy, algorithmic_bias, accessibility and institutional_governance (1–8 records each), noting that experiments may not be the right design for these questions.
3. Special needs and disability (83 records) and adult or vocational (71) populations; and 1,560 records with no stated population.
4. Longitudinal designs: few longitudinal cues (at most 10 per category) while 36 future-work sentences name longitudinal study.
5. long_term_consequences: 290 records, but benchmark F1 0.0, so its content is unknown rather than thin.

Each needs a targeted OpenAlex or ERIC search and a check against the anchor syntheses before anyone calls it a gap (`research-gap-analysis` procedure step 7). None has been verified.

---

## 6. Entity and topic landscape

### 6.1 AI systems and concepts (canonical entity ids only) [MEASURED]

Source: `aggregates.json` `by_entity` (records mentioning each canonical id), labels from `taxonomy.json` `entities`. The entity catalogue has no person label; no person names are counted or shown. Entity exact-match F1 is 0.5911; AI_SYSTEM is the best-measured label (F1 0.844), the other labels have recall below one third (`reports/nlp-evaluation.md` §2.1).

| Label | Most frequent canonical ids (records) |
|---|---|
| AI_SYSTEM | artificial_intelligence 3,027; generative_ai 1,048; chatgpt 865; ai_in_education 322; ai_chatbot 244; machine_learning 194; intelligent_tutoring_system 179; large_language_model 174; deep_learning 106; natural_language_processing 94 |
| LEARNING_OUTCOME | engagement 560; critical_thinking 392; learning_outcomes 310; ai_literacy 310; academic_achievement 271; motivation 249; creativity 224; digital_literacy 203; problem_solving 144; self_efficacy 115 |
| RESEARCH_METHOD | survey 922; interview 432; mixed_methods 257; systematic_review 230; qualitative_research 219; thematic_analysis 193; case_study 154; literature_review 146; prisma 124; experimental_design 124 |
| POPULATION | higher_education 856; undergraduate_students 457; secondary_school 209; efl_learners 129; primary_school 110; preservice_teachers 102; graduate_students 74 |
| EDU_TECH | adaptive_learning 212; educational_technology 114 |
| DATASET | scopus 133; web_of_science 92 |

`artificial_intelligence` appears in most records because it is a query term. Among specific systems, generative AI and ChatGPT dominate (1,048 and 865 records), while intelligent tutoring systems, the focus of the older verified syntheses, appear in 179 records. Scopus and Web of Science appear as DATASET entities mainly because review records name their search databases.

### 6.2 NMF topics (exploratory, k = 6) [MEASURED]

Source: `topics.json` (NMF on TF-IDF, k = 6, `random_state` 20261204, mean best-match Jaccard 1.0 over 4 seeds). Topics are word clusters, not validated research themes; each record is assigned to its highest-scoring topic. Labels in the first column are Scholar's reading of the top terms, not data.

| Topic | Records (dominant) | Top terms | Reading (team judgement) |
|---|---|---|---|
| 0 | 646 | generative, genai, chatgpt, academic, critical, writing, thinking, higher education | GenAI in higher-education writing, critical thinking and integrity |
| 1 | 761 | teachers, data, perceived, questionnaire, significant, perceptions, positive, descriptive | Questionnaire studies of perceptions and acceptance |
| 2 | 937 | educational, process, teaching, teachers, system, technology, application, development | General AI-in-teaching and technology application |
| 3 | 69 | dan, yang, dalam, ini, dengan, pembelajaran, penelitian | Indonesian-language function words (see below) |
| 4 | 381 | language, english, language learning, foreign language, efl, writing | Language learning and EFL |
| 5 | 844 | ethical, review, challenges, integration, higher education, literature, systematic, institutional | Reviews, ethics and institutional integration |

Topic 3 consists of Indonesian function words ("dan", "yang"). This suggests that about 69 records contain substantial non-English abstract text despite the English-language filter and the 5 non-English exclusions. English-only rules will misclassify these records (`reports/nlp-evaluation.md` §3.1 item 6 reports the same class of error for a Spanish abstract). UNVERIFIED: the 69 records were not read one by one.

### 6.3 Co-occurrence graph (not causation) [MEASURED]

Source: `graph.json`: 104 entity nodes, 1,119 edges, all of type `co_occurs_in_abstract`, minimum support 5 records, `causal: false`, caption "co-occurrence in abstracts, not causation".

- The most frequent pairs combine method and setting: higher_education–survey (285 records), chatgpt–survey (255), chatgpt–higher_education (226), survey–undergraduate_students (213).
- AI system–outcome pairs: chatgpt–critical_thinking (159 records, NPMI 0.171), chatgpt–engagement (146, NPMI 0.029), chatgpt–learning_outcomes (86), chatgpt–writing_performance (44, NPMI 0.158), engagement–intelligent_tutoring_system (46, NPMI 0.117).

An edge means two ids are mentioned in the same abstract. It does not mean that one affects the other, that the abstract reports an effect, or in which direction. A low NPMI (for example 0.029 for chatgpt–engagement) means the pair co-occurs barely more than both terms' frequency would predict.

---

## 7. What this analysis cannot establish

### 7.1 Dataset coverage and sampling

- A seeded sample of about 10% of one OpenAlex query and about 9% of one ERIC query, with unequal yearly fractions (§1.2). Counts describe this sample, not the field.
- One query string per source (`docs/academic-datasets.md` §4.2), English only, articles and reviews only, OpenAlex primary topic T14414. Work that uses other vocabulary (for example "learning analytics" without "artificial intelligence" in the title) is under-retrieved. No per-category known-item recall has been measured; 1 of 4 checked anchor syntheses is in the corpus (§1.2).
- Abstracts only; OpenAlex abstracts are reconstructed from inverted indexes. No full text was read.
- 6 retracted records were excluded (status as of the snapshot); retractions after 2026-12-04 are not reflected.

### 7.2 Language-model and classifier errors (measured)

From `evaluation.json` (benchmark run 2, n = 80, AI-assisted reference labels, not human gold, human spot-check n = 0):

- taxonomy micro-F1 0.5603 (recall 0.4737); long_term_consequences F1 0.0 (n = 9), knowledge_retention recall 0.0 (n = 2);
- study-design accuracy 0.575 (macro-F1 0.4326); conceptual recall 0.3333, position recall 0.25;
- sentence-role accuracy 0.4517; finding recall 0.3114; recommendation recall 0.087;
- entity exact F1 0.5911; POPULATION recall 0.1804, LEARNING_OUTCOME recall 0.2973;
- causal-language cues and boosters: not yet evaluated; record direction and the population facet: not scored.

The benchmark has 80 records, so per-class figures with n of 6 or fewer cannot be interpreted. Because the reference labels are AI-assisted, these numbers measure agreement with those labels, not correctness. spaCy's published OntoNotes accuracy does not apply to academic abstracts (CLAUDE.md §10).

### 7.3 Classification uncertainty

29.5% of records have no category; 55.3% of category labels are low-confidence; 19.1% of records have no design; 42.9% have no stated population; 62.0% have no detected result sentence. Each of these is partly author behaviour and partly classifier recall, and this analysis cannot separate the two. Reliable rows in the gap matrix are 4 of 18.

### 7.4 Publication bias and promotional abstracts

The corpus over-represents published, indexed, English-language, abstract-available work, which is likely to over-represent favourable results. Without effect sizes and standard errors, funnel-plot methods cannot be used, so the size of this bias is unknown. Abstracts can state conclusions more favourably than their results, and selective outcome reporting cannot be detected without protocols or full texts.

### 7.5 Research mapping, not a systematic review

EDUINTEL had no registered protocol, no dual human screening, no full-text assessment, no risk-of-bias appraisal (RoB 2, ROBINS-I), no certainty rating (GRADE) and no effect-size synthesis. It follows the PRISMA 2020 flow-diagram layout for transparency only and is not PRISMA-compliant (Page et al. 2021). It is closer in purpose to a scoping-style map (Arksey & O'Malley 2005; PRISMA-ScR), but it is not a scoping review either, because screening and charting were automated. Readers who need an answer to "does it work?" should read the established syntheses (§Sources) and recent systematic reviews, and treat EDUINTEL as a guide to which records to read.

---

## Appendix A. Reproduction

The analysis script was run with the project virtual environment (`.venv/bin/python`, Python 3.13) from the repository root on 2026-12-04. It is read-only and opens only these files and fields:

| Section | Files and fields |
|---|---|
| §1 | `flow.json` (`identification`, `screening`, `included`, `honesty_statement`); `build_info.json` (`counts`, `versions`, `spec_versions`, `built_at`); `data/metadata/manifest.json` (`seeds`, `window`); `reports/dataset-report.md` §3 table (sampling fractions); `records_index.json` (anchor ids) |
| §1.3, §7.2 | `evaluation.json` (`components[].overall`, `per_label`, `ci95`, `status`, `label_provenance`) |
| §2 | `aggregates.json` (`by_category`, `n_unclassified_category`, `category_by_population`); `records_index.json` (`categories`, `populations`); `evidence_profile.json` (`label_confidence`); `trends.json` (`year_totals`, `series`) |
| §3 | `aggregates.json` (`by_design`); `taxonomy.json` (`design_groups`); `records_index.json` (`design`, `design_confidence`); `site/data/records/shard-*.json` (`sample_size`) with `nlp.classification.claims.n_band`; `evidence_profile.json` (`by_design_group`, `reporting_cues`, `limitation_stated`) |
| §4 | `aggregates.json` (`by_direction`); `evidence_profile.json` (`by_direction`); `records_index.json` (`directions` × `design`) |
| §5 | `conflicts.json` (`groups[].sides`, `items`); `gap_matrix.json` (`summary`, `cells`, `flag_rule`); `future_work.json` (`items[].categories`, `named_cues`, `text` for word counts only) |
| §6 | `aggregates.json` (`by_entity`); `taxonomy.json` (`entities`); `topics.json`; `graph.json` (`nodes`, `edges`) |

Future-work word counts: lower-cased tokens matching `[a-z][a-z-]+`, length 3 or more, minus a fixed stoplist of function words and generic research words ("future", "research", "studies", "should", …); counted once per sentence. They are exploratory.

**Difference from the Phase 10 audit build.** `reports/validity-audit.md` measured builds written at 06:38 and 06:53 UTC. This analysis uses the later build (07:36:49 UTC). In this build the `unclear` direction and the separate `not_reported` / `not_applicable` bands exist (audit findings P10-06 and P10-07 appear addressed in the data), and conflict entries carry a DOI or source URL (P10-03, data side). Records with no population: 1,560 in this build, against 1,567 quoted in the audit text. Conflict grouping by population rather than outcome (P10-08) is unchanged.

---

## Sources

**Data files (EDUINTEL build 2026-12-04T07:36:49Z, snapshot 2026-12-04):** `site/data/aggregates.json`, `trends.json`, `evidence_profile.json`, `conflicts.json`, `gap_matrix.json`, `future_work.json`, `topics.json`, `graph.json`, `taxonomy.json`, `flow.json`, `build_info.json`, `evaluation.json`, `records_index.json`, `retracted.json`, `records/shard-*.json`; `data/metadata/manifest.json`.

**Reports and docs:** `reports/nlp-evaluation.md` (run 2); `reports/validity-audit.md` (Phase 10 section); `reports/dataset-report.md` §3; `docs/research-taxonomy.md`; `docs/evidence-framework.md`; `docs/adr/0003-corpus-scope-and-screening.md`; CLAUDE.md §§1, 7, 9, 10.

**Knowledge notes:** `knowledge/academic-research/abstract-interpretation.md`, `prior-ai-in-education-reviews.md`, `source-evaluation.md` (all Verified 2026-12-03).

**Methodological references** (each DOI resolved through `https://api.openalex.org/works/doi:<DOI>` on 2026-12-04; title, year and `is_retracted: false` confirmed):

- Page MJ, et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ*. https://doi.org/10.1136/bmj.n71 (OpenAlex W3118615836). Verified: 2026-12-04
- Tricco AC, et al. (2018). PRISMA Extension for Scoping Reviews (PRISMA-ScR). *Annals of Internal Medicine*. https://doi.org/10.7326/M18-0850 (W2891378911). Verified: 2026-12-04
- Rethlefsen ML, et al. (2021). PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews*. https://doi.org/10.1186/s13643-020-01542-z (W3123497531). Verified: 2026-12-04
- Arksey H, O'Malley L (2005). Scoping studies: towards a methodological framework. https://doi.org/10.1080/1364557032000119616 (W2075950485). Verified: 2026-12-04
- Cheung ACK, Slavin RE (2016). How Methodological Features Affect Effect Sizes in Education. *Educational Researcher*. https://doi.org/10.3102/0013189X16656615 (W2470242385). Verified: 2026-12-04
- Boutron I, et al. (2010). Reporting and Interpretation of Randomized Controlled Trials With Statistically Nonsignificant Results for Primary Outcomes. *JAMA*. https://doi.org/10.1001/jama.2010.651 (W2022419394). Verified: 2026-12-04
- Ma W, Adesope OO, Nesbit JC, Liu Q (2014). Intelligent tutoring systems and learning outcomes: A meta-analysis. *J Educ Psychol*. https://doi.org/10.1037/a0037123 (W2117655204). Verified: 2026-12-04
- Kulik JA, Fletcher JD (2016). Effectiveness of Intelligent Tutoring Systems: A Meta-Analytic Review. *RER*. https://doi.org/10.3102/0034654315581420 (W1985824294). Verified: 2026-12-04
- VanLehn K (2011). The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems. *Educational Psychologist*. https://doi.org/10.1080/00461520.2011.611369 (W2051339053). Verified: 2026-12-04
- Zawacki-Richter O, Marín VI, Bond M, Gouverneur F (2019). Systematic review of research on artificial intelligence applications in higher education. *IJETHE*. https://doi.org/10.1186/s41239-019-0171-0 (W2981863007). Verified: 2026-12-04
- The effect sizes quoted from Ma et al. (2014) and Kulik & Fletcher (2016), the Boutron et al. (2010) spin rate and the Cheung & Slavin (2016) finding are taken from `knowledge/academic-research/prior-ai-in-education-reviews.md` and `docs/evidence-framework.md` (abstracts checked 2026-12-03); they were not re-read on 2026-12-04.
- Cochrane Handbook ch. 13 (non-reporting bias) is cited via `docs/evidence-framework.md` §2.9 (Verified 2026-12-03); not re-fetched.

## Verified facts vs. recommendations

| Statement | Status |
|---|---|
| All corpus counts, shares, cell counts and benchmark scores in §1–§6 | [MEASURED] read from the named `site/data` files on 2026-12-04, n as stated |
| Sampling fractions by year | [MEASURED] computed from the generated table in `reports/dataset-report.md` §3 |
| Methodological reference DOIs and titles | [VERIFIED] via OpenAlex API, 2026-12-04 |
| Topic labels in §6.2 and the summary of future-work themes in §5.3 | [RECOMMENDATION] Scholar's reading of term lists |
| About 69 records contain substantial Indonesian text | [UNVERIFIED] inferred from NMF topic 3 terms; records not read |
| Null results may be under-detected more than favourable ones | [UNVERIFIED] direction is not a scored benchmark component |
| The thin areas in §5.4 | Potential gaps in this corpus, requiring human verification; none verified |
