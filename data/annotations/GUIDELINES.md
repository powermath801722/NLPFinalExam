# EDUINTEL annotation guidelines

- **Guideline version:** `guidelines-v1.0` (pre-pilot)
- **Status:** written 2026-12-04, **before** any annotation and before any rule is tuned (ADR-0004). It is frozen after the pilot (§9, step 1). The freeze date and commit go here: `Frozen on: (not yet) · Commit: (not yet)`. Every later change goes in the change log (§12) and is applied to every item already annotated.
- **Owner:** Validation (`nlp-evaluator`).
- **Reviewers:** Method (`methodology-expert`) for study design, Scholar (`academic-research`) for taxonomy, Evidence (`evidence-expert`) for sentence roles and hedge/negation, Syntax (`spacy-expert`) for entity boundaries, Ethics (`research-ethics`) for handling.
- **Examples:** every example in this document is **synthetic**. No benchmark text may ever be copied into this file, into rule files or into lexicons. `tests/benchmarks/test_benchmark_integrity.py` checks the rule files for 12-word overlaps.

## 1. Purpose and scope

These labels are the reference standard for measuring five components. They do not describe what the literature shows.

| Component | Unit | What is labelled |
|---|---|---|
| `entities` | character span in the abstract | 7 custom labels + `ORG` (§3) |
| `taxonomy` | abstract (title + abstract) | 0..18 categories, or `none` (§4) |
| `study_design` | abstract | exactly one design label, `unclassified` or `unsure` (§5) |
| `sentence_roles` | spaCy sentence | one role or `unsure` (§6) |
| `hedge_negation` | spaCy sentence | `hedged` and `negated` flags (§7) |

**Held-out rule.** The benchmark (`data/annotations/benchmark/FROZEN.json`, n = 80) is held out. Nobody who writes patterns, lexicons, design rules, claim cues or taxonomy seed terms reads benchmark abstracts before the system is frozen for a release. The dev sample (`data/annotations/dev/SAMPLE.json`, n = 40) is open to everyone and is where rules are developed and errors are analysed.

## 2. Text, offsets and sample

- **Text.** Annotate the exact `abstract` string of the record in `data/raw/abstracts-<snapshot-date>.json` (snapshot `data/raw/snapshot-2026-12-04.json`). Store its sha256 as `text_sha256`. If the pipeline cleans the text before spaCy, the cleaned string must be identical to this one, or Pipeline must provide an offset map. The scorer refuses a record whose text does not match its hash.
- **Offsets.** All offsets are character offsets into that string, `[start, end)` (end exclusive, 0-based, counted in Python `str` code points). The check is that `text[start:end]` equals the annotated surface text.
- **Sentences.** Sentence units are the spaCy sentence offsets produced by the pipeline (ADR-0002). Annotators do not re-split sentences. If a spaCy sentence is clearly wrong (for example a split after "e.g."), label it as given and add a note `"bad_split": true`.
- **Title.** The taxonomy and study design are judged on the **title + abstract**, because the taxonomy classifier reads both zones (`data/metadata/taxonomy.json`, `decision_rules.text_zones`). Entities and sentences are annotated in the abstract only.
- **Do not use metadata.** Ignore venue, keywords, OpenAlex topics, ERIC descriptors, ERIC publication types and citation counts. The system is scored on text alone, and venue can bias design labels.
- **Sample.** Stratified by publication-year band (2015–2018, 2019–2022, 2023–2026) and source (OpenAlex, ERIC), with proportional allocation and seed 20261204. Only records with a non-empty English abstract that are not retracted are eligible. The split rule is `int(sha256(canonical_id(record_id)), 16) % 10 ∈ {6,7,8,9}` → benchmark, otherwise dev. `canonical_id` strips an `ERIC:` prefix. The ids, seed, snapshot sha256 and sha256 of the sorted id list are in `FROZEN.json`.

## 3. Entities

Annotate **every** mention of the eight labels below. Mark the longest span that names the thing, with no nesting and no overlaps: each character belongs to at most one span. Give each span a canonical id (§3.3).

| Label | Definition | Include | Exclude |
|---|---|---|---|
| `AI_SYSTEM` | An AI technology, model, product or system type used, built, evaluated or discussed | Named products and models (ChatGPT, GPT-4, Gemini, Claude, Copilot, ALEKS, AutoTutor); system types (large language models, intelligent tutoring system, chatbot, AI tutor, automated essay scoring, learning analytics *models*); the generic technology when it names the thing studied ("artificial intelligence", "AI", "generative AI") | "AI" in a field name or venue ("AI in Education society"); "AI literacy" (→ `LEARNING_OUTCOME`); companies (OpenAI, Google → `ORG`) |
| `EDU_TECH` | A non-AI or general educational technology, platform or environment | LMS, MOOC, Moodle, Khan Academy, virtual reality, augmented reality, online learning platform, e-learning, flipped classroom platform | Pedagogies without a technology ("flipped learning" as a method → not annotated); AI systems (→ `AI_SYSTEM`) |
| `RESEARCH_METHOD` | A research design, data-collection method or analysis technique named in the abstract | randomized controlled trial, quasi-experimental design, survey, semi-structured interviews, thematic analysis, meta-analysis, systematic review, PRISMA, ANOVA, structural equation modelling | Generic "study", "research", "analysis", "approach" alone |
| `LEARNING_OUTCOME` | A learner or teacher outcome or construct that is measured or discussed | academic achievement, learning outcomes, writing performance, critical thinking, self-efficacy, motivation, engagement, anxiety, AI literacy, retention | The intervention itself; a test name without the construct ("the post-test" alone) |
| `POPULATION` | The group of people studied or addressed | undergraduates, K-12 students, pre-service teachers, higher education students, EFL learners, adult learners, faculty | Counts and sample sizes ("214", "n = 45" are not part of the span); single named individuals (never annotated) |
| `POLICY_FRAMEWORK` | A named policy, law, regulation, guideline or framework | EU AI Act, GDPR, FERPA, UNESCO guidance on generative AI, an institution's academic integrity policy, TPACK when named as a framework | Theories used only as analytic lenses are still annotated if named as a framework ("TAM", "UTAUT" → yes); generic "policy" alone → no |
| `DATASET` | A named dataset, corpus or benchmark | ASAP essay dataset, PISA data, a named public corpus | "our data", "survey data", "the dataset" without a name |
| `ORG` | A named organisation that is not itself the system or platform | OpenAI, Google, UNESCO, OECD, Ministry of Education, a named university | Products of an organisation (Google Bard → `AI_SYSTEM`); authors' affiliations in a byline (not part of the abstract) |

**`PERSON` is never annotated.** Author and person names are personal data (CLAUDE.md §7), and EDUINTEL does no individual profiling. Predicted `PERSON` spans are not scored. Where the model tags a tool as `PERSON` on gold offsets (for example "GPT-4" → `PERSON`), this appears in the label-confusion table. `GPE`, `DATE`, `CARDINAL` and other OntoNotes labels are not annotated and are not scored.

### 3.1 Boundary rules

1. Exclude determiners, possessive `'s` and surrounding punctuation: "the ChatGPT's" → `ChatGPT`.
2. Include version numbers and hyphenated parts: `GPT-4`, `GPT-4o`, `ChatGPT-4o`, `K-12 students`, `meta-analysis`, `self-efficacy`.
3. Include modifiers that are part of the name or type: `intelligent tutoring system`, `pre-service teachers`, `higher education students`. Exclude evaluative adjectives ("innovative", "novel") and counts ("214 undergraduates" → `undergraduates`).
4. Acronym with expansion: "large language models (LLMs)" gives **two** spans, `large language models` and `LLMs`. The parentheses are excluded.
5. Coordinations: "ChatGPT and Gemini" gives two spans. "primary and secondary students" gives one `POPULATION` span covering the whole phrase, because the head is shared.
6. Nested candidates: take the longest span of a single label. "ChatGPT-based writing feedback" → `ChatGPT` (`AI_SYSTEM`). "writing feedback" is not an outcome here.
7. Where a word fits two labels, `AI_SYSTEM` beats `EDU_TECH`, and a product beats `ORG`.
8. Ambiguous names (Claude, Gemini, Copilot, Bard): annotate them only when the context is an AI system.

### 3.2 Synthetic examples

- "In a randomized controlled trial, 214 undergraduates used ChatGPT-4o for feedback." → `randomized controlled trial` RESEARCH_METHOD `rct`; `undergraduates` POPULATION `undergraduate_students`; `ChatGPT-4o` AI_SYSTEM `gpt_4o`.
- "Teachers' views on the EU AI Act were explored through semi-structured interviews." → `Teachers` POPULATION; `EU AI Act` POLICY_FRAMEWORK; `semi-structured interviews` RESEARCH_METHOD.
- Negative: "This study analyses data." → no spans.

### 3.3 Canonical ids

- An id is a lower-case snake_case concept key (ADR-0002 §3), for example `chatgpt`, `gpt_4`, `k12_students`, `rct`.
- Use the id from `nlp/patterns/entity_kinds.json` when the concept exists there. The annotator may read that **id list**, but must not read the pattern file while annotating, so that annotation is not anchored on the system. Otherwise write a new id and prefix it `new:` (for example `new:padlet`).
- Ids are scored separately, as agreement among exact-match spans (`canonical_id_agreement`). Span P/R/F1 does not depend on ids.

## 4. Taxonomy (multi-label)

- **Labels:** the 18 category ids of `data/metadata/taxonomy.json` v1.0 (2026-12-04), plus `none`. The definitions, include rules, exclude rules and ambiguous cases in that file are part of these guidelines. Annotators read the definitions; they do not read `seed_terms` while annotating.
- **Rule:** assign every category that the record **studies or explicitly discusses** (the taxonomy's own wording). A passing mention in the background or in future-work sentences does not count. There is no maximum number of categories. If no category applies, the label is `["none"]`. `none` is never combined with another label.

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

- **Labels:** the 14 design ids of `data/metadata/design_rules.json`, plus `unclassified` and `unsure`. Until Method delivers that file, the ids are those of the `study-design-classification` skill's `design-cues.json`: `rct`, `quasi_experimental`, `observational_correlational`, `survey`, `qualitative`, `mixed_methods`, `case_study`, `design_based_research`, `system_development_evaluation`, `systematic_review`, `meta_analysis`, `scoping_bibliometric_review`, `conceptual_theoretical`, `position_commentary`. The id list must be identical to `design_rules.json` at freeze, and any difference is recorded in §12.
- Label the design **as stated or clearly described in the title + abstract**. Never infer a design from the topic (for example ChatGPT → survey).
- **One label.** When several designs are present, choose the one that describes the study as a whole: a review that summarises RCTs is `systematic_review` or `meta_analysis`, not `rct`. A study with explicit quantitative and qualitative strands is `mixed_methods`. If the record is still ambiguous, apply the precedence order of `design_rules.json` and write a note.
- `unclassified`: the abstract does not state or describe a design. This is a valid gold class, and the system is expected to abstain here.
- `unsure`: the annotator cannot decide between named designs. `unsure` items are adjudicated. If they remain `unsure`, they are excluded from scoring and their number is reported.
- **Traps:** "random sample" or "randomly selected" is not an RCT. "Theoretical framework" does not make a study conceptual. "Future RCTs are needed" is not an RCT. A system paper that reports accuracy or F1 is `system_development_evaluation`, not evidence of a learning effect.

## 6. Sentence roles (one per spaCy sentence)

| Role | Definition | Synthetic example |
|---|---|---|
| `background` | Context, prior work, problem statement | "Generative AI tools are spreading rapidly in universities." |
| `objective` | Aim, research question, purpose | "This study examines how students use AI feedback." |
| `method` | Design, participants, materials, procedure, analysis | "Data from 120 students were analysed with ANOVA." |
| `finding` | A result the authors report from **their** data or review | "The treatment group scored higher on the post-test." |
| `interpretation` | Authors' meaning, implication or recommendation drawn from results | "These results suggest AI feedback can support revision." |
| `limitation` | A stated limitation of the study | "The sample was limited to one university." |
| `future_work` | Calls for further research | "Longitudinal studies are needed." |

- If a sentence has two roles, choose the **main clause's** role ("Although the sample was small, scores improved" → `finding`).
- A result in a review ("Most included studies reported gains") is a `finding` of the review.
- Use `unsure` when no role fits. It is excluded from scoring and counted.

## 7. Hedge and negation flags (per sentence)

- **`hedged: true`** when the sentence contains a cue that lowers the authors' commitment to a proposition. Such cues are modal verbs (may, might, could), epistemic verbs (suggest, appear, seem, indicate), adverbs or adjectives (possibly, likely, potential **as an adjective**), and approximators (to some extent). These categories are inspired by Hyland (1996, https://doi.org/10.1093/applin/17.4.433); they are not his published inventory.
  - **Not hedges:** procedural "may" ("participants may withdraw"); the noun "potential" ("the potential of AI"); "May" the month; "suggest" in a method sentence ("participants suggested topics").
- **`negated: true`** when a negator (not, n't, no, never, none, nor, nothing, neither, without, cannot, "no evidence that", "failed to") has scope over the sentence's proposition or finding.
  - **Not negation:** "not only … but also"; negation inside a quoted research question that the sentence does not assert; "non-" or "un-" prefixes ("non-native speakers").
- Both flags may be true. Use `null` (not `false`) when unsure. Null flags are excluded from scoring and counted.
- Flags describe wording. They do **not** judge study quality, and a hedge is not a weakness of the study.

## 8. File format (JSONL, one record per line, UTF-8)

Pass files `pass_a.jsonl` and `pass_b.jsonl`, and the adjudicated `gold.jsonl`, live in `data/annotations/benchmark/` (or `dev/`):

```json
{"record_id": "W0000000000", "text_sha256": "<hex of the abstract string>", "text": "<abstract>",
 "title": "<title>", "guidelines": "guidelines-v1.0", "annotator": "A",
 "entities": [[0, 7, "AI_SYSTEM", "chatgpt"], [19, 33, "POPULATION", "undergraduate_students"]],
 "taxonomy": ["automated_assessment", "academic_integrity"],
 "study_design": "quasi_experimental",
 "sentences": [{"start": 0, "end": 92, "role": "method", "hedged": false, "negated": false}],
 "notes": "free text; decisions on ambiguous cases"}
```

- `entities`: `[start, end, label, canonical_id]`; the id may be `null`. A record with no entities is `[]`; `null` means the component was not annotated.
- `sentences`: spaCy offsets, sorted and non-overlapping.
- `gold.jsonl` drops `annotator` and adds `"annotators": ["A", "B"]` and `"adjudicated": true`.
- `PROVENANCE.json` (one per split) has the form `{"split", "guidelines_version", "components": {"<component>": {"label_provenance": "...", "agreement": {...}, "labels": [...]}}}`. The scorer refuses gold that has no provenance string.
- Abstract text in these files is third-party text (`data/raw/NOTICE-third-party-abstracts.md`). It is kept for evaluation only and never exported in bulk to `site/`.

## 9. Procedure (double pass, ADR-0004)

1. **Pilot.** Both annotators label the 10 pilot records (`data/annotations/dev/PILOT.json`; dev split, never benchmark). They compare labels and revise these guidelines, then freeze them (version, date, commit). Pilot labels may be shared with rule authors, because they are dev data.
2. **Pass A and pass B.** These are independent: each annotator is blind to the other pass, to system output and to rule files. The system must not pre-annotate. Each pass covers all 80 benchmark records for every component.
3. **Who.** Validation (`nlp-evaluator`) runs one pass. The other pass is run by an annotator who did **not** write the spec or rules of the component (a human, or an independent AI session that is not Lex, Syntax, Pipeline, Method, Scholar or Evidence). **A spec or rule author is never the sole annotator of a component they specified.**
4. **Agreement, before adjudication.** This is recorded in `agreement.json` and in `PROVENANCE.json`:
   - Cohen's κ with n, p_observed and p_expected for `study_design` and `sentence_roles`;
   - per-category yes/no κ for `taxonomy`;
   - κ for each hedge and negation flag;
   - pairwise span F1, exact and overlap, for `entities`.
   No verbal scale ("substantial") is used.
5. **Adjudication.** Every disagreement is resolved by a third party, or by both annotators with a rule written down. Each decision goes in `adjudication_log.jsonl` as `{"record_id", "component", "a", "b", "decision", "reason"}`. A new rule goes in §12.
6. **Freeze gold.** The sha256 of `gold.jsonl` is stored by the scorer in `evaluation.json` (`gold_sha256`).
7. **Human spot-check.** If any pass is AI, a human checks a random subsample. Its size and the human–reference agreement are reported separately.

## 10. Provenance and mandatory disclosure

| Pass | Who | Human or AI | Model / version (if AI) | Date |
|---|---|---|---|---|
| A | Validation (`nlp-evaluator`) | AI | Claude agent session; exact model id recorded at annotation time | not yet run |
| B | to be assigned (not a spec/rule author) | to be recorded | to be recorded | not yet run |
| Adjudication | to be assigned | to be recorded | | not yet run |
| Human spot-check | to be assigned | human | — | not yet run (n to be recorded) |

If any pass is AI-generated, every report, `site/data/evaluation.json` and the UI must call the labels **"AI-assisted reference labels, not human gold"**. Agreement between two AI passes is reported as agreement between AI-assisted passes and never as human inter-annotator agreement.

## 11. Ethics and handling

- Annotate concepts, not people. No person names are labelled, and nothing is recorded about authors.
- Error examples on the site show short excerpts (the span with about 40 characters of context, or a sentence of at most 240 characters) with the record id and a source link. There are no bulk abstract exports (CLAUDE.md §7).

## 12. Change log

| Date | Version | Change | Reason | Items re-annotated |
|---|---|---|---|---|
| 2026-12-04 | guidelines-v1.0 | Initial version, written before annotation and before rule tuning | ADR-0004 | none (no annotation yet) |
