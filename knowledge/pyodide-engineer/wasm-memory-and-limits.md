# WebAssembly and browser memory limits for Pyodide

Owner: `pyodide-engineer`. Verified: 2026-12-03 (MDN pages read via Firecrawl; Pyodide docs via curl).

## WebAssembly memory basics (MDN, `WebAssembly.Memory()`)

- A wasm instance's linear memory is a `WebAssembly.Memory`. Its `buffer` is a resizable `ArrayBuffer` (or a `SharedArrayBuffer` for shared memory).
- "A WebAssembly page has a constant size of 65,536 bytes, i.e., 64KiB."
- With 32-bit addressing (`address: "i32"`, the default), `initial` cannot exceed 65,536 pages. MDN: "2^16 pages is equivalent to 4GiB ... which is the maximum range that a Wasm module can address with 32-bit addressing."
- `maximum` is only "a hint to the engine to reserve memory up front. However, the engine may ignore or clamp this reservation request."
- Allocation can throw `RangeError` "if the User Agent is otherwise out of memory".

## What that means for Pyodide 314.0.8

- The lockfile `info.arch` is **`wasm32`** (fetched 2026-12-03). Pyodide's heap is therefore at most 4 GiB of address space, and real browsers and devices may give much less.
- The Pyodide docs pages we read (FAQ, Python compatibility, JS API) **do not state a per-browser memory limit**. We have no verified figure for mobile browsers. Treat per-device limits as unknown and measure.
- 314.0.8 fixed `PyProxy.getBuffer()` "when the address of the buffer is larger than 2GB" (changelog). Heaps above 2 GB are a real case for some users. They are not expected for us.

## Measured heap (Node 22, 2026-12-03)

After `loadPyodide({packages: ["nltk"]})`, unpacking English `punkt_tab` and `stopwords`, writing `vader_lexicon.zip`, and one analysis:

```js
py._module.HEAPU8.length   // 45,350,912 bytes ≈ 43.25 MiB
```

- This is the wasm linear-memory size in Node. `_module` is internal, so use it for diagnostics only.
- It does not include the JS heap, the compiled wasm code, or browser overhead.
- **Browser memory was not measured** (also listed as untested in `docs/netlify-architecture.md` §5).
- Next step: measure in Chromium with `performance.measureUserAgentSpecificMemory()` (requires cross-origin isolation; not verified for our setup) or DevTools heap snapshots. Record the result in `reports/`.

## Other runtime limits (Pyodide docs)

- **No threads or processes.** FAQ: "fork and pthreads do not work in Pyodide". Threading, multiprocessing or subprocess "will raise a RuntimeError".
- **Removed stdlib modules** to save size, including `curses`, `dbm`, `ensurepip`, `fcntl`, `tkinter`, `venv` and `resource` (Python compatibility page).
- `decimal` has only the C implementation. `pydoc` help needs `loadPackage('pydoc_data')`. `zoneinfo` needs `tzdata`. OpenSSL-backed `hashlib` algorithms and real `ssl` are unavailable.
- **Synchronous network calls** cannot be used on the main thread (`pyodide.http`).
- **CPU**: single-threaded wasm. Our measured analysis call took about 1.5 s in Node for a short text, including first-time imports and VADER lexicon parsing. This is not a browser benchmark.

## Keeping memory small

1. Load only `nltk` (and its `regex` dependency). No numpy or scikit-learn in the browser.
2. Ship English-only `punkt_tab` (103 KB zipped) instead of all languages (4.3 MB zipped). Keep `vader_lexicon` zipped. Leave WordNet out.
3. Cap input size before it reaches Python, for example about 20,000 characters (our proposal, not a measured limit), so a pasted book cannot exhaust the worker. Tell the user why.
4. Build `SentimentIntensityAnalyzer()` once per worker, not per call.
5. On a fatal error or after N analyses, `worker.terminate()` and recreate it. This frees the whole wasm memory.

## How this applies to EDUINTEL

- The analyser page states the requirement plainly: "needs a modern browser; downloads about 7.5 MB once; may be slow on older phones".
- `site/js/analyzer.js` enforces the input cap and the watchdog timeouts (see `web-workers.md`). It catches `RangeError` and out-of-memory failures and shows "Your browser ran out of memory; corpus views still work".
- `qa-engineer` adds a browser-memory measurement to `tests/benchmarks` with Chromium and a 360 px mobile viewport. The number goes in `reports/performance.md`, with method and n.

## Sources (Verified: 2026-12-03)

- MDN `WebAssembly.Memory()` constructor: https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/Memory/Memory (fetched via Firecrawl)
- Pyodide FAQ (threading): https://pyodide.org/en/stable/usage/faq.html
- Pyodide Python compatibility (removed and limited modules): https://pyodide.org/en/stable/usage/wasm-constraints.html
- Pyodide changelog (314.0.8 getBuffer > 2 GB fix): https://pyodide.org/en/stable/project/changelog.html
- Lockfile `info.arch`: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json
- Measurement: `pyo/kbtest.mjs` (Node 22, this session).
- Not verified: per-browser and mobile memory ceilings, and browser memory use of our worker.
