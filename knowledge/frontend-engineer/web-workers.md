# Web Workers: module workers, postMessage and structured clone

> **Superseded in part by ADR-0002 (2026-12-04):** the binding worker protocol is page→worker `{type: "analyze", id, text}`; worker→page `{type: "status", stage}`, `{type: "result", id, result}`, `{type: "error", id, message}`, with a 60 s page-side timeout. Message shapes below are the original research.

**Owner:** Interface (`frontend-engineer`), shared with Pyodide (`pyodide-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl)

The "Analyze Your Own Research" panel runs Pyodide 314.0.8 and nltk 3.9.4 in a **Web Worker**, so the main thread (filters, charts, focus handling) stays responsive while Python loads (several MiB) and runs. Interface owns the main-thread side (`site/js/analyze.js` and the panel UI). Pyodide owns `site/js/pyodide-worker.mjs` and `site/py/live_nltk.py`. This note is the shared contract.

## Creating a module worker

[MDN, `Worker()` constructor](https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker):

- `new Worker(url, options)`. `options.type` is `"classic"` or `"module"`; the default is `"classic"`.
- **Module workers** may use static `import`. Their script and imports are fetched with CORS. The worker script must be served with a JavaScript MIME type (`text/javascript`). Module code always runs in strict mode.
- A Content Security Policy on the page must allow the worker's script and the origins it imports from. MDN notes that `data:` URLs give the worker an opaque origin, so `blob:` URLs are preferred when a URL must be generated. We do neither: we use a same-origin file.

Pyodide 314 no longer supports classic workers (see `knowledge/software-architect/pyodide-constraints.md`), so `type: "module"` is mandatory, not a style choice.

```js
// site/js/analyze.js (main thread)
let worker;            // created lazily: Pyodide is never on the critical path
let nextId = 1;
const pending = new Map();

function getWorker() {
  if (!worker) {
    worker = new Worker("/js/pyodide-worker.mjs", { type: "module" });
    worker.addEventListener("message", onWorkerMessage);
    worker.addEventListener("error", (e) => showFatal(`Worker failed to start: ${e.message}`));
  }
  return worker;
}

function analyze(text) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    getWorker().postMessage({ id, type: "analyze", text });   // a plain object
  });
}

function onWorkerMessage({ data }) {
  const { id, type, payload } = data;
  if (type === "progress") return updateStatus(payload);       // aria-live region
  const p = pending.get(id);
  if (!p) return;
  pending.delete(id);
  type === "result" ? p.resolve(payload) : p.reject(new Error(payload.message));
}
```

## Message protocol

| Direction | `type` | `payload` |
|---|---|---|
| page → worker | `analyze` | (none; `text` field holds the user's string) |
| worker → page | `progress` | `{ stage: "runtime"\|"packages"\|"nltk_data"\|"running", step, of }` |
| worker → page | `result` | JSON-compatible dict from `live_nltk.py` (tokens, sentences, frequencies, hedges, matcher label) |
| worker → page | `error` | `{ message, stage }` (user-readable; no stack traces in the UI) |

Every message carries `id`, so out-of-order replies are matched correctly.

## Structured clone: what can cross the boundary

`postMessage` copies data with the [structured clone algorithm (MDN)](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Structured_clone_algorithm).

- **Supported** (from MDN's list): primitives, `Array`, `Object` (plain), `Date`, `RegExp`, `Map`, `Set`, `ArrayBuffer`, typed arrays, `Blob`, `File`, `ImageData` and the standard `Error` types.
- **Throws `DataCloneError`:** `Function` objects and DOM nodes.
- **Lost silently:** a `RegExp`'s `lastIndex`, property getters and setters, the prototype chain (class instances arrive as plain objects), and private class fields.

Rules that follow:

1. Post plain JSON-shaped objects only. Never post a callback, an element or a class instance.
2. On the Python side, convert results to plain dicts and lists before they leave the worker (for example `pyodide.ffi.to_js(result, dict_converter=Object.fromEntries)`, or `json.dumps` then `JSON.parse`). Pyodide owns that choice and must test it. A `PyProxy` must never be posted.
3. User text is copied into the worker and stays there. The worker has no reason to call `fetch` with it, and code review should reject any such call (CLAUDE.md privacy rules).

## Error handling and timeouts

- Listen for the worker's `error` event (script failed to load: wrong MIME type, CSP block, network) **and** for `error` messages from inside the worker (Python exceptions).
- Wrap `analyze()` in a timeout (for example 60 s on a cold load). On timeout, call `worker.terminate()`, set `worker = undefined` so the next attempt starts fresh, and tell the user in the live region.
- Disable the Analyze button while a request is pending, and re-enable it on result or error.

## How this applies to EDUINTEL

- The worker is created **only** when the user opens the panel or presses Analyze, never on page load. That keeps the ~7.5 MiB Pyodide download off the critical path (`knowledge/software-architect/static-data-architecture.md`).
- Netlify must serve `/js/pyodide-worker.mjs` as JavaScript. `annotated-netlify-toml.md` in `knowledge/netlify-engineer/` sets the header explicitly. The page CSP must allow `worker-src 'self'`, plus jsDelivr in `script-src` and `connect-src`, plus `'wasm-unsafe-eval'`.
- Progress messages feed a polite live region ("Loading Python runtime… step 1 of 4"), which satisfies the status-message intent of WCAG 4.1.2 and the note in `wcag-22-key-criteria.md`.
- Results are labelled **"computed in your browser"** (NLTK). The pattern-matcher section is labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model". That matcher is plain JS on the main thread or in the worker, never Pyodide spaCy.
- Playwright (QA) asserts the worker reaches `result` on a fixed sample and that no request carrying the sample text leaves the page.

## Sources

- MDN, `Worker()` constructor: https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (Verified: 2026-12-03 via Firecrawl)
- MDN, The structured clone algorithm: https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Structured_clone_algorithm (Verified: 2026-12-03 via Firecrawl)
- Pyodide changelog (classic workers no longer supported; 314.0.8): https://pyodide.org/en/stable/project/changelog.html (Verified: 2026-12-03 via curl; summarised in `knowledge/software-architect/pyodide-constraints.md`)
- Unverified here: the exact `pyodide.ffi.to_js` conversion options for 314.0.8 were not re-read today; Pyodide must confirm them against https://pyodide.org/en/stable/usage/api/python-api/ffi.html.
