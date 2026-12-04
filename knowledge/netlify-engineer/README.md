# Knowledge base: Netlify (`netlify-engineer`)

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Reference notes for deploying EDUINTEL as a static site whose only Python runs in the Netlify build. Every note was re-checked against the official Netlify docs (Markdown versions of docs.netlify.com pages) on **2026-12-03** and ends with a "How this applies to EDUINTEL" section. Background research: `docs/netlify-architecture.md`, `docs/technical-recommendations.md`.

| Note | One line |
|---|---|
| [build-configuration.md](build-configuration.md) | `netlify.toml` `[build]` keys (base, command, publish, environment), deploy contexts, and why file-based config overrides the UI. |
| [python-build-environment.md](python-build-environment.md) | Noble build image, pinning Python with `PYTHON_VERSION`/`runtime.txt`, automatic `requirements.txt` install, dependency cache, wheel availability. |
| [build-plugins.md](build-plugins.md) | What Build Plugins are (Node lifecycle hooks) and why EDUINTEL does its checks in the Python build instead. |
| [runtime-constraints-and-functions.md](runtime-constraints-and-functions.md) | Functions (TS/JS/Go, 60 s, 1024 MB), Edge Functions (Deno, 50 ms CPU), Netlify Server (Node, Early Access): no runtime Python, so we use none. |
| [static-publishing-and-deploys.md](static-publishing-and-deploys.md) | Atomic deploys, publish-dir-only uploads, 54,000 files per directory, 10 MB file warning, deploy types. |
| [headers-and-caching.md](headers-and-caching.md) | `_headers` vs `[[headers]]`, default `Cache-Control`, CDN invalidation per deploy, immutable versioned assets. |
| [redirects-and-routing.md](redirects-and-routing.md) | `_redirects`/`[[redirects]]`, the SPA `/* /index.html 200` rewrite, shadowing, and why hash routing needs no rule. |
| [deployment-diagnostics.md](deployment-diagnostics.md) | Reading the deploy log, common Python build failures, "Retry without cache", `NETLIFY_BUILD_DEBUG`. |
| [plans-and-credits.md](plans-and-credits.md) | Credit-based Free plan (300/month, hard limit), 15 credits per production deploy, free Deploy Previews, no build-minute metric, our budget. |
| [annotated-netlify-toml.md](annotated-netlify-toml.md) | The ready-to-adapt, annotated `netlify.toml` for our architecture, plus a pre-deploy checklist. |

## Re-check on 2026-12-04 (Netlify engineer, deploy-readiness step)

Re-fetched the official pages: Manage build dependencies (last updated 2026-10-03), Functions configuration, Functions overview (2026-11-10), Available software at build time, Build configuration overview, Manage deploys, Deploy overview, Protect deploys (2026-07-28), Troubleshooting tips, and the Netlify sitemap. Pyodide: downloading and deploying, loading packages, packages in Pyodide.

- **Confirmed:** `PYTHON_VERSION`, `runtime.txt` and `Pipfile` are the documented Python pins; `.python-version` is not listed. `requirements.txt` is installed with `pip install`, before the build command. Functions tabs are TypeScript, JavaScript and Go only. Pyodide 314.0.8 loads from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`, and `nltk` 3.9.4 is a built-in Pyodide package.
- **Corrected:** `runtime-constraints-and-functions.md` and `python-build-environment.md` now state the re-check. Deleting old deploys is covered in `static-publishing-and-deploys.md`.
- **Conflict:** failed-deploy retention is 30 days on one Netlify page and 6 months on another.

## Open items (re-checked 2026-12-04; still unverified unless marked)

- Default build timeout (a 2024 staff forum post says 15 minutes) and build VM memory/CPU. **Still UNVERIFIED:** no checked page states either, and the sitemap has no build-limits page.
- Exact default Python version on the Noble image (docs say only `3.x`). Still UNVERIFIED beyond `3.x`.
- Which pip directories the Noble image caches between builds. Still UNVERIFIED.
- The full list of deploy-log section names (only "Building" confirmed, from a Netlify support guide). Still UNVERIFIED.
- Whether Pyodide 314.0.8 runs under a CSP without `'unsafe-eval'`. The Pyodide docs say nothing about CSP. Our Chromium measurement (`reports/pyodide-performance.md`) covers only the policy in `netlify.toml`, with `'wasm-unsafe-eval'` and no `'unsafe-eval'`.
- Whether a superseded deploy's permalink stays public before deletion (`docs/deploy.md` §10). **Still UNVERIFIED** as a direct statement.
- Whether password protection covers old deploys and production (Protect deploys page does not say). **UNVERIFIED.**
