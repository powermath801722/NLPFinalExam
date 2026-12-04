# EDUINTEL annotation guidelines — TEMPLATE

> Copy to `data/annotations/GUIDELINES.md`, fill every `TODO`, and freeze it (commit hash + date) **before** the first annotation pass. Changes after pass 1 go in the change log at the bottom, with the reason, and are applied to all items.

- Guideline version: `TODO (e.g. guidelines-v1.0)` · Frozen on: `TODO date` · Commit: `TODO`
- Owner: Validation (`nlp-evaluator`) · Reviewers: Method (`methodology-expert`), Scholar (`academic-research`), Evidence (`evidence-expert`), Ethics (`research-ethics`)

## 1. Purpose and scope
- What will be scored with these labels: `TODO (entities / study design / taxonomy dimensions / hedge-booster sentences / claim sentences)`.
- The benchmark is **held out**: nobody who writes patterns, lexicons or rules reads these items before the system is frozen.
- Unit of annotation: `TODO (character-offset span / sentence / abstract)`.

## 2. Sample
- Size: `TODO (60-100 abstracts for the benchmark; ~300 sentences for sentence-level tags)`.
- Sampling: stratified by `TODO (publication year band, source OpenAlex/ERIC)`, random seed `TODO`, drawn from snapshot `data/raw/snapshot-TODO.json`.
- Exclusions: records excluded by the pipeline (non-English, no abstract, retracted) are not sampled.
- Item list file: `data/annotations/benchmark/FROZEN.json` (ids + seed + snapshot hash + sha256 of the frozen set; ADR-0004).

## 3. Label definitions
For each label: definition, include, exclude, boundary rule, 2 positive and 2 negative examples (synthetic or quoted with record id).

| Label | Definition | Include | Exclude | Boundary rule |
|---|---|---|---|---|
| AI_SYSTEM | TODO | named tools (ChatGPT, GPT-4), generic system types (intelligent tutoring system) | "AI" alone as a field name? TODO decide | no determiners; include version numbers ("GPT-4") |
| EDU_TECH | TODO | | | |
| RESEARCH_METHOD | TODO | | | |
| LEARNING_OUTCOME | TODO | | | |
| POPULATION | TODO | | | include grade/level words ("K-12", "undergraduates") |
| POLICY_FRAMEWORK | TODO | | | full title ("EU AI Act") |
| DATASET | TODO | | | |

Sentence/document tags (if in scope): hedge, booster, negated finding, finding / interpretation / limitation / future work, study design (with "unclassified" allowed). Always allow **"unsure"**, and never force a label.

## 4. Boundary and ambiguity rules
- Possessives: exclude `'s` ("Khan Academy", not "Khan Academy's").
- Hyphenated terms are one span ("meta-analysis", "self-efficacy").
- Nested mentions: annotate the longest span of the target label; TODO policy for overlaps across labels.
- Ambiguous names (Claude, Gemini, Copilot): label only when the context is an AI system.
- Hedges: "may" in a procedure sentence ("participants may withdraw") is not a hedge on a claim; "potential" as a noun is not a hedge.
- Negation: "not only" is not negation; "no significant difference" is a negated finding.
- TODO: add every ambiguous case discovered in the pilot.

## 5. Procedure
1. Pilot: both annotators label `TODO (10)` items not in the benchmark; discuss; update this document; freeze.
2. Pass A and pass B: independent, blind to each other and to system output.
3. Agreement: Cohen's kappa for document/sentence labels; pairwise span F1 (exact and overlap) for spans; report n.
4. Adjudication: a third person (or both annotators together) resolves disagreements; record the decision and rule.
5. Final gold: `data/annotations/gold.jsonl` with `{"id", "text_hash", "spans": [[start, end, label]], "labels": {...}, "annotators": [...], "adjudicated": true}`.

## 6. Annotator provenance (mandatory disclosure)
| Pass | Who | Human or AI | Model / version (if AI) | Date |
|---|---|---|---|---|
| A | TODO | TODO | TODO | TODO |
| B | TODO | TODO | TODO | TODO |
| Adjudication | TODO | TODO | | TODO |
| Human spot-check | TODO | human | — | TODO (n = TODO items) |

If any pass is AI-generated, the evaluation report and `site/data/evaluation.json` must call the result **"AI-assisted reference labels, not human gold"**, and agreement between two model passes must not be described as human inter-annotator agreement.

## 7. Ethics and handling
- Abstracts are third-party text: keep them in the repo only as needed for evaluation, with record ids and source links; do not redistribute beyond what the licensing review allows.
- No annotation of authors or individuals.

## 8. Change log
| Date | Version | Change | Reason | Items re-annotated |
|---|---|---|---|---|
| TODO | | | | |
