# EDUINTEL annotation guidelines

- **Guideline version:** `guidelines-v1.1` (post-pilot, **frozen**)
- **Status:** v1.0 was written 2026-12-04, before any annotation and before any rule was tuned (ADR-0004). v1.1 reconciles the label sets with the final specs (`design_rules v1.0`, `taxonomy v1.0`, `claim_cues v1.0.0`) and adds the rules learned in the pilot (§9 step 1, §12). `Frozen on: 2026-12-04 (before pass A started) · Commit: not yet committed (Validation does not commit; the orchestrator records the commit; the file sha256 is in the pass A handoff).` Every later change goes in the change log (§12) and is applied to every item already annotated.
- **Owner:** Validation (`nlp-evaluator`).
- **Reviewers:** Method (`methodology-expert`) for study design, Scholar (`academic-research`) for taxonomy, Evidence (`evidence-expert`) for sentence roles, direction and hedge/negation, Syntax (`spacy-expert`) for entity boundaries, Ethics (`research-ethics`) for handling.
- **Examples:** every example in this document is **synthetic**. No benchmark text may ever be copied into this file, into rule files or into lexicons. `tests/benchmarks/test_benchmark_integrity.py` checks the rule files for 12-word overlaps.

## 1. Purpose and scope

These labels are the reference standard for measuring six components. They do not describe what the literature shows.

| Component | Unit | What is labelled |
|---|---|---|
| `entities` | character span in the abstract | 7 custom labels + `ORG` (§3) |
| `taxonomy` | record (title + abstract) | 1..18 categories, or `none` (§4) |
| `study_design` | record (title + abstract) | exactly one of 15 design labels, `unclassified` or `unsure` (§5) |
| `sentence_roles` | spaCy sentence | one of 8 roles or `unsure` (§6) |
| `finding_direction` | spaCy sentence with role `finding` | one of 5 directions (§6.3) |
| `hedge_negation` | spaCy sentence | `hedged` and `negated` flags (§7) |

**Held-out rule.** The benchmark (`data/annotations/benchmark/FROZEN.json`, n = 80) is held out. Nobody who writes patterns, lexicons, design rules, claim cues or taxonomy seed terms reads benchmark abstracts before the system is frozen for a release. The dev sample (`data/annotations/dev/SAMPLE.json`, n = 40) and the pilot (`dev/PILOT.json`, n = 10) are open to everyone; rules are developed and errors analysed there.

**Annotator blindness.** While annotating, annotators do not run or read any EDUINTEL classifier, matcher or pipeline output, do not read `nlp/patterns/entity_patterns.jsonl`, the `seed_terms`/`negative_terms` of `taxonomy.json`, or the cue lists of `design_rules.json` and `claim_cues.json`. They read the **definitions, include/exclude rules and ambiguous cases** of those specs, which are part of these guidelines. They never read the other pass.

## 2. Text, offsets and sample

- **Text.** Annotate the exact `abstract` string of the record in `data/raw/abstracts-<snapshot-date>.json` (snapshot `data/raw/snapshot-2026-12-04.json`). Store its sha256 (hex of the UTF-8 bytes) as `text_sha256`. If the pipeline cleans the text before spaCy, the cleaned string must be identical to this one, or Pipeline must provide an offset map. The scorer refuses a record whose text does not match its hash.
- **Offsets.** All offsets are character offsets into that string, `[start, end)` (end exclusive, 0-based, counted in Python `str` code points). The check is that `text[start:end]` equals the annotated surface text. Entity offsets must also align with `en_core_web_sm` 3.8.0 token boundaries (spaCy drops misaligned gold spans with warning W030).
- **Sentences.** Sentence units are the spaCy **parser** sentences of `en_core_web_sm` 3.8.0 (ADR-0002), with leading and trailing whitespace stripped (the `_sentence_table` rule of `nlp/spacy_layer.py`). Annotators do not re-split sentences. If a spaCy sentence is clearly wrong (for example a split after "e.g."), label it as given and add `"bad_split": true`.
- **Title.** Taxonomy and study design are judged on **title + abstract**, because the taxonomy classifier reads both zones (`taxonomy.json` `decision_rules.text_zones`). Entities and sentences are annotated in the abstract only.
- **Do not use metadata.** Ignore venue, keywords, OpenAlex topics, ERIC descriptors, ERIC publication types and citation counts. The system is scored on text alone, and venue can bias design labels.
- **Sample.** Stratified by publication-year band (2015–2018, 2019–2022, 2023–2026) and source (OpenAlex, ERIC), with proportional allocation and seed 20261204. Only records with a non-empty English abstract that are not retracted are eligible. The split rule is `int(sha256(canonical_id(record_id)), 16) % 10 ∈ {6,7,8,9}` → benchmark, otherwise dev. `canonical_id` strips an `ERIC:` prefix. The ids, seed, snapshot sha256 and sha256 of the sorted id list are in `FROZEN.json`.
- **Language.** Some records flagged English by the source have a non-English abstract. They stay in the sample (it is frozen). Mark them in `notes` with `non_english: <language>` and follow §3.4 for entities; all other components are labelled by meaning.

## 3. Entities

Annotate **every** mention of the eight labels below. Mark the longest span that names the thing, with no nesting and no overlaps: each character belongs to at most one span. Give each span a canonical id (§3.3).

**Label of a known concept.** When a concept has an id in `nlp/patterns/entity_kinds.json`, the label given there is the label to use (for example `higher_education` is `POPULATION`, `learning_analytics` is `EDU_TECH`, `technology_acceptance_model` and `tpack` are `RESEARCH_METHOD`, `scopus` is `DATASET`). The table below is consistent with that list.

| Label | Definition | Include | Exclude |
|---|---|---|---|
| `AI_SYSTEM` | An AI technology, model, product or system type used, built, evaluated or discussed | Named products and models (ChatGPT, GPT-4, Gemini, Claude, Copilot, Grammarly, ALEKS, AutoTutor); system types (large language models, intelligent tutoring system, chatbot, AI tutor, pedagogical agent, automated essay scoring, recommender system, machine translation, educational robots); the generic technology ("artificial intelligence", "AI", "generative AI", "machine learning", "deep learning", "neural networks", "natural language processing"); the field name "AI in education"/"AIEd" (id `ai_in_education`) | "AI literacy" and other learner constructs (→ `LEARNING_OUTCOME`); "AI policy" (→ `POLICY_FRAMEWORK`); companies (OpenAI, Google → `ORG`) |
| `EDU_TECH` | A non-AI or general educational technology, platform or environment | LMS, MOOC, Moodle, Khan Academy, virtual/augmented reality, metaverse, e-learning, online learning platforms, mobile learning, learning analytics, game-based learning, plagiarism-detection software, Turnitin | Pedagogies without a technology ("flipped learning", "blended learning" as a method → not annotated); AI systems (→ `AI_SYSTEM`); general office/communication tools (email, WhatsApp, Google Forms, Zoom) |
| `RESEARCH_METHOD` | A research design, data-collection method, analysis technique or named theoretical model/framework used as a lens | randomized controlled trial, quasi-experimental design, pretest-posttest design, survey, questionnaire, semi-structured interviews, focus groups, thematic analysis, content analysis, grounded theory, meta-analysis, systematic review, literature review, bibliometric analysis, PRISMA, ANOVA, t-test, correlation, regression, structural equation modelling, factor analysis, named sampling designs ("stratified random sampling"), TAM, UTAUT, TPACK, Activity Theory | Generic "study", "research", "analysis", "approach", "data", "method" alone; descriptive statistics (mean, SD, frequency, percentage, "descriptive statistics"); scale formats ("5-point Likert scale"); group names ("experimental group", "control group") |
| `LEARNING_OUTCOME` | A learner or teacher outcome, skill, attitude or construct that is measured, targeted or discussed as something AI/education affects | academic achievement, learning outcomes, test scores, writing performance, critical thinking, problem solving, creativity, self-efficacy, motivation, interest, engagement, anxiety, satisfaction (learner or job), well-being, AI literacy, digital literacy, competences ("technological competency"), retention, learner autonomy, self-regulated learning | Technology-acceptance constructs (perceived usefulness, perceived ease of use, behavioural intention, attitude toward using a tool); the intervention itself; a test name without the construct ("the post-test" alone); model performance (accuracy, F1) |
| `POPULATION` | The group of people studied or addressed, or the education level/sector they belong to | undergraduates, K-12 students, pre-service teachers, EFL learners, faculty, lecturers; bare group nouns "students", "teachers", "learners", "educators", "instructors" when they denote people; education-level terms "higher education", "HE", "higher education institutions"/"HEIs", "K-12", "primary/secondary school", "middle/high school", "early childhood" | Counts and sample sizes ("214", "n = 45"); nationality and place modifiers ("Russian students" → `students`); "participants", "respondents", "users", "stakeholders"; group nouns used as noun modifiers ("student work", "teacher feedback" → not annotated); single named individuals (never annotated) |
| `POLICY_FRAMEWORK` | A named policy, law, regulation, guideline, standard or competency framework issued by an organisation, or a specific institutional AI policy | EU AI Act, GDPR, FERPA, UNESCO guidance on generative AI, DigCompEdu, ISTE Standards, "the university's AI policy", "institutional AI guidelines", "academic integrity policy" | Theories and models used as analytic lenses (TAM, UTAUT, TPACK → `RESEARCH_METHOD`); a framework the authors themselves propose; generic "policy", "policies", "regulation", "guidelines" alone |
| `DATASET` | A named dataset, corpus, benchmark, assessment programme or bibliographic database | ASAP, PISA, TIMSS, a named public corpus, Scopus, Web of Science, ERIC (as a database), Google Scholar | "our data", "survey data", "the dataset" without a name |
| `ORG` | A named organisation that is not itself the system, platform, policy or dataset | OpenAI, Google, UNESCO, OECD, a named ministry, a named university or school | Products of an organisation (Google Bard → `AI_SYSTEM`); affiliations in a byline |

**`PERSON` is never annotated.** Author and person names are personal data (CLAUDE.md §7), and EDUINTEL does no individual profiling. Predicted `PERSON` spans are not scored. Where the model tags a tool as `PERSON` on gold offsets (for example "GPT-4" → `PERSON`), this appears in the label-confusion table. `GPE`, `NORP`, `DATE`, `CARDINAL` and other OntoNotes labels are not annotated and are not scored.

### 3.1 Boundary rules

1. Exclude determiners, possessive `'s`/`’s`/`'` and surrounding punctuation: "the ChatGPT's" → `ChatGPT`.
2. Include version numbers and hyphenated parts: `GPT-4`, `GPT-4o`, `ChatGPT-4o`, `K-12 students`, `meta-analysis`, `self-efficacy`.
3. Include modifiers that are part of the name or type: `intelligent tutoring system`, `pre-service teachers`, `higher education students`, `semi-structured interviews`, `open-ended questionnaires`, `cross-sectional survey`. Exclude evaluative adjectives ("innovative", "novel"), counts ("214 undergraduates" → `undergraduates`) and nationality or place modifiers.
4. Acronym with expansion: "large language models (LLMs)" gives **two** spans, `large language models` and `LLMs`. The parentheses are excluded. Later uses of the acronym are annotated too.
5. Coordinations: "ChatGPT and Gemini" gives two spans. "primary and secondary students" gives one `POPULATION` span covering the whole phrase, because the head is shared.
6. Nested candidates: take the longest span of a single label. "ChatGPT-based writing feedback" → `ChatGPT` (`AI_SYSTEM`). "writing feedback" is not an outcome here.
7. Where a word fits two labels, `AI_SYSTEM` beats `EDU_TECH`, and a product beats `ORG`.
8. Ambiguous names (Claude, Gemini, Copilot, Bard): annotate them only when the context is an AI system.
9. **Product + generic head** ("ChatGPT technology", "ChatGPT use", "GPT-4 outputs") → the product name only.
10. **"AI" + system head.** "AI tools", "AI technologies", "AI applications", "AI systems", "AI models", "AI agents", "AI chatbots", "generative AI tools", "AI-powered chatbot", "AI-based tutoring system" → one `AI_SYSTEM` span including the head noun. When "AI"/"artificial intelligence" modifies a non-system noun ("AI integration", "AI adoption", "AI use", "AI-generated text", "AI readiness of institutions"), annotate only `AI`/`artificial intelligence`. Exceptions: learner or teacher constructs ("AI literacy", "AI competence", "AI awareness") → `LEARNING_OUTCOME`; "AI policy"/"AI guidelines" of an institution → `POLICY_FRAMEWORK`.
11. **Data-collection nouns.** The span is the optional modifiers + the method noun (`interview(s)`, `questionnaire(s)`, `survey(s)`, `focus group(s)`, `observation(s)`). Following nouns ("data", "questions", "records", "responses") are excluded: "survey data" → `survey`; "interview records" → `interview`. A design noun phrase keeps its head: "mixed-methods research design", "quasi-experimental design", "qualitative study", "descriptive qualitative approach".
12. **Verbs are never spans.** "we surveyed", "the study reviewed" → no span; the noun "review" denoting a review study is annotated (`literature_review` unless qualified as systematic, scoping or meta-analysis).
13. **Named systems introduced by the paper** ("an app called X", "the X platform"): `AI_SYSTEM` when the abstract describes X as AI, intelligent, ML-, NLP- or LLM-based; otherwise `EDU_TECH`.
14. **Outcome nouns.** Annotate the construct phrase including its head ("critical thinking skills", "learning achievement", "job satisfaction"); exclude the measuring frame ("scores on", "levels of").

### 3.2 Synthetic examples

- "In a randomized controlled trial, 214 undergraduates used ChatGPT-4o for feedback." → `randomized controlled trial` RESEARCH_METHOD `randomized_controlled_trial`; `undergraduates` POPULATION `undergraduate_students`; `ChatGPT-4o` AI_SYSTEM `gpt_4o`.
- "Teachers' views on the EU AI Act were explored through semi-structured interviews." → `Teachers` POPULATION; `EU AI Act` POLICY_FRAMEWORK `eu_ai_act`; `semi-structured interviews` RESEARCH_METHOD `interview`.
- "Survey data from teachers in Ruritania were analysed with SEM; perceived usefulness predicted intention to use AI tools." → `Survey` RESEARCH_METHOD `survey`; `teachers` POPULATION; `SEM` RESEARCH_METHOD; `AI tools` AI_SYSTEM. Not annotated: "Ruritania", "perceived usefulness", "intention to use".
- Negative: "This study analyses data." → no spans.

### 3.3 Canonical ids

- An id is a lower-case snake_case concept key (ADR-0002 §3), for example `chatgpt`, `gpt_4`, `k12`, `randomized_controlled_trial`.
- Use the id from `nlp/patterns/entity_kinds.json` when the concept exists there. The annotator may read that **id list and its labels**, but must not read the pattern file while annotating, so that annotation is not anchored on the system. Otherwise write a new id and prefix it `new:` (for example `new:padlet_alternative`). Named ORGs use `new:org`.
- Ids are scored separately, as agreement among exact-match spans (`canonical_id_agreement`). Span P/R/F1 does not depend on ids.

### 3.4 Non-English abstracts

Annotate only language-independent names: named products and systems (ChatGPT), acronyms that are used in English (AI, LLM, TAM), named datasets and named organisations. Do not annotate common-noun phrases in another language. Record `non_english: <language>` in `notes`. Scores are reported with and without these records.

## 4. Taxonomy (multi-label)

- **Labels:** the 18 category ids of `data/metadata/taxonomy.json` v1.0 (2026-12-04), plus `none`. The definitions, include rules, exclude rules and ambiguous cases in that file are part of these guidelines. Annotators do not read `seed_terms` or `negative_terms` while annotating.
- **Rule:** assign every category that the record **studies or explicitly discusses** (the taxonomy's own wording). A passing mention in the background, in a list of generic benefits/risks, or in a future-work sentence does not count. Constructs that appear in the record's aims, measures, findings or conclusions count. There is no maximum. If no category applies, the label is `["none"]`. `none` is never combined with another label.
- **Pilot rules (v1.1):**
  - Teachers' job satisfaction, stress or well-being in relation to AI → `teacher_workload` (the category covers well-being).
  - Concerns about over-reliance or dependence on AI that are reported or discussed (not just listed) → `long_term_consequences`; add `critical_thinking` when the concern is about thinking skills.
  - Teachers or pre-service teachers designing lessons or materials with AI → `teacher_productivity`.
  - Teachers' general attitudes or acceptance alone → no category (the taxonomy's own exclude rule).
  - Policy wording that appears only as a one-line closing recommendation → not `institutional_governance`; if the conclusions discuss regulation or governance decisions as a result of the study → assign.

| id | Label | id | Label |
|---|---|---|---|
| `learning_achievement` | Learning achievement | `accessibility` | Accessibility |
| `knowledge_retention` | Knowledge retention | `educational_equity` | Educational equity |
| `critical_thinking` | Critical thinking | `privacy` | Privacy |
| `creativity` | Creativity | `algorithmic_bias` | Algorithmic bias |
| `student_engagement` | Student engagement | `academic_integrity` | Academic integrity |
| `motivation` | Motivation | `automated_assessment` | Automated assessment |
| `personalized_learning` | Personalized learning | `institutional_governance` | Institutional governance |
| `ai_tutoring` | AI tutoring | `long_term_consequences` | Long-term consequences |
| `teacher_productivity` | Teacher productivity | `teacher_workload` | Teacher workload |

- **Scoring note:** gold `none` and the classifier's abstain label `unclassified` both count as the empty set.

## 5. Study design (one label)

- **Labels:** the 15 design ids of `data/metadata/design_rules.json` (`design_rules v1.0`), plus `unclassified` and `unsure`:
  `randomized_controlled_trial`, `quasi_experimental`, `observational`, `survey`, `qualitative`, `mixed_methods`, `case_study`, `design_based_research`, `system_evaluation`, `literature_review`, `systematic_review`, `scoping_review`, `meta_analysis`, `conceptual_theoretical`, `position_editorial`.
  The v0.1 ids used in v1.0 of these guidelines map through `design_rules.json` `legacy_id_map` (`rct` → `randomized_controlled_trial`, `observational_correlational` → `observational`, `scoping_bibliometric_review` → `scoping_review`, `system_development_evaluation` → `system_evaluation`, `position_commentary` → `position_editorial`). `literature_review` is new.
- The definitions, confusions and ambiguous examples of each label in `design_rules.json` are part of these guidelines. Annotators label the **true design as stated or clearly described** in the title + abstract, not what a cue matcher would output.
- Never infer a design from the topic (for example ChatGPT → survey).
- **One label.** When several designs are present, choose the one that describes the study as a whole: a review that summarises RCTs is `systematic_review` or `meta_analysis`, not `randomized_controlled_trial`. If still ambiguous, apply the `precedence` order of `design_rules.json` and write a note.
- **Pilot rules (v1.1):**
  - An intervention compared with a control/comparison group without stated random assignment → `quasi_experimental`. Random assignment must be stated for `randomized_controlled_trial`.
  - `mixed_methods` only when the authors call the study mixed methods, or explicitly describe a quantitative and a qualitative strand as parts of the design. An experiment or survey with a minor interview or open-item strand keeps its main design.
  - A study the authors call qualitative that analyses open-ended questionnaire answers thematically → `qualitative`. A questionnaire analysed numerically → `survey`.
  - A system/app paper whose evaluation is a learning-outcome comparison takes the comparison design (`quasi_experimental` or `randomized_controlled_trial`); a system paper evaluated on technical performance or usability only → `system_evaluation`.
  - A review that reports a search with named databases and selection criteria → `systematic_review`, even when it does not call itself systematic; a review without a reported search → `literature_review`.
- `unclassified`: the abstract does not state or describe a design. This is a valid gold class, and the system is expected to abstain here.
- `unsure`: the annotator cannot decide between named designs. `unsure` items are adjudicated. If they remain `unsure`, they are excluded from scoring and their number is reported.
- **Traps:** "random sample" or "randomly selected" is not an RCT. "Theoretical framework" does not make a study conceptual. "Future RCTs are needed" is not an RCT. A system paper that reports accuracy or F1 is `system_evaluation`, not evidence of a learning effect.

## 6. Sentence roles, finding direction

### 6.1 Roles (one per spaCy sentence)

The 8 roles of `claim_cues.json` `sentence_roles` (v1.0.0). Definitions there are part of these guidelines.

| Role | Definition | Synthetic example |
|---|---|---|
| `background` | Context, prior work, problem statement, claims about AI in general | "Generative AI tools are spreading rapidly in universities." |
| `objective` | Aim, research question, purpose or scope of the paper | "This study examines how students use AI feedback." |
| `method` | Design, participants, materials, intervention, procedure, analysis | "Data from 120 students were analysed with ANOVA." |
| `finding` | A result the authors report from **their** data (or, for reviews, from the reviewed studies) | "The treatment group scored higher on the post-test." |
| `interpretation` | What the authors say their results mean; conclusions, generalisations, contribution claims | "These results suggest AI feedback can support revision." |
| `recommendation` | Practice or policy advice to educators, institutions, developers or policymakers | "Universities should train staff before adopting chatbots." |
| `limitation` | A stated weakness of the authors' own study | "The sample was limited to one university." |
| `future_work` | Calls for further research | "Longitudinal studies are needed." |

### 6.2 Role decision rules

1. If a sentence has two roles, choose the **main clause's** role ("Although the sample was small, scores improved" → `finding`).
2. **Result clause wins over method/objective/background (v1.1).** A sentence whose main clause is method, objective or background but which states a result in a subordinate or relative clause ("The paper draws on a survey of 500 teachers, which showed that most used chatbots") → `finding`.
3. **Interpretation frame vs. advice (v1.1).** "Results suggest/indicate that X" where X is a claim about what is true → `interpretation`; where X is advice or a need for action ("results suggest the need for training", "findings imply that schools should") → `recommendation`.
4. A result in a review ("Most included studies reported gains") is a `finding` of the review.
5. **Non-empirical papers (v1.1).** In conceptual and position papers, a sentence that states the paper's own argument, proposal or framework content → `interpretation`; a sentence announcing what the paper will do → `objective`; a sentence announcing implications for practice or policy → `recommendation`.
6. A sentence that proposes a framework or model as the study's output, even with a relative clause mentioning future validation → `interpretation`; a sentence whose main clause calls for research → `future_work`.
7. Use `unsure` when no role fits. It is excluded from scoring and counted.

### 6.3 Finding direction (only for `finding` sentences)

Labels and definitions from `claim_cues.json` `finding_direction`: `positive`, `negative`, `mixed`, `null`, `unclear`. Direction is judged with respect to the outcome named in the sentence, from the learners'/teachers'/the studied AI condition's point of view, and it is the **authors' reported** direction.

- `positive`: a favourable difference, change or association (higher scores, reduced anxiety, perceived benefit reported by participants).
- `negative`: an unfavourable difference or change, or the comparison condition did better.
- `null`: no (significant) difference, effect, change or association. Negated change verbs are `null` ("did not improve" → null, not negative).
- `mixed`: more than one of positive/negative/null in the same sentence ("engagement rose but scores did not differ"; "teachers welcomed the tool but worried about over-reliance").
- `unclear`: descriptive, thematic or frequency findings with no difference/change/association whose favourability is clear ("most students used ChatGPT weekly", "three themes emerged", "levels were moderate"), or an outcome of ambiguous desirability.
- Perception findings get a direction (a reported perceived benefit is `positive`); the measure type is recorded by the claim layer, not here.
- Direction is a description of the authors' wording. It never means the intervention works.

## 7. Hedge and negation flags (per sentence)

- **`hedged: true`** when the sentence contains a cue that lowers the authors' commitment to a proposition: modal verbs `may`, `might`, `could`, `would` (conditional); epistemic verbs (`suggest`, `appear`, `seem`, `indicate`, `imply`); adverbs/adjectives (`possibly`, `likely`, `potentially`, `perhaps`, `potential` **as an adjective**); approximators (`to some extent`, `somewhat`, `relatively`). These categories are inspired by Hyland (1996, https://doi.org/10.1093/applin/17.4.433); they are not his published inventory.
  - **Not hedges:** `can` (ability or general possibility, v1.1); procedural "may" ("participants may withdraw"); the noun "potential" ("the potential of AI", "has the potential to"); "May" the month; "suggest" or "indicate" with a non-epistemic meaning ("participants suggested topics", "as indicated in Table 2"); `should`/`need to` (deontic: these mark recommendations, not hedges).
- **`negated: true`** when a negator (`not`, `n't`, `no`, `never`, `none`, `nor`, `nothing`, `neither`, `cannot`, "no evidence that", "failed to") has scope over the sentence's main proposition or one of its reported results.
  - **Not negation:** "not only … but also"; negation inside a quoted research question that the sentence does not assert; "non-"/"un-" prefixes; `without` describing a group or condition ("students without AI access"); "no" in a group label ("no-AI group"); `little`, `lack of`, `few` (v1.1: lexical negatives are not negators); negation only inside a subordinate purpose clause ("to ensure that it does not ...").
- Both flags may be true. Use `null` (not `false`) when unsure. Null flags are excluded from scoring and counted.
- Flags describe wording. They do **not** judge study quality, and a hedge is not a weakness of the study.

## 8. File format (JSONL, one record per line, UTF-8)

Pass files `pass_a.jsonl` and `pass_b.jsonl`, and the adjudicated `gold.jsonl`, live in `data/annotations/benchmark/` (pilot labels in `dev/`):

```json
{"record_id": "W0000000000", "text_sha256": "<hex of the abstract string>", "text": "<abstract>",
 "title": "<title>", "guidelines": "guidelines-v1.1", "annotator": "A",
 "label_provenance": "AI-assisted reference labels, not human gold (annotator: ..., pass A, YYYY-MM-DD)",
 "entities": [[0, 7, "AI_SYSTEM", "chatgpt"], [19, 33, "POPULATION", "undergraduate_students"]],
 "taxonomy": ["automated_assessment", "academic_integrity"],
 "study_design": "quasi_experimental",
 "sentences": [{"start": 0, "end": 92, "role": "finding", "hedged": false, "negated": false, "direction": "positive"}],
 "notes": "free text; decisions on ambiguous cases"}
```

- `entities`: `[start, end, label, canonical_id]`; the id may be `null`. A record with no entities is `[]`; `null` means the component was not annotated.
- `sentences`: spaCy offsets, sorted and non-overlapping; `direction` only on `finding` sentences; optional `"bad_split": true`.
- `gold.jsonl` drops `annotator` and adds `"annotators": ["A", "B"]` and `"adjudicated": true`.
- `PROVENANCE.json` (one per split) has the form `{"split", "guidelines_version", "components": {"<component>": {"label_provenance": "...", "agreement": {...}, "labels": [...]}}}`. The scorer refuses gold that has no provenance string.
- Abstract text in these files is third-party text (`data/raw/NOTICE-third-party-abstracts.md`). It is kept for evaluation only and never exported in bulk to `site/`.

## 9. Procedure (double pass, ADR-0004)

1. **Pilot.** The pilot annotator(s) label the 10 pilot records (`data/annotations/dev/PILOT.json`; dev split, never benchmark), revise these guidelines, then freeze them (version, date, commit). Pilot labels may be shared with rule authors, because they are dev data. (2026-12-04: pilot run by Validation alone, pass A annotator; labels in `dev/pilot_pass_a.jsonl`. Pass B's annotator reads only these guidelines, not the pilot labels, so that pass B stays independent.)
2. **Pass A and pass B.** These are independent: each annotator is blind to the other pass, to system output and to rule files (§1). The system must not pre-annotate. Each pass covers all 80 benchmark records for every component.
3. **Who.** Validation (`nlp-evaluator`) runs one pass. The other pass is run by an annotator who did **not** write the spec or rules of the component (a human, or an independent AI session that is not Lex, Syntax, Pipeline, Method, Scholar or Evidence). **A spec or rule author is never the sole annotator of a component they specified.**
4. **Agreement, before adjudication.** This is recorded in `agreement.json` and in `PROVENANCE.json`:
   - Cohen's κ with n, p_observed and p_expected for `study_design`, `sentence_roles` and `finding_direction` (on sentences both passes call `finding`);
   - per-category yes/no κ for `taxonomy`;
   - κ for each hedge and negation flag;
   - pairwise span F1, exact and overlap, for `entities`, and id agreement on exact matches.
   No verbal scale ("substantial") is used.
5. **Adjudication.** Every disagreement is resolved by a third party, or by both annotators with a rule written down. Each decision goes in `adjudication_log.jsonl` as `{"record_id", "component", "a", "b", "decision", "reason"}`. A new rule goes in §12.
6. **Freeze gold.** The sha256 of `gold.jsonl` is stored by the scorer in `evaluation.json` (`gold_sha256`).
7. **Human spot-check.** If any pass is AI, a human checks a random subsample. Its size and the human–reference agreement are reported separately.

## 10. Provenance and mandatory disclosure

| Pass | Who | Human or AI | Model / version (if AI) | Date |
|---|---|---|---|---|
| Pilot | Validation (`nlp-evaluator`) | AI | Claude agent session (model id `claude-opus-5-5`) | 2026-12-04 |
| A | Validation (`nlp-evaluator`) | AI | Claude agent session (model id `claude-opus-5-5`) | 2026-12-04 |
| B | Quality (`qa-engineer`) per orchestrator assignment | to be recorded | to be recorded | not yet run (as of pass A) |
| Adjudication | to be assigned | to be recorded | | not yet run |
| Human spot-check | to be assigned | human | — | not yet run (n to be recorded) |

If any pass is AI-generated, every report, `site/data/evaluation.json` and the UI must call the labels **"AI-assisted reference labels, not human gold"**. Agreement between two AI passes is reported as agreement between AI-assisted passes and never as human inter-annotator agreement.

Note for disclosure: the pass A annotator (Validation) also wrote these guidelines and the evaluation code, but none of the rule, pattern, lexicon or classifier specs being evaluated.

## 11. Ethics and handling

- Annotate concepts, not people. No person names are labelled, and nothing is recorded about authors.
- Error examples on the site show short excerpts (the span with about 40 characters of context, or a sentence of at most 240 characters) with the record id and a source link. There are no bulk abstract exports (CLAUDE.md §7).

## 12. Change log

| Date | Version | Change | Reason | Items re-annotated |
|---|---|---|---|---|
| 2026-12-04 | guidelines-v1.0 | Initial version, written before annotation and before rule tuning | ADR-0004 | none (no annotation yet) |
| 2026-12-04 | guidelines-v1.1 | **Spec reconciliation:** design labels set to the 15 ids of `design_rules v1.0` (+ `unclassified`, `unsure`) with the legacy map and new `literature_review`; sentence roles set to the 8 roles of `claim_cues v1.0.0` (adds `recommendation`); new component `finding_direction` (5 labels) on `finding` sentences; taxonomy confirmed as the 18 ids of `taxonomy v1.0` | Method, Evidence and Scholar specs delivered final | none (pass A not started; pilot re-labelled under v1.1) |
| 2026-12-04 | guidelines-v1.1 | **Entity labels aligned with `entity_kinds.json`:** theories/models used as lenses (TAM, UTAUT, TPACK, Activity Theory) → `RESEARCH_METHOD` (v1.0 said `POLICY_FRAMEWORK`); bibliographic databases → `DATASET`; learning analytics → `EDU_TECH`; education-level terms (higher education, HEIs, K-12, school levels) → `POPULATION`; "AI in education"/"AIEd" → `AI_SYSTEM` `ai_in_education` (v1.0 excluded it) | One label per concept id; avoids scoring convention mismatches as errors | none |
| 2026-12-04 | guidelines-v1.1 | **Pilot rules, entities:** bare group nouns annotated as `POPULATION` (not when used as noun modifiers; not "participants"/"respondents"); nationality modifiers excluded; boundary rules 9–14 (product + generic head, "AI" + head noun, data-collection nouns, no verbs, paper-introduced systems, outcome phrases); descriptive statistics, Likert formats and group names excluded from `RESEARCH_METHOD`; acceptance constructs excluded from `LEARNING_OUTCOME`; author-proposed frameworks and generic "policy" excluded from `POLICY_FRAMEWORK`; §3.4 non-English abstracts | Pilot disagreements/ambiguities on 10 dev records (pilot items EJ1444235, W4412361194, W7124175010, W7139954065, W7204479880, W7140224158) | pilot only |
| 2026-12-04 | guidelines-v1.1 | **Pilot rules, documents and sentences:** design rules for unstated assignment, mixed methods, qualitative open-ended questionnaires, system papers, reviews (§5); taxonomy rules for teacher well-being, over-reliance, lesson design, closing policy lines (§4); role rules 2, 3, 5, 6 (§6.2); direction rules (§6.3); `can`, `should`, `little`/`lack of` and purpose-clause negation clarified (§7) | Pilot (pilot items W4415521814, W4320926820, EJ1501927, W7215258612, W7204479880) | pilot only |
