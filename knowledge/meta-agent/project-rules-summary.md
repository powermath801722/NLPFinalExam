# EDUINTEL project rules: the decisions an audit checks against

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03 against the project files listed under Sources

This note condenses the fixed decisions in `docs/` and `CLAUDE.md` into checkable rules. Each rule names where it is decided and what a violation looks like. When an artefact contradicts a rule, that is a finding; when **new official evidence** contradicts a rule, that is a proposal to update `docs/` with the source and date. Meta does not silently "fix" the rule.

## R1. Python runs only at build time

* **Decision:** On Netlify, Python runs only in the build (`python -m pipeline.build`, Ubuntu 24.04 Noble image, `PYTHON_VERSION=3.13`). Functions are TypeScript, JavaScript or Go; Edge Functions are Deno TS/JS with 50 ms CPU per request. EDUINTEL uses no Functions. There is no runtime server.
* **Where:** `docs/netlify-architecture.md` §2.1–2.3; `docs/technical-recommendations.md` §2–3; `CLAUDE.md` §2.
* **Violation looks like:** a `netlify/functions/*.py`, a "Python API endpoint", a `fetch('/api/...')` expecting server-side NLP, or acquisition calls (OpenAlex/ERIC) inside `pipeline.build`. Acquisition is developer-run, and its dated snapshot is committed to `data/raw/`.

## R2. spaCy is not in the browser

* **Decision:** spaCy and its compiled dependencies (thinc, blis, cymem, preshed, murmurhash…) are absent from Pyodide 314.0.8, and PyPI has no wasm wheels for them. All spaCy output is precomputed. Live text gets NLTK in Pyodide plus a JS matcher over the exported EntityRuler patterns (`site/data/entity_patterns.json`), labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
* **Where:** `docs/spacy-research.md`; `docs/netlify-architecture.md` §2.4; `CLAUDE.md` §2 and §10.
* **Violation looks like:** UI text such as "spaCy analysis of your text", `micropip.install("spacy")`, or a missing label on the JS matcher panel.

## R3. Browser NLTK specifics

* **Decision:** Pyodide 314.0.8 (CPython 3.14.2) from jsDelivr, in a **module** Web Worker (classic workers are no longer supported since 314.0.0), `loadPackage('nltk')` → nltk 3.9.4. NLTK data comes from `site/nltk_data/*.zip`; `nltk.download()` does not work in the browser. The build pins `nltk==3.9.4` to match.
* **Watch:** the local venv has nltk **3.9.2** (`docs/nltk-research.md`), while the build pins 3.9.4. Any measurement reported from the local venv must state its version.

## R4. VADER is exploratory

* **Decision:** VADER is an exploratory, **sentence-level** evaluative-tone measure. On whole academic abstracts it saturates (median compound 0.95; 272 of 300 positive) and ignores hedges. It never measures whether an intervention works and is never used as evidence strength.
* **Where:** `docs/nltk-research.md`; `CLAUDE.md` §10; roster boundaries for Lex and Evidence.
* **Violation looks like:** abstract-level VADER scores, "positive findings" derived from sentiment, or VADER feeding any evidence metric.

## R5. A research map, not a systematic review

* **Decision:** EDUINTEL is a descriptive, abstract-level research map, closest to an automated scoping or mapping exercise. It is "not a systematic review and not a meta-analysis" (`docs/research-methodology.md`). PRISMA-**style** counts are fine; claiming PRISMA compliance is not. No risk-of-bias assessment is implied. There is no single evidence score; evidence profiles are counts by design and direction.
* **Language rules:** "N records in this corpus mention X", never "research shows X"; "associated with", never "causes" (unless an experimental design is reported as the authors' claim). Co-occurrence and dependency relations are not causation. Gaps are "potential gaps requiring human verification".

## R6. AI-assisted labels are disclosed

* **Decision:** Evaluation uses a held-out benchmark of 60–100 abstracts, never used for rule development, reporting P/R/F1 and kappa with n. If reference labels come from AI annotators, they are called **"AI-assisted reference labels, not human gold"**, a human spot-check is reported separately with its size, and agreement between two model passes is never described as human inter-annotator agreement.
* **Where:** `docs/evaluation-and-benchmarks.md` §2.2–2.3; `CLAUDE.md` §9; Validation's boundaries in `docs/expert-roster.md`.

## R7. Data, licensing and privacy

* OpenAlex metadata is CC0, but reconstructed abstracts and ERIC abstracts may be copyrighted: display them with attribution and a source link, and never offer a bulk abstract export. Retracted works are excluded and counted. No fabricated records. No API keys in the repo or `site/`. No author leaderboards. (`CLAUDE.md` §7; `docs/academic-datasets.md`; `docs/ethics-and-responsible-research.md`.)

## R8. Process rules

* One accountable owner per task; written five-part handoff; parallel peer review with **blocking / major / minor** findings; **no Netlify production deploy without the project lead's explicit go-ahead** (`CLAUDE.md` §5).
* Never skip or weaken a test to get green; never report an unexecuted test as passed (`CLAUDE.md` §8).

## Sources

* `CLAUDE.md` (project rules), §2, §5–§10. Verified: 2026-12-03.
* `docs/technical-recommendations.md`, `docs/netlify-architecture.md`, `docs/spacy-research.md`, `docs/nltk-research.md`, `docs/research-methodology.md`, `docs/evaluation-and-benchmarks.md`, `docs/ethics-and-responsible-research.md`. Verified: 2026-12-03.
* Underlying external sources (as cited in those docs): Netlify Functions languages https://docs.netlify.com/build/functions/get-started/; Pyodide changelog https://pyodide.org/en/stable/project/changelog.html; Pyodide lockfile https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json. The Pyodide module-worker requirement was re-checked today at https://pyodide.org/en/stable/usage/webworker.html ("Pyodide requires a module-type worker"). Verified: 2026-12-03.

## How this applies to EDUINTEL

* Use R1–R8 as the first pass of every Phase 10 audit: grep the repo and the site text for each "violation looks like" pattern, then read the flagged files.
* A rule violation that would mislead users about evidence (R4, R5, R6) or break the architecture (R1, R2) is at least **major** and usually **blocking** (see `finding-severity-rubric.md`).
* R3's version mismatch between the local venv (3.9.2) and the pin (3.9.4) is a standing risk to re-check whenever NLTK numbers are compared between the build and the browser.
