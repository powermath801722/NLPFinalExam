# Step 7: Netlify deploy readiness

**Date:** 2026-12-04. **Owner:** Atlas (orchestrator), with Netlify (netlify-engineer).

**Update (2026-12-04): DEPLOYED to https://nlpfinal-eduintel.netlify.app under ADR-0007 after the lead's decisions; see `reports/live-verification.md`.** Original status at the time of this report: READY TO DEPLOY ONCE LEAD DECISION 1 IS MADE. NOT DEPLOYED. No Netlify site has been created, the Netlify CLI has not been run, and nothing is live. Production needs the project lead's explicit go-ahead (`reports/lead-decisions.md`, item 5).

The runbook is `docs/deploy.md`. Netlify rewrote it against the documentation it fetched on 2026-12-04.

## Three execution environments

The prompt asks that these three be kept apart, and they are verified separately:

| Environment | What runs there in EDUINTEL | How it was verified |
|---|---|---|
| Netlify **build** (Ubuntu Noble, Python 3.13) | `python -m pipeline.build`: NLTK 3.9.4, spaCy 3.8.18 with `en_core_web_sm` 3.8.0, scikit-learn 1.9.1 | A clean clone with a fresh venv, built from `requirements.txt` only (below) |
| Netlify **Functions** | **Nothing.** EDUINTEL uses no Functions. Netlify documents Functions in TypeScript, JavaScript and Go only; there is no Python runtime | `netlify.toml` has no `[functions]` (checked by `tests/deploy`). Netlify docs re-fetched 2026-12-04 (`docs/deploy.md` §15) |
| **Browser** (Pyodide 314.0.8 in a module Web Worker) | NLTK 3.9.4 via `loadPackage`, NLTK data from `site/nltk_data/*.zip`, plus a JS matcher for the spaCy patterns. spaCy does **not** run here | `tests/browser/test_pyodide_worker.mjs`: 13/13 checks, including the CSP and privacy canary. Pyodide package list re-checked 2026-12-04 |

## Prompt checklist

| # | Requirement | Result | Evidence |
|---|---|---|---|
| 1 | The production build works from a clean environment | **Verified** | A clean `git clone` of commit `1d9ff04` with a new Python 3.13.18 venv ran `pip install --no-cache-dir -r requirements.txt` in 15.2 s. `python -m pipeline.build` exited 0 after 227.4 s in-process (3 m 50.9 s wall). Output: 94 files, 18,313,549 B. **Byte-identical** to the development build (`diff -rq` differs only in `build_info.json`). |
| 2 | The Python build installs the correct NLTK and spaCy dependencies | **Verified** | `pip freeze` in the clean venv: nltk 3.9.4, spacy 3.8.18, scikit-learn 1.9.1, numpy 2.5.5, scipy 1.18.1, jsonschema 4.26.0. These match the pins in `requirements.txt`. Netlify installs `requirements.txt` automatically before the build command (Manage build dependencies, fetched 2026-12-04). |
| 3 | spaCy models are available during the build | **Verified** | `en_core_web_sm` 3.8.0 installs from its pinned GitHub release URL as part of `requirements.txt`. The clean venv recorded wheel sha256 `1932429d…`. No `spacy download` step is needed. |
| 4 | Dataset acquisition respects API limits | **Verified (code and manifest)** | `pipeline/acquisition/client.py`: serial requests at about 1 per second, exponential backoff, `Retry-After` honoured, and a hard stop on OpenAlex 429 budget reasons. 44 raw pages for 4,000 records. Acquisition is developer-only and never runs on Netlify. No API key is used. |
| 5 | All required datasets are generated before publishing | **Verified** | The build writes all 94 `site/data` files and validates each against `schemas/` before writing. The build fails on any error. Netlify publishes only after the build command succeeds. |
| 6 | Check the actual published directory | **Verified** | `site/` in the clean clone contains `index.html`, `css/` (2), `js/` (10 plus 15 views), `py/` (2), `nltk_data/` (3 zips) and `data/` (22 plus 72 shards). It contains no `__pycache__`, `.pyc`, logs, `.env`, JSONL, test fixtures or abstracts file. |
| 7 | No development-only dependencies or secrets are included | **Verified** | `requirements.txt` has no pytest (that is in `requirements-dev.txt`). A secret-pattern scan of tracked files found nothing; the only matches were the words "secret" and "password" in prose. No API keys are used anywhere. The CSP allows only `self` plus jsDelivr. |
| 8 | Large JSON and browser assets are optimised | **Verified against budgets** | Every file is within its ADR-0006 budget. The largest is `records_index.json` at 1,273,253 B (budget 1.5 MB). Records are split into 72 shards of 50 records, loaded on demand (largest 258 KB). Total 18.3 MB raw, 4.15 MB gzip. Pyodide is fetched only when the Analyze page opens (7.63 MiB, first visit). Whether Netlify compresses responses was not re-verified; check it on the preview. |
| 9 | The application needs no running Python server | **Verified** | The site is static only. There are no Functions, redirects or server; the runtime is the browser plus static files. Meta's audit found no claim of runtime Python anywhere. |
| 10 | Pyodide compatibility and browser loading are verified independently | **Verified (local Chromium)** | `test_pyodide_worker.mjs` gives 13/13: cold load 5.2 s; build/browser parity 0 diffs; a CSP-header run with `'wasm-unsafe-eval'` passes; the run without it fails as expected (60 s timeout); the privacy canary leaks nothing. This is Chromium only, and not yet against Netlify headers. |

## What a Netlify build does today

I simulated a Netlify clone, which has no git-ignored abstracts file. `python -m pipeline.build` exits **1** with:

```
[build] ERROR: abstracts file missing: …/data/raw/abstracts-2026-12-04.json (git-ignored; it must be present at build time. Never falling back to empty or fabricated text)
```

`site/data` stays empty and nothing is published. This is correct behaviour: the abstracts may be under copyright, so they are not in the public repository. **Lead decision 1** chooses how the deploy gets its data; the options are in `docs/deploy.md` §7. Architect and Netlify recommend **(c1)**: commit the prebuilt `site/data` and use a validation-only Netlify command. That option needs an ADR and an edit to CLAUDE.md §2 and §11, which only the lead can make.

## Still UNVERIFIED until a Deploy Preview exists

- Netlify build timeout and build memory. No official page states them; our build peaks at 1,690 MiB, and `EDUINTEL_N_PROCESS=1` lowers it.
- Live response headers: the CSP on `/js/pyodide-worker.mjs`, and `.mjs` served as `text/javascript`.
- Response compression.
- Whether old deploy permalinks stay public until they are deleted (`docs/deploy.md` §10).

`docs/deploy.md` §9 gives the exact `curl -sI` and console checks to run on the first preview.

## Corrections made during this step

- **`reports/build-report.md`:** a banner now gives the final-build figures (3,555 records, 94 files).
- **`reports/review-architecture-deploy.md`:** "1.69 GiB" corrected to 1.65 GiB (1,690 MiB).
- **`docs/technical-recommendations.md` §4.4:** marked superseded. NLTK data is vendored, not downloaded at build time.
- **Netlify's handoff, risk 6:** this claimed no privacy canary exists in `tests/browser/`. That is incorrect: `test_pyodide_worker.mjs` lines 46–312 contain it, and it passes.
