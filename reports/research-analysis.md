# EDUINTEL research analysis: what this corpus shows, and what it cannot show

- **Question:** What does the EDUINTEL corpus (snapshot 2026-12-04, final build) show about what AI-in-education research studies, how it studies it, what its authors report, and where the evidence in this corpus is thin, conflicting or missing?
- **Owner:** Scholar (`academic-research`). **Date:** 2026-12-04. **Phase:** 13. **Revision:** 2, regenerated on the final build (3,555 records). It replaces revision 1, which described the earlier 3,638-record build.
- **Status of this document:** a descriptive analysis of a research map. It is **not** a systematic review, a meta-analysis, or a verdict on whether any AI intervention works.
- **How the numbers were produced:**
  - Every number was read from `site/data/*.json` (build written 2026-12-04T08:08:44Z, `pipeline_version` 1.0.0, `corpus_sha256` 9a35ead3e2e5…) or from a named report.
  - The reading script is `scripts/analysis/research_analysis.py`, which is read-only. It was run twice on 2026-12-04 and produced byte-identical output (Appendix A). No number was typed from memory.
  - Percentages are of the 3,555 records in the map unless another denominator is named.
- **Wording:** this report follows CLAUDE.md §9–§10 and `docs/evidence-framework.md` §2.8. It uses "N records in this corpus …", "authors report" and "associated with". A count of records is never a count of studies, participants or effects.

---

## 1. The corpus and how to read this report

### 1.1 Scope, sources and record flow [MEASURED]

| Item | Value | Source |
|---|---|---|
| Window, language, types | 2015–2026 (2026 partial), English, article and review | `data/metadata/manifest.json` `window`; ADR-0003 |
| OpenAlex precision query `oa-core-v1` | 3,000 records sampled from 28,725 reported by the API (about 10.4%) | `flow.json` `identification.sources` |
| ERIC peer-reviewed query `eric-v1` | 1,000 records sampled from 11,549 reported (about 8.7%) | `flow.json` |
| Identified | 4,000 | `flow.json` |
| Removed before screening | 25 duplicates (11 same DOI, 14 same or near-identical title); 6 retracted; 0 without abstract | `flow.json`; `retracted.json` |
| Screened (automated, titles and abstracts) | 3,969 | `flow.json` `screening.records_screened` |
| Excluded at acquisition (metadata rules) | 115 not an article or review; 47 abstracts under 50 words; 5 not English by language field | `flow.json` stage `acquisition_metadata_rules` |
| **Excluded at build: English check (new, inclusion_criteria v1.1)** | **36** by rule A (non-Latin script) and **47** by rule B (English function-word ratio): 83 in total, all from OpenAlex | `flow.json` stages `build_language_script_check`, `build_language_check`; `reports/dataset-report.md` §4A |
| Excluded at build: AI-relevance rule (ERIC only, tau = 2, untuned) | 84 with no AI term in the title or abstract; 80 with AI mentioned only in passing | `flow.json` stage `build_ai_relevance_eric` |
| Flagged as borderline for human audit (not excluded) | 94 | `flow.json` `screening.borderline_flagged` |
| **Records in the map** | **3,555** (OpenAlex 2,862, ERIC 693; article 3,412, review 143) | `flow.json` `included`; `aggregates.json`; `build_info.json` `counts` |
| Sentences and entity mentions analysed | 30,072 sentences; 51,131 entity mentions | `build_info.json` `counts` |
| Toolchain | Python 3.13.18, nltk 3.9.4, spaCy 3.8.18, `en_core_web_sm` 3.8.0, scikit-learn 1.9.1; taxonomy v1.0, design_rules v1.0, claim_cues v1.0.1, inclusion_criteria v1.1 | `build_info.json` `versions`, `spec_versions` |

**About the English check.** Revision 1 of this report noticed that one NMF topic consisted of Indonesian function words. That suggested some abstracts were not English even though OpenAlex labelled them `en`. The observation led to the build-time English check:

- 83 OpenAlex records labelled `en` turned out to have non-English abstracts (`reports/dataset-report.md` §4A, "OpenAlex `language` metadata was wrong for 83 records").
- In the final build no topic is made of non-English function words (§6.2).

**Two disclosed selection limits** (cited from the named sources, not re-measured here):

- **AI-relevance screening was asymmetric.** The rules were applied only to ERIC, where they excluded 164 of 857 records (19.1%). An Atlas audit then applied the same rules, read-only, to the 2,862 OpenAlex records in the map. Only 5 would fail (0.17%): 1 with no AI term and 4 below the threshold (`reports/integration-log.md`, "Atlas audit for Method finding 8"). The OpenAlex query therefore largely enforces AI relevance by construction. The 5 records stay in the map and are disclosed.
- **Dedup errors affect 3 records and are deferred to the next snapshot** (`docs/methodology.md` §15.2):
  - one wrong title merge removed 2 real records (W7220050940 and W7220075301 were merged into W7204783036);
  - one true duplicate pair is still in the map (W7168088729 / W7168095255).
  - The map is therefore 2 records short and has 1 extra, a net difference of +1 relative to a corrected map.

The flow diagram uses the PRISMA 2020 layout only so that readers can follow the selection. In the words of `flow.json` `honesty_statement`, EDUINTEL "is not a PRISMA-compliant systematic review".

### 1.2 A seeded sample, not a census [MEASURED + interpretation]

The corpus is a **seeded sample** of indexed literature (seed 20261204 for both sources, `manifest.json` `seeds`). It is not the field.

1. **Sampling fractions differ by year.** OpenAlex was sampled per year with at least 50 records per year (ADR-0003). From the generated table in `reports/dataset-report.md` §3, the OpenAlex fraction is:
   - 1.000 for 2015–2018;
   - 0.391 for 2020;
   - 0.157 for 2022;
   - 0.098 for 2023–2026.

   ERIC was sampled proportionally, at 0.083–0.087 every year. Early years are therefore over-represented compared with the indexed population. Yearly record counts describe the sample, not publishing volume.
2. **The corpus is recent-heavy.**
   - 3,264 of 3,555 records (91.8%) are from 2023–2026.
   - 1,436 records (40.4%) are from the partial year 2026 (`trends.json` `year_totals`).
   - Statements about "the corpus" are mainly statements about publications from the generative-AI era.

**Known-item spot check (not a recall measurement).** Four anchor syntheses were checked by OpenAlex work id in `records_index.json`. One is in the corpus: Zawacki-Richter et al. 2019, W2981863007. Three are not:

- VanLehn 2011 and Ma et al. 2014 fall before the window;
- Kulik & Fletcher 2016 was not retrieved.

A sample of about 10% is not expected to contain any particular paper.

### 1.3 Classifier accuracy bounds every count [MEASURED]

All labels in this report come from rule-based classifiers applied to abstracts: categories, designs, populations, directions and cues.

- **Benchmark:** accuracy was measured on a held-out benchmark in benchmark run 3, the final counted run. It has n = 80 abstracts and `benchmark_used_for_tuning: false`.
- **Labels:** these are **AI-assisted reference labels, not human gold**. Two AI-assisted passes were adjudicated by the pass A annotator, and the human spot-check is n = 0.
- **Sources:** `site/data/evaluation.json`; `reports/nlp-evaluation.md` §2.0.
- **Why run 3 differs from run 2:** two non-English benchmark records left the map. They stay in the frozen benchmark, scored with empty predictions.

| Component | Benchmark result (run 3) | 95% CI (bootstrap, 1,000 resamples) | What it bounds below |
|---|---|---|---|
| Taxonomy (18 categories) | micro-F1 0.5603 (P 0.6857, R 0.4737); macro-F1 0.4895; 152 gold labels | 0.4701–0.6383 | §2 category counts |
| Study design | accuracy 0.5625; macro-F1 0.4307; 80 records | 0.45–0.675 | §3 design mix |
| Sentence roles | accuracy 0.4428; macro-F1 0.3369; 673 sentences. Finding role: P 0.8966, **R 0.3114** (support 167) | 0.3934–0.4924 | §4 directions, §5 future work |
| Entities (exact span) | F1 0.587 (P 0.7221, R 0.4944); 1,440 spans. AI_SYSTEM F1 0.8324; POPULATION R 0.1804 | 0.5389–0.6315 | §6 entity landscape |
| Hedged flag | F1 0.6118 (55 positives) | 0.4675–0.74 | hedge cues |
| Negated flag | F1 0.6471 (14 positives) | 0.40–0.8095 | null cues |
| Causal-language cue, boosters | **not yet evaluated** | – | §3.3 causal-wording counts |
| Finding direction, population facet | **not scored** by the benchmark | – | §2.2, §4 |

**How to read these scores.**

- **Taxonomy recall of 0.47:** on the benchmark, the classifier found fewer than half of the reference category labels.
- **Taxonomy precision of 0.69:** about three in ten of its labels did not match the reference.
- **Consequence for counts:** every category count here is an approximate count of records whose abstract wording matched the rules. It is not a measure of how much research exists on a topic.
- **Finding-sentence recall of 0.31:** most result sentences go undetected. This drives the large "no result sentence found" counts in §4.

---

## 2. What the corpus studies

### 2.1 Distribution over the 18 categories (taxonomy v1.0) [MEASURED]

Sources:

- counts: `aggregates.json` `by_category` and `n_unclassified_category`;
- label confidence: `evidence_profile.json` `label_confidence`;
- per-category benchmark scores: `evaluation.json` (taxonomy `per_label`).

Records can carry several categories, so the counts do not sum to 3,555.

| Category | Records | % of 3,555 | Low-confidence share of labels | Benchmark F1 (support) |
|---|---|---|---|---|
| personalized_learning | 673 | 18.9% | 0.54 | 0.7429 (19) |
| institutional_governance | 552 | 15.5% | 0.46 | 0.6 (10) |
| learning_achievement | 549 | 15.4% | 0.54 | 0.5714 (18) |
| critical_thinking | 463 | 13.0% | 0.56 | 0.7143 (8) |
| motivation | 451 | 12.7% | 0.43 | 0.6316 (11) |
| academic_integrity | 405 | 11.4% | 0.58 | 0.6667 (8) |
| automated_assessment | 383 | 10.8% | 0.54 | 0.25 (10) |
| educational_equity | 342 | 9.6% | 0.47 | 0.5 (6) |
| privacy | 341 | 9.6% | 0.74 | 0.4444 (4) |
| student_engagement | 321 | 9.0% | 0.62 | 0.5556 (12) |
| long_term_consequences | 290 | 8.2% | 0.67 | **0.0** (9) |
| ai_tutoring | 245 | 6.9% | 0.55 | 0.75 (4) |
| teacher_productivity | 238 | 6.7% | 0.63 | 0.4348 (17) |
| creativity | 224 | 6.3% | 0.56 | 0.7273 (5) |
| algorithmic_bias | 157 | 4.4% | 0.65 | 0.8889 (5) |
| accessibility | 99 | 2.8% | 0.33 | not defined (0 gold) |
| teacher_workload | 33 | 0.9% | 0.76 | 0.3333 (4) |
| knowledge_retention | 14 | 0.4% | 0.79 | not defined (2 gold, recall 0.0) |
| **unclassified (no category)** | **1,004** | **28.2%** | – | – |

Observations:

- **Unclassified is the largest single group.** 1,004 records (28.2%) match no category rule. They are counted and have their own evidence profile (`evidence_profile.json`, category `unclassified`).
- **Multi-labelling is heavy.** Of the 2,551 classified records, 1,564 (61.3%) carry two or more categories, and 5 records carry 9 (`records_index.json`). Category counts are therefore not independent.
- **Most labels are low-confidence.** 3,203 of 5,780 category labels (55.4%) are low-confidence. Only accessibility has a low-confidence share below 0.43.
- **Thin categories.**
  - knowledge_retention has 14 records and 0 high-confidence labels.
  - teacher_workload has 33 records, 76% of them low-confidence.
  - Neither supports a reading of its profile.
  - accessibility (99) and algorithmic_bias (157) are small.
  - Thinness may come from vocabulary, the sample or the classifier, not necessarily from the literature.
- **long_term_consequences has 290 records but benchmark F1 0.0** on 9 gold labels. Read its count as "records with long-term wording cues". This agrees with `reports/validity-audit.md` P10-13.
- **automated_assessment has benchmark F1 0.25** (support 10), although 383 records carry the label. Its count is weakly supported.

### 2.2 Populations studied [MEASURED]

Populations are assigned by rules (`nlp/classification/populations.py`) from the title and from objective, method and finding sentences; they are read from `records_index.json` `populations`. The population facet is **not scored by the benchmark**. The related POPULATION entity recall is 0.1804.

| Population | Records | % of 3,555 |
|---|---|---|
| Higher education | 1,148 | 32.3% |
| Teachers and teacher education | 926 | 26.0% |
| K-12 (school) | 343 | 9.6% |
| Special needs and disability | 82 | 2.3% |
| Adult, vocational and professional | 69 | 1.9% |
| **Population not stated (no population cue)** | **1,497** | **42.1%** |

- 481 records carry two or more populations.
- "Population not stated" describes the wording and the rules: a generic "students" never sets a population. It is not evidence that a study had no defined population.
- `aggregates.json` `by_population` leaves this group out, so it is computed here from empty `populations` lists.
- Per category, the share with no population ranges from 0.23 (teacher_productivity) to 0.53 (ai_tutoring, algorithmic_bias), from `aggregates.json` `category_by_population` column `unspecified`.

The corpus is weighted toward higher education and teachers. K-12, special-needs and adult or vocational settings are comparatively thin **in this corpus**. Whether this reflects the literature is not established (§7.1).

### 2.3 Trends over time (2026 is a partial year) [MEASURED]

Source: `trends.json` (`year_totals`, `series`; `partial_years` is [2026]; shares are suppressed below 15 records per year).

| Year | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (partial) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Records | 6 | 10 | 7 | 29 | 50 | 57 | 57 | 75 | 194 | 578 | 1,056 | 1,436 |

The sampling fraction differs by year (§1.2), so the rise in records per year is **not** a measure of growth in the field. Within-year **shares** are easier to interpret. The table below gives each category's share of that year's records, with the record count in brackets (`trends.json` `series`, dimension `category`):

| Category | 2022 (n = 75) | 2023 (n = 194) | 2024 (n = 578) | 2025 (n = 1,056) | 2026 partial (n = 1,436) |
|---|---|---|---|---|---|
| academic_integrity | 0.0133 (1) | 0.1082 (21) | 0.1003 (58) | 0.1051 (111) | 0.149 (214) |
| critical_thinking | 0.0267 (2) | 0.0979 (19) | 0.1003 (58) | 0.1212 (128) | 0.1741 (250) |
| institutional_governance | 0.04 (3) | 0.0361 (7) | 0.0986 (57) | 0.1534 (162) | 0.218 (313) |
| long_term_consequences | 0.0133 (1) | 0.0103 (2) | 0.0554 (32) | 0.0777 (82) | 0.1205 (173) |
| educational_equity | 0.04 (3) | 0.0464 (9) | 0.0657 (38) | 0.1136 (120) | 0.117 (168) |
| ai_tutoring | 0.1067 (8) | 0.0464 (9) | 0.0502 (29) | 0.0616 (65) | 0.0752 (108) |
| learning_achievement | 0.1467 (11) | 0.0979 (19) | 0.1315 (76) | 0.1638 (173) | 0.1713 (246) |

In this sample:

- academic_integrity and critical_thinking labels cover a larger share of records from 2023 onward than in 2022;
- institutional_governance labels grow in share through 2025 and the partial 2026.

The 2022 column rests on 75 records and is noisy. These are descriptive shares of a classified sample, not trends in research attention. The partial 2026 year is not a full year, and no line is extrapolated.

---

## 3. How the corpus studies it

### 3.1 Study-design mix [MEASURED]

Sources: `aggregates.json` `by_design` (one primary design per record); groups from `taxonomy.json` `design_groups`; confidence from `records_index.json` `design_confidence`.

| Design group (members) | Records | % |
|---|---|---|
| Experimental (randomized_controlled_trial 15, quasi_experimental 169) | 184 | 5.2% |
| Non-experimental quantitative or case-based (survey 615, observational 224, case_study 122, design_based_research 18) | 979 | 27.5% |
| Qualitative or mixed (qualitative 413, mixed_methods 231) | 644 | 18.1% |
| Reviews (systematic 234, literature 161, scoping 91, meta-analysis 27) | 513 | 14.4% |
| Conceptual and position papers (conceptual_theoretical 265, position_editorial 119) | 384 | 10.8% |
| System development and evaluation | 219 | 6.2% |
| **Design not detected (unclassified)** | **632** | **17.8%** |

- **Experimental compared with other designs.**
  - 184 records (5.2%) carry an experimental label.
  - By comparison: survey 615 records (17.3%), conceptual and position papers 384 (10.8%), reviews 513 (14.4%).
  - Of the 184 experimental labels, 82 are high-confidence, 26 medium and 76 low.
- **Design confidence overall:** high 1,434 (40.3%), medium 494 (13.9%), low 995 (28.0%), unclassified 632 (17.8%). 1,928 records have a medium- or high-confidence design (`flow.json` `included`).
- **Benchmark caution.** Design accuracy is 0.5625.
  - The better-measured labels are survey (F1 0.7778, n = 19), systematic review (F1 1.0, n = 7) and mixed methods (F1 0.7692, n = 7).
  - Conceptual (recall 0.3333, n = 9) and position papers (recall 0.25, n = 8) are often missed.
  - `unclassified` was correct for only 1 of 12 benchmark predictions (precision 0.0833).
  - Many unclassified records are therefore probably non-empirical, and the conceptual and position counts are probably undercounts.
  - The benchmark had no RCT and 4 quasi-experiments, so the experimental count is weakly validated.
- **Experimental share by category** (`evidence_profile.json` `by_design_group`):
  - learning_achievement has the highest share: 113 of 549 (0.206).
  - Ethics and governance categories have very few: privacy 2 of 341, algorithmic_bias 1 of 157, accessibility 1 of 99, institutional_governance 8 of 552.
  - For questions about experience, implementation or ethics, qualitative and conceptual work is appropriate evidence. A low experimental share there is **not** a shortcoming in itself (`docs/evidence-framework.md` §2.7).

### 3.2 Sample-size bands [MEASURED]

Each record's band is the largest participant count stated in its abstract. The band comes from the project's `n_band` function (`nlp/classification/claims.py`), applied to `sample_size.n` in the 72 record shards and the design group from `records_index.json`. Sample sizes are never summed.

| Band | Records | % |
|---|---|---|
| fewer than 30 | 170 | 4.8% |
| 30–99 | 230 | 6.5% |
| 100–499 | 386 | 10.9% |
| 500 or more | 88 | 2.5% |
| Not reported (empirical or unclassified design, no count found) | 1,817 | 51.1% |
| Not applicable (review or non-empirical design) | 864 | 24.3% |

- A participant count was detected for 874 records. That is 32.5% of the 2,691 records that are not reviews or non-empirical papers.
- The most frequent units are "students" (435), "teachers" (182) and "participants" (71).
- "Not reported" mixes abstracts that omit N with counts the extractor missed.

### 3.3 Reporting cues (design and reporting cues detected in the abstract) [MEASURED]

Sources: `evidence_profile.json` `reporting_cues` and `limitation_stated`. Counts are per category, and a record counts in each of its categories. The cues describe wording, not quality.

| Category | n | Causal wording, non-experimental design | Causal wording, design uncertain | Self-report-only measures | Limitation sentence detected |
|---|---|---|---|---|---|
| learning_achievement | 549 | 142 | 120 | 197 | 54 |
| personalized_learning | 673 | 150 | 215 | 137 | 84 |
| motivation | 451 | 152 | 106 | 233 | 29 |
| institutional_governance | 552 | 147 | 87 | 165 | 58 |
| critical_thinking | 463 | 128 | 114 | 153 | 48 |
| academic_integrity | 405 | 126 | 67 | 150 | 46 |
| unclassified | 1,004 | 176 | 226 | 275 | 74 |

- **Causal wording in non-experimental abstracts** is common in every large category. Examples are "improves" or "leads to" in result, interpretation or recommendation sentences. This is a reading cue about the text. The causal-language detector is **not yet evaluated**, so its precision is unknown.
- **Limitation sentences are detected in few records**, for example 54 of 549 in learning_achievement. Abstracts often omit limitations, and the limitation role had only 1 benchmark example (recall 0.0). "No limitation detected" therefore says nothing about how sound a study is.
- **Structured abstracts are almost absent:** 0–2 records per category.
- **Longitudinal cues are rare:** 10 records in long_term_consequences, 7 in student_engagement, 6 in learning_achievement.

---

## 4. What authors report

### 4.1 Direction of finding sentences [MEASURED]

Each record has one record-level direction, derived only from sentences classified as **finding** (`record_direction` in `nlp/classification/claims.py`; `docs/evidence-framework.md` §2.3). Sources: `aggregates.json` `by_direction`; per category, `evidence_profile.json` `by_direction`.

Across the 3,555 records:

- **positive:** 491 records contain at least one sentence classified as reporting a positive (favourable) direction, and no finding sentence classified in another resolved direction;
- **mixed:** 99 records contain finding sentences classified in more than one direction, or one sentence that reports two directions;
- **null:** 79 records contain a sentence classified as reporting no difference or no effect;
- **negative:** 52 records contain a sentence classified as reporting an unfavourable direction;
- **unclear:** 661 records contain finding sentences whose direction could not be resolved;
- **not stated:** **2,173 records (61.1%) have no finding sentence detected.**

Only 721 records (20.3%) have a detected positive, null, negative or mixed direction.

By category, counts only. No favourable share is computed, by design.

| Category | n | Favourable | No difference | Unfavourable | Mixed | Unclear | No result sentence found |
|---|---|---|---|---|---|---|---|
| learning_achievement | 549 | 139 | 19 | 4 | 34 | 110 | 243 |
| motivation | 451 | 92 | 21 | 9 | 29 | 125 | 175 |
| personalized_learning | 673 | 83 | 9 | 6 | 14 | 75 | 486 |
| critical_thinking | 463 | 82 | 8 | 12 | 23 | 92 | 246 |
| institutional_governance | 552 | 66 | 6 | 8 | 14 | 96 | 362 |
| academic_integrity | 405 | 58 | 5 | 8 | 12 | 78 | 244 |
| student_engagement | 321 | 56 | 3 | 6 | 16 | 70 | 170 |
| long_term_consequences | 290 | 56 | 3 | 6 | 21 | 60 | 144 |
| automated_assessment | 383 | 52 | 8 | 8 | 18 | 59 | 238 |
| creativity | 224 | 49 | 2 | 3 | 6 | 33 | 131 |
| teacher_productivity | 238 | 44 | 7 | 9 | 3 | 45 | 130 |
| educational_equity | 342 | 38 | 3 | 2 | 11 | 46 | 242 |
| ai_tutoring | 245 | 31 | 5 | 3 | 9 | 34 | 163 |
| privacy | 341 | 31 | 3 | 2 | 5 | 51 | 249 |
| algorithmic_bias | 157 | 13 | 0 | 2 | 3 | 12 | 127 |
| accessibility | 99 | 11 | 1 | 1 | 1 | 17 | 68 |
| teacher_workload | 33 | 3 | 0 | 1 | 0 | 4 | 25 |
| knowledge_retention | 14 | 3 | 0 | 0 | 0 | 1 | 10 |
| unclassified | 1,004 | 98 | 25 | 12 | 16 | 171 | 682 |

**How to read this table.**

- Read a cell as: "in this corpus, 139 records labelled learning_achievement contain a sentence classified as reporting a favourable direction".
- It does **not** say that AI improves achievement. The columns are not votes.
- Each direction concerns whatever outcome and comparison its sentence reports. One record's favourable sentence may be about perceived usefulness, and another's null sentence about test scores.
- **Experimental design group** (184 records; `records_index.json`, design × direction): 63 favourable, 7 null, 2 unfavourable, 22 mixed, and 90 unclear or with no detected direction.

### 4.2 Why the favourable column is larger, and why that is not evidence of effect

1. **Detection limits.**
   - Finding-sentence recall is 0.31, and direction is not a scored component of the benchmark.
   - Negated or hedged results may be harder to detect than positive "significantly improved" wording.
   - So null results may be under-detected more than favourable ones. This is UNVERIFIED, because direction is not scored per class.
2. **Publication bias.**
   - The corpus is published, indexed, English-language and abstract-available.
   - Non-reporting bias arises when reporting depends on the direction or size of results (Cochrane Handbook ch. 13, via `docs/evidence-framework.md` §2.9).
   - Cheung & Slavin (2016) report that published, small-scale and experimenter-measured education studies show effect sizes about twice as large.
   - EDUINTEL has no effect sizes or standard errors, so it cannot test for this bias.
3. **Spin.**
   - Boutron et al. (2010) found spin in the conclusions of 58.3% of 72 biomedical trial abstracts whose primary outcomes were non-significant.
   - That rate is not transferred to this corpus, but the pattern is why only finding sentences, and not interpretation sentences, feed the direction counts.
4. **Comparator and outcome matter.**
   - Ma et al. (2014) report g = .42 for intelligent tutoring systems against large-group instruction, and no significant difference against individual human tutoring.
   - Kulik & Fletcher (2016) report that results depend strongly on locally developed versus standardised tests.
   - An abstract-level direction carries neither the comparator nor the outcome measure.

---

## 5. Where evidence in this corpus is thin, conflicting or missing

Everything in this section is a **potential** signal in this corpus that needs human verification. None of it shows that research is missing from the literature.

### 5.1 The 26 conflict groups: reported differences, not settled contradictions [MEASURED]

Source: `conflicts.json`. A group forms within one category, either across all populations or for one population, when two conditions hold:

- at least 2 records contain a finding sentence classified favourable;
- at least 2 records contain one classified null or unfavourable.

Entries are shown side by side, and nothing is netted.

- **26 groups across 12 categories:**
  - 3 groups each: accessibility, institutional_governance, teacher_productivity;
  - 2 groups each: academic_integrity, ai_tutoring, automated_assessment, critical_thinking, learning_achievement, motivation, personalized_learning, student_engagement;
  - 1 group: educational_equity.
- **Content:** 411 quoted sentences from 200 distinct records, and all 411 carry a DOI or source URL. The most frequent designs among the entries are survey (101), qualitative (66), observational (62), mixed methods (59) and quasi-experimental (54).
- **Largest groups (all populations), as favourable / no difference / unfavourable:**
  - learning_achievement, 66 records: 60 / 6 / 0;
  - motivation, 53 records: 41 / 10 / 2;
  - critical_thinking, 36 records: 31 / 3 / 2;
  - institutional_governance, 31 records: 25 / 3 / 3;
  - personalized_learning, 30 records: 26 / 3 / 1.

  These numbers only tell readers how many entries exist; the display shows at most 20 per side. They are not a tally of which side wins.

**How to read a conflict group.**

- Groups are formed by category × population, not by category × outcome as the spec intends (`reports/validity-audit.md` P10-08; unchanged in this build). Two sentences in one group can therefore concern different outcomes, comparators, designs and samples.
- The Phase 10 audit read 18 sentences. On the null-or-unfavourable side it found a gender-difference null result and a sentence about "reduced the correction time". It also found a favourable entry, ERIC:EJ1507239, in which the condition that was outperformed was the unrestricted-AI group.
- A conflict group is therefore a set of "findings worded in different directions within a category". It is a prompt to read both sides, never a contradiction that EDUINTEL has established.

### 5.2 The gap matrix: 0 flagged cells, and why [MEASURED]

Source: `gap_matrix.json` (`summary`, `cells`, `flag_rule`). There are 234 cells in two grids:

- 18 categories × 6 populations (108 cells);
- 18 categories × 7 design groups (126 cells).

**Flag rule** (from `flag_rule`, gap_matrix_spec v1.0.0):

- A cell is marked when it has 2 or fewer records while at least 5 are expected, or 0 records while at least 3 are expected.
- The row must be reliable and have at least 20 records.
- Hatched cells, sparse rows, and the unspecified and unclassified columns are never marked.

| Cell status | Cells |
|---|---|
| Excluded column | 36 |
| Sparse row (knowledge_retention) | 11 |
| Hatched (low-confidence share 0.5 or more) | 163 |
| Plain (no signal) | 24 |
| **Meeting the count rule** | **4** (all hatched, low-confidence share 1.0) |
| **Flagged** | **0** |

Four cells meet the count rule but are hatched. Verification status is `not_checked` for all 234 cells.

| Category | Other axis | n | Expected |
|---|---|---|---|
| creativity | special needs and disability | 2 | 8.0 |
| accessibility | experimental design | 1 | 5.4 |
| privacy | experimental design | 2 | 19.5 |
| algorithmic_bias | experimental design | 1 | 9.5 |

**Why 0 cells are flagged.**

- Only 4 of 18 rows pass the reliability rule: accessibility, educational_equity, institutional_governance and motivation.
- "0 flagged" is therefore a property of this corpus, its classifiers and these heuristic thresholds. It is not evidence that the corpus has no thin areas.
- Three of the four count-rule cells are experimental-design cells in ethics-type categories, where few experiments is expected (§3.1).

### 5.3 What authors say future research should do [MEASURED]

Source: `future_work.json`.

- **Volume:** 305 sentences classified as future work, from 294 records. Only sentences inside the displayed abstract excerpt are covered.
- **Reliability:** the future-work role has benchmark F1 0.5333 on just 8 examples.
- **By category** (a sentence counts in each category of its record): personalized_learning 78, institutional_governance 46, learning_achievement 45, automated_assessment 42, critical_thinking 42, motivation 40, educational_equity 35, academic_integrity 34, long_term_consequences 34, privacy 32. Another 74 sentences come from unclassified records.
- **Populations or designs the authors name** (in 90 of the 305 sentences): teachers 38, **longitudinal 36**, higher education 13, K-12 5, qualitative or mixed 5, experimental 3, adult or professional 3, special needs 1.
- **Most frequent content words** (number of sentences containing each word; fixed stoplist, ties broken alphabetically): "diverse" 26, "ethical" 24, "long-term" 22, "contexts" 21, "empirical" 18, "longitudinal" 15.
- **Most frequent word pairs:** "educational contexts" 13, "learning outcomes" 10, "diverse educational" 9, "long-term impacts" 9, "long-term effects" 6, "ethical considerations" 5, "professional development" 5, "sample size" 5, "teacher training" 5.

[RECOMMENDATION, Scholar's reading] The recurring themes are:

- longer-term and longitudinal study;
- more diverse educational contexts;
- more empirical work;
- ethical considerations;
- teacher training or professional development.

These are what authors call for. They are not evidence that such research does not exist.

### 5.4 Thin areas in this corpus (potential gaps requiring human verification)

1. **knowledge_retention (14 records) and teacher_workload (33):** too thin to profile. This may be an artefact of vocabulary or of the taxonomy.
2. **Experimental designs in privacy, algorithmic_bias, accessibility and institutional_governance:** 1–8 records each. Experiments may not be the right design for these questions.
3. **Populations:** special needs and disability (82 records), adult or vocational (69), and 1,497 records with no stated population.
4. **Longitudinal designs:** at most 10 longitudinal cues per category, while 36 future-work sentences name longitudinal study.
5. **long_term_consequences:** 290 records, but benchmark F1 0.0. Its content is unknown rather than thin.

None of these has been verified. Each needs a targeted OpenAlex or ERIC search and a check against the anchor syntheses.

---

## 6. Entity and topic landscape

### 6.1 AI systems and concepts (canonical entity ids only) [MEASURED]

Sources: `aggregates.json` `by_entity` (records that mention each canonical id); labels from `taxonomy.json` `entities`.

- The entity catalogue has no person label, so no person names are counted.
- Entity exact-match F1 is 0.587. AI_SYSTEM is the best-measured label (F1 0.8324). The recall of LEARNING_OUTCOME (0.2973), POPULATION (0.1804) and RESEARCH_METHOD (0.3231) is below one third.

| Label | Most frequent canonical ids (records) |
|---|---|
| AI_SYSTEM | artificial_intelligence 2,982; generative_ai 1,045; chatgpt 843; ai_in_education 321; ai_chatbot 242; machine_learning 194; intelligent_tutoring_system 179; large_language_model 173; deep_learning 106; natural_language_processing 92 |
| LEARNING_OUTCOME | engagement 560; critical_thinking 391; learning_outcomes 310; ai_literacy 309; academic_achievement 271; motivation 249; creativity 224; digital_literacy 203; problem_solving 143; self_efficacy 115 |
| RESEARCH_METHOD | survey 917; interview 432; mixed_methods 256; systematic_review 229; qualitative_research 219; thematic_analysis 193; case_study 153; literature_review 146; experimental_design 124; prisma 123 |
| POPULATION | higher_education 856; undergraduate_students 457; secondary_school 209; efl_learners 129; primary_school 110; preservice_teachers 102; graduate_students 74 |
| EDU_TECH | adaptive_learning 212; educational_technology 114 |
| DATASET | scopus 132; web_of_science 92 |

- `artificial_intelligence` appears in most records because it is a query term.
- Generative AI (1,045 records) and ChatGPT (843) dominate. Intelligent tutoring systems, the focus of the older verified syntheses, appear in 179 records.
- Scopus and Web of Science appear mainly because review records name their search databases.

### 6.2 NMF topics (exploratory, k = 10) [MEASURED; readings are RECOMMENDATION]

Source: `topics.json`: NMF on TF-IDF, k = 10 (chosen by stability), `random_state` 20261204, mean best-match Jaccard 0.8666 over 4 seeds.

- Topics are word clusters, not validated research themes. Each record is assigned to its highest-scoring topic.
- The last column is **[RECOMMENDATION]**, Scholar's reading of the top terms. It is not data.
- No topic consists of non-English function words in this build. In the earlier build, an Indonesian-word topic held 69 records.

| Topic | Records (dominant) | Top terms | Reading [RECOMMENDATION] |
|---|---|---|---|
| 0 | 464 | educational, process, system, technologies, application, new, technology, teaching | General AI-in-teaching and technology application |
| 1 | 209 | state, questionnaire, nigeria, mean, descriptive, university, level, population, instrument | Descriptive questionnaire studies; one country name is among the top terms |
| 2 | 452 | genai, generative, generative artificial, higher education, academic, genai tools, integrity, cognitive | GenAI in higher education and academic integrity |
| 3 | 324 | language, english, language learning, foreign language, language teaching, efl | Language learning and EFL |
| 4 | 490 | ethical, challenges, educational, personalized, integration, systems, privacy, adaptive | Ethics, privacy and personalised or adaptive systems |
| 5 | 431 | teachers, teacher, school, professional, training, literacy, pre-service, professional development | Teachers, teacher training and literacy |
| 6 | 235 | group, experimental, control, experimental group, control group, skills, effect, performance | Abstracts written in the vocabulary of group-comparison designs |
| 7 | 252 | review, systematic, literature, systematic review, articles, scopus, published | Literature and systematic reviews |
| 8 | 258 | perceived, acceptance, intention, factors, usefulness, perceived usefulness, model, attitudes | Technology-acceptance and perception models |
| 9 | 440 | chatgpt, writing, academic, academic writing, critical thinking, tool, tools, potential | ChatGPT, academic writing and critical thinking |

Topic 6 groups abstracts that *use* experimental-group vocabulary. It is not a validated set of experiments, and its 235 records should not be read as a count of trials.

### 6.3 Co-occurrence graph (not causation) [MEASURED]

Source: `graph.json`.

- **Structure:** 104 entity nodes and 1,119 edges, all of type `co_occurs_in_abstract`. Minimum support is 5 records, `causal` is `false`, and the caption reads "co-occurrence in abstracts, not causation".
- **Most frequent pairs** (records): higher_education–survey (285), chatgpt–survey (251), chatgpt–higher_education (226), survey–undergraduate_students (213).
- **AI system–outcome pairs:**

| Pair | Records | NPMI |
|---|---|---|
| chatgpt – critical_thinking | 158 | 0.171 |
| chatgpt – engagement | 146 | 0.03 |
| chatgpt – learning_outcomes | 86 | 0.042 |
| chatgpt – writing_performance | 44 | 0.16 |
| engagement – intelligent_tutoring_system | 46 | 0.113 |

**How to read an edge.**

- An edge means two ids are mentioned in the same abstract.
- It does not mean that one affects the other, that the abstract reports an effect, or in which direction.
- A low NPMI means the pair co-occurs barely more often than the two terms' frequencies would predict.

---

## 7. What this analysis cannot establish

### 7.1 Dataset coverage and sampling

- **Sample size and weighting:** the corpus is a seeded sample of about 10% of one OpenAlex query and about 9% of one ERIC query. Yearly fractions differ (§1.2).
- **Search scope:** one query string per source, English only, articles and reviews only, OpenAlex primary topic T14414. Work that uses other vocabulary is under-retrieved.
- **Known-item recall** has not been measured per category. One of 4 checked anchor syntheses is in the corpus.
- **Asymmetric screening:** the AI-relevance rules were applied only to ERIC. Applied read-only to OpenAlex, they would remove 5 of 2,862 records (0.17%). This is disclosed, not applied (§1.1).
- **Dedup errors:** 3 records are affected (net +1), deferred to the next snapshot (`docs/methodology.md` §15.2).
- **Abstracts only:** OpenAlex abstracts are reconstructed from inverted indexes. 6 retracted records were excluded; retraction status is as of the snapshot.

### 7.2 Language: the English check is a heuristic

- **Two rules.** Records are now excluded at build time when:
  - rule A: more than 50% of the abstract's alphabetic characters are non-Latin script (36 records);
  - rule B: an abstract of at least 20 Latin word tokens has fewer than 5% English function words (47 records).

  Source: `flow.json` stage descriptions; inclusion_criteria v1.1.
- **What it shows about the source data.** All 83 excluded records were OpenAlex records labelled `en`. The source language field can therefore be wrong.
- **What the check is not.** `flow.json` describes rule B as "Heuristic, not a language identifier". Its precision and recall have not been measured.
- **Possible errors in both directions:**
  - a short, mostly English abstract that contains many proper nouns could be excluded;
  - a mixed-language abstract with enough English function words could remain.
- **Effect on the map.** English-only inclusion removes non-English scholarship from the map by design. That is a coverage bias, not a finding about where research is done.
- **Effect on the benchmark.** The 2 benchmark records excluded by this check stay in the frozen benchmark with empty predictions. This lowers run 3 slightly (`reports/nlp-evaluation.md` §2.0).

### 7.3 Language-model and classifier errors (measured)

Source: `evaluation.json`, benchmark run 3, n = 80, AI-assisted reference labels, not human gold, human spot-check n = 0.

| Component | Result |
|---|---|
| Taxonomy | micro-F1 0.5603 (recall 0.4737); long_term_consequences F1 0.0 (n = 9); knowledge_retention recall 0.0 (n = 2) |
| Study design | accuracy 0.5625 (macro-F1 0.4307); conceptual recall 0.3333; position recall 0.25 |
| Sentence roles | accuracy 0.4428; finding recall 0.3114; recommendation recall 0.087 |
| Entities | exact F1 0.587; POPULATION recall 0.1804; LEARNING_OUTCOME recall 0.2973 |
| Hedges, negation | F1 0.6118 and 0.6471 |
| Not measured | causal-language cues and boosters (not yet evaluated); record direction and population facet (not scored) |

- Per-class figures with n of 6 or fewer cannot be interpreted.
- The scores measure agreement with AI-assisted labels, not correctness.
- spaCy's published OntoNotes accuracy does not apply to academic abstracts (CLAUDE.md §10).

### 7.4 Classification uncertainty

| Measure | Value |
|---|---|
| Records with no category | 28.2% |
| Category labels that are low-confidence | 55.4% |
| Records with no design | 17.8% |
| Records with no stated population | 42.1% |
| Records with no detected result sentence | 61.1% |
| Reliable gap-matrix rows | 4 of 18 |

Each of these rates is partly author behaviour and partly classifier recall. This analysis cannot separate the two.

### 7.5 Publication bias and promotional abstracts

- The corpus over-represents published, indexed, English-language, abstract-available work, and is therefore likely to over-represent favourable results.
- Without effect sizes and standard errors, funnel-plot methods cannot be used, so the size of this bias is unknown.
- Abstracts can state conclusions more favourably than their results.
- Selective outcome reporting cannot be detected without protocols or full texts.

### 7.6 Research mapping, not a systematic review

EDUINTEL had none of the following:

- a registered protocol;
- dual human screening;
- full-text assessment;
- risk-of-bias appraisal (RoB 2, ROBINS-I);
- a certainty rating (GRADE);
- effect-size synthesis.

It borrows the PRISMA 2020 flow-diagram layout for transparency and is not PRISMA-compliant (Page et al. 2021). It is closer in purpose to a scoping-style map (Arksey & O'Malley 2005; PRISMA-ScR). It is not a scoping review either, because screening and charting were automated. Readers asking "does it work?" should read the established syntheses listed under Sources.

---

## Appendix A. Reproduction

**Command:** `.venv/bin/python scripts/analysis/research_analysis.py` (Python 3.13), run from the repository root.

- Run twice on 2026-12-04; the two outputs (381 lines each) are byte-identical.
- The script is read-only and opens only these files and fields:

| Section | Files and fields |
|---|---|
| §1 | `flow.json` (`identification`, `screening.stages`, `included`, `honesty_statement`); `build_info.json` (`counts`, `versions`, `spec_versions`, `built_at`); `data/metadata/manifest.json` (`seeds`, `window`); `records_index.json` (anchor ids). Not computed by the script: sampling fractions (`reports/dataset-report.md` §3 table), the OpenAlex AI-relevance audit (`reports/integration-log.md`) and the dedup errors (`docs/methodology.md` §15.2). |
| §1.3, §7.3 | `evaluation.json` (`components[].overall`, `per_label`, `ci95`, `status`, `label_provenance`) |
| §2 | `aggregates.json` (`by_category`, `n_unclassified_category`, `category_by_population`); `records_index.json` (`categories`, `populations`); `evidence_profile.json` (`label_confidence`); `trends.json` (`year_totals`, `series`) |
| §3 | `aggregates.json` (`by_design`); `taxonomy.json` (`design_groups`); `records_index.json` (`design`, `design_confidence`); `site/data/records/shard-*.json` (`sample_size`) with `nlp.classification.claims.n_band`; `evidence_profile.json` (`by_design_group`, `reporting_cues`, `limitation_stated`) |
| §4 | `aggregates.json` (`by_direction`); `evidence_profile.json` (`by_direction`); `records_index.json` (`directions` × `design`) |
| §5 | `conflicts.json`; `gap_matrix.json`; `future_work.json` (`text` used only for word counts) |
| §6 | `aggregates.json` (`by_entity`); `taxonomy.json` (`entities`); `topics.json`; `graph.json` |

**Changes to the script in this revision:**

- The future-work term and bigram rankings now break ties alphabetically. A repeat run had reordered ties at rank 30 because of set ordering.
- Per-label entity scores are printed.
- Per-category population-not-stated and experimental shares are printed.
- The anchor-id check is printed.
- The build-time screening stages are printed.
- No field names changed between builds.

---

## Sources

**Data files.** EDUINTEL build 2026-12-04T08:08:44Z, snapshot 2026-12-04:

- `site/data/`: `aggregates.json`, `trends.json`, `evidence_profile.json`, `conflicts.json`, `gap_matrix.json`, `future_work.json`, `topics.json`, `graph.json`, `taxonomy.json`, `flow.json`, `build_info.json`, `evaluation.json`, `records_index.json`, `retracted.json`, `records/shard-*.json`;
- `data/metadata/manifest.json`.

**Reports and docs:**

- `reports/nlp-evaluation.md` (run 3, §2.0);
- `reports/validity-audit.md` (Phase 10 section);
- `reports/dataset-report.md` (§3, §4A);
- `reports/integration-log.md` (Atlas audit for Method finding 8);
- `docs/methodology.md` §15;
- `docs/research-taxonomy.md`, `docs/evidence-framework.md`, `docs/adr/0003-corpus-scope-and-screening.md`;
- CLAUDE.md §§1, 7, 9, 10.

**Knowledge notes:** `knowledge/academic-research/abstract-interpretation.md`, `prior-ai-in-education-reviews.md`, `source-evaluation.md` (Verified 2026-12-03).

**Methodological references.** Each DOI was resolved through `https://api.openalex.org/works/doi:<DOI>` on 2026-12-04, confirming the title, the year and `is_retracted: false`.

- Page MJ, et al. (2021). The PRISMA 2020 statement. *BMJ*. https://doi.org/10.1136/bmj.n71 (W3118615836). Verified: 2026-12-04
- Tricco AC, et al. (2018). PRISMA-ScR. *Annals of Internal Medicine*. https://doi.org/10.7326/M18-0850 (W2891378911). Verified: 2026-12-04
- Rethlefsen ML, et al. (2021). PRISMA-S. *Systematic Reviews*. https://doi.org/10.1186/s13643-020-01542-z (W3123497531). Verified: 2026-12-04
- Arksey H, O'Malley L (2005). Scoping studies: towards a methodological framework. https://doi.org/10.1080/1364557032000119616 (W2075950485). Verified: 2026-12-04
- Cheung ACK, Slavin RE (2016). How Methodological Features Affect Effect Sizes in Education. https://doi.org/10.3102/0013189X16656615 (W2470242385). Verified: 2026-12-04
- Boutron I, et al. (2010). *JAMA*. https://doi.org/10.1001/jama.2010.651 (W2022419394). Verified: 2026-12-04
- Ma W, Adesope OO, Nesbit JC, Liu Q (2014). https://doi.org/10.1037/a0037123 (W2117655204). Verified: 2026-12-04
- Kulik JA, Fletcher JD (2016). https://doi.org/10.3102/0034654315581420 (W1985824294). Verified: 2026-12-04
- VanLehn K (2011). https://doi.org/10.1080/00461520.2011.611369 (W2051339053). Verified: 2026-12-04
- Zawacki-Richter O, Marín VI, Bond M, Gouverneur F (2019). https://doi.org/10.1186/s41239-019-0171-0 (W2981863007). Verified: 2026-12-04

**Figures quoted from knowledge notes.** The effect sizes from Ma et al. and Kulik & Fletcher, the Boutron spin rate and the Cheung & Slavin finding come from `knowledge/academic-research/prior-ai-in-education-reviews.md` and `docs/evidence-framework.md` (abstracts checked 2026-12-03). The Cochrane Handbook ch. 13 is cited via `docs/evidence-framework.md` §2.9. None of these was re-read on 2026-12-04.

## Verified facts vs. recommendations

| Statement | Status |
|---|---|
| All corpus counts, shares, cell counts and benchmark scores in §1–§6 | [MEASURED] from the named `site/data` files on 2026-12-04, n as stated |
| Sampling fractions by year | [MEASURED] computed from `reports/dataset-report.md` §3 |
| OpenAlex AI-relevance audit (5 of 2,862) and dedup errors (3 records, net +1) | Cited from `reports/integration-log.md` and `docs/methodology.md` §15.2; not re-measured by Scholar |
| Methodological reference DOIs | [VERIFIED] via the OpenAlex API, 2026-12-04 |
| Topic readings (§6.2) and future-work themes (§5.3) | [RECOMMENDATION] Scholar's reading of term lists |
| Language rules in "Wording" and §4.1 | [RECOMMENDATION] project rules (CLAUDE.md §9–§10), applied here |
| Precision and recall of the English check | Not measured |
| Null results may be under-detected more than favourable ones | [UNVERIFIED] direction is not scored per class |
| Thin areas in §5.4 | Potential gaps in this corpus, requiring human verification; none verified |
