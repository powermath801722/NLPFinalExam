# Networking from Python in Pyodide: `pyfetch`, `FetchResponse`, and why `urllib`/`nltk.download` fail

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Owner: `pyodide-engineer`. Verified: 2026-12-03. Pyodide 314.0.8.

## Network limitations (docs, `pyodide.http`)

The `pyodide.http` page lists these limits on standard Python networking in the browser:
- "No raw socket access"
- "CORS restrictions"
- "No synchronous networking in main thread"
- "Limited protocol support: Only HTTP/HTTPS protocols are available, no TCP/UDP sockets"

Related changes and notes:
- 314.0.0 made `ssl` a stub. The changelog says "OpenSSL-dependent features (actual SSL/TLS connections, certificate validation, etc.) are not available". Code that attempts actual SSL operations raises `NotImplementedError`.
- The "Python compatibility" page says `urllib3` and `requests` are included and in the browser "function roughly the same" as elsewhere, with limits. All calls go through the browser, so you have "very little or no control over certificates, timeouts, proxies". Streaming works only in a web worker on a cross-origin-isolated site.

## `pyfetch`

Signature: `pyfetch(request, /, *[, signal, fetcher])`, which is async. It is "based on the browser's native Fetch API" and returns a `FetchResponse` wrapping the JS `Response`. `FetchResponse` methods used here:

| method | docs |
|---|---|
| `await resp.bytes()` | "Return the response body as a bytes object" |
| `await resp.string()` / `json()` | text and JSON bodies |
| `resp.raise_for_status()` | raises `HttpStatusError` on 4xx/5xx |
| `await resp.unpack_archive(*, extract_dir=None, format=None)` | arguments go "directly on to `shutil.unpack_archive()`"; format is guessed from the file name when omitted, else `ValueError` |

```python
from pyodide.http import pyfetch
import nltk

async def install_zip(url: str, extract_dir: str) -> None:
    resp = await pyfetch(url)
    resp.raise_for_status()                       # never unpack an HTML 404 page
    await resp.unpack_archive(extract_dir=extract_dir, format="zip")

await install_zip("/nltk_data/v1/punkt_tab_en.zip", "/nltk_data")
nltk.data.path.insert(0, "/nltk_data")
```

This Python variant was not run by us. The tested path is the JS `fetch` + `pyodide.unpackArchive` variant (Chromium, `docs/netlify-architecture.md` §2.5; Node, `pyo/kbtest.mjs`). Both end in the same MEMFS directory. Pick one and test it in Playwright.

Relative URLs resolve against the worker script's URL. A module worker at `/js/pyodide-worker.mjs` fetching `"nltk_data/..."` would request `/js/nltk_data/...`. Use absolute paths (`/nltk_data/...`).

## Why `nltk.download()` fails (measured)

- **Node** (Pyodide 314.0.8, `docs/nltk-research.md` §2.13): `RuntimeError: TLS not supported in this environment`, preceded by `Security Violation [pathsec.urlopen]`.
- **Headless Chromium** (`docs/netlify-architecture.md` §2.4): the same `RuntimeError`, plus a failed `WebSocket connection to 'ws://raw.githubusercontent.com:443/'`. That is Emscripten's socket emulation trying to open a raw socket.

NLTK's downloader uses `urllib` against `raw.githubusercontent.com`. Even if patched (for example with `pyodide-http`, which is in the distribution), it would add a third-party runtime dependency and leak the visitor's IP to GitHub. We do not do it.

## CORS and same-origin

- Our zips come from our own origin, so no CORS headers are needed.
- Pyodide assets come from jsDelivr, which sends `access-control-allow-origin: *` (measured, `docs/netlify-architecture.md` §2.4).
- If we ever self-host on another origin, the docs say the static host must set "the WASM MIME type and CORS headers".
- The micropip docs warn that third-party CORS proxies have "security implications".

## Privacy rule

The only network requests from the worker are GETs for:
- Pyodide runtime files (jsDelivr)
- our own static zips and JSON

User text is never in a URL, a body or a header. `connect-src` in the CSP enforces this (see `security-csp.md`).

## How this applies to EDUINTEL

- `site/js/pyodide-worker.mjs` fetches data with JS `fetch` (tested), calls `resp.ok` checks, and passes ArrayBuffers to `unpackArchive`. It never calls `pyfetch` with user content.
- `site/py/live_nltk.py` contains **no** network code. A unit test greps it for `urllib`, `requests`, `pyfetch` and `nltk.download`.
- Playwright (`tests/browser/`) records all requests during an analysis and asserts that no request other than the expected static GETs occurs after the text is submitted.

## Sources (Verified: 2026-12-03)

- `pyodide.http` (limits, `pyfetch`, `FetchResponse`): https://pyodide.org/en/stable/usage/api/python-api/http.html
- Pyodide Python compatibility (urllib3/requests, ssl, hashlib): https://pyodide.org/en/stable/usage/wasm-constraints.html
- Changelog 314.0.0 (ssl stub): https://pyodide.org/en/stable/project/changelog.html
- Loading packages (CORS proxy warning): https://pyodide.org/en/stable/usage/loading-packages.html
- Downloading and deploying (MIME/CORS for self-hosting): https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- Measurements: `docs/nltk-research.md` §2.13; `docs/netlify-architecture.md` §2.4–2.5.
