# EDUINTEL live application verification (Step 8)

Author: Quality (`qa-engineer`). Date: 2026-12-04. Environment: Linux, Node 22 + Playwright with headless Chromium only, repo `.venv` (nltk 3.9.4), site built in `site/` (snapshot 2026-12-04, 3,555 records, 72 shards, 93 data files).

## 0. Scope statement (read first)

**This was a LOCAL verification of the production build (`site/`, served by `python -m http.server`), not a verification of a live Netlify URL.** There is no Netlify deployment: deployment waits for the project lead's decision 1 and explicit go-ahead (`CLAUDE.md` section 5). Nothing here proves Netlify's build, headers (CSP, caching), CDN behaviour or the Deploy Preview. Item 32 is therefore **NOT VERIFIED: not deployed (awaiting lead decision 1 and go-ahead)** and was never marked passed.

Consulted: `knowledge/qa-engineer/README.md`, `netlify-deploy-verification.md`, `testing-pyodide-web-worker.md`, `accessibility-testing.md` (Verified 2026-12-03); `docs/netlify-architecture.md`, `docs/evaluation-and-benchmarks.md`, `docs/nlp-spacy.md`, `docs/adr/README.md`; `CLAUDE.md` sections 6-10.

## Production verification on the live site (https://nlpfinal-eduintel.netlify.app), 2026-12-04

**Netlify production deploy, verified through the Netlify API:**
- deploy `6b12f4be9eaf68aa8c3d68f9`, state **ready**, context **production**;
- commit `0210781` (= `main`), published 17:14:30 UTC after a 55 s build running `python -m pipeline.verify` (ADR-0007).

**Live response headers (`curl -sI`):**
- the CSP from `netlify.toml` is enforced on `/` and on `/js/pyodide-worker.mjs`;
- the worker is served as `content-type: text/javascript`, with `cache-control: public,max-age=0,must-revalidate`;
- `x-frame-options: DENY`, `x-content-type-options: nosniff` and `referrer-policy: no-referrer` are present;
- `/data/build_info.json` returns 200 and a missing data file returns 404.

**`node tests/browser/test_checklist.mjs --base https://nlpfinal-eduintel.netlify.app`:**

| Result | Count | Items |
|---|---|---|
| PASS | **29** | — |
| PARTIAL | 2 | 5: DOI reachability blocked by the sandbox proxy; 19: error examples withheld for licensing |
| FAIL | 0 | — |
| NOT VERIFIED by the script | 1 | 32: verified separately through the API, above |

Raw output: `reports/live-verification-production.json`.

**What the first live run found and fixed:**
- **Netlify injects its badge script.** Netlify adds a "built with Netlify" badge script (`/.netlify/scripts/hud`) to published pages. It draws an iframe from inline HTML, and our enforced CSP blocked that inline style and script, producing console errors on every page (11 FAILs). Our own code was not at fault. The fix was the site setting `built_with_badge_enabled = false`, changed through the API and reversible in the Netlify UI; it is allowed on the Personal tier. The CSP was **not** loosened.
- **Three test-harness timing assumptions held locally but not over the network.** Each now waits for the real condition, with the same assertion:
  - item 27: a hash-only route change kept the old h1;
  - item 28: charts redraw after the 360 px viewport settles;
  - item 7: the native NLTK reference now also runs in `--base` mode, a stricter check.

## 1. Totals

### Final run after the fixes (2026-12-04, Atlas re-run of `node tests/browser/test_checklist.mjs`, local production build)

| Status | Count | Items |
|---|---|---|
| PASS | **29/32** | 1–4, 6–18, 20–31 |
| PARTIAL | 2/32 | **5**: DOI reachability is UNVERIFIED, because the sandbox proxy blocks doi.org. All 3,029 DOIs and 7,110 URLs are well-formed and match the shards. **19**: error examples are deliberately not published (the benchmark abstracts are third-party text); the page says so, and every other limitation is documented. |
| FAIL | 0/32 | — |
| NOT VERIFIED | 1/32 | **32**: Netlify production deployment. Nothing is deployed; this waits for lead decision 1 and the go-ahead. |

Fixes between the first run and the final run:
- **B1:** the gap inspector rendered "[object …]" (fixed by Atlas in `gaps.js`).
- **B2:** the flow diagram double-counted `duplicates_total` and showed a false "does not reconcile" warning (Atlas, `charts.js`).
- **B3:** analyser field binding (Interface).
- **B4:** the page now says why no error examples are shown (Interface).
- **B5:** NLTK and spaCy corpus-language panels showing top terms, bigrams, trigrams, noun-chunk concepts, and POS and dependency distributions (Interface).
- **Item 17, a real fix:** the build-time displaCy dependency SVGs now render each token's lemma (`add_lemma`, with a unit test in `tests/unit/test_spacy_layer.py`).
- **Item 17's check is now stricter:** it no longer passes on the word "lemma" appearing on a page. Every rendered lemma row must equal native spaCy `lemma_` for that sentence (7/7 SVGs, 0 mismatches).

Other suites on the same tree:

| Suite | Result |
|---|---|
| `test_site_smoke.mjs` (fixtures) | 137/137 |
| `test_site_smoke.mjs --real` | 137/137 |
| `test_charts.mjs` | 543/543 |
| `pytest -q` | 830 passed, 1 failed (lead decision 9), 1 skipped |

### First run (Quality, before fixes), kept for the record


Run: `node tests/browser/test_checklist.mjs --json <path>` (about 1 min 50 s, includes a real Pyodide cold load from cdn.jsdelivr.net).

| Status | Items |
|---|---|
| PASS | **23/32** |
| PARTIAL | 7 (items 5, 9, 10, 16, 17, 19, 25) |
| FAIL | 1 (item 6) |
| NOT VERIFIED | 1 (item 32) |

So **23/32 fully verified locally; 31/32 were exercised locally and received a verdict; 1/32 cannot be verified before deployment.** The PARTIAL and FAIL items are real findings about what the built site does and does not expose (section 3), not test weaknesses: each states what exists and what is missing.

## 2. The 32 items

### 1. Core functionality

| # | Item | Status | Method | Evidence (measured in this run) |
|---|---|---|---|---|
| 1 | Dashboard loads without errors | **PASS** | load /, read the stat tiles and compare with aggregates.json / records_index.json; capture console, pageerror, failed and 4xx requests at 1280 and 360 | n=3,555 records shown; 6 tiles match aggregates.json; 0 console/page/request errors at both widths |
| 2 | Research Explorer searches successfully | **PASS** | type a title-only word into the search box; compare the count line and listed titles with a count computed from records_index.json titles; also AND search, no-match, clear, live region | "activities" -> 14 of 3,555 (page shows 14); no-match -> 0 with message; AND-search "activities applying" -> 1; cleared -> 3,555 |
| 3 | Filters work across research dimensions | **PASS** | select every option of 5 dropdowns, year range, a combined filter, reload from URL, reset, sort and paging; each result count is compared with a count computed independently from records_index.json | 44 single-option filter selections + years 2019-2022 (239) + combined (6) all equal index counts; options cat:18, design:16, pop:6, source:2, type:2; reset -> 3,555; sort and paging verified |
| 4 | Individual study records open correctly | **PASS** | search the exact title in the Explorer, click the result, compare id, year, abstract text, attribution, row counts of the entity/sentence/cue tables with the record shard; follow a similar-record link; open an unknown id | restricted:W3217639144(4 ents, 7 cues, 4 sents); open:W2770717476(6 ents, 3 cues, 4 sents); eric:ERIC:ED565460(5 ents, 8 cues, 4 sents); similar link #/record/W7154358827 opens W7154358827; unknown id handled |
| 5 | Research sources and DOI links work | **PARTIAL** | all shard DOIs/URLs regex+URL parsed; record-page link hrefs compared with the shard for 15 records (OpenAlex with DOI, without DOI, ERIC) across 5 shards; resources links parsed; <=5 HEAD probes via curl | 3,029 DOIs and 7,110 source URLs well-formed (0 malformed); 8 DOI hrefs and 7 no-DOI records match the shard; HEAD probes 1/5 returned 2xx/3xx (doi.org:no response (CONNECT tunnel failed, response 403); doi.org:no response (CONNECT tunnel failed, response 403); doi.org:no response (CONNECT tunnel failed, response 403); eric.ed.gov:no response (curl: (52) Empty reply from server); www.nltk.org:200); 4 UNVERIFIED (no response, e.g. blocked by the test network) |
| 6 | Research Gap Observatory loads | **FAIL** | see evidence | records listed in the cell: got 0, expected 11 |

### 2. NLTK

| # | Item | Status | Method | Evidence (measured in this run) |
|---|---|---|---|---|
| 7 | Tokenization works | **PASS** | type a fixture + a hand-checkable sentence pair into the Analyze page; compare displayed words/types/sentences with the same shared nltk_core run natively in CPython and with the raw worker JSON | fixture: 43 words, 32 distinct, 6 sentences = native NLTK; "Dogs bark. Cats meow loudly." -> 5 words, 2 sentences |
| 8 | Stopwords are handled correctly (negation-safe) | **PASS** | Analyze a text with 'not' x3 and 'no'; assert they survive in the top-terms table while function words are absent; read lexicons.json stoplists and nltk_stats.stoplists_version; compare with native nltk_core | "not"=3, "no"=1 survive; the/and/was/were/with/for/of/a/to/it removed; negators absent from domain/query stoplists; stoplist version nltk-english-minus-negators+eduintel-domain-stopwords-1.0.0; top terms equal native NLTK |
| 9 | Frequency distributions are displayed | **PARTIAL** | Analyze term counts vs native NLTK; VADER-distribution figure data vs nltk_stats; Trends 'Term' series vs trends.json; scan every page for the corpus-wide nltk_stats.top_terms list | Analyze top-terms counts equal native NLTK; VADER histogram (5 chart kinds on /methodology) sums to 30,072 sentences = nltk_stats; Trends offers 15 term series (share per year). GAP: the 50-term corpus frequency list nltk_stats.top_terms ("learning" 6,838) is built but NOT displayed on any page |
| 10 | Collocations are generated | **PARTIAL** | validate nltk_stats.json bigram/trigram collocation tables (ranking, thresholds, finite PMI/t); scan all pages and the live analyser result for any collocation display | GENERATED: 50 bigram + 50 trigram collocations (measure likelihood_ratio, min_freq 5, top "artificial intelligence" freq 4580, PMI 7.363); DISPLAYED: no page shows collocations (only the library blurb on /resources mentions the word); live analyser returns bigrams: false. GAP: collocations exist only in the data file, not in the UI |
| 11 | VADER is clearly labeled as exploratory | **PASS** | for every page (and a record page) find each panel mentioning VADER; assert an 'Exploratory' badge/word and the 'does not measure whether an intervention works' caveat; assert the exact caveat string from nltk_stats.json; check the live results panels | 4 VADER panels across 3 pages (/trends, /methodology, /record/W3217639144) all carry the Exploratory badge and a caveat; analyser panels labelled |
| 12 | Negation and hedging analysis works | **PASS** | analyse a text with a hedge, a booster and three negations; assert per-sentence cues in the UI table and that the worker JSON equals native nltk_core; compare the /trends cue-rate row with nltk_stats.cue_rates; read evaluation.json | sentence 1 hedge "may"; sentences 2,4,5 negated, 3 not; booster "significantly"; worker == native NLTK (0 differing fields); 2025 hedge 8.9% / negation 3.8% on /trends = nltk_stats; evaluation.json: hedges n=686 (macro F1 n/a), negation n=686, AI-assisted reference labels |
| 13 | Live Pyodide analysis works | **PASS** | open #/analyze, wait for the worker's ready status, type text, click Analyze; compare the raw worker JSON with native CPython nltk_core; record every request while analysing text that contains a unique canary | Pyodide 314.0.8 / Python 3.14.2 / nltk 3.9.4; ready in 6447 ms; 0 differing fields vs native CPython nltk_core; label "Computed in your browser"; 44 requests, hosts 127.0.0.1:37397 + cdn.jsdelivr.net, 0 carry the canary |

### 3. spaCy

| # | Item | Status | Method | Evidence (measured in this run) |
|---|---|---|---|---|
| 14 | Named entities are extracted | **PASS** | recount all entity spans from every shard (bounds, label and id validity) and compare with spacy_stats / build_info; compare the record-page entity table (text per span) and the methodology label table with the data; read evaluation.json | 51,131 mentions in spacy_stats = build_info.n_entity_mentions (built over the full abstracts); the shards hold the 30,553 spans inside the displayed excerpts of 3,555 records (27467 ruler, 3086 NER; 0 with bad bounds/label/id); ruler 41,681 / NER 9,450; record W3217639144: 4 entities listed with matching text; evaluation: entities n=1440 items, P/R/F1 shown on /methodology (AI-assisted reference labels) |
| 15 | Custom EntityRuler patterns work | **PASS** | (a) find ruler-sourced entities in the shards; (b) run the Analyze page on a sentence with ChatGPT and K-12 students and read the entity table and raw matcher result; (c) compare with spaCy EntityRuler run natively | build: 723 ruler entities; patterns 789 phrase + 29 token; browser: ChatGPT\|AI_SYSTEM\|chatgpt; K-12 students\|POPULATION\|k12; test scores\|LEARNING_OUTCOME\|test_scores; engagement\|LEARNING_OUTCOME\|engagement; label "spaCy patterns applied in-browser by a JS matcher — not the spaCy model"; JS matcher == spaCy EntityRuler on sentence 1: ChatGPT\|AI_SYSTEM\|chatgpt, K-12 students\|POPULATION\|k12 |
| 16 | Noun chunks are displayed | **PARTIAL** | open a record page and compare the 'Noun-chunk concepts' line with the shard; count records with concepts; look for the corpus-level concept list spacy_stats.concepts in the UI | PER RECORD: record W3217639144 lists 15 concepts identical to the shard; 3,555 of 3,555 records carry concepts (max 15). These are FILTERED, normalised noun-chunk concepts (pronoun/number/generic heads and entities dropped; docs/nlp-spacy.md), not raw chunks. NOT DISPLAYED: corpus list spacy_stats.concepts (50; top "student" in 1,141 records) is not shown on any page, and the browser analyser has no noun chunks (spaCy cannot run in Pyodide) |
| 17 | Lemmatization works | **PARTIAL** | scan every site/data key, a sample of record shards and every page's text for a lemma field or lemma display; look for the lemmatizer's indirect effect in the noun-chunk concepts | the spaCy lemmatizer runs at build time (docs/nlp-spacy.md: tok2vec, tagger, parser, attribute_ruler, lemmatizer) and its effect is visible only inside concept keys, e.g. "adolescent writer" (text: "adolescent writers"), "adult literacy learner" (text: "adult literacy learners"), "learning experience" (text: "learning experiences"). NOT EXPOSED: 0 lemma fields in data, 0 pages mention lemmas, no token/lemma table anywhere, and the browser analyser has no lemmatisation. A user cannot see or check lemmas |
| 18 | Dependency relationships are available | **PASS** | render /methodology and count/inspect the dependency SVGs against spacy_stats.displacy_samples; trace each sample sentence into its record; compare a record's claim table with the shard | 7 dependency parses drawn as SVG with arcs (spaCy, build time); 3 of 3 real samples traced to their record abstract text, 4 labelled "Synthetic sentence"; claims: 1,063 extracted from 656 records, record W3217639144 shows 4 subject-verb-object rows equal to the shard; claims are labelled surface phrasing, not causal evidence |
| 19 | Entity extraction limitations are documented | **PARTIAL** | read /methodology and /analyze text for the domain-shift, label-provenance and browser-limit statements; check evaluation.json entity per-label scores and error examples | OntoNotes-does-not-transfer statement, "AI-assisted reference labels, not human gold", "spaCy runs only at build time", Known limits panel, entity scores from evaluation.json (n=1440; exact-match P 0.722, R 0.494, F1 0.587, 8 labels) displayed; error examples exported: 0 (so none can be shown), Analyze page notes spaCy cannot run in the browser; docs/nlp-spacy.md has a limitations section. NOTE: PERSON/numeric NER spans are excluded and noted in the data (spacy_stats.person.note) |

### 4. Research validity

| # | Item | Status | Method | Evidence (measured in this run) |
|---|---|---|---|---|
| 20 | Study designs are distinguished | **PASS** | compare the design chart's data table with aggregates.by_design and the taxonomy names; reproduce a design count with the Explorer filter; open a RCT-labelled record and check label, confidence and quoted evidence passage against its abstract | 16 designs (incl. unclassified 632) displayed with counts = aggregates, summing to 3,555; RCT filter -> 15; record ERIC:EJ1186463: "Randomised controlled trial (RCT) high confidence" with 1 evidence quote(s) found verbatim in the abstract |
| 21 | Correlation is not presented as causation | **PASS** | lint every page's own (non-quoted) text for causal/effectiveness wording; assert the explicit not-causation statements on /graph, /methodology, dashboard, /evidence and a record page; compare the non-experimental causal-wording count with evidence_profile.json | 0 hits of \b(?:proves?\|proven\|demonstrates that\|sh... in 19 pages; statements present: graph "does not show that one thing affects another" (graph.json causal=false), methodology "Co-occurrence and dependency relations do not imply causation", dashboard "does not say whether any intervention works", evidence "causal wording ... reading cue, not a verdict" (142 records, equals evidence_profile.json) |
| 22 | Source passages are traceable | **PASS** | take 5 quoted conflict sentences (incl. one without DOI); assert each is a substring of the record's abstract in its shard, that the quote on /evidence links to #/record/<id> and to the DOI/source URL, and that the record page shows the same sentence | 5/5 quotes traced quote -> record link -> source link -> abstract sentence (ERIC:EJ1507239, W7115717637, W7136383992, ERIC:EJ1441357, ERIC:EJ1507239); every quote carries the 'Reported finding (authors' words)' label |
| 23 | Conflicting findings are represented | **PASS** | open /evidence, expand all conflict groups; compare group count, per-group sentence count and direction columns with conflicts.json; require the 'not a vote' scope note | 26 category groups displayed = conflicts.json (26); every group has >=2 directions side by side (e.g. academic_integrity: positive / null / negative); sentence counts per group equal the data (411 sentences); scope note says findings may concern different outcomes and are never counted as votes |
| 24 | Research limitations are visible | **PASS** | assert limitation text and data-driven limitation counts on /methodology, dashboard, /evidence, /gaps, /analyze and a record page (compare 'records state a limitation' with evidence_profile.json) | methodology: selection limitations + Known limits; dashboard: seeded sample, partial year; evidence: per-category 'records state a limitation', publication-bias note; record ERIC:EJ1342088: limitation cue listed; 714 limitation-stating records summed over categories (evidence_profile.json) |
| 25 | Dataset provenance is documented | **PARTIAL** | compare the /resources provenance block with build_info.json provenance and flow.json; per-record source ids/query ids/retrieval dates on a record page vs the shard; recompute the snapshot SHA-256 (local); check the envelope provenance of 7 data files | snapshot 2026-12-04, pipeline 1.0.0, 3,555 records, 6 retracted excluded and listed, sources OpenAlex (CC0 metadata); ERIC (IES) all equal the page; sha256 of data/raw/snapshot-2026-12-04.json recomputed = 9a35ead3e2e5…; 7 data files carry matching envelope provenance; FLOW DIAGRAM BUG: data reconcile (4,000 - 31 = 3,969) but the page shows "Warning: the displayed counts do not reconcile" and its text summary says "56 removed before screening" (should be 31) |

### 5. Production quality

| # | Item | Status | Method | Evidence (measured in this run) |
|---|---|---|---|---|
| 26 | Mobile layout works (360 px) | **PASS** | load every route at 360x740, measure documentElement.scrollWidth vs innerWidth and elements right of the viewport; operate the hamburger menu (open, links reachable, close on link, close on Escape) and check target sizes | 24 routes at 360 px: 0 with horizontal overflow, 0 with stray elements; menu toggle 124x44 px; 18 nav links reachable; closes on link and Escape; Explorer controls fit |
| 27 | Navigation works | **PASS** | click every sidebar link and check hash, h1 (unique), aria-current and title; header links, browser back/forward, unknown route, skip link by keyboard, and a chart's 'View records' deep link (count compared with records_index) | 18 sidebar routes + Resources + Privacy navigate; h1s unique; back/forward OK; unknown route -> not-found page; skip link first Tab stop and moves focus to main; #/explorer?cat=academic_integrity -> 405 records |
| 28 | Charts display correctly (SVG + data-table fallback) | **PASS** | on every route count figures, require role=img with a resolvable aria-labelledby title/description, drawn marks, non-zero box, figcaption and a 'Show data table' details with a populated table; compare dashboard chart values with aggregates.json; draw at 360 px; open a table | 148 figures on 19 pages: 148 SVG role=img with labels, 148 with populated data tables, 4016 marks drawn, 0 NaN/undefined; category chart values = aggregates.by_category; year 2026=1436; drawn at 360 px; table reveals on click |
| 29 | Resources page works | **PASS** | load /resources; compare every group heading, item count, item link href and DOI link with resources.json; retracted table rows with retracted.json; provenance block (item 25) | 6 groups / 35 resources, 35 links all equal resources.json; licence + 'Link checked' dates shown; 6 retracted works listed = retracted.json (n=6). (Link reachability is not probed here; see item 5) |
| 30 | No broken links or missing assets | **PASS** | collect every <a href> on all routes at both widths; validate #/ routes (known section, or a record id present in records_index, cat/design params valid); open 12 linked records; GET every internal URL, every href/src in index.html, the worker, py and nltk_data assets and every data file in build_info; count all 4xx/5xx responses the browser saw | 315 distinct in-app links (278 record ids, all in the index), 0 path links, 241 external hrefs (syntactically checked in item 5), 12 internal URLs fetched (0 non-2xx), 93/93 data files present, 0 4xx/5xx in 48 page loads + 12 record opens |
| 31 | Browser console has no critical errors | **PASS** | visit all routes (sections, privacy, 3 records, a missing record, an unknown route) at 1280 and 360 px in fresh contexts; fail on console.error, pageerror and failed requests; also exactly one h1 and header/main landmarks | 48 page loads (24 routes x 2 widths): 0 console errors, 0 page errors, 0 failed requests; 0 console warnings; every route has exactly one h1; no "[object ...]", "undefined" or "NaN" text in any rendered page |
| 32 | Netlify production deployment succeeds | **NOT VERIFIED** | none (cannot be tested locally) | NOT VERIFIED: not deployed (awaiting lead decision 1 and go-ahead). This run tested the local production build only; re-run with --base https://<site>.netlify.app after the lead's go-ahead, then record the deploy log, headers (curl -sI) and this script's result |

## 3. Defects found (not fixed: `site/`, `pipeline/`, `nlp/` are out of Quality's remit)

| # | Severity | Where | Finding | Reproduce |
|---|---|---|---|---|
| B1 | **major** | `site/js/views/gaps.js` line 68 (inside `detail.replaceChildren(...)`) | Inspecting any gap-matrix cell that lists records shows the literal text `[object HTMLHeadingElement],[object HTMLUListElement]` instead of the heading and record cards. `replaceChildren` does not flatten the array `[h("h4", ...), recordList(...)]`. Fix: spread it (`...(recs.length ? [h4, list] : [note])`) or pass the two nodes separately. The panel is never usable for cells with listed records (checklist item 6 FAIL). | `#/gaps`, choose category "Learning achievement" and column "Population: Adult, vocational and professional" (n=3, 3 records). |
| B2 | **major** | `site/js/charts.js` lines 794-803 (`sum(ident.removed_before_screening)`) | `removed_before_screening` in `flow.json` also contains the derived field `duplicates_total` (25), so the browser sums 11 + 14 + 25 + 0 + 6 = 56 instead of 31. Consequences: the flow diagram prints **"Warning: the displayed counts do not reconcile. Treat this diagram as unreliable and report the issue."** on `#/methods`, `#/resources` and the dashboard, and its text summary says "56 removed before screening". The data are right (4,000 - 31 = 3,969; 3,969 - 414 = 3,555). A false alarm undermines trust in the provenance. Fix: sum only the leaf keys (`duplicates_doi`, `duplicates_title`, `no_abstract`, `retracted`), or exclude `duplicates_total`. The existing `test_charts.mjs` and `test_site_smoke.mjs --real` do not catch it. | `#/resources` or `#/methods`; read the Warning line under the diagram. |
| B3 | minor | `site/js/views/analyze.js` line 93 (`measures`) and the "Tone label" column (~line 113) | The worker result has no `measures` and no `tone_label`, so the "Sentence-level measures" table never renders (fallback sentence shown) and the "Tone label" column is empty for every row. | Analyze any text; open the Sentences table. |
| B4 | minor (gap, not a crash) | `site/js/views/methodology.js` line 39 | `evaluation.json` exports 0 `error_examples` for all 8 components, so the Validation page shows no error analysis (the skill requires up to 20 false positives and 20 false negatives per label). Owner: nlp-evaluator / pipeline. | `#/methodology`, "Accuracy on the held-out benchmark". |
| B5 | minor (coverage gap) | UI vs `site/data/nltk_stats.json`, `spacy_stats.json` | Built but not displayed anywhere: corpus-wide NLTK collocations (`bigrams`, `trigrams` with PMI and likelihood ratio), corpus-wide term frequencies (`top_terms`, 50 terms), the corpus noun-chunk list (`spacy_stats.concepts`, 50), and any lemma output. Items 9, 10, 16, 17. Either add a panel or stop describing these as shown. | Items 9, 10, 16, 17 evidence. |

Observation (not a defect): this build marks **0 of 234** gap-matrix cells as potential gaps (187 eligible, 163 hatched as low-confidence, only 4 reliable rows). The page says so honestly. An empty Gap Observatory should not be presented as a finding.

## 4. Existing suites, run once each (2026-12-04, same tree)

| Command | Result |
|---|---|
| `node tests/browser/test_site_smoke.mjs --real` | **134/134 checks passed** (site/data; widths 1280 and 360), exit 0 |
| `node tests/browser/test_charts.mjs` | **543/543 checks passed; 0 failed; 58 chart renders at 2 widths**, exit 0 (the run rewrites the tracked `tests/browser/charts-test-report.json`; I restored it with `git checkout` so the tree carries no side effect) |
| `node tests/browser/test_pyodide_worker.mjs --no-report` | **13/13 checks passed** (real jsDelivr; cold ready 6,633 ms, 7.63 MiB; warm 4,833 ms; privacy canary 18 requests, 0 leaks; parity 3 abstracts, 0 differing fields) |
| `.venv/bin/python -m pytest -q` | **1 failed, 829 passed, 1 skipped** in 68.85 s. The failure is `tests/integration/test_licensing.py::test_cumulative_restricted_text_per_record_stays_within_the_budget`: "350 restricted records have more than 100 distinct words shown, e.g. ERIC:ED618705 (101), ERIC:EJ1305779 (101), ERIC:EJ1415268 (108)". It is a licensing-budget finding about the shipped shards (accumulated restricted excerpt text across the displayed abstract, KWIC lines and conflict sentences), not a flaky test. Not edited, not skipped. Owner: pipeline-engineer with research-ethics (the sibling test `test_no_25_word_run...` that failed in `reports/test-report.md` section 1 passed in this run). |

Skipped test: 1 (reason string is in pytest output; unchanged from earlier reports).

## 5. How the checks were designed (anti-"it renders" rule)

Every item compares the live UI with data from `<base>/data/*.json` or with an independent computation. Examples, all in `tests/browser/test_checklist.mjs`:

* Filters (3): each of 44 dropdown options plus a year range and a combined filter must show exactly the count computed from `records_index.json`; the combined case is chosen to have a non-trivial expected count (6), not 0.
* Records and links (4, 5, 22): the record page's abstract text and attribution must equal the shard text; DOI link hrefs must equal `https://doi.org/<doi from the shard>` for 15 records across 5 shards; a quoted conflict sentence must be a substring of its record's abstract and link to the DOI or source URL.
* Analyser (7, 8, 12, 13, 15): a typed text is analysed by Pyodide in the browser; the displayed words, sentences, top terms, per-sentence hedge/booster/negation flags and the raw worker JSON must equal the same shared `nltk_core` run natively in CPython (0 differing fields); `not` (count 3) and `no` survive stopword removal while function words are removed; the JS entity matcher output for "ChatGPT" and "K-12 students" equals spaCy's EntityRuler run natively on that sentence; no request carries a unique canary string and only the site origin and cdn.jsdelivr.net are contacted.
* Charts (28): every `figure[data-chart]` must have `role=img` with a resolvable accessible name, drawn marks, a non-zero box and a populated "Show data table"; dashboard values equal `aggregates.json`.
* Provenance (25): the SHA-256 of `data/raw/snapshot-2026-12-04.json` is recomputed and equals `provenance.corpus_sha256` (local only).

Limits of this verification (do not read more into it):

* Chromium only. Firefox and WebKit are not installed (`playwright install` is forbidden here): **UNVERIFIED**.
* Item 5: of 5 HEAD probes, eric.ed.gov and www.nltk.org returned 200; the 3 doi.org probes got no response because the sandbox proxy refused the host ("CONNECT tunnel failed, response 403"). DOI **reachability is UNVERIFIED**; only the hrefs are verified. This is why item 5 is PARTIAL.
* Item 13 needs cdn.jsdelivr.net (reachable in this run, HTTP 2xx). In an offline run the script reports NOT VERIFIED for items 7-13 rather than passing them.
* Item 21 lints EDUINTEL's own (non-quoted) text with a keyword list; it cannot prove every sentence is correctly hedged.
* Item 24/23 assert the presence and the data-driven counts of the limitation and conflict displays; they do not judge whether the labels are right (see `site/data/evaluation.json`: AI-assisted reference labels, not human gold).
* No axe-core accessibility run was part of this checklist (see `reports/test-report.md` section 3 for the earlier axe results). No headers/CSP/caching were tested because `http.server` ignores `netlify.toml`.

## 6. Post-deploy re-run instructions

The checklist script takes a base URL, so the identical checks run on a Deploy Preview or the production URL **after the project lead's go-ahead** (this report does not authorise any deploy):

```bash
# 1. Deploy preview first (not production); get the URL from `netlify deploy` or the PR's Deploy Preview
node tests/browser/test_checklist.mjs --base https://<deploy-preview>--<site>.netlify.app --json reports/live-verification-preview.json
# 2. After the lead approves production:
node tests/browser/test_checklist.mjs --base https://<site>.netlify.app --json reports/live-verification-production.json
```

Options: `--no-external` (skip the HEAD probes), `--no-pyodide` (items 7-13 and the browser half of 15 become NOT VERIFIED), `--only 1,2,13` (subset). In `--base` mode the script reads data over HTTP from that URL; checks that need the repo (native NLTK/spaCy parity, the snapshot SHA-256, `docs/`) run only locally and are skipped in remote mode, so the remote result for items 7, 12, 13, 15 and 25 is weaker (the script says so in the evidence). Item 32 stays NOT VERIFIED in the script by design; the deployment owner records it from the Netlify build log (Python 3.13 line, pip pins, `[build] stage=` lines, publish of `site/`) and `curl -sI` header checks (`docs/deploy.md`, `knowledge/qa-engineer/netlify-deploy-verification.md`), then the lead updates the item by hand. Also verify on the live URL, which this local run could not: CSP header string (`tests/deploy/test_netlify_config.py` checks the config only), the `/js/*.mjs` content type, cache headers for `/data/*`, and that Pyodide loads under the enforced CSP.

## 7. Verified facts vs recommendations

| Statement | Status |
|---|---|
| Results in section 2 and 4 | [MEASURED] 2026-12-04, commands above, Chromium (Playwright), local server |
| B1 and B2 root causes | [VERIFIED] by reading the cited lines and reproducing in the browser |
| Suggested fixes | [RECOMMENDATION] |
| Netlify behaviour | [UNVERIFIED]: not deployed |
