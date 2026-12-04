---
name: study-design-classification
description: Classify the study design of AI-in-education abstracts (RCT, quasi-experimental, observational, survey, qualitative, mixed methods, case study, design-based research, system evaluation, systematic/scoping review, meta-analysis, conceptual, position) with cue lexicons, precedence rules, negation/scope handling, confidence levels and abstention. Use when building or reviewing nlp/classification design rules, labelling gold abstracts for design, explaining a design badge, or deciding whether a paper is experimental. Never label from a single keyword when context is needed; 'unclassified' is a valid output.
---

# Study Design Classification

## Purpose

Give every EDUINTEL record a **descriptive** design facet, with the cue spans that justify it, a confidence level, and the right to abstain. Design feeds the evidence profile, the gap matrix and the "causal wording in a non-experimental design" flag. It is **not** a quality ranking. The effectiveness hierarchy (meta-analysis > RCT > ... ) applies only to causal questions. For experience, implementation or ethics questions, qualitative and conceptual work is the appropriate evidence.

## When to use / when not to

Use it when:
- writing or changing the rules in `nlp/classification/study_design.py` or the spec `data/metadata/design_rules.json` (Method writes it; Pipeline implements it, ADR-0004);
- annotating or adjudicating the design gold set in `data/annotations/`;
- writing UI copy for design badges or the "Why this label?" explainer;
- someone asks "is this paper an experiment?".

Do not use it for:
- judging risk of bias or certainty. That cannot be done from abstracts (see `evidence-appraisal`);
- ERIC `publicationtype` or OpenAlex `study_designs`. These are weak, unvalidated source signals. Store them as `publication_types` / `study_designs_source`, never as EDUINTEL's label.

## Procedure

1. **Load the lexicon** from [design-cues.json](design-cues.json) (14 labels, explicit and indirect cues, counter-cues, precedence, confidence rules). Copy it to `data/metadata/design_rules.json` (ADR-0004) with a version string such as `design_rules v1.0`, and bump the version on any change.
2. **Match on context, not keywords.** Use spaCy `PhraseMatcher(attr="LOWER")` for phrases and `Matcher` on lemmas for variants ("randomly assigned/allocated"). Keep the sentence index and character offsets of each match.
3. **Cancel cues:**
   - a counter-cue overlaps or co-occurs in the sentence ("random sample", "randomly selected", "qualitative feedback", "theoretical framework guided");
   - the cue head has a spaCy `neg` child, or the cue sits in "no control group" / "non-randomized";
   - the sentence is future or previous-work scope ("future randomized trials are needed", "unlike previous RCTs", "should", "need", "previous studies").
4. **Score each label.** high = at least one surviving explicit cue; medium = two or more distinct surviving indirect cues; low = exactly one indirect cue; otherwise no label. A single indirect keyword ("framework", "experiment", "survey", "accuracy") **never** yields more than low.
5. **Resolve multi-label output.** Keep all labels in `design_labels`, display the highest-precedence label as `design_primary`, and report the primary label's confidence. Precedence: meta-analysis > systematic review > scoping/bibliometric > RCT > quasi-experimental > mixed > correlational/survey > qualitative > case > DBR > technical > conceptual > position.
6. **Abstain.** No surviving cue → `design_primary: "unclassified"`, `design_confidence: "unclassified"`. Never fill the gap by guessing from topic words (e.g. "ChatGPT" → survey).
7. **Derive the paradigm** (quantitative / qualitative / mixed / secondary / technical / non-empirical) from `paradigm_map` as a separate facet.
8. **Evaluate** on the held-out gold sample (60–100 abstracts for the benchmark; 150–200 stratified by predicted label is the methodology target): per-class P/R/F1, confusion matrix, Cohen's kappa between annotators. Validation scores the design labels into `site/data/evaluation.json` (component `study_design`; ADR-0004, CLAUDE.md §9). If it is missing, the UI must show "Accuracy not yet evaluated". AI-assisted labels are disclosed and never called human gold.

## EDUINTEL conventions

Per-record output (in the processed record and in `site/data/records/*.json`):

```json
{"design_labels": ["quasi_experimental", "survey"],
 "design_primary": "quasi_experimental",
 "design_confidence": "medium",
 "design_cues": [
   {"label": "quasi_experimental", "text": "experimental and control groups", "sent": 2, "start": 311, "end": 342, "rule": "DESIGN_QE_INDIRECT"},
   {"label": "quasi_experimental", "text": "pretest-posttest", "sent": 2, "start": 280, "end": 296, "rule": "DESIGN_QE_INDIRECT"}],
 "design_paradigm": "quantitative",
 "design_rules_version": "design_rules v1.0"}
```

- Label ids are the keys of `labels` in `design-cues.json`; display names come from `display`.
- Low-confidence labels render as an outline badge, high/medium as filled; "unclassified" is shown, not hidden.
- The design-cue JSON is exported to `site/data/` so the in-browser analyser applies the same rules with a JS matcher. It is labelled as rule matching, not the spaCy model.
- The schema has **no** `quality_score`, `risk_of_bias`, `certainty` or `effect_size` field.

## Quality checklist

- [ ] Every label has at least one stored cue span with offsets and rule id.
- [ ] Negation and future-scope test cases pass ("no control group", "future RCTs are needed", "a random sample of 300 students").
- [ ] "Unclassified" share is reported, not minimised by loosening rules.
- [ ] Precedence is applied only for display; all labels are stored.
- [ ] Per-class metrics published with n per class; rare classes (RCT, DBR, meta-analysis) flagged when n < 10.
- [ ] Lexicon version is stamped in the output and in `site/data/build_info.json`.

## Common pitfalls

- "random sample" or "randomly selected" read as an RCT.
- "framework" read as conceptual when it is the theoretical framework of an empirical survey.
- System papers reporting accuracy/F1 read as evidence of learning effects.
- Highly cited position papers (Kasneci et al. 2023) counted as empirical evidence.
- Reviews that cite RCTs ("of the 40 RCTs included") labelled as RCTs. Precedence fixes this only if the review cue is detected.
- Structured abstracts make cues easier to find than unstructured ones; confidence differs by venue, which is a measurement bias to report.

## Who holds this skill

- ★ Expert: **Method** (`methodology-expert`), who owns the taxonomy, cues and precedence.
- ○ Working: **Evidence** (`evidence-expert`), **Syntax** (`spacy-expert`, matcher and dependency negation), **Validation** (`nlp-evaluator`, gold set and metrics), **Pipeline** (`pipeline-engineer`, implements `nlp/classification/study_design.py`).

## Additional resources

- [design-cues.json](design-cues.json): labels, explicit/indirect cues, counter-cues, precedence, confidence and scope rules, paradigm map.

## References

- `docs/research-methodology.md` §2.7 (taxonomy, cues, rules), §2.8 (qualitative vs quantitative), §2.9 (causal wording flag), §4.7
- `docs/advanced-nlp-methods.md` §2.11 (rule-based V1; supervised is future work)
- `docs/academic-datasets.md` §3.8 (source design tags are weak signals)
- `docs/evaluation-and-benchmarks.md`
- `knowledge/methodology-expert/`, `knowledge/spacy-expert/`, `knowledge/nlp-evaluator/`
- spaCy rule-based matching: https://spacy.io/usage/rule-based-matching
- Cochrane Handbook ch. 14 (why design is not certainty): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14
