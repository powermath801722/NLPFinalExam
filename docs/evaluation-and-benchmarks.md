# Evaluation and Benchmarks

## 1. Research question

How will EDUINTEL measure, rather than assume, the quality of its NLP outputs, dataset and classifications? Which metrics are honest to report for a static research-mapping platform?

## 2. Detailed findings

### 2.1 What needs to be evaluated

| Component | Producing library / method | Metric(s) | Gold standard |
|---|---|---|---|
| Custom entities (AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK, DATASET) | spaCy EntityRuler + `en_core_web_sm` NER | Span-level precision / recall / F1, per label (spaCy `Scorer`, `ents_per_type`) | Hand-annotated entity spans on a held-out benchmark sample |
| Standard entities (ORG, GPE, PERSON…) | spaCy `en_core_web_sm` | Same, per label | Same sample |
| Study-design classifier (RCT, quasi-experimental, survey, qualitative, review, meta-analysis…) | Rule-based cue classifier (spaCy lemmas and matcher + NLTK tokens) | Accuracy, macro-F1, per-class P/R/F1, confusion matrix | One gold design label per abstract |
| Research-dimension taxonomy (multi-label, 18 categories (taxonomy v1.0)) | Lexicon/rule classifier | Micro and macro F1, per-label P/R/F1, Hamming loss | Gold multi-label set per abstract |
| Hedging / booster cues | NLTK tokens + custom lexicon | Sentence-level precision (and recall on the sample) | Gold sentence labels (hedged? boosted?) |
| Claim / limitation sentence extraction | spaCy sentences + cue patterns | Precision/recall of "limitation" and "finding" sentence tags | Gold sentence tags |
| Causal vs. correlational language | Cue lexicon + dependency check | Per-class P/R/F1 | Gold sentence tags |
| VADER evaluative tone | NLTK VADER | **Not scored as accuracy.** Report its distribution and its (expected low) agreement with human "evaluative tone" labels as a *limitation* | Optional gold tone labels |
| Collocations | NLTK likelihood ratio / PMI with frequency filter | Face-validity review: share of the top 50 judged to be meaningful terms | Reviewer judgement (documented) |
| Dataset | Acquisition + dedup | Abstract coverage %, DOI coverage %, duplicate rate removed, missing-field rates, language mix | Computed directly |
| Performance | Build + browser | Build time, JSON bytes, Pyodide time-to-ready, analysis latency | Measured |

### 2.2 The annotation sample

* **Size:** 60–100 abstracts, stratified by year and source. They are held out from all pattern and lexicon development, so the rules never saw them.
* **Annotation guide:** written *before* annotating, in `data/annotations/GUIDELINES.md`, with definitions, boundary rules and ambiguous cases.
* **Format:** JSONL, one record per abstract with spans as character offsets, so it loads directly into `spacy.training.Example`.
* **Agreement:** two independent annotation passes, reported as Cohen's κ for design labels and pairwise span F1 for entities, then adjudication.
* **Honesty rule.** If the reference labels are produced by AI annotators (for example two independent Claude passes) rather than people, the report must say so. They are then called **"AI-assisted reference labels, not human gold"**, and a human spot-check of a subsample is recorded separately with its size. Inter-annotator agreement between two model passes is not the same as human inter-annotator agreement and is never described as such.

### 2.3 Avoiding circular evaluation

* Patterns, lexicons and rules are developed on a separate **development sample**, never on the benchmark.
* A failure on the benchmark may lead to a rule change, but then the *before* and *after* numbers are both reported, and the benchmark is described as "used once for tuning".
* No accuracy number is ever reported without the sample size (n) and the exact metric definition.

## 3. Technical implications

* The pipeline must keep character offsets for every entity and cue so it can be scored at span level.
* The evaluation runs in CI-like tests (`pytest tests/benchmarks`) and writes `reports/nlp-evaluation.md` plus `site/data/evaluation.json` for the NLP Methodology & Validation page.
* All numbers in the app come from that JSON file. Nothing is typed in by hand.

## 4. Implementation recommendations

* `nlp/evaluation/score_entities.py`: builds spaCy `Example`s from the gold JSONL and the predictions, then calls `Scorer.score_spans`.
* `nlp/evaluation/score_classification.py`: computes per-class and macro P/R/F1 and confusion matrices in plain Python, so there is no extra dependency.
* `nlp/evaluation/agreement.py`: Cohen's κ and span-level agreement.
* Error analysis: store up to 20 false positives and false negatives per label with their text, and show them in the app. Errors are part of the result.

## 5. Limitations and uncertainties

* A benchmark of 60–100 abstracts gives wide confidence intervals. Report n and, where feasible, bootstrap 95% CIs.
* Annotator expertise limits gold quality. Study-design labels from abstracts alone are uncertain even for experts, because many abstracts do not state their design.
* Published spaCy accuracy (OntoNotes ents_F 0.8433 for `en_core_web_sm`, see `spacy-research.md`) does **not** transfer to academic abstracts. Only our own measurement counts.

## 6. Sources (verified 2026-12-03)

* spaCy Scorer API: https://spacy.io/api/scorer
* spaCy Example API: https://spacy.io/api/example
* spaCy `en_core_web_sm` accuracy: https://spacy.io/models/en#en_core_web_sm
* Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46. https://doi.org/10.1177/001316446002000104
* Hutto, C. J., & Gilbert, E. (2014). VADER. ICWSM. https://ojs.aaai.org/index.php/ICWSM/article/view/14550

## 7. Verified facts vs. recommendations

| Item | Status |
|---|---|
| spaCy provides span P/R/F per label through `Scorer` | Verified (spacy.io API docs; see `spacy-research.md`) |
| VADER saturates on whole academic abstracts (median compound 0.95 on 300 real abstracts) | Verified by experiment (`nltk-research.md`) |
| 60–100 abstract benchmark, two-pass annotation, κ | Recommendation |
| "AI-assisted reference labels" disclosure | Recommendation (mandatory project rule) |
