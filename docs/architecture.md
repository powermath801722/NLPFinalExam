# EDUINTEL implementation architecture

**Owner:** Architect (`software-architect`) · **Status:** implementation-level description, 2026-12-04 · **Defers to:** [technical-recommendations.md](technical-recommendations.md) (architecture of record) and the ADRs in [adr/](adr/README.md). When this file and an ADR disagree, the ADR wins (ADR-0001 §5).

## 1. Question

Which modules, build stages, files and browser rules turn the fixed architecture (Python only at Netlify build time, static files at runtime, NLTK in Pyodide, no spaCy in the browser) into something 18 agents can implement in parallel against stable contracts?

Fixed premises [VERIFIED in the cited docs]:
* Python runs only at build time on Netlify. Functions are TS/JS/Go only (`netlify-architecture.md` §2.1).
* Pyodide 314.0.8 runs nltk 3.9.4 and needs a module worker. spaCy is unavailable there (`netlify-architecture.md` §2.4–2.5).
* The layout is flat: `site/data/<name>.json` plus `records/` shards, with no `immutable` caching (ADR-0001).
* spaCy owns sentence offsets (ADR-0002).

## 2. Module map

Dependency direction: `pipeline → nlp`, never the reverse. `nlp/` does no file or network I/O. `site/js` reads only `/data/*`, `/nltk_data/*`, `/py/*` and the pinned jsDelivr Pyodide URL (`knowledge/software-architect/module-boundaries.md`, ADR-0004).

| Path | Implementing owner | Responsibility | Inputs → outputs |
|---|---|---|---|
| `pipeline/acquisition/` | Curator | Developer-run OpenAlex/ERIC acquisition, dedup, retraction removal. **Never imported by the build.** | APIs → `data/raw/snapshot-YYYY-MM-DD.json`, `data/metadata/{manifest,dedup_log,flow_counts}.json` |
| `pipeline/build.py` | Pipeline | Single entry point `python -m pipeline.build`. Runs the stages in §3, logs `[build] stage=… n=… seconds=…` and exits non-zero on failure | committed files → `site/data/`, `site/nltk_data/`, `site/py/nltk_core.py` |
| `pipeline/export/` | Pipeline | Assembles envelopes, validates against `schemas/`, enforces budgets, writes JSON deterministically, sets shard size (`RECORDS_PER_SHARD = 50`), copies NLTK zips and `nlp/nltk_core.py`, writes `build_info.json` last | in-memory results → files |
| `nlp/nltk_core.py` | Lex | Pure NLTK functions shared with the browser: stdlib, `nltk` and `regex` only; runs on CPython 3.13 and 3.14 | text, offsets, lexicons → dicts |
| `nlp/nltk_layer.py` | Lex | Corpus NLTK layer over spaCy sentence offsets: FreqDist/CFD, collocations, lexical diversity, VADER per sentence, hedge/booster/negation | records + offsets → per-record `nltk` block, sentence flags, `nltk_stats` |
| `nlp/spacy_layer.py` | Syntax | Loads `en_core_web_sm` once, EntityRuler before `ner` (LOWER, canonical ids), `nlp.pipe`; sentences, entities, POS, noun chunks, DependencyMatcher claims, displaCy samples, pattern export | texts → offsets, entities, concepts, claims, `spacy_stats`, `entity_patterns` |
| `nlp/patterns/` | Syntax | `entity_patterns.jsonl`, `concepts.json` (display names) | data files |
| `nlp/lexicons/` | Lex | Hedge/booster/negator lexicons, stoplists (versioned JSON) | data files |
| `nlp/classification/` | Pipeline (specs: Scholar, Method, Evidence) | Taxonomy categories, study design, populations, sentence roles, directions, verb class, sample size, from `data/metadata/{taxonomy,design_rules,claim_cues}.json` | spaCy/NLTK features → labels plus cue spans |
| `nlp/advanced/` | Pipeline (`graph.py`: Graph) | `tfidf.py`, `topics.py` (NMF, `random_state=0`), `similarity.py`, `trends.py`, `gaps.py`, `evidence.py` (profiles, conflicts), `graph.py` | classified records → aggregates |
| `nlp/evaluation/` | Validation | Scores against `data/annotations/benchmark/` (frozen, ADR-0004) | predictions + gold → `evaluation` |
| `schemas/` | Architect | One draft 2020-12 schema per file (ADR-0006) | — |
| `site/index.html`, `site/css/` | Interface | Single page, hash routing (`knowledge/frontend-engineer/hash-routing.md`); no inline scripts or styles | — |
| `site/js/app.js`, `site/js/router.js`, `site/js/data.js` | Interface | Boot, routing, `loadJSON()` cache, `rowsToObjects()` | `/data/*` |
| `site/js/views/*.js` | Interface | One module per view (§5) | `/data/*` |
| `site/js/charts.js` | Visual | SVG charts (no inline `style` attributes; classes or presentation attributes only) | arrays from views |
| `site/js/pyodide-worker.mjs` | Pyodide | Module worker: Pyodide 314.0.8 from jsDelivr, `loadPackage("nltk")`, NLTK zips and `/py/*` into the FS, runs `live_nltk.py` | ADR-0002 messages |
| `site/js/pattern-matcher.js` | Pyodide (port of `.claude/skills/entity-ruler-patterns/js-matcher-reference.mjs`) | JS matcher over `entity_patterns.json`, main thread. Labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model" | text → spans |
| `site/py/live_nltk.py`, `site/py/nltk_core.py` (a copy written by the build) | Pyodide / Pipeline | Browser-side wrapper over the shared NLTK core | text + lexicons → `live_result` |
| `tests/` | Quality (schema tests: Architect) | `unit/`, `integration/` (mini snapshot end to end), `schema/`, `benchmarks/`, `browser/` (Playwright) | — |

## 3. Build stage order

`python -m pipeline.build` (exact Netlify command; `PYTHON_VERSION=3.13`). Each stage is a function with explicit inputs and outputs. Nothing calls the network (`python-build-pipelines` skill).

| # | Stage | Module | Inputs | Outputs (in memory unless a path is given) | Fails loudly when |
|---|---|---|---|---|---|
| 0 | preflight | `pipeline/build.py` | env, installed packages, `NLTK_DATA` | version map for `build_info` | Python ≠ 3.13.x; `nltk` ≠ 3.9.4; spaCy ≠ 3.8.x; `en_core_web_sm` ≠ 3.8.0; NLTK packages missing; snapshot missing |
| 1 | load | `pipeline/build.py` | `data/raw/snapshot-*.json` (metadata), `data/raw/abstracts-<snapshot-id>.json` (third-party text, segregated per `docs/data-licensing.md`), `data/metadata/manifest.json`, `flow_counts.json`, specs including `licences.json` | records sorted by `record_id`, joined with abstracts and `abstract_rights_tier`; `corpus_sha256` | sha256 ≠ manifest `snapshot_sha256`; 0 records; spec missing a `version`; record without a rights tier |
| 2 | spacy | `nlp/spacy_layer.py` | abstracts, `nlp/patterns/` | sentences `[[start,end],…]` (ADR-0002), entities, POS counts, noun chunks, claims, displaCy samples, exported patterns | model or pattern file missing |
| 3 | nltk | `nlp/nltk_layer.py` + `nlp/nltk_core.py` | abstracts + stage-2 offsets, `nlp/lexicons/` | tokens, lexical diversity, sentence VADER, hedge/booster/negation flags and cue spans, FreqDist/CFD, collocations | offsets overlap or fall out of range |
| 4 | classify | `nlp/classification/` | stage 2–3 features, specs | categories, design (labels, primary, confidence, cues), populations, roles, directions, verb class, sample size | label not in its spec |
| 5 | advanced | `nlp/advanced/` | classified records | tfidf, topics, similarity (top 5), trends, gap cells, future work, evidence profiles, conflicts, graph | NMF/TF-IDF on fewer docs than `min_df` allows |
| 6 | evaluate | `nlp/evaluation/` | predictions on `data/annotations/benchmark/`, `FROZEN.json` | `evaluation` (status `not_yet_evaluated` when no benchmark yet) | benchmark hash ≠ `FROZEN.json`; dev/benchmark ids overlap |
| 7 | export | `pipeline/export/` | all of the above | every file in §4, `site/nltk_data/*.zip`, `site/py/nltk_core.py`, then `build_info.json` | any schema error (first 20 printed); any budget exceeded; NaN/Infinity; stale files from a previous schema; a sensitive-looking file in `site/` (`static-site-security.md` §3) |

Export rules:
* **Abstract display** (ADR-0006 §6).
  * Open tier: the full text.
  * Restricted tier: an excerpt of at most 100 words. Use the matched sentence(s) first, otherwise the opening sentences; cut at sentence boundaries, with an ellipsis if cut.
  * Re-base the offsets of `sentences`, `cues` and `entities` onto the displayed text, and drop spans outside it.
  * Enforce the 100-word budget per restricted record across all files (excerpt plus quoted sentences, claim fragments, KWIC lines, evaluation error excerpts and displaCy samples); drop quotations that would exceed it.
  * `source_url` is the DOI resolver, else an http(s) `landing_url`, else `https://openalex.org/<W id>` or `https://eric.ed.gov/?id=<ED/EJ id>`. 219 snapshot records need the last fallback [MEASURED 2026-12-04].
* **Writing:** delete and rewrite the owned output directories; `json.dump(obj, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` plus a final newline; floats rounded to 4 decimals; explicit tie-breakers in every sort. Two builds of the same snapshot must give byte-identical files, except `build_info.json`.

Validation (the same mechanism as `tests/schema/test_schemas.py`):

```python
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
schemas = {p.name: json.loads(p.read_text("utf-8")) for p in Path("schemas").glob("*.schema.json")}
registry = Registry().with_resources(
    (s["$id"], Resource.from_contents(s, default_specification=DRAFT202012)) for s in schemas.values())
validator = Draft202012Validator(schemas["records_index.schema.json"], registry=registry)
errors = list(validator.iter_errors(obj))          # fail the build if non-empty
budget = schemas["records_index.schema.json"]["x-eduintel"]["budget_bytes"]
```

`jsonschema` must be pinned in `requirements.txt` (Pipeline). The local `.venv` has 4.26.0 [MEASURED 2026-12-04].

## 4. Data files and their schemas

Every file uses the ADR-0001 envelope `{schema, schema_version, provenance, data}`, and `schema` is `"eduintel/<schema file stem>"`. Budgets are **raw bytes** and are also stored in each schema's `x-eduintel.budget_bytes`. Owner = content owner (Pipeline writes every file, ADR-0004).

| File in `site/data/` | Schema | Content owner | Budget (B) | Loaded |
|---|---|---|---:|---|
| `build_info.json` | `build_info.schema.json` | Pipeline | 50,000 | app start |
| `taxonomy.json` | `taxonomy.schema.json` | Scholar, Method, Evidence, Syntax | 200,000 | app start |
| `records_index.json` | `records_index.schema.json` | Pipeline | 1,500,000 | first view that lists records |
| `records/shard-NNN.json` | `records_shard.schema.json` | Pipeline (Lex, Syntax, Evidence, Method content) | 500,000 each | on opening a record |
| `aggregates.json` | `aggregates.schema.json` | Pipeline | 200,000 | dashboard, category views, methods |
| `trends.json` | `trends.schema.json` | Pipeline (Lex review) | 300,000 | trends, dashboard, category views |
| `nltk_stats.json` | `nltk_stats.schema.json` | Lex | 500,000 | methodology, trends, analyze |
| `spacy_stats.json` | `spacy_stats.schema.json` | Syntax | 600,000 | methodology |
| `entity_patterns.json` | `entity_patterns.schema.json` | Syntax | 300,000 | analyze |
| `lexicons.json` | `lexicons.schema.json` | Lex, Evidence, Method | 200,000 | analyze |
| `tfidf.json` | `tfidf.schema.json` | Pipeline (Lex review) | 200,000 | category views, trends |
| `topics.json` | `topics.schema.json` | Pipeline (Lex review) | 150,000 | dashboard, methodology |
| `graph.json` | `graph.schema.json` | Graph | 1,000,000 | knowledge graph |
| `evidence_profile.json` | `evidence_profile.schema.json` | Evidence | 200,000 | evidence landscape, category views |
| `conflicts.json` | `conflicts.schema.json` | Evidence | 1,000,000 | evidence landscape, category views |
| `gap_matrix.json` | `gap_matrix.schema.json` | Evidence | 500,000 | gap observatory |
| `future_work.json` | `future_work.schema.json` | Evidence | 1,500,000 | gap observatory, on demand |
| `flow.json` | `flow.schema.json` | Method (counts: Curator) | 50,000 | methods, methodology, dashboard |
| `institutions.json` | `institutions.schema.json` | Curator (policy: Ethics) | 1,000,000 | researchers and institutions |
| `author_index.json` | `author_index.schema.json` | Curator (policy: Ethics) | 1,500,000 | first author-search keystroke |
| `evaluation.json` | `evaluation.schema.json` | Validation | 500,000 | methodology |
| `resources.json` | `resources.schema.json` | Scholar (licences: Ethics) | 100,000 | resources |
| `retracted.json` | `retracted.schema.json` | Curator | 200,000 | methods, methodology |

Not a `site/data` file: `live_result.schema.json` is the worker result (ADR-0002). `_envelope.schema.json` holds the envelope and shared `$defs`.

**Total budget:** all of `site/data/` ≤ 25,000,000 B. Merges, splits and additions relative to the Step 6 brief (`similarity` → shards, `performance` → `build_info`, displaCy → `spacy_stats`, `author_index` split, `lexicons` added) are justified in ADR-0006.

### 4.1 Contract conventions (ADR-0006)

* **Ids.** `record_id` is exactly the snapshot id, matching `^(W[0-9]+|ERIC:E[DJ][0-9]+)$` (orchestrator decision, 2026-12-04); sentence refs are `W123#s4` / `ERIC:EJ123#s4`; entity, category, design, population and role ids are snake_case; entity labels are upper case. `PERSON` is never exported.
* **Row tables.** `records_index.data.records` and the shard arrays `sentences`, `cues` and `entities` are tuple rows. Their column names are in `data.columns`, which is a `const` in the schema. The front end converts them once with `rowsToObjects(columns, rows)`.
* **One field, one file.** List fields live only in the index. DOI, citation, abstract display and NLP detail live only in the shard. The record view joins the index row (found by `record_id`) with the shard record.
* **Abstract text.** It appears only as `abstract_display` (full text for the open tier; an excerpt of at most 100 words for the restricted tier) and as short quotations within the per-record budget. There is never a raw `abstract` field and never a bulk dump (`docs/data-licensing.md`).
* **Numbers.**
  * Shares are 0–1, never percent.
  * Counts are `n` or `n_*`.
  * Offsets are `[start, end)` into the cleaned `abstract.text`.
  * `null` means "not available" and comes with a stated reason in the schema description. NaN and Infinity are never written.
* **Captions travel with the data.** Examples:
  * graph: "co-occurrence in abstracts, not causation";
  * evidence profile: "Descriptive counts from abstracts. Not a quality or certainty rating.";
  * gap matrix: "Potential gap in this corpus, requiring human verification";
  * VADER: an exploratory caveat;
  * topics: "exploratory".
* **Versioning.**
  * Each schema states its current version in `x-eduintel.schema_version` and fixes the major in `schema_version`. On 2026-12-04, after the Phase 10 amendment, the following are at 1.1.0 (ADR-0006 §9):
    * `nltk_stats`, `evaluation`, `live_result`, `spacy_stats` and `entity_patterns`;
    * `build_info` (nested `nltk_data[].path`);
    * `records_index`, `records_shard`, `evidence_profile`, `conflicts` and `taxonomy` (direction `unclear`);
    * `gap_matrix` (per-cell `grid`, documented `"all"` sentinel);
    * `flow` (optional `screening.stages`);
    * `future_work` (`named_by_authors`, `named_cues`).

    At 1.2.0 (ADR-0006 §9, amendment 2): `evidence_profile` (n-band values, complete facets, cross tables, reporting cues; budget 200,000 B), `conflicts` (source links, `sides`), `gap_matrix` (`summary`) and `evaluation` (`spec_versions`).

    The rest are 1.0.0. In `spacy_stats`, `person` and `institution_subtypes` (including `other_org`) are counts only, and a displaCy sample may have `record_id: null` only when `synthetic: true`. In `entity_patterns`, `gates` (surface form → context key) requires `gate_contexts` (key → regex).
  * An optional field, or a tuple column appended at the end, is a minor bump. A rename, removal, reorder or type change is a major bump; all consumers are updated in the same change and announced in a handoff.
* **Provenance labels.** `provenance.generated_by` drives the panel label (CLAUDE.md §6): `NLTK`, `spaCy`, both (shown as "NLTK + spaCy"), `rule-based classifier`, `scikit-learn`, `source metadata`, `curated specification`, `benchmark scoring`. Live results are labelled "computed in your browser".

## 5. App sections → data files (18 sections plus the record view)

Views live in `site/js/views/`. "Start" means `build_info.json` and `taxonomy.json`, fetched once at boot (≈ 250 KB budget together).

| # | Section | View module | Files loaded on entry (besides start) | Loaded later, on demand |
|---|---|---|---|---|
| 1 | Executive Research Dashboard | `dashboard.js` | `aggregates`, `trends`, `flow`, `topics` | `records_index` (on a record link) |
| 2 | Research Explorer | `explorer.js` | `records_index` | `records/shard-NNN` (record opened) |
| 3 | Evidence Landscape | `evidence.js` | `evidence_profile`, `conflicts`, `aggregates` | `records_index`, shards (passage opened) |
| 4–10 | Learning Outcomes Observatory · AI Tutoring & Personalized Learning · Critical Thinking & Cognitive Outcomes · Teachers & Institutional Impact · Equity & Accessibility · Ethics, Privacy & Algorithmic Bias · Academic Integrity | `category.js` (one module, parameterised by the categories whose `taxonomy.categories[].view` matches) | `aggregates`, `trends`, `evidence_profile`, `conflicts`, `tfidf`, `records_index` | shards |
| 11 | Research Methodology Explorer | `methods.js` | `aggregates`, `flow`, `retracted`, `evidence_profile` | `records_index` |
| 12 | Temporal Research Trends | `trends.js` | `trends`, `tfidf`, `nltk_stats` | — |
| 13 | Researcher & Institution Explorer | `researchers.js` | `institutions`, `records_index` | `author_index` (first author-search keystroke) |
| 14 | Entity & Relationship Knowledge Graph | `graph.js` | `graph`, `records_index` | shards (edge evidence opened) |
| 15 | Research Gap Observatory | `gaps.js` | `gap_matrix`, `records_index` | `future_work` (cell or list opened) |
| 16 | Analyze Your Own Research | `analyze.js` | `entity_patterns`, `lexicons`, `nltk_stats` | worker: Pyodide (jsDelivr), `/nltk_data/*.zip`, `/py/*.py`, after the user opens the panel |
| 17 | NLP Methodology & Validation | `methodology.js` | `evaluation`, `nltk_stats`, `spacy_stats`, `topics`, `flow`, `retracted` | — |
| 18 | Research Sources & Resources | `resources.js` | `resources` | — |
| — | Record detail (`#/record/<id>`) | `record.js` | `records_index` (find the shard) | `records/shard-NNN` |

### 5.1 Lazy-loading rules

1. **One fetch helper.** `site/js/data.js` exports `loadJSON(name)`.
   * It fetches `/data/<name>.json` once per page session and caches the promise.
   * It checks that `schema === "eduintel/<name>"` and that the `schema_version` major equals the supported major (1). A mismatch shows a clear error, never a blank panel.
2. **The Explorer never loads shards to filter.** Every filterable field is in `records_index`.
3. **Shards load only on intent:** opening a record, or expanding an evidence passage. A 404 on a shard means the tab is stale after a deploy, so show "EDUINTEL was updated; reload".
4. **Pyodide is never on the critical path.** The worker is created only when the Analyze panel is opened (about 7.5 MiB cold, measured in `netlify-architecture.md` §2.5). It is reused across analyses.
5. **No prefetching** of shards, `future_work`, `author_index` or Pyodide. It would spend visitors' data for views they may not open.
6. **Fixed paths.** `/data/<name>.json`, `/data/records/shard-NNN.json`, `/nltk_data/<package>.zip` and `/py/<file>.py` are absolute from the site root, with no content hashes (ADR-0001).

## 6. Size budgets

### 6.1 Budgets

* `records_index.json` ≤ 1.5 MB; each shard ≤ 500 KB; all of `site/data/` ≤ 25 MB (brief).
* The other files have the budgets in §4 [RECOMMENDATION, set from the expected shapes; to be measured].
* First paint of the dashboard: `build_info` + `taxonomy` + `aggregates` + `trends` + `flow` + `topics` ≤ about 1.2 MB raw by budget.
* Pyodide plus NLTK: about 7.5 MiB from jsDelivr, only after the user opens the panel.

### 6.2 Measurements behind the layout [MEASURED, 2026-12-04]

**Real corpus.** The input is `data/raw/snapshot-2026-12-04.json` (n = 3,802; 2,653 restricted-tier abstracts) with real titles, venues, sources, abstracts and the excerpt rule; the NLP fields are synthetic at moderate density. Results:
* index 1,426,927 B (217,540 gzip), budget 1,500,000;
* largest shard 191,918 B (mean 159,256) over 77 shards;
* index + shards 13,689,697 B;
* every file validated, including the restricted 100-word budget test (229 tests passed).

With the DOI in the index, the same run gave 1,533,482 B, which is why the DOI lives in the shard.

**Synthetic fixtures** (earlier, before the abstract policy):

These come from synthetic sizing fixtures with realistic field lengths (not research records, not committed), written with the export serialisation and validated against the schemas (ADR-0006).

| Corpus size | Profile | Index raw (gzip) | Max shard raw at 50/shard | Index + shards raw |
|---:|---|---:|---:|---:|
| 3,000 | moderate | 1,139,691 (118,921) | 230,618 | 14,935,908 |
| 4,000 | moderate | 1,507,012 (157,275) | 230,618 | 19,900,565 |
| 3,500 | pessimistic | 1,394,473 (129,931) | 301,009 | 22,422,371 |
| 4,000 | pessimistic | 1,588,397 (148,280) | 301,009 | 25,621,058 |

Reading: the index costs about 375–400 B per record and a shard record about 4.6–6.0 KB. The budgets hold up to about 3,750 included records (moderate profile) or about 3,300 (pessimistic, once the other files are counted). ADR-0003 targets about 4,000 records *before* deduplication and screening, so the included count is expected to be lower. Pipeline must re-measure on the real snapshot and record the sizes in `build_info.files`.

**Final build** [MEASURED by Atlas, 2026-12-04, from `site/data` after `python -m pipeline.build`; n = 3,555 records in the map]:
* index `records_index.json` 1,273,253 B (251,432 gzip at level 9), budget 1,500,000;
* 72 shards of 50 records, largest 258,371 B (mean 200,020), budget 500,000;
* index + shards 15,674,738 B; all JSON under `site/data` 18,327,689 B, budget 25 MB;
* every file schema-validated at export (`build_info.json` records per-file sizes).


### 6.3 If a budget is exceeded

The build fails. Pipeline does not trim silently. The Architect then chooses from this order and bumps the schema version:
1. `concepts` per record 15 → 10 (minor);
2. index `entities` 3 → 2 (minor);
3. shorter `cues.rule` ids (no schema change);
4. `RECORDS_PER_SHARD` lowered (no schema change, only per-shard limits);
5. the total budget raised with the orchestrator's approval.

## 7. Browser worker protocol (ADR-0002)

```text
page (views/analyze.js)                        worker (js/pyodide-worker.mjs, {type: "module"})
  new Worker("/js/pyodide-worker.mjs", {type:"module"})  ── on first open of the Analyze panel
                                  ◄── {type:"status", stage:"loading-pyodide"}   import pyodide.mjs (jsDelivr v314.0.8)
                                  ◄── {type:"status", stage:"loading-nltk"}      loadPackage("nltk")
                                  ◄── {type:"status", stage:"loading-data"}      /nltk_data/*.zip → FS; /py/*.py → FS; /data/lexicons.json
                                  ◄── {type:"status", stage:"ready"}
  {type:"analyze", id:n, text} ──►
                                  ◄── {type:"status", stage:"analyzing"}
                                  ◄── {type:"result", id:n, result:{…}}          result shape: schemas/live_result.schema.json
                                  ◄── {type:"error", id:n|null, message}
```

* **Readiness.** The page applies a 60 s readiness timeout and shows an error state, because CSP failures hang silently (`knowledge/pyodide-engineer/security-csp.md`).
* **NLTK data zips.** `vader_lexicon.zip` (written as-is to `/nltk_data/sentiment/`), `punkt_tab_en.zip` and `stopwords_en.zip` (unpacked) (`knowledge/pyodide-engineer/nltk-data-in-browser.md`). `nltk.download()` is never called.
* **What the result contains.** It carries offsets into the analysed text, never the text itself. Its `parity_note` is the ADR-0002 sentence ("Computed in your browser with NLTK. Sentences split by NLTK Punkt; …").
* **Fields in 1.1.0.** These carry what `nltk_core.analyze_text` returns: the five `measures` (positive_evaluative, negative_evaluative, neutral_descriptive, hedging, negation, each `{label, n_sentences, share, definition, n_cues?}`), a `boosters` summary, `caveats`, `bigrams`, `sentence_source`, per-sentence `hedged`/`boosted`/`negations` (cue plus token scope), and `entities` merged in from the JS matcher (`source: "js-pattern-matcher"`).
* **Entities.** `pattern-matcher.js` runs on the main thread over `entity_patterns.json`. Its hits carry `source: "js-pattern-matcher"` and the "not the spaCy model" label.
* **Privacy.** User text appears only in the `analyze` message. There is no `fetch`, `sendBeacon`, storage or URL containing it. The Quality canary test asserts this (`privacy-by-design` skill, step 8).
* **Corpus comparison.** It uses the distributions in `nltk_stats.json` (lexical diversity, VADER sentence compounds, hedge rates). It never compares against individual records.

## 8. Security headers and CSP

One site-wide policy on `/*`, because hash routing (`#/analyze`) means the analyser has no separate path to target. Netlify owns `netlify.toml`; this is the contract it implements.

```text
Content-Security-Policy: default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net;
  worker-src 'self'; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self';
  font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

* **What is tested.** The core directives (`script-src … 'wasm-unsafe-eval'`, `connect-src … jsdelivr`, `worker-src 'self'`) were tested with Pyodide 314.0.8 in headless Chromium and worked. Removing `'wasm-unsafe-eval'` or the `connect-src` host broke it (`knowledge/pyodide-engineer/security-csp.md`). `'unsafe-eval'` was not needed.
* **What is untested.** The added `font-src`, `object-src`, `form-action`, `frame-ancestors` and `Permissions-Policy` lines are [UNVERIFIED with Pyodide]. Verify them on a Deploy Preview with a Playwright console check before production.
* **No inline styles anywhere.**
  * `style-src 'self'` blocks inline `style="…"` attributes. displaCy markup contains them (`docs/spacy-research.md` §2.10).
  * Syntax/Pipeline must strip them and map them to classes before writing `spacy_stats.displacy_samples` (the schema description requires it).
  * Charts must use classes or SVG presentation attributes.
* **Third-party text.**
  * Titles, abstracts and names are rendered with `textContent`.
  * The only `innerHTML` is the build-generated displaCy markup, which must HTML-escape its text (to be confirmed by Syntax: [UNVERIFIED] whether displaCy escapes token text).
* **Caching.** Netlify's default revalidation applies to all our paths (ADR-0001). The worker script is served as `text/javascript`.

## 9. Diagram

```mermaid
flowchart LR
  subgraph DEV["Developer machine"]
    ACQ["python -m pipeline.acquisition<br/>(OpenAlex + ERIC, rate-limited)"] --> RAW[("data/raw/snapshot-YYYY-MM-DD.json<br/>data/metadata/manifest, dedup_log, flow_counts")]
    SPECS[("data/metadata/ taxonomy, design_rules,<br/>claim_cues, licences, specs")]
    ANN[("data/annotations/{dev,benchmark}")]
  end
  subgraph BUILD["Netlify build: python -m pipeline.build (Python 3.13)"]
    S0["0 preflight"] --> S1["1 load + sha256 check"] --> S2["2 spaCy layer<br/>sentences, entities, chunks, claims"] --> S3["3 NLTK layer<br/>on spaCy offsets"] --> S4["4 classification"] --> S5["5 advanced<br/>tfidf, topics, similarity, trends,<br/>gaps, evidence, graph"] --> S6["6 evaluation"] --> S7["7 export<br/>validate vs schemas/, budgets"]
  end
  RAW --> S1
  SPECS --> S1
  ANN --> S6
  SCH[("schemas/*.schema.json")] --> S7
  S7 --> OUT[("site/data/*.json + records/shard-NNN.json<br/>site/nltk_data/*.zip, site/py/nltk_core.py")]
  subgraph CDN["Netlify CDN: static files only"]
    OUT
  end
  subgraph BROWSER["Browser"]
    APP["index.html + js/app.js<br/>views/*.js, charts.js (SVG)"]
    PM["js/pattern-matcher.js<br/>(not the spaCy model)"]
    W["js/pyodide-worker.mjs (module)<br/>Pyodide 314.0.8 + nltk 3.9.4"]
  end
  OUT -- "/data/*.json (lazy per view)" --> APP
  OUT -- "entity_patterns.json" --> PM
  OUT -- "/nltk_data, /py, lexicons.json" --> W
  JSD["cdn.jsdelivr.net/pyodide/v314.0.8"] --> W
  APP <-- "ADR-0002 messages (text stays local)" --> W
  APP --> PM
```

## 10. Testing hooks

* `tests/schema/test_schemas.py` (Architect) always checks:
  * every schema is valid draft 2020-12;
  * `$id` and envelope conventions;
  * budgets declared;
  * embedded examples validate;
  * known-bad instances are rejected (ERIC id without the snapshot's `ERIC:` prefix, a restricted excerpt over 100 words or not flagged as an excerpt, a raw `abstract` field, an unknown evaluation component, percent share, edge support < 5, `causal: true`, `PERSON` entity, missing AI-label disclosure, ranked institutions, `quality_score`, wrong Pyodide pin, missing not-PRISMA statement, NaN as a string, reordered columns);
  * no forbidden verdict or ranking field exists.
* When `site/data/` exists, the same test also checks:
  * every file validates and is within its budget;
  * a file without a schema fails the test;
  * the 25 MB total;
  * the index and the shards agree;
  * each restricted-tier record shows at most 100 words across all files.
* Quality owns:
  * integration (mini snapshot end to end);
  * the determinism double-run;
  * browser tests: views render with real files, the worker reaches `ready`, the result validates against `live_result.schema.json`, no CSP violations, and the canary privacy test.

## 11. Limitations and uncertainties

* Budget feasibility rests on synthetic fixtures. Real abstracts, entity densities and cue counts may differ, so re-measure on the first real build.
* The record-id pattern matches all 3,802 snapshot ids [MEASURED 2026-12-04]. That merged records keep the OpenAlex id is Curator's rule and is not tested here.
* The 100-word rule counts whitespace-separated words, the same as `licences.json`'s threshold. It is not a legal safe harbour (Ethics).
* Label vocabularies (categories, designs, roles) are validated as snake_case, not as enums, because their specs are being written in parallel. Membership is checked by the build against the specs, not by the schema.
* The CSP additions beyond the tested core, and displaCy's escaping, are [UNVERIFIED].
* Netlify's response compression is not stated on the pages we read (`static-data-architecture.md`), so the gzip figures are our own estimate of transfer size.

## 12. Sources

* [technical-recommendations.md](technical-recommendations.md) §4.1–4.4; [netlify-architecture.md](netlify-architecture.md) §2.1–2.5 (verified 2026-12-03); [advanced-nlp-methods.md](advanced-nlp-methods.md) §2.5–2.9; [spacy-research.md](spacy-research.md) §2.4, §2.9–2.10; [evaluation-and-benchmarks.md](evaluation-and-benchmarks.md) §2–4.
* ADRs [0001](adr/0001-static-data-layout.md)–[0006](adr/0006-json-contracts-and-file-set.md).
* `knowledge/software-architect/`: `json-schema-data-contracts.md`, `static-data-architecture.md`, `module-boundaries.md`, `static-site-security.md`, `pyodide-constraints.md` (verified 2026-12-03); `knowledge/pyodide-engineer/security-csp.md`, `nltk-data-in-browser.md`; `knowledge/frontend-engineer/hash-routing.md`.
* [JSON Schema draft 2020-12](https://json-schema.org/draft/2020-12) and [python-jsonschema](https://python-jsonschema.readthedocs.io/en/stable/) — as summarised in `json-schema-data-contracts.md` (Verified: 2026-12-03). Registry-based `$ref` resolution with `referencing` was exercised locally with jsonschema 4.26.0 on 2026-12-04 (`tests/schema`, 142 passed).

## 13. Notes and skills that now disagree (owners to align)

| Item | Old statement | Now (ADR-0006) | Owner |
|---|---|---|---|
| `knowledge/frontend-engineer/hash-routing.md` | route pattern `(W\d+\|E[DJ]\d+)` | `(W\d+\|ERIC:E[DJ]\d+)`, decoded from the hash (the `python-engineering` skill's `ERIC:EJ…` was already right) | Interface |
| `static-json-data-contracts` skill | "25 shards of 100 records"; abstracts with every record | 50 records per shard; row tables; `abstract_display` tiers | Architect / Pipeline |
| `displacy-visualization` skill | `site/data/displacy_samples.json` | `spacy_stats.data.displacy_samples`, inline styles stripped | Syntax |
| `evidence-appraisal` skill | `evidence_profiles.json` | `evidence_profile.json`, keyed-count lists | Evidence |
| `knowledge-graph-modeling` skill | node `doc_count`; records per edge capped | `n_records`; all supporting ids listed (ADR-0005) | Graph |
| `study-design-classification`, `research-taxonomy-design`, `hedging-negation-analysis` skills; `nltk-research.md` §4.2 | per-record `design_*`, `dimensions`, `hedging` dicts | index `design`/`design_confidence`/`categories`; shard `design_labels`, `cues` row table, sentence flags, `nltk` block | Method, Scholar, Lex |
| `prisma-flow-reporting` `flow-template.json` | top-level `schema`, `snapshot_date`, `pipeline_version`; `…_dimension` | moved to the envelope; `classified_to_at_least_one_category`; `checks` as `{rule, passed}` | Method |
| `knowledge/software-architect/pyodide-constraints.md` | worker messages `progress`/`payload` | ADR-0002 `status`/`result` | Architect (note update proposed) |
| `nlp/evaluation/run_eval.py` `_schema_errors` | publishes `canonical_id(record_id)` (prefix-stripped) | publish the snapshot id (`ERIC:EJ…`); otherwise the error examples fail validation | Validation |
| `nlp/nltk_core.py` `to_live_result`, `nlp/nltk_layer.py` `to_nltk_stats_data` | "lossy by design of schema v1.0.0" | fill the 1.1.0 optional fields (mapping validated by the Architect, 0 errors) | Lex |
| `nlp/spacy_layer.py` `spacy_stats_data` | 1.0 projection; drops samples without `record_id`; stats use `mentions`, dicts for dep/by_verb/by_claim_type | emit the 1.1.0 blocks (`mentions`→`n_mentions`; dep `[{dep,n,share}]`; by_verb `[{verb,n,n_negated,n_hedged,n_attributed}]`; by_claim_type `[{claim_type,n}]`) and keep synthetic samples as `{record_id: null, sent: null, synthetic: true}` | Syntax |
| `knowledge/software-architect/json-schema-data-contracts.md` | example pattern `E[DJ]\d+` | `ERIC:E[DJ]\d+` | Architect (note update proposed) |

## 14. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Python only at Netlify build time; Pyodide 314.0.8 runs nltk 3.9.4; spaCy not in Pyodide | [VERIFIED] (`netlify-architecture.md`) |
| The core CSP works with Pyodide; `'wasm-unsafe-eval'` and jsDelivr `connect-src` are required | [VERIFIED] (live test in `knowledge/pyodide-engineer/security-csp.md`) |
| The schemas are valid draft 2020-12 and accept their examples; known-bad cases are rejected | [MEASURED] `pytest tests/schema` 2026-12-04 |
| On the real snapshot (n = 3,802), the index is 1,426,927 B and the largest shard 191,918 B | [MEASURED] real metadata and abstracts, synthetic NLP fields |
| Validation's `evaluate()` payload and Lex's `analyze_text`/`corpus_stats` outputs validate against the 1.1.0 schemas | [MEASURED] 0 errors, 2026-12-04 |
| Syntax's `spacy_stats_data` (plus the mapped 1.1.0 blocks and 4 synthetic samples) and `export_patterns_for_browser(include_extensions=True)` on the dev split validate against the 1.1.0 schemas | [MEASURED] 0 errors, 51,450 B and 61,233 B, 2026-12-04 |
| Index ≈ 375–400 B/record, shard ≈ 4.6–6.0 KB/record in the row-table layout | [MEASURED] synthetic fixtures, n = 3,000–4,000 |
| Row tables, 50 records per shard, one field one file, `lexicons.json`, `author_index.json` split | [DECISION] ADR-0006, Accepted 2026-12-04 (`docs/adr/0006-json-contracts-and-file-set.md`; was "Proposed", updated by Meta, MA-011) |
| Per-file budgets other than the index, shard and total | [RECOMMENDATION] |
| CSP additions beyond the tested core; displaCy escaping | [UNVERIFIED] |
