# Pyodide constraints for the "Analyze Your Own Research" feature

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 against pyodide.org (stable docs, version 314.0.8) and cdn.jsdelivr.net; the live browser test is in `docs/netlify-architecture.md` §2.5

## Version and distribution

- The stable docs are titled "Version 314.0.8" ([Pyodide changelog](https://pyodide.org/en/stable/project/changelog.html)). The project's earlier research recorded CPython 3.14.2 from the lockfile `info` block and nltk 3.9.4 + regex in the package list ([pyodide-lock.json](https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json)).
- The recommended CDN `indexURL` is `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` ([Downloading and deploying](https://pyodide.org/en/stable/usage/downloading-and-deploying.html)). jsDelivr serves the pinned files with `content-type: text/javascript`, `access-control-allow-origin: *` and `cache-control: public, max-age=31536000` (curl, 2026-12-03).

## Constraints that shape our design

| Constraint | Source | Consequence |
|---|---|---|
| **Classic workers no longer supported.** 314.0.0 renamed `pyodide.asm.js` to `pyodide.asm.mjs`; "Classic (non-module) workers: No longer supported". | [Changelog](https://pyodide.org/en/stable/project/changelog.html) | Create the worker with `new Worker(url, { type: "module" })`; the Pyodide web-worker guide does the same. |
| **Packages:** use `pyodide.loadPackage()` for packages built into the distribution (it is the right choice "when you are optimizing for size" or loading micropip itself); `micropip.install()` installs pure-Python wheels and Pyodide wasm32 wheels. | [Loading packages](https://pyodide.org/en/stable/usage/loading-packages.html) | `loadPackage(["nltk"])` pulls nltk 3.9.4 and regex from the same CDN; no PyPI traffic. |
| **spaCy is not available** (no spaCy/thinc/blis/cymem/preshed/murmurhash in the lockfile, no wasm wheels on PyPI). | `docs/spacy-research.md`, `docs/netlify-architecture.md` §2.4 | spaCy output for user text is impossible; we export EntityRuler patterns for a JS matcher and label it as not spaCy. |
| **No threads or subprocesses**: "fork and pthreads do not work in Pyodide"; threading/multiprocessing/subprocess attempts fail. | [FAQ](https://pyodide.org/en/stable/usage/faq.html) | Keep the Python code single-threaded; parallelism is not available. |
| **No real sockets**: our live test showed `nltk.download()` failing with "TLS not supported in this environment". | `docs/netlify-architecture.md` §2.4 | Ship NLTK data as static zips under `site/nltk_data/` and load them into the in-memory file system; never call `nltk.download()` in the browser. |
| **Download size** ~7.5 MiB transferred on a cold load (Pyodide + NLTK + data); 4.5–4.8 s to first result on a fast datacenter link. | measured, `docs/netlify-architecture.md` §2.5 | Lazy-load only when the panel opens; show progress; warn mobile users. |
| **Main-thread blocking**: in the worker test the UI thread kept firing its 50 ms timer (93 of ~94 ticks). | same | Always run Pyodide in the worker, never on the main thread. |
| **No cross-origin isolation needed**: the test ran without COOP/COEP headers. | same | No special Netlify headers required for Pyodide. |

## Interface contract between UI and worker

```js
// main thread (site/js/analyze.js)
const worker = new Worker("/js/pyodide-worker.mjs", { type: "module" });
worker.postMessage({ id: 1, type: "analyze", text });   // plain data only
worker.onmessage = ({ data }) => { /* {id, type: "result"|"progress"|"error", payload} */ };
```

```js
// site/js/pyodide-worker.mjs (module worker)
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
const pyodide = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/" });
await pyodide.loadPackage(["nltk"]);
// fetch /nltk_data/3.9.4/*.zip, unpack into /nltk_data, then nltk.data.path.insert(0, "/nltk_data")
```

Messages are copied with the structured clone algorithm, so they must be plain objects, arrays and strings (functions and DOM nodes throw `DataCloneError`; see `knowledge/frontend-engineer/web-workers.md`). Python results should be converted to JSON-compatible dicts before posting.

## Security and privacy implications

- The CSP must allow `https://cdn.jsdelivr.net` in `script-src` and `connect-src`, plus `'wasm-unsafe-eval'` (MDN: without it, WebAssembly "is blocked from loading and executing"). Whether Pyodide also needs `'unsafe-eval'` is **UNVERIFIED**; test it.
- Subresource Integrity applies to `<script>` and `<link>` elements, not to an `import` inside a worker or to `fetch()` of the wasm file. Our integrity control for Pyodide is the **exact version pin** in the URL plus the CSP host allowlist (see `static-site-security.md`).
- User text stays in the worker's memory; the worker never posts it anywhere except back to the page.

## How this applies to EDUINTEL

- Pin Pyodide to `v314.0.8` in exactly one constant (`site/js/config.js`), templated from the build so `build_info.json` records it.
- Keep build and browser NLTK identical (`nltk==3.9.4`), and record both versions on the methodology page.
- The browser feature list is NLTK tokenisation, sentence splitting, stopwords, VADER (sentence-level, labelled exploratory), hedge/booster lexicon matches, plus the JS pattern matcher. Nothing claims spaCy.
- QA (`tests/browser/`) must cover: worker ready, first result, error path when jsDelivr is blocked, and no CSP violations.

## Sources

- Pyodide changelog (314.0.x): https://pyodide.org/en/stable/project/changelog.html (Verified: 2026-12-03)
- Pyodide, Using Pyodide in a web worker: https://pyodide.org/en/stable/usage/webworker.html (Verified: 2026-12-03)
- Pyodide, Loading packages: https://pyodide.org/en/stable/usage/loading-packages.html (Verified: 2026-12-03)
- Pyodide, FAQ (threading): https://pyodide.org/en/stable/usage/faq.html (Verified: 2026-12-03)
- Pyodide, Downloading and deploying (CDN indexURL): https://pyodide.org/en/stable/usage/downloading-and-deploying.html (Verified: 2026-12-03)
- jsDelivr headers for `pyodide.mjs` (curl): https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs (Verified: 2026-12-03)
- MDN CSP `script-src` (`'wasm-unsafe-eval'`): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src (Verified: 2026-12-03 via Firecrawl)
- Project measurements: `docs/netlify-architecture.md` §2.4–2.5; `docs/spacy-research.md`
