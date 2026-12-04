# Phase 10 peer review: licensing, provenance and privacy of the built site

**Reviewer:** Ethics (`research-ethics`), with Curator's provenance perspective · **Date:** 2026-12-04 · **Target:** `site/data/` built 2026-12-04T06:38:44Z (`build_info.json`), snapshot `2026-12-04-v1`.
**Status:** opinion for the project lead. Not legal advice. Read-only review: no code or test was edited. Record ids are used instead of abstract text; no abstract text is quoted.

Consulted: `knowledge/research-ethics/README.md` and the copyright, takedown, GDPR and privacy-by-design notes (Verified 2026-12-03); `docs/data-licensing.md` §2.4-2.7; `docs/privacy.md`; `data/metadata/licences.json`; CLAUDE.md §7; ADR-0005; `reports/lead-decisions.md`; `docs/deploy.md`.

## Verdict

No blocking finding on privacy or on the 100-word excerpt budget. One licensing test fails. The failure is real for 3 strings (the 3 cases Atlas listed; I found no others), but it is small. It is also flaky by construction (finding 2). The decision on how to resolve it belongs to the project lead (section A). The deploy path has two licensing blockers that are already known to the lead (findings 9 and 10).

## A. The failing test and the three cases (item 2)

### Measurements (method: Python scripts in the session scratchpad; word runs by `difflib` and 25-word shingles on lower-cased, whitespace-normalised text; n = 2,489 restricted and 1,149 open records)

| Check | Result |
|---|---|
| Restricted excerpts over 100 words | 0 of 2,489 (max 100) |
| Records with a missing attribution or a source URL not starting `http` | 0 of 3,638 |
| Records with no `abstract_display` | 0 of 3,638 |
| Open tier licence | all 1,149 are `cc-by` (snapshot `license` field); CC BY-NC, -ND, -SA and `other-oa` are all restricted, as policy says |
| `"abstract":` / `"abstract_text":` key anywhere in `site/data` | none (`test_no_abstract_field_names` passes) |
| 25-word runs of a restricted abstract outside that record's own excerpt, any record (my set-valued scan, not the test's last-writer map) | 3 strings in total: shard-014, shard-016, records_index |
| KWIC, displaCy, conflicts, future-work quotes | `conflicts.json` (281 restricted items) and `future_work.json` (201) are verbatim inside the displayed excerpt in every case; KWIC and displaCy samples pass the 25-word test; the build report records 33 KWIC lines dropped (`reports/build-report.md`) |
| `pytest tests/deploy tests/integration/test_licensing.py -q` | 26 passed, 1 failed (the 25-word test) |

### Case facts

| Case | Shown string | Also found in | Shared run | Our measurement |
|---|---|---|---|---|
| 1 | Excerpt of W2809428505 (2018, no DOI), 92 words | Opening of W7160504289 (2026) | 31 words, at word 0 of both abstracts | B's own excerpt (99 words) shares at most 3 words with A's abstract, so these 31 words are not in B's excerpt |
| 2 | Excerpt of W3215021720 (2021), 95 words | W3118630601 (2020), at word 38 of its abstract | 26 words | B's excerpt (97 words) shares at most 5 words with A's abstract |
| 3 | Title of W4408028254 (26 words), shown in `records_index.json` | Its own restricted abstract, a 25-word run starting at word 5 | 25 of the 26 title words | The record's excerpt does not contain the title run |

Note on pair 2: the later work (2021) is the one whose excerpt carries the shared run, so the "A 2018 vs B 2026" framing applies to case 1 only. In case 1 the displayed text belongs to the older work; in case 2 it belongs to the newer one. A rule must therefore be symmetric and must not depend on which work is older.

### Opinion on each question

1. **Does each case leak restricted text beyond policy?**
   * **Cases 1 and 2: yes, by a small margin, if the budget is counted per text string rather than per record.** `docs/data-licensing.md` §2.4 item 4 says the budget is "at most 100 words of restricted abstract text per record across all files in `site/`". The shared run is text of B's abstract. It is displayed under A's attribution, but a reader (or B's rights holder) sees B's wording. Union of what the site shows of B: about 99 + 31 = 130 words (case 1) and about 97 + 26 = 123 words (case 2), by my arithmetic from the measurements above. That is over our own 100-word threshold, which is a voluntary, conservative number and not a legal limit (`licences.json`, `display_budget_note`). I would count it as a cross-record exposure, because the project's own rule is per record and a scraper cannot tell whose text a run is. The harm is small (2 records, 26 to 31 words each) and each string is already lawfully displayed as the other record's excerpt.
   * **Case 3: no.** A title is bibliographic metadata, OpenAlex states it is CC0, and the title is displayed in the citation line anyway, as the attribution template requires (`docs/data-licensing.md` §2.5). It adds no abstract text that the citation does not already show. Caveat: CC0 §4(c) says the waiver does not clear other people's rights (`knowledge/research-ethics/copyright-licensing-abstracts-vs-metadata.md`). I treat short titles as a normal citation element, but that is a judgement, not a legal conclusion. The 25-word window is our own threshold, and a 26-word title crossing it is an artefact of the threshold.

2. **Most defensible rule.** "Restricted abstract text may appear in `site/` only inside the displayed excerpt of the record it belongs to, where 'belongs to' is checked against every restricted record that contains that wording, not only one. Bibliographic metadata fields (title) are outside the abstract budget."

3. **Options compared.**

| Option | Assessment |
|---|---|
| (a) Exempt strings equal to a record's own displayed excerpt, and strings equal to an index title | **Not recommended as proposed.** The own-excerpt exemption removes the test's ability to detect exactly the cross-record case it flagged (a run shown for A but present in B's abstract). Because the test also stores only one id per shingle, it would then pass silently for any future pair. The title exemption is sound in principle but is matched by string equality, which is broader than needed. |
| (b) Data-side fix: pick different sentences for one record of each pair, or truncate | **Recommended for cases 1 and 2.** It removes the exposure instead of excusing it. |
| (c) Keep the test as is and change the data | Same as (b) in effect for cases 1 and 2. It does not solve case 3, because a CC0 title cannot be changed or truncated without altering metadata. |

4. **Recommendation (one):** **(b), implemented as a deterministic pipeline rule, plus a narrowly scoped title carve-out decided by the lead.**
   * *Cases 1 and 2.* In both, the shared run sits at word 0 of the excerpt that carries it (case 1: word 0 of both; case 2: word 0 of A's excerpt, per the `difflib` offsets). Have `pipeline/export` choose the excerpt of the affected record from sentences that contain no 25-word run shared with another restricted abstract, unless that run is inside the other record's own excerpt. The affected excerpt becomes a few sentences shorter. This changes 2 records of 2,489 and needs no test edit. It also gives a general guard, because the build would fail on any future pair.
   * *Case 3.* This cannot be fixed on the data side. If the lead agrees that titles are metadata, the least-weakening test change is a **path-scoped** exemption (title fields only, such as the title column of `records_index.json` and `title` keys in shards), not a "string equals an index title" exemption, and the test should still assert that the title is not an abstract field. This is the lead's decision: the permission system rightly stopped the test edit.
   * *Test hardening, separate from the above.* See finding 2: the shingle map should hold all record ids per shingle. This makes the test stricter, not weaker, and it must be applied together with the data fix or case 1 will fail every run.

5. **Text reuse (neutral observation only).** Two pairs of different works share long, identical word runs (31 and 26 words) in their abstracts. Possible explanations include reuse of boilerplate, shared authors or translations, a version of the same work, a data error at the source in which one abstract is attached to the wrong work, or text reuse. I did not test any of these and cannot tell them apart from these data. EDUINTEL does not detect text reuse and **should not label, flag or allege it**. No wording about the pairs belongs on the site. Curator may want to confirm in the OpenAlex records that the abstracts are attached to the right works, which is a data-quality check, not an integrity allegation.

## B. Numbered findings

**1. [major] Cross-record exposure of restricted wording (cases 1 and 2).**
File: `site/data/records/shard-014.json` (W2809428505), `site/data/records/shard-016.json` (W3215021720); logic in `pipeline/export/quotes.py` and the excerpt selector in `pipeline/export/`.
Fix: option (b) above. Measured exposure: union of about 130 and 123 words for B1 and B2 against the 100-word per-record budget.

**2. [major] The licensing test is non-deterministic.**
File: `tests/integration/test_licensing.py` lines 98-105 (`restricted` is a `set`, and `shingles[...] = rid` keeps the last writer).
Measurement: with `PYTHONHASHSEED` 0, 3 and 5 the test reports 2 offenders (case 1 is missed); with seeds 1, 2 and 4 it reports 3. Case 1 passes or fails depending on set order, so a green run is not evidence that case 1 is fixed or absent.
Fix (for Pipeline or QA, with the lead's approval, because it edits a test): iterate in sorted order and store a set of ids per shingle, flagging a run unless it lies inside the excerpt of every record that contains it, or of at least one record under the rule the lead picks. This stricter test is consistent with option (b).

**3. [minor] Case 3 (title of W4408028254) is correctly shown but trips the 25-word threshold.**
File: `site/data/records_index.json`.
Fix: lead decision on a path-scoped title carve-out (section A, item 4). Titles from the index overlap abstract wording more widely than this one case: 133 records have an 8-word run shared with the abstract, up to about 22 words (my measurement); only the one title crosses 25.

**4. [minor] The 100-word budget is not tested across files, only the 25-word window is.**
File: `tests/integration/test_licensing.py`.
My check (8-word shingles, n = 2,489) found no abstract wording outside excerpts in `conflicts.json` or `future_work.json`, and none in shards beyond the excerpt, so the budget holds today in the built output. The test would not catch a future short quote (under 25 words) added in another file. Suggested: a cumulative per-record word count, if the lead wants the rule to be enforced rather than observed.

**5. [minor] Per-record provenance fields are complete in the snapshot but only partly visible in `site/`.**
`data/raw/snapshot-2026-12-04.json`, 3,802 records: `source`, `source_id`, `query_id`, `retrieved_at`, `licence_note`: 0 missing. DOI missing for 617 (OpenAlex 361, ERIC 256), landing URL missing for 218; every site record still has an `abstract_display.source_url` starting `http` (0 failures), so an attributed link exists. Site shards carry `source_records` (`query_id`, `retrieved_at`, `source`, `source_id`, `url`) for all 3,638, but no separate `licence_note` field: the licence statement is inside `abstract_display.attribution`. Fine for display; mention it in the data dictionary. DOI absence (about 15% of snapshot records) should be stated on the Methodology page.

**6. [minor] ORCID and author ids are absent from `site/data` (good); the author search index contains some non-name strings.**
File: `site/data/author_index.json` (9,108 entries, alphabetical, keys `display`, `key`, `record_ids` only). No per-author count field, no ranking, and `researchers.js` sorts institutions and countries alphabetically (ADR-0005 met in design). Two caveats: (a) the number of `record_ids` per entry is derivable by anyone reading the file (max 9 records), which ADR-0005 accepts as "records only", but it is a latent per-author aggregate; (b) a few entries are not person names, e.g. a street address and a university name (5 suspect of 9,108 by a crude regex). A street address in an author field is personal data in the wrong place. Fix: Curator to drop entries that look like addresses or free-text affiliations from `author_index.json` (data minimisation, GDPR Art. 5(1)(c)).

**7. [minor] Retracted works: excluded and counted, consistent.**
`site/data/retracted.json` lists 6 (`n_retracted` 6); none appears in any shard; `build_info.json` `n_retracted_excluded` 6; manifest `counts.retracted` 6; snapshot contains 0 records with `is_retracted`. One of the 6 (W4295874844) has no retraction marker in its title, so the list relies on OpenAlex's flag. That is correct but should be stated as "retracted per OpenAlex at snapshot". The page already says so.

**8. [minor] `licences.json` is stale on two points.**
File: `data/metadata/licences.json`. `takedown.issues_enabled` is `"UNVERIFIED"`, while `reports/lead-decisions.md` item 3 states it was checked by API on 2026-12-04 (I did not re-check). OpenAlex rows say "re-fetch blocked"; my attempt to read `jsdelivr.com` was also blocked (below), and OpenAlex hosts were not retried by me. Fix: update the dated notes when a source is re-read.

**9. [blocking for deploy, already a lead decision] The abstracts file is git-ignored, so a Netlify build from the repository cannot reproduce the site.**
Files: `.gitignore` line 12; `reports/lead-decisions.md` item 1; `reports/build-report.md`, `docs/deploy.md`. This deviates from `docs/data-licensing.md` §2.4 item 2 (commit the segregated file) and from CLAUDE.md §2 (build runs on Netlify). Good for rights exposure, bad for the stated architecture. Ethics' view: this is a proper reserved decision. Options (a) commit with notice and residual risk, (b) private repository, (c) local build and deploy `site/` with a new ADR. Ethics prefers (b) or (c) on rights grounds, but the lead decides. No deploy until chosen.

**10. [major] The takedown mechanism described in policy does not exist in code.**
`docs/data-licensing.md` §2.4 item 5 and §2.7 say `data/metadata/takedowns.json` exists and `pipeline/build.py` fails if a listed id appears in `site/`. `ls data/metadata` shows no `takedowns.json`, and `grep -rn takedowns pipeline` finds it only in a comment in `pipeline/acquisition/run.py`. Fix: Pipeline adds the file (an empty list is fine) and the check, with a fixture test; otherwise the privacy page's promise to hide text first cannot be honoured through a refreshed snapshot.

**11. [major, already a lead decision] Full abstract text for 90 benchmark and pilot records sits in the public dev branch's git history.**
`reports/lead-decisions.md` item 7. The files are now untracked and ignored (`data/annotations/**/*.jsonl`; `git ls-files data/annotations` lists only JSON without text for the files I saw, but I did not scan blob contents). A history rewrite needs the lead's authorisation. Do not merge the dev branch history into `main` as is.

**12. [minor] No `LICENSE` or `LICENSE-DATA` file exists.**
The Resources page already states that licences "have not been declared" (`site/js/views/resources.js` line 24), which is honest. Lead decision pending (`lead-decisions.md` item 2).

## C. Privacy (item 3)

| Check | Result |
|---|---|
| Privacy page text | `site/js/views/static.js` `privacy()` follows `docs/privacy.md` §2 closely. Differences: (i) the Netlify and jsDelivr policy links are absent, and the text says only "Their own policies apply"; (ii) the sentence "we do not try to identify study participants or schools" is dropped; (iii) the opt-in storage sentence is dropped, which is consistent with the code (no storage found); (iv) the page still says "Phase 1 draft by the Ethics role". |
| No storage, no beacons | `grep` of `site/js` and `site/index.html` for `localStorage`, `sessionStorage`, `indexedDB`, `sendBeacon`, `XMLHttpRequest`, `document.cookie`, `WebSocket` finds only a comment in `pyodide-worker.mjs`. `fetch` is used in `data.js`, `analyzer-client.js` (patterns JSON) and `pyodide-worker.mjs` (static assets). I read the call sites by grep only; I did not read all code paths. |
| Third-party resources | `site/index.html`: one module script, two same-origin stylesheets, a `data:` icon. The only external origin in JS is `https://cdn.jsdelivr.net` (Pyodide `INDEX_URL`). |
| Canary test | `tests/browser/test_pyodide_worker.mjs` contains a canary test of request URLs, bodies and server log. **I did not run it** (Node/Playwright run not part of this review), so "no leak" remains the QA report's claim, not mine. |
| CSP | `netlify.toml` header on `/*` matches the policy in `docs/privacy.md` §4, plus `X-Frame-Options`, `nosniff`, `Referrer-Policy: no-referrer`. `reports/pyodide-performance.md` line 23 records a headless run with 0 console errors and CSP violations (not re-run by me). `tests/deploy` passes. `index.html` carries a duplicate `<meta>` CSP without `frame-ancestors` (browsers ignore that directive in a meta element; the header covers it). Residual risk, as `docs/privacy.md` §4 already states: `connect-src` includes jsDelivr, so the header alone cannot prove that text is not sent there. |
| Netlify policy URL | `https://www.netlify.com/privacy/` fetched on 2026-12-04: title "Privacy Policy \| Netlify", "last updated November 4, 2026" (page metadata shows December 4, 2026). **URL verified.** The page covers Netlify's own collection of IP addresses and usage data. It does not describe log data for customer sites, so the notice sentence about what the host sees rests on general practice, not on that page: **UNVERIFIED** for the specific claim. |
| jsDelivr policy URL | `https://www.jsdelivr.com/terms/privacy-policy-jsdelivr-net`: fetch failed (`getaddrinfo ENOTFOUND www.jsdelivr.com`, outside the session's allowed domains). **UNVERIFIED.** It needs allowing in the session's network settings. |
| Leaderboards | None found: institutions and countries sorted alphabetically (`researchers.js`), author search returns records only, no per-author field (finding 6). |

**13. [minor] Privacy page should link both host policies once verified, and drop the draft note.** File: `site/js/views/static.js`. Add the Netlify link now (verified); add the jsDelivr link only after it is read. Restore the sentence about not identifying participants or schools, which is in the policy text and is a promise the site can keep.

## D. Provenance and arithmetic (item 4)

All figures from `data/metadata/flow_counts.json`, `site/data/flow.json`, `data/metadata/manifest.json`, `site/data/build_info.json`, and `site/data/aggregates.json`.

| Step | Value | Check |
|---|---|---|
| Identified | 4,000 (OpenAlex 3,000 + ERIC 1,000) | equals the sum |
| Removed before screening | 25 duplicates + 6 retracted + 0 no abstract | |
| Screened | 3,969 | 4,000 - 25 - 6 = 3,969 |
| Stage 1 exclusions | 47 + 115 + 5 = 167 | 3,969 - 167 = 3,802 = `included` and manifest `counts.included` |
| Build-time exclusions (ERIC only) | 84 (no AI term) + 80 (AI in passing) = 164 | 3,802 - 164 = 3,638 |
| Source split | OpenAlex 2,945; ERIC 857 - 164 = 693 | shards: 2,945 + 693; `aggregates.by_source` equal |
| Records in map | 3,638 | `build_info.counts.n_records`, 73 shards of 50 |

All four `flow.json` check rules are `passed: true`, and I reproduced the arithmetic independently. The 164 ERIC records are accounted for.

**14. [minor] The 164 build-time exclusions are applied to ERIC only, and the manifest's `included` (3,802) is not the number of records in the map (3,638).**
Files: `data/metadata/manifest.json` `counts.included`; `site/data/flow.json` `screening.method`. The flow file explains that OpenAlex records pass criteria I5b and I6 "by construction of the query" (its `title.search` filter in `data/metadata/queries.json`). I read the query but did not test that claim record by record, so it is **UNVERIFIED** here. The effect is asymmetric screening: 164 of 857 ERIC records (19.1%) were excluded, 0 of 2,945 OpenAlex. Fix: say so on the Methodology page (a source-specific selection effect), and annotate `counts.included` in the manifest as "after stage 1, before build-time screening".

**15. [minor] Manifest provenance caveats.**
`manifest.json` `script.dirty_worktree` is `true` and `environment.packages` is empty `{}`: the snapshot was acquired from an uncommitted worktree at `git_commit` 687eba3, and package versions are not recorded for acquisition. `build_info.json` has `commit_ref: null` and `context: local` (expected for a local build). Fix before the final snapshot: re-run acquisition from a clean commit or state the limitation in `reports/dataset-report.md`. `raw_pages.git_ignored` is `true` with 44 pages and sha256 values in the manifest, which fits ADR-0001. The snapshot hash `9a35ead3...ddf08b` matches `provenance.corpus_sha256` in `flow.json`, `aggregates.json` and `trends.json`.

## E. What I could not verify

* OpenAlex and ERIC terms were not re-read in this task; they rest on the dated verifications in `docs/data-licensing.md` and `licences.json`.
* The jsDelivr privacy policy (blocked).
* The Playwright canary and CSP browser runs (not executed by me).
* Whether any publisher licence behind an open-tier `cc-by` value is correct. The open tier is 1,149 records, all based on the OpenAlex work-level field; `reports/ethics-review.md` check L2 (spot-check of about 20 records against publisher pages) has not been done by me.
* Legal status of any displayed excerpt in any jurisdiction.

## F. Handoff

### Handoff: Phase 10 licensing, provenance and privacy review → orchestrator (`orchestrator`)

1. **Summary.** The built site respects the 100-word restricted-excerpt budget (0 of 2,489 over), carries attribution and a source link on every record, has no abstract field names, excludes and counts the 6 retracted works, and has flow arithmetic that I reproduced. The failing test flags 3 real strings: two cross-record shared runs (31 and 26 words) and one 26-word CC0 title. The test is also non-deterministic because of a last-writer shingle map. Recommendation: fix the data for the two pairs with a deterministic excerpt rule, harden the test to be stricter, and let the lead decide a path-scoped title carve-out.
2. **Files.** Created: `/home/user/NLPFinalExam/reports/review-licensing-provenance.md`. Nothing else was changed.
3. **Evidence.** `pytest tests/deploy tests/integration/test_licensing.py -q` → 26 passed, 1 failed (the 25-word test). Same test with `PYTHONHASHSEED` 0-5 → offenders differ (2 or 3). Scripts in `/tmp/claude-0/s/026955201255/scratchpad/` (`an.py`, `full.py`, `budget.py`, `b2.py`). Netlify privacy URL fetched 2026-12-04. Consulted knowledge notes and docs listed at the top.
4. **Assumptions and open risks.** Excerpts shared with another record are counted against that record's budget (my reading of §2.4). The 100-word and 25-word values are our own thresholds. The jsDelivr policy is UNVERIFIED. Findings 9 and 11 need the project lead; no deploy before finding 9 is decided.
5. **Next owner.** `orchestrator` takes the decision to the project lead: (i) approve option (b) plus the title carve-out; then `pipeline-engineer` implements the excerpt rule, the `takedowns.json` check and the set-valued test fix, with `qa-engineer` reviewing the test change; `dataset-expert` handles findings 5, 6 and 15; `frontend-engineer` handles finding 13.
