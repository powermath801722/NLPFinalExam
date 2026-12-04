# CLAUDE.md: EDUINTEL project rules

**EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform.** An NLP final project that maps the academic literature on artificial intelligence in education with **NLTK** and **spaCy**, and is deployed as a static site on **Netlify**.

Every agent and every session in this repository follows these rules.

## 1. Mission

Show what AI-in-education research studies, how it studies it, what authors report, and where evidence is thin, conflicting or missing. Never overstate what the literature demonstrates. EDUINTEL is a **descriptive research map**, not a systematic review, meta-analysis or verdict on whether any intervention works.

## 2. Architecture (verified in `docs/`; do not contradict without new evidence)

| Stage | What runs | Notes |
|---|---|---|
| Developer machine | `python -m pipeline.acquisition` (OpenAlex primary, ERIC supplement), then `python -m pipeline.build`: NLTK + spaCy + classifiers + aggregates, written to `site/data/*.json` and **committed** (ADR-0007) | Acquisition is rate-limited and produces a dated snapshot in `data/raw/` with a manifest. The build needs the git-ignored abstracts file. Neither runs on Netlify. |
| Netlify build (Ubuntu Noble) | `python -m pipeline.verify`: offline check of the committed `site/data/` (schemas, sizes, provenance, licensing rules, NLTK zips) | `PYTHON_VERSION=3.13`; `requirements.txt` auto-installed; pins `nltk==3.9.4`, spaCy 3.8.x, `en_core_web_sm` 3.8.0 wheel, scikit-learn |
| Netlify runtime | Static files only | **No Python at request time.** Functions are TS/JS/Go only; we use none. |
| Browser | Vanilla JS app + SVG charts; **Pyodide 314.0.8** module Web Worker with **nltk 3.9.4** for "Analyze Your Own Research" | NLTK data from `site/nltk_data/*.zip` (no `nltk.download` in the browser). **spaCy does not run in Pyodide.** Its EntityRuler patterns run in a JS matcher labelled as such. |

Publish directory: `site/`. Source research: `docs/README.md` (index), with the final architecture in `docs/technical-recommendations.md`.

## 3. The team

18 project subagents in `.claude/agents/`, each with preloaded skills from `.claude/skills/` and a knowledge base in `knowledge/<agent-id>/`. The full roster is in `docs/expert-roster.md`, skills in `docs/skill-matrix.md`, and models and personalities in `docs/agent-brains.md`.

| Agent | Id | Model | Role |
|---|---|---|---|
| Atlas | `orchestrator` | opus | Coordinates, parallelises, integrates |
| Meta | `meta-agent` | opus | Audits team and project |
| Lex | `nltk-expert` | opus | NLTK lexical/statistical layer (build + browser) |
| Syntax | `spacy-expert` | opus | spaCy entities, EntityRuler, parses, relations |
| Scholar | `academic-research` | opus | Research questions, taxonomy, interpretation |
| Curator | `dataset-expert` | sonnet | Acquisition, cleaning, dedup, provenance |
| Method | `methodology-expert` | opus | PRISMA-style flow, study designs |
| Evidence | `evidence-expert` | opus | Causal vs correlational, conflicts, gaps |
| Pyodide | `pyodide-engineer` | sonnet | NLTK in the browser |
| Architect | `software-architect` | opus | System design, JSON contracts |
| Pipeline | `pipeline-engineer` | sonnet | Build pipeline and static data |
| Netlify | `netlify-engineer` | haiku | netlify.toml, deploy readiness |
| Interface | `frontend-engineer` | sonnet | Accessible responsive app |
| Visual | `visualization-expert` | sonnet | Charts, evidence maps |
| Graph | `knowledge-graph-expert` | sonnet | Entity/relationship graph |
| Quality | `qa-engineer` | sonnet | Tests, browser tests |
| Validation | `nlp-evaluator` | opus | P/R/F1, benchmarks, error analysis |
| Ethics | `research-ethics` | sonnet | Licensing, privacy, bias, integrity |

## 4. How agents use their knowledge bases

1. Before any technical recommendation, read `knowledge/<your-id>/README.md` and the relevant notes, plus the research doc(s) named in your agent file.
2. Cite the notes and docs you relied on in your handoff report.
3. If knowledge is missing or contradicts newer official documentation, verify at the source, say so, and propose an update to the note (with the verification date).

## 5. Collaboration rules

* The orchestrator launches every task whose inputs are ready **in parallel**, and waits only on real handoffs.
* Every task has exactly one accountable owner and ends with a written handoff report (summary, files, evidence, assumptions/risks, next owner).
* Peer reviews run in parallel and report numbered findings marked **blocking / major / minor**. Blocking findings are resolved before delivery.
* Lex (NLTK) and Syntax (spaCy) keep separate responsibilities and share one sentence-offset contract. spaCy owns sentence boundaries.
* **No Netlify production deploy without the project lead's explicit go-ahead.**

## 6. Development standards

* Python 3.13, typed and documented functions, deterministic output (sorted keys, stable ordering), and no network access inside `pipeline.build`.
* JSON written to `site/data/` follows the schemas in `schemas/` and uses the envelope `{schema, schema_version, provenance, data}`; `provenance` carries `pipeline_version` and `snapshot_date`. Volatile values (build time, durations) live only in `build_info.json`.
* Binding design decisions are recorded in `docs/adr/` (ADR-0001 to ADR-0007). ADRs override older notes.
* Front end: vanilla HTML/CSS/JS with no tracking or third-party analytics. Accessible per WCAG 2.2 AA intent, and it works at 360 px width.
* Every panel is labelled with the library or method that produced it: **NLTK**, **spaCy**, **NLTK + spaCy**, **rule-based classifier**, or **computed in your browser**.

## 7. Dataset and licensing requirements

* OpenAlex metadata is CC0. Abstracts (reconstructed from `abstract_inverted_index`) and ERIC abstracts may be copyrighted by publishers and authors. Display each abstract with attribution and a link to the source. **Never provide a bulk abstract export.**
* Every record keeps `source`, `source_id`, DOI (if any), query id, retrieval timestamp and licence note.
* Retracted works are excluded and counted.
* **Never fabricate, synthesise or "fill in" research records.** Report actual counts.
* No API keys or secrets in the repository or the publish directory.
* No author leaderboards or individual profiling. Author names are personal data.

## 8. Testing requirements

* `pytest` covers unit, integration (pipeline end to end on a small fixture), schema validation and benchmark scoring. Browser tests (Playwright) cover navigation, filters, console errors, mobile layout and the Pyodide worker.
* Never skip, disable or weaken a test to get green. Never report an unexecuted test as passed.

## 9. Evidence and citation standards

* Every factual claim in docs, reports and the app cites a source (official docs, peer-reviewed paper with DOI, or a live measurement with method and n), with a verification date.
* Language rules: "N records in this corpus mention X", never "research shows X". "Associated with", never "causes", unless the study design is experimental and it is reported as the authors' claim.
* NLP evaluation numbers come from `site/data/evaluation.json`, computed on a held-out benchmark. Labels produced with AI assistance are disclosed as **"AI-assisted reference labels, not human gold"**.

## 10. Prohibited assumptions

* That Python (or spaCy) runs at request time on Netlify, or that spaCy runs in Pyodide.
* That `nltk.download()` works in the browser.
* That VADER sentiment measures whether an intervention works. It is an exploratory, sentence-level tone measure.
* That spaCy's published OntoNotes accuracy applies to academic abstracts.
* That co-occurrence or a dependency relation implies causation.
* That a public API makes full text freely reusable.
* That an empty cell in the gap matrix is a proven research gap. It is a *potential* gap requiring human verification.
* That EDUINTEL is a PRISMA-compliant systematic review.

## 11. Useful commands

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
python -m pipeline.acquisition        # developers only: refresh the snapshot
python -m pipeline.build              # full NLP build (local; needs the abstracts file); commit site/data/ afterwards
python -m pipeline.verify             # the exact Netlify build command (ADR-0007)
pytest -q                             # all Python tests
python -m http.server -d site 8000    # serve the built site locally
python scripts/team/validate_team.py  # validate agents, skills and knowledge
```
