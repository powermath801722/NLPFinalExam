# Cohen's kappa for inter-annotator agreement

Owner: `nlp-evaluator`. Verified: 2026-12-03 (scikit-learn docs via Firecrawl; Crossref for citations). Snippets were run in `.venv` (scikit-learn 1.9.1, NLTK 3.9.2).

## Source

Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement* 20(1), 37–46. DOI 10.1177/001316446002000104. Metadata was confirmed via Crossref. scikit-learn cites the same reference. The paper text was not read.

scikit-learn also cites Artstein, R. & Poesio, M. (2008). Inter-coder agreement for computational linguistics. *Computational Linguistics* 34(4), 555–596. DOI 10.1162/coli.07-034-R2 (Crossref-verified). It is the standard survey of agreement coefficients in NLP.

## Definition (scikit-learn docs)

κ = (p_o − p_e) / (1 − p_e)

- p_o is "the observed agreement ratio".
- p_e is "the expected agreement when both annotators assign labels randomly", estimated from "a per-annotator empirical prior over the class labels".
- κ ranges over [−1, 1]. 0.0 "indicates no agreement beyond what would be expected by chance".

## API

```python
sklearn.metrics.cohen_kappa_score(y1, y2, *, labels=None, weights=None,
                                  sample_weight=None, replace_undefined_by=nan)
```

- The statistic is symmetric in `y1` and `y2`.
- `weights`: `None`, `'linear'` or `'quadratic'`. Use weights only for **ordinal** labels, such as a confidence scale. Never use them for study designs.
- `replace_undefined_by` (added in 1.9) sets the return value when kappa is undefined. The default is `np.nan`, with an `UndefinedMetricWarning`.

## Measured example (SYNTHETIC design labels, two annotators, n = 10)

```python
from sklearn.metrics import cohen_kappa_score
a1 = ["rct","survey","qualitative","survey","rct","review","survey","qualitative","quasi","survey"]
a2 = ["rct","survey","survey","survey","quasi","review","survey","qualitative","rct","survey"]
cohen_kappa_score(a1, a2)   # 0.5833
# by hand: p_o = 0.7, p_e = sum_k n1k*n2k / n^2 = 0.28, (0.7-0.28)/(1-0.28) = 0.5833
```

NLTK gives the same value:

```python
from nltk.metrics.agreement import AnnotationTask
t = AnnotationTask(data=[("c1", str(i), l) for i, l in enumerate(a1)] +
                        [("c2", str(i), l) for i, l in enumerate(a2)])
t.kappa(), t.alpha(), t.avg_Ao()   # (0.5833, 0.6014, 0.7)
```

`alpha()` is Krippendorff's alpha. It handles more than two coders and missing labels. NLTK 3.10.4 changed how placeholder labels are treated as missing (ChangeLog), so pin the version if you use it.

## Interpreting and reporting

- 70% raw agreement became κ = 0.58 because two labels dominate. **Always report p_o, κ, n and the label distribution together.**
- Kappa depends on prevalence: with one very frequent class, κ can be low despite high raw agreement. Report per-label agreement or a confusion matrix between annotators to show where they disagree.
- We do **not** adopt a verbal scale ("moderate", "substantial"). Commonly cited scales were not verified in this note, and they are arbitrary. Report the number and the disagreement analysis.
- Kappa needs the same items labelled independently by both annotators, **before** adjudication. Kappa computed after discussion is not agreement.
- Kappa does not apply directly to span annotation (entities, hedge cues), because the set of items is not fixed. Use **pairwise span F1** between annotators (treat one as gold and run `Scorer.score_spans`; F1 is symmetric), as stated in `docs/evaluation-and-benchmarks.md`.
- For multi-label taxonomy labels, compute κ per dimension (yes/no) and report the distribution, not one pooled number.

## AI-assisted labels

If one or both "annotators" are model passes (for example two independent Claude runs), report the result as **agreement between AI-assisted passes**. It is not human inter-annotator agreement, and it is never described as such. The labels are "AI-assisted reference labels, not human gold". A human spot-check of a subsample is reported separately, with its size.

## How this applies to EDUINTEL

- `nlp/evaluation/agreement.py` computes κ (study design; per taxonomy dimension; hedge/booster/none per sentence) and pairwise span F1 (entities), using pre-adjudication labels from `data/annotations/pass_a.jsonl` and `pass_b.jsonl`.
- The output goes into `evaluation.json` under `agreement` with `n`, `p_o`, `kappa`, the label counts per annotator, and `annotator_type: "human" | "ai-assisted"`.
- A unit test pins the 0.5833 example, so a refactor cannot silently change the formula.

## Sources (Verified: 2026-12-03)

- scikit-learn `cohen_kappa_score`: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html (via Firecrawl)
- Cohen (1960): https://doi.org/10.1177/001316446002000104 (Crossref metadata)
- Artstein & Poesio (2008): https://doi.org/10.1162/coli.07-034-R2 (Crossref metadata)
- NLTK `nltk.metrics.agreement`: https://www.nltk.org/api/nltk.metrics.agreement.html (API run locally on 3.9.2; page not fetched)
- NLTK ChangeLog (Krippendorff's alpha change in 3.10.4): https://github.com/nltk/nltk/blob/develop/ChangeLog
- Measurement: `kb/exp/cls.py` and the NLTK `AnnotationTask` check (venv).
