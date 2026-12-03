# pytest essentials: fixtures, parametrize, markers, tmp_path, selection, configuration

**Owner:** Quality (`qa-engineer`) · **Verified:** 2026-12-03 against docs.pytest.org (stable; pytest 9.x) via Firecrawl. PyPI latest: **pytest 9.2.0**; local `.venv`: `pytest 9.2.0`.

## Fixtures

A fixture is a function decorated with `@pytest.fixture`; a test requests it by naming it as an argument. Put shared fixtures in `conftest.py`. Use `yield` for teardown: code after the `yield` runs after the test, and teardown runs in reverse order of setup.

Scopes: `function` (default), `class`, `module`, `package`, `session`. A fixture is created when first requested and destroyed at the end of its scope. `autouse=True` applies a fixture without it being requested.

```python
# tests/conftest.py
import json, pathlib, pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

@pytest.fixture(scope="session")
def fixture_records():
    """Small, committed corpus used by unit and integration tests."""
    return json.loads((ROOT / "tests/fixtures/records_small.json").read_text(encoding="utf-8"))

@pytest.fixture(scope="session")
def built_site(tmp_path_factory, fixture_records):
    """Run the build once per session into a temp dir and return its path."""
    out = tmp_path_factory.mktemp("site")
    from pipeline.build import build          # planned API, see docs/technical-recommendations.md
    build(records=fixture_records, out_dir=out)
    yield out                                  # teardown: pytest keeps the last 3 basetemp runs
```

## Parametrize

`@pytest.mark.parametrize("arg1,arg2", [(...), (...)])` runs a test once per tuple. Stacked decorators give the cartesian product. `pytest.param(..., marks=pytest.mark.xfail)` marks one case. Parameter values are passed as-is (not copied), so do not mutate shared lists or dicts.

```python
@pytest.mark.parametrize("text,expected_label", [
    ("ChatGPT improved essay scores", "AI_SYSTEM"),
    ("Students used Khan Academy", "EDU_TECH"),
    ("K-12 teachers were surveyed", "POPULATION"),
])
def test_entity_ruler_labels(nlp, text, expected_label):
    assert expected_label in {e.label_ for e in nlp(text).ents}
```

## Markers

Built-ins include `skip`, `skipif`, `xfail`, `parametrize`, `usefixtures` and `filterwarnings`. Register custom markers in configuration; unregistered markers emit a warning, and with `--strict-markers` (or `strict_markers = true`) they become errors. Marks have **no effect on fixtures**.

## tmp_path

`tmp_path` is a per-test `pathlib.Path` temporary directory. `tmp_path_factory` is session-scoped and creates directories with `mktemp()`. By default pytest keeps the last 3 runs' base directories (`tmp_path_retention_count` / `tmp_path_retention_policy`). `--basetemp=DIR` is **cleared blindly** before each run, so only point it at a dedicated directory. `tmpdir` is the legacy `py.path` version; prefer `tmp_path`.

## Selecting tests

```bash
pytest tests/unit                          # a directory
pytest tests/unit/test_nltk_layer.py::test_vader_sentence_level
pytest -k "vader and not slow"             # keyword expression (case-insensitive)
pytest -m browser                          # marker expression
pytest -m "not slow and not browser"       # fast inner loop
pytest --durations=10 --durations-min=1.0  # slowest tests
python -m pytest ...                       # also adds the cwd to sys.path
```

## Configuration

pytest reads the first matching file walking up from the common ancestor of the arguments: `pytest.toml`/`.pytest.toml` (9.0+), `pytest.ini`/`.pytest.ini`, `pyproject.toml` (with `[tool.pytest]` or `[tool.pytest.ini_options]`), `tox.ini`, `setup.cfg`. Options from several files are **never merged**; the first match wins. `[tool.pytest]` with native TOML types requires pytest ≥ 9.0; `[tool.pytest.ini_options]` works from 6.0.

```toml
# pyproject.toml  (EDUINTEL recommendation)
[tool.pytest]
minversion = "9.0"
testpaths = ["tests"]
addopts = ["-ra", "--strict-markers"]
markers = [
  "slow: long-running (deselect with -m 'not slow')",
  "browser: Playwright tests that need a served site/",
  "benchmark: scores against the held-out benchmark",
  "integration: runs pipeline.build on the fixture corpus",
]
```

The equivalent `pytest.ini` uses `[pytest]`, `strict_markers = true`, and an indented `markers =` list.

## Sources

* How to use fixtures: https://docs.pytest.org/en/stable/how-to/fixtures.html. Verified: 2026-12-03.
* How to parametrize: https://docs.pytest.org/en/stable/how-to/parametrize.html. Verified: 2026-12-03.
* How to mark test functions: https://docs.pytest.org/en/stable/how-to/mark.html. Verified: 2026-12-03.
* Temporary directories: https://docs.pytest.org/en/stable/how-to/tmp_path.html. Verified: 2026-12-03.
* How to invoke pytest: https://docs.pytest.org/en/stable/how-to/usage.html. Verified: 2026-12-03.
* Configuration: https://docs.pytest.org/en/stable/reference/customize.html. Verified: 2026-12-03.
* Version: https://pypi.org/pypi/pytest/json (9.2.0, requires Python ≥ 3.10) and `.venv/bin/python -m pytest --version` → pytest 9.2.0. Verified: 2026-12-03.

## How this applies to EDUINTEL

* Layout: `tests/unit` (NLTK/spaCy functions, classifiers), `tests/integration` (`pipeline.build` end to end on `tests/fixtures/`), `tests/browser` (Playwright, marker `browser`), `tests/benchmarks` (marker `benchmark`, writes `reports/nlp-evaluation.md` inputs).
* Session-scope expensive objects: the spaCy `nlp` pipeline (`en_core_web_sm` 3.8.0 plus EntityRuler) and one build of the fixture corpus. Function scope for anything a test mutates.
* `--strict-markers` stops a typo such as `@pytest.mark.brwoser` from silently creating an unselected category.
* `CLAUDE.md` §8: never `skip` or `xfail` a failing test to get green. An `xfail` needs a linked finding and a reason string, and is reported in `reports/test-report.md`.
* The benchmark tests must load `data/annotations/` only. A test asserting that no benchmark id appears in the development sample protects the held-out rule.
