# Knowledge base: `pyodide-engineer` (Pyodide)

These are reference notes for "Analyze Your Own Research": Pyodide 314.0.8 (CPython 3.14.2, from jsDelivr) in a module Web Worker, running NLTK 3.9.4 on data zips served from `site/nltk_data/`.

Every note:
- cites the official Pyodide docs, MDN or our own measurements, with "Verified: 2026-12-03" (or 2026-12-04 where stated)
- ends with "How this applies to EDUINTEL"

Measured background is in `docs/netlify-architecture.md` §2.4–2.5 and `docs/nltk-research.md` §2.13. NLTK-side rules are in `knowledge/nltk-expert/pyodide-compatibility.md`.

| Note | One line |
|---|---|
| [loading-pyodide.md](loading-pyodide.md) | `loadPyodide` options (`indexURL`, `packages`, `lockFileURL`), pinned jsDelivr URL, init timeout pattern |
| [packages-and-lockfile.md](packages-and-lockfile.md) | `loadPackage` vs `micropip`, `pyodide-lock.json` entries (nltk 3.9.4 → regex; no spaCy), integrity checks |
| [virtual-file-system.md](virtual-file-system.md) | `pyodide.FS` (MEMFS), `writeFile`, `mkdirTree`, `unpackArchive`, measured NLTK layout, Node `Buffer` gotcha |
| [pyfetch-and-networking.md](pyfetch-and-networking.md) | `pyodide.http` limits, `pyfetch`/`FetchResponse.unpack_archive`, why `nltk.download` fails, CORS, privacy rule |
| [web-workers.md](web-workers.md) | Module worker required since 314.0.0, message protocol, measured non-blocking UI, failure watchdogs |
| [wasm-memory-and-limits.md](wasm-memory-and-limits.md) | wasm32 64 KiB pages and the 4 GiB ceiling (MDN), measured 43 MiB heap in Node, no threads, memory hygiene |
| [performance-and-download-size.md](performance-and-download-size.md) | Measured per-file sizes (~7.67 MB on the wire), 7.51 MiB and 4.5–4.8 s cold in Chromium, budgets |
| [nltk-data-in-browser.md](nltk-data-in-browser.md) | What data to ship, how NLTK finds it, tested mount code, reproducible repacking with SHA-256 |
| [security-csp.md](security-csp.md) | Live-tested CSP: `'wasm-unsafe-eval'` and `connect-src` jsDelivr required, `'unsafe-eval'` not; silent-hang failure mode |

## Not verified

- Browser memory use and per-device memory ceilings.
- Firefox and Safari behaviour.
- The CSP `worker-src` fallback order.
- Netlify's `.wasm` MIME type (only relevant if self-hosting).
- The Python `pyfetch` + `unpack_archive` variant (the JS `fetch` + `unpackArchive` variant is the tested one).
