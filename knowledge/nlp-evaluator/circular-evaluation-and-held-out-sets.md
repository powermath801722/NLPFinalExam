# Circular evaluation and held-out sets

Owner: `nlp-evaluator`. Verified: 2026-12-03.

## The problem

A rule-based system evaluated on the same text its rules were written from scores well by construction. EDUINTEL's components are mostly rules and lexicons: EntityRuler patterns, design-cue lexicons, the hedge lexicon, taxonomy seed terms. Every developer who reads an abstract while writing a pattern turns that abstract into training data.

Concrete example from this project (`spacy-scorer-and-example.md`; `docs/spacy-research.md` §2.13):
- patterns written for a handful of sentences, then scored on those sentences, gave P = 1.0, R = 0.75, F = 0.857
- **these numbers say nothing about real performance**; they only show that the code path works

## Rules (from `docs/evaluation-and-benchmarks.md` §2.3, made operational)

**1. Three disjoint sets, fixed before development:**

| set | use | who may read it |
|---|---|---|
| development sample | writing and debugging patterns, lexicons, thresholds | everyone |
| pilot (about 10 abstracts) | refining annotation guidelines | annotators |
| held-out benchmark (60–100 abstracts) | final scoring only | annotators; `nlp-evaluator` for scoring |

Draw all three from the snapshot with a recorded seed, stratified by year and source, and with **no overlapping IDs** (checked by a test).

**2. No peeking.**
- Pattern and lexicon authors do not open benchmark abstracts.
- Error analysis on the benchmark happens only after a scored run, and it is reported.

**3. Used-once accounting.**
- If benchmark errors lead to a rule change, report the **before** and **after** numbers. Mark the benchmark "used once for tuning".
- After two tuning rounds, the benchmark is no longer held out. Draw and annotate a fresh one, or say plainly that the numbers are optimistic.

**4. Dedup across sets.**
- The same work can appear twice (OpenAlex plus ERIC, preprint plus version of record).
- Deduplicate first, then check that no benchmark item is a near-duplicate (normalised title) of a development item.

**5. Temporal and source drift.**
- Report results per year bucket and per source when n allows.
- Rules written on 2023 ChatGPT-era abstracts may fail on 2016 abstracts.

**6. Lexicons from the literature are not free of leakage either.**
- If the hedge lexicon is expanded with corpus concordances, those concordances must come from the development sample.

**7. Same system, same pipeline.**
- Score the production pipeline (the same model version, ruler position, patterns file hash and NLTK version) that produced `site/data/`.
- Record those hashes in `evaluation.json`.

**8. Browser vs build.**
- The JS EntityRuler matcher and Pyodide NLTK are separate systems. Score them separately on the same benchmark, or state that they are unscored.

## Other circularity traps specific to EDUINTEL

- **Using an LLM to label the benchmark** while the same LLM helped write the rules: the labels can share the rules' blind spots. Disclose the labels as "AI-assisted reference labels, not human gold", and add a human spot-check.
- **Pre-annotating with system output**: annotators anchor on it, which inflates both agreement and system scores. Annotate from raw text.
- **Evaluating VADER against labels derived from VADER-like cues**: VADER is assessed only as a limitation against independent human tone and finding-direction labels.
- **Topic, gap and collocation outputs** have no gold standard. Do not invent one. Use documented face-validity reviews with two reviewers, and report them as judgements.

## Checklist for every reported number

- [ ] benchmark IDs disjoint from development and pilot (test passes)
- [ ] gold frozen (SHA-256 recorded) before scoring
- [ ] n, metric definition, averaging, exact or lenient match stated
- [ ] bootstrap 95% CI attached
- [ ] tuning history (before and after, how many rounds)
- [ ] label provenance (human or AI-assisted) stated
- [ ] pipeline and data hashes match the deployed build

## How this applies to EDUINTEL

- `data/annotations/sample.json` records the seed and the three ID lists. `tests/benchmarks/test_no_leakage.py` asserts the lists are disjoint, and that no ID in the benchmark appears in any fixture under `nlp/patterns/` or `nlp/lexicons/` development notes.
- `pytest tests/benchmarks` produces `reports/nlp-evaluation.md` and `site/data/evaluation.json`. The app never shows a number that is not in that file.
- The Validation page shows the tuning history and the label-provenance statement next to the metrics.

## Sources (Verified: 2026-12-03)

- Project evaluation plan: `docs/evaluation-and-benchmarks.md` (§2.2–2.3, §5)
- spaCy demo of circular scores: `docs/spacy-research.md` §2.13; reproduced in `kb/exp/ev.py` (venv, spaCy 3.8.18)
- spaCy `Scorer`: https://spacy.io/api/scorer
- Annotation protocol and disclosure: `annotation-practice.md`; `CLAUDE.md` §9
- No external methodological source is quoted in this note. These are project rules, and a published reference on train/test leakage was not verified in this session.
