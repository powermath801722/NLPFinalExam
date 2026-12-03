# Security architecture for a static site: CSP, Subresource Integrity, and no secrets in `site/`

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 against MDN (via Firecrawl) and docs.netlify.com

## Threat model in one paragraph

EDUINTEL has no server code, no accounts, no database and no API keys at runtime. The realistic risks are: (1) **cross-site scripting** through data we render (titles and abstracts from OpenAlex/ERIC are third-party text), (2) a **compromised third-party script** (Pyodide from jsDelivr), (3) **leaking secrets or private files** by accidentally publishing them, and (4) **user text leaving the browser**, which would break our privacy promise. Static hosting removes most server-side attack classes; these four remain.

## 1. Content Security Policy (CSP)

A CSP response header tells the browser which sources each kind of resource may come from.

Facts from MDN that drive our policy:

- `script-src` lists valid JavaScript sources; if it is absent, `default-src` is used. Inline event handlers (`onclick="..."`) are blocked unless allowed, and MDN recommends `addEventListener` instead. "Disallowing inline styles and inline scripts is one of the biggest security wins CSP provides." ([MDN script-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src))
- Without `'unsafe-eval'`, `eval()`, `Function()` and string arguments to `setTimeout()` are blocked (same page).
- **`'wasm-unsafe-eval'`** controls WebAssembly: without it, "WebAssembly is blocked from loading and executing on the page". It is narrower than `'unsafe-eval'` (same page). Pyodide is WebAssembly, so we need it.
- `worker-src` governs `Worker` scripts and falls back to `child-src`, then `script-src`, then `default-src` ([MDN worker-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src)). Module workers fetch their imports with CORS and "the document ... must allow the origins of imported scripts or modules" ([MDN Worker()](https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker)).
- `connect-src` restricts `fetch()`, `XMLHttpRequest`, `WebSocket`, `EventSource` and `sendBeacon()` ([MDN connect-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src)). This is how we make "pasted text never leaves the browser" enforceable: only `'self'` and jsDelivr are reachable.
- `Content-Security-Policy-Report-Only` monitors violations without enforcing. Reports are only sent with a `report-to` directive, and the header is not supported in a `<meta>` element ([MDN CSP-Report-Only](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy-Report-Only)).

Proposed policy (delivered as a Netlify header on `/*`; see `knowledge/netlify-engineer/annotated-netlify-toml.md`):

```text
default-src 'self';
script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval';
worker-src 'self';
connect-src 'self' https://cdn.jsdelivr.net;
img-src 'self' data:;
style-src 'self';
object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
```

Open questions (UNVERIFIED until tested on a Deploy Preview): whether Pyodide 314.0.8 needs `'unsafe-eval'` in addition; whether any chart code sets inline `style="..."` attributes (blocked by `style-src 'self'`; use classes or CSSOM properties instead).

## 2. Subresource Integrity (SRI)

SRI lets the browser verify that a fetched resource "has exactly the contents that you expect", defending against a compromised CDN, i.e. a supply-chain attack ([MDN Subresource Integrity](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Subresource_Integrity)). Key facts:

- Works on `<script>` and on `<link rel="stylesheet" | "preload" | "modulepreload">`.
- `integrity` holds one or more `sha256-`/`sha384-`/`sha512-` base64 hashes; the browser uses the strongest algorithm present and loads the resource if any hash of that algorithm matches, otherwise it returns a network error.
- Cross-origin SRI requires CORS, so add `crossorigin="anonymous"`; `no-cors` requests with integrity always fail.
- Generate a hash with: `cat FILE.js | openssl dgst -sha384 -binary | openssl base64 -A`.

```html
<link rel="modulepreload"
      href="https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"
      integrity="sha384-<computed at build time>"
      crossorigin="anonymous">
```

**Limit for our case:** Pyodide is imported inside a module worker and then fetches `.wasm`, the stdlib zip and wheels with `fetch()`. SRI as documented covers elements, not those worker imports and fetches. Whether a `modulepreload` with integrity in the page protects the worker's later import is **UNVERIFIED**, so we do not rely on it. Our controls are: the exact version in the URL (`v314.0.8`, never `latest`), the CSP host allowlist, and a QA check that the lockfile hash the build recorded matches what the CDN serves.

## 3. No secrets in the publish directory

- Netlify deploys **only** `site/` ("Only files in the publish directory are deployed"), and everything in it is public ([Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/)).
- Netlify recommends declaring sensitive environment variables in the UI rather than in `netlify.toml`, which is committed to the repository ([File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/)). Our build needs **no** secrets at all; API keys for acquisition live only in developers' local environments.
- The build must never copy `.env`, `data/annotations/` working files, logs that echo environment variables, or source maps containing local paths into `site/`.

Build-time guard (in `pipeline/build.py`):

```python
FORBIDDEN = (".env", ".pem", ".key", "id_rsa", "credentials", ".ipynb")
for p in SITE.rglob("*"):
    if p.is_file() and any(tok in p.name.lower() for tok in FORBIDDEN):
        raise SystemExit(f"refusing to publish sensitive-looking file: {p}")
```

## 4. Safe rendering of third-party text

Render titles, abstracts and author names with `textContent` or `document.createTextNode`, never `innerHTML` on unescaped data. Together with a CSP without `'unsafe-inline'`, an injected `<script>` in an abstract cannot execute.

## How this applies to EDUINTEL

- Security headers are set once in `netlify.toml` (`/*`), and tested on every Deploy Preview with Playwright, failing the test on any CSP violation in the console.
- Exactly one third-party origin: `https://cdn.jsdelivr.net`. Adding another (fonts, analytics) needs an ADR; analytics on user content is ruled out by privacy by design.
- No inline `<script>` or `on*=` attributes in `site/index.html`; all JS is in `site/js/*.js` modules.
- The QA checklist includes `grep -R "innerHTML" site/js` with a justification for each remaining use.

## Sources

- MDN, CSP `script-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src (Verified: 2026-12-03 via Firecrawl)
- MDN, CSP `worker-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src (Verified: 2026-12-03 via Firecrawl)
- MDN, CSP `connect-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src (Verified: 2026-12-03 via Firecrawl)
- MDN, Content-Security-Policy-Report-Only: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy-Report-Only (Verified: 2026-12-03 via Firecrawl)
- MDN, Worker() constructor: https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (Verified: 2026-12-03 via Firecrawl)
- MDN, Subresource Integrity: https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Subresource_Integrity (Verified: 2026-12-03 via Firecrawl)
- Netlify, Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Netlify, File-based configuration: https://docs.netlify.com/build/configure-builds/file-based-configuration/ (Verified: 2026-12-03)
