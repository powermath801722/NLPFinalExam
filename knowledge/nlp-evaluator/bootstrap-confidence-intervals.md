# Bootstrap confidence intervals for evaluation metrics

Owner: `nlp-evaluator`. Verified: 2026-12-03 (Crossref; SciPy docs via Firecrawl). Snippet run in `.venv` (scikit-learn 1.9.1, scipy 1.18.1).

## Sources

- **Efron, B. & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*.** Springer US (Monographs on Statistics and Applied Probability). DOI 10.1007/978-1-4899-4541-9.
  - Crossref metadata verified. Crossref also lists a Chapman & Hall/CRC record, DOI 10.1201/9780429246593, dated 1994.
  - The book text was not read. The method descriptions below are standard and are paraphrased from the SciPy documentation.
- **SciPy `scipy.stats.bootstrap`** (docs for v1.18.0). It "computes two-sided bootstrap confidence intervals" by resampling the data, computing the statistic on each resample, and deriving the interval from that bootstrap distribution. `method` options are `'percentile'`, `'basic'` and `'BCa'`.

Installed signature (1.18.1):

```python
bootstrap(data, statistic, *, n_resamples=9999, batch=None, vectorized=None, paired=False,
          axis=0, confidence_level=0.95, alternative='two-sided', method='BCa',
          bootstrap_result=None, rng=None, random_state=None)
```

## What to resample: documents

Our test items are not independent at the span or sentence level: entities and sentences cluster within abstracts. **Resample abstracts with replacement**, then recompute the metric on all spans and sentences of the resampled abstracts. Resampling individual spans understates the uncertainty.

For P/R/F1 the statistic is a ratio of pooled counts. Recompute it from the resampled counts. Do **not** average per-document F1 scores (that is a different metric).

## Measured example (SYNTHETIC, n = 10 documents, macro-F1)

```python
import numpy as np
from sklearn.metrics import f1_score
rng = np.random.default_rng(42)
yt, yp = np.array(y_true), np.array(y_pred)   # from classification-metrics.md
labels = ["rct","quasi","survey","qualitative","review"]
def macro_f1(idx):
    return f1_score(yt[idx], yp[idx], labels=labels, average="macro", zero_division=0)
stats = [macro_f1(rng.integers(0, len(yt), len(yt))) for _ in range(2000)]
np.percentile(stats, [2.5, 97.5])            # [0.24, 0.905]; point estimate 0.717

from scipy.stats import bootstrap
res = bootstrap((yt, yp), lambda a, b: f1_score(a, b, labels=labels, average="macro", zero_division=0),
                paired=True, vectorized=False, n_resamples=2000, method="percentile",
                rng=np.random.default_rng(42))
res.confidence_interval                       # (0.24, 0.905)
```

- With n = 10, a macro-F1 of 0.717 has a 95% percentile interval of **0.24 to 0.905**. That is the honest message for small benchmarks.
- `paired=True` keeps each (gold, prediction) pair together.
- In this example, the hand-rolled loop and SciPy gave the same bounds.

## Choices and caveats

- **Method.** SciPy's default is BCa. Percentile is simpler to explain. Document the choice. With very small n, resamples can lack a class entirely, which `zero_division=0` turns into 0 and drags macro-F1 down. Report how many resamples had missing classes, or use per-class CIs only where support ≥ 5.
- **Resamples.** 2,000 is enough for stable 95% percentile bounds in our use. Fix the seed, store it in `evaluation.json`, and record `n_resamples`.
- **What a CI covers.** It covers sampling variation of *this* benchmark from *this* corpus. It does not cover annotation error, guideline choices, or the shift from the benchmark to the full corpus or to user-pasted text.
- **Comparing systems** (for example EntityRuler on vs off): use a paired bootstrap of the *difference* on the same resampled documents, not two overlapping intervals.
- Do not phrase results as "statistically significant". Report the interval.

## How this applies to EDUINTEL

- `nlp/evaluation/bootstrap.py` provides `doc_bootstrap(examples, metric_fn, n_resamples=2000, seed=...)`. It is used for entity P/R/F (via `Scorer.score_spans` on resampled `Example` lists), design macro-F1, and per-dimension F1.
- `evaluation.json` stores `{"value": 0.717, "ci95": [0.24, 0.905], "method": "percentile", "n_docs": 10, "n_resamples": 2000, "seed": 42}` per metric. The Validation page shows value [CI] (n). The numbers here are synthetic and illustrate the shape only.
- With a 60–100 abstract benchmark, expect wide intervals and say so in `reports/nlp-evaluation.md` (as `docs/evaluation-and-benchmarks.md` §5 requires).

## Sources (Verified: 2026-12-03)

- Efron & Tibshirani (1993): https://doi.org/10.1007/978-1-4899-4541-9 (Crossref metadata); CRC record https://doi.org/10.1201/9780429246593
- SciPy `scipy.stats.bootstrap`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html (via Firecrawl summary; signature from installed 1.18.1)
- scikit-learn `f1_score` / `precision_recall_fscore_support`: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html
- Measurement: `kb/exp/cls.py` (venv).
