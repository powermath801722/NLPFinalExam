# Phase 10 review: deploy feasibility of the EDUINTEL architecture

**Reviewer:** Architect (`software-architect`). **Date:** 2026-12-04. **Reviewed:**
* `netlify.toml` and `docs/deploy.md` (Netlify's runbook);
* `requirements.txt`, `pipeline/build.py` and `pipeline/export/`;
* `site/index.html`, `site/js/**` and `site/py/**`;
* `site/data/` as built at 06:38:44Z.

**Status:** read-only review of other owners' files. No Netlify CLI was run and nothing was deployed. **No deploy may happen before finding 1 is decided by the project lead.**

**Question this answers:** can the current architecture be built and served on Netlify as designed? What stops it, and what are the lead's options for the abstracts blocker?

**Consulted.**
* Knowledge notes:
  * `knowledge/software-architect/netlify-build-vs-runtime.md`
  * `knowledge/software-architect/static-data-architecture.md`
  * `knowledge/software-architect/static-site-security.md`
  * `knowledge/software-architect/pyodide-constraints.md`
  * `knowledge/software-architect/module-boundaries.md`
  * `knowledge/software-architect/json-schema-data-contracts.md`

  All were verified 2026-12-03. I also used `knowledge/netlify-engineer/python-build-environment.md` and `plans-and-credits.md`.
* Docs:
  * `docs/technical-recommendations.md` §4.4
  * `docs/netlify-architecture.md` §2
  * `docs/data-licensing.md` §2.4 and §2.6
  * `docs/deploy.md`
  * `docs/adr/0001` to `0006`
* Reports: `reports/build-report.md`, `reports/lead-decisions.md` and `reports/review-licensing-provenance.md` (Ethics, findings 9 to 11).

Labels: **[MEASURED]** (own run, method given), **[VERIFIED]** (checked at the source on the date given), **[FROM DOC]** (taken from a project doc or report), **[UNVERIFIED]**, **[RECOMMENDATION]**.

## 1. Summary

| Area | Verdict |
|---|---|
| Runtime model (no Python or spaCy at request time, no spaCy in Pyodide) | **Holds.** See finding 7. |
| Script origins (only self and `cdn.jsdelivr.net`) | **Holds.** See finding 8. |
| Build time on Netlify | **Likely feasible, not yet measured on Netlify.** The local run takes 170 to 228 s against an UNVERIFIED 15 min timeout. See finding 4. |
| Build memory on Netlify | **Unknown capacity.** The build peaks at 1.65 GiB (1,690 MiB; corrected from "1.69 GiB" by Atlas 2026-12-04), and there is no switch to lower it under the fixed command. See finding 3. |
| Model wheel download | **Feasible.** It comes from a GitHub release asset host at build time only. See finding 5. |
| Data budgets | **Within budget.** 18.4 of 25 MB; the index is 1.30 of 1.5 MB. See finding 9. |
| Reproducible output | **Defect.** The build is not byte-deterministic across processes. See finding 2. |
| Abstracts file | **Blocking.** A Netlify clone cannot build. Options are laid out for the lead in finding 1. |

## 2. Findings

### 1. [blocking] A Netlify clone cannot build: the abstracts file is git-ignored

**Evidence.**
* `.gitignore` lists `data/raw/abstracts-*.json`. `git ls-files data/raw` lists only `snapshot-2026-12-04.json` and `NOTICE-third-party-abstracts.md`.
* The committed snapshot has no abstract text. Its record keys include `abstract_rights_tier` and `abstract_word_count`, but no text field [MEASURED, 2026-12-04].
* `pipeline/build.py` raises `BuildError("abstracts file missing ...")`, and `main()` returns 1. I confirmed this by running `run()` on a scratch copy holding only the snapshot. The error was "abstracts file missing ... Never falling back to empty or fabricated text" [MEASURED].
* On Netlify, the deploy would therefore fail loudly, which is correct. It would never publish anything.
* `docs/deploy.md` §8 still says the fail-loud check is "not yet implemented". That text is stale; see finding 10.

**Facts that apply to every option.**
* The abstracts file is 5,937,481 B and covers 3,802 records.
* The public `site/data/` already holds the full open-tier (CC BY) abstracts and restricted excerpts of at most 100 words. That is 1,149 open and 2,489 restricted of the 3,638 published records [FROM DOC, Ethics review §A].
* So the question is only where the **full restricted text** (the build input) lives.
* The site files themselves are governed by `docs/data-licensing.md` §2.4 item 4 and §2.6, which say shards count as downloads.

**Options for the lead** (`reports/lead-decisions.md` item 1). Licensing statements are design positions, not legal advice.

| | (a) Commit the abstracts to the public repo | (b) Make the repo private and commit them | (c) Build locally, deploy the prebuilt `site/` | (d) CI artifact (for example GitHub Actions builds, then deploys) |
|---|---|---|---|---|
| What changes | Remove one `.gitignore` line. | Repo visibility, plus the same `.gitignore` line. Netlify then reads a private repo. | Two variants. **c1:** commit `site/data/` and change the Netlify command to a validation-only step (for example `python -m pipeline.verify`). **c2:** keep the Git integration off and upload `site/` with `netlify deploy` from a developer machine. | A CI workflow fetches the abstracts from private storage, runs `python -m pipeline.build`, and deploys with a Netlify token. |
| Licensing exposure | **Highest.** It is a public, machine-readable bulk copy of about 2,650 restricted abstracts, and git history makes it permanent (`docs/data-licensing.md` §2.4, "Honest residual risk"). | **Low.** A private copy held by a service provider, not redistributed. | **Lowest.** The repo holds exactly what the public site serves (c1) or nothing more (c2). The full restricted text never leaves the developer machine. | **Low to medium.** Depends on where the text is stored: an encrypted file in the public repo, a private bucket, or a private repo. |
| CLAUDE.md conflicts | Violates §7 "Never provide a bulk abstract export" in substance: a raw file in a public repo is downloadable in bulk. | §2 unchanged. §7 OK. Lead decision 3 (takedown contact = GitHub Issues) breaks, because the public cannot open issues on a private repo, so a new takedown channel is needed. The history problem in lead decision 7 is contained only if the whole repo, dev branch included, is private. | Changes §2 ("Netlify build runs `python -m pipeline.build`") and §11 ("the exact Netlify build command"). Needs a new ADR, and the lead edits CLAUDE.md. §7 OK. | Changes §2 (the build runs in CI, not on Netlify). Adds a deploy token held as a CI secret: allowed, because it is not in the repo, but it is a new secret to manage. Production deploys from CI must stay gated on the lead (§5). |
| Reproducibility for reviewers | Anyone can rebuild. | Only invited collaborators can rebuild or see the code. | **c1:** anyone can verify the published files against the schemas and the manifest, but no one without the abstracts can rebuild (true of every option except (a)). **c2:** nothing published is in git. | Rebuild only in CI or with access to the storage. |
| Netlify build risk | Full pip install plus the 3 to 4 min build on Netlify (findings 3 to 5). | Same as (a). | **c1:** the Netlify build only validates, which takes seconds; the model download, memory and timeout risks disappear. **c2:** no Netlify build at all. | Moves the risk to CI, where runner limits are documented [UNVERIFIED: docs.github.com was not reachable from this session]. |
| Free Deploy Previews and rollback | Yes | Yes. Netlify's private-repo support on the Free plan is [UNVERIFIED]. | **c1:** yes, through Git. **c2:** draft deploys only; their credit cost is [UNVERIFIED]. | Possible through the CLI; more setup. |
| Moving parts added | 0 | 0 (one setting) | **c1:** a verify command, an un-ignored `site/data/`, an ADR. **c2:** a manual CLI step. | A workflow, a token, private storage, a fetch step. |

**Recommendation (not a decision): (c1).**
* It is the only option that keeps the repository public with no bulk third-party text.
* It needs no new secret.
* It keeps Git-driven, zero-credit Deploy Previews and rollback.
* It removes every Netlify build-capacity unknown (findings 3 to 5).

**Costs of (c1):**
* Netlify no longer runs spaCy and NLTK itself. The NLP still runs at build time, but on the developer machine.
* `build_info.json` must record which commit produced the files, and the verify step must reject a `site/data/` that does not match the committed snapshot hash and the current schemas.
* CLAUDE.md §2 and §11 change, which is the lead's decision.

**If the lead requires that Netlify itself runs the NLP pipeline, prefer (b) over (a)**, and also settle the takedown channel. (d) has the most moving parts for the least gain and is not recommended.

**What each option needs, by owner:**
* (a)/(b): the lead (visibility, takedown channel), Curator (un-ignore and commit the file), Netlify (private-repo connection).
* (c1): Architect (ADR-0007), Pipeline (a `pipeline/verify.py` with schema, budget, manifest-hash and licensing checks; un-ignore `/site/data/`), Netlify (`netlify.toml` command, runbook), the lead (CLAUDE.md §2 and §11).
* (c2): Netlify (runbook for `netlify deploy --dir site`), the lead (runs it).

### 2. [major] The build output is not deterministic across processes: shard cue order varies

**Evidence [MEASURED, 2026-12-04].** I ran a full build into a scratch directory and compared it with the current `site/data/`.
* 92 of 95 JSON files are byte-identical, ignoring `build_info.json`.
* `records/shard-005.json`, `shard-052.json` and `shard-058.json` differ.
* In each, one record's `cues` holds **the same set of rows in a different order**. An example is the SN_CASE and SN_CUE rows at identical (start, end).

**Cause.** `pipeline/export/records.py` line 150 is:
```python
cues = sorted({tuple(c) for c in cues}, key=lambda c: (c[3], c[4], c[0], c[1]))[:MAX_CUES]
```
* The sort key omits `rule` and `sent`, so ties keep the iteration order of the set.
* That order depends on the string hash seed, which changes per process.
* Because of `[:MAX_CUES]`, a tie at the cut-off can also change **which** cues are kept, not just their order.

**Impact.**
* It breaks CLAUDE.md §6 and ADR-0001: the same snapshot must give identical files apart from `build_info.json`.
* Under (a), (b) or (d), every deploy churns shards.
* Under (c1), it makes a "rebuild matches the commit" check impossible.

**Fix (Pipeline).**
* Sort on the full tuple: `key=lambda c: (c[3], c[4], c[0], c[1], c[2], c[5])`, or plainly `sorted(set(...))` after reordering the fields.
* Audit other `sorted({...}, key=...)` calls for partial keys.
* Add a determinism test that runs the fixture build twice with different `PYTHONHASHSEED` values and compares the bytes.

### 3. [major] Build memory: the peak is 1.65 GiB (1,690 MiB; corrected from "1.69 GiB" by Atlas 2026-12-04), Netlify's build memory is unknown, and there is no lever under the fixed command

**Evidence [MEASURED, 2026-12-04].**
* I ran the full build (`run(BuildConfig(site=<scratch>))`, `n_process=2`) on this machine (4 vCPU, 15 GiB).
* I sampled the RSS of the whole process tree every 0.5 s.
* The peak was **1,690 MiB**. The run took 193.4 s in-process and 197.6 s wall. n = 1 run.

**Gaps.**
* Netlify's build memory and CPU are [UNVERIFIED]. No current docs page states them (`knowledge/netlify-engineer/python-build-environment.md`).
* That note's line "spaCy `en_core_web_sm` needs well under 1 GB" is true for the model alone but **understates the full pipeline**. Proposed note update: "full `pipeline.build`, 1.65 GiB (1,690 MiB; corrected from "1.69 GiB" by Atlas 2026-12-04) peak process-tree RSS with `n_process=2`, measured 2026-12-04".

**Fix.**
* Pipeline reads an optional `EDUINTEL_N_PROCESS` environment variable (default 2). Then `netlify.toml [build.environment]` can drop it to 1 without changing the fixed command.
* Pipeline measures the `n_process=1` peak.
* Netlify records memory errors, if any, from the first preview log.
* This finding does not apply under (c).

### 4. [minor] Build time: about a 4 to 5x margin locally, not yet measured on Netlify

**Evidence.**
* 169.6 s in-process and 2 m 53 s wall [FROM DOC, `reports/build-report.md`].
* Earlier runs took 228 s and 184 s, and my run took 193.4 s [MEASURED]. All runs used 4 vCPU.
* Not included: Netlify's first-build `pip install` (spaCy, scipy, scikit-learn and numpy wheels plus the 12.8 MB model wheel) and Netlify's vCPU count [UNVERIFIED].
* The 15 min timeout comes only from a 2024 staff forum post [UNVERIFIED, `docs/netlify-architecture.md` §2.6].

**Fix (Netlify).** Record the install and build durations from the first preview log, as planned in `docs/deploy.md` §12. This finding does not apply under (c).

### 5. [minor] The model wheel is downloaded from GitHub's release-asset host at install time; there is no integrity pin

**Evidence [VERIFIED 2026-12-04, `curl -sIL`].**
* `requirements.txt` points to `https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl`.
* That URL answers `302` to `release-assets.githubusercontent.com`, which then answers `200` with `Content-Length: 12806118` and `application/octet-stream`.
* So the Netlify install depends on github.com and release-assets.githubusercontent.com. It does so at **build time only**, never at runtime.
* The file comments out hashes on purpose (hash-checking mode would apply to every line).

**Fix (Pipeline and Netlify).**
* Option one: Pipeline's preflight already checks the installed model version. Pipeline could also compare the installed wheel's `RECORD` or `direct_url.json` hash with a value recorded in `data/metadata/`.
* Option two: test whether pip honours a `#sha256=` fragment on a direct URL without switching every line into hash mode [UNVERIFIED].
* This finding does not apply under (c).

### 6. [minor] The production build path depends on a `scripts/dev/` module, and asset staging ignores `BuildConfig.site`

**Evidence.**
* `pipeline/build.py` (stage `stage_browser_assets`) imports `scripts/dev/stage_browser_assets.py`.
* It calls `stage(cfg.root)`, which writes into the repo's `site/nltk_data` and `site/py` even when `cfg.site` points elsewhere. This was observed in my scratch build. The writes are idempotent copies of tracked files.

**Fix (Pipeline).**
* Move the staging function to `pipeline/export/assets.py`, which is `pipeline`-owned and matches `module-boundaries.md`.
* Pass it the output root.

### 7. [pass, no action] No component assumes Python or spaCy at request time, or spaCy in Pyodide (CLAUDE.md §10)

**Checks [MEASURED, 2026-12-04].**
* There is no `netlify/`, `functions/` or `edge-functions/` directory.
* `netlify.toml` has no `[functions]`, `[[edge_functions]]` or redirects to an API.
* `grep` finds no `/api/` or `/.netlify/functions` in `site/`, `docs/architecture.md` or `netlify.toml`.
* `site/py/*.py` imports only the standard library and `nltk`, with no spaCy import. They run only inside the Pyodide module worker.
* `pyodide-worker.mjs` calls `py.loadPackage(["nltk"])`, and NLTK data comes from `/nltk_data/*.zip`. There is no `nltk.download`.
* The browser entity matcher is labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model" (`site/js/labels.js:34`).
* spaCy runs only in `pipeline.build`.

### 8. [pass, no action] Scripts and data load only from self and `https://cdn.jsdelivr.net`

**Checks [MEASURED, 2026-12-04].**
* `site/index.html` loads only `/js/app.js` (module) and two same-origin stylesheets.
* Every `import`, dynamic `import()`, `new Worker` and `fetch` in `site/js` uses a relative or root-absolute same-origin path. The one exception is `pyodide-worker.mjs`: `INDEX_URL = https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` for `pyodide.mjs`, and `loadPackage` resolves against the same index URL.
* The other absolute URLs in `site/js` are hyperlinks, not loads: `doi.org`, the GitHub issues page and `eric.ed.gov`. The SVG namespace string is not a load either.
* No `localStorage`, `sessionStorage`, `indexedDB`, cookies, `sendBeacon` or WebSocket use was found.
* The enforced CSP (`script-src`/`connect-src 'self' https://cdn.jsdelivr.net`) matches this, so the CSP would block a stray third-party load.
* Note: `data.js` honours `?fixtures=1` by reading `/__fixtures__/data/`. That path is same-origin and returns 404 on Netlify. It is harmless, but it is a dev hook in production code. Interface may remove it at deploy time or keep it; this is informational.

### 9. [minor] Data budgets are met; headroom after the Phase 10 schema changes

* Total: 18,408,356 B (4,216,283 B gzip) against 25,000,000 B. The largest file is `records_index` at 1,299,771 of 1,500,000 B. There are 73 shards, the largest 244,470 of 500,000 B. There are 95 files, with none over Netlify's 10 MB per-file risk line [FROM DOC, `reports/build-report.md`; my rebuild gave the same total, 18,408,356 B].
* The Phase 10 schema changes (section 3 of my handoff) add the following [MEASURED by simulation on the built files]:
  * about 7.7 KB to `gap_matrix` (95,564 → 103,304 B; budget 500,000);
  * a few KB to `future_work` and `flow`.
* The worst case for `records_index` is that `unclear` is added to every record's `directions`. That is ≤ 10 B × 3,638 ≈ 36 KB, giving ≤ 1.34 MB against 1.5 MB. This is an estimate, not a measurement.

### 10. [minor] `docs/deploy.md` is out of date with the repository

Several statements are no longer true:
* §1 rows 4 and 5 and §9 say `pipeline/build.py` is "Missing" and that `site/index.html` does not exist. Both exist and are tracked.
* §3.2 lists only 3 tracked JS files; 21 are tracked.
* §8 says the missing-abstracts fail-loud check is "not yet implemented". It is implemented (finding 1).
* §3.5 says hash routing is UNVERIFIED until `index.html` exists.

**Fix (Netlify).**
* Refresh these rows.
* Confirm the routing with Interface.
* Under (c1), rewrite §2 and §5 for the validation-only command.

### 11. [minor, UNVERIFIED] Old Netlify deploys may keep serving removed excerpts

* Netlify keeps earlier deploys reachable for rollback. Whether their unique deploy URLs stay publicly reachable, and whether old deploys can be deleted, was **not verified**. No knowledge note covers it.
* This matters for the takedown promise (`docs/data-licensing.md` §2.7) under **every** option.
* **Fix (Netlify):** confirm this from the official docs and add the takedown step "delete or restrict old deploys" to the runbook if needed.

## 3. Limitations

* There was one memory run and a few timing runs, all on one 4-vCPU machine. No figure was measured on Netlify.
* The JS origin check is a static `grep` plus a code read. Runtime requests were not captured in a browser in this review; Quality's Playwright tests and Pyodide's CSP run cover that.
* The licensing statements are design positions taken from `docs/data-licensing.md` and the Ethics review, not legal advice.
* docs.github.com was not reachable from this session (DNS blocked), so the GitHub Actions limits relevant to option (d) are UNVERIFIED. Allowing that host would make them checkable.

## 4. Verified facts vs. recommendations

| Statement | Status | Source |
|---|---|---|
| The build fails non-zero without the abstracts file | MEASURED 2026-12-04 | `run()` on a scratch copy; `pipeline/build.py` lines 129–131 and 380–383 |
| Shard cue order differs between two builds of one snapshot | MEASURED 2026-12-04 (3 of 95 files) | scratch build compared with `site/data/` |
| Peak build memory 1,690 MiB (process tree, `n_process=2`) | MEASURED 2026-12-04, n = 1 | RSS sampler script (session scratchpad) |
| The model wheel redirects to release-assets.githubusercontent.com and is 12,806,118 B | VERIFIED 2026-12-04 | `curl -sIL` |
| `tests/deploy` | MEASURED 2026-12-04: 23 passed | `.venv/bin/python -m pytest -q tests/deploy` |
| Netlify build timeout, memory and CPU | UNVERIFIED | `knowledge/netlify-engineer/python-build-environment.md` |
| Netlify private repos on the Free plan; draft-deploy credit cost; reachability of old deploy URLs | UNVERIFIED | not checked |
| Option (c1) for the abstracts blocker | RECOMMENDATION; the lead decides | this report |
| `EDUINTEL_N_PROCESS` environment switch; full-key cue sort; staging module move | RECOMMENDATION | findings 2, 3, 6 |
