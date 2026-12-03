# Knowledge base: Quality (`qa-engineer`)

Reference notes Quality reads before writing or running tests. Each note cites official documentation (fetched directly or through Firecrawl) or project files with "Verified: 2026-12-03" and ends with "How this applies to EDUINTEL".

| Note | One line |
|---|---|
| [pytest-essentials.md](pytest-essentials.md) | Fixtures (scope, yield, conftest), parametrize, markers and `--strict-markers`, `tmp_path`, `-k`/`-m` selection, and `pyproject.toml`/`pytest.ini` configuration (pytest 9.2.0). |
| [playwright-python-essentials.md](playwright-python-essentials.md) | Launch, `page.goto`, role-based locators, auto-retrying `expect`, console capture, viewport and mobile emulation, request interception, screenshots, and the pytest plugin. |
| [testing-pyodide-web-worker.md](testing-pyodide-web-worker.md) | Testing the Pyodide 314.0.8 module worker: a readiness contract, worker events, timeouts, failure injection, build/browser parity and privacy checks. |
| [accessibility-testing.md](accessibility-testing.md) | axe-core rules, tags and impacts; running a vendored axe from Python Playwright; keyboard navigation and focus tests. |
| [json-schema-validation.md](json-schema-validation.md) | Validating `site/data/*.json` with jsonschema (Draft 2020-12, `iter_errors`, format checking off by default), semantic checks, and a small fallback validator. |
| [performance-checks.md](performance-checks.md) | Payload budgets on disk, bytes transferred via Resource Timing (including inside the worker), timing marks and build time. |
| [netlify-deploy-verification.md](netlify-deploy-verification.md) | Exact build command in a clean clone and venv, serving `site/` with `python -m http.server`, a broken-link crawler, and Deploy Preview only (no production without the project lead's go-ahead). |

Primary sources: https://docs.pytest.org/en/stable/, https://playwright.dev/python/docs/, https://pyodide.org/en/stable/usage/webworker.html, https://github.com/dequelabs/axe-core, https://python-jsonschema.readthedocs.io/en/stable/validate/, https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/transferSize, https://docs.netlify.com/build/configure-builds/overview/, https://docs.python.org/3/library/http.server.html. Verified: 2026-12-03.
