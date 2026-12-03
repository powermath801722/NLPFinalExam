---
name: nlp-evaluation-metrics
description: Measure how well EDUINTEL's NLP components work on a held-out benchmark - span-level and class-level precision, recall and F1, micro and macro averages, confusion matrices, Cohen's kappa, bootstrap confidence intervals, and error analysis - and report n, metric definitions and AI-assisted label disclosure. Use when writing nlp/evaluation/, tests/benchmarks, reports/nlp-evaluation.md or site/data/evaluation.json, when scoring entities, study designs, taxonomy labels, hedges or claims, or whenever an accuracy number is about to be quoted.
---

# NLP Evaluation Metrics

## Purpose
Replace assumptions with measurements: every number shown about EDUINTEL's NLP comes from a held-out benchmark, carries its n and definition, and is accompanied by its errors.

## When to use / when not to
- Use: entity scoring (7 custom labels + ORG/GPE/PERSON), study-design and taxonomy classification, hedge/claim sentence tags, before/after comparisons for rule changes.
- Not for: VADER accuracy (VADER is reported as a distribution and its agreement with human tone labels is a limitation, not a score); collocations (face-validity review); writing guidelines and running annotation passes (`annotation-protocols`).

## Procedure
1. **Split**: a development sample for writing patterns/lexicons and a separate **held-out benchmark of 60-100 abstracts**, stratified by year and source, frozen before rules are tuned.
2. **Gold**: JSONL with character-offset spans and document labels (`data/annotations/`); record for each label set whether it is human, AI-assisted, or human-checked AI-assisted.
3. **Score entities** with spaCy: `Example.from_dict(pred_doc, {"entities": [(start, end, label), ...]})` then `Scorer.score_spans(examples, "ents")` (exact match; gives `ents_p/r/f` and `ents_per_type`). Also report a lenient overlap match with `metrics.py`.
4. **Score classifiers** with `classification_prf` (per class, macro F1, accuracy) and `confusion_matrix`; for multi-label taxonomies compute per-label P/R/F1, micro and macro (and Hamming loss).
5. **Uncertainty**: bootstrap 95% CIs by resampling **documents** (`bootstrap_ci`, fixed seed); with 60-100 abstracts intervals are wide, so print them.
6. **Error analysis**: store up to 20 false positives and 20 false negatives per label with text and record id; show them on the Validation page.
7. **Report**: n (documents, gold spans), metric definition, matching mode, label provenance, date, versions; if the benchmark was used to change a rule, report before and after and say "used once for tuning".

## EDUINTEL conventions
- Modules: `nlp/evaluation/score_entities.py` (spaCy `Scorer`), `score_classification.py` and `agreement.py` (plain Python, see [metrics.py](metrics.py)); tests in `tests/benchmarks/`.
- Outputs: `reports/nlp-evaluation.md` and `site/data/evaluation.json`; the app reads numbers only from that JSON.
- `evaluation.json` entry: `{"component": "entities", "system": "sm+ruler_before_ner", "n_docs": null, "n_gold_spans": null, "match": "exact", "overall": {"p", "r", "f", "tp", "fp", "fn"}, "per_label": {...}, "ci95": {"f": [lo, hi], "method": "percentile bootstrap over documents", "n_boot": 1000, "seed": 13}, "labels_provenance": "AI-assisted reference labels, not human gold; human spot-check n=20", "benchmark_used_for_tuning": false, "versions": {...}}` (shape only; numbers come from the run).

## Tested code
`metrics.py` in this directory is dependency-free; `python metrics.py` runs its self-tests (class P/R/F1, confusion matrix, kappa on a textbook 2x2 case: p_o 0.70, p_e 0.50, kappa 0.40, exact vs overlap spans, seeded bootstrap). Its exact span mode agrees with spaCy's `Scorer` on the case below.
```python
import sys, spacy
sys.path.insert(0, ".claude/skills/nlp-evaluation-metrics")   # run from the repo root
from metrics import span_prf, classification_prf, bootstrap_ci
from spacy.training import Example
from spacy.scorer import Scorer

nlp = spacy.blank("en")
pred = nlp("ChatGPT helped 214 undergraduates in Ohio.")
pred.ents = [pred.char_span(0, 7, label="AI_SYSTEM"), pred.char_span(15, 33, label="POPULATION"),
             pred.char_span(37, 41, label="GPE")]
gold = {"entities": [(0, 7, "AI_SYSTEM"), (19, 33, "POPULATION")]}
s = Scorer.score_spans([Example.from_dict(pred, gold)], "ents")
print(round(s["ents_p"], 4), s["ents_r"], round(s["ents_f"], 4))            # 0.3333 0.5 0.4
pred_spans = [[(e.start_char, e.end_char, e.label_) for e in pred.ents]]
print(span_prf([gold["entities"]], pred_spans, "exact")["overall"]["f"])    # 0.4
print(span_prf([gold["entities"]], pred_spans, "overlap")["overall"]["f"])  # 0.8

g = ["rct", "survey", "survey", "qual", "rct", "survey"]
p = ["rct", "survey", "qual", "qual", "survey", "survey"]
print(classification_prf(g, p)["macro_f"])
acc = lambda pairs: sum(x == y for x, y in pairs) / len(pairs)
print(bootstrap_ci(list(zip(g, p)), acc, n_boot=500))
```
"Ohio" (GPE) counts as a false positive only because the gold set did not annotate GPE: decide up front which labels the gold covers and restrict scoring to them.

## Quality checklist
- [ ] Benchmark held out from all pattern, lexicon and threshold development (documented dates/commits).
- [ ] Every metric has n, definition, match mode and CI (or "n too small for CI").
- [ ] Label provenance disclosed; AI-assisted labels called "AI-assisted reference labels, not human gold".
- [ ] Before/after reported for any change made after looking at benchmark errors.
- [ ] Error examples published with record ids; no metric rounded up or quoted without its JSON source.
- [ ] Published spaCy OntoNotes scores never presented as EDUINTEL accuracy.

## Common pitfalls
- **Circular evaluation**: the spaCy research demo scored F 0.86 with the ruler vs 0.16 without, on 4 sentences the patterns were written from. That proves the code path, not performance.
- Exact match punishes boundary disagreements ("Khan Academy's" vs "Khan Academy"); report overlap as a second view, never instead.
- Unannotated label types become false positives (CARDINAL/DATE in the demo).
- Macro-F1 over rare classes (RCT, DBR, meta-analysis) is unstable at n = 60-100; show per-class support.
- Bootstrapping spans or sentences instead of documents understates uncertainty (they are not independent).
- Agreement between two model passes is not human inter-annotator agreement.
- `en_core_web_sm` ents_F 0.8433 is an OntoNotes figure and does not transfer to abstracts.

## Who holds this skill
- Expert: Validation (`nlp-evaluator`).
- Working: Lex (`nltk-expert`), Syntax (`spacy-expert`), Method (`methodology-expert`), Quality (`qa-engineer`).

## References
- `docs/evaluation-and-benchmarks.md` (all sections); `docs/spacy-research.md` §2.13 and Evaluation plan; `docs/nltk-research.md` Evaluation plan.
- `knowledge/nlp-evaluator/` (when present).
- spaCy Scorer: https://spacy.io/api/scorer · Example: https://spacy.io/api/example · Cohen 1960: https://doi.org/10.1177/001316446002000104 (verified 2026-12-03 per `docs/evaluation-and-benchmarks.md`).
