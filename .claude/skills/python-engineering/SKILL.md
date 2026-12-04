---
name: python-engineering
description: Write typed, tested, deterministic Python 3.13 modules for EDUINTEL with pinned dependencies, no hidden network access, and pure functions that return JSON-serialisable data. Use when writing or reviewing any Python in nlp/, pipeline/, scripts/ or tests/, or code that must also run under Pyodide (CPython 3.14) in the browser.
when_to_use: Adding a module or function under nlp/ or pipeline/; changing requirements.txt; writing code shared between the build and the Pyodide worker; reviewing Python for determinism, typing or hidden I/O.
---

# Python Engineering

## Purpose

All of EDUINTEL's analysis is Python that runs once, at Netlify build time, and writes static JSON. Some NLTK code also runs in the browser through Pyodide. That code must give the same output for the same input on a laptop, on the Netlify build image and (for shared functions) in Pyodide. This skill sets the coding standard that makes that possible.

## When to use / when not to

Use it for every Python file in `nlp/`, `pipeline/`, `scripts/` and `tests/`. Pair it with `python-build-pipelines` for the build entry point, `static-json-data-contracts` for output shapes and `automated-testing` for tests. Do not use it to justify adding a runtime Python service: there is none on Netlify.

## Procedure

1. **Consult first.** Read your `knowledge/<agent-id>/README.md`, `docs/technical-recommendations.md` §4.2 (pins) and the library research doc (`docs/nltk-research.md`, `docs/spacy-research.md`, `docs/advanced-nlp-methods.md`).
2. **Design pure functions.** Core logic takes plain data (strings, lists, dicts, dataclasses) and returns JSON-serialisable data. I/O (reading `data/`, writing `site/data/`) lives in thin wrappers in `pipeline/`.
3. **Type everything public.** Full annotations on public functions; `TypedDict` or frozen `@dataclass` for record shapes; `from __future__ import annotations` is not needed on 3.13. Avoid `Any` at module boundaries.
4. **Make it deterministic.** Sort before output (`sorted(...)` with explicit keys, including tie-breakers); fix seeds (`random_state=0` for scikit-learn NMF); never depend on dict/set iteration order of unsorted input, wall-clock time, locale or `PYTHONHASHSEED`. Round floats at export (for example 4 decimals).
5. **No hidden network access.** No HTTP calls in `nlp/` or `pipeline/build.py`. OpenAlex/ERIC calls exist only in `pipeline/acquisition/` and run on a developer machine. NLTK data comes from the repo-local `NLTK_DATA` directory; never call `nltk.download()` inside library code (it fails in Pyodide anyway).
6. **Load heavy resources once.** Load the spaCy model once per process (`spacy.load("en_core_web_sm")`), process with `nlp.pipe(texts, batch_size=...)`, and disable unused components.
7. **Fail loudly.** Raise specific exceptions with context (record id, file path); never `except Exception: pass`. Validate inputs at module boundaries.
8. **Pin dependencies.** Exact pins in `requirements.txt` (`nltk==3.9.4`, exact `spacy==3.8.x`, the `en_core_web_sm` 3.8.0 wheel URL, pinned `scikit-learn`). Add a package only with a reason in the handoff.
9. **Keep browser-shared code portable.** Functions the Pyodide worker imports must use only the standard library, `nltk` and `regex`, avoid file-system assumptions beyond the unpacked NLTK data path, and run on both CPython 3.13 (build) and 3.14 (Pyodide 314.0.8).
10. **Test it.** Unit tests in `tests/unit/` for every public function, including edge cases (empty abstract, non-English, very long text); see `automated-testing`.

## EDUINTEL conventions

- Layout: `nlp/nltk_layer.py`, `nlp/spacy_layer.py`, `nlp/patterns/`, `nlp/lexicons/`, `nlp/classification/`, `nlp/advanced/`, `nlp/evaluation/`, `pipeline/acquisition/`, `pipeline/build.py`, `pipeline/export/`.
- Naming: `snake_case` modules and functions; record identifiers as `record_id` (OpenAlex `W...` id or `ERIC:EJ...`); character offsets as `start`/`end` (end exclusive).
- JSON writing: `json.dump(obj, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` for site data, UTF-8 encoding, newline at end.
- Local env: `.venv` (nltk 3.9.4, matching the build pin, measured 2026-12-04).
- Style: PEP 8; docstrings state inputs, outputs and units; lexicons and patterns live in data files under `nlp/lexicons/` and `nlp/patterns/`, not hard-coded in functions.

## Quality checklist

- [ ] Public functions are typed and documented.
- [ ] Core logic is pure; I/O is isolated.
- [ ] Output is identical across two runs (byte-for-byte JSON).
- [ ] No network, no `nltk.download()`, no time-dependent output outside `build_info.json`.
- [ ] New dependencies are pinned and justified.
- [ ] Browser-shared functions use only stdlib + nltk + regex.
- [ ] Unit tests cover normal, edge and failure cases.
- [ ] Errors name the record or file that caused them.

## Common pitfalls

- Stripping negations or hedges during "cleaning" before the hedging and claim analyses run.
- Iterating over a `set` of terms and writing the result unsorted, so JSON diffs on every build.
- Calling `spacy.load` inside a per-record function.
- Version drift: Pyodide runs CPython 3.14 with nltk 3.9.4 while the build runs CPython 3.13; re-run the parity test before quoting browser numbers.
- Exporting NumPy types (`np.float64`), which `json` cannot serialise; convert to built-ins.
- Hard-coding absolute paths; use paths relative to the repo root.

## Who holds this skill

- **Expert ★:** Pipeline (`pipeline-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`).
- **Working:** Curator (`dataset-expert`), Pyodide (`pyodide-engineer`), Graph (`knowledge-graph-expert`), Quality (`qa-engineer`), Validation (`nlp-evaluator`), Architect (`software-architect`).

## References

- Project: [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/nltk-research.md](../../../docs/nltk-research.md), [docs/spacy-research.md](../../../docs/spacy-research.md), [docs/advanced-nlp-methods.md](../../../docs/advanced-nlp-methods.md), [docs/netlify-architecture.md](../../../docs/netlify-architecture.md) §2.4 (Pyodide)
- Knowledge: `knowledge/pipeline-engineer/`, `knowledge/nltk-expert/`, `knowledge/spacy-expert/`, `knowledge/pyodide-engineer/`
- Related skills: `python-build-pipelines`, `static-json-data-contracts`, `automated-testing`
- Official (Verified: 2026-12-03): [typing — support for type hints](https://docs.python.org/3/library/typing.html); [json — JSON encoder and decoder](https://docs.python.org/3/library/json.html); [pip: Repeatable installs](https://pip.pypa.io/en/stable/topics/repeatable-installs/); [Pyodide: using Pyodide in a web worker](https://pyodide.org/en/stable/usage/webworker.html)
