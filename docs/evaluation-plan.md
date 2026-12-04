# EDUINTEL evaluation plan

Owner: Validation (`nlp-evaluator`). Written 2026-12-04, before any rule was tuned (ADR-0004). Code: `nlp/evaluation/`. Labels: `data/annotations/`. Output: `site/data/evaluation.json` and `reports/nlp-evaluation.md`.

## 1. Research question

How will EDUINTEL measure, on text the rules have never seen, how well its entity, taxonomy, study-design, sentence-role and hedge/negation components work? How will it report those numbers so that none is invented, rounded up or stripped of its n, definition, uncertainty and errors?

## 2. Detailed findings (what is fixed now)

### 2.1 Components and metrics

| Component (`evaluation.json` key) | System scored | Unit | Metrics | Matching |
|---|---|---|---|---|
| `entities` | spaCy EntityRuler before `ner` + `en_core_web_sm` | span | P/R/F1 per label, micro and macro; label-confusion table; canonical-id agreement | exact (primary) and overlap (secondary view, never a replacement) |
| `taxonomy` | rule-based classifier (`taxonomy.json` v1.0, 18 categories) | abstract | P/R/F1 per category, micro and macro; Hamming loss; subset accuracy; label cardinality; empty-set counts | set membership; gold `none` and system `unclassified` = empty set |
| `study_design` | rule-based classifier (`design_rules.json`) | abstract | accuracy; P/R/F1 per class, macro; confusion matrix (rows = gold); share predicted `unclassified` | one label; `unsure` gold excluded and counted |
| `sentence_roles` | spaCy sentences + rule-based cues | spaCy sentence | accuracy; P/R/F1 per role, macro; confusion matrix | sentences aligned by exact offsets; unaligned ones counted |
| `hedge_negation` | NLTK tokens + EDUINTEL hedge lexicon / negation scope | spaCy sentence | P/R/F1 of `hedged=true` and of `negated=true` | `null` gold excluded |

[RECOMMENDATION] Not scored as accuracy: VADER tone (reported as a distribution, with its agreement with human tone labels as a limitation), collocations (face-validity review), and topics and gaps (no gold exists). This follows `docs/evaluation-and-benchmarks.md` §2.1.

**Definitions** (also stored in `evaluation.json` → `definitions`):
- precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2PR/(P+R). A 0/0 ratio is reported as 0.0 and named under `undefined`.
- micro = computed from counts pooled over labels. macro = unweighted mean over the fixed label list, computed from unrounded per-label values.
- Labels with gold support below 5 are listed under `low_support_labels` and shown as "too few to estimate".
- Entities: only the 7 custom labels and `ORG` are scored. `PERSON` is never annotated (personal data, CLAUDE.md §7). Other predicted labels are counted under `unscored_pred_labels` and are never counted as false positives.

### 2.2 Split and samples [MEASURED 2026-12-04]

- **Split rule:** `bucket = int(sha256(canonical_id(record_id)).hexdigest(), 16) % 10`, where `canonical_id` strips an `ERIC:` prefix. Buckets 6–9 are benchmark-eligible; buckets 0–5 are dev. The split depends only on the record id, so no record ever changes split, whichever ERIC id convention is used (the snapshot uses `ERIC:ED…`, and `schemas/_envelope.schema.json` uses `ED…`). Frozen files store canonical ids.
- **Snapshot:** `data/raw/snapshot-2026-12-04.json`, sha256 `9a35ead3…c5ddf08b`, equal to `snapshot_sha256` in `data/metadata/manifest.json`. It has 3,802 records (OpenAlex 2,945, ERIC 857). Abstracts come from `data/raw/abstracts-2026-12-04.json`. All 3,802 records have a non-empty English abstract and are not retracted, so all are eligible.
- **Split sizes:** 1,465 benchmark-eligible (38.5%) and 2,337 dev.
- **Command:** `python -m nlp.evaluation.make_samples --snapshot data/raw/snapshot-2026-12-04.json --abstracts data/raw/abstracts-2026-12-04.json --frozen-on 2026-12-04`. Sampling is stratified by year band × source, with proportional largest-remainder allocation and seed 20261204 (pilot seed 20261205). A re-run reproduces the files byte for byte.

| Sample | File | n | ids_sha256 | Strata (band\|source: n) |
|---|---|---|---|---|
| Benchmark (held out) | `data/annotations/benchmark/FROZEN.json` | 80 | `9aff3747…3cfaed73` | 2015–2018\|eric 1, 2015–2018\|openalex 1, 2019–2022\|eric 2, 2019–2022\|openalex 4, 2023–2026\|eric 16, 2023–2026\|openalex 56 |
| Dev | `data/annotations/dev/SAMPLE.json` | 40 | `ac820808…780f8c1e` | 2015–2018\|openalex 1, 2019–2022\|eric 1, 2019–2022\|openalex 2, 2023–2026\|eric 7, 2023–2026\|openalex 29 |
| Pilot (subset of dev) | `data/annotations/dev/PILOT.json` | 10 | `86689aa6…225d95d9` | 2019–2022\|openalex 1, 2023–2026\|eric 2, 2023–2026\|openalex 7 |

The full hashes are in the files, and `tests/benchmarks/test_benchmark_integrity.py` recomputes them.

- **One re-draw before any use (2026-12-04).** The first draw hashed the raw `ERIC:`-prefixed ids. On the same day, before any annotation, rule work or scoring, the split key was changed to the canonical id so that the split survives the ERIC id convention required by the schema. The samples were then drawn again. 62 of the 80 benchmark ids are the same in both draws. Nobody had opened the first draw's abstracts.
- **Size of the abstracts** (snapshot `abstract_word_count`): the benchmark's 80 abstracts total 16,184 words (median 205, range 55–368); the dev sample's 40 abstracts total 7,730 words (median 186). Sentence counts are known only after spaCy runs and are reported as `n_items`.
- [MEASURED] Proportional allocation follows the corpus, which is 90% from 2023–2026. As a result the 2015–2018 band has n = 2 in the benchmark. **Per-band results are not estimable** for 2015–2018 or 2019–2022 and will not be reported as results. Only the pooled benchmark is reported.

### 2.3 Expected uncertainty [MEASURED arithmetic, not results]

These numbers show the resolution of the benchmark. They are not EDUINTEL results.

| n (documents) | 95% half-width for a proportion of 0.5 / 0.7 / 0.9 (normal approximation 1.96·√(p(1−p)/n)) |
|---|---|
| 40 (dev) | ±0.155 / ±0.142 / ±0.093 |
| 80 (benchmark) | ±0.110 / ±0.100 / ±0.066 |

On a synthetic vector (56 of 80 correct), `bootstrap_ci` (1,000 resamples, seed 13) gave 0.70 [0.60, 0.80], which matches the arithmetic. Span and sentence metrics have more items, but the items cluster within abstracts. Resampling documents keeps that clustering, so their intervals will be wider than a per-span calculation suggests. Rare design classes (RCT, DBR, meta-analysis) will have support below 5 and are flagged.

### 2.4 Annotation procedure

The full procedure is in `data/annotations/GUIDELINES.md` (`guidelines-v1.0`, written before annotation):
1. Pilot on the 10 dev records, revise the guidelines, then freeze them (version, date, commit).
2. Pass A and pass B, each independent and blind to the other pass, to system output and to rule files.
3. Validation runs one pass. The other pass is run by an annotator who is not a spec or rule author for that component (ADR-0004).
4. Agreement is computed before adjudication: κ with n, p_o and p_e for design and roles; per-category κ for taxonomy; κ per flag; pairwise span F1 (exact and overlap) for entities. It is stored in `agreement.json` and `PROVENANCE.json`.
5. Adjudication is logged in `adjudication_log.jsonl`. `gold.jsonl` is hashed and the hash is stored as `gold_sha256`.
6. If any pass is AI, a human spot-check of a stated n is reported separately.

### 2.5 AI-assistance disclosure

Validation is an AI agent. Any label set with an AI pass is therefore published as **"AI-assisted reference labels, not human gold"**: in `PROVENANCE.json`, in `evaluation.json` (`labels_provenance`, per component and at the top level), in the report and in the UI. Agreement between two AI passes is never presented as human inter-annotator agreement. `evaluate()` refuses gold that has no provenance string.

## 3. Technical implications

- `nlp/evaluation/run_eval.py`:
  - `evaluate(gold_dir, predictions, *, record_run=False, …)` returns the `data` payload, which validates against `schemas/evaluation.schema.json` (tested). Pipeline's export adds the ADR-0001 envelope.
  - `evaluate_full(...)` returns the detailed result for `reports/nlp-evaluation.md`: overlap view, label confusion, canonical-id agreement, exclusion counts and the dataset-completeness hook. The schema has no place for these fields yet.
- Predictions must carry character offsets into the same abstract string as the gold (checked by `text_sha256`), and spaCy sentence offsets (ADR-0002). Systems that change the text must provide an offset map.
- `tests/benchmarks/test_benchmark_integrity.py` makes ADR-0004 executable: the dev and benchmark sets are disjoint, the frozen hash matches, the snapshot is unchanged, gold ids are a subset of the frozen ids, and no 12-word sequence of benchmark title or abstract text appears in `nlp/patterns/*.jsonl`, `nlp/lexicons/*.json`, `data/metadata/*_rules.json`, `claim_cues.json` or `taxonomy.json`.

## 4. Implementation recommendations and reporting rules

1. **No invented numbers.** Every number on the Validation page comes from `site/data/evaluation.json`, which `evaluate()` produces. A component without gold shows "Accuracy not yet evaluated". Numbers are never rounded up or typed in by hand.
2. **Every metric carries** n (documents and spans or sentences), support per label, its definition, the match mode, a 95% percentile bootstrap CI over documents (1,000 resamples, seed 13), and the label provenance.
3. **Error analysis on dev only.** Rule authors iterate on `data/annotations/dev/`. `evaluate(dev_dir, …)` is free to run and is not counted.
4. **Benchmark re-scored once per release.** Call `evaluate(benchmark_dir, preds, record_run=True, run_label="<release>")`. Each such call increments `data/annotations/benchmark/RUNS.json`, and `benchmark_runs` is published. A run without `record_run` (for example a dry run while debugging the scorer) is not a release result and must not be published.
5. **Benchmark errors** are published for transparency (up to 10 per component, as FP/FN with record id and a short excerpt). If any rule is changed after looking at them, set `used_for_tuning: true` in `RUNS.json`, report the before and after numbers, and say "used once for tuning". After two tuning rounds, draw a fresh benchmark from the remaining benchmark-eligible pool.
6. **Same system as deployed.** Record the spaCy and model versions, the patterns-file hash and the rules versions in `system`.
7. **Never quote** spaCy's OntoNotes scores as EDUINTEL accuracy, and never describe a metric as evidence about AI in education.

## 5. Limitations and uncertainties

- Validation is an AI annotator, and the second pass may also be AI. The labels can share blind spots with AI-assisted rule writing (`knowledge/nlp-evaluator/circular-evaluation-and-held-out-sets.md`). A human spot-check is required, but it has not yet been scheduled.
- With n = 80, intervals are about ±0.07 to ±0.11 for proportions (§2.3). Rare classes cannot be estimated. Older publication years and ERIC are thin.
- Study design from abstracts alone is uncertain even for experts (`docs/evaluation-and-benchmarks.md` §5). This is why `unclassified` is a gold class.
- The benchmark is a snapshot of 2026-12-04. If Curator replaces the snapshot, `test_snapshot_hash_matches_frozen` fails by design. The benchmark ids stay valid because the split depends only on the id, but the texts must be re-checked against the hashes.
- The leakage test detects verbatim overlap of 12 or more words. It cannot detect paraphrase or a rule informed by reading a benchmark abstract.

## 6. Sources

- `docs/adr/0004-ownership-and-benchmark-integrity.md`, `docs/adr/0001-static-data-layout.md`, `docs/adr/0002-shared-contracts.md`, `docs/adr/0003-corpus-scope-and-screening.md` (accepted 2026-12-04).
- `docs/evaluation-and-benchmarks.md` §2–5 (verified 2026-12-03).
- `knowledge/nlp-evaluator/` notes: classification-metrics, cohens-kappa, bootstrap-confidence-intervals, annotation-practice, circular-evaluation-and-held-out-sets, spacy-scorer-and-example (verified 2026-12-03).
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement* 20(1), 37–46. https://doi.org/10.1177/001316446002000104 (metadata verified 2026-12-03 per the knowledge note).
- Efron, B. & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. https://doi.org/10.1007/978-1-4899-4541-9 (metadata verified 2026-12-03 per the knowledge note).
- spaCy Scorer: https://spacy.io/api/scorer (verified 2026-12-03 per `docs/evaluation-and-benchmarks.md`). Exact-span agreement with `Scorer.score_spans` was re-run on 2026-12-04 in `tests/unit/test_metrics.py` (spaCy 3.8.18).
- scikit-learn 1.9.1: `precision_recall_fscore_support`, `confusion_matrix`, `cohen_kappa_score`, `hamming_loss`. Our plain-Python values match them in `tests/unit/test_metrics.py` (run 2026-12-04).

## 7. Verified facts vs. recommendations

| Item | Status |
|---|---|
| Benchmark n = 80, dev n = 40, pilot n = 10 frozen with hashes on 2026-12-04 (one documented re-draw before use) | [MEASURED] files in `data/annotations/` |
| Snapshot sha256 equals manifest `snapshot_sha256` | [MEASURED] 2026-12-04 |
| Plain-Python metrics equal scikit-learn and spaCy `Scorer` on the test cases | [MEASURED] pytest, 2026-12-04 |
| CI half-widths in §2.3 | [MEASURED] arithmetic / synthetic bootstrap; not results |
| Proportional allocation; year bands 2015–18 / 2019–22 / 2023–26 | [RECOMMENDATION] |
| Scored entity labels = 7 custom + ORG; PERSON never annotated | [RECOMMENDATION] (privacy rule CLAUDE.md §7) |
| One benchmark scoring per release, counted in RUNS.json | [VERIFIED] binding rule, ADR-0004 |
| "AI-assisted reference labels, not human gold" | [VERIFIED] binding rule, CLAUDE.md §9 and ADR-0004 |
| Any accuracy of any EDUINTEL component | [MEASURED] for entities, study design, taxonomy, sentence roles, hedges and negation (counted benchmark runs in `data/annotations/benchmark/RUNS.json`; published in `site/data/evaluation.json`; AI-assisted reference labels, not human gold). Boosters and causal language: not yet evaluated (Updated 2026-12-04 by Meta, audit MA-011: was "Not yet measured") |
