# Knowledge base: `nlp-evaluator` (Validation)

These are reference notes for measuring EDUINTEL's NLP components on a held-out benchmark (`nlp/evaluation/`, `data/annotations/`, `tests/benchmarks/`, `reports/nlp-evaluation.md`, `site/data/evaluation.json`).

Every note:
- cites official documentation or verified literature, with "Verified: 2026-12-03" (or 2026-12-04 where stated)
- uses snippets run in `.venv` (spaCy 3.8.18, scikit-learn 1.9.1, scipy 1.18.1, NLTK 3.9.2) on SYNTHETIC examples
- ends with "How this applies to EDUINTEL"

The project plan is in `docs/evaluation-and-benchmarks.md`.

| Note | One line |
|---|---|
| [spacy-scorer-and-example.md](spacy-scorer-and-example.md) | `Example.from_dict` with character offsets, `Scorer.score_spans` (`ents_p/r/f`, `ents_per_type`), misaligned-span W030 trap, what the scorer omits |
| [classification-metrics.md](classification-metrics.md) | P/R/F1, micro/macro/weighted/samples averages, `zero_division`, confusion matrix (rows = gold), multi-label rules, reporting rules |
| [cohens-kappa.md](cohens-kappa.md) | Cohen (1960), κ = (p_o − p_e)/(1 − p_e), `cohen_kappa_score` and NLTK `AnnotationTask`, prevalence caveats, AI-pass disclosure |
| [annotation-practice.md](annotation-practice.md) | Frozen guidelines, pilot, independent double passes, adjudication log, gold JSONL format, Pustejovsky & Stubbs (2012) (metadata verified) |
| [bootstrap-confidence-intervals.md](bootstrap-confidence-intervals.md) | Efron & Tibshirani (1993), document-level paired bootstrap, `scipy.stats.bootstrap`, measured wide CI at n = 10 |
| [circular-evaluation-and-held-out-sets.md](circular-evaluation-and-held-out-sets.md) | Dev / pilot / benchmark separation, used-once accounting, leakage traps (LLM labels, pre-annotation), reporting checklist |

## Not verified

- The contents of Pustejovsky & Stubbs (2012). Only catalogue metadata was verified; no Crossref or OpenAlex record exists.
- The texts of Cohen (1960) and Efron & Tibshirani (1993). Only metadata was verified.
- Verbal kappa interpretation scales. These are deliberately not used.
- A published source on train/test leakage for the circularity note, which rests on project rules.
