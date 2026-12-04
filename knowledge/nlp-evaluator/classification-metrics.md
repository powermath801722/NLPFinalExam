# Classification metrics: precision, recall, F1, micro/macro/weighted averages, confusion matrices

Owner: `nlp-evaluator`. Verified: 2026-12-03 (scikit-learn 1.9.1 docs via Firecrawl; 1.9.1 installed in `.venv` to run the snippets).

## Definitions (scikit-learn `precision_recall_fscore_support`)

- Precision = `tp / (tp + fp)`: "the ability of the classifier not to label a negative sample as positive".
- Recall = `tp / (tp + fn)`: "the ability of the classifier to find all the positive samples".
- F-beta is a weighted harmonic mean of the two. `beta == 1.0` weighs them equally (F1).
- Support is "the number of occurrences of each class in `y_true`".

Signature:

```python
precision_recall_fscore_support(y_true, y_pred, *, beta=1.0, labels=None, pos_label=1,
    average=None, warn_for=(...), sample_weight=None, zero_division='warn')
```

Averages (docs):
- `'micro'`: computes metrics "globally by counting the total true positives, false negatives and false positives".
- `'macro'`: the "unweighted mean" over labels. It "does not take label imbalance into account".
- `'weighted'`: weights by support. It "can result in an F-score that is not between precision and recall".
- `'samples'`: per instance, which is meaningful for multilabel.
- `None`: returns per-class arrays.

`zero_division` sets the value when a denominator is 0. `"warn"` acts like 0 and warns. `np.nan` excludes the class from the average.

## Confusion matrix

`confusion_matrix(y_true, y_pred, *, labels=None, sample_weight=None, normalize=None)`.
- From the docstring: `C[i, j]` is the number of observations "known to be in group i and predicted to be in group j". **Rows are gold, columns are predicted.**
- `normalize` ∈ {`'true'`, `'pred'`, `'all'`}.

## Measured example (SYNTHETIC study-design labels, n = 10)

```python
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix, classification_report
y_true = ["rct","survey","qualitative","survey","rct","review","survey","qualitative","quasi","survey"]
y_pred = ["rct","survey","survey","survey","quasi","review","survey","qualitative","quasi","qualitative"]
labels = ["rct","quasi","survey","qualitative","review"]
for avg in ["micro", "macro", "weighted"]:
    print(avg, precision_recall_fscore_support(y_true, y_pred, labels=labels, average=avg, zero_division=0)[:3])
# micro    0.70  0.70  0.70
# macro    0.75  0.75  0.717
# weighted 0.75  0.70  0.70
confusion_matrix(y_true, y_pred, labels=labels)
# [[1 1 0 0 0]    rct      : 1 correct, 1 predicted quasi
#  [0 1 0 0 0]    quasi
#  [0 0 3 1 0]    survey   : 1 predicted qualitative
#  [0 0 1 1 0]    qualitative
#  [0 0 0 0 1]]   review
```

`classification_report(..., digits=3)` gave per-class P/R/F1 with support, for example `rct 1.000 0.500 0.667 (2)` and `qualitative 0.500 0.500 0.500 (2)`.

Notes:
- For single-label multiclass with all labels included, **micro P = micro R = micro F1 = accuracy** (0.70 here).
- Micro averaging is dominated by frequent classes, macro by rare ones. With 1–2 gold items per class, macro-F1 swings on single decisions.

## Multi-label (the research categories: 18 in taxonomy v1.0, updated 2026-12-04)

- Use a binary indicator matrix (`MultiLabelBinarizer`) with `average='micro'`, `'macro'` and `'samples'`, plus per-label rows and `hamming_loss`.
- Report label cardinality (mean labels per abstract) for gold and predicted.
- An explicit "unclassified" outcome is not a label in the matrix. Report the abstention rate separately, and score abstentions as FN for every gold label they miss.

## Reporting rules

1. Every number carries **n** (documents or spans), **support per class**, the **averaging method** and **exact-vs-lenient** matching (for spans).
2. Show per-class results and the confusion matrix, not just one macro-F1.
3. Do not report classes with support < 5 as reliable. Show them, flagged "too few to estimate".
4. Add bootstrap 95% CIs (`bootstrap-confidence-intervals.md`). With n = 10 the macro-F1 CI above was [0.24, 0.905].
5. Use `zero_division=0` explicitly and say so. A class never predicted gets P = 0 by convention, not "undefined, skipped".

## How this applies to EDUINTEL

- `nlp/evaluation/score_classification.py` computes per-class and averaged P/R/F1 and confusion matrices for study design (multiclass, with "unclassified" allowed), taxonomy dimensions (multi-label), and the hedge, claim and causal sentence tags.
- `docs/evaluation-and-benchmarks.md` suggests plain Python to avoid a dependency. scikit-learn is already a build dependency (TF-IDF/NMF), so either is acceptable. If plain Python is used, a unit test must reproduce the scikit-learn numbers above exactly.
- The Validation page reads everything from `site/data/evaluation.json`. Nothing is typed by hand.
- Labels from AI annotators are disclosed as "AI-assisted reference labels, not human gold".

## Sources (Verified: 2026-12-03)

- scikit-learn `precision_recall_fscore_support`: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html (via Firecrawl, page for 1.9.1)
- scikit-learn `confusion_matrix`: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html (via Firecrawl; row/column convention read from the installed 1.9.1 docstring)
- scikit-learn model evaluation user guide: https://scikit-learn.org/stable/modules/model_evaluation.html (linked from the API pages; not separately fetched)
- Measurement: `kb/exp/cls.py` (venv, scikit-learn 1.9.1, scipy 1.18.1).
