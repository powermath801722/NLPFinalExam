# Testing the Pyodide module Web Worker in Playwright: readiness, timeouts, errors

**Owner:** Quality (`qa-engineer`), with Pyodide (`pyodide-engineer`) · **Verified:** 2026-12-03 against pyodide.org and playwright.dev/python

## Facts the tests rely on

* Pyodide 314.0.8 needs a **module-type worker**: `pyodide.asm.mjs` is an ES module, and classic workers using `importScripts()` are not supported. Create it with `new Worker(url, { type: "module" })`.
* The documented worker pattern starts `loadPyodide()` once at worker start-up (`let pyodideReadyPromise = loadPyodide()`), awaits it in `onmessage`, then calls `loadPackagesFromImports` / `runPythonAsync` and posts `{result, id}` or `{error, id}` back.
* A worker cannot touch the DOM, so readiness must be **posted** to the main thread and reflected in the page.
* Playwright exposes workers: `page.on("worker")` fires when a worker is created; `page.workers` lists them; `worker.url`; `worker.evaluate(expr)`; `worker.on("close")`; and, since v1.57, `worker.on("console")`, `worker.expect_event(...)` (default timeout **30,000 ms**, `0` disables it) and `ConsoleMessage.worker`.
* Measured in this project: a cold NLTK + VADER + punkt_tab run in headless Chromium took **about 4.5 s** and transferred **about 7.5 MiB** (`docs/netlify-architecture.md`, one live run). Treat this as one measurement, not a guarantee; slow CI and mobile links can take much longer.

## Recommended readiness contract (EDUINTEL recommendation)

Make readiness observable and deterministic instead of sleeping:

```js
// site/js/pyodide-worker.mjs (sketch)
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
const ready = (async () => {
  const py = await loadPyodide();
  await py.loadPackage("nltk");
  // mount site/nltk_data/*.zip into the Emscripten FS, set nltk.data.path ...
  return py;
})();
ready.then(() => postMessage({ type: "ready" }),
           (e) => postMessage({ type: "fatal", error: String(e) }));
```

```js
// main thread: reflect state in the DOM for users (aria-live) and tests
worker.onmessage = ({ data }) => {
  if (data.type === "ready") status.dataset.state = "ready";
  if (data.type === "fatal") status.dataset.state = "error";
};
```

## Test patterns

```python
import pytest
from playwright.sync_api import Page, expect

PYODIDE_READY_MS = 120_000   # generous budget for cold CDN download + wasm compile in CI

@pytest.mark.browser
@pytest.mark.slow
def test_worker_is_module_and_becomes_ready(page: Page):
    with page.expect_event("worker") as w_info:          # page-level worker event
        page.goto("/analyze.html")
    worker = w_info.value
    assert worker.url.endswith("/js/pyodide-worker.mjs")
    status = page.get_by_test_id("pyodide-status")
    expect(status).to_have_attribute("data-state", "ready", timeout=PYODIDE_READY_MS)

@pytest.mark.browser
@pytest.mark.slow
def test_live_analysis_matches_build_output(page: Page):
    page.goto("/analyze.html")
    expect(page.get_by_test_id("pyodide-status")).to_have_attribute(
        "data-state", "ready", timeout=PYODIDE_READY_MS)
    page.get_by_label("Paste an abstract").fill(GOLDEN_ABSTRACT)
    page.get_by_role("button", name="Analyze").click()
    expect(page.get_by_test_id("token-count")).to_have_text(str(GOLDEN["token_count"]), timeout=30_000)
    # golden values come from running the same nlp/nltk_layer.py function at build time (nltk 3.9.4)

@pytest.mark.browser
def test_cdn_failure_is_reported_not_hung(page: Page):
    page.route("**/cdn.jsdelivr.net/pyodide/**", lambda r: r.abort())
    page.goto("/analyze.html")
    expect(page.get_by_test_id("pyodide-status")).to_have_attribute("data-state", "error", timeout=30_000)
    expect(page.get_by_role("alert")).to_be_visible()
```

Also capture worker console errors: attach `worker.on("console", ...)` inside a `page.on("worker")` handler, or filter page console messages where `msg.worker` is set.

## Timeouts: what to set and why

| Layer | Default | EDUINTEL setting |
|---|---|---|
| `expect` assertion | 5 s | 120 s only for the readiness assertion; defaults elsewhere |
| `worker.expect_event` / `page.expect_event` | 30 s | pass `timeout=` explicitly when waiting on Pyodide |
| pytest test | none built in | keep the `slow` marker so the fast loop can deselect these tests |

Rules: never `wait_for_timeout` to "let Pyodide load"; assert on the state attribute. Fail with a clear message (`expect(..., "Pyodide did not become ready")`). Record the actual time-to-ready in the report (see `performance-checks.md`).

## Privacy check

The live tool promises that pasted text never leaves the browser. Test it: record all requests during an analysis with `page.on("request")` and assert that none has a body containing the pasted text and that none goes to an origin other than the site and `cdn.jsdelivr.net`.

## Sources

* Pyodide, "Using Pyodide in a web worker" (module-worker note and example): https://pyodide.org/en/stable/usage/webworker.html. Verified: 2026-12-03.
* Playwright Python `Worker` class: https://playwright.dev/python/docs/api/class-worker. Verified: 2026-12-03.
* Playwright Python `ConsoleMessage` (`worker` property, v1.57): https://playwright.dev/python/docs/api/class-consolemessage. Verified: 2026-12-03.
* Playwright Python assertions (5 s default, custom timeouts): https://playwright.dev/python/docs/test-assertions. Verified: 2026-12-03.
* Playwright Python network (route/abort, request events): https://playwright.dev/python/docs/network. Verified: 2026-12-03.
* Project measurement (about 4.5 s, about 7.5 MiB): `docs/netlify-architecture.md` and `docs/technical-recommendations.md` §2. Verified: 2026-12-03 (read, not re-measured).
* `page.expect_event("worker")` is inferred from the documented `page.on("worker")` event plus Playwright's generic `expect_event`. The Page API page was not fetched; confirm before use.

## How this applies to EDUINTEL

* Deliverables under test: `site/js/pyodide-worker.mjs`, `site/py/live_nltk.py`, `site/nltk_data/*.zip`.
* The parity test (same input gives the same tokens and VADER sentence scores in the build and in the browser) is the guard on the `nltk==3.9.4` pin. It must fail loudly if the build and Pyodide NLTK versions diverge.
* The JS EntityRuler matcher panel must show its label ("spaCy patterns applied in-browser by a JS matcher — not the spaCy model"). Assert that text in the same test.
