# EDUINTEL methodology

**Owner:** Method (`methodology-expert`) · **Reviewer:** Ethics (`research-ethics`) · **Version:** methodology v1.0, 2026-12-04
**Specs it describes:** `data/metadata/inclusion_criteria.json` (inclusion_criteria v1.0), `data/metadata/design_rules.json` (design_rules v1.0), `data/metadata/flow_labels.json` (flow_labels v1.0)
**Binding decisions:** [ADR-0003](adr/0003-corpus-scope-and-screening.md) (scope, sampling, retractions, deduplication), [ADR-0004](adr/0004-ownership-and-benchmark-integrity.md) (ownership, benchmark integrity)

This document is the source text for the app's Methodology page and for the methods part of `reports/research-analysis.md`. Section 1 answers the question this document addresses. Sections 2 to 10 are written to be shown to readers. Sections 11 to 13 are for the project team. Counts are never typed into this page. The app reads them from `site/data/flow.json` and `site/data/evaluation.json`.

---

## 1. Question this document answers

How does EDUINTEL select records and label study designs, and what can and can't a reader conclude from the result? The short answer: EDUINTEL is an automated, abstract-level **research map**. It describes what a seeded sample of the indexed AI-in-education literature studies, how the authors say they studied it, and what they report. It does not judge whether any intervention works.

## 2. What EDUINTEL is, and what it is not

**Display this statement verbatim, directly next to every rendering of the flow diagram and on the Methodology page.** Do not put it in a tooltip or a collapsed section, and do not shorten it. It is identical to `mandatory_caption.text` in `data/metadata/flow_labels.json` and to `honesty_statement` in `data/metadata/flow_counts.json`.

> This diagram follows the layout of the PRISMA 2020 flow diagram so that readers can see how records were selected. EDUINTEL is not a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out.

**Short self-description** (for the About page and the report abstract):

> EDUINTEL is an automated, abstract-level research map of the AI-in-education literature, informed by scoping-review methods (PRISMA-ScR) but not itself a scoping review, systematic review or meta-analysis.

Why this matters. A systematic review pre-registers a protocol, searches comprehensively, has two people screen independently, reads full texts, appraises risk of bias and grades the certainty of evidence (Cochrane Handbook ch. 4, 8, 14). EDUINTEL does none of the human or full-text steps. Its closest relative is a scoping review, which maps "the extent, range and nature" of research and identifies gaps without usually appraising quality (Tricco et al. 2018; Munn et al. 2018). But EDUINTEL replaces the human charting and dual selection of a scoping review with rules, so it does not claim to be one either.

**Words EDUINTEL uses and avoids**

| Use | Never use (about EDUINTEL) |
|---|---|
| research map; records; included in the research map | systematic review; PRISMA-compliant; "partially compliant"; included studies; included in the review |
| screened by automated rules | screened by reviewers |
| N records mention X | research shows X; studies prove X |
| design and reporting cues detected in the abstract | study quality; strong evidence; high certainty |
| reported finding (authors' words) | finding (for an interpretation); EDUINTEL found |
| potential gap in this corpus, requiring human verification | research gap discovered; no one has studied |

## 3. Sources and search

* **OpenAlex** (primary; metadata CC0) and **ERIC** (supplement). The exact query strings, query ids (`oa-core-v1`, `eric-v1`), seeds and per-year allocations are in `data/metadata/queries.json` and `data/metadata/manifest.json`, and the Methodology page reproduces them verbatim.
* **Window:** publication years 2015–2026 inclusive. 2026 is a partial year and is marked as such in every trend (ADR-0003).
* **Sampling:** a seeded random sample per publication year from each source (about 3,000 OpenAlex and 1,000 ERIC records, as targeted by ADR-0003). There is no citation floor, because a floor would bias the corpus toward older, highly cited work. **The corpus is a sample of the indexed literature, not a census.** The flow diagram shows the totals each API reported at retrieval time beside the sampled counts, because live totals drift.
* **Retractions:** OpenAlex is queried with `include_pulled=true`. Otherwise retracted works are hidden and cannot be counted (ADR-0003).

## 4. Selection flow (PRISMA-style layout)

The flow is computed at build time from each record's `status` and `exclusion_reason` fields. It is never edited by hand. Each record is counted once, under the **first** rule it fails. Box labels come from `data/metadata/flow_labels.json`, and the counts come from `data/metadata/flow_counts.json` (published as `site/data/flow.json`).

| Band | Box (display label) | Key in `flow_labels.json` |
|---|---|---|
| Identification | Records identified from OpenAlex (with query id, snapshot date, API-reported total) | `identified_openalex` |
| Identification | Records identified from ERIC (with query id, snapshot date, API-reported total) | `identified_eric` |
| Identification | Duplicates removed (same DOI; same or near-identical title and year) | `duplicates_removed` |
| Identification | Retracted records removed (listed in the Retracted Records panel) | `retracted_removed` |
| Identification | Records without an abstract removed | `no_abstract_removed` |
| Screening (automated, rule-based) | Records screened (automated, rule-based; titles and abstracts) | `screened` |
| Screening | Records excluded, by first failing rule (I1–I6 below) | `excluded_by_reason.*` |
| Included in the research map | Records included in the research map, of which classified to ≥ 1 dimension, and of which design classified with medium or high confidence | `included` |

**Rendering rules.** The diagram is a static SVG with an HTML table that shows the same numbers. Screening uses neutral colours with no red or green. Do not use the PRISMA logo or official template styling in a way that implies endorsement. A screening rule that was not applied is not shown as a zero row. Five arithmetic checks must pass before publishing; they are listed in `flow_labels.json`, `arithmetic_checks`.

## 5. Screening criteria

Applied automatically, in this order. Full rules, thresholds, regexes and test fixtures are in `data/metadata/inclusion_criteria.json`.

| # | Include if | Stage | Automated | Note |
|---|---|---|---|---|
| I8 | Not a duplicate: same normalised DOI → merge; else title similarity ≥ 0.95 and year gap ≤ 1 → merge; 0.90–0.95 → manual review; two different DOIs never merged | before screening | yes | Thresholds are untested defaults until checked on ≥ 100 labelled pairs (ADR-0003) |
| I7 | Not retracted (`is_retracted = true` in OpenAlex) | before screening | yes | Counted and listed by title and DOI; ERIC has no retraction field |
| I1 (part) | Has an abstract | before screening | yes | Records with no abstract cannot be analysed |
| I1 | Abstract has ≥ 50 words | screening | yes | Biases against venues with short or no abstracts |
| I2 | Published 2015–2026 | screening | yes | 2026 partial |
| I3 | English | screening | yes | **Known bias**, logged as an exclusion reason |
| I4 | Document type article or review | screening | yes | Excludes conference papers and grey literature |
| I5 | About education (OpenAlex topic T14414, ERIC membership, or an education term) **and** an AI term in the title or abstract | screening | yes | Keyword-only or descriptor-only matches fail |
| I6 | AI is central: an AI term in the title, or ≥ 2 AI-term mentions in the abstract | screening | yes | τ = 2 is an untuned default; borderline records are flagged for a human audit |

**Not criteria.** Outcomes, comparators, study design, direction of findings, citation counts, country and education level are not used to include or exclude records. They are recorded as facets. Excluding by outcome reporting would create selective-reporting bias (Cochrane Handbook ch. 3 and ch. 4, MECIR C40).

**Audit.** A random sample of I5/I6 exclusions and borderline inclusions is read by a person, and the false-exclusion rate is published here. Until that audit is done, I5 and I6 are described as unaudited rules.

## 6. Study-design taxonomy

The design label describes **what the authors say they did**. It is a descriptive facet, **not a quality ranking**. The usual effectiveness hierarchy (meta-analysis above RCT above observational) applies only to causal questions about whether an intervention works. For questions about experience, implementation or ethics, qualitative and conceptual work is appropriate evidence. Definitions follow design features rather than design labels (Cochrane MECIR C9), and group designs follow the What Works Clearinghouse definitions (WWC Handbook v5.0).

| Label | Display | Definition (short) | Experimental | Group |
|---|---|---|---|---|
| `randomized_controlled_trial` | Randomised controlled trial (RCT) | Researchers assign participants or clusters to conditions by a random process before the intervention | yes | experimental |
| `quasi_experimental` | Quasi-experimental / non-randomised comparison | Intervention vs comparison (or pre/post) without random assignment: intact classes, matching, RDD, difference-in-differences. One-group pre/post is capped at low confidence | yes | experimental |
| `observational` | Observational / correlational (incl. cohort) | Quantitative analysis of naturally occurring variation: correlation, prediction, cohort, log or administrative data | no | non-experimental |
| `survey` | Survey (questionnaire) | Self-reported questionnaire data from respondents, analysed quantitatively (incl. TAM/UTAUT) | no | non-experimental |
| `qualitative` | Qualitative | Interviews, focus groups, observation or documents analysed interpretively | no | qualitative |
| `mixed_methods` | Mixed methods | Quantitative and qualitative data collected and integrated by design | no | qualitative |
| `case_study` | Case study | In-depth study of one or a few bounded cases in context | no | non-experimental |
| `design_based_research` | Design-based / action research | Iterative design–implementation–redesign cycles in real settings, usually with practitioners | no | non-experimental |
| `system_evaluation` | System development / technical evaluation | A system or model evaluated on technical performance (accuracy, F1, agreement with raters, usability). **Not evidence of learning effects** | no | technical |
| `literature_review` | Literature review (narrative) | Review without a reported systematic search and selection protocol | no | review |
| `systematic_review` | Systematic review | Reports a systematic search, eligibility criteria and selection | no | review |
| `scoping_review` | Scoping / mapping / bibliometric review | Maps a literature or analyses publication and citation patterns | no | review |
| `meta_analysis` | Meta-analysis | Statistically pools effect sizes across studies | no | review |
| `conceptual_theoretical` | Conceptual / theoretical | Develops concepts, theory or frameworks by argument, without new data | no | non-empirical |
| `position_editorial` | Position paper / commentary / editorial | Argues a position or comments on developments, without new data | no | non-empirical |
| `unclassified` | Design not classified | The classifier abstained: no design cue survived, or incompatible cues were equally strong | — | unclassified |

Every label in `design_rules.json` has explicit cues, indirect cues (grouped), counter-cues, a list of known confusions and a constructed ambiguous example. Examples of counter-cues:

* "a random sample of 300 students" and "randomly selected schools" describe **sampling**, not random assignment, so they are not RCT cues;
* "future randomized trials are needed" and "unlike previous RCTs" refer to other or hypothetical work, so they don't count;
* "based on a review of the literature, we developed a questionnaire" describes an empirical survey, not a literature review;
* "a theoretical framework guided the survey" does not make a paper conceptual;
* "qualitative feedback" inside a quantitative study is not a qualitative design;
* "experimental results show our model achieves 92% accuracy" is a technical evaluation, not an experiment with learners.

**Multi-label, one display label.** All surviving labels are stored with their cues. The displayed label (`design_primary`) is the label with the highest confidence. When labels tie on confidence, a fixed precedence decides: meta-analysis, systematic review, scoping review, literature review, RCT, quasi-experimental, mixed methods, survey, observational, qualitative, case study, design-based research, system evaluation, conceptual, position. Reviews come first because review abstracts mention the designs of the studies they include. Precedence is a display rule, not a judgement of value.

## 7. How confidence and abstention work

The classifier matches phrase and regex cues sentence by sentence. Sentence boundaries come from spaCy (ADR-0002), and the title is matched separately. It cancels a cue when:

1. a **counter-cue** for that label overlaps the cue or occurs in the same sentence (as defined per counter-cue);
2. the cue is **negated**, for example by "no", "not", "without", "rather than" or "random assignment was not possible";
3. the cue is in a **future or normative** clause ("future research should…", "… are needed") or describes **previous work** ("previous studies", "unlike…", "(Author et al., 2020)");
4. the cue sits in a **list of designs** ("such as surveys and case studies") or in a sentence describing **the studies included in a review** ("of the 40 included studies, 12 were RCTs");
5. the cue is in a **question** ("Do we need more RCTs?").

| Confidence | Rule | How it is shown |
|---|---|---|
| high | An explicit design statement in a method-like sentence: the title, a sentence under a Methods heading, or a sentence like "this study used…", "we conducted…", "a … design was employed", or one stating the number of participants | filled badge |
| medium | An explicit design term elsewhere, **or** indirect cues from at least two different groups (for example "control group" plus "pre-test/post-test") | filled badge |
| low | Indirect cues from only one group. A single keyword such as "experiment", "survey", "framework" or "accuracy" never gives more than low | outline badge |
| unclassified | **Abstain.** No cue survived (`abstained_no_cues`), or two incompatible designs are equally supported (`abstained_conflict`, for example "quasi-experimental" and "randomly assigned" in the same abstract) | shown with its reason, never hidden |

The classifier never guesses a design from topic words ("ChatGPT", "perceptions"). It never uses OpenAlex `study_designs` or ERIC `publicationtype` as EDUINTEL's label; those source tags are stored separately. For each record, the app stores the sentence that contains the deciding cue (as character offsets) and lists every cue, including cancelled cues with the reason they were cancelled, so that the "Why this label?" explainer can show the evidence.

**Accuracy.** The design labels are evaluated by Validation (`nlp-evaluator`) on a held-out benchmark that was frozen before the rules were tuned (ADR-0004). Per-class precision, recall, F1, the confusion matrix and the agreement between two independent annotation passes are published from `site/data/evaluation.json`. Rare classes (RCT, design-based research, meta-analysis) are flagged when n < 10. If any labels were produced with AI assistance, they are disclosed as **"AI-assisted reference labels, not human gold"**. Until that evaluation exists, the app shows **"Accuracy not yet evaluated"**.

## 8. Why there is no single evidence score

EDUINTEL shows **no** quality score, star rating, traffic light, "strength of evidence" badge or "works: yes/no". EDUINTEL's specs deliberately define no `quality_score`, `risk_of_bias`, `certainty`, `effect_size`, `evidence_score` or `works` field (`design_rules.json`, `output_contract.prohibited_fields`). The reasons:

1. **The information is not in abstracts.** Risk-of-bias tools for randomised trials (RoB 2, five domains) and non-randomised studies (ROBINS-I, seven domains) rely on allocation concealment, attrition, blinding of assessors and selective reporting. These are found in full texts, if anywhere. They are judgements made by trained reviewers, not features of the text.
2. **Certainty belongs to a body of evidence for one outcome, not to a paper.** GRADE rates certainty per outcome, starting from the design and then downgrading for risk of bias, inconsistency, indirectness, imprecision and publication bias. Every step needs outcome-level data that EDUINTEL does not have (Cochrane Handbook ch. 14).
3. **Design is not quality.** A well-run qualitative study answers an experience question better than a poorly run RCT. A design hierarchy only orders designs for causal questions.
4. **Pooling needs effect sizes.** A meta-analysis needs an effect size and its variance for each study, and comparable interventions, comparisons and outcomes. Counting positive-sounding abstracts ("vote counting") ignores effect size and precision and is not a valid synthesis.
5. **Abstracts are a filtered, promotional sample.** In education, effect sizes are about twice as large in published, small and experimenter-measured studies (Cheung & Slavin 2016). The corpus contains only published, indexed, English records with abstracts, and EDUINTEL cannot test for publication bias.
6. **Tone is not effect.** VADER scores word valence. It is an exploratory, sentence-level measure of evaluative tone and is never aggregated into effectiveness.

What EDUINTEL shows instead: **evidence profiles** of descriptive counts (by design including unclassified, by sample-size band including "not stated", by paradigm, and by the direction of reported findings including "not stated"), each captioned *"Descriptive counts from abstracts. Not a quality or certainty rating."* It also shows design and reporting cues detected in the abstract, findings reported in both directions side by side, and links to established syntheses to read first.

## 9. Known failure modes

| Failure mode | Effect | Mitigation in the rules |
|---|---|---|
| "random sample", "randomly selected" read as an RCT | False RCT labels | Counter-cue RCT_X_RANDOM_SAMPLE cancels RCT cues in the sentence, unless "randomly assigned" is also stated |
| "experiment" used for non-randomised comparisons | Over-reading as RCT | "experiment" is only a quasi-experimental indirect cue (low on its own) |
| Review abstracts mention RCTs, surveys and so on | A review labelled as a primary design | review_context and enumeration scope rules; review precedence |
| "We review the literature" inside an empirical paper | False literature_review | Grounding counter-cue and demotion rule |
| "Framework" in empirical papers | False conceptual label | Counter-cues; conceptual indirect cues count only when no empirical cue exists |
| Machine-learning papers report "accuracy", "experiments", "prediction" | Read as observational, experimental or as learning evidence | Technical counter-cues; system_evaluation label; prediction suppression |
| Scoping reviews citing PRISMA | Labelled systematic review | PRISMA is only an indirect cue; PRISMA-ScR counter-cue |
| Unstated designs (many abstracts never name a design) | High unclassified share | Reported as a result, not reduced by loosening rules |
| Structured abstracts (Methods: …) are easier to read than unstructured ones | Confidence differs by journal and field (a measurement bias) | Reported; the methods-heading rule is stated |
| OpenAlex abstracts are rebuilt from inverted indexes and may lose punctuation | Sentence splits and negation windows can be wrong | Error analysis on the dev split; offsets per ADR-0002 |
| Negation or scope beyond the window ("it was not, as planned, a randomized trial") | Missed cancellation | Build-time spaCy `neg` check in addition to token windows; in-browser JS matcher uses windows only (labelled) |
| Sample sizes: years, ages and grades read as N; totals vs subgroups | Wrong N band | Guards (years, %, grade/age), unit required, `n_multiple_values` flag, never summed |
| English-only, article/review-only, abstract ≥ 50 words, seeded sample | Coverage bias; empty cells may be artefacts | Stated in the flow and on every gap view ("potential gap in this corpus, requiring human verification") |

## 10. PRISMA 2020 items: what EDUINTEL can and cannot report

Reported item by item rather than as "partial compliance" (item numbers from Page et al. 2021, Table 1).

| PRISMA 2020 item | EDUINTEL status |
|---|---|
| 1 Title identifies a systematic review | **Not applicable.** EDUINTEL is not a systematic review and its title says "research map" |
| 2 Structured abstract (PRISMA-A) | Not applicable |
| 3 Rationale · 4 Objectives | Reported (this page; `docs/project-overview.md`) |
| 5 Eligibility criteria | Reported, adapted: automated criteria I1–I8 (section 5) |
| 6 Information sources (with dates) · 7 Search strategy | Reported: query ids, strings, snapshot date, API-reported totals |
| 8 Selection process | Reported, adapted: **automated, rule-based, single pass, no human screeners**; human audit sample of I5/I6 |
| 9 Data collection process | Adapted: automated NLP extraction from abstracts; validated only on the held-out benchmark |
| 10 Data items | Reported: fields listed in the schemas and on this page |
| 11 Risk of bias in studies · 18 its results | **Not done** (section 8) |
| 12 Effect measures · 13 Synthesis methods · 19–20 results of syntheses | **Not done.** Descriptive counts only; no effect sizes |
| 14 Reporting-bias assessment · 21 its results | **Not done.** The corpus is a filtered sample and publication bias cannot be tested |
| 15 Certainty assessment · 22 its results | **Not done.** No certainty labels |
| 16 Study selection (flow diagram) | Reported, adapted: PRISMA-style flow of **records** with the mandatory statement |
| 17 Characteristics | Reported, adapted: descriptive facets (design, population, dimension, year) |
| 23 Discussion and limitations | Reported (sections 8–9; `reports/research-analysis.md`) |
| 24 Registration and protocol | **Not done.** No protocol was registered; criteria are fixed in versioned spec files |
| 25 Support · 26 Competing interests | Reported in the project README and final report |
| 27 Availability of data, code, materials | Reported: code and spec files in the repository; no bulk abstract export (licensing) |

---

## 11. Limitations of this methodology (team-facing)

* **Untested thresholds.** I6 τ = 2, the dedup thresholds and every design cue are defaults until they are audited (I5/I6 sample, ≥ 100 dedup pairs) and evaluated (benchmark). [RECOMMENDATION] Treat any accuracy statement made before `evaluation.json` exists as a design goal.
* **I5 (AI term) and I6 are not yet applied to ERIC records** by `pipeline/acquisition/screen.py` as observed on 2026-12-04 (see `implementation_status_observed` in `inclusion_criteria.json`). Until they are, the flow must not show rows for them, and the methodology page must say that ERIC records were not checked for AI centrality.
* **Design labels from abstracts are uncertain even for experts**, because many abstracts do not state a design (`docs/evaluation-and-benchmarks.md`). The unclassified share is a result to report.
* **Grouping choices are value judgements:** action research is grouped with design-based research, and bibliometric analyses with scoping and mapping reviews. Mixed methods sits in the "qualitative" design group for the gap matrix, following the `research-gap-analysis` skill.
* **The JS matcher in the browser** applies the same regexes but has no dependency parse, so negation detection is window-only. It is labelled "rule matching, not the spaCy model".

## 12. Sources

Knowledge notes and docs used (verification dates are those recorded in the notes):

* `knowledge/methodology-expert/prisma-2020-reporting.md`, `study-designs-and-textual-cues.md`, `inclusion-exclusion-criteria-pico.md`, `scoping-reviews-prisma-scr.md`, `systematic-review-procedures-cochrane.md` (all verified 2026-12-03); `knowledge/evidence-expert/research-limitations.md`
* `docs/research-methodology.md` §2.1–2.11; `docs/evaluation-and-benchmarks.md`; ADR-0001 to ADR-0004

Primary sources:

* Page MJ, McKenzie JE, Bossuyt PM, et al. (2021). The PRISMA 2020 statement. *BMJ* 372:n71. https://doi.org/10.1136/bmj.n71. Verified: 2026-12-03
* PRISMA 2020 flow diagram page: https://www.prisma-statement.org/prisma-2020-flow-diagram. Verified: 2026-12-03
* Tricco AC, et al. (2018). PRISMA-ScR. *Annals of Internal Medicine* 169(7):467–473. https://doi.org/10.7326/M18-0850. Verified: 2026-12-03
* Munn Z, et al. (2018). Systematic review or scoping review? *BMC Medical Research Methodology* 18:143. https://doi.org/10.1186/s12874-018-0611-x. Verified: 2026-12-03
* Arksey H, O'Malley L (2005). Scoping studies. *Int J Social Research Methodology* 8(1):19–32. https://doi.org/10.1080/1364557032000119616. Verified: 2026-12-03
* Cochrane Handbook v6.5: ch. 3 (eligibility, MECIR C9), ch. 4 (searching and selection, MECIR C40), ch. 14 (GRADE). https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-03 (and -04, -14). Verified: 2026-12-03
* What Works Clearinghouse (2022). *Procedures and Standards Handbook, Version 5.0*. https://ies.ed.gov/ncee/WWC/Docs/referenceresources/Final_WWC-HandbookVer5_0-0-508.pdf. Verified: 2026-12-03 (first 80 of 234 pages read)
* Sterne JAC, et al. (2019). RoB 2. *BMJ* 366:l4898. https://doi.org/10.1136/bmj.l4898 · Sterne JAC, et al. (2016). ROBINS-I. *BMJ* 355:i4919. https://doi.org/10.1136/bmj.i4919. Verified: 2026-12-03
* Cheung ACK, Slavin RE (2016). How methodological features affect effect sizes in education. *Educational Researcher*. https://doi.org/10.3102/0013189X16656615. Verified: 2026-12-03
* Kasneci E, et al. (2023). ChatGPT for good? *Learning and Individual Differences* 103:102274. https://doi.org/10.1016/j.lindif.2023.102274 (self-described position paper). Verified: 2026-12-03
* Wang J, Fan W (2025). *Humanities and Social Sciences Communications*. https://doi.org/10.1057/s41599-025-04787-y (**retracted**; cautionary example only). Verified: 2026-12-03

## 13. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| PRISMA 2020 is a reporting guideline for systematic reviews with 27 items and flow-diagram templates | [VERIFIED] | Page et al. 2021; prisma-statement.org |
| Scoping reviews map literature and usually do not appraise quality; PRISMA-ScR has 20 + 2 items | [VERIFIED] | Tricco et al. 2018; Munn et al. 2018 |
| RoB 2 has five domains; ROBINS-I covers non-randomised studies; GRADE rates certainty per outcome | [VERIFIED] | Sterne 2019, 2016; Cochrane ch. 14 |
| WWC defines an RCT by random assignment before the intervention, and a QED by non-random assignment | [VERIFIED] | WWC Handbook v5.0 |
| Education effect sizes are about twice as large in published, small, experimenter-measured studies | [VERIFIED] (as reported by the authors) | Cheung & Slavin 2016 |
| Window 2015–2026, English, article/review, retractions removed before screening, dedup thresholds | [DECISION] | ADR-0003 |
| Criteria order, I6 τ = 2, the cue lexicon, the confidence rules, the precedence and the abstention rules | [RECOMMENDATION] (untuned, unvalidated) | `inclusion_criteria.json`, `design_rules.json` |
| The 38 constructed test cases in `design_rules.json` pass on a reference prototype | [MEASURED] by Method, 2026-12-04: a scratchpad prototype run on constructed sentences only. This tests internal consistency, not accuracy | Handoff report |
| Precision and recall of the design classifier | Unknown until measured | `site/data/evaluation.json` (Validation) |
