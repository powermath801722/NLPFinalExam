# EDUINTEL — Research Methodology

**How a descriptive research map borrows from evidence-synthesis methods without pretending to be one**
Version 1 design document · sources verified 2026-12-03

---

## 1. Research question

What can EDUINTEL legitimately borrow from systematic-review and evidence-synthesis methodology (PRISMA 2020, explicit inclusion/exclusion rules, de-duplication, study-design classification, risk-of-bias and certainty frameworks), and where must it stop, given that it works only with **abstracts and metadata** (OpenAlex / ERIC, target about 2,500 records) processed by **rule-based NLP** (NLTK + spaCy) at build time?

Sub-questions:

1. How can the build pipeline report a **PRISMA-style flow of records** honestly, without claiming PRISMA compliance?
2. What search strategy and concrete inclusion/exclusion criteria fit the twelve EDUINTEL dimensions?
3. Which study designs can be recognised from abstract wording, with what cues and what failure modes?
4. Why can abstract-level NLP not do risk-of-bias assessment, certainty grading (GRADE) or meta-analysis, and what must the interface say instead?
5. Which prior, verifiable systematic reviews and meta-analyses should anchor the EDUINTEL taxonomy?

---

## 2. Detailed findings

### 2.1 Systematic literature review principles

A systematic review answers a pre-specified question with a documented, reproducible procedure. Its defining features are:

- a protocol written (and ideally registered) **before** searching;
- a comprehensive search across several sources, with the full search strings reported;
- explicit eligibility criteria applied by (usually) two independent screeners, with disagreements resolved;
- structured data extraction;
- a risk-of-bias appraisal of every included study;
- a synthesis (narrative, or statistical when the data allow) and a rating of how certain the body of evidence is.

A **scoping review** maps the extent, range and nature of the research on a topic and identifies gaps. It usually does not appraise study quality (Arksey & O'Malley, 2005; reporting guidance in PRISMA-ScR, Tricco et al., 2018). **EDUINTEL is closest to an automated, abstract-level scoping or mapping exercise.** It is not a systematic review and not a meta-analysis. Describing it as a "research map" or "evidence map (exploratory)" is accurate. Describing it as a "systematic review" is not.

### 2.2 PRISMA 2020 (verified)

- **Citation:** Page MJ, McKenzie JE, Bossuyt PM, et al. *The PRISMA 2020 statement: an updated guideline for reporting systematic reviews.* BMJ 2021;372:n71. doi:10.1136/bmj.n71 (Crossref and OpenAlex confirm the title, journal and 2021 date).
- **What it is:** a **reporting** guideline, not a method for conducting reviews. The abstract states that it presents "the PRISMA 2020 27-item checklist, an expanded checklist … the PRISMA 2020 abstract checklist, and the revised flow diagrams for original and updated reviews." (Checked against the OpenAlex abstract record, 2026-12-03.)
- **Scope:** prisma-statement.org says PRISMA 2020 "primarily provides guidance for the reporting of systematic reviews evaluating the effects of interventions". Extensions cover other review types, for example PRISMA-ScR for scoping reviews and PRISMA-S for reporting literature searches (Rethlefsen et al., 2021).
- **Flow diagram:** prisma-statement.org says the diagram "depicts the flow of information through the different phases of a systematic review". It "maps out the number of records identified, included and excluded, and the reasons for exclusions". Templates exist for new and updated reviews. Each comes in two forms: one for searches of databases and registers only, and one that also covers other sources. The PRISMA 2020 diagram has three phases: **Identification → Screening → Included**. Under Identification, records are counted per source and records removed before screening (duplicates, automation-tool exclusions, other) are listed. Screening counts records screened and excluded, reports sought and not retrieved, and reports assessed for eligibility with the reasons they were excluded.

#### PRISMA-style flow for EDUINTEL (honest adaptation)

The build pipeline can emit `data/flow.json` and render a diagram with the same shape:

```
IDENTIFICATION
  Records from OpenAlex (query set Q1..Qn, snapshot date D) ........ n_oa
  Records from ERIC API (query set E1..En, snapshot date D) ......... n_eric
  Records removed before screening:
     duplicates (DOI match) ......................................... d_doi
     duplicates (normalised title + year, fuzzy) .................... d_title
     missing abstract (cannot be analysed) .......................... d_noabs
     retracted (OpenAlex is_retracted = true) ....................... d_retr
SCREENING  (automated, rule-based — NOT human dual screening)
  Records screened ................................................... s
  Excluded, with reason counts:
     outside year window | non-English | not about education |
     AI term only in passing (relevance score < τ) | non-research
     document type (erratum, editorial without abstract, etc.)
INCLUDED IN THE RESEARCH MAP ......................................... k
  of which: classified to ≥1 dimension .............................. k1
            study design classified with confidence ≥ medium ........ k2
```

**Mandatory honesty statement** (shown next to the diagram):

> This diagram follows the *layout* of the PRISMA 2020 flow diagram so that readers can see how records were selected. EDUINTEL is **not** a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out.

Of the 27 PRISMA items, EDUINTEL can honestly report on a subset: rationale and objectives, eligibility criteria, information sources, search strategy, selection process (described as automated), data items, and the study-selection flow. It **cannot** satisfy the items on risk of bias in studies, effect measures, synthesis methods, reporting-bias assessment, certainty assessment or protocol registration. The documentation should say so item by item rather than claim "partial compliance".

### 2.3 Search strategy design

Good practice, reflected in PRISMA-S:

1. **Concept blocks** combined with Boolean AND, synonyms within a block combined with OR:
   - *AI block:* "artificial intelligence" OR "machine learning" OR "intelligent tutoring system*" OR "generative AI" OR ChatGPT OR "large language model*" OR chatbot OR "learning analytics" OR "automated essay scoring" OR "adaptive learning" …
   - *Education block:* education OR student* OR teacher* OR classroom OR school OR universit* OR "higher education" OR learner* …
   - Optional *dimension blocks* (one per EDUINTEL dimension, for example "academic integrity" OR plagiarism OR cheating) to make sure thinner topics are retrieved and the corpus is not dominated by "learning outcomes".
2. **Report the exact strings, the API endpoint, the filters and the date of each run.** The OpenAlex `search` and `filter` parameters and the ERIC API `search` query are stored verbatim in `data/search_log.json`.
3. **Fixed time window**, 2015 to the snapshot date (binding: ADR-0003), plus a separate "GenAI era" facet (≥ 2023) because the literature changed sharply after ChatGPT. Pre-2015 intelligent tutoring system (ITS) classics are cited as context and do not need to be in the corpus.
4. **Sampling ceiling.** Within each query, records are taken in a deterministic order (for example by `cited_by_count` descending, then by ID) and a per-dimension cap is applied. The cap is reported, because a cap limits completeness.
5. **Known-item check (sensitivity test).** Confirm that a list of known relevant papers (for example the reviews in §2.12) is retrieved. Report the recall on that list.

### 2.4 Proposed inclusion and exclusion criteria (concrete)

| # | Include if … | Exclude if … | Automatable? |
|---|---|---|---|
| I1 | Has a non-empty abstract of at least 50 words | No abstract, or abstract under 50 words | Yes |
| I2 | Publication year within [2015, snapshot year] (ADR-0003) | Outside the window | Yes |
| I3 | Language = English (OpenAlex `language`, checked against a stopword-ratio heuristic) | Non-English. This is a **known bias** and is logged as an exclusion reason. | Yes, with error |
| I4 | Type ∈ {article, review, book-chapter, proceedings/conference paper, report, preprint (flagged)} | Erratum, retraction notice, editorial without an abstract, paratext, dataset | Yes |
| I5 | At least one AI-block term **and** at least one education-block term in the title or abstract | AI or education only in keywords or references | Yes |
| I6 | Relevance: an AI term appears in the title, **or** at least 2 AI-term mentions in the abstract (scored) | AI mentioned only in passing ("…in the age of AI") | Yes, rule-based with a threshold τ; borderline cases are flagged |
| I7 | Not retracted | OpenAlex `is_retracted = true` (removed **before screening** and counted in the flow per ADR-0003; listed separately) | Yes |
| I8 | Not a duplicate (§2.5) | Duplicate of a record already kept | Yes |

Each excluded record keeps its **first failing criterion** as the exclusion reason. This is what populates the flow diagram.

**Why I7 matters (verified example):** *"The effect of ChatGPT on students' learning performance, learning perception, and higher-order thinking …"* (Wang & Fan, Humanities and Social Sciences Communications, 2025, doi:10.1057/s41599-025-04787-y). Crossref now lists this meta-analysis as **"RETRACTED ARTICLE"** and OpenAlex marks it `is_retracted: true`. OpenAlex still reported 806 citations on 2026-12-03. A citation-weighted map would therefore promote a retracted meta-analysis on exactly EDUINTEL's topic. Retraction status must be checked at build time.

### 2.5 Duplicate detection

Duplicates come from three places: the same paper in OpenAlex and ERIC, a preprint and its published version, and conference and journal versions of the same work.

1. **Exact DOI match** after normalisation (lowercase, strip `https://doi.org/`).
2. **Normalised title + year:** lowercase, strip punctuation and diacritics, collapse whitespace, then exact match.
3. **Fuzzy title match** (binding thresholds: ADR-0003): normalised-title similarity ≥ 0.95 **and** year difference ≤ 1 merges automatically; 0.90–0.95 goes to a manual-review list; two records with different DOIs are never merged. Matches are logged as "probable duplicate" pairs for spot-checking.
4. **Precedence rule:** keep the record with a DOI and an abstract. Prefer the published version over the preprint, and OpenAlex over ERIC. Record the merged source IDs (`sources: ["openalex:W…", "eric:EJ…"]`) so provenance is kept.

### 2.6 Risk of bias: tools, and why NLP cannot do it

- **RoB 2** (Sterne et al., BMJ 2019;366:l4898, doi:10.1136/bmj.l4898) is the Cochrane tool for **randomised** trials. Its official guidance document says the tool is "structured into five domains": bias arising from the randomisation process, bias due to deviations from intended interventions, bias due to missing outcome data, bias in measurement of the outcome, and bias in selection of the reported result.
- **ROBINS-I** (Sterne et al., BMJ 2016;355:i4919, doi:10.1136/bmj.i4919) is for **non-randomised studies of interventions**, with seven domains (including confounding, selection of participants, classification of interventions, deviations, missing data, outcome measurement and selection of the reported result).

**Why abstract-level NLP cannot assess risk of bias:**

1. **The information is not in the abstract.** Allocation concealment, attrition by arm, blinding of outcome assessors, pre-registration and analysis plans appear, if at all, in the full-text methods section and the supplements.
2. **The judgements are counterfactual and domain-specific.** RoB 2 asks whether deviations from the intended intervention *were likely to have affected the outcome*. This is a judgement, not a feature of the text.
3. **Abstracts are promotional summaries.** Authors select what they report, so the absence of a limitation sentence is not evidence of low bias.
4. **Even expert reviewers working from full texts need dual assessment and calibration.** A keyword rule cannot replace that.

**What EDUINTEL can do instead:** surface **design signals** ("randomly assigned", "control group", "pre-test/post-test", "self-reported") and **reporting signals** (sample size stated or not, limitations sentence present or absent). These are presented as *"design and reporting cues detected in the abstract"*, never as "quality" or "risk of bias".

### 2.7 Study-design taxonomy and linguistic cues

The traditional evidence hierarchy for effectiveness questions puts systematic reviews/meta-analyses of RCTs first, then RCTs, then quasi-experimental studies, then observational studies, then case reports and expert opinion. It applies **only to causal questions about whether an intervention works**. For questions about experience, meaning, implementation or ethics, qualitative and conceptual work is the appropriate evidence. EDUINTEL should therefore show design as a **descriptive facet, not a quality ranking**.

| Design label | Typical abstract cues (lemmas/phrases for spaCy `PhraseMatcher` or `Matcher`) | Common confusions |
|---|---|---|
| **RCT / randomised experiment** | "randomized controlled trial", "randomly assigned/allocated", "random assignment", "cluster-randomized", "RCT" | "random sample" (a **sampling** cue, not assignment); "randomly selected schools" plus a non-random comparison |
| **Quasi-experimental** | "quasi-experimental", "non-equivalent control group", "pretest–posttest", "experimental and control groups" without random, "intact classes", "difference-in-differences", "regression discontinuity", "propensity score" | Authors call it an "experiment" with no randomisation; one-group pre/post is weaker than quasi-experimental with a comparison group |
| **Observational / correlational** | "correlated with", "associated with", "predicted", "structural equation model(ing)", "regression analysis", "PLS-SEM", "learning analytics data", "log data", "cohort" | SEM papers use causal-sounding verbs ("influences", "affects") on cross-sectional survey data |
| **Survey (cross-sectional)** | "questionnaire", "survey of N teachers/students", "Likert", "self-reported", "TAM/UTAUT" (technology acceptance models) | Overlaps with correlational; most "perceptions of ChatGPT" studies |
| **Qualitative** | "semi-structured interviews", "focus groups", "thematic analysis", "grounded theory", "phenomenological", "interpretative", "ethnograph*" | "Qualitative feedback" in a quantitative study; open-ended survey items |
| **Mixed methods** | "mixed-methods", "convergent/explanatory sequential design", "both quantitative and qualitative" | Any study with one interview quote; label only on an explicit cue |
| **Case study** | "case study", "single institution", "in one course", "we describe the implementation" | "Case" used loosely; an institutional report |
| **Design-based research** | "design-based research", "design-based", "iterative design cycles", "educational design research" | System-building papers with a small usability test |
| **System development / technical evaluation** *(added: very common in AIEd)* | "we propose/develop a model/system", "accuracy", "F1", "outperforms baseline", "dataset", "classification" | The evaluation is of an algorithm, not of a learning outcome; must not be read as educational-effect evidence |
| **Systematic review** | "systematic review", "PRISMA", "databases were searched", "inclusion criteria", "N studies were included" | Narrative reviews that call themselves systematic |
| **Meta-analysis** | "meta-analysis", "effect size", "Hedges' g", "Cohen's d", "random-effects model", "heterogeneity", "I²" | Primary studies that report an effect size |
| **Scoping / bibliometric / mapping review** | "scoping review", "bibliometric", "co-citation", "VOSviewer", "CiteSpace", "mapping study" | Overlaps with systematic review |
| **Conceptual / theoretical** | "framework", "we argue", "conceptual", "theoretical", "we propose a model of" (non-empirical) | "Framework" in empirical papers ("theoretical framework guided the survey") |
| **Position paper / commentary / editorial** | "position paper", "commentary", "editorial", "we call for", "this paper discusses opportunities and challenges", "perspective" | Many highly cited GenAI papers (e.g. Kasneci et al. 2023) are of this type and have no empirical data |

**Classification rules:**

- **Multi-label with precedence:** meta-analysis > systematic review > scoping/bibliometric > RCT > quasi-experimental > mixed > correlational/survey > qualitative > case > DBR > technical > conceptual > position. Store all matched labels, display the highest-precedence one, and keep the matched cue strings.
- **Confidence:** *high* = an explicit design term ("randomized controlled trial", "meta-analysis"); *medium* = two or more indirect cues ("control group" + "pre-test"); *low* = a single indirect cue; *unclassified* = none. "Unclassified" is a legitimate, displayed outcome. The classifier must not fill gaps by guessing.
- **Negation and scope:** "no control group", "non-randomized", "future randomized trials are needed", and "unlike previous RCTs" must **not** trigger an RCT label. A cue inside a sentence containing "future", "should", "need" or "previous studies" is down-weighted. spaCy dependency parses can detect `neg` children of the cue head.
- **Evaluate on a hand-labelled sample** (for example 150–200 abstracts, stratified by predicted label). Report per-class precision and recall and a confusion matrix on the methodology page. Without this the labels are unvalidated.

### 2.8 Qualitative vs quantitative

Neither is "better". They answer different questions. Quantitative designs estimate magnitudes and associations. Qualitative designs explain mechanisms, experiences and context, for example *why* students over-rely on chatbots. EDUINTEL should:

- never rank qualitative studies as "low evidence" on non-causal questions;
- never present qualitative findings as prevalence ("most students felt…" from 12 interviewees is not a population estimate);
- show the paradigm (quantitative / qualitative / mixed / non-empirical) as a separate facet from the design.

### 2.9 Correlation vs causation

Causal language is cheap. Abstracts of cross-sectional surveys often say "X improves Y" or "X has a significant effect on Y". EDUINTEL's claim layer should:

- label each claim sentence's **verb class**: *associational* ("associated with", "correlated", "related to", "predicted") vs *causal* ("improved", "increased", "led to", "caused", "effect of … on");
- **cross-check the verb class against the design label**. A *causal claim* combined with a *non-experimental design* raises a visible "causal wording in a non-experimental design" flag. It is a cue for the reader, not a verdict on the paper;
- remember that even RCTs support causal claims only for the population, setting, comparison and outcome tested.

### 2.10 Sample size and generalisability

- Extract stated N with patterns ("N = 120", "120 undergraduate students", "a sample of 35 teachers", "from 12 schools") and record the **unit** (students, teachers, institutions, essays, posts). Units must not be summed across studies.
- **Small samples inflate effect sizes.** Cheung & Slavin (2016, Educational Researcher, doi:10.3102/0013189X16656615) analysed 645 studies from 12 reviews of education programme evaluations. Effect sizes were "roughly twice as large for published articles, small-scale trials, and experimenter-made measures" than for unpublished documents, large-scale studies and independent measures, and "significantly higher in quasi-experiments than in randomized experiments". Kulik & Fletcher (2016) likewise found that ITS effects depended strongly on whether locally developed or standardised tests were used.
- Generalisability also depends on the population (country, level, discipline), the comparison condition, and the novelty period. The interface should show population and context facets next to any claim.

### 2.11 Publication bias, conflicting findings, certainty, and meta-analysis prerequisites

**Publication bias.** Positive, significant results are more likely to be published. Egger et al. (BMJ 1997, doi:10.1136/bmj.315.7109.629) introduced the funnel-plot asymmetry test, which requires effect sizes and standard errors. EDUINTEL has neither, so it **cannot detect publication bias**. It must also assume that its corpus over-represents positive findings: published, indexed, English-language, abstract-available records are a filtered sample. An abstract-tone chart therefore partly measures *what gets published*, not *what works*. Ioannidis (2005, PLoS Med, doi:10.1371/journal.pmed.0020124) is the standard reference on why small studies, small effects and flexible analyses lower the reliability of published findings.

**Conflicting findings.** Where abstracts on the same topic report opposite directions, EDUINTEL should display them **side by side** ("findings reported in both directions"), with design, N and context for each. It must not net them out, average sentiment, or count votes. Vote counting (tallying significant vs non-significant studies) is a known invalid synthesis method because it ignores effect size and precision.

**Certainty of evidence (GRADE).** GRADE rates the certainty of a *body of evidence for one outcome* as **high, moderate, low or very low** (Cochrane Handbook ch. 14; GRADE book). Evidence from randomised trials starts at high certainty, and evidence from non-randomised studies typically starts at low. It is then **downgraded** for risk of bias, inconsistency, indirectness, imprecision and publication bias, and may be **upgraded** for a large effect, a dose-response gradient, or when all plausible confounding would reduce the effect (Cochrane Handbook ch. 14; Balshem et al. 2011, doi:10.1016/j.jclinepi.2010.07.015; Guyatt et al. 2008, doi:10.1136/bmj.39489.470347.AD). Every one of these judgements needs outcome-level data and full-text appraisal. **EDUINTEL must not display GRADE-like labels** ("strong evidence", "high certainty") or colour scales that imply them. The permissible substitute is a descriptive **"evidence profile"**: counts by design, by N band, and by direction of reported finding, captioned as not a certainty rating.

**Meta-analysis prerequisites.** Statistical synthesis requires, for each study, an **effect size** (for example standardised mean difference, odds ratio or correlation) with its **variance or standard error**. It also requires sufficiently **comparable interventions, comparisons and outcomes**, so that pooling is meaningful, plus a heterogeneity model (fixed or random effects, I² or τ²). Ma et al. (2014) illustrate this: 107 effect sizes involving 14,321 participants, analysed by type of comparison and outcome.

**Why sentiment cannot substitute for statistical synthesis.** VADER and similar tools score word valence ("improve", "significant", "effective", "challenge"). This is unrelated to effect magnitude, precision, direction on a defined outcome, or study validity.

- A tiny, biased study can have a glowing abstract.
- A rigorous null RCT can be written in neutral language.
- Negative-sounding words ("reduced anxiety", "decreased cheating") may describe beneficial results.
- Sentiment ignores the comparison condition. "Outperformed no instruction" and "matched human tutoring" are very different claims.

Sentiment therefore stays an *exploratory measure of rhetorical tone*. It is labelled as such and is never aggregated into "effectiveness".

### 2.12 Verified prior reviews and meta-analyses anchoring the taxonomy

All entries below were checked against Crossref and OpenAlex on 2026-12-03 (title, venue, year, first author, DOI). Citation counts are OpenAlex values on that date and change over time.

| Work | Type | What it contributes to EDUINTEL | Key verified finding (from abstract) |
|---|---|---|---|
| Zawacki-Richter O, Marín VI, Bond M, Gouverneur F (2019). *Systematic review of research on artificial intelligence applications in higher education – where are the educators?* IJETHE 16:39. doi:10.1186/s41239-019-0171-0 | Systematic review | Application taxonomy: profiling & prediction; assessment & evaluation; adaptive systems & personalisation; intelligent tutoring systems | 2,656 publications identified (2007–2018), 146 included. Notes an "almost lack of critical reflection of challenges and risks", a "weak connection to theoretical pedagogical perspectives" and a need for ethical exploration. Directly motivates EDUINTEL's ethics dimensions. (OpenAlex citations: 16,314.) |
| Kulik JA, Fletcher JD (2016). *Effectiveness of Intelligent Tutoring Systems: A Meta-Analytic Review.* Review of Educational Research 86(1). doi:10.3102/0034654315581420 | Meta-analysis | AI tutoring dimension; outcome-measure moderator | 50 controlled evaluations; median effect 0.66 SD. The size of the improvement depended strongly on locally developed vs standardised tests. |
| VanLehn K (2011). *The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems.* Educational Psychologist 46(4). doi:10.1080/00461520.2011.611369 | Review of experiments | AI vs human tutoring comparison; granularity (answer/step/substep) as a feature | Human tutoring d = 0.79 and ITS d = 0.76, against the commonly believed 2.0 and 1.0. A cautionary tale about received wisdom. |
| Ma W, Adesope OO, Nesbit JC, Liu Q (2014). *Intelligent tutoring systems and learning outcomes: A meta-analysis.* Journal of Educational Psychology 106(4). doi:10.1037/a0037123 | Meta-analysis | The comparison condition as a key moderator | 107 effect sizes, 14,321 participants. ITS vs teacher-led large-group g ≈ .42; no significant difference vs individualised human tutoring (g ≈ −.11). |
| Kasneci E, Sessler K, et al. (2023). *ChatGPT for good? On opportunities and challenges of large language models for education.* Learning and Individual Differences 103:102274. doi:10.1016/j.lindif.2023.102274 | **Position / commentary paper (not a review)** | GenAI opportunities and risks framing (bias, integrity, over-reliance) | Highly cited (OpenAlex: 16,328). A useful example of an influential *non-empirical* paper that the design classifier must not count as evidence of effects. |
| UNESCO; Miao F, Holmes W (2023). *Guidance for generative AI in education and research.* Paris: UNESCO. https://www.unesco.org/en/articles/guidance-generative-ai-education-and-research | Policy guidance (grey literature) | Policy/governance dimension; data privacy, age limits, validation of GenAI systems | Published 7 Sept 2023. Proposes steps for governments to regulate GenAI, including data-privacy protection and age limits. |
| Hwang G-J, Xie H, Wah BW, Gašević D (2020). *Vision, challenges, roles and research issues of Artificial Intelligence in Education.* Computers and Education: Artificial Intelligence 1:100001. doi:10.1016/j.caeai.2020.100001 | Editorial / position | Roles of AI (tutor, tutee, tool, policy-making advisor) as an optional taxonomy facet | Verified via Crossref. Used only for framing. |

Cautionary item (verified): Wang & Fan (2025), doi:10.1057/s41599-025-04787-y, is **retracted** (see §2.4). It must not be cited as evidence.

---

## 3. Technical implications

1. **The pipeline must be stateful about selection.** Every record carries `status ∈ {included, excluded}`, `exclusion_reason`, `source_ids[]`, `retrieved_at`, `query_id`. `flow.json` is computed from these fields and never hand-edited.
2. **Design classification is multi-label with evidence.** Store `design_labels[]`, `design_primary`, `design_confidence`, and `design_cues[]` (matched span text and character offsets) so the interface can highlight the matched cues.
3. **The claim layer needs three orthogonal tags per sentence:** rhetorical role (finding / interpretation / limitation / future work / background), verb class (causal / associational / descriptive), and hedging/boosting cues. The "causal wording × non-experimental design" flag is computed from the claim and design tags.
4. **No synthesis fields.** The schema deliberately has no `effect_size`, `quality_score`, `certainty`, or `works: true/false`. Leaving these fields out of the data model stops a later contributor from adding them to the interface by accident.
5. **The retraction check is a build step.** OpenAlex exposes `is_retracted` (confirmed on live API records 2026-12-03). Retracted works are excluded from analysis and listed in a "Retracted records" panel.
6. **Sample-size extraction must record the unit and must not aggregate across studies.**
7. **Validation artefacts are build outputs:** a labelled gold sample (`data/gold_design.csv`), its metrics (`data/eval_design.json`) and the de-duplication pair log (`data/dedup_pairs.csv`).

---

## 4. Implementation recommendations

1. **Methodology page:** an "About the method" page with the search strings, criteria table (§2.4), flow diagram plus honesty statement (§2.2), design taxonomy with cues (§2.7), classifier evaluation metrics, and an explicit "What EDUINTEL cannot tell you" box (risk of bias, certainty, effect sizes, publication bias).
2. **Language rules for the UI** (enforced by a copy checklist):
   - say "*N records mention X*", never "*N studies show X works*";
   - say "*design cues detected*", never "*study quality*";
   - say "*reported finding (author's words)*", never "*finding*" on its own for interpretations;
   - say "*evaluative tone (exploratory)*", never "*sentiment = outcome*".
3. **Evidence profile card per dimension:** counts by design (with "unclassified" shown), by N band (<30, 30–99, 100–499, ≥500, not stated), by paradigm, and by reported direction (positive / mixed / null / negative / not stated). Caption: *"Descriptive counts from abstracts. Not a quality or certainty rating."*
4. **Conflict view:** for each dimension, list claim sentences reporting opposite directions side by side, with design, N and context. Never net them.
5. **Anchor reviews panel:** link the §2.12 works as "established syntheses to read first" on the relevant dimension pages (tutoring → Kulik & Fletcher, VanLehn, Ma et al.; higher-education applications → Zawacki-Richter et al.; GenAI/policy → UNESCO 2023, Kasneci et al., labelled as position paper).
6. **Gold-standard annotation:** two people label about 150 abstracts for design and claim role, compute Cohen's κ, and publish the agreement next to the classifier metrics. This is the only place EDUINTEL gets human dual coding. Present it as a validation sample, not as screening.
7. **Precedence and abstention:** classifiers output "unclassified" or "low confidence" rather than forcing a label. Low-confidence labels are visually distinct (outline badge, not filled).

---

## 5. Limitations and uncertainties

- **Abstract-only analysis** misses methods detail, limitations and negative secondary outcomes that appear only in full texts. Structured abstracts (common in some journals) make cues easier to find than unstructured ones, which creates a measurement bias by journal and field.
- **Rule-based design classification** will make errors on ambiguous wording ("experiment", "framework", "random"). Precision and recall are unknown until the gold sample is labelled. Any figure quoted before that is a design goal, not a result.
- **Coverage:** OpenAlex and ERIC differ from Scopus and Web of Science in coverage, metadata completeness and citation links (Visser, van Eck & Waltman 2021, doi:10.1162/qss_a_00112). Abstract availability in OpenAlex varies by publisher and discipline. Mongeon & Paul-Hus (2016, doi:10.1007/s11192-015-1765-5) document coverage differences between major indexes. Counts are therefore properties of *this corpus*, not of "the literature".
- **The search strings** shape the map. Dimensions with idiosyncratic vocabulary (for example "surveillance" vs "proctoring") may be under-retrieved.
- **Citation counts** change daily and differ between databases. They reflect attention, not validity, as the retracted-but-cited example shows.
- **The study-design hierarchy is contested** outside effectiveness questions. EDUINTEL's choice to show design as a facet rather than a rank is a value judgement, stated openly.
- The PRISMA website renders its checklist via JavaScript. The "27 items" figure was verified from the BMJ abstract (via OpenAlex), not from the rendered checklist page.

---

## 6. Sources (all verified 2026-12-03)

**Reporting and review methodology**
- Page MJ, et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ* 372:n71. https://doi.org/10.1136/bmj.n71
- PRISMA website, flow diagram page: https://www.prisma-statement.org/prisma-2020-flow-diagram · home: https://www.prisma-statement.org/
- Rethlefsen ML, et al. (2021). PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews*. https://doi.org/10.1186/s13643-020-01542-z
- Tricco AC, et al. (2018). PRISMA Extension for Scoping Reviews (PRISMA-ScR). *Annals of Internal Medicine*. https://doi.org/10.7326/M18-0850
- Arksey H, O'Malley L (2005). Scoping studies: towards a methodological framework. *Int J Social Research Methodology*. https://doi.org/10.1080/1364557032000119616

**Risk of bias and certainty**
- Sterne JAC, et al. (2019). RoB 2: a revised tool for assessing risk of bias in randomised trials. *BMJ* 366:l4898. https://doi.org/10.1136/bmj.l4898
- RoB 2 guidance document (five domains): https://www.cochrane.de/sites/cochrane.de/files/uploads/RoB_2.0_guidance_2019.pdf
- Sterne JAC, et al. (2016). ROBINS-I: a tool for assessing risk of bias in non-randomised studies of interventions. *BMJ* 355:i4919. https://doi.org/10.1136/bmj.i4919
- Cochrane Handbook, Chapter 14 (Summary of findings and GRADE): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14
- GRADE book, Overview of the GRADE approach: https://book.gradepro.org/guideline/overview-of-the-grade-approach
- Guyatt GH, et al. (2008). GRADE: an emerging consensus on rating quality of evidence and strength of recommendations. *BMJ*. https://doi.org/10.1136/bmj.39489.470347.AD
- Balshem H, et al. (2011). GRADE guidelines: 3. Rating the quality of evidence. *J Clin Epidemiol*. https://doi.org/10.1016/j.jclinepi.2010.07.015

**Bias in published evidence**
- Egger M, et al. (1997). Bias in meta-analysis detected by a simple, graphical test. *BMJ*. https://doi.org/10.1136/bmj.315.7109.629
- Ioannidis JPA (2005). Why Most Published Research Findings Are False. *PLoS Medicine*. https://doi.org/10.1371/journal.pmed.0020124
- Cheung ACK, Slavin RE (2016). How Methodological Features Affect Effect Sizes in Education. *Educational Researcher*. https://doi.org/10.3102/0013189X16656615

**Bibliographic data sources**
- Visser M, van Eck NJ, Waltman L (2021). Large-scale comparison of bibliographic data sources … *Quantitative Science Studies*. https://doi.org/10.1162/qss_a_00112
- Mongeon P, Paul-Hus A (2016). The journal coverage of Web of Science and Scopus: a comparative analysis. *Scientometrics*. https://doi.org/10.1007/s11192-015-1765-5
- OpenAlex Works attributes (abstract_inverted_index): https://help.openalex.org/data/works/attributes/

**AI-in-education anchor works**
- Zawacki-Richter O, et al. (2019). *IJETHE* 16:39. https://doi.org/10.1186/s41239-019-0171-0
- Kulik JA, Fletcher JD (2016). *Review of Educational Research* 86(1). https://doi.org/10.3102/0034654315581420
- VanLehn K (2011). *Educational Psychologist* 46(4). https://doi.org/10.1080/00461520.2011.611369
- Ma W, et al. (2014). *Journal of Educational Psychology* 106(4). https://doi.org/10.1037/a0037123
- Kasneci E, et al. (2023). *Learning and Individual Differences* 103:102274. https://doi.org/10.1016/j.lindif.2023.102274
- Miao F, Holmes W / UNESCO (2023). Guidance for generative AI in education and research. https://www.unesco.org/en/articles/guidance-generative-ai-education-and-research
- Hwang G-J, et al. (2020). *Computers and Education: AI* 1:100001. https://doi.org/10.1016/j.caeai.2020.100001
- (Retracted; cited only as a cautionary example) Wang J, Fan W (2025). *Humanities and Social Sciences Communications*. https://doi.org/10.1057/s41599-025-04787-y

---

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| PRISMA 2020 was published in BMJ 2021 (doi:10.1136/bmj.n71) with a 27-item checklist and revised flow diagrams | **Verified fact** | Crossref + OpenAlex abstract |
| PRISMA 2020 primarily targets reviews of intervention effects; its flow diagram maps records identified, included and excluded, with reasons | **Verified fact** | prisma-statement.org |
| RoB 2 has five bias domains; ROBINS-I covers non-randomised studies of interventions | **Verified fact** | RoB 2 guidance PDF; BMJ DOIs |
| GRADE has four certainty levels; RCT evidence starts high, non-randomised evidence typically starts low; five downgrading factors | **Verified fact** | Cochrane Handbook ch. 14; GRADE book |
| Education effect sizes are about twice as large in small, published, experimenter-measured studies | **Verified fact** (as reported by Cheung & Slavin 2016) | OpenAlex abstract |
| Kulik & Fletcher: median ITS effect 0.66 SD over 50 evaluations; VanLehn: human d = 0.79, ITS d = 0.76; Ma et al.: 107 ES, 14,321 participants | **Verified facts** (as reported by the authors) | OpenAlex abstracts |
| Wang & Fan 2025 ChatGPT meta-analysis is retracted | **Verified fact** | Crossref title, OpenAlex `is_retracted` |
| Kasneci et al. 2023 is a position/commentary paper rather than an empirical review | **Assessment** (from its abstract and framing) | Our reading; should be confirmed by the design classifier gold sample |
| EDUINTEL should present a PRISMA-*style* flow with an explicit non-compliance statement | **Recommendation** | §2.2 |
| Concrete inclusion criteria I1–I8 and threshold τ | **Recommendation** (thresholds to be tuned) | §2.4 |
| Fuzzy de-duplication thresholds (superseded by ADR-0003: ≥ 0.95 auto, 0.90–0.95 review) | **Decision** (ADR-0003) | §2.5 |
| Design cue lexicon and precedence order | **Recommendation** | §2.7 |
| Show design as a facet, not a quality rank; no GRADE-like labels; no sentiment aggregation as effectiveness | **Recommendation** (methodological stance) | §2.7, §2.11 |
| Human-labelled gold sample of about 150 abstracts with κ | **Recommendation** | §4.6 |
