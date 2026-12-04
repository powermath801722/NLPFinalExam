---
name: annotation-protocols
description: Plan and run EDUINTEL's annotation work - written guidelines frozen before annotating, a stratified held-out gold sample of 60-100 abstracts, independent double passes, agreement (Cohen's kappa, span F1), adjudication, JSONL gold files with character offsets, and mandatory disclosure of whether labels are human or AI-assisted. Use when creating data/annotations/, drafting GUIDELINES.md, sampling a benchmark, using Claude or any model to pre-label or annotate, computing inter-annotator agreement, or writing the provenance text for the Validation page.
---

# Annotation Protocols

## Purpose
Produce reference labels that are trustworthy enough to evaluate the NLP layer against, and describe exactly how they were made, so nobody mistakes AI-assisted labels or a tuned-on sample for independent human gold.

## When to use / when not to
- Use: any new gold set (entities, study design, taxonomy, hedges, claims), guideline revisions, agreement reporting, provenance statements.
- Not for: computing system metrics (`nlp-evaluation-metrics`), designing the taxonomy itself (`research-taxonomy-design`), or labelling data used to write rules (that is the development sample, kept separate).

## Procedure
1. **Write guidelines first** from [guidelines-template.md](guidelines-template.md) into `data/annotations/GUIDELINES.md`: definitions, include/exclude, boundary rules, ambiguous cases, examples, "unsure" option. Pilot on 10 non-benchmark items, revise, then freeze (version, date, commit).
2. **Sample**: stratified by year band and source with a recorded seed and snapshot hash; 60-100 abstracts for documents/spans, ~300 sentences for sentence tags. Store ids and the sha256 hash in `data/annotations/benchmark/FROZEN.json` before any rule tuning (ADR-0004); the dev sample lives in `data/annotations/dev/` and must be disjoint.
3. **Hold out**: benchmark items are invisible to whoever writes patterns, lexicons and rules until the system is frozen.
4. **Two independent passes**, blind to each other and to system output.
5. **Agreement**: Cohen's kappa for categorical labels (with n and observed/expected agreement), pairwise span F1 (exact and overlap) for spans. Use `cohen_kappa` and `span_prf` from `.claude/skills/nlp-evaluation-metrics/metrics.py`.
6. **Adjudicate** every disagreement; record the decision and add any new rule to the guideline change log.
7. **Disclose provenance**: who did each pass (human or AI, model and version), human spot-check size, and whether the benchmark was ever used for tuning.

## EDUINTEL conventions
- Files: `data/annotations/GUIDELINES.md`, `dev/`, `benchmark/FROZEN.json`, `pass_a.jsonl`, `pass_b.jsonl`, `gold.jsonl`, `agreement.json`, `adjudication_log.jsonl`.
- Gold line: `{"id": "W...", "text_hash": "sha256:...", "spans": [[0, 7, "AI_SYSTEM"]], "labels": {"design": "survey"}, "annotators": ["A", "B"], "adjudicated": true}`; offsets index the exact cleaned text the pipeline uses (hash it).
- `agreement.json`: `{"task": "design", "n": 80, "kappa": ..., "p_observed": ..., "p_expected": ..., "annotators": {"A": "human", "B": "AI-assisted (model, version)"}, "label_provenance": "..."}`.
- Required wording when any pass is AI: **"AI-assisted reference labels, not human gold"**.

## Tested code
```python
import sys
sys.path.insert(0, ".claude/skills/nlp-evaluation-metrics")   # run from the repo root
from metrics import cohen_kappa, span_prf

pass_a = ["survey", "rct", "qual", "survey", "unsure", "review", "survey", "quasi"]
pass_b = ["survey", "quasi", "qual", "survey", "survey", "review", "mixed", "quasi"]
print(cohen_kappa(pass_a, pass_b))   # n=8, p_observed=0.625, kappa reported with p_expected

spans_a = [[(0, 7, "AI_SYSTEM"), (19, 33, "POPULATION")]]
spans_b = [[(0, 7, "AI_SYSTEM"), (15, 33, "POPULATION")]]       # boundary disagreement
print(span_prf(spans_a, spans_b, "exact")["overall"]["f"],
      span_prf(spans_a, spans_b, "overlap")["overall"]["f"])    # 0.5 1.0

disagreements = [(i, a, b) for i, (a, b) in enumerate(zip(pass_a, pass_b)) if a != b]
print(disagreements)                                            # the adjudication queue
```
Span F1 between annotators is symmetric (swapping A and B swaps P and R but F1 is unchanged), so it is a valid agreement measure for spans where kappa is ill-defined.

## Quality checklist
- [ ] Guidelines frozen before pass 1; every later change logged with re-annotation.
- [ ] Benchmark ids, seed and snapshot hash committed; benchmark absent from rule development.
- [ ] Two independent passes; agreement reported with n, before adjudication.
- [ ] Adjudication log complete; gold offsets verified against the hashed text.
- [ ] Provenance table filled; AI-assisted labels disclosed with the exact wording; human spot-check size stated.
- [ ] Ethics: no annotation of individuals; abstracts handled under the licensing review.

## Common pitfalls
- **Calling AI-assisted labels "gold"** or reporting two model passes' kappa as inter-annotator agreement: forbidden by project rule.
- Writing patterns while looking at benchmark abstracts (circular; the spaCy demo's F 0.86 on its own 4 sentences is the cautionary example).
- Offsets computed on a different text version (pre-cleaning, inverted-index rebuild with different spacing) silently corrupt span scores.
- Kappa is low for rare categories even when raw agreement is high; always print p_observed and p_expected alongside.
- Study design from abstracts alone is uncertain even for experts; allow "unclassified"/"unsure" rather than forcing a label.
- Boundary rules left implicit ("Khan Academy's") make exact-match agreement look worse than real disagreement.

## Who holds this skill
- Expert: Validation (`nlp-evaluator`).
- Working: Method (`methodology-expert`), Scholar (`academic-research`), Evidence (`evidence-expert`), Ethics (`research-ethics`).

## References
- `docs/evaluation-and-benchmarks.md` §2.2–2.3, §5; `docs/research-methodology.md` (design labels, abstention); `docs/ethics-and-responsible-research.md` (handling third-party abstracts).
- `knowledge/nlp-evaluator/`, `knowledge/methodology-expert/` (when present).
- Cohen 1960: https://doi.org/10.1177/001316446002000104 · spaCy training data / Example format: https://spacy.io/api/example (verified 2026-12-03 per `docs/evaluation-and-benchmarks.md`).
