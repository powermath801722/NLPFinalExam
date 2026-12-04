# Performance and download size: measured numbers and budgets

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Owner: `pyodide-engineer`. Verified: 2026-12-03. All numbers below are measurements from `docs/netlify-architecture.md` §2.4–2.5 (curl and headless Chromium, 2026-12-03) unless marked "this note".

## Download sizes from jsDelivr, v314.0.8 (measured by curl)

| file | uncompressed bytes | over the wire (as served) |
|---|---:|---:|
| `pyodide.mjs` | 17,758 | 7,220 |
| `pyodide.asm.mjs` | 1,250,259 | 262,080 |
| `pyodide.asm.wasm` | 9,597,892 | 3,439,687 |
| `python_stdlib.zip` | 2,545,550 | 2,505,155 |
| `pyodide-lock.json` | 119,077 | 24,708 |
| `nltk-3.9.4-py3-none-any.whl` | 1,244,614 | 1,227,619 |
| `regex-2026.3.32-...wasm32.whl` | 203,281 | 203,286 |
| **total Pyodide + NLTK** | **~14.98 MB** | **~7.67 MB** |

Notes:
- The zip and wheel files barely compress further, because they are already compressed. The `.wasm` and `.mjs` files do.
- jsDelivr sends `cache-control: public, max-age=31536000` and `access-control-allow-origin: *` for versioned URLs, so warm visits come from the browser cache.
- `pyodide.asm.js` returns 404 since the `.mjs` rename.

Our NLTK data, served from our origin:

| file | bytes |
|---|---:|
| `vader_lexicon.zip` | 90,486 |
| `punkt_tab` English only (repacked) | 103,188 |
| `stopwords` English only (repacked) | 1,213 |
| (do **not** ship) full `punkt_tab.zip` | 4,319,076 |

## Timings (headless Chromium, cold cache, datacenter link)

| milestone | main-thread page (3 runs) | module-worker page |
|---|---|---|
| `loadPyodide()` resolved | 2.59–2.70 s | – |
| `loadPackage(['nltk'])` done | 3.04–3.11 s | – |
| NLTK data in FS | 3.05–3.13 s | – |
| first NLP result | **4.45–4.76 s** | ready 4.64 s, result 4.69 s |
| bytes transferred | **7.51 MiB** | 7.51 MiB |

Additional measurements (this note, 2026-12-03):
- Node 22, npm pyodide, local files, no network: `loadPyodide({packages:["nltk"]})` took 2,053 ms. The first analysis call (imports, VADER init, punkt load, tokenise) took 1,513 ms.
- Chromium worker under a restrictive CSP that allowed wasm: transfer was again **7.51 MiB** (7,872,541 bytes), and VADER gave compound −0.1027 (`kb/csp/` test).

## Estimates (not measurements)

- On a 10 Mbit/s link, 7.5 MiB takes about 6 s, so expect roughly 8–12 s to the first result on a cold load (`docs/netlify-architecture.md`, marked ESTIMATE).
- Self-hosting Pyodide would cost about 0.15 Netlify credits per cold visitor (20 credits/GB). Loading from jsDelivr avoids that.

## What dominates and what we can change

1. `pyodide.asm.wasm` (3.4 MB on the wire) and `python_stdlib.zip` (2.5 MB) make up about 77% of the transfer. They are fixed by the Pyodide version.
2. The nltk wheel is 1.2 MB. It is fixed, unless we vendored a trimmed NLTK, which we will not do: it would break parity.
3. Our data is about 0.2 MB. Shipping English-only `punkt_tab` already saved 4.2 MB.
4. Startup CPU (compiling the wasm, importing NLTK) is about 2–3 s even on fast machines. Lazy loading hides it from users who never open the analyser.

## Budgets for EDUINTEL (proposed)

| metric | budget | how measured |
|---|---|---|
| cold transfer for the analyser | ≤ 8 MiB | Playwright `requestfinished` sizes |
| worker ready (datacenter, cold) | ≤ 6 s | `performance.now()` from `new Worker` to "ready" |
| analysis of one 300-word abstract (warm) | ≤ 1 s | per-call timer |
| corpus pages | 0 bytes of Pyodide | assert no jsDelivr requests on non-analyser pages |

## How to measure (re-runnable)

- Use `/tmp/.../pyodide-test/drive.js`, a Playwright pattern that sums `request.sizes()` over `requestfinished` events and records `WALL_MS`. Port it to `tests/benchmarks/`.
- Report n runs, min–max, browser, network condition, and cold or warm cache. Never quote one run as "the" load time.

## How this applies to EDUINTEL

- The analyser page states "about 7.5 MB one-time download; a few seconds on fast connections, longer on mobile". The page shows progress stages (runtime, NLTK, data, ready).
- Pyodide is lazy-loaded only on the analyser page, and is never preloaded on the home page.
- `site/nltk_data/` holds only the three small zips, under versioned paths with `immutable` caching (see `netlify-engineer` notes).
- Benchmarks feed `reports/performance.md` and the methodology page, labelled with method and date.

## Sources (Verified: 2026-12-03)

- `docs/netlify-architecture.md` §2.4 (sizes, cache headers) and §2.5 (Chromium timings), measured 2026-12-03
- jsDelivr Pyodide assets: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/
- Pyodide "Downloading and deploying" (CDN, build variants): https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- Measurements this session: `pyo/kbtest.mjs` (Node) and `kb/csp/drive.js` (Chromium + CSP).
