---
name: automated-testing
description: Write pytest unit, integration, schema and benchmark tests for EDUINTEL that prove behaviour and data (not just that code runs), including failure cases and regression fixtures; never skip, disable or weaken a test to get green. Use when adding or changing code in nlp/, pipeline/ or site/data exports, fixing a bug, or reporting test results.
when_to_use: New or changed Python function; bug fix needing a regression test; new JSON export needing a schema test; benchmark evaluation in tests/benchmarks; writing reports/test-report.md; a test is failing and you are tempted to mark it skip/xfail.
---

# Automated Testing

## Purpose

EDUINTEL's claims about the AI-in-education literature are only as good as the code that produces them. Tests must show that the NLP, classification and export code does what the docs say, on realistic academic text, and keeps doing it. A green suite that does not check real behaviour is worse than none, because it creates false confidence.

## When to use / when not to

Use it for all Python code and exported data. Browser and Pyodide checks are covered by `browser-testing`; metric design by `nlp-evaluation-metrics`. Do not write tests that only assert "no exception was raised" or that a file exists.

## Procedure

1. **Read the spec.** The relevant `docs/` section and the module's handoff tell you the intended behaviour; consult `knowledge/qa-engineer/` for pytest conventions.
2. **Choose the layer.**
   - `tests/unit/`: pure functions in `nlp/` and `pipeline/` (tokenisation, hedge detection, design cues, dedup keys, export helpers).
   - `tests/integration/`: a small fixture snapshot runs through `python -m pipeline.build` (or its functions) and the outputs are checked, including JSON Schema validation of every `site/data/*.json`.
   - `tests/benchmarks/`: scores against the held-out benchmark in `data/annotations/` and writes `site/data/evaluation.json` and `reports/nlp-evaluation.md`.
   - `tests/browser/`: see `browser-testing`.
3. **Assert behaviour and values.** Example: "'may improve' in a sentence sets `hedged=True`", "'did not improve' sets `negated=True` with the scope covering 'improve'", "the EntityRuler maps 'chatgpt' to `AI_SYSTEM` with id `chatgpt`", "dedup merges two records with DOIs differing only in case and `https://doi.org/` prefix".
4. **Cover failure and edge cases.** Empty abstract, missing abstract, non-English text, very long text, Unicode quotes and dashes, "et al."/"e.g." sentence boundaries, retracted records excluded, zero-record snapshot makes the build fail.
5. **Use fixtures, not the network.** Small hand-made fixtures in `tests/fixtures/`; never call OpenAlex/ERIC in tests. Load the spaCy model once per session with a `scope="session"` fixture.
6. **Add a regression test for every bug** before fixing it, and keep it.
7. **Check determinism.** Run the export twice on the fixture and assert identical bytes.
8. **Run the full suite** (`.venv/bin/python -m pytest -q`) and report exact counts, including skipped and xfailed.
9. **Report honestly.** Write results in `reports/test-report.md` or your handoff: command, counts, failures with reproduction steps. Unexecuted tests are reported as not run, never as passed.

## EDUINTEL conventions

- File naming: `tests/unit/test_<module>.py`, test names `test_<behaviour>_<condition>`.
- Markers: `@pytest.mark.slow` for model-loading or benchmark tests; register markers in the pytest config.
- Fixtures: `tests/fixtures/mini_snapshot.json` (about 10–20 real-shaped records, including edge cases), `tests/fixtures/sentences/*.txt`.
- Benchmark integrity: tests must not tune on `data/annotations/` benchmark items; development samples are separate (`docs/evaluation-and-benchmarks.md` §2.3). Report n and metric definitions; label AI-assisted labels as such.
- Versions: the build pins `nltk==3.9.4`; the local `.venv` matches (3.9.4, measured 2026-12-04). A preflight test fails if they diverge.

## Rules that are never broken

- **Never skip, disable, delete or weaken a test to make the suite green.** This includes adding `skip`/`xfail`, loosening assertions or tolerances, changing expected values to match wrong output, narrowing parametrised cases, or catching the exception inside the test.
- A legitimate `skip` is only for a real environmental precondition (for example, a browser test when Chromium is not installed), with a reason string, and it is reported as skipped.
- If a test is wrong (the spec changed), change it in a separate, explained step with the source of the new expectation, and get the module owner to agree.
- A known failing behaviour that will not be fixed now may be `xfail(strict=True, reason="<issue>")` only with the orchestrator's agreement, and it is listed under open risks.

## Quality checklist

- [ ] Each public function has tests for normal, edge and failure cases.
- [ ] Assertions check values and data, not just execution.
- [ ] Every exported JSON file is schema-validated in an integration test.
- [ ] Determinism check (two runs, identical bytes) passes.
- [ ] No network access in tests.
- [ ] Bug fixes come with regression tests.
- [ ] Results report exact pass/fail/skip/xfail counts and the command used.
- [ ] No test was skipped or weakened to get green.

## Common pitfalls

- Asserting `len(result) > 0` instead of the expected content.
- Testing against the benchmark while also tuning rules on it (circular evaluation).
- Flaky tests from unsorted output or random seeds.
- Loading `en_core_web_sm` in every test (slow); use a session fixture.
- Mocking so much that the test no longer exercises NLTK or spaCy behaviour.

## Who holds this skill

- **Expert ★:** Quality (`qa-engineer`).
- **Working:** Pipeline (`pipeline-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`), Validation (`nlp-evaluator`), Pyodide (`pyodide-engineer`), Curator (`dataset-expert`), Graph (`knowledge-graph-expert`).

## References

- Checklist: [test-plan-checklist.md](test-plan-checklist.md)
- Project: [docs/evaluation-and-benchmarks.md](../../../docs/evaluation-and-benchmarks.md), [docs/nltk-research.md](../../../docs/nltk-research.md), [docs/spacy-research.md](../../../docs/spacy-research.md), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) §4.4 (fail-loudly rules)
- Knowledge: `knowledge/qa-engineer/`, `knowledge/nlp-evaluator/`
- Related skills: `browser-testing`, `python-engineering`, `static-json-data-contracts`
- Official (Verified: 2026-12-03): [pytest: How to use skip and xfail](https://docs.pytest.org/en/stable/how-to/skipping.html); [pytest: fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html); [jsonschema for Python](https://python-jsonschema.readthedocs.io/en/stable/)
