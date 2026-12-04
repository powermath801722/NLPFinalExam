# Ready-to-adapt `netlify.toml` for EDUINTEL (annotated)

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

> **Superseded by the committed repo-root `netlify.toml` (checked 2026-12-04, Meta audit MA-008).** The real file differs from the draft below in these ways: `command = "python -m pipeline.build"` (no `python --version && pip freeze` prefix); no `ignore` line; no `[context.*.environment]` blocks; no `PIP_DISABLE_PIP_VERSION_CHECK`; no `/data/v/*` or `/nltk_data/*` immutable rules (ADR-0001: un-hashed paths keep Netlify's default revalidating cache); the worker rule is `for = "/js/*.mjs"` with `Cache-Control: public, max-age=0, must-revalidate`; `Referrer-Policy = "no-referrer"`; `X-Frame-Options = "DENY"`; and the CSP is enforced as `default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self'; font-src 'self'; form-action 'none'; base-uri 'self'; frame-ancestors 'none'`, measured working in Chromium (`docs/browser-analysis.md`). The "UNVERIFIED: whether Pyodide also needs 'unsafe-eval'" question is answered: it does not. The pre-deploy checklist item about `/data/v/<hash>/index.json` no longer applies. Treat the block below as research history.

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 (every key checked against docs.netlify.com; the file parses with Python's `tomllib`)

This is the starting point for the repository-root `netlify.toml`. Each block cites the note that explains it. Lines marked `UNVERIFIED` must be confirmed on the first Deploy Preview.

```toml
# Editor validation only; Netlify ignores this key at build time.
"$schema" = "https://open-api.netlify.com/netlify.schema.json"

# ---------------------------------------------------------------------------
# BUILD  (Python runs here and only here; see runtime-constraints-and-functions.md)
# ---------------------------------------------------------------------------
[build]
  # base is omitted: the repo root is the base directory, so Netlify finds
  # requirements.txt there and runs `pip install` BEFORE this command.
  # Do not pip install again here.
  #
  # The command runs in Bash. Print versions first so every deploy log
  # records the real interpreter and resolved packages.
  command = "python --version && pip --version && pip freeze && python -m pipeline.build"

  # Only this directory is uploaded. Nothing outside site/ is ever public.
  publish = "site"

  # Skip builds when only documentation changed. Exit code 0 = "no changes,
  # skip"; 1 = "build". Caveat: when a build runs without cache,
  # CACHED_COMMIT_REF equals COMMIT_REF, so the diff is empty and this would
  # SKIP the build: remove or edit this line before using "Retry without cache".
  ignore = "git diff --quiet $CACHED_COMMIT_REF $COMMIT_REF -- . ':(exclude)docs' ':(exclude)reports' ':(exclude)knowledge'"

[build.environment]
  # The only documented ways to pin Python are PYTHON_VERSION, runtime.txt
  # or a Pipfile; the image default is just "3.x". Pin it here, once.
  PYTHON_VERSION = "3.13"
  # Quieter logs; harmless.
  PIP_DISABLE_PIP_VERSION_CHECK = "1"
  # No secrets here: this file is public in the repo, and the build needs none.

# Context-aware overrides: [build] keys may change per context;
# [[headers]] and [[redirects]] may not (they are global).
[context.deploy-preview.environment]
  EDUINTEL_ENV = "preview"        # written into site/data/build_info.json

[context.production.environment]
  EDUINTEL_ENV = "production"

# ---------------------------------------------------------------------------
# HEADERS  (apply only to files served from Netlify's store; see headers-and-caching.md)
# ---------------------------------------------------------------------------
[[headers]]
  for = "/*"
  [headers.values]
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
    Permissions-Policy = "camera=(), microphone=(), geolocation=()"
    # CSP owned by the architect (knowledge/software-architect/static-site-security.md).
    # 'wasm-unsafe-eval' is required for WebAssembly (Pyodide) per MDN.
    # UNVERIFIED: whether Pyodide 314.0.8 also needs 'unsafe-eval'. Test the
    # "Analyze Your Own Research" panel on a Deploy Preview with Playwright
    # and read console errors before merging.
    Content-Security-Policy = "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"

# Versioned, content-addressed corpus data: never rewritten at the same URL,
# so browsers may cache it for a year. (Default browser caching is max-age=0.)
[[headers]]
  for = "/data/v/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

# NLTK data zips live under a versioned folder, e.g. /nltk_data/3.9.4/...
[[headers]]
  for = "/nltk_data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

# Module workers must be served as JavaScript (MDN, Worker() constructor).
# Netlify's MIME mapping for .mjs was not checked; this makes it explicit.
[[headers]]
  for = "/js/pyodide-worker.mjs"
  [headers.values]
    Content-Type = "text/javascript; charset=utf-8"

# ---------------------------------------------------------------------------
# REDIRECTS: none. Hash routing (/#/explorer) never needs a server rewrite,
# and a "/*  /index.html  200" fallback would turn a missing JSON shard into
# an HTML 200 response. A custom site/404.html needs no rule.
# ---------------------------------------------------------------------------

# FUNCTIONS / EDGE FUNCTIONS / PLUGINS: none, by design (no [functions],
# no [[edge_functions]], no [[plugins]]).
```

## Decisions embedded in the file

| Block | Decision | Evidence |
|---|---|---|
| `command` | One line chained with `&&` so any failing step stops the build with a non-zero exit. We did not verify how Netlify executes a multi-line TOML string, so we avoid one (`docs/netlify-architecture.md` §4.6 used one; treat that draft as superseded). | [File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/): the command "runs in the Bash shell" |
| No `pip install` in `command` | Netlify installs `requirements.txt` from the base directory automatically. | [Manage dependencies, Python](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python) |
| No `NLTK_DATA` variable | The repository path on the build VM is not documented, so `pipeline.build` computes the NLTK data directory from `Path(__file__)` and sets `nltk.data.path` itself. | avoids an unverified absolute path |
| `PYTHON_VERSION` | Netlify pins Node/Ruby/Go/Yarn on the first build, but not Python. | [Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/) |
| `ignore` | Netlify's own example uses `git diff --quiet $CACHED_COMMIT_REF $COMMIT_REF <paths>`; exit 0 stops the build. A build hook ignores this command. | [Ignore builds](https://docs.netlify.com/build/configure-builds/ignore-builds/), [Environment variables](https://docs.netlify.com/build/configure-builds/environment-variables/) (`CACHED_COMMIT_REF`) |
| `[context.*.environment]` | Context-aware keys only; headers stay global. | [File-based configuration, Deploy contexts](https://docs.netlify.com/build/configure-builds/file-based-configuration/#deploy-contexts) |
| Headers in `netlify.toml`, no `_headers` | One reviewable place; comments allowed. | [Custom headers](https://docs.netlify.com/manage/routing/headers/) |
| `immutable` only on versioned paths | Default static `Cache-Control` is `public, max-age=0, must-revalidate`; the CDN copy is purged on each deploy anyway. | [Caching overview](https://docs.netlify.com/build/caching/caching-overview/) |
| `'wasm-unsafe-eval'` | Without it, "WebAssembly is blocked from loading and executing on the page". | [MDN script-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src) |
| `connect-src https://cdn.jsdelivr.net` | Pyodide fetches its `.wasm`, stdlib and package wheels from the CDN; `connect-src` governs `fetch()`. | [MDN connect-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src) |

## Checklist before the first production deploy

1. Open a pull request and wait for the Deploy Preview (0 credits).
2. In the deploy log: Python reports 3.13.x; `pip freeze` shows `nltk==3.9.4` and `spacy==3.8.18`; the pipeline prints record counts.
3. Read the deploy summary for "rules we couldn't process" (header typos do not fail the deploy).
4. `curl -sI` the preview: `/` has the CSP; `/data/v/<hash>/index.json` has `immutable`; a missing shard returns 404.
5. Playwright: load the Explorer, open "Analyze Your Own Research", wait for the worker's ready message, and assert no CSP errors in the console.
6. Merge. One production deploy = 15 credits.

## How this applies to EDUINTEL

This file encodes the fixed architecture: Python only in `[build]`, a static `site/` publish directory, no Functions/Edge/Server, Pyodide from jsDelivr, versioned JSON with long-lived caching, and a CSP that allows exactly the one third-party origin we use. Any change to the file that adds a runtime component, a new external origin or a redirect fallback needs an ADR (`knowledge/software-architect/architecture-decision-records.md`).

## Sources

- File-based configuration: https://docs.netlify.com/build/configure-builds/file-based-configuration/ (Verified: 2026-12-03)
- Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Manage dependencies: https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Ignore builds: https://docs.netlify.com/build/configure-builds/ignore-builds/ (Verified: 2026-12-03)
- Build environment variables: https://docs.netlify.com/build/configure-builds/environment-variables/ (Verified: 2026-12-03)
- Custom headers: https://docs.netlify.com/manage/routing/headers/ (Verified: 2026-12-03)
- Caching overview: https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03)
- MDN CSP `script-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src (Verified: 2026-12-03 via Firecrawl)
- MDN CSP `connect-src`: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src (Verified: 2026-12-03 via Firecrawl)
- MDN `Worker()` constructor: https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (Verified: 2026-12-03 via Firecrawl)
