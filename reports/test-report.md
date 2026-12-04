# EDUINTEL Phase 9 test report (Quality)

Date: 2026-12-04. Environment: Linux, Python .venv (nltk 3.9.4), Node 22.23.5, Playwright (Node) with Chromium only (`/opt/pw-browsers`).
Consulted: knowledge/qa-engineer/README.md, testing-pyodide-web-worker.md, accessibility-testing.md; docs/netlify-architecture.md, docs/evaluation-and-benchmarks.md; ADRs.
The working tree was changing under me (other agents committed and edited `pipeline/`, `nlp/`, `site/js`, `schemas/`), so results are tied to the moment each was run. Where it matters this is noted.

## 1. Full pytest
- `.venv/bin/python -m pytest -q` (first run, site/data = 3,638-record build): **1 failed, 758 passed, 1 skipped, 3 xfailed** in 41.3 s.
  - Failed: `tests/integration/test_licensing.py::test_no_25_word_run_of_a_restricted_abstract_outside_its_excerpt`. Offenders: `records/shard-014.json: W7160504289`, `records/shard-016.json: W3118630601`, `records_index.json: W4408028254`. Pending project-lead decision; not edited.
- `pytest -q tests/schema`: 284 passed, 3 skipped (one reason: "flow has no screening stages").
- Later reruns on a moving tree (after others' commits and during their rebuilds), NOT comparable: 6 failed / 774 passed / 2 skipped (two were `XPASS(strict)` in `tests/unit/test_claims.py` TC14, TC26, from concurrent claims-rule changes), then 707 passed / 19 skipped / 0 failed while `site/data` was absent (data tests skipped). Treat as instability from concurrent edits, not as a result. A final green run on a frozen tree is required before sign-off.

## 2. Pyodide worker and privacy
- `node tests/browser/test_pyodide_worker.mjs --no-report` (real jsDelivr, Pyodide 314.0.8): **12/13 checks passed, 1 failed**. Passed: cold-desktop (ready 5195 ms, 7.63 MiB), warm repeat (4249 ms, 0.25 MiB), limits/errors, local-file helper, privacy canary (18 requests, 0 carry canary), restart-on-timeout, parity native-vs-worker (3 abstracts, 0 differing fields), mobile, CSP variants.
- Failed: `entities-degrade-when-patterns-missing` (test line 335: `entities.available` was true, expected false). Cause (read from code, not separately executed): the harness server only fakes the patterns file when `patternsEnvelope` is set; when null it falls through to `site/`, which now contains the real `site/data/entity_patterns.json` (61,249 B), so patterns are never "missing". This is a test-harness defect that appeared once the real build existed, not a product bug. Fix belongs to the test owner: return 404 for `/data/entity_patterns.json` when simulating absence. Not edited here (not weakened).
- Privacy canary on the real Analyze page (scratch script, Playwright `page.route` on all requests; allowed hosts: the local origin and cdn.jsdelivr.net; canary `ZQXCANARY...`, checked raw, URL-encoded, base64 and lowercase in URL + headers + body): 29 requests, hosts `127.0.0.1` and `cdn.jsdelivr.net`, methods GET only, **0 leaks, 0 disallowed hosts**. Result panel text contains "Computed in your browser" (badge and sentence). Limitation: one run, Chromium only.

## 3. Accessibility (axe-core)
- `npm install --no-save axe-core` succeeded (registry reachable). `@axe-core/playwright` was not used; axe.min.js was injected into pages instead (same engine).
- Scope: 18 section routes + `/privacy` + record `/record/ERIC:ED565460`, at 1280 and 360 px = 40 page runs, tags wcag2a/2aa/21a/21aa/22aa + best-practice. All 40 rendered.
- Violations (rule instances by page-run): **serious 40**, **moderate 8**, critical 0, minor 0.
  - serious `label-content-name-mismatch` (WCAG 2.5.3) on `.brand` on every page and width (40/40): visible text is not part of the accessible name. Frontend fix.
  - moderate `heading-order` on `/critical-thinking` and `/integrity` (both widths): `h4` inside `.conflict__col` after a lower level (best-practice).
  - moderate `landmark-unique` on `/integrity` and `/methodology` (both widths): `.conflict__col` regions without unique names (best-practice).
- Not covered: colour-contrast of states (hover/focus), keyboard/screen-reader pass, open `<details>` content, analyze results state. Automated axe finds only part of WCAG issues; manual review UNVERIFIED.

## 4. Cross-browser
- `/opt/pw-browsers` contains chromium, chromium_headless_shell, ffmpeg only. Firefox and WebKit are absent; `playwright install` not run per instruction. **Firefox and WebKit: UNVERIFIED.**

## 5. Data checks (on the 3,638-record build)
- Schema validation: `tests/schema` (284 passed) validates every `site/data` file against `schemas/` (25 schema files); the build also validates at export (`export_write_validate` stage passed in 3 builds).
- Size: largest file `records_index.json` 1,299,771 B; no file in `site/` over 10 MB (`find site -size +10M` empty). `site/data` totals 18 MB (95 files, build log: 18,418,304 B, 4.2 MB gzip). Note this is above the 4-6 MB processed-data guideline in the data-contracts skill, though mostly sharded.
- Abstract export: `abstract_display` appears only in `site/data/records/shard-*.json` (40 of the files listed by `grep -rl`, sample taken; no other file matched). Sharded and per-record, no bulk file. (The restricted-excerpt failure in section 1 concerns text outside the permitted excerpt.)
- Secrets: regex grep (AWS, sk-, ghp_, xox, AIza, private key blocks, key/secret/token/password assignments) over repo excluding .venv, node_modules, .git: **no matches**; no `.env` file.
- Author leaderboard: `author_index.json` has 9,108 entries with only `display`, `key`, `record_ids`; sorted alphabetically by key (checked); no count field. Maximum list length 9 (8,790 authors have 1 record). Institutions are explicitly ordered alphabetically. No ranking found.

## 6. Determinism
- Controlled test: copied the working tree (HEAD 4547f09 plus uncommitted edits) to a scratch directory, ran `python -m pipeline.build` twice, diffed `site/data` excluding `build_info.json`: **byte-identical** (diff exit 0; 95 files, 18,441,583 B both runs).
- Uncontrolled rebuilds in the live tree differed (84, then 25 files) but source code changed between runs (new commits and WIP in pipeline/schemas). That is not evidence of nondeterminism; the isolated test is the valid one.

## 7. Bugs found
| # | Severity | Where | Finding |
|---|---|---|---|
| 1 | blocking (pending lead decision) | tests/integration/test_licensing.py:122; shards 014, 016, records_index (W7160504289, W3118630601, W4408028254) | 25-word run of a restricted abstract appears outside its permitted excerpt. |
| 2 | major | `.brand` element in site/js (app.js header), all pages | axe serious 2.5.3 label-content-name-mismatch. |
| 3 | major (test) | tests/browser/test_pyodide_worker.mjs:329-335 and server lines 75-78 | Missing-patterns simulation broken by real `entity_patterns.json`; check fails. |
| 4 | minor | site/js/views/category.js / .conflict__col (pages /critical-thinking, /integrity, /methodology) | heading-order and landmark-unique best-practice violations. |
| 5 | minor | site/data/author_index.json | 7 of 9,108 display names are not names: an address (", 11 Abdulla Kodiriy St., ..."), `Hong Yu<sup>1</sup></p> <p>Tingyu Yan<sup>1</sup>` (HTML residue), affiliation strings. Source metadata artefacts; the HTML residue must always be rendered as text, never innerHTML. Pipeline cleaning suggested. |
| 6 | minor | process | Test results unstable because tree is edited concurrently; need a frozen-tree run. |

## UNVERIFIED
Firefox/WebKit behaviour; screen reader and keyboard-only pass; axe states beyond load; Deploy Preview and response headers (not tested, no deploy); final green pytest on a frozen tree; behaviour of the privacy canary on slow links/mobile.
