---
name: netlify-deployment
description: Write and validate EDUINTEL's netlify.toml (command python -m pipeline.build, publish site, PYTHON_VERSION 3.13, headers and caching), diagnose Netlify build logs, and confirm nothing depends on runtime Python - Python runs only at build time and Functions are TypeScript/JavaScript/Go only. Use for any Netlify configuration, build-failure, deploy-preview or deployment-readiness task.
when_to_use: Creating or editing netlify.toml or requirements.txt for the build; a Netlify build fails; checking headers, caching or CSP for /data, /nltk_data or the Pyodide worker; Phase 12 Netlify readiness; someone proposes a Python Function or server.
---

# Netlify Deployment

## Purpose

EDUINTEL is hosted entirely on Netlify with no runtime server. Netlify runs our Python once, during the build, and then serves the `site/` folder as static files from its CDN. This skill makes sure the configuration matches that model exactly, the build is reproducible on Netlify's image, headers and caching are right for the data and the Pyodide worker, and no production deploy happens without the project lead's approval.

## When to use / when not to

Use it for `netlify.toml`, the build environment, `requirements.txt` as Netlify consumes it, headers/caching/CSP, reading build logs and deploy verification. The internals of `pipeline/build.py` belong to `python-build-pipelines`. Do not use it to add Netlify Functions, Edge Functions or Netlify Server for analysis work: none of them can run Python.

## Verified platform facts (Verified: 2026-12-03; Python pin, Functions tabs and Pyodide package list re-checked 2026-12-04, see docs/deploy.md §16)

- Python runs **only at build time**. The build command runs in Bash on the Ubuntu 24.04 (Noble) build image.
- **Functions support TypeScript, JavaScript and Go only** (Go through the Lambda-compatible API). Edge Functions are Deno TS/JS with a 50 ms CPU limit per request. Python is not a Functions language.
- Set the Python version with the `PYTHON_VERSION` environment variable (or `runtime.txt`). EDUINTEL uses `PYTHON_VERSION = "3.13"`.
- A `requirements.txt` in the base directory is **installed automatically with pip** before the build command; dependencies are cached after the first build.
- Only files in the publish directory are deployed; deploys are atomic.
- Read-only build env vars include `NETLIFY=true`, `CONTEXT` (`production`, `deploy-preview`, `branch-deploy`, `dev`) and `COMMIT_REF`.
- Credit-based plans: production deploys cost 15 credits each; Deploy Previews and branch deploys cost 0.
- [UNVERIFIED] Default build timeout (15 min per a 2024 staff forum post); the build is designed to take a few minutes.

## Procedure

1. **Consult.** `knowledge/netlify-engineer/README.md`, `docs/netlify-architecture.md` (§2, §4.5–4.6), `docs/technical-recommendations.md` §4.4.
2. **Write `netlify.toml`** from [netlify.toml.example](netlify.toml.example), which mirrors the repo-root file: `[build] command = "python -m pipeline.build"`, `publish = "site"`; `[build.environment] PYTHON_VERSION = "3.13"`. Do **not** set `NLTK_DATA`: `pipeline/build.py` finds `site/nltk_data` from its own path. Headers: `/*` (CSP, Referrer-Policy, nosniff, X-Frame-Options, Permissions-Policy) and `/js/*.mjs` (JavaScript Content-Type, revalidated). No `/data/*` or `/nltk_data/*` rule, because ADR-0001 keeps Netlify's default cache there.
3. **Check `requirements.txt`** is at the base directory and pins `nltk==3.9.4`, exact spaCy 3.8.x, the `en_core_web_sm` 3.8.0 wheel URL, and scikit-learn. No `netlify/functions` Python code anywhere.
4. **Simulate locally.** Run `python -m pipeline.build` in a fresh 3.13 venv; optionally `netlify build` with the Netlify CLI to mimic the build. Serve `site/` with `python -m http.server -d site` and smoke-test.
5. **Deploy a preview, not production.** Use a Deploy Preview (pull request) or a draft deploy (`netlify deploy`, which goes to a draft URL by default). Check the build log: Python version line, pip install of the pins, each `[build] stage=` line, publish of `site/`.
6. **Verify the deployed preview.** Fetch `/data/build_info.json` (expected snapshot and versions), `/data/entity_patterns.json`, a `/nltk_data/` zip, and check response headers (`curl -sI`). Hand to Quality for `browser-testing` against the preview URL.
7. **Confirm no runtime Python dependency.** Nothing in `site/js` calls an endpoint that would need a server; all fetches are `/data/*`, `/nltk_data/*` or the pinned Pyodide CDN.
8. **Production only with approval.** A production deploy (`netlify deploy --prod`, or merging to the production branch with continuous deployment) happens **only after the project lead's explicit go-ahead**, recorded in the handoff.

## EDUINTEL conventions

- Build: `command = "python -m pipeline.build"`, `publish = "site"`, `PYTHON_VERSION = "3.13"`.
- Cache: ADR-0001 (decision 2) keeps Netlify's default revalidating cache for `/data/*`, `/nltk_data/*`, `/py/*` and `/js/*`. **No `immutable` on any un-hashed path**, because a redeploy would leave browsers stale. The module worker script must be served as JavaScript and revalidated, because it pins the Pyodide version.
- Security headers on `/*`: `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` (`docs/privacy.md` §4), `X-Frame-Options: DENY`. The CSP is enforced, not Report-Only. It allows `https://cdn.jsdelivr.net` for script and connect, plus `'wasm-unsafe-eval'` for Pyodide. The string was measured in headless Chromium with zero violations (`reports/pyodide-performance.md`). `tests/deploy` checks that `netlify.toml` carries that string.
- Pyodide did not need COOP/COEP in the live test; do not add cross-origin isolation headers without a reason.

## Quality checklist

- [ ] `command = "python -m pipeline.build"`, `publish = "site"`, `PYTHON_VERSION = "3.13"`.
- [ ] `requirements.txt` at the base directory with exact pins and the model wheel URL.
- [ ] No Python Functions, Edge Functions or server code; no runtime API calls.
- [ ] Headers verified with `curl -sI` on the preview.
- [ ] Build log reviewed; build time recorded.
- [ ] Preview verified (data files, versions, browser tests).
- [ ] Production deploy only with the project lead's explicit go-ahead.

## Common pitfalls

- Using any command other than `python -m pipeline.build` (an early draft once used `python -m pipeline --snapshot ...`; it has been corrected); the fixed command is `python -m pipeline.build`.
- `immutable` caching on files whose names do not change between deploys, so browsers keep stale data.
- Assuming the default Python version on the image; always set `PYTHON_VERSION`.
- Putting `requirements.txt` outside the base directory, so it is not auto-installed.
- Burning credits with repeated production deploys while iterating; use previews.

## Who holds this skill

- **Expert ★:** Netlify (`netlify-engineer`).
- **Working:** Pipeline (`pipeline-engineer`), Architect (`software-architect`), Quality (`qa-engineer`).

## References

- Example config: [netlify.toml.example](netlify.toml.example)
- Project: [docs/netlify-architecture.md](../../../docs/netlify-architecture.md), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md) (privacy, CSP intent)
- Knowledge: `knowledge/netlify-engineer/`, `knowledge/pipeline-engineer/`, `knowledge/qa-engineer/`
- Related skills: `python-build-pipelines`, `browser-testing`, `software-architecture-design`
- Official (Verified: 2026-12-03): [File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/); [Manage dependencies (Python)](https://docs.netlify.com/build/configure-builds/manage-dependencies/); [Environment variables](https://docs.netlify.com/build/configure-builds/environment-variables/); [Functions: get started](https://docs.netlify.com/build/functions/get-started/); [Custom headers](https://docs.netlify.com/manage/routing/headers/); [Get started with the CLI (netlify build, draft and --prod deploys)](https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/); [Deploy Previews](https://docs.netlify.com/deploy/deploy-types/deploy-previews/); [How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/); [Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/)
