# EDUINTEL: Final Project Report

**EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform**

Report date: 2026-12-04. Author: Atlas (orchestrator), integrating the handoffs of the 18-agent team.

**Build described:** `site/data` built 2026-12-04T08:08:44Z from snapshot `data/raw/snapshot-2026-12-04.json` (corpus sha256 `9a35ead3…`).

**Sources of numbers:** every number below is read from `site/data/*.json` or from the report named next to it. `reports/integration-log.md` records who measured what, and the independent re-runs.

> **Scope statement.** EDUINTEL is a *descriptive research map* of one dated, sampled corpus. It is not a systematic review, not PRISMA-compliant, not a meta-analysis, and not a verdict on whether any AI intervention works. Counts describe *this corpus*. All benchmark labels are **AI-assisted reference labels, not human gold**.

---

## 1. Features completed

A static site (publish directory `site/`) with 18 sections, served from hash routes and backed by 94 schema-validated JSON files.

| # | Section | What it shows | Method label shown |
|---|---|---|---|
| 1 | Executive dashboard | Corpus counts, the categories (with an "Unclassified" bar), designs, sources and years | NLTK + spaCy, rule-based classifier |
| 2 | Research explorer | Filters (category, design, population, source, type, year), title search, URL-stored state, per-record pages | rule-based classifier |
| 3 | Evidence intelligence | Evidence profiles by category, conflicting-direction sentences, the "population not stated" column | rule-based classifier |
| 4–10 | Thematic observatories | Profiles, trends, top entities, conflicts and thin-evidence notices for 7 themes: learning outcomes, AI tutoring, critical thinking, teachers, equity, ethics, academic integrity | NLTK + spaCy, rule-based classifier |
| 11 | Research methods | Study-design distribution and confidence; sample-size bands | rule-based classifier |
| 12 | Trends | Shares over time, with partial-year marking and min-N suppression; the "seeded sample, not a census" caveat | NLTK, rule-based classifier |
| 13 | Researchers & institutions | Alphabetical, privacy-safe lists. Author search returns works only. No counts, no rankings (ADR-0005) | source metadata |
| 14 | Knowledge graph | Entity co-occurrence ego networks (104 nodes, 1,119 edges), each edge traceable to records; "co-occurrence is not causation" | spaCy |
| 15 | Research gap observatory | Two "apparent gaps in this corpus" grids, cell inspector, future-work sentences (305) | rule-based classifier |
| 16 | Analyze your own research | NLTK 3.9.4 running in Pyodide 314.0.8 in a module Web Worker, plus the exported EntityRuler patterns in a labelled JS matcher. Text never leaves the browser | computed in your browser |
| 17 | NLP methodology & validation | Versions, benchmark results (3 counted runs), displaCy samples, KWIC panel, PRISMA-*style* flow, selection limitations, retracted works | NLTK, spaCy |
| 18 | Resources | Verified links, licences and attribution strings | — |

Cross-cutting features:
- **Record pages:** attribution and a source link on every abstract; restricted abstracts as ≤ 100-word excerpts; a sentence-role table; NLTK cues with a scope caption; entities; similar records.
- **Licensing:** no bulk export; a takedown list (`data/metadata/takedowns.json`).
- **Privacy:** an enforced CSP; no analytics or cookies; a privacy notice.
- **Accessibility:** WCAG 2.2 AA intent; data-table fallbacks for every chart; layout works at 360 px width.

## 2. Dataset sources and actual record counts

Sources: **OpenAlex** (CC0 metadata; primary) and **ERIC** (IES; supplement). Both were acquired once by `python -m pipeline.acquisition` on 2026-12-04; that script never runs on Netlify. Abstracts are kept in a git-ignored local file, because they may be copyrighted. See `reports/dataset-report.md` and `docs/data-licensing.md`.

### Record flow (from `site/data/flow.json`; all 6 arithmetic checks pass)

| Stage | Count |
|---|---|
| Identified | 4,000 (OpenAlex 3,000 of 28,725 reported; ERIC 1,000 of 11,549 reported) |
| Removed before screening | 25 duplicates (11 by DOI, 14 by title) and 6 retracted works |
| Screened | 3,969 |
| Acquisition metadata rules | −167 (47 abstracts under 50 words, 115 ERIC non-article document types, 5 non-English by metadata) → 3,802 in the snapshot |
| Build-time language check, rule A: script | −36 (more than 50% non-Latin letters; Hangul 24, Arabic 7, Cyrillic 5) |
| Build-time language check, rule B: function words | −47 (English function-word ratio < 0.05) |
| Build-time AI-relevance screening (ERIC only) | −164 (84 with no AI term, 80 with AI only in passing) |
| Takedowns | −0 |
| **Records in the map** | **3,555** (OpenAlex 2,862; ERIC 693) |

The two language rules were added in Phase 10. Scholar noticed an NMF topic made of Indonesian function words; Atlas measured the cause, and Meta's audit found the non-Latin-script cases. OpenAlex's language metadata was wrong for all 83 of these records.

### Corpus shape

- **Years:** heavily recent. 2015–2017 contribute 6, 10 and 7 records; 2025 has 1,056 and the partial year 2026 has 1,436. This follows OpenAlex sampling fractions (`reports/dataset-report.md` §3), not the true volume of research.
- **NLP coverage:** 30,072 spaCy sentences; 51,131 entity mentions.
- **No category:** 1,004 records (28.2%).
- **No study design:** 632 records are unclassified.

## 3. NLTK implementation

Owner: Lex. Details in `docs/nlp-nltk.md`.

- **Versions and data:** NLTK 3.9.4 at build time and in the browser. NLTK data is shipped as checksummed zips in `site/nltk_data/`; `nltk.download()` is never called in the browser.
- **Build-time layer** (`nlp/nltk_layer.py`, `nlp/nltk_core.py`):
  - punkt_tab tokenisation, aligned to spaCy sentence offsets (ADR-0002);
  - a negation-safe stoplist;
  - FreqDist and ConditionalFreqDist by year, with min-N suppression (2015–2017 are suppressed);
  - bigram and trigram collocations (likelihood ratio, with frequency and document floors);
  - KWIC concordances, filtered for licensing;
  - lexical diversity (TTR, MATTR, MTLD);
  - Hyland-informed hedge, booster and negation cues;
  - VADER **sentence-level** evaluative tone.
- **Measured on the final build:**
  - VADER sentence median 0.34 (n = 30,072); positive share 0.6146;
  - 2,892 hedged, 1,780 boosted and 1,344 negated sentences;
  - top bigram "artificial intelligence" (4,580 occurrences, 2,723 records).
- **VADER is never used as evidence.** It is labelled exploratory everywhere. The whole-abstract compound is never exported: on these abstracts it saturates, with a median of 0.959 and 74.4% of values above |0.9|.
- **In the browser** (`site/py/live_nltk.py`, `site/js/pyodide-worker.mjs`):
  - Pyodide cold load 5.2 s; 7.63 MiB downloaded on first visit (`reports/test-report.md`, `reports/pyodide-performance.md`);
  - build/browser parity: 0 differing fields.
- **Phase 10 fixes:**
  - the min-N suppression on cue rates had been missing;
  - curly-apostrophe folding now restores "n't" negations.

## 4. spaCy implementation

Owner: Syntax. Details in `docs/nlp-spacy.md`.

- **Versions:** spaCy 3.8.18 with `en_core_web_sm` 3.8.0, **at build time only**. spaCy does not run in Pyodide.
- **EntityRuler before `ner`:** 818 patterns over 7 custom labels: AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK and DATASET. Each pattern carries a canonical id. The ruler accounts for 81.5% of emitted entities.
- **What else spaCy provides:**
  - sentence boundaries (spaCy owns them);
  - lemmas and noun chunks;
  - DependencyMatcher claim relations: 1,063 claims in 656 records, flagged as negated, hedged or attributed, and always "not evidence";
  - displaCy samples rendered at build time, with no inline styles, escaped, and synthetic samples labelled.
- **In the browser:** the patterns are exported to `site/data/entity_patterns.json`, and a JS matcher applies them, labelled as such.
- **Privacy guard:** no person names or `other_org` surface texts are published.
- **Throughput:** the spaCy stage took 33.6–35.5 s for 3,555 records (`n_process = 2`, one machine).

## 5. Advanced analytical methods

All are built in `nlp/advanced/` and `nlp/classification/`, and labelled on the site.

- **Rule-based classifiers:**
  - 18-category taxonomy v1.0 (multi-label, with confidence and abstention);
  - study design (design_rules v1.0: 15 labels plus *unclassified*);
  - populations;
  - sentence roles and finding direction (claim_cues v1.0.1).
- **Evidence profiles per category:** counts by design, design group, sample-size band, direction, year and label confidence, plus reporting cues. There is **no single evidence score**, and minimum-N rules hide small cells.
- **Conflicts:** 26 groups of sentences worded in different directions within a category × population. They are shown with citations and DOI links, and framed as reported differences, not settled contradictions.
- **Gap matrix:** category × population and category × design-group grids.
  - 187 cells are eligible. 4 meet the count rule, but all 4 are hatched as low-confidence, so **0 are flagged**.
  - That result is a measurement of this corpus and these thresholds, not a finding about the literature.
- **Future work:** 305 future-work sentences were harvested, as potential research directions.
- **Topics and text statistics:**
  - TF-IDF distinctive terms;
  - NMF topics: k = 10, chosen by stability (0.867); exploratory;
  - TF-IDF similarity for "similar records";
  - trends.
- **Knowledge graph:** an entity co-occurrence graph (NPMI, minimum support 5), with ego networks.
- **Determinism:** builds in separate processes are byte-identical except `build_info.json`.

## 6. Evaluation metrics and measured results

Owner: Validation. Details in `reports/nlp-evaluation.md` and `reports/annotation-agreement.md`.

### How the benchmark was built

- **Benchmark:** 80 abstracts drawn from the benchmark split (hash buckets 6–9), frozen (`FROZEN.json`) and disjoint from the development split.
- **Labels:** two independent AI-assisted annotation passes against frozen guidelines (v1.1). The passes agreed closely:

  | Component | Agreement between passes |
  |---|---|
  | Entities | exact-span F1 0.904 |
  | Study design | kappa 0.833 |
  | Taxonomy | macro kappa 0.764 |
  | Sentence roles | kappa 0.924 |
  | Direction | kappa 0.840 |

- **Adjudication:** 670 disagreements were adjudicated. The adjudicator also wrote pass A and sided with it in 75.3% of decisions; this is disclosed.
- **Human check:** no human has checked any label (spot-check n = 0). That is lead decision 8.

### Counted runs (RUNS.json)

There were 3 counted runs, none used for tuning. Run 2 added a scorer fix and the spec fixes. Run 3 followed when 2 benchmark records left the map under the English criterion.

Final results are from run 3, on all 80 records. The 4 records with no prediction count as misses.

| Component | Result | 95% CI (bootstrap) |
|---|---|---|
| Entities (exact span) | P 0.722, R 0.494, **F1 0.587** (1,440 gold spans) | F1 0.539–0.632 |
| Study design | **accuracy 0.5625**, macro-F1 0.431 | accuracy 0.45–0.675 |
| Taxonomy | **micro-F1 0.560**, macro-F1 0.490 | 0.470–0.638 |
| Sentence roles | **accuracy 0.443** (673 sentences), macro-F1 0.337 | 0.393–0.492 |
| Hedges | **F1 0.612** (P 0.867, R 0.473) | 0.468–0.740 |
| Negation | **F1 0.647** (P 0.550, R 0.786) | 0.400–0.810 |
| Boosters, causal language, finding direction | **not yet evaluated** | — |

A secondary table, declared before scoring, covers the 76 records still in the map: entities F1 0.602, design accuracy 0.592, taxonomy 0.588, roles 0.466.

**Interpretation.** These are modest scores. The main failure modes, from the development-split error analysis, are:
- missed bare group nouns and acronyms (entity recall 0.49);
- the sentence-role fallback to *background*;
- no design cue for conceptual and position papers.

Every count on the site inherits this uncertainty, and the site says so.

**Component checks outside the benchmark:**
- 0 sentence-offset mismatches across all records;
- build/browser parity confirmed;
- published OntoNotes accuracy is **not** assumed to apply to abstracts.

## 7. Known limitations

1. **Sample, not census.** 4,000 records were drawn from over 40,000 reported hits, with year-dependent sampling fractions. Recent years dominate.
2. **English only.** The build-time language rules are heuristics, not a language identifier. Research in other languages is under-represented.
3. **Different screening by source.** The AI-relevance rules were applied to ERIC only. An Atlas audit found they would fail just 5 of 2,862 OpenAlex records (0.17%), so the asymmetry is small, but it exists.
4. **Known dedup errors, deferred to the next snapshot** (`docs/methodology.md` §15): one wrong merge of three distinct works (2 records lost), one Figshare copy kept as a duplicate (1 extra), and one record with placeholder metadata.
5. **Modest classifier accuracy** (§6) on AI-assisted reference labels, with no human gold.
6. **Untested components.** Direction, causal-wording and booster outputs are not benchmarked. Profile counts do not link to filtered record lists (accepted limitation P10-12; disclosed on the page).
7. **Conflict grouping.** Conflicts are grouped by category × population, not by outcome, so opposing sentences may concern different effects.
8. **Gap matrix.** 0 flagged cells. Rows are reliable for only 4 of 18 categories. Any gap is *potential* and needs human verification.
9. **Licensing-limited views.** Restricted abstracts are shown as excerpts, and licensing filters withhold some KWIC lines.
10. **Licensing threshold set after a failure.** The cumulative excerpt test uses a 20-word window, with titles excluded (lead decision 9). An earlier 8-word version flagged 350 records, mostly through shared stock phrases; that figure is disclosed in `docs/data-licensing.md` §2.4.
11. **Browsers tested.** Firefox and Safari (WebKit) are untested. No human screen-reader pass has been done.

## 8. Testing results

Final frozen-tree run on 2026-12-04, with no agents editing (`reports/integration-log.md`).

| Suite | Result |
|---|---|
| `pytest -q`: unit, integration, schema, benchmarks, deploy | **844 passed, 0 failed, 1 skipped** (after lead decision 9 and ADR-0007). The skip is the ADR-0004 guard that refuses benchmark scoring outside a release run. |
| `node tests/browser/test_site_smoke.mjs` (fixtures) | **137/137** |
| `node tests/browser/test_site_smoke.mjs --real` (built data) | **137/137** |
| `node tests/browser/test_checklist.mjs --base https://nlpfinal-eduintel.netlify.app` (live) | **29 PASS, 2 PARTIAL, 0 FAIL**; item 32 confirmed through the Netlify API |
| `node tests/browser/test_charts.mjs` | **543/543** |
| `node tests/browser/test_pyodide_worker.mjs` | **13/13**, including a privacy canary (the text never appears in any request) and CSP behaviour |
| `node tests/js/test_pattern_matcher.mjs` | **10 passed** |
| `scripts/team/validate_team.py` | **65/65** |

Further checks from Quality's Phase 9 report (`reports/test-report.md`) and the Phase 10 browser re-checks:
- **Accessibility:** axe-core found 0 violations on 19 routes × 2 widths, after the Phase 10 fixes. This is Interface's run; it was not repeated in the frozen-tree run.
- **Privacy canary:** 29 requests, only self and jsDelivr, GET only.
- **Determinism:** byte-identical double builds.

**Not run:**
- Firefox or WebKit (not installed);
- a human screen-reader pass;
- (since done) the live-site checklist: 29 PASS, 2 PARTIAL, 0 FAIL on the production URL (`reports/live-verification.md`).

**Test integrity (CLAUDE.md §8).** Meta audited every edit to test files: all were stricter or neutral, and no skip or xfail was added to get green. Two weakening edits proposed by agents were blocked by the permission system, and Atlas did not apply them on the agents' behalf.

## 9. Deployment details

- **Configuration** (`netlify.toml`, `docs/deploy.md`):
  - build `python -m pipeline.build`; publish `site/`; `PYTHON_VERSION = "3.13"`;
  - no Functions;
  - an enforced CSP on `/*`, measured in Chromium, which also covers the Pyodide module worker;
  - `.mjs` served as `text/javascript` with revalidating cache.
  - `tests/deploy`: 23 passed.
- **Build cost:** 194.8 s in-process, peak memory about 1.65 GiB (1,690 MiB). Output is 18.3 MB (4.15 MB gzip), against a 25 MB budget. `EDUINTEL_N_PROCESS` can lower memory use.
- **Status: LIVE at https://nlpfinal-eduintel.netlify.app.** The production deploy of `main` was verified on 2026-12-04 through the Netlify API (state ready, context production, commit `0210781`).
- **Deploy route (ADR-0007, lead decision 1):** the NLP build runs locally, because the copyrighted abstracts file is never committed. The generated `site/data` is committed, and Netlify runs `python -m pipeline.verify`, an offline check of schemas, sizes, provenance and licensing rules, before publishing.
- **Live verification:** the 32-item checklist on the live URL gives 29 PASS, 2 PARTIAL, 0 FAIL. Live headers are correct. Netlify's injected badge script, which our CSP blocked, was turned off in the site settings, without loosening the CSP (`reports/live-verification.md`).
- **Runtime:** static files only. No Python runs at request time.

## 10. Future research opportunities

1. **Human-validated benchmark.** Have human annotators label, or spot-check, the 80-record benchmark. Report human–system and human–AI agreement. This is the most important next step for the evaluation's credibility.
2. **Outcome-level evidence mapping.** Group conflicting findings by measured outcome and population. Link every profile count to its records (P10-12).
3. **Multilingual coverage.** Add a real language identifier and multilingual pipelines, so non-English AI-in-education research (for example Korean, Arabic and Indonesian, all present in the raw sample) is mapped rather than excluded.
4. **Full-population acquisition** instead of a seeded sample, with a re-run deduplication that fixes the known errors.
5. **Benchmarks for the untested components:** direction, causal-language and booster detection.
6. **Human verification of the 4 count-rule gap cells**, with targeted searches.
7. **Longitudinal tracking** of the corpus with dated snapshots, to study how the field's designs and claims change.

## What the application cannot establish

A polished dashboard can make weak evidence look stronger than it is, so these limits are stated plainly.

- **Whether any AI intervention works.** EDUINTEL counts what abstracts *say*, classified by rules with modest accuracy (§6). Direction counts are not vote counts. Positive wording is shaped by publication bias and spin. Only 15 records are classified as randomised controlled trials.
- **Coverage of the field.**
  - The corpus is a seeded, English-only, two-source sample, weighted towards 2025–2026.
  - Absence from the map is not absence from the literature.
  - Known-item recall per category has never been measured.
- **Correct labels for any single record.** Entity recall is about 0.49, design accuracy about 0.56, and role accuracy about 0.44, all measured against AI-assisted reference labels. Individual record labels should be checked against the source.
- **Causation from co-occurrence or dependency relations.** Graph edges and extracted claims describe wording, not effects.
- **Proven research gaps.** An empty or low cell is a *potential* gap requiring human verification. Under the spec thresholds, 0 cells are flagged.
- **Systematic-review conclusions.**
  - EDUINTEL has no protocol registration, no full-text screening, no risk-of-bias assessment and no GRADE certainty rating.
  - It is not PRISMA-compliant, and the flow diagram only *borrows* the PRISMA 2020 layout.
  - It is a research map that can help plan a systematic review, not replace one.

## Lead decisions (all approved 2026-12-04)

Recorded in `reports/lead-decisions.md`:

1. **Deploy route (c1), ADR-0007:** done, and the site is live.
2. **Licences:** MIT (code) and CC BY 4.0 (data and documents).
3. **Takedowns:** via GitHub Issues.
4. **CLAUDE.md edits:** applied (together with item 10).
5. **Production deploy:** done.
6. **Third-party re-adjudication of 60 of the 670 adjudication decisions:** kit prepared, **awaiting a human reviewer** (together with item 8).
7. **Dev-branch history:** rewritten, with no abstract text remaining in any commit.
9. **Licensing test:** 20-word window with titles excluded; 0 records over budget.

## Sources

Web sources and API checks were verified on 2026-12-03/04 unless noted.

**Software and documentation**
- NLTK 3.9.4: https://www.nltk.org/ (`docs/nltk-research.md`).
- spaCy 3.8 and `en_core_web_sm` 3.8.0: https://spacy.io/ (`docs/spacy-research.md`).
- Pyodide 314.0.8: https://pyodide.org/ (`docs/browser-analysis.md`).
- Netlify build and headers documentation: https://docs.netlify.com/ (`docs/deploy.md`).

**Data sources**
- OpenAlex API and CC0 licence: https://docs.openalex.org/.
- ERIC API (Institute of Education Sciences): https://eric.ed.gov/ (`docs/academic-datasets.md`, `docs/data-licensing.md`).

**Methods literature** (DOIs verified via the OpenAlex API on 2026-12-04)
- Hutto, C. J., & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. *ICWSM*. doi:10.1609/icwsm.v8i1.14550
- Page, M. J., et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ*. doi:10.1136/bmj.n71
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*. doi:10.1177/001316446002000104
- Further sources, each with a verification date, are listed in `docs/README.md` (research documents), `reports/research-analysis.md` and `data/metadata/resources.json`.

**Project measurements**
- `site/data/*.json` (build 2026-12-04T08:08:44Z) and the reports in `reports/`.
