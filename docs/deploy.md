# Deploying EDUINTEL to Netlify

**Owner:** Netlify (`netlify-engineer`). **Status:** configuration and runbook prepared on 2026-12-04. **Nothing has been deployed.** No production deploy happens without the project lead's explicit go-ahead (`CLAUDE.md` §5; `reports/lead-decisions.md` item 5).

**Question this answers:** what must be true before a Netlify deploy, how the build runs, how to connect the repository, what to check after a deploy, and how to recover.

Labels used below: **[VERIFIED]** checked against an official page on the date shown; **[FROM NOTE]** taken from a `knowledge/netlify-engineer/` note verified on 2026-12-03 and not re-fetched today; **[MEASURED]** from our own run; **[RECOMMENDATION]**; **[UNVERIFIED]** could not be confirmed (what would confirm it is stated).

---

## 1. Prerequisites

| # | Prerequisite | Status |
|---|---|---|
| 1 | A GitHub repository that Netlify can read. The remote is `origin` (`https://github.com/<owner>/NLPFinalExam`). | Exists. Push rights needed by whoever connects it. |
| 2 | A Netlify account on the credit-based Free plan (300 credits a month, hard limit). | [VERIFIED 2026-12-04](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/). Legacy accounts may differ (`knowledge/netlify-engineer/plans-and-credits.md`). |
| 3 | `netlify.toml`, `requirements.txt` and `.python-version` committed at the repository root. | `netlify.toml` and `.python-version` are new and **not yet committed**. `requirements.txt` is committed. |
| 4 | `pipeline/build.py` (`python -m pipeline.build`). | **Missing.** Pipeline (`pipeline-engineer`) writes it. A Netlify build cannot succeed until it exists. |
| 5 | `site/` contents the build needs: `site/nltk_data/` zips (tracked), `site/py/*.py` and `site/js/*` (tracked). `site/index.html` and `site/data/*.json` are produced by the build and do not exist yet. | Partly present. See §3.2. |
| 6 | The abstracts file `data/raw/abstracts-*.json` is available to the build. | **Blocked by a licensing decision.** It is git-ignored (`.gitignore` line 12), so a Netlify clone does not contain it. See §8, "Missing abstracts file", and `reports/lead-decisions.md` item 1. |
| 7 | Local reproduction: fresh Python 3.13 virtual environment, `pip install -r requirements.txt`, `python -m pipeline.build`. | Not yet possible (item 4). Local `.venv` is Python 3.13.18 with pytest 9.2.0 [MEASURED 2026-12-04]. |

---

## 2. How Netlify builds EDUINTEL

Netlify does this on each deploy, in this order. Python runs at **build time only**.

1. **Clone** the commit in the Git repository (the build sees committed files only).
2. **Select the build image.** Ubuntu 24.04 (Noble) [VERIFIED 2026-12-04, Available software page via `knowledge/netlify-engineer/python-build-environment.md`]. Python is pinned with `PYTHON_VERSION = "3.13"` in `netlify.toml`. Python is not in the list of tools Netlify pins on the first build, so the pin matters [FROM NOTE].
3. **Install dependencies.** If `requirements.txt` is in the base directory, Netlify runs `pip install` on it automatically [VERIFIED 2026-12-04, [Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/)]. The pins are `nltk==3.9.4`, `spacy==3.8.18`, the `en_core_web_sm` 3.8.0 wheel URL, `scikit-learn==1.9.1`, `numpy==2.5.5`, `scipy==1.18.1` and `jsonschema==4.26.0` (`requirements.txt`). Do not repeat `pip install` in the build command.
4. **Run the build command** in Bash: `python -m pipeline.build` [VERIFIED 2026-12-04, `netlify.toml`, [File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration.md): "The `[build]` command runs in the Bash shell"]. It reads committed files, makes no API calls and writes `site/`.
5. **Publish** only `site/`. "Only files in the publish directory are deployed" [VERIFIED 2026-12-04 via the build overview; also in `knowledge/netlify-engineer/static-publishing-and-deploys.md`].
6. **Deploy atomically.** "No changes go live on your site's public URL before all changes have been uploaded" [VERIFIED 2026-12-04, [Deploy overview](https://docs.netlify.com/deploy/deploy-overview.md)].

**Runtime:** static files only. Netlify serves `site/` from its CDN. Netlify Functions are TypeScript, JavaScript or Go, so Python cannot run per request. EDUINTEL uses no Functions, Edge Functions or Netlify Server [FROM NOTE `runtime-constraints-and-functions.md`; `docs/netlify-architecture.md` §2.1]. In the browser, Pyodide runs NLTK 3.9.4 in a module Web Worker, loaded from jsDelivr; spaCy does not run in the browser [`docs/browser-analysis.md` §2].

**Dependency cache:** Netlify caches installed dependencies after the first build [VERIFIED 2026-12-04, Manage dependencies]. Which pip directories are cached is **[UNVERIFIED]** (the Noble build script was not inspected). Use "Retry without cache" when a stale environment is suspected (§7).

---

## 3. Configuration in this repository

### 3.1 Files

| File | Purpose |
|---|---|
| `netlify.toml` | Build command, publish directory, `PYTHON_VERSION`, headers (CSP, MIME type for `.mjs`, security headers). Netlify reads it from the repository root. |
| `.python-version` | Local hint for pyenv, uv or similar: `3.13`. **Netlify does not document reading this file**, so it is not a Netlify pin. The Netlify pin is `PYTHON_VERSION`. |
| `requirements.txt` | Exact build pins (§2, step 3). |
| `tests/deploy/test_netlify_config.py` | Checks the points above (§9). |

`.python-version` is not a documented Netlify mechanism. The official [Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/) page lists only `PYTHON_VERSION`, `runtime.txt` and `Pipfile`, and was re-checked on 2026-12-04 [VERIFIED]. We do not add `runtime.txt`, because two Netlify pins would be able to drift apart (`knowledge/netlify-engineer/python-build-environment.md`).

### 3.2 Publish directory contents

`site/` is the only folder that reaches the public. Tracked today: `site/js/{analyzer-client.js, pattern-matcher.js, pyodide-worker.mjs}`, `site/py/{nltk_core.py, live_nltk.py}`, `site/nltk_data/{tokenizers/punkt_tab.zip, corpora/stopwords.zip, sentiment/vader_lexicon.zip, SHA256SUMS}`. The build adds `site/data/*.json` and `site/data/entity_patterns.json`. The working tree also has a git-ignored `site/py/__pycache__/` from local runs; Netlify never sees it, because builds use a clean clone. The test `test_publish_directory_tracks_no_dev_or_raw_files` checks the tracked files.

Headers are global. Netlify does not scope `[[headers]]` to a deploy context [VERIFIED 2026-12-04, [Custom headers](https://docs.netlify.com/manage/routing/headers/)].

### 3.3 Headers in `netlify.toml`

| Path | Header | Value and reason |
|---|---|---|
| `/*` | `Content-Security-Policy` | The policy in `netlify.toml`, **enforced**. It is the string measured in Chromium with zero console errors (`reports/pyodide-performance.md`). Without `'wasm-unsafe-eval'`, the analyser times out after 60 s. Enforcing is safe because the measured string is the shipped string (checked by a test). Trade-off: `style-src 'self'` blocks inline `style` attributes. |
| `/*` | `Referrer-Policy` | `no-referrer` (`docs/privacy.md` §4). |
| `/*` | `X-Content-Type-Options` | `nosniff`. Needs correct MIME types for module scripts (see next row). |
| `/*` | `X-Frame-Options` | `DENY` (also `frame-ancestors 'none'` in the CSP). |
| `/*` | `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), interest-cohort=()`. `interest-cohort` is a legacy directive kept because the lead asked for it. |
| `/js/*.mjs` | `Content-Type` | `text/javascript; charset=utf-8`. Netlify's MIME mapping for `.mjs` is **[UNVERIFIED]** (the header docs do not describe a default). Without the explicit value, `nosniff` could block the module worker. This is a reasoned expectation, not a measured failure. |
| `/js/*.mjs` | `Cache-Control` | `public, max-age=0, must-revalidate`. Same as the Netlify default. The worker pins the Pyodide version, so it must revalidate. |

Why the CSP is on `/*` and not only on the analyser page: a page `<meta>` CSP does not govern a same-origin module worker. The worker's own response headers do, so the header must reach `/js/pyodide-worker.mjs` [MEASURED, `reports/pyodide-performance.md`; `docs/browser-analysis.md` §6]. A `/*` rule covers it.

### 3.4 Caching

- `/data/*`, `/nltk_data/*`, `/py/*` and `/js/*` have **no cache rule**, so Netlify's default applies: browser `public, max-age=0, must-revalidate`, CDN copy purged on every deploy [VERIFIED 2026-12-04, Caching overview cited in `knowledge/netlify-engineer/headers-and-caching.md`].
- **Never** add `immutable` to these un-hashed paths. A redeploy would leave browsers serving old data for up to a year (`docs/adr/0001-static-data-layout.md`, decision 2).
- Pyodide itself is loaded from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`, a version-pinned URL. Jsdelivr sends `max-age=31536000` for it [FROM NOTE, measured 2026-12-03].

### 3.5 No redirects, no functions

- **No redirects.** The app is expected to use hash routing, which the server never sees, so no rewrite is needed. A `/* /index.html 200` fallback would turn a missing data file into an HTML 200. **[UNVERIFIED]** until `site/index.html` exists and Interface confirms the routing.
- **No functions.** Python is not a Functions language [VERIFIED 2026-12-04 via `knowledge/netlify-engineer/runtime-constraints-and-functions.md`].

---

## 4. Connect the GitHub repository (first time only)

**[UNVERIFIED]** The Netlify docs page with the exact clicks was not reachable on 2026-12-04 (the `build/get-started` URL returned 404). Confirm the labels on the screen before you rely on this list.

1. Sign in to Netlify. Create a new project from Git: "Add new project" or "Import an existing project" (labels to confirm).
2. Choose **GitHub**, authorise the Netlify app, and select the repository.
3. On the build settings screen, check the values in §5. Because `netlify.toml` overrides the UI [VERIFIED 2026-12-04, File-based configuration], the file wins. Leave the UI fields matching `netlify.toml`.
4. **Before** the first build, set the production branch to the branch you intend to publish from. The production branch is set under "Project configuration > Developer settings > Continuous deployment > Branches and deploy contexts" [VERIFIED 2026-12-04 as a navigation path, Deploy overview]. The name of the default branch for this repository is **[UNVERIFIED]**; the current working branch is `claude/intelligent-goodall-32cdjb`, which is not the production branch.
5. Do **not** click Deploy for production. Start with a Deploy Preview from a pull request (§6).

**Gate.** Netlify builds and publishes the production branch after each merge [VERIFIED 2026-12-04, Deploy overview: "By default, Netlify deploys your site's production branch after every merge"]. Until the lead gives the go-ahead, either keep the production branch unmerged or lock the production deploy. Locking stops auto-publishing [VERIFIED 2026-12-04, same page]. Whether a locked production build still costs 15 credits is **[UNVERIFIED]**, so do not rely on locking to save credits.

---

## 5. Build settings to confirm

| Setting | Value | Where |
|---|---|---|
| Base directory | empty (repository root) | `netlify.toml` (no `base` key) |
| Build command | `python -m pipeline.build` | `netlify.toml` `[build] command` |
| Publish directory | `site` | `netlify.toml` `[build] publish` |
| Functions directory | none (`netlify/functions` absent) | repository |
| `PYTHON_VERSION` | `3.13` | `netlify.toml` `[build.environment]` |
| Environment variables with secrets | **none** | The build needs no secret. Never add an API key, here or in `netlify.toml` (`CLAUDE.md` §7). |

First log lines to check on the first preview: Python version (3.13.x), `pip install` of `requirements.txt`, then each `[build] stage=` line from `pipeline.build` and the publish step. `NETLIFY_BUILD_DEBUG=true` can be set in the UI for more output; delete it afterwards [FROM NOTE `deployment-diagnostics.md`].

---

## 6. Deploy previews versus production

| | Deploy Preview | Production deploy |
|---|---|---|
| Trigger | A pull request (default for PRs) [VERIFIED 2026-12-04, Deploy overview] | A merge to the production branch [VERIFIED 2026-12-04] |
| Cost, Free plan | **0 credits** [VERIFIED 2026-12-04, How credits work] | **15 credits** each [VERIFIED 2026-12-04] |
| URL | `deploy-preview-<PR number>--<site>.netlify.app` [VERIFIED 2026-12-04] | the primary site URL |
| Search indexing | `X-Robots-Tag: noindex` added [VERIFIED 2026-12-04] | indexed |
| Fork pull requests on a public repo | Default policy is "Require approval", so a team owner approves before the build runs [VERIFIED 2026-12-04, untrusted deploys policy] | n/a |

Iterate on previews. Use a production deploy only after the lead's go-ahead and a reviewed preview. Failed deploys and rollbacks cost nothing [VERIFIED 2026-12-04].

Preview URLs can be shared with anyone who has the link unless password protection is on [VERIFIED 2026-12-04]. The preview runs the same build and the same headers, so it is the correct test environment.

---

## 7. Verify after the deploy

Replace `<preview>` with the Deploy Preview hostname. Run these on the preview first, then on production only after approval.

```bash
# 1. Security headers on the document (expect the CSP, Referrer-Policy, nosniff, DENY, Permissions-Policy)
curl -sI https://<preview>/ | grep -i -E "^(content-security-policy|referrer-policy|x-content-type-options|x-frame-options|permissions-policy):"

# 2. The module worker: JavaScript MIME type, the same CSP, revalidated
curl -sI https://<preview>/js/pyodide-worker.mjs | grep -i -E "^(content-type|content-security-policy|cache-control):"

# 3. Un-hashed data: no immutable; expect max-age=0, must-revalidate
curl -sI https://<preview>/data/build_info.json | grep -i -E "^(cache-control|content-type):"

# 4. NLTK zip and Pyodide's Python helper are served
curl -sI https://<preview>/nltk_data/corpora/stopwords.zip | head -1
curl -sI https://<preview>/py/live_nltk.py | head -1
```

Expected results: `content-security-policy` present on every path; `content-type: text/javascript` for `.mjs`; no `immutable` anywhere; status `200` for each file. Any `immutable` on `/data`, `/nltk_data`, `/py` or `/js` is a blocking defect.

**In the browser (DevTools):**
- Network tab, click the document, Headers, Response Headers: the CSP string matches `netlify.toml`.
- Console: zero "Content Security Policy" errors and zero module-MIME errors.

**Analyse Your Own Research page** (`/analyze.html` is **[UNVERIFIED]**: the path is taken from `CLAUDE.md`/`docs/privacy.md` and must be confirmed once built):
- Type a sentence. The status moves through `loading-pyodide`, `loading-nltk`, `loading-data`, `ready`, then `analyzing`.
- Expect the label "Computed in your browser with NLTK" and the parity note (ADR-0002 §4).
- Expect no console errors, and an empty localStorage, sessionStorage and cookie jar after analysis (the privacy canary test, `tests/browser/`).
- If the status stops at `loading-pyodide` and the page reports "timed out after 60 s", the CSP on the worker is wrong (`'wasm-unsafe-eval'` missing). This was the measured failure mode.

Browser tests against the preview URL (navigation, filters, mobile width 360 px, console errors) belong to Quality (`qa-engineer`). They are **not yet run** against any Netlify URL.

---

## 8. Troubleshooting

| Symptom in the deploy log or on the site | Likely cause | What to do |
|---|---|---|
| `pip` fails fetching `en_core_web_sm-3.8.0-py3-none-any.whl` from the GitHub release URL | The model is installed from a direct URL in `requirements.txt`, so pip downloads it from github.com during install. A failure there is **[UNVERIFIED]** as a recurring problem. | Retry the deploy. If it fails again, use "Retry without cache" (§8 "Build cache"). Do not switch to `spacy download` in the build, because that bypasses the pin. |
| `pip` tries to compile spaCy or another package from source | No binary wheel for the Python version in use | Confirm `PYTHON_VERSION = "3.13"` and check the first log lines. spaCy 3.8.18 publishes cp313 manylinux wheels [FROM NOTE, PyPI checked 2026-12-03]. |
| `No module named nltk` / `spacy` | `requirements.txt` is not in the base directory, so Netlify did not install it | Keep it at the repository root. |
| `LookupError: Resource punkt_tab not found` (or similar NLTK error) | The build cannot find the NLTK data | The data is vendored in `site/nltk_data/` (tracked zips). The build must point `nltk.data.path` at it and must not call `nltk.download()`. Pipeline owns this (`knowledge/pipeline-engineer/nltk-data-at-build-time.md`). |
| The build needs a network download of NLTK data | Not expected: the zips are committed | If it happens, the build is wrong. Report it to Pipeline. |
| Build is slow or times out | Build time not yet measured on Netlify. The timeout is **[UNVERIFIED]**: a 2024 Netlify staff forum post says 15 minutes, and the current troubleshooting page does not state one [VERIFIED 2026-12-04 that the page states none]. | Record the build time from the log on the first preview. Keep `pipeline.build` to a few minutes (`docs/technical-recommendations.md` §4.4). |
| **Missing abstracts file** | `data/raw/abstracts-*.json` is git-ignored, so the Netlify clone does not have it. The build needs it (`reports/lead-decisions.md` item 1). | Expected to **fail loudly** with a clear `[build] ERROR` message (requirement for Pipeline; not yet implemented). The fix is the licensing decision, not a Netlify setting. The three options are in `reports/lead-decisions.md`. Until then no deploy can publish the corpus. |
| CSP header missing on the site | A header typo is not a failed deploy. Netlify reports unprocessable rules in the deploy summary and log, not as a failure [FROM NOTE 2026-12-03, `knowledge/netlify-engineer/headers-and-caching.md`, citing the post-processing section of the troubleshooting tips; not re-fetched today]. | Read the deploy summary. Fix the rule. |
| Analyser stuck, timeout after 60 s | `'wasm-unsafe-eval'` missing from the worker's CSP, or a CSP typo | Check §7 headers on `/js/pyodide-worker.mjs`. |
| Worker does not start, console says a module script has the wrong MIME type | `.mjs` served with the wrong `Content-Type` | Check §7 step 2. Adjust the `/js/*.mjs` rule. |
| Visitors see old data after a redeploy | An `immutable` header on an un-hashed path | Remove it. Never add `immutable` to these paths (§3.4). |
| `Site not available` on the site | Credits exhausted on the Free plan (paused site) [VERIFIED 2026-12-04, How credits work] | Check the Usage page. See §10. |
| Deploy fails with too many files or a large file | More than 54,000 files in one directory, or a file over 10 MB (the CDN may fail the whole deploy) [VERIFIED 2026-12-04, Deploy overview and troubleshooting tips] | Shard the JSON. Keep each file well under 10 MB. |
| Build cache | A stale cached environment | Deploys → the failed deploy → retry from the latest branch commit → "Retry without cache" [VERIFIED 2026-12-04, troubleshooting tips quote]. A retry builds from the branch head, which may differ from the original commit. |
| Diagnosis of a failed build | Diagnosis without cost | "Why did it fail?" on the failed deploy costs no credits. "Fix with agent" uses credits [VERIFIED 2026-12-04, Deploy overview]. Avoid it on the Free plan. |

---

## 9. Local checks before any deploy

```bash
# Config checks (no network, no Netlify account)
cd /home/user/NLPFinalExam && .venv/bin/python -m pytest tests/deploy -q

# Once pipeline/build.py exists: the exact build command in a clean clone, then serve the output
rm -rf /tmp/eduintel-clean && git clone --depth 1 "file://$PWD" /tmp/eduintel-clean
cd /tmp/eduintel-clean && python3.13 -m venv .venv-clean && . .venv-clean/bin/activate
pip install -r requirements.txt && python -m pipeline.build
python -m http.server 8000 -d site   # headers are NOT applied by http.server
```

The clean clone is the only faithful test of "committed state only". Note that the clean clone will not contain the git-ignored abstracts file, so `pipeline.build` must fail there until the lead decides §8. `python -m http.server` does not apply `netlify.toml` headers. Use a Deploy Preview, or `netlify dev` **[UNVERIFIED]** for a local header check.

---

## 10. Free-plan credits

- Free plan: 300 credits a month, **hard limit**. When used up, all web projects are paused and visitors see "Site not available" [VERIFIED 2026-12-04].
- Production deploy: 15 credits. Deploy Previews and branch deploys: 0. Failed deploys and rollbacks to a previous production deploy: 0 [VERIFIED 2026-12-04].
- Bandwidth: 20 credits per GB. Web requests: 2 credits per 10,000 [VERIFIED 2026-12-04].
- Build minutes are not a separate metric on credit plans [FROM NOTE, Billing FAQ].
- Estimated budget (ESTIMATE, from `knowledge/netlify-engineer/plans-and-credits.md`): about 160 of 300 credits a month with 8 production deploys and about 1.5 GB of bandwidth. Self-hosting Pyodide would add about 150 credits per 1,000 cold visits, so it stays on jsDelivr.

---

## 11. Rollback

1. Open the site's **Deploys** page, find the last good **production** deploy, and publish it again. The button label is **[UNVERIFIED]** (the docs describe the published deploy and rollback; confirm the label on the screen). Rolling back to a previous production deploy costs 0 credits [VERIFIED 2026-12-04].
2. To stop auto-publishing while investigating, lock the current deploy [VERIFIED 2026-12-04, Deploy overview: "lock a deploy and stop auto-publishing"].
3. Do not roll back by reverting the commit and pushing. That triggers a new production build, which costs 15 credits if it succeeds, and it may fail again.
4. Record the incident in `reports/` with the deploy-log permalink, the cause and the fix (`knowledge/netlify-engineer/deployment-diagnostics.md`).

---

## 12. Deploy-readiness checklist

- [ ] Lead's explicit go-ahead recorded for production (`reports/lead-decisions.md` item 5).
- [ ] Abstracts licensing decision made, or the publish path changed by ADR (`reports/lead-decisions.md` item 1).
- [ ] `pipeline/build.py` exists; `python -m pipeline.build` passes in a clean clone with only `requirements.txt` installed.
- [ ] `pytest tests/deploy -q` passes (23 passed on 2026-12-04, with `netlify.toml` as committed in this change).
- [ ] `site/` contains no `__pycache__`, `.pyc`, `.env`, raw snapshot, or abstracts file (`test_publish_directory_tracks_no_dev_or_raw_files`).
- [ ] No `immutable` on `/data`, `/nltk_data`, `/py` or `/js` (test and §7).
- [ ] Preview: §7 headers verified with `curl -sI`; browser console clean; Analyse page reaches `ready`.
- [ ] Preview: data files, versions and browser tests run by Quality against the preview URL.
- [ ] Build time and build-image Python version recorded from the preview log.
- [ ] Production branch set, and locking or merge policy agreed (§4).
- [ ] Rollback path tested on a preview or documented with the label confirmed (§11).

---

## 13. Limitations

- The Netlify UI steps (§4) and the rollback button (§11) are **[UNVERIFIED]** on screen labels.
- The build timeout, build memory and CPU, and the Noble pip cache directories are **[UNVERIFIED]**.
- Netlify's MIME mapping for `.mjs` and the rule-merge behaviour when two `[[headers]]` rules both match `/js/pyodide-worker.mjs` are **[UNVERIFIED]**. Confirm with `curl -sI` on the preview.
- The browser measurements come from headless Chromium only. Firefox and Safari are **[UNVERIFIED]**.
- `netlify.toml` was not validated against Netlify's published JSON schema, and no `netlify build` dry run was made, because `pipeline.build` does not exist yet. Both are **[UNVERIFIED]**.
- `tests/deploy` checks the file's content. It does not prove that Netlify applies it. Only a deploy does that.

---

## 14. Verified facts vs. recommendations

| Statement | Status | Source |
|---|---|---|
| `PYTHON_VERSION` is a documented pin; `.python-version` is not | VERIFIED 2026-12-04 | [Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/) |
| `requirements.txt` in the base directory is pip-installed automatically | VERIFIED 2026-12-04 | same |
| `[build]` command runs in Bash; `netlify.toml` overrides the UI | VERIFIED 2026-12-04 | [File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration.md) |
| `[[headers]]` supports `for` and `[headers.values]`; globs can appear inside a path segment; headers are global | VERIFIED 2026-12-04 | [Custom headers](https://docs.netlify.com/manage/routing/headers/) |
| Netlify's header docs do not mention a MIME default for `.mjs` or CSP handling | VERIFIED 2026-12-04 (absence on the page) | same |
| Only the publish directory is deployed; deploys are atomic | VERIFIED 2026-12-04 | [Deploy overview](https://docs.netlify.com/deploy/deploy-overview.md) |
| 54,000 files per directory; files over 10 MB may fail the deploy | VERIFIED 2026-12-04 | Deploy overview; [Troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/) |
| Free plan 300 credits, hard limit; production 15; previews 0; failed deploys and rollbacks 0 | VERIFIED 2026-12-04 | [How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/) |
| Deploy Previews by default for PRs; production deploy after merge; fork PRs need approval by default | VERIFIED 2026-12-04 | [Deploy overview](https://docs.netlify.com/deploy/deploy-overview.md) |
| "Retry without cache" exists; no build timeout stated on the troubleshooting page | VERIFIED 2026-12-04 | [Troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/) |
| Build timeout is 15 minutes | UNVERIFIED (2024 forum post only) | `knowledge/netlify-engineer/python-build-environment.md` |
| CSP string works with Pyodide 314.0.8 in headless Chromium; zero violations; missing `'wasm-unsafe-eval'` gives a 60 s timeout | MEASURED 2026-12-04 (Chromium only) | `reports/pyodide-performance.md` |
| A page `<meta>` CSP does not govern the module worker; the header does | MEASURED 2026-12-04 | `reports/pyodide-performance.md`; `docs/browser-analysis.md` §6 |
| Enforce the CSP, not Report-Only | RECOMMENDATION, justified by the measured string | §3.3 |
| `/*` header rule covers the worker | RECOMMENDATION; to confirm on a preview | §3.3, §7 |
| Explicit `text/javascript` for `.mjs` | RECOMMENDATION; Netlify MIME default UNVERIFIED | §3.3 |
| No `immutable` on un-hashed paths | RECOMMENDATION from ADR-0001 | `docs/adr/0001-static-data-layout.md` |
| Hash routing, so no redirect | ASSUMPTION; UNVERIFIED until `site/index.html` exists | §3.5 |

## 15. Sources

- [Manage dependencies (Python, dependency cache)](https://docs.netlify.com/build/configure-builds/manage-dependencies/). Verified: 2026-12-04.
- [File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration.md). Verified: 2026-12-04.
- [Custom headers](https://docs.netlify.com/manage/routing/headers/). Verified: 2026-12-04.
- [Deploy overview](https://docs.netlify.com/deploy/deploy-overview.md) (atomic deploys, deploy contexts, previews, production branch, locking, untrusted deploys). Verified: 2026-12-04.
- [How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/). Verified: 2026-12-04.
- [Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/) (retry without cache; file size; many files). Verified: 2026-12-04.
- Not reachable on 2026-12-04: `https://docs.netlify.com/build/get-started/` (HTTP 404). Netlify docs index: `https://docs.netlify.com/llms.txt`.
- Knowledge (verified 2026-12-03, not re-fetched): `knowledge/netlify-engineer/` (README, python-build-environment, headers-and-caching, static-publishing-and-deploys, plans-and-credits, deployment-diagnostics, runtime-constraints-and-functions, annotated-netlify-toml).
- Project: `docs/netlify-architecture.md` §2; `docs/technical-recommendations.md` §4.4; `docs/adr/0001-static-data-layout.md`; `docs/adr/0002-shared-contracts.md`; `docs/privacy.md` §4; `docs/browser-analysis.md` §6; `reports/pyodide-performance.md` (CSP table, 2026-12-04); `reports/lead-decisions.md`.
