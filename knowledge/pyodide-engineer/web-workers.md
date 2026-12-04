# Running Pyodide in a module Web Worker

> **Superseded in part by ADR-0002 (2026-12-04):** the binding worker protocol is page→worker `{type: "analyze", id, text}`; worker→page `{type: "status", stage}`, `{type: "result", id, result}`, `{type: "error", id, message}`, with a 60 s page-side timeout. Message shapes below are the original research.

Owner: `pyodide-engineer`. Verified: 2026-12-03. Pyodide 314.0.8.

## The rule since 314.0.0

The changelog (314.0.0, 2026-06-09) lists this as a BREAKING CHANGE:

> "`pyodide.asm.js` has been renamed to `pyodide.asm.mjs` to properly indicate it is an ES module."

Under "affects" it says: "Classic (non-module) workers: No longer supported".

The web-worker docs page agrees: "Pyodide requires a module-type worker because pyodide.asm.mjs is an ES module. Classic workers using importScripts() are not supported."

```js
const worker = new Worker("/js/pyodide-worker.mjs", { type: "module" }); // required
```

Service workers must statically import `createPyodideModule` from `pyodide.asm.mjs` (changelog). This is not relevant to us.

## Why a worker (docs)

- "Running them in the main thread blocks the UI. Using a web worker is advantageous because the Python code runs in a separate thread from your UI."
- The cost: workers "cannot directly share globals" with the main thread and "cannot directly manipulate the DOM". Everything goes through `postMessage`.

## Docs pattern (abridged from "Using Pyodide in a web worker")

```js
// webworker.mjs
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
let pyodideReadyPromise = loadPyodide();
self.onmessage = async (event) => {
  const pyodide = await pyodideReadyPromise;
  const { id, python, context } = event.data;
  ...
  self.postMessage({ result, id });   // or { error: error.message, id }
};
```

The docs' consumer side tags each request with an `id` and resolves the matching promise.

## EDUINTEL worker (tested shape; Chromium, `docs/netlify-architecture.md` §2.5)

```js
// pyodide-worker.mjs
const INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const { loadPyodide } = await import(INDEX_URL + "pyodide.mjs");
const ready = (async () => {
  const py = await loadPyodide({ indexURL: INDEX_URL, packages: ["nltk"] });
  await installNltkData(py);                 // fetch zips -> FS (virtual-file-system.md)
  await py.runPythonAsync(LIVE_NLTK_SOURCE); // defines analyze(text) -> JSON string
  return py;
})();
ready.then(() => self.postMessage({ type: "ready" }),
           (e) => self.postMessage({ type: "error", error: String(e) }));
self.onmessage = async (ev) => {
  const py = await ready;
  try {
    const json = py.globals.get("analyze")(ev.data.text);   // returns a str -> JS string
    self.postMessage({ type: "result", id: ev.data.id, json });
  } catch (e) {
    self.postMessage({ type: "error", id: ev.data.id, error: String(e) });
  }
};
```

Measured in headless Chromium (cold cache, datacenter link):
- worker "ready" at **4.64 s**, first result at 4.69 s
- 7.51 MiB transferred
- on the main thread, 93 of about 94 expected 50 ms timer ticks fired, so the **UI was not blocked**

That test used a later `loadPackage(["nltk"])` call. The `packages:` option in the snippet is the documented, equivalent alternative.

## Message protocol

Return **JSON strings**, not PyProxies. Proxies cannot cross `postMessage`, and strings avoid leaks. In Python, `json.dumps(result)`. In JS, `JSON.parse`.

| direction | message |
|---|---|
| UI → worker | `{type: "analyze", id, text}` |
| worker → UI | `{type: "progress", stage}`, `{type: "ready"}`, `{type: "result", id, json}`, `{type: "error", id?, error}` |

- Release PyProxies you keep (`analyze` above is fetched per call). Since 314.0.0, `PyProxy` has `[Symbol.dispose]`, so `using` blocks work where supported (changelog).

## Failure handling

- `worker.onerror` catches script and import failures (for example a blocked CDN).
- A CSP that blocks wasm **did not produce an error message to the page** in our test. Only the console warned, and init hung. Add a watchdog timeout (60 s) on "ready" and on each analysis (for example 20 s), and offer "retry" or "terminate and restart" (`worker.terminate()`).
- Python exceptions surface as JS errors from the `analyze` call. Catch them and post `{type: "error"}`.
- Threads, multiprocessing and subprocess raise `RuntimeError` in Pyodide (FAQ), so the worker is single-threaded Python. Long analyses block only the worker.

## Browser support

- Module workers are needed. Which older browsers lack them was **not verified** (`docs/netlify-architecture.md` §4.8).
- 314.0.8 notes that stack switching "now works with Safari on iOS", dropping iOS 18.0–18.5 (changelog). We do not rely on stack switching.
- Safari and Firefox were not tested by us.

## How this applies to EDUINTEL

- `site/js/pyodide-worker.mjs` follows the shape above. `site/js/analyzer.js` creates it lazily on first open of "Analyze Your Own Research" and announces progress and ready states through an ARIA live region.
- Results are labelled "computed in your browser".
- A Playwright test (`tests/browser/test_pyodide_worker.py`) asserts the module worker reaches "ready", the JSON matches the build schema, no console errors occur, and the main thread keeps ticking.

## Sources (Verified: 2026-12-03)

- Using Pyodide in a web worker: https://pyodide.org/en/stable/usage/webworker.html
- Changelog (314.0.0 module-worker requirement; 314.0.8 Safari note): https://pyodide.org/en/stable/project/changelog.html
- FAQ (threading/multiprocessing): https://pyodide.org/en/stable/usage/faq.html
- Measurements: `docs/netlify-architecture.md` §2.5; CSP hang observed in the `kb/csp/` Playwright test (this session, see `security-csp.md`).
