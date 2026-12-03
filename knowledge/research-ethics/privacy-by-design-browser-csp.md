# Privacy by design for browser-only processing, and Content-Security-Policy

Verified: 2026-12-03 (MDN CSP guide and CSP header reference via Firecrawl; GDPR Art. 25 and ACM 1.6 re-read)

## The privacy promise

"Analyze Your Own Research" lets users paste text: unpublished manuscripts, student work, reports. The architecture is that Pyodide plus NLTK runs in a module Web Worker in the user's browser, and spaCy patterns are applied by a JS matcher. So EDUINTEL can promise: **your text never leaves your browser.**

Two principles make this a legal and ethical commitment rather than a slogan:

- **GDPR Art. 25(2), by default:** only necessary data are processed, including limits on "the period of their storage and their accessibility".
- **ACM 1.6:** "Only the minimum amount of personal information necessary should be collected in a system".

A promise is only credible if it is **enforced and checkable**.

## Design rules

1. **No transmission.**
   - No `fetch`/XHR/beacon carrying user text.
   - No analytics on that page that could capture input. Many analytics tools record form fields or DOM text.
   - No third-party fonts or scripts beyond the pinned Pyodide CDN.
2. **No persistence by default.**
   - Nothing in `localStorage`/`IndexedDB` unless the user explicitly opts in.
   - Clear worker state when the user presses "Clear".
3. **No server fallback.** If Pyodide fails to load, show an error. Never silently send the text elsewhere.
4. **Verifiable:**
   - the source is public;
   - the CSP header is visible in DevTools;
   - a plain-language notice sits next to the input box.
5. **Misclassification reports go by mailto or issue link,** so the site never collects text in a form.

## Content-Security-Policy: what MDN documents

- **Delivery:** usually the `Content-Security-Policy` response header.
  - A `<meta http-equiv>` element also works, but "this option does not support all CSP features".
  - A report-only policy "cannot be delivered in a `<meta>` element".
- **`default-src`** is the fallback for fetch directives that are not set.
- **`connect-src`** "Restricts the URLs which can be loaded using script interfaces" (fetch, XHR, WebSocket and similar). It is the main control against exfiltration.
- **`worker-src`** sets valid sources for `Worker`, `SharedWorker` and `ServiceWorker` scripts.
- **`'wasm-unsafe-eval'`:** by default, a CSP with `default-src` or `script-src` blocks WebAssembly compilation. This keyword re-enables it and is "a much safer alternative to `'unsafe-eval'`".
- **Inline JavaScript and `eval()`** are blocked when `default-src` or `script-src` is present, unless nonces, hashes or unsafe keywords are used. MDN recommends nonce- or hash-based "strict CSP" against XSS.
- **Multiple policies** can only further restrict. A `connect-src 'none'` in one policy wins over a more permissive one.
- **Testing:** `Content-Security-Policy-Report-Only` reports violations without enforcing them.
- **Other useful directives:** `base-uri`, `form-action`, `frame-ancestors` (clickjacking).

## Draft policy for the analysis page (untested)

```
Content-Security-Policy: default-src 'self';
  script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval';
  worker-src 'self';
  connect-src 'self' https://cdn.jsdelivr.net;
  img-src 'self' data:; style-src 'self';
  base-uri 'none'; form-action 'none'; frame-ancestors 'none'
```

Set it with a `[[headers]]` block in `netlify.toml` for the analysis page and the worker script.

**This exact policy has not been tested with Pyodide 314.0.8.** Before enforcing it:

- run it as `Content-Security-Policy-Report-Only` in a Deploy Preview;
- check DevTools for violations during `loadPyodide()`, `loadPackage('nltk')` and loading NLTK data from `/nltk_data/`.

How CSP applies inside a module worker (whether the worker's own response headers govern its fetches) was **not verified** here. Set the header on `worker.mjs` too.

**Limit of the guarantee.** `connect-src` still allows requests to jsDelivr, so CSP alone cannot prove that the code sends no text there. It narrows the channels; the public source code and the absence of any upload path carry the rest of the promise.

## How this applies to EDUINTEL

- **`netlify.toml`:** add the CSP (first Report-Only, then enforcing) for the analysis page and `worker.mjs`, and keep it in sync with the pinned Pyodide URL. Coordinate with the netlify-engineer and pyodide-engineer agents.
- **`site/js/`:** keep scripts external (no inline handlers) so `script-src` needs no `'unsafe-inline'`.
- **Page copy:** add the plain-language notice next to the input box ("Processed in your browser; not uploaded or stored").
- **`tests/browser/`:** add a Playwright check that analysing sample text triggers no network request other than allowed static assets, and no CSP violations.

## Sources

- MDN, Content Security Policy (CSP) guide: https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP (Verified: 2026-12-03)
- MDN, Content-Security-Policy header reference (connect-src, worker-src, 'wasm-unsafe-eval', multiple policies): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy (Verified: 2026-12-03)
- GDPR Art. 25: https://gdpr-info.eu/art-25-gdpr/ (Verified: 2026-12-03)
- ACM Code of Ethics 1.6: https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
