# EDUINTEL ethics review: Phase 1 (risk register)

**Author:** Ethics (`research-ethics`) · **Date:** 2026-12-04 · **Version:** Phase 1. The Phase 10 review will update this file against the built site.
**Scope:** licensing, privacy, misrepresentation, bias. Not legal advice. Policy detail is in [`docs/data-licensing.md`](../docs/data-licensing.md) and [`docs/privacy.md`](../docs/privacy.md); machine-readable notes in `data/metadata/licences.json`.

## 1. Phase 1 position

| Item | Status |
|---|---|
| Abstract policy (rights-tiered, segregated storage, 100-word display budget for restricted records) | Proposed; **needs project lead confirmation** including the residual risk of full abstracts in a public repo |
| Licence for code and derived data (MIT / CC BY 4.0) | Recommended; **project lead's choice**, not yet made |
| Takedown contact (GitHub issues) | Proposed; whether Issues are enabled is `[UNVERIFIED]` |
| OpenAlex terms re-fetch on 2026-12-04 | **Blocked** (hosts not resolvable in this session); relies on 2026-12-03 verification |
| ERIC copyright and FAQ pages | Fetched and read 2026-12-04 |
| Nothing is built yet | No control below is verified as working in running software |

## 2. Risk register

Likelihood and impact are Ethics' qualitative judgement (L/M/H), not measurements. "Phase 10 check" is the check Ethics will run before launch.

### 2.1 Licensing and attribution

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| L1 | Public repo and site redistribute third-party abstracts in bulk (publisher or author copyright; CC0 does not clear it) | M / H | Rights-tiered decision; abstracts segregated in `data/raw/abstracts-*.json` with a notice; restricted abstracts reach `site/` only as excerpts within 100 words per record; no downloads with abstracts; takedown process | Unit test walks `site/` and fails on any restricted abstract field or 25-word run; `grep` of `site/` for `abstract_text`; lead's sign-off recorded |
| L2 | Wrong or missing work-level licence puts a restricted abstract in the open tier | M / M | Tier is `open` only for CC0, CC BY, public domain; unknown means restricted; Curator lists observed licence strings | Spot-check 20 open-tier records against publisher pages (sample size is our choice); report mismatches |
| L3 | Git history keeps removed abstracts after a takedown | H / M | Segregated file makes removal and a history rewrite one operation; `takedowns.json` blocks re-adding; lead decides on a rewrite | Dry run: add a fixture id to `takedowns.json`, build, confirm it is absent from `site/` and the build fails if forced in |
| L4 | Missing or inconsistent attribution on a record card | M / M | Exact template in `docs/data-licensing.md` §2.5; strings from `licences.json` | Browser test: every record card contains a source link, `©` notice and retrieval date; footer and Resources page carry the attribution strings |
| L5 | Project code and derived data have no licence, so reuse terms are unclear | H / L | Lead chooses; recommend MIT and CC BY 4.0, third-party text excluded | `LICENSE`, `LICENSE-DATA` and README section exist, or the lead's decision is recorded |
| L6 | ERIC terms misread: no formal metadata licence was found, and abstracts are mostly publisher or author text | M / M | Treat ERIC abstracts as restricted; acknowledge ERIC; no claim of an ERIC licence | Re-read ERIC copyright and FAQ pages; confirm no site text says "ERIC licence" |
| L7 | Platform notice (GitHub or Netlify) affects the whole project | L / H | Fast hide-first takedown; minimal restricted text on the site | Confirm the takedown contact works and the `takedown` label exists |
| L8 | Terms or licences change after 2026-12-04 | M / M | Dated verification in `licences.json`; re-verify before launch | Re-fetch OpenAlex pages once reachable; update dates |

### 2.2 Privacy

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| P1 | Pasted text leaves the browser (a `fetch`, a logging or analytics script, an error report) | L / H | Browser-only design; no server endpoint; no analytics on the site; CSP `connect-src`; no persistence by default | Playwright canary test; code review for `fetch`, XHR, `sendBeacon`, WebSocket, forms; storage empty after run |
| P2 | CSP is too loose or breaks Pyodide, so the team weakens it | M / M | Report-Only first; test with Pyodide 314.0.8; keep jsDelivr only until self-hosted | Zero violations on `/analyze`; header visible in a headless run; no `connect-src *` |
| P3 | Third-party script or font creeps into a shared template | M / H | No third-party assets except pinned Pyodide on the analyser | `grep` of `site/**/*.html` and CSS for external URLs; review `netlify.toml` |
| P4 | Author names become a profile, ranking or per-author count | M / H | ADR-0005: author names only in citations; author search returns records only; downloads exclude author names; no per-author fields | Schema and unit test: no author aggregate fields in `site/data/`; UI review for any author link, count or sort |
| P5 | NER-extracted person names indexed, or participants re-identified | L / M | No person index; abstracts processed only for the defined entity types | Entity JSON has no `PERSON`-label lists; review |
| P6 | ORCID and author ids committed without need | M / L | Curator drops them from the snapshot | Grep snapshot for `orcid` |
| P7 | Hosts (Netlify, jsDelivr) see IP addresses | H / L | Disclosed in the notice; self-hosting Pyodide is an option | Privacy page wording checked against the hosts' current policies (not yet fetched) |
| P8 | Secrets in the repo or `site/` | L / H | Keys only from the environment; manifest records `api_key_used` only | Secrets scan; `grep -ri "api_key=" data/ site/` returns nothing |

### 2.3 Misrepresentation

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| M1 | VADER tone read as "this works" | H / H | Label "evaluative tone (exploratory)"; no good/bad colour; VADER built for social media (Hutto & Gilbert 2014) | Scan UI copy and chart colours; no sentiment-to-effectiveness wording |
| M2 | Counts read as evidence ("research shows") | H / H | Wording rule "N records in this corpus mention X"; global banner R1; evidence profile | Grep `site/` copy for "shows", "proves", "improves", "works"; banner on every page |
| M3 | Empty gap-matrix cell read as a proven gap | H / H | Label "potential gap in this corpus, requires human verification"; coverage caveats; seeded sample stated | Check caption on every matrix view |
| M4 | Co-occurrence or a dependency relation read as causation | M / H | Caption "mentioned together, not that one affects the other"; click-through to source sentences | Caption present on graph and table views |
| M5 | PRISMA-style diagram read as a systematic review | M / M | Statement "not a PRISMA-compliant systematic review" beside the diagram | Statement present |
| M6 | Citation counts read as validity; retracted work cited | M / M | Counts "as of snapshot"; retracted works excluded and counted in a panel | Retracted panel and count agree with the manifest |
| M7 | Label errors shown as fact; flags read as accusations against authors | H / M | Cue spans, rule id, confidence; "AI-assisted reference labels, not human gold"; per-label accuracy from `site/data/evaluation.json` or "not yet evaluated"; flags worded about text features; "Report a misclassification" link | Each label has cues and a report link; evaluation numbers trace to `evaluation.json` |
| M8 | Excerpts mislead (a fragment judged as the paper) | M / M | "Not the full text" label; design and hedge badges next to the excerpt; link to source | Review of record card |
| M9 | Seeded sample presented as the whole field | M / M | State "seeded sample of indexed literature, not a census" (ADR-0003); report real counts | Sampling statement on Methods and About pages; counts from the manifest |

### 2.4 Bias in coverage

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| B1 | English-only inclusion; conclusions about "the field" are about the English-language indexed field | H / M | Limitation statement on About and Methods | Statement present |
| B2 | OpenAlex and ERIC coverage skew (Global North, publisher abstract deposit; ERIC is a U.S. service) | H / M | "As reported in affiliations"; per-source and per-year coverage report shown | `coverage_report.json` rendered; caveats beside geography views |
| B3 | Open-tier abstracts (and so full-text display) skew to open-access, better-resourced venues | H / L | Disclose that display tier is by licence, not quality; tier is never used as a quality signal | Tier not used in any ranking or colour |
| B4 | Lexicon and NER bias (Anglophone academic hedging lexicons; VADER; uneven country and institution recognition) | M / M | Never read tone or hedging differences as differences in rigour; curated global country patterns; report per-class evaluation | Limitation statement; country pattern coverage check by Syntax |
| B5 | Topic framing bias (equity, privacy and bias vocabularies under-retrieved) | M / M | Per-dimension retrieval counts and known-item recall | Counts reported in the dataset report |
| B6 | Publication and sampling bias (positive results over-represented; floor-free sample, partial 2026) | H / M | State it; mark 2026 as partial | Methods page wording |

## 3. Blocking items before any public launch

1. Project lead confirms or rejects the abstract policy in `docs/data-licensing.md` §2.4, including the repository residual risk.
2. Project lead chooses the code and data licences and the takedown contact.
3. CSP verified in a headless browser; canary test passing.
4. Re-verify OpenAlex terms when `help.openalex.org` is reachable.

## 4. Verification record for this phase

| Check | Result |
|---|---|
| ERIC copyright page (`https://eric.ed.gov/?copyright`) | Fetched 2026-12-04 |
| ERIC FAQ (`https://eric.ed.gov/?faq`) | Fetched 2026-12-04; "Changing or Removing Records" body not shown |
| OpenAlex licences and Works attributes pages | Fetch failed 2026-12-04 (host not resolvable); web search excerpts corroborate; project docs verified 2026-12-03 |
| 17 U.S.C. § 107 | Fetch failed 2026-12-04; `[UNVERIFIED today]` |
| `data/metadata/licences.json` parses | Run: see handoff report |

## 5. Sources

- `docs/data-licensing.md`, `docs/privacy.md` (this phase).
- `docs/ethics-and-responsible-research.md` §2.1 to §2.9; `docs/academic-datasets.md` §2.2, §2.3, §4.6; ADR-0001, ADR-0003, ADR-0005.
- `knowledge/research-ethics/` (copyright, takedown, GDPR, browser CSP, misrepresentation, bias notes), verified 2026-12-03.
- [ERIC Copyright Policy](https://eric.ed.gov/?copyright), [ERIC FAQ](https://eric.ed.gov/?faq). Verified: 2026-12-04

---

## Phase 10 status (2026-12-04)

**Author:** Ethics (`research-ethics`) · **Target:** `site/data/` built 2026-12-04T07:56:48Z (`build_info.json`), snapshot `2026-12-04-v1`, **3,555 records** after the build-time English check (2,862 OpenAlex, 693 ERIC; 2,421 restricted, 1,134 open). Not legal advice. No abstract text is quoted; record ids are used instead. The section supersedes the "Phase 10 check" column of section 2 above and the open items of `reports/review-licensing-provenance.md` (the "licensing review").

Consulted: `knowledge/research-ethics/README.md` and the copyright, takedown, privacy-by-design and bias notes (Verified 2026-12-03); `docs/data-licensing.md` §2.4-2.7, `docs/privacy.md` §2; CLAUDE.md §7; ADR-0005; `reports/review-licensing-provenance.md`; `reports/lead-decisions.md` (decisions 1-3, 7, 9). Knowledge gap: no note covers excerpt-overlap measurement; the method below is mine and is stated so it can be repeated.

### 1. Method and limits of this check

* Scripts: `/tmp/claude-0/s/026955201255/scratchpad/p10.py` and `budget2.py` (run with `python -I`; they read `site/data/**` and the git-ignored `data/raw/abstracts-*.json`). Word runs use lower-cased, whitespace-normalised words, as `tests/integration/test_licensing.py` does.
* `pytest tests/integration/test_licensing.py -q` was run with `PYTHONHASHSEED` 0 to 5. `pytest tests/unit/test_language_check.py tests/deploy tests/schema -q` gave 326 passed. This session has no `nltk` or `spacy`, so `tests/unit/test_export_rules.py`, `tests/integration/test_build_small.py` and the NLP unit tests **could not be run here** (collection error: `No module named 'nltk'`). I report them as not run, not as passed.
* I did not run the Playwright or Node browser tests, did not rebuild the site, and did not re-fetch OpenAlex, ERIC, Netlify or jsDelivr pages. Statuses that rest on those are marked.

### 2. What changed since the licensing review, and what I measured

| Change | Measurement (n = 3,555 records; 2,421 restricted) | Status |
|---|---|---|
| Excerpts avoid 25-word runs shared across restricted abstracts | 25-word runs held by 2 or more restricted abstracts: 195 distinct runs, involving 10 restricted records. Strings under `site/data` containing such a run: 0 (set-valued scan, my own script). Strings containing a restricted 25-word run outside that record's excerpt: 0 | **Met** |
| One open record sharing a run now shown restricted | Snapshot `license` vs shown tier: exactly 1 record with `cc-by` is shown as `restricted`; open-tier records (all 1,134 `cc-by`) sharing a 25-word run with any restricted abstract: 0 (the earlier cases 1 and 2 are gone) | **Met**. Consistent with "when unsure, restricted". I did not check why that record was downgraded beyond the shared-run measure. |
| Excerpt includes the opening when the abstract opens with its title | Not measured separately; titles are in `records_index.json` and the 25-word test passes across all files, including titles | **Met for the 25-word rule** (case 3 in the licensing review no longer fails) |
| `takedowns.json` exists and the build applies it | File present, `entries: []`; `build_info.json` has `takedown_filter` with n = 0; `flow.json` has stage `build_takedowns` and `takedown_requested: 0`; code in `pipeline/build.py` `load_takedown_ids` | **Met in design.** Tests exist (`test_takedown_removes_the_record_everywhere_and_is_counted`, `test_takedown_file_validation`) but **I could not run them** (no nltk/spacy here). Licensing review finding 10 can close once QA confirms they pass. |
| Author names cleaned | 9,417 author strings in shards and 8,891 `author_index.json` entries: 0 with `<`, `&`, `@`, 3 or more digits, or words such as university, department, street, institute (crude regex, my own). The 5 suspect entries from the licensing review are gone. Index entries still have only `display`, `key`, `record_ids` | **Met** (regex check only; names can still be wrong in ways it cannot see) |
| 25-word licensing tests deterministic and stricter | 5 of 6 tests in `test_licensing.py` pass under `PYTHONHASHSEED` 0 to 5; the failing one is identical in every seed (the 8-word test) | **Met**; the licensing review finding 2 is closed |
| Cumulative 8-word budget test | **Fails.** 350 restricted records exceed 100 distinct words at 8 words (Meta and decision 9 say 353; the 3,555-record build gives 350 under the same test logic) | **Open, lead decision 9** (section 5) |

### 3. Status of each check in this file (against the current build)

Status key: **Met** (verified by me today), **Met, not re-run** (rests on another agent's run), **Partial**, **Open** (needs an owner), **Lead** (reserved decision).

#### 3.1 Licensing and attribution

| ID | Status | Evidence |
|---|---|---|
| L1 | **Partial / Lead** | Restricted excerpts over 100 words: 0 of 2,421 (max 100). No `"abstract":` or `"abstract_text":` key in any `site/data` file. 25-word test passes. The abstracts file is git-ignored (`.gitignore` line 12), so the public-repo exposure is currently nil but the Netlify build cannot reproduce the site: decision 1 is still open. Lead sign-off on the abstract policy not recorded. |
| L2 | **Open** | Spot-check of 20 open-tier records against publisher pages not done. The open tier rests on the OpenAlex work-level field (1,134 `cc-by`); 1 `cc-by` record is now restricted by the shared-run rule. |
| L3 | **Partial** | Mechanism exists (see section 2). Dry run with a fixture id and "build fails if forced in" not run by me. Git-history residue (90 benchmark/pilot records, decision 7) unresolved. |
| L4 | **Met (static), browser test not run** | 0 of 3,555 records lack an attribution string or a source URL starting `http`. Open-tier attribution is the same `(c) the authors or publisher; licence …` template. The Playwright check of footer and card was not run by me. |
| L5 | **Lead** | `ls LICENSE*` finds nothing. `site/js/views/resources.js` line 24 says licences have not been declared (honest). Decision 2 pending. |
| L6 | **Partial** | 0 matches for "ERIC licence" in `site/js` and `index.html`. ERIC copyright and FAQ pages were not re-read today (read 2026-12-04 in Phase 1). |
| L7 | **Partial** | `licences.json` `takedown.issues_enabled` is now `true`, verified 2026-12-04 (the field is updated; the licensing review's finding 8 on this point is resolved). The `takedown` label's existence was not checked by me. |
| L8 | **Open** | OpenAlex terms were not re-fetched today; they rest on the 2026-12-03 verification. Re-verify before launch. |

#### 3.2 Privacy

| ID | Status | Evidence |
|---|---|---|
| P1 | **Partial** | `grep` of `site/js` and `index.html` for `localStorage`, `sessionStorage`, `indexedDB`, `sendBeacon`, `XMLHttpRequest`, `document.cookie`, `WebSocket`: one comment in `pyodide-worker.mjs`, no calls. The canary test (`tests/browser/test_pyodide_worker.mjs`) was **not run by me**; "no leak" stays the QA report's claim. |
| P2 | **Partial** | `netlify.toml` line 30 CSP: `connect-src 'self' https://cdn.jsdelivr.net`, no wildcard; `Referrer-Policy: no-referrer`. `tests/deploy` passes (in the 326). Zero violations is recorded in `reports/pyodide-performance.md`, not re-run by me. Residual risk unchanged: the header cannot prove text is not sent to jsDelivr. |
| P3 | **Met** | External origins in `site/index.html`, CSS and JS: `cdn.jsdelivr.net` (Pyodide), `doi.org` links, the GitHub issues URL. No third-party fonts or scripts. |
| P4 | **Met, with one latent risk** | `author_index.json`: keys `display`, `key`, `record_ids` only; alphabetical. No per-author count field. A reader can count `record_ids`; ADR-0005 accepts this as records-only. |
| P5 | **Met** | 0 `PERSON` entities in the shard entity lists. |
| P6 | **Met** | 0 files under `site/` and 0 matches in the snapshot mention `orcid`. |
| P7 | **Open** | Netlify privacy URL was verified on 2026-12-04 (licensing review), jsDelivr's was not (host blocked). The page does not link either (section 4). |
| P8 | **Met** | `grep -ril 'api_key=' data site` (excluding the git-ignored abstracts file): no matches. |

#### 3.3 Misrepresentation (static scan of `site/js` copy only; I did not render pages)

| ID | Status | Evidence |
|---|---|---|
| M1 | **Partial** | "exploratory" appears in 9 view and chart files; `analyze.js` line 87 and `methodology.js` line 49 state that tone does not measure whether an intervention works. Chart colours were not reviewed. |
| M2 | **Partial** | A grep of `site/js` for "proves", "shows that", "research shows", "improves", "works" found only negations and caveats. The banner text is `NOT_A_REVIEW` in `labels.js` line 26 (used in `app.js` and category views); it is close to R1 but is not the exact R1 sentence "EDUINTEL describes what published abstracts say…" (no match for that phrase). Whether it renders on every page was not browser-tested. |
| M3 | **Met (copy present)** | "potential gap" in `charts.js`, `gaps.js`, `labels.js`; the caption says an empty cell is not proof. |
| M4 | **Met (copy present)** | "mentioned together" in `charts.js` and `graph.js`. |
| M5 | **Met (copy present)** | "not a PRISMA-compliant systematic review" wording in `charts.js` and `flow.json` `honesty_statement`; `NOT_A_REVIEW` repeats it. |
| M6 | **Met** | 6 retracted works in `retracted.json`, 0 in shards; `build_info.counts.n_retracted_excluded` 6; flow `retracted: 6`. "Cited by (as reported by the source at the snapshot date)" in `record.js` line 58. |
| M7 | **Partial** | "AI-assisted reference labels, not human gold" in `charts.js`, `shared.js`, `labels.js`; "not yet evaluated" in four files. The record page offers "Report a problem with this record" (`record.js` line 108), not a per-label "Report a misclassification" link; no match for "misclassif". Cue spans are in the shard data. Acceptable if the problem link covers labels; Interface to confirm. |
| M8 | **Partial** | Excerpt labelling appears in `record.js` and `explorer.js`; design and hedge badge placement not reviewed. |
| M9 | **Met** | `NOT_A_REVIEW` says "seeded sample of indexed literature, not a census"; counts come from `build_info.json` and `flow.json`. |

#### 3.4 Bias in coverage

| ID | Status | Evidence |
|---|---|---|
| B1 | **Partial** | "English-only inclusion" appears in gap captions (`charts.js` line 692, `gaps.js` line 79) only. I found no site-wide limitation statement that the map covers the English-language indexed field. The new build-time language check (88 records excluded as not English: 5 by metadata, 36 by script, 47 by function-word rule) is disclosed in `flow.json`, but the rule is a heuristic, not a language identifier. Interface and Method to add a statement on Methodology or About. |
| B2 | **Open** | `coverage_report.json` exists; rendering and caveats beside geography views not reviewed by me. |
| B3 | **Met (by design)** | Tier is not used in any ranking, but I did not scan every view for tier colouring. |
| B4 | **Open** | Lexicon and NER limitation text not confirmed; per-class evaluation belongs to `nlp-evaluator`. |
| B5 | **Open** | Per-dimension retrieval counts are not checked here (Curator's dataset report). |
| B6 | **Partial** | "partial" for 2026 appears in trend and category views; publication-bias wording not confirmed. |

New asymmetry to disclose (also licensing review finding 14): the AI-relevance screen removes ERIC records only (164 of 857, 19.1%; 0 of 2,945 OpenAlex in the earlier build), and the language check now adds 83 build-time exclusions across both sources. Flow arithmetic re-checked: 4,000 - 25 - 6 = 3,969; 3,969 - (47 + 115 + 88 + 84 + 80 + 0) = 3,555 = `records_in_map` = `build_info.counts.n_records`; all 6 `flow.json` checks pass.

### 4. Privacy page wording (licensing review finding 13): what `site/js/views/static.js` `privacy()` still lacks

Checked against `docs/privacy.md` §2 and the file as of this review. **None of the three points has been done.**

| Point | Status | For Interface (`frontend-engineer`) |
|---|---|---|
| Host-policy links | **Missing.** Line 20 says "Their own policies apply" with no link. | Add the Netlify link `https://www.netlify.com/privacy/` (fetched and verified 2026-12-04). Add the jsDelivr link only after someone has read it; the host was blocked for me. Soften the sentence about what hosts see to "standard technical request data" without claiming how Netlify logs customer-site traffic (UNVERIFIED for that specific claim). |
| Participants and schools sentence | **Missing.** Line 21 ends at "…inside abstracts." | Append "and we do not try to identify study participants or schools", as in `docs/privacy.md` line 21. |
| "Phase 1 draft" note | **Still present** (line 15: "Text version 2026-12-04 (Phase 1 draft by the Ethics role)"). | Replace with a plain "Text version 2026-12-04" or drop it. Keep the clause that headers and browser tests are checked by the test suite only if QA's tests still cover it. |
| Opt-in storage sentence | Correctly omitted (no storage code found). | None. |

### 5. Cumulative 8-word budget test (decision 9): measurement and recommendation

**Measurements** (same test logic, n = 2,421 restricted; extras counted per distinct string):

| Window (words) | 8 | 10 | 12 | 15 | 20 | 25 |
|---|---|---|---|---|---|---|
| Records over 100 words | 350 | 80 | 27 | 10 | 1 (W7215574752, 118 words) | 0 |

The decision text says the extra matches are "almost all" stock phrases. My breakdown only partly supports that. Strings with a match outside the record's own excerpt, by location: 817 are the excerpt of another record, 297 are titles in `records_index.json`, and about 26 are in `conflicts.json` and `future_work.json`. For titles, 173 records have a title that overlaps their own abstract and 53 have a title that overlaps another record's abstract. Removing runs that two or more restricted abstracts share lowers the over-budget count only from 350 to 171, and 166 of the 350 are over by 10 words or fewer. So the failure is a mix of shared phrasing, CC0 titles that echo the record's own abstract, and short overages. It is not evidence of a long copied passage anywhere: the longest unexcused run in the site is under 25 words.

**Recommendation.** I agree with Atlas that option (a) should not stand as the long-term state and that an 8-word window is a poor proxy for reproduction. My differences:

1. **Prefer (c) over (b).** (b) as worded (own excerpt plus runs of 25 words or more) restates the 25-word test that already passes, so it adds no new check. (c) keeps a cumulative per-record test that can still fail.
2. **Use a 20-word window, as Atlas proposes, but note that my count is 1 record, not 2** (W7215574752 at 118 words). The data fix is one excerpt, chosen by the same deterministic selector.
3. **Exclude title strings from the cumulative count by path** (the `title` column of `records_index.json` and `title` keys), as CC0 metadata, rather than by string equality. This matters at 8 to 15 words and not at 20. If the lead prefers a window of 15 instead, 10 records need a data fix and titles should be excluded by path.
4. **Say plainly that the change relaxes a test after it failed.** The lead should record the threshold, the reason and the pre-change count (350 at 8 words) in `reports/lead-decisions.md` and in `docs/data-licensing.md` §2.4, and keep the 8-word figure as an informational line in the test output, not a failure. The 100-word and 25-word values are our own voluntary thresholds, not legal limits, and a passing test does not establish that the excerpts are lawful anywhere.
5. Whichever is chosen, a person with authority should make the edit: the test change was rightly blocked for an agent.

### 6. Blocking items before launch (updated from section 3)

| # | Item | Status 2026-12-04 |
|---|---|---|
| 1 | Lead confirms the abstract policy and repository residual risk | Open (decision 1) |
| 2 | Lead chooses licences and takedown contact | Contact set (GitHub Issues, verified enabled); licences open (decision 2) |
| 3 | CSP verified in a headless browser; canary passing | Not re-run by Ethics; QA to confirm in the final run |
| 4 | Re-verify OpenAlex terms | Open |
| 5 | History cleanup of the 90 benchmark/pilot records | Open (decision 7) |
| 6 | Cumulative budget test: resolve the 350-record failure | Open (decision 9) |
| 7 | Privacy page: three missing wording points | Open (section 4) |

### 7. Items I could not verify

* The tests in `test_export_rules.py` and `test_build_small.py` and the NLP unit tests (no `nltk`/`spacy` in this session).
* Playwright canary, CSP and card-attribution browser tests.
* jsDelivr and OpenAlex policy pages; ERIC pages not re-read today.
* The reason the one `cc-by` record was downgraded, beyond the shared-run measure.
* Legal status of any displayed excerpt in any jurisdiction.
