# Loading Pyodide: `loadPyodide`, `indexURL`, version pinning

Owner: `pyodide-engineer`. Verified: 2026-12-03. Pyodide 314.0.8 (released 2026-11-13, changelog), CPython 3.14.2.

## Versioning context

- Pyodide moved from `0.x` to a CPython-based scheme. **314.x** is built on Python 3.14, and 314.0.0 (2026-06-09) upgraded to Python 3.14.2 with Emscripten 5.0.3 (an ABI break).
- The stable docs at pyodide.org are titled "Version 314.0.8".
- 314.0.0 renamed `pyodide.asm.js` to **`pyodide.asm.mjs`**. "Classic (non-module) workers: No longer supported" (changelog). See `web-workers.md`.

## The loader

```js
// ES module (what our worker uses)
const INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const { loadPyodide } = await import(INDEX_URL + "pyodide.mjs");
const pyodide = await loadPyodide({ indexURL: INDEX_URL, packages: ["nltk"] });
```

`async loadPyodide(options={})` "Load[s] the main Pyodide wasm module and initialize[s] it" and returns the Pyodide API. Selected `PyodideConfig` options from the JS API page:

| option | meaning (docs) |
|---|---|
| `indexURL` | URL for the runtime and packages. Default: the URL `pyodide.mjs`/`pyodide.js` was loaded from, minus the file name. The docs recommend leaving it unchanged: "providing an incorrect value can cause broken behavior". |
| `packages` | packages to load during initialisation. The docs say this is "more efficient because the packages are downloaded while Pyodide bootstraps itself" |
| `lockFileURL` | defaults to `${indexURL}/pyodide-lock.json`; custom lock files can be produced with `micropip.freeze()` |
| `checkAPIVersion` | default true; throws if the core and JS package versions differ |
| `stdout` / `stderr` / `stdin` | stream handlers (see also `pyodide.setStdout`) |
| `fullStdLib` | deprecated, no effect (since 314.0.0 the stdlib is no longer unvendored) |
| `env`, `jsglobals`, `stdLibURL`, `packageBaseUrl`, `packageCacheDir` | advanced; we do not use them |

The quickstart and loading-packages pages still show a classic `<script src=".../pyodide.js">` on the **main thread**. A module import of `pyodide.mjs` is what works in a module worker.

## CDN URLs (docs: "Downloading and deploying")

- Pyodide is on jsDelivr at `https://cdn.jsdelivr.net/pyodide/v<version>/full/`. A `/debug/` variant has an unminified `pyodide.asm.mjs`.
- `.../pyodide/dev/full/` is "Re-deployed for each commit on main, no browser caching, should only be used for testing". **Never use dev or an unpinned version in production.**
- Self-hosting: "Any service that hosts static files and that correctly sets the WASM MIME type and CORS headers will work."

## Measured (Node 22, npm `pyodide` 314.0.8, 2026-12-03)

```js
import { loadPyodide } from "pyodide";              // npm package, Node
const t0 = performance.now();
const py = await loadPyodide({ packages: ["nltk"] });
// load with nltk: 2,053 ms; py.version is 314.0.8; Python 3.14.2
```

In headless Chromium from jsDelivr (`docs/netlify-architecture.md` §2.5):
- `loadPyodide()` resolved at 2.59–2.70 s
- `loadPackage(['nltk'])` was done at 3.04–3.11 s
- the first NLTK result came at 4.45–4.76 s, on a cold cache and a datacenter link

## Error handling

- `loadPyodide` rejects if the wasm fails to fetch or compile. Under a CSP without `'wasm-unsafe-eval'`, the measured symptom was only a console warning, "wasm instantiation failed!", and **the promise never settled** (our 60 s timeout fired). See `security-csp.md`.
- Always wrap initialisation in a timeout and post an explicit error state to the UI.

```js
const withTimeout = (p, ms) => Promise.race([p, new Promise((_, rej) =>
  setTimeout(() => rej(new Error(`Pyodide init timeout after ${ms} ms`)), ms))]);
const py = await withTimeout(loadPyodide({ indexURL: INDEX_URL, packages: ["nltk"] }), 60000);
```

## How this applies to EDUINTEL

- `site/js/pyodide-worker.mjs` hard-codes `INDEX_URL` with `v314.0.8`. The version string also goes into the result JSON and the methodology page.
- Prefer `loadPyodide({ packages: ["nltk"] })` over a separate `loadPackage` call (documented as more efficient; not separately measured by us).
- Initialise **lazily**, only when the user opens "Analyze Your Own Research". Corpus browsing never waits for Pyodide.
- A Playwright test (`tests/browser/`) asserts the worker reaches "ready" within a budget and that a CSP or network failure shows a readable error, not a spinner forever.

## Sources (Verified: 2026-12-03)

- Pyodide JS API (`loadPyodide`, `PyodideConfig`): https://pyodide.org/en/stable/usage/api/js-api.html
- Quickstart: https://pyodide.org/en/stable/usage/quickstart.html
- Downloading and deploying: https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- Changelog (314.0.0 and 314.0.8): https://pyodide.org/en/stable/project/changelog.html
- Measurements: `pyo/kbtest.mjs` (Node) and `kb/csp/` Playwright test (this session); `docs/netlify-architecture.md` §2.5.
