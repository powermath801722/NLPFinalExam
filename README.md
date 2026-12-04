# EDUINTEL

**The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform**

EDUINTEL is an NLP final project that maps the academic literature on artificial intelligence in education. Python runs **NLTK** and **spaCy** at build time and writes static JSON; a vanilla-JS site reads that JSON, and **Pyodide** runs NLTK live in the visitor's browser for "Analyze Your Own Research".

> **What EDUINTEL is not.** It is a *descriptive research map* of one dated corpus. It is not a systematic review, not PRISMA-compliant, not a meta-analysis, and not a verdict on whether any AI intervention works. Counts describe *this corpus*; co-occurrence is not causation; VADER is exploratory sentence tone, never effectiveness; an empty gap-matrix cell is a *potential* gap requiring human verification.

## At a glance (snapshot 2026-12-04)

Every number below comes from `site/data/build_info.json`, `site/data/flow.json` or the reports named, as built on 2026-12-04.

| | |
|---|---|
| Sources | OpenAlex (CC0 metadata, primary) and ERIC (supplement) |
| Record flow | 4,000 identified → 25 duplicates and 6 retracted removed → 3,969 screened → 167 excluded at acquisition → 3,802 in the snapshot → 83 non-English abstracts and 164 off-topic ERIC records excluded at build time → **3,555 records in the map** |
| NLP outputs | 30,072 sentences; 51,131 entity mentions; 18 research categories (taxonomy v1.0); 15 study-design labels plus *unclassified* |
| Site data | 94 JSON files, 18.3 MB (4.15 MB gzip), schema-validated; builds are byte-identical apart from `build_info.json` |
| Versions | Python 3.13, NLTK 3.9.4, spaCy 3.8.18 with en_core_web_sm 3.8.0, scikit-learn 1.9.1; Pyodide 314.0.8 with NLTK 3.9.4 in the browser |
| Accuracy | Benchmark run 3 (final; 3 counted runs), n = 80 records, **AI-assisted reference labels, not human gold**: entities exact F1 0.587, study design accuracy 0.5625, taxonomy micro-F1 0.560, sentence roles 0.443, hedges F1 0.612, negation F1 0.647 (`reports/nlp-evaluation.md`) |

## The 18 sections

Executive dashboard · Research explorer · Evidence intelligence · Learning outcomes · AI tutoring · Critical thinking · Teachers · Equity · Ethics · Academic integrity · Research methods · Trends · Researchers & institutions (privacy-safe, alphabetical, no rankings) · Knowledge graph · Research gap observatory · Analyze your own research (in-browser) · NLP methodology & validation · Resources.

Every panel says which method produced it: **NLTK**, **spaCy**, **NLTK + spaCy**, **rule-based classifier** or **computed in your browser**.

## Quick start

```bash
python3.13 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
```

```bash
python -m pipeline.build
```

```bash
python -m http.server -d site 8000
```

Then open <http://localhost:8000>. Check the committed output with `python -m pipeline.verify`, which is the command Netlify runs (ADR-0007). The build needs the local abstracts file `data/raw/abstracts-2026-12-04.json`, which is **not** in the repository because abstracts may be publisher-copyrighted (see `reports/lead-decisions.md`, item 1). Without it the build stops with a clear error. Refreshing the snapshot (`python -m pipeline.acquisition`) is a developer-only step that calls the OpenAlex and ERIC APIs; it never runs on Netlify.

## Tests

```bash
pytest -q
```

```bash
node tests/browser/test_site_smoke.mjs --real
```

```bash
node tests/browser/test_charts.mjs
```

```bash
node tests/browser/test_pyodide_worker.mjs
```

```bash
python scripts/team/validate_team.py
```

The browser tests use the pre-installed Playwright and Chromium. Latest results: pytest 844 passed / 0 failed / 1 skipped; site smoke 137/137 (fixtures and real data); live-site checklist 29 PASS / 2 PARTIAL / 0 FAIL; charts 543/543; Pyodide worker 13/13. Details are in `reports/integration-log.md`; open issues awaiting the project lead are in `reports/lead-decisions.md`.

## Repository map

| Path | Contents |
|---|---|
| `pipeline/acquisition/` | Developer-run OpenAlex/ERIC acquisition, normalisation, dedup, screening, provenance |
| `pipeline/` | `python -m pipeline.build`: the build entry point, analysis, staging and export |
| `nlp/` | NLTK layer, spaCy layer and patterns, rule-based classifiers, advanced methods (TF-IDF, NMF topics, similarity, trends, gaps, evidence profiles, graph), evaluation |
| `schemas/` | JSON Schemas for every file in `site/data/` |
| `site/` | The static site (publish directory): HTML, CSS, JS views, charts, Pyodide worker, NLTK data zips |
| `data/metadata/` | Manifest, queries, flow counts, taxonomy, design rules, claim cues, licences, takedowns |
| `data/annotations/` | Annotation guidelines and benchmark manifests (label files are git-ignored: they embed abstract text) |
| `docs/` | Research, design and implementation documents; ADRs in `docs/adr/` ([index](docs/README.md)) |
| `presentation/` | Step 10 PowerPoint deck (`EDUINTEL.pptx`) and its data-driven generator |
| `SUBMISSION.md` | Step 9 submission package: deliverables, links, executive summary, what the app cannot establish |
| `reports/` | Build, evaluation, QA, review and audit reports; research analysis; **final project report** (`reports/final-project-report.md`); integration log; lead decisions |
| `.claude/`, `knowledge/` | The 18-agent team, its 39 skills and per-agent knowledge bases |

## Licensing and privacy

* OpenAlex metadata is CC0. Abstracts may be copyrighted: open-licence abstracts are shown in full with attribution; others appear only as excerpts of at most 100 words per record, with attribution and a source link. There is **no bulk abstract export**.
* Retracted works are excluded and counted. Records can be removed on request via `data/metadata/takedowns.json` (report through the repository's GitHub Issues).
* Text pasted into "Analyze Your Own Research" never leaves the browser. There is no analytics or tracking. Author names are shown only alphabetically, without counts or rankings.

See `docs/data-licensing.md` and `docs/privacy.md`. Licences: see the Licence section below.

## Deployment

The site is hosted on Netlify as static files (`netlify.toml`: build command `python -m pipeline.verify`, publish `site/`, `PYTHON_VERSION=3.13`). Following ADR-0007 (lead decision 1, option c1):
- the NLP build runs locally, because it needs the git-ignored abstracts file;
- the generated `site/data/` is committed;
- Netlify verifies it offline and then publishes.

**Live site: https://nlpfinal-eduintel.netlify.app**. This is a production deploy, verified on 2026-12-04 (`reports/live-verification.md`). See `docs/deploy.md`.

## Licence

- **Code:** MIT (`LICENSE`).
- **EDUINTEL's own data and documentation:** CC BY 4.0 (`LICENSE-DATA`).
- **Abstract text:** not covered by either licence; rights stay with the authors and publishers.
- **Third-party metadata:** OpenAlex metadata is CC0, and ERIC metadata follows ERIC's terms.

## AI assistance

This project was built by a team of Claude agents directed by the project lead. All annotation labels are AI-assisted reference labels, not human gold.
