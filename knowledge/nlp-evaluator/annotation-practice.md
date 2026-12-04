# Annotation practice: guidelines, double annotation, adjudication, gold files

Owner: `nlp-evaluator`. Verified: 2026-12-03.

## Sources and what we actually verified

- **Pustejovsky, J. & Stubbs, A. (2012). *Natural Language Annotation for Machine Learning*. O'Reilly Media.** ISBN 9781449332693 (ebook).
  - Verified on the O'Reilly catalogue page: authors, publisher, October 2012, 342 pages, ISBN.
  - The page says the book "guides you through a proven annotation development cycle".
  - We did **not** read the book. Chapter contents, including any named cycle, are not cited here.
  - Crossref and OpenAlex returned no record for it.
- **Artstein, R. & Poesio, M. (2008).** Inter-coder agreement for computational linguistics. *Computational Linguistics* 34(4), 555–596. DOI 10.1162/coli.07-034-R2. Crossref-verified metadata. Cited by scikit-learn for the p_e estimation used in kappa.
- **Cohen (1960)** for kappa: see `cohens-kappa.md`.
- Project rules: `docs/evaluation-and-benchmarks.md` §2.2–2.3 and `CLAUDE.md` §9.

The practices below are EDUINTEL's protocol. They are consistent with standard annotation methodology, but they are our rules, not quotations from these sources.

## Protocol

**1. Freeze the guidelines before annotating.**
- `data/annotations/GUIDELINES.md` contains, for each label:
  - a definition, inclusion and exclusion rules, and boundary rules (does "ChatGPT-4o" include the version? does POPULATION include the count "n = 45"?)
  - 2–3 positive and negative examples, and the ambiguous cases with their decisions
- Version it (`guidelines-v1`). Any change after annotation starts gets a new version and a changelog entry, and affected items are re-annotated.

**2. Sample.**
- 60–100 abstracts, stratified by year and source, drawn with a recorded random seed from the snapshot.
- They are **held out** from all pattern, lexicon and rule development (`circular-evaluation-and-held-out-sets.md`).
- Record the sample IDs and the seed in `data/annotations/sample.json`.

**3. Pilot.**
- 10 abstracts, which are not part of the benchmark.
- Both annotators label them, discuss disagreements, and refine the guideline to v1. Pilot items are then excluded from the benchmark.

**4. Two independent passes.**
- Annotators A and B label the same items without seeing each other's work or the system's predictions. Pre-annotation by the system would anchor them and inflate agreement with the system.
- Files: `pass_a.jsonl`, `pass_b.jsonl`.

**5. Agreement before adjudication.**
- κ for document and sentence labels, and pairwise span F1 for entities (`cohens-kappa.md`).
- Inspect the inter-annotator confusion matrix. Systematic disagreements usually point to guideline gaps.

**6. Adjudication.**
- A third person, or the two annotators together with a documented rule, resolves every disagreement into `gold.jsonl`.
- Record the decision and its reason per item (`adjudication_log.jsonl`). Ambiguous items may be labelled "unclassifiable" rather than forced.

**7. Freeze gold.** Compute its SHA-256 and store it in `evaluation.json` `meta`. The system is scored against gold only after this point.

## Gold JSONL format (loads straight into `spacy.training.Example`)

```json
{"id": "W123", "text": "...", "source": "openalex",
 "entities": [[0, 7, "AI_SYSTEM"], [24, 46, "POPULATION"]],
 "design": "quasi_experimental",
 "dimensions": ["assessment", "feedback"],
 "sentences": [{"start": 0, "end": 120, "tags": ["finding"], "hedge": false}],
 "annotator_type": "human", "guidelines": "guidelines-v1"}
```

- Offsets must align to spaCy token boundaries. Misaligned spans are dropped with warning W030 (see `spacy-scorer-and-example.md`). Validate the file in CI.
- Abstract text in gold files is copyrighted. Keep it in the repo for evaluation only, never export it in bulk to `site/` (CLAUDE.md §7). Error-analysis examples on the site show short excerpts with attribution.

## Disclosure rule (mandatory)

- If labels come from AI annotators (for example two independent Claude passes), call them **"AI-assisted reference labels, not human gold"** everywhere: report, JSON, UI.
- Agreement between two model passes is reported as such, never as human inter-annotator agreement.
- If humans review a subsample, report its size and the human–AI agreement separately.

## Annotator effects to record

- Who the annotators are (role and expertise level; no names on the site).
- Time spent per abstract.
- Whether they saw titles or venues. Venue can bias design labels.
- Study-design labels from abstracts alone are uncertain even for experts (`docs/evaluation-and-benchmarks.md` §5), so allow "not stated".

## How this applies to EDUINTEL

- `data/annotations/` holds `GUIDELINES.md`, `sample.json`, `pass_a.jsonl`, `pass_b.jsonl`, `adjudication_log.jsonl`, `gold.jsonl` and `SHA256SUMS`.
- `nlp-evaluator` owns them. `methodology-expert` reviews the design-label definitions, and `spacy-expert` reviews the entity boundary rules.
- `reports/nlp-evaluation.md` describes the protocol exactly as executed, including deviations.

## Sources (Verified: 2026-12-03)

- O'Reilly catalogue page for Pustejovsky & Stubbs (2012): https://www.oreilly.com/library/view/natural-language-annotation/9781449332693/ (via Firecrawl)
- Artstein & Poesio (2008): https://doi.org/10.1162/coli.07-034-R2
- Cohen (1960): https://doi.org/10.1177/001316446002000104
- spaCy training data format: https://spacy.io/usage/training
- Project: `docs/evaluation-and-benchmarks.md`; `CLAUDE.md` §7, §9.
