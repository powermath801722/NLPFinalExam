# Technical Recommendations and Final Architecture

This document combines the findings of the other research documents into one deployable architecture for EDUINTEL. Where a claim is verified, the source document that verified it is named.

## 1. Research question

Which architecture lets EDUINTEL use NLTK and spaCy for what each does best, run entirely on Netlify with no external application server, stay reproducible, and stay honest about what it can establish?

## 2. Detailed findings (summary of the evidence)

| Finding | Verified in |
|---|---|
| On Netlify, Python runs **only at build time**. Functions are TypeScript/JavaScript/Go, Edge Functions are Deno TS/JS (50 ms CPU), and the Early-Access Server is Node.js. | `netlify-architecture.md` §2.1–2.3 |
| The build image is Ubuntu 24.04 Noble. Pin Python with the `PYTHON_VERSION` env var or `runtime.txt`; `requirements.txt` is auto-installed with pip. | `netlify-architecture.md` §2.2 |
| Pyodide stable is **314.0.8** (CPython 3.14.2) and ships **nltk 3.9.4** + regex. `nltk.download()` fails in the browser, so data files must be shipped as static assets. | `netlify-architecture.md` §2.4, `nltk-research.md` |
| Live test: NLTK + VADER + punkt_tab ran in headless Chromium through Pyodide in about 4.5 s cold, transferring about 7.5 MiB. | `netlify-architecture.md` (Playwright test) |
| **spaCy cannot run in Pyodide** (spacy/thinc/blis/cymem/preshed/murmurhash/srsly are absent, and there are no wasm wheels on PyPI). | `spacy-research.md`, `netlify-architecture.md` |
| `en_core_web_sm` 3.8.0 is 12.8 MB, processes about 63–77 abstracts/s on 4 vCPU, and needs EntityRuler patterns for AI-in-education terms (it misses ChatGPT and tags GPT-4 as PERSON). | `spacy-research.md` |
| VADER saturates on whole academic abstracts (median compound 0.95; 272 of 300 labelled positive) and ignores hedges. | `nltk-research.md` |
| OpenAlex data is CC0. Abstracts are reconstructed from `abstract_inverted_index`, and the text itself may be publisher-copyrighted. Live counts on 2026-12-03: 28,696 records for the precision query (5,478 with a `cited_by_count:>9` floor, which EDUINTEL does not use, per ADR-0003) and 66,476 for the broad query. | `academic-datasets.md` |
| ERIC adds peer-review flags, descriptors and education level. Max 2,000 rows per call, year-only dates, no DOI field. | `academic-datasets.md` |
| At least one retracted AI-in-education meta-analysis is still heavily cited, so a retraction filter is required. | `research-methodology.md` |

## 3. Technical implications

1. **No runtime Python on Netlify.** Every spaCy result is precomputed. User-pasted text gets NLTK in the browser, plus a JavaScript matcher that applies the *exported* spaCy EntityRuler patterns. That matcher is labelled "spaCy patterns applied in-browser by a JS matcher, not the spaCy model".
2. **Data acquisition is not part of the Netlify build.** API limits, network flakiness and corpus drift would make builds non-reproducible. Developers run the acquisition, and its output is committed as a dated, versioned snapshot.
3. **NLTK versions must match** between the build (`nltk==3.9.4`) and Pyodide 314.0.8 (nltk 3.9.4), so live and precomputed results agree.

## 4. Implementation recommendations

### 4.1 Component diagram

```
 ┌───────────────────────────── DEVELOPER MACHINE (run on demand) ───────────────────────────┐
 │ pipeline/acquisition/openalex.py ─┐                                                         │
 │ pipeline/acquisition/eric.py ─────┼─► dedup + screening ─► data/raw/snapshot-YYYY-MM-DD.json │
 │ (rate-limited, keys never stored) │   (PRISMA-style counts ─► data/metadata/manifest.json)  │
 └───────────────────────────────────────────────────────────────────┬─────────────────────────┘
                                                                     │ git commit (versioned)
 ┌──────────────────────────── NETLIFY BUILD (Ubuntu Noble, Python 3.13) ─────────────────────┐
 │ pip install -r requirements.txt  (nltk==3.9.4, spacy 3.8.x, en_core_web_sm 3.8.0 wheel,     │
 │                                   scikit-learn)                                              │
 │ python -m pipeline.build                                                                     │
 │   ├─ nlp/nltk_layer     tokens, FreqDist, collocations, lexical diversity, VADER (sentence), │
 │   │                     hedges/boosters/negation                                             │
 │   ├─ nlp/spacy_layer    NER + EntityRuler, lemmas/POS, noun chunks, dependency relations,    │
 │   │                     sentence offsets, displaCy SVG for sample sentences                  │
 │   ├─ nlp/classification taxonomy (18 categories), study design, claim/limitation/causal cues │
 │   ├─ nlp/advanced       TF-IDF terms, NMF topics, similarity, trends, gap matrix, co-occurrence│
 │   ├─ nlp/evaluation     scores vs data/annotations benchmark ─► evaluation.json              │
 │   └─ pipeline/export    site/data/*.json  + nltk data zips + entity patterns JSON            │
 │ publish = "site"                                                                             │
 └───────────────────────────────────────────────────────────────────┬─────────────────────────┘
                                                                     │ atomic deploy to CDN
 ┌──────────────────────────────────── BROWSER ───────────────────────────────────────────────┐
 │ Static HTML/CSS/JS app (no framework build step) ── fetch site/data/*.json ── charts (SVG) │
 │ "Analyze your own research": module Web Worker ─► Pyodide 314.0.8 (jsDelivr) ─► nltk 3.9.4  │
 │   + vader_lexicon / punkt_tab / stopwords zips served from /nltk_data/ ; JS EntityRuler     │
 │   matcher over /data/entity_patterns.json. Pasted text never leaves the browser.            │
 └─────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Dependency list

| Where | Dependency | Pin | Why |
|---|---|---|---|
| Build | Python | 3.13 (`PYTHON_VERSION`) | Tested locally; supported by spaCy 3.8 wheels |
| Build | nltk | ==3.9.4 | Matches Pyodide 314.0.8 |
| Build | spacy | ==3.8.x (exact pin at implementation) | Pipelines, EntityRuler, displaCy |
| Build | en_core_web_sm | 3.8.0 wheel from the GitHub release URL | The `sm` model is fast enough; md/lg/trf are not justified |
| Build | scikit-learn | pinned | TF-IDF, NMF, cosine similarity |
| Browser | Pyodide | 314.0.8 from jsDelivr | Loaded from the CDN, which keeps about 7.5 MB per cold visit off the Netlify bandwidth bill |
| Browser | none else | — | Vanilla JS + SVG charts: no npm build, smaller attack surface |

### 4.3 Size estimates

* Raw snapshot: about 4,000 records before screening (ADR-0003: about 3,000 OpenAlex + about 1,000 ERIC) × about 2 KB ≈ 8–10 MB of JSON (committed).
* Processed site data: split per page (index, per-record details, aggregates), about 4–6 MB total (original estimate; ADR-0006 sets the binding budget at 25 MB for all of `site/data/`, and the built size is recorded in `site/data/build_info.json` `totals`; note by Meta, MA-011, 2026-12-04). The Explorer index is kept below about 1.5 MB, and details load lazily.
* Pyodide cold load: about 7.5 MiB (measured), cached by the browser after the first visit.

### 4.4 Build strategy

* `netlify.toml`: `command = "python -m pipeline.build"`, `publish = "site"`, `[build.environment] PYTHON_VERSION = "3.13"`. (As built, `netlify.toml` sets no `NLTK_DATA`; `pipeline/build.py` defaults it to `<repo>/site/nltk_data`. Note by Meta, MA-011, 2026-12-04.)
* NLTK data downloaded at build time into a project-local directory, with the exact package list pinned. The same zips are copied into `site/nltk_data/` for Pyodide. **[Superseded, Atlas 2026-12-04]:** the implemented build does **not** download NLTK data. The zips are vendored in `nlp/nltk_data/` with `SHA256SUMS`, and `pipeline/staging.py` copies them to `site/nltk_data/`. `pipeline.build` makes no network access (CLAUDE.md §6).
* Build output stamped with the pipeline version, the snapshot date and a corpus hash (`site/data/build_info.json`).
* The build fails loudly if the record count is 0, if the spaCy model is missing, or if any JSON fails schema validation.

### 4.5 Acquisition strategy

* Primary: OpenAlex. Precision query (title search over AI terms, topic T14414 "AI in Education", English, article/review, 2015–2026, has_abstract), plus a year-stratified sample from the broad query if needed to reach the target.
* Supplement: ERIC peer-reviewed (`peerreviewed:T`, 2015–2026), with the same AI terms.
* Dedup by normalized DOI, then by normalized title + year (±1). Retracted works (`is_retracted`) are excluded and counted.
* Every record keeps `source`, `source_id`, query ID, retrieval timestamp and licence note.

## 5. Limitations and uncertainties

* **Unverified:** Netlify's current default build timeout (15 min, from a staff forum post) and the default Python minor version on the Noble image. The build pins Python and is designed to finish in a few minutes.
* **Bandwidth and credits:** Netlify's Free plan uses credits (15 per production deploy), so iterate with Deploy Previews.
* **Browser:** Pyodide needs a modern browser and about 7.5 MB. On slow mobile links the live tool may take tens of seconds, which the UI must state.
* **Live vs corpus parity:** the browser cannot run the spaCy model. Live results include only NLTK analyses and pattern matches, and the UI says so.
* **Methodology:** abstract-level NLP cannot assess risk of bias or effect sizes. EDUINTEL is a research map, not a systematic review (`research-methodology.md`).

## 6. Sources

All primary sources are listed, with dates, in the topic documents: `netlify-architecture.md` §6, `nltk-research.md` §6, `spacy-research.md` §6, `academic-datasets.md` §6, `research-methodology.md` §6, `advanced-nlp-methods.md` §6 and `ethics-and-responsible-research.md` §6.

## 7. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Python only at build time on Netlify | **Verified** (Netlify docs) |
| NLTK runs in Pyodide 314.0.8 | **Verified** (live Playwright test) |
| spaCy does not run in Pyodide | **Verified** (lockfile + PyPI) |
| Acquisition outside the build, committed snapshot | Recommendation |
| JS matcher over exported EntityRuler patterns for live text | Recommendation |
| Vanilla JS front end, no framework | Recommendation (keeps the build Python-only) |
| scikit-learn for TF-IDF/NMF | Recommendation (cost measured in `advanced-nlp-methods.md`) |
