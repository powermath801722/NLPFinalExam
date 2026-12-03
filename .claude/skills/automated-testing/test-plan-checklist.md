# EDUINTEL test plan checklist

Use per module or per change. Tick only what you actually ran.

## Unit (`tests/unit/`)

- [ ] `nlp/nltk_layer.py`: tokens and FreqDist on a fixed sentence; stopword list includes the domain extension; collocations respect the frequency floor; lexical diversity (TTR/MATTR/MTLD) on a known text; VADER is sentence-level only.
- [ ] Hedging/negation: "may", "suggests", "appears to" → hedge; "did not", "no significant" → negation with scope; boosters ("clearly", "demonstrates") detected; hedges are not stripped by preprocessing.
- [ ] `nlp/spacy_layer.py`: EntityRuler is placed before `ner`; matching is case-insensitive (LOWER); canonical ids (e.g. "ChatGPT", "chatgpt" → same id); "GPT-4" not tagged PERSON after the ruler; sentence split survives "et al." and "e.g.".
- [ ] `nlp/classification/`: study-design precedence rules (meta-analysis beats RCT mention in a review); abstention returns "unclassified" with low confidence; causal vs. correlational cues.
- [ ] `nlp/advanced/`: TF-IDF/NMF with fixed `random_state` give stable top terms; trend normalisation handles a partial current year; gap cells below threshold are labelled "potential gap requiring human verification".
- [ ] `pipeline/acquisition/` helpers (no network): abstract reconstruction from `abstract_inverted_index`; DOI normalisation; dedup by DOI then title+year (±1); retracted records excluded and counted; API keys never written to saved URLs.

## Integration (`tests/integration/`)

- [ ] Build on `tests/fixtures/mini_snapshot.json` completes and writes every expected `site/data/*.json`.
- [ ] Every file validates against `pipeline/export/schemas/*.schema.json`.
- [ ] Two builds on the same fixture → byte-identical files (except `build_info.json`).
- [ ] Zero-record snapshot → build exits non-zero with a clear message.
- [ ] Missing spaCy model → build exits non-zero with a clear message.
- [ ] Size budget: Explorer index under ~1.5 MB on the real snapshot (or a scaled check).
- [ ] `entity_patterns.json` round-trips: patterns loaded by the JS matcher shape check.

## Benchmarks (`tests/benchmarks/`)

- [ ] Benchmark items are not in the development sample (assert disjoint ids).
- [ ] P/R/F1 per label, macro/micro, confusion matrix, kappa; n and definitions included in `evaluation.json`.
- [ ] Label provenance stated ("AI-assisted reference labels, not human gold" if applicable).

## Reporting

- [ ] Exact command and counts (passed / failed / skipped / xfailed / not run).
- [ ] Failures with minimal reproduction.
- [ ] No test skipped, disabled or weakened to get green.
