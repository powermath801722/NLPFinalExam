# Phase 10 whole-project audit (Meta)

**Auditor:** Meta (`meta-agent`) · **Date:** 2026-12-04 · **Status:** findings filed; adoption is Atlas's decision. Nothing here is marked resolved unless Meta re-checked it.

**Basis.** HEAD `26587d4` plus working-tree edits by other agents (Pipeline's language-check stage was in progress during this audit). Numbers about the built site are from `site/data/` built at `2026-12-04T07:36:49Z` (3,638 records). Atlas reported mid-audit that a rebuild is coming: the map will drop to about 3,590 records and a counted benchmark run 3 will follow. **Numeric checks below describe the 07:36 build and will need re-verification by Atlas after the rebuild.** The audit focuses on structure and claims.

**Consulted.**
* Knowledge notes (Verified 2026-12-03): `knowledge/meta-agent/README.md`, `project-rules-summary.md`, `audit-contradiction-detection.md`, `audit-claim-verification.md`, `audit-documentation-completeness.md`, `finding-severity-rubric.md`.
* Docs and ADRs: `CLAUDE.md`, `docs/README.md`, `docs/technical-recommendations.md`, ADR-0001 to ADR-0006 with amendments, and every Step 6 implementation doc.
* Reports: `reports/integration-log.md`, `lead-decisions.md`, `test-report.md`, `build-report.md`, `review-licensing-provenance.md`, `validity-audit.md` (Phase 10 section), `review-architecture-deploy.md`, `review-nltk-spacy.md`, `nlp-evaluation.md`, `annotation-agreement.md`.

No external sources were fetched. Every check below is against repository files or a local command.

## 1. Mechanical checks run by Meta

| Command | Result |
|---|---|
| `.venv/bin/python -m pytest -q -rsx` | **1 failed, 825 passed, 1 skipped** (51 s). Failure: `test_cumulative_restricted_text_per_record_stays_within_the_budget` ("353 restricted records have more than 100 distinct words shown"). Skip: `tests/unit/test_run_eval.py:279` "benchmark gold exists; scoring it here would read benchmark labels outside a release run" (a principled ADR-0004 guard, not a weakening). |
| `pytest -q tests/integration/test_licensing.py` | 1 failed, 5 passed |
| `node tests/browser/test_site_smoke.mjs --real` | 132/132 |
| `node tests/js/test_pattern_matcher.mjs` | 10 passed |
| `python scripts/team/validate_team.py` (before and after Meta's edits) | 65/65 both times. Side effect: it regenerates the word counts in `reports/team-validation-auto.md`. |
| `generate_docs.roster()` / `matrix()` compared in memory with `docs/expert-roster.md` / `docs/skill-matrix.md` | identical (no drift) |
| Envelope check over all 95 `site/data/**/*.json` | all have exactly `{schema, schema_version, provenance, data}`; `provenance` has `pipeline_version` and `snapshot_date`; no `built_at` or `durations` outside `build_info.json` |
| `tomllib` parse of the skill example against `netlify.toml` (after Meta's edit) | equal |

Not re-run by Meta: `test_charts.mjs` (543/543) and `test_pyodide_worker.mjs` (13/13); these figures are Atlas's frozen-tree results.

## 2. Findings

Severity follows `knowledge/meta-agent/finding-severity-rubric.md`.

### Blocking

**MA-001 [blocking] Non-English abstracts are in the map, against the English inclusion criterion.** Found by Scholar (`academic-research`) and Atlas (`orchestrator`); Meta agrees and adds an independent check.
* Evidence (Atlas): 48 non-English abstracts, because OpenAlex's `language` field was wrong.
* Meta's heuristic check: share of 26 common English function words per abstract, over the 3,638 published records in `records_index.json`. Under 2% of tokens: 69 records; under 12%: 76. This uses a different method from Atlas's (bilingual abstracts, for example, are counted differently), so it supports the existence of the problem but not the exact count.
* Why blocking: `flow.json` and `docs/methodology.md` say non-English records are excluded (5 excluded at acquisition), so the published scope statement is false, and the NLTK/spaCy English models were run on non-English text.
* Fix: Pipeline adds the build-time language stage (in progress). Method records it as a screening stage in `inclusion_criteria.json`/`flow.json`. Validation runs counted benchmark run 3 (2 benchmark records leave the map). Atlas re-verifies all counts.
* Status: open. Meta re-checks after the rebuild.

**MA-002 [blocking for delivery until the lead decides] The cumulative licensing test fails (lead decision 9).**
* Evidence: `tests/integration/test_licensing.py:144-183`; 353 records reproduced by Meta.
* CLAUDE.md §8 forbids weakening the test to get green. The decision rightly sits with the lead.
* Consistency defects in the decision text: `reports/lead-decisions.md` item 9 says "353 records exceed" in the prose but "352" at 8 words in the sensitivity table. `reports/integration-log.md:497-498` has the same mismatch. Fix: Pipeline states which script produced the table and reconciles the numbers.
* The test's counting rule was last changed in commit `2b83d89` (message: "Evidence validity audit (claim_cues v1.0.1)"), which is **not logged** in `integration-log.md`. Atlas's logged review covers only `11cd7bf`. Meta's judgement of `2b83d89`: **not a weakening** (see §3).

**MA-003 [blocking for deploy] A Netlify clone cannot build, because the abstracts file is git-ignored (lead decision 1).**
* Evidence: `reports/review-architecture-deploy.md` finding 1, `.gitignore:12`.
* This is known and correctly escalated; it is repeated here so the delivery gate is complete. Options (a), (b), (c1), (c2) and (d) are in that report.
* Option (c1) would change CLAUDE.md §2 and §11 and needs ADR-0007.

### Major

**MA-004 [major] Three of the four planned Phase 10 review pairs had only one side, and some routed reviews have no handoff.**
* The plan required these pairs (`orchestration-parallel-planning` step 10; `integration-log.md:348-354`). What the reports show:

| Pair | What exists | Missing |
|---|---|---|
| Lex ↔ Syntax | `review-nltk-spacy.md`, written by Lex only and covering both directions. Syntax fixed findings 12 and 17 (`integration-log.md:445-447`). | No Syntax review of the NLTK side. Syntax "will be resumed after the final rebuild" for `docs/nlp-spacy.md` items 2, 3 and 6, but no resume is logged. |
| Scholar + Evidence | `validity-audit.md` Phase 10, written by Evidence "with Scholar's view on the taxonomy". | No Scholar dispatch or handoff in the log, so Scholar's independent review cannot be verified. |
| Curator + Ethics | `review-licensing-provenance.md`, written by Ethics "with Curator's provenance perspective". | No Curator handoff. Ethics findings 5 (abstract-to-work check), 8 (`licences.json` stale) and the manifest `dirty_worktree` item are not done; `data/metadata/licences.json:115` still has `"issues_enabled": "UNVERIFIED"`. |
| Architect + Netlify | `review-architecture-deploy.md`, written by Architect. | No Netlify Phase 10 handoff. The routed items are not done: refresh `deploy.md` (MA-006), old deploys versus takedowns (finding 11), build-time measurement. |

* Other missing handoffs:
  * Method's Phase 10 review of the ERIC document-type exclusion and the **6 pending dedup review pairs** (`integration-log.md:82`; `data/metadata/dedup_log.json` `counts.review_pending: 6`).
  * Evidence's re-approval of the `legacy_id_map` design mapping (`integration-log.md:151`). The validity audit §D covers design groups only.
* `docs/README.md` (Reports table) credits these reports to the pairs ("Evidence and Scholar", "Ethics and Curator", "Architect and Netlify", "Lex and Syntax"). That overstates co-authorship.
* Fix: Atlas dispatches the missing partners or records in writing that the single-sided reviews are accepted. The docs index then names the actual author.

**MA-005 [major] The validity audit still reports 5 open blocking findings, which Meta's re-check suggests are fixed.**
* Evidence: `reports/validity-audit.md:146` "release gate in §5 is not met (5 blocking findings open, 1 resolved)".
* Meta re-checked P10-02 to P10-06 against code and data on the 07:36 build:
  * P10-02: `shared.js:137-139` has an `h3` with the direction name only, no count.
  * P10-03: all 411 conflict items carry `doi`/`source_url` and `citation`.
  * P10-04: `labels.js:26` and `index.html:33` have "seeded sample … not a census".
  * P10-05: `gaps.js:80,82` "Apparent gaps in this corpus: …".
  * P10-06: `taxonomy.json` directions include `unclear` "Direction unclear".
* Under the pre-registration only Evidence can close its own gate.
* Fix: Evidence re-checks and updates the status and a resolution table (P10-07 to P10-25 included). P10-12 is still open (see MA-012).

**MA-006 [major] `docs/deploy.md` contradicts the repository** (Architect finding 10, routed to Netlify, not done).
* `deploy.md:17` says `netlify.toml` and `.python-version` are "not yet committed"; both are tracked.
* `:18` says `pipeline/build.py` is "Missing"; it is tracked.
* `:19` says `site/index.html` "do[es] not exist yet".
* `:22` says local reproduction is "Not yet possible".
* `:83`, `:274` say hash routing is UNVERIFIED until `index.html` exists; `site/js/router.js:9` parses `location.hash`.
* `:178` says the fail-loud check is "not yet implemented"; Architect measured it working.
* `:248` says "`pipeline.build` does not exist yet".
* Meta did not edit this runbook, because the statuses drive the procedure. Owner: `netlify-engineer`.

**MA-007 [major] Some roster deliverables are missing.**
* `reports/research-analysis.md` does not exist. It is Method's "methods part" deliverable (`scripts/team/team_data.py:445`), and `docs/methodology.md:7,188` points to it as where PRISMA item 23 (discussion and limitations) is reported.
* The "NLTK section" and "spaCy section" of `reports/nlp-evaluation.md` (Lex and Syntax deliverables, `team_data.py:361,384`) are absent. The report has no such sections. Hedges, negation and entities are covered by Validation's text.
* `reports/ethics-review.md:3` promises "The Phase 10 review will update this file", but it is still the Phase 1 version. The Phase 10 content is in `review-licensing-provenance.md`.
* Fix: Atlas assigns `research-analysis.md` (Method and Scholar) for Phase 11. Either Lex and Syntax add their sections, or `team_data.py` is amended. Ethics adds a pointer.

**MA-008 [major → partly fixed by Meta] The Netlify skill example and knowledge note contradicted the real `netlify.toml`.**
* The example set `NLTK_DATA = "./nltk_data"` (no such directory is used; `pipeline/build.py:12` defaults to `<repo>/site/nltk_data`), a commented-out "UNVERIFIED" CSP, `Referrer-Policy: strict-origin-when-cross-origin`, and `worker-src 'self'` without `blob:`.
* The annotated note had `immutable` rules on `/data/v/*` and `/nltk_data/*` (contradicting ADR-0001), a `pip freeze` command prefix, `ignore` and context blocks.
* **Fixed by Meta:** see §5, edits 1–2.
* **Remaining (minor, owner Netlify):** `.claude/skills/netlify-deployment/SKILL.md:31` still says "`NLTK_DATA` = repo-local path; headers for `/data/*`, `/nltk_data/*`". `:43` still says the CSP is "[UNVERIFIED] exact minimal CSP, test before enabling". `knowledge/netlify-engineer/python-build-environment.md` "How this applies" recommends a `python --version && pip freeze` prefix that `netlify.toml` does not use; adopt it or drop it.

**MA-009 [major] Build memory: the knowledge note understated it, the review has a unit slip, and Netlify's capacity is unknown.**
* `knowledge/netlify-engineer/python-build-environment.md:66` said spaCy "needs well under 1 GB". The measured full-build peak is **1,690 MiB** (`review-architecture-deploy.md:123`, n = 1). **Note fixed by Meta (§5, edit 3).**
* `review-architecture-deploy.md:40,118,127` call this "1.69 GiB". 1,690 MiB ≈ 1.65 GiB, so one of the two is wrong. Fix: Architect corrects the summary.
* The peak at `EDUINTEL_N_PROCESS=1` is unmeasured (Pipeline). Netlify's build memory and timeout are UNVERIFIED (Netlify).

**MA-010 [major → fixed by Meta, re-checked] The visualization palette note described a palette that was not built.**
* `knowledge/visualization-expert/colour-and-colour-blind-safe-palettes.md` prescribed `site/js/palette.js` (does not exist), raw Okabe–Ito hexes and an entity-colour table.
* The built palette is the CSS custom properties in `site/css/charts.css:13-25`, documented in `docs/visualization-guide.md` §4.
* Meta recomputed the WCAG contrast of every series colour (5.19, 3.87, 3.42, 3.62, 3.73, 3.44, 4.54; all ≥ 3:1) and added a superseded banner (§5, edit 4). The owner (Visual) may rewrite the body.

**MA-011 [major → partly fixed by Meta] Docs still state that accuracy is unmeasured and that numbers are pending.**
* Fixed (§5, edits 5–12):
  * `docs/nlp-spacy.md:156,182` "No P/R/F1 on this corpus exists yet" / "Not yet measured";
  * `docs/evaluation-plan.md:121` "Any accuracy … Not yet measured";
  * `docs/research-taxonomy.md:52,902,909` (the 12-dimension staleness claim and "Per-category accuracy: Not yet evaluated");
  * `docs/architecture.md:364` "ADR-0006 (Proposed)";
  * `docs/knowledge-graph.md` §2 (pre-screening numbers presented without that context);
  * `docs/privacy.md:71` "the site does not yet exist";
  * `docs/technical-recommendations.md` §4.3 (4–6 MB) and §4.4 (`NLTK_DATA`).
* **Remaining (owners):**
  * `docs/nlp-spacy.md:82,107` ("not copied here because `site/data/` was being rebuilt"). Syntax, after the rebuild.
  * `docs/nlp-nltk.md` §3.2 says "This is what the site shows" but quotes the 06:53 build (30,864 sentences, 714,173 tokens), while the 07:36 build has 30,855 and 714,088 (`nltk_stats.json`, `build_info.json`). Lex, after the rebuild.
  * `docs/architecture.md` §6.2 gives pre-build synthetic sizing (77 shards, index 1,426,927 B) without the built values. Architect.

**MA-012 [major, needs written acceptance by Atlas] Causal-wording and direction counts are shown without an accuracy gate or record traceability** (validity audit P10-12, still open).
* `evaluation.json` has `causal_language` with status `not_yet_evaluated` and no finding-direction component.
* Evidence profiles still show `causal_wording_non_experimental` and `by_direction` counts.
* Profile counts do not open their records: Explorer has no direction filter (`integration-log.md:486-488`).
* Atlas recorded this "for the final report". Under the rubric, an open major item needs written acceptance with a reason, or a fix.
* Fix, either:
  * accept it in writing, and make sure every such count carries "Accuracy not yet evaluated" (the caption template exists in `evidence_profile.json` `captions.accuracy`); or
  * add a direction filter.

### Minor

**MA-013 [minor] CLAUDE.md and the roster lag the ADR set and the dev requirements file.**
* `CLAUDE.md` §6 lists "ADR-0001 to ADR-0005"; ADR-0006 is accepted and binding (`docs/adr/README.md`). `docs/expert-roster.md:766` (generated from `team_data.py`) says the same.
* `CLAUDE.md` §11 installs only `requirements.txt` and then runs `pytest -q`, but pytest is only in `requirements-dev.txt` (`pytest==9.2.0`). `README.md` correctly uses `requirements-dev.txt`.
* CLAUDE.md is lead-owned (lead decision 4). Fix: the lead edits CLAUDE.md §6 and §11; Atlas edits `team_data.py`.

**MA-014 [minor] Size and shard budgets in skills contradict ADR-0006.**
* `.claude/skills/static-json-data-contracts/SKILL.md:24` says "4–6 MB … 25 shards of 100 records"; `.claude/skills/software-architecture-design/SKILL.md:23` says "site data about 4–6 MB"; `knowledge/software-architect/static-data-architecture.md:41` says "~100 records per shard".
* ADR-0006 sets 25 MB total and 50 records per shard. The built total is 18,619,919 B (`build_info.totals`).
* ADRs win, but agents reading these skills get the wrong budget. Owners: Architect (skills and note).

**MA-015 [minor] The Analyze page understates the download.**
* `site/js/views/analyze.js:43` says "first use downloads about 7.5 MB".
* The measured value is 7,999,868 B = 7.63 MiB ≈ 8.0 MB (`docs/browser-analysis.md:55`).
* Fix (Interface): "about 8 MB".

**MA-016 [minor] House-structure gaps in implementation docs** (heading heuristic from `audit-documentation-completeness.md` §A, confirmed by reading):
* `docs/knowledge-graph.md` has no question heading, Sources section or verified-vs-recommendations table;
* `docs/browser-analysis.md` and `docs/deploy.md` lack some of the standard sections;
* `docs/privacy.md` has no verified-vs-recommendations table.
* Owners: Graph, Pyodide, Netlify, Ethics.

**MA-017 [minor] A smoke-test check lost its future regression coverage.**
* `tests/browser/test_site_smoke.mjs:374` replaced the `aria-label` query with `const labels = [];` (commit `1edbecf`) when the `aria-label` was removed from `.conflict__col`.
* This is not a weakening today, because there is no aria-label to check. But re-adding a counted aria-label would no longer fail.
* Fix (Quality): keep querying `aria-label`, treating null as empty.

**MA-018 [minor, suggestion] The per-record "Mean VADER sentence tone" is an abstract-level aggregate.**
* `site/js/views/record.js:101` shows it, labelled exploratory and "not a measure of whether anything works".
* It is not the saturated whole-abstract compound, and nothing feeds it into evidence views (validity audit §C). But `project-rules-summary.md` R4 names "abstract-level VADER scores" as a violation pattern.
* Fix: Lex and Evidence confirm in writing that this is acceptable, or show only sentence-level rows.

**MA-019 [minor] Acquisition provenance.**
* `data/metadata/manifest.json` has `script.dirty_worktree: true` and `environment.packages: {}`.
* `reports/dataset-report.md:156` states the dirty flag but not its consequence, and nothing about package versions.
* Fix (Curator): state the limitation, or re-acquire from a clean commit at the next snapshot.

## 3. CLAUDE.md compliance

### §8 test edits: Meta's judgement per change

| File / commit | Change | Judgement |
|---|---|---|
| `test_licensing.py` `004a9e4` | removed `open_texts` and `len(s) < 120` exemptions; set-valued shingles; sorted iteration; added the shared-run and cumulative tests; `_abstracts()` skips when the file is absent (before: returned `{}`, then the caller skipped) | **Stricter** |
| `test_licensing.py` `11cd7bf` | cumulative test counts a phrase repeated within one abstract once | **Not weakening.** It corrects overcounting in a test added in the same series (agrees with Atlas, `integration-log.md:407-414`). |
| `test_licensing.py` `2b83d89` (unlogged) | cumulative count = excerpt words + matched words of every *other distinct string* outside the excerpt | **Not weakening.** A run shown in several strings now counts once per string, where before it was a set of positions. Excerpt-internal text adds nothing, as before. Must be logged (MA-002). |
| `test_schemas.py` `d6298fb`, `32a8dc1`, `8a4df96` | new mutation cases and built-data checks | **Stricter** |
| `test_schemas.py` `35d9674` | `label_confidence` sum is 0 for the `unclassified` profile; cross tables asserted complete only when `cross_tables_shown`, otherwise asserted empty; new sum checks; conflict `sides` may list zero-count directions | **Not weakening.** It matches `evidence_profile_spec.json:121,142` (cross tables only when n ≥ 20). The sum checks are new constraints. |
| `test_claims.py` `345753b` | removed 3 strict xfails after claim_cues v1.0.1 | **Stricter** (the cases now must pass) |
| `test_site_smoke.mjs` `d6298fb` | fixture literals replaced by values read from the data; several assertions made exact (filter counts, author-search card count, flagged cells) | **Not weakening.** One caveat: with 0 flagged gap cells in the real data, the `--real` gap checks are close to vacuous, while fixture mode keeps the coverage. |
| `test_site_smoke.mjs` `44180cd` | "no comparison wording" regex replaced by an exact-format assertion on each side line | **Not weakening** (stricter format) |
| `test_site_smoke.mjs` `1edbecf` | aria-label query removed | minor coverage loss (MA-017) |
| `test_pyodide_worker.mjs` `44180cd` | `patternsMissing` forces a 404 | **Stricter.** The test now checks what it claims to. |

No `skip`, `xfail` or disabled test was introduced to get green. The one pytest skip is the ADR-0004 guard.

### §7 data, licensing and privacy (re-checked on the 07:36 build)

* `abstract_display` appears only in the 73 shards. 2,490 restricted (excerpt) and 1,148 open records; 0 without attribution.
* No download, Blob or CSV export path in `site/js`. `resources.js:24` states there is no bulk download.
* Retracted works: 6 in `retracted.json`, `build_info.counts.n_retracted_excluded` = 6, and none of the 6 ids is in `records_index`.
* Authors: `author_index.json` has 9,088 entries with keys `{display, key, record_ids}` only, in alphabetical order (checked). No count field.
* `institutions.json` `ordering: "alphabetical"`. `spacy_stats.person` holds counts only.
* No leaderboard found.

### §9 language

* A regex scan of `site/js`, `site/index.html`, and non-text fields of `site/data/*.json`, `README.md`, `docs/` and `reports/` found no "research shows", "studies prove" or "AI improves" in EDUINTEL's own voice. The hits are in quotations of forbidden phrasing, or in paper titles inside citations.
* "AI-assisted reference labels, not human gold" appears in `evaluation.json` `label_provenance` (rendered by `methodology.js`), `nlp-evaluation.md`, `annotation-agreement.md`, `evaluation-plan.md` and `README.md`.

### §6 determinism, schemas and envelope

* Envelope and volatility: see §1.
* The double-build byte-identity check is from Pipeline and Quality (`build-report.md` Phase 10; `test-report.md` §6); Meta did not re-run it.
* 25 schemas in `schemas/`.

### Architecture (CLAUDE.md §2, §10)

Checked: no positive claim of request-time Python or spaCy-in-Pyodide in CLAUDE.md, README, docs, `.claude`, knowledge, `site/` or reports. The grep hits are all negations or rules.
* `site/py` is stdlib + nltk only.
* `analyze.js:100` says "This is not the spaCy model".
* There is no `nltk.download` in the browser.
* Versions agree across `requirements.txt`, `build_info.versions` (nltk 3.9.4, spaCy 3.8.18, en_core_web_sm 3.8.0, Pyodide 314.0.8 with nltk 3.9.4) and the local venv. The "nltk 3.9.2" mentions in skills and `evidence-framework.md` are dated environment labels on historical measurements, not contradictions.
* 12 vs 18 categories: resolved. `taxonomy.json` has 18; the remaining "12" mentions are labelled history (and Meta corrected one stale claim, edit 6).

## 4. Spot-checked claims (n = 22)

Method: each claim compared with the built file or a report, 2026-12-04 (07:36 build).

| # | Claim (location) | Checked against | Verdict |
|---|---|---|---|
| 1 | 3,638 records (README, build-report) | `build_info.counts.n_records`; `records_index` rows | Confirmed (will change, MA-001) |
| 2 | 30,855 sentences; 52,477 entity mentions (README) | `build_info.counts` | Confirmed |
| 3 | 95 files, 18.6 MB, 4.2 MB gzip (README) | `build_info.totals`: 94 files + itself; 18,619,919 B; 4,243,498 B | Confirmed |
| 4 | 15 design labels + unclassified (README) | `taxonomy.json` `design_labels` | Confirmed |
| 5 | Flow 4,000 → 25 + 6 → 3,969 → 167 → 3,802 → 164 → 3,638 | `flow.json` | Confirmed |
| 6 | 6 retracted excluded and listed | `retracted.json`, `records_index` | Confirmed |
| 7 | Entities exact F1 0.5911 (P 0.7157, R 0.5035) | `evaluation.json` | Confirmed |
| 8 | Design accuracy 0.575, macro-F1 0.4326 | same | Confirmed |
| 9 | Taxonomy micro-F1 0.5603, macro 0.4895 | same | Confirmed |
| 10 | Roles run 2 accuracy 0.4517 | same | Confirmed |
| 11 | Hedges F1 0.6118; negation F1 0.6471 | same | Confirmed |
| 12 | Role kappa 0.924; design kappa 0.833; pass A 1,397 spans | `evaluation.json` `agreement` | Confirmed |
| 13 | 818 patterns (789 phrase + 29 token) | `entity_patterns.json`; `.jsonl` line count | Confirmed |
| 14 | 25 schemas | `ls schemas` | Confirmed |
| 15 | 26 conflict groups; 0 flagged gap cells; 4 reliable rows | `conflicts.json`; `gap_matrix.summary` | Confirmed |
| 16 | Topic model k = 6 | `topics.json` | Confirmed |
| 17 | Graph 106 nodes / 1,149 edges / 502,273 B (`docs/knowledge-graph.md`) | `graph.json`: 104 / 1,119 / 488,433 B, `n_docs` 3,638 | Stale (pre-screening run); context note added (MA-011) |
| 18 | 1,149 open / 2,489 restricted (Ethics review; `review-architecture-deploy.md` finding 1) | shards: 1,148 / 2,490 | Superseded by the open-twin rule (explained in `build-report.md`); dated, acceptable |
| 19 | 30,864 sentences, 714,173 tokens "what the site shows" (`nlp-nltk.md` §3.2) | 30,855 / 714,088 | Stale (MA-011) |
| 20 | Peak build memory "1.69 GiB" vs "1,690 MiB" (`review-architecture-deploy.md`) | arithmetic | Inconsistent (MA-009) |
| 21 | 353 vs 352 records over budget (`lead-decisions.md` item 9) | Meta's test run: 353 | Inconsistent (MA-002) |
| 22 | Pyodide cold transfer 7.63 MiB = 7,999,868 B (`browser-analysis.md`) | arithmetic | Confirmed; the UI says "7.5 MB" (MA-015) |

## 5. Edits made by Meta

Each edit is a clearly stale, purely factual item, corrected to a value verified in the repository. Each is marked in the file.

1. `.claude/skills/netlify-deployment/netlify.toml.example`: replaced with a copy of the repo-root `netlify.toml`. `tomllib` shows the two parse to equal objects. Header comments point to the authoritative file, `pipeline/build.py` (NLTK_DATA default) and `EDUINTEL_N_PROCESS`.
2. `knowledge/netlify-engineer/annotated-netlify-toml.md`: added a superseded banner listing every difference from the committed `netlify.toml`.
3. `knowledge/netlify-engineer/python-build-environment.md:66`: memory line now cites 1,690 MiB (`review-architecture-deploy.md:123`) and the unit slip.
4. `knowledge/visualization-expert/colour-and-colour-blind-safe-palettes.md`: added a superseded banner with the built palette (`site/css/charts.css:13-25`, `docs/visualization-guide.md` §4) and recomputed contrasts.
5. `docs/nlp-spacy.md:156,182`: per-label P/R/F1 now exist (pointer to `evaluation.json`; no numbers copied, because run 3 is coming).
6. `docs/research-taxonomy.md` §2.2 (line 52) and §7 rows "Earlier project docs…" and "Per-category accuracy".
7. `docs/evaluation-plan.md:121`: accuracy measured for 6 components, 2 not yet evaluated.
8. `docs/architecture.md:364`: ADR-0006 Accepted, not Proposed.
9. `docs/knowledge-graph.md` §2: note that the table is a pre-screening development run; read `graph.json`.
10. `docs/privacy.md:71`: the site exists; canary and CSP results cited (Chromium only).
11. `docs/technical-recommendations.md` §4.3: the 4–6 MB estimate versus the ADR-0006 25 MB budget.
12. `docs/technical-recommendations.md` §4.4: no `NLTK_DATA` in `netlify.toml`; build default `site/nltk_data`.

No code, test, schema, `site/`, `README.md` or `docs/README.md` file was edited. `reports/team-validation-auto.md` was regenerated by `validate_team.py`: word counts only, which reflect edits 1–4.

## 6. Risk register for the project lead

| # | Risk | Likelihood / impact | Current state | Owner / decision |
|---|---|---|---|---|
| R1 | Corpus scope statement false until non-English records are removed (MA-001) | High / High | Rebuild in progress | Pipeline, Method, Validation; Atlas re-verifies |
| R2 | Netlify cannot build without the abstracts file (MA-003) | Certain / Blocks deploy | Lead decision 1 | Lead |
| R3 | Licensing test red at delivery (MA-002) | Certain / Medium | Lead decision 9 | Lead |
| R4 | Abstract text in the public dev branch history | Exists / Medium (licensing) | Lead decision 7 | Lead |
| R5 | No LICENSE for code or derived data | Certain / Medium | Lead decision 2 | Lead |
| R6 | All accuracy rests on AI-assisted labels, human spot-check n = 0, adjudicator chose pass A 75% of the time | Certain / Medium (credibility) | Disclosed everywhere checked | Lead decisions 6 and 8 |
| R7 | Low classifier accuracy (entity recall ≈ 0.50, roles ≈ 0.45) propagates into every aggregate; causal-language flags unevaluated (MA-012) | Certain / Medium | Disclosed; P10-12 open | Atlas acceptance or fix |
| R8 | Netlify build memory (1,690 MiB peak) and timeout unknown | Medium / Deploy failure | UNVERIFIED | Netlify, on the first Deploy Preview |
| R9 | Old Netlify deploys keep serving content removed by takedown | Unknown / Medium | UNVERIFIED (`review-architecture-deploy.md` finding 11) | Netlify |
| R10 | Firefox/WebKit, screen reader and real mobile networks untested | Medium / Medium | UNVERIFIED (`test-report.md` §3–4) | Quality |
| R11 | Stale docs mislead graders (MA-006, MA-011) | High / Medium | Partly fixed by Meta | Netlify, Syntax, Lex, Architect |
| R12 | Phase 10 reviews mostly single-sided; Method dedup review and Curator items not done (MA-004) | Certain / Medium | Open | Atlas |
| R13 | Benchmark reuse: claim_cues v1.0.1 was changed after run 1, then runs 2 and 3 are counted. The changes came from spec test cases (validity audit §E), not benchmark items, and are disclosed. | Low / Medium | Disclosed in `nlp-evaluation.md` | Validation keeps `used_for_tuning: false` honest |
| R14 | Third-party runtime dependency on jsDelivr for Pyodide (availability and privacy policy URL UNVERIFIED) | Low / Medium | CSP restricts to that origin | Ethics |

## 7. Score summary

| Area | Blocking | Major | Minor |
|---|---|---|---|
| Methodology and claims | 1 (MA-001) | 2 (MA-005, MA-012) | 1 (MA-018) |
| Architecture and build | 1 (MA-003) | 2 (MA-008, MA-009) | 2 (MA-014, MA-015) |
| Data and licensing | 1 (MA-002) | 0 | 1 (MA-019) |
| Tests and QA | 0 | 0 | 1 (MA-017) |
| Documentation | 0 | 4 (MA-006, MA-007, MA-010, MA-011) | 2 (MA-013, MA-016) |
| Team and process | 0 | 1 (MA-004) | 0 |

**Delivery readiness: not met.** There are 3 blocking findings open: MA-001 is being fixed; MA-002 and MA-003 await the lead. MA-008, MA-010 and MA-011 were partly or fully fixed by Meta (re-checked). All other major findings need fixes or Atlas's written acceptance.
