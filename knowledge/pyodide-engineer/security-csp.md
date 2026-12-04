# Security and Content-Security-Policy for Pyodide loaded from jsDelivr

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Owner: `pyodide-engineer` (with `research-ethics`, `netlify-engineer`). Verified: 2026-12-03 (MDN via Firecrawl; live Chromium test).

## What MDN says (CSP `script-src`)

- `'wasm-unsafe-eval'` "controls WebAssembly execution". If a page has a CSP and `script-src` lacks it, "WebAssembly is blocked from loading and executing on the page".
- It is "more specific than `'unsafe-eval'`". `'unsafe-eval'` also enables JS `eval`, and if present it "overrides any occurrence of `'wasm-unsafe-eval'`".
- Browser support for the WebAssembly source expression, per MDN: Chrome 97, Firefox 102, Safari 16.
- `script-src` falls back to `default-src` if absent.
- `worker-src` "specifies valid sources for Worker, SharedWorker, or ServiceWorker scripts" (MDN `worker-src`). Its exact fallback order was not captured in our scrape and is **not verified here**.
- Subresource Integrity (SRI) applies to `<script integrity=...>` elements. Our Pyodide import is a dynamic `import()` inside a worker, so SRI on a `<script>` tag does not cover it.

## Measured (headless Chromium via Playwright, 2026-12-03, `kb/csp/` test)

Setup:
- A local Node server sent the same CSP header on every response, including `worker.mjs`.
- The page loaded `main.js` (no inline script), which started a module worker.
- The worker imported Pyodide 314.0.8 from jsDelivr, loaded nltk, mounted our zips, and ran VADER.

| policy | result |
|---|---|
| `default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; connect-src 'self' https://cdn.jsdelivr.net; worker-src 'self'` | **works**: VADER compound −0.1027, 7.51 MiB transferred |
| same, **without** `'wasm-unsafe-eval'` | **fails**: console `CompileError: WebAssembly.instantiateStreaming(): ... violates the following Content Security policy directive because 'unsafe-eval' is not an allowed source of script`, then "wasm instantiation failed!". The worker **never posted an error**, so the page hung until our 60 s timeout |
| with `'wasm-unsafe-eval'`, **without** `connect-src` (falls back to `default-src 'self'`) | **fails**: `TypeError: Failed to fetch` (the wasm and wheels come from jsDelivr via fetch) |

Conclusions:
- In our test, `'unsafe-eval'` was **not** needed.
- `'wasm-unsafe-eval'` plus `connect-src https://cdn.jsdelivr.net` were required.
- `script-src https://cdn.jsdelivr.net` covers the module `import()` of `pyodide.mjs`.

This was tested in Chromium only. Firefox and Safari were not tested. The CSP was delivered on the worker response too: a worker uses the CSP of its own script response, so set it on `/js/*.mjs` as well. (That rule follows from the measured behaviour plus MDN's "CSP for Web Workers" link. The linked page itself was not fetched.)

## Recommended policy for EDUINTEL (to verify in a Deploy Preview)

```toml
[[headers]]
  for = "/*"
  [headers.values]
    Content-Security-Policy = "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; connect-src 'self' https://cdn.jsdelivr.net; worker-src 'self'; img-src 'self' data:; style-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
```

- No `'unsafe-inline'` and no `'unsafe-eval'`.
- All JS lives in files. `data:` images are only for SVG export if needed; drop it if unused.
- The `img-src`/`style-src`/`object-src`/`base-uri`/`frame-ancestors` parts were not exercised by the Pyodide test. They are standard hardening, and `netlify-engineer` checks them against the real pages.
- Pin the full versioned path in code (`/pyodide/v314.0.8/full/`). A CSP host source cannot restrict to a path prefix as tightly as you might hope (path matching rules not verified here), so the pin in code is what matters.

## Supply-chain notes

- jsDelivr serves versioned, immutable URLs. We rely on the Pyodide version pin, `loadPackage`'s default `checkIntegrity: true`, and the lockfile's sha256 for wheels.
- `pyodide.asm.wasm` and `python_stdlib.zip` are not checked against our own hashes. Optionally pre-fetch them and compare hashes in a dev-time script that records SHA-256s for the pinned release.
- If jsDelivr is unreachable, the analyser fails, but corpus browsing still works. Show a clear message. Fallback: self-host the ~15 MB (costs Netlify bandwidth; `.wasm` must be served as `application/wasm`, which is unverified for Netlify).

## Privacy enforcement

`connect-src 'self' https://cdn.jsdelivr.net` means even buggy code cannot POST pasted text to a third party. Same-origin requests are still possible, but there is no endpoint to receive them (static site). A Playwright test asserts no non-GET request occurs during analysis.

## How this applies to EDUINTEL

- `netlify.toml` gets the policy above (owner: `netlify-engineer`; review: `research-ethics`).
- `site/js/pyodide-worker.mjs` posts an error if not "ready" within 60 s, because CSP failures are silent.
- `tests/browser/` repeats the three-policy experiment as a regression: with the shipped CSP the analyser works, and the console has no CSP violations.

## Sources (Verified: 2026-12-03)

- MDN CSP `script-src` (`'wasm-unsafe-eval'`, compatibility): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src (via Firecrawl)
- MDN CSP `worker-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src (via Firecrawl)
- Pyodide JS API (`checkIntegrity`): https://pyodide.org/en/stable/usage/api/js-api.html
- Pyodide downloading and deploying (MIME/CORS): https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- Live test: `/tmp/claude-0/s/026955201255/scratchpad/kb/csp/` (`server.js`, `drive.js`, `site/`), Playwright headless Chromium.
- Not verified: `worker-src` fallback order, CSP path-matching details, Firefox/Safari behaviour.
