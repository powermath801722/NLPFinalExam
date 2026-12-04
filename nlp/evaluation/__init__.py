"""EDUINTEL evaluation package (owner: Validation / nlp-evaluator).

Modules:
    metrics   span / classification / multi-label P/R/F1, confusion matrix,
              Cohen's kappa, percentile bootstrap (standard library only)
    split     deterministic dev/benchmark split by sha256(record_id), stratified
              sampling, FROZEN.json writer
    leakage   12-word overlap check between benchmark abstracts and rule files
    run_eval  evaluate(gold_dir, predictions) -> data payload for evaluation.json
"""
from nlp.evaluation.metrics import (bootstrap_ci, classification_prf, cohen_kappa,
                                    confusion_matrix, match_spans, multilabel_kappa,
                                    multilabel_prf, pooled_f, prf_from_counts,
                                    span_agreement, span_prf)
from nlp.evaluation.split import (freeze, hash_bucket, ids_sha256, partition, sample_benchmark,
                                  split_of, verify_frozen, year_band)

__all__ = [
    "bootstrap_ci", "classification_prf", "cohen_kappa", "confusion_matrix", "match_spans",
    "multilabel_kappa", "multilabel_prf", "pooled_f", "prf_from_counts", "span_agreement",
    "span_prf", "freeze", "hash_bucket", "ids_sha256", "partition", "sample_benchmark",
    "split_of", "verify_frozen", "year_band",
]
