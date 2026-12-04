# Browser analysis: "Analyze Your Own Research" (Pyodide + NLTK)

Owner: Pyodide (`pyodide-engineer`). Written 2026-12-04. Numbers are from `reports/pyodide-performance.{json,md}` (run of `node tests/browser/test_pyodide_worker.mjs`, 2026-12-04, headless Chromium 158.0.8127.88, Playwright 1.63.0, n = 1 per row, datacenter link).

## 1. Research question

How does a visitor's pasted text get analysed with NLTK entirely in their browser, what are the limits, what did it cost to load, and what can we verify about privacy?

## 2. How it works

| Piece | File | Runs where | Produced by |
|---|---|---|---|
| Page client | `site/js/analyzer-client.js` | main thread | Pyodide |
| Module worker | `site/js/pyodide-worker.mjs` | Web Worker (module) | Pyodide |
| Python wrapper | `site/py/live_nltk.py` | Pyodide (CPython 3.14.2, nltk 3.9.4) | Pyodide |
| NLTK core | `site/py/nltk_core.py` | Pyodide; byte-identical copy of `nlp/nltk_core.py` | Lex; copied by `scripts/dev/stage_browser_assets.py` (Pipeline reuses its logic) |
| NLTK data zips | `site/nltk_data/{tokenizers/punkt_tab,corpora/stopwords,sentiment/vader_lexicon}.zip` (about 194 KB, English only) | fetched into `/nltk_data` in the Emscripten FS | Lex; copied as above, SHA-256 verified |
| Entity matcher | `site/js/pattern-matcher.js` over `/data/entity_patterns.json` | main thread (JS) | Syntax (matcher and patterns) |

Flow: textarea, then `analyzer.analyze(text)`. The client posts `{type:"analyze", id, text}` to the worker (ADR-0002) and, in parallel, runs `matchEntities(text, patterns)` on the main thread. The worker loads Pyodide 314.0.8 from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`, calls `loadPackage(["nltk"])`, fetches the three zips, `/py/nltk_core.py` and `/py/live_nltk.py`, writes them into the FS, runs a warm-up analysis and posts `ready`. `analyze()` in Python returns a JSON string `{computed, env, result}`; the worker posts `{type:"result", id, result, computed, env}`. The client resolves `{...result, computed, env, entities}`.

Status stages in the measured order: `loading-pyodide`, `loading-nltk`, `loading-data`, `ready`, then `analyzing` and back to `ready` per request. Timeouts: 60 s init (worker), 15 s per analysis (worker, stops waiting only), 60 s page-side per request with worker termination and a fresh worker on next use. Input limit: 20,000 characters, enforced in the client, the worker and the Python wrapper, with the message "Text is N characters; the limit is 20,000. Please paste a shorter excerpt."

### Zipped data lookup works in Pyodide [MEASURED]

The three zips are written to `/nltk_data/<sub>/<name>.zip` unchanged, and `nltk_core` finds `tokenizers/punkt_tab.zip/punkt_tab/english/`, `corpora/stopwords.zip/stopwords/english` and `sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt` inside them. No unpacking is needed. The 3-abstract parity test below shows identical output to native CPython, so the tokenizer, stoplist and VADER lexicon all load correctly from zips. The unpack fallback was not needed and is not implemented.

## 3. Labels shown to users

* Method label in the result: `"computed in your browser"` (`result.method_label`); `computed: "in your browser (Pyodide)"`.
* ADR-0002 parity note, verbatim (`result.parity_note`): "Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus uses spaCy sentence boundaries, so results can differ slightly."
* Entities (`entities.label`): "spaCy patterns applied in-browser by a JS matcher — not the spaCy model". If `/data/entity_patterns.json` is missing or invalid, `entities.available` is `false` with a `reason`, and the NLTK results still render (tested with a 404).

## 4. Limits

* No spaCy model in Pyodide 314.0.8 (no wasm wheels). The JS matcher applies only the exported phrase and token patterns; LEMMA/POS patterns are skipped (`meta.skipped`), and its tokenizer is not spaCy's.
* Sentences come from NLTK Punkt with Lex's abbreviation patch, not spaCy; counts can differ from the corpus.
* 20,000-character cap; `.txt` and `.md` upload only (`readLocalFile`, FileReader, local). PDF is not supported.
* A synchronous Python call cannot be interrupted; the only true abort is `terminate()` and a restart, which re-initialises (cold-ish).
* About 7.63 MiB must be downloaded on a first visit (section 5).
* VADER output is exploratory, sentence-level tone and does not measure whether an intervention works.
* Tested in Chromium only. Firefox and Safari are UNVERIFIED. The iPhone run is a Chromium descriptor emulation (viewport, user agent, touch), not Safari and not a real phone.

## 5. Measurements [MEASURED]

Method: Playwright 1.63.0, headless Chromium 158.0.8127.88, fresh browser context per cold run (empty cache), site served from localhost by `tests/browser/test_pyodide_worker.mjs`, Pyodide from the real jsDelivr. n = 1 per row, run 2026-12-04 on a datacenter link, no CPU or network throttling. Treat as lower bounds. Re-run values are in `reports/pyodide-performance.json`; the second run of the same script (earlier today) gave 5.1 s and 5.8 s, so expect about plus or minus 0.5 s run to run.

| Quantity | Value |
|---|---|
| Cold time to `ready` (desktop) | 5,510 ms (last full run); 5,137 ms and 5,761 ms in two earlier runs |
| Stage timeline (last run) | loading-pyodide at 12 ms, loading-nltk at 3,007 ms, loading-data at 3,553 ms, ready at 5,510 ms |
| First analysis after ready | 16 ms (init includes a warm-up call); second analysis 6 ms |
| Time to first result | ready time plus about 16 ms |
| 20,000-character analysis | 258 ms (197 ms in an earlier run) |
| Cold transfer (response bodies + headers) | 7,999,868 B (7.63 MiB): 7,676,546 B from jsDelivr (7 responses), 323,322 B from this site (11 responses) |
| Warm reload, same context | ready in 4,875 ms; 262,694 B (about 0.25 MiB) transferred. Most of the time is wasm start-up and Python init, not download |
| iPhone 13 emulation | ready in 5,497 ms, no horizontal overflow in the harness; 7,999,161 B (same files) (emulation does not slow the CPU) |
| JS heap, main thread | 9.5 MiB used. `performance.memory` is not exposed inside Chromium workers (checked), so the worker heap and wasm linear memory were not measured directly |
| Whole-browser RSS (coarse, `ps`) | rose from about 230 MiB (browser launched, no page) to about 563 MiB after the cold run (n = 1; includes browser processes, not only the worker) |

Size note: our own files transfer uncompressed from the local test server; Netlify will compress `.py`, `.js` and `.mjs` (compressed size not measured here).

## 6. CSP [MEASURED, Chromium only]

String tested (header form; the `<meta>` form omits `frame-ancestors`, which browsers ignore in meta):

```
default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self'; font-src 'self'; form-action 'none'; base-uri 'self'; frame-ancestors 'none'
```

* As a `<meta http-equiv>` on the harness page: works, zero console errors or CSP violations.
* As an HTTP header on every response including the worker script: works, zero console errors or CSP violations.
* Header form without `'wasm-unsafe-eval'`: the analyser does not start; the page receives `error` "Could not start the analyser: Loading the analyser timed out after 60 s" at 60.0 s. This is the init timeout doing its job; there is no hang and no earlier signal (the worker itself posts nothing while WebAssembly compilation is blocked).
* Meta form without `'wasm-unsafe-eval'`: the analysis still succeeded. A page `<meta>` CSP does not govern a same-origin module worker's own script and its fetches; the worker is governed by the CSP on its own response. **Consequence for Netlify:** the `Content-Security-Policy` header must also be set on `/js/pyodide-worker.mjs` (and the `/py/*`, `/nltk_data/*` responses are harmless either way), otherwise `connect-src` does not constrain the worker, where the text is processed. `docs/privacy.md` currently says to set it for `/analyze*` and the worker script; that is confirmed necessary.

## 7. Parity [MEASURED]

Three constructed abstracts (453, 423 and 275 characters; "et al.", "e.g.", "vs.", curly apostrophe, decimals, hedges, negation, K-12, ChatGPT) were run through native CPython (`.venv`, nltk 3.9.4, `site/py/nltk_core.py` with the staged zips) and through the Pyodide worker, both via `to_live_result(analyze_text(text))`. Deep comparison of every field of `result` (the env block is separate and excluded): **0 differing fields** (5, 4 and 5 sentences). This covers n = 3 texts only; it is a regression guard, not proof of equality on all inputs.

## 8. Privacy guarantees and what was verified [MEASURED]

In a run that analysed a text containing a unique canary string: 18 requests, all GET, to the site origin and `cdn.jsdelivr.net` only; 0 WebSockets; 0 requests whose URL or body contained the canary (browser-side events) and 0 on the server side; localStorage, sessionStorage and cookies empty. Code review: `pyodide-worker.mjs` and `analyzer-client.js` make no fetch with user text; the only fetches are static GETs (Pyodide files, zips, `/py/*`, `/data/entity_patterns.json`). Errors are shown locally and are never posted anywhere.

Limits of this evidence: the test shows no leak for one run; `connect-src` still allows jsDelivr, so the guarantee also rests on the code and on there being no server endpoint (see `docs/privacy.md` section 4). jsDelivr and Netlify see ordinary request metadata (IP, user agent) for the static files.

## 9. Integration notes

* `scripts/dev/stage_browser_assets.py` copies `nlp/nltk_core.py` to `site/py/nltk_core.py` and the zips to `site/nltk_data/<sub>/<name>.zip` (plus `SHA256SUMS`), verifying checksums. Generated copies are not hand-edited.
* **Layout conflict to resolve:** ADR-0001 says `site/nltk_data/<package>.zip` (flat); Lex's data and this worker use `site/nltk_data/{tokenizers,corpora,sentiment}/<name>.zip`. The worker's `DATA_FILES` array is the only place to change if Architect wants flat names.
* **Schema note:** `schemas/live_result.schema.json` has `additionalProperties: false`, so `computed` and `env` are not inside `result`; they travel as sibling keys of the worker message and are merged by the client. The client's resolved object (`result` + `computed`, `env`, `entities`) is therefore not schema-valid as a whole, by design.

## 10. Sources

* Pyodide 314.0.8 loading and packages: `knowledge/pyodide-engineer/loading-pyodide.md`, `packages-and-lockfile.md`, `web-workers.md`, `security-csp.md` (Verified 2026-12-03); `docs/netlify-architecture.md` §2.4–2.5; `docs/nltk-research.md` §2.13.
* ADR-0001, ADR-0002, ADR-0004; `docs/privacy.md` §2–5; `schemas/live_result.schema.json`.
* Own measurements: `reports/pyodide-performance.json` (2026-12-04).

## 11. Verified vs. recommended

| Statement | Status |
|---|---|
| Zips mounted as zips work in Pyodide 314.0.8 + nltk 3.9.4 | [MEASURED] |
| CSP above works; missing `'wasm-unsafe-eval'` gives a 60 s init-timeout error | [MEASURED], Chromium only |
| Page-meta CSP does not constrain the module worker | [MEASURED]; header on the worker response needed |
| Firefox/Safari behaviour, real mobile timings, worker heap | UNVERIFIED |
| Set the CSP header on `/js/pyodide-worker.mjs` | [RECOMMENDATION] |
