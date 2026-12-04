# ADR-0004: Implementation ownership, phase plan and benchmark integrity

**Status:** Accepted, 2026-12-04

## Ownership (one accountable owner per deliverable), resolves TV-004 and TV-006
| Deliverable | Implementing owner | Specification / review |
|---|---|---|
| `nlp/nltk_layer.py`, `nlp/nltk_core.py` (pure functions shared with the browser), `nlp/lexicons/` (hedges, boosters, negators, domain stopwords) | Lex | Validation |
| `nlp/spacy_layer.py`, `nlp/patterns/` | Syntax | Validation |
| `nlp/classification/` (taxonomy, study design, claim/limitation/causal cues) | **Pipeline** | Scholar (taxonomy), Method (design rules), Evidence (claim and causal cues) write the specs in `data/metadata/*.json` |
| `nlp/advanced/{tfidf,topics,trends,gaps}.py` | **Pipeline** | Lex (statistics), Evidence (gaps) |
| `nlp/advanced/graph.py`, `site/data/graph.json` | Graph | Syntax |
| `pipeline/acquisition/`, `data/raw/`, `data/metadata/{manifest,dedup_log,flow_counts}.json` | Curator | Method, Ethics |
| `pipeline/build.py`, `pipeline/export/` (writes every file in `site/data/`; the **content** of each file is owned by the module owner in this table), `requirements.txt`, `site/nltk_data/*.zip`, the copy `site/py/nltk_core.py` | Pipeline | Architect (schemas), Pyodide (browser data list) |
| `schemas/`, `docs/architecture.md`, ADRs | Architect | Meta |
| `site/js/charts.js` | Visual | Interface |
| `site/index.html`, `site/css/`, `site/js/app.js` and views | Interface | Visual, Quality |
| `site/js/pyodide-worker.mjs`, `site/py/live_nltk.py` (a thin wrapper importing a copy of `nlp/nltk_core.py`) | Pyodide | Lex |
| `nlp/evaluation/`, `data/annotations/`, `reports/nlp-evaluation.md` | Validation | Method |
| `netlify.toml`, `docs/deploy.md` | Netlify | Architect gate in Phase 12 |
| The "not a systematic review" statement, flow-diagram labels | Method | Ethics |

## Phase plan, resolves TV-005
The phase table now lives in `scripts/team/team_data.py` (`PHASES`). Changes: Validation joins Phases 3–4 to fix evaluation criteria before rules are tuned. Pipeline implements Phases 5–6 and builds the integration skeleton from Phase 3. Phases 3–4 consume the ADR-0001/0002 contracts and the Phase 1 development sample.

## Benchmark integrity, resolves TV-012
* Development sample: `data/annotations/dev/`. Held-out benchmark: `data/annotations/benchmark/`. The two id sets are disjoint, and `tests/benchmarks/test_benchmark_integrity.py` asserts it.
* The benchmark's record ids and sha256 hash are frozen in `data/annotations/benchmark/FROZEN.json` **before** rules are tuned. Rule and lexicon files must not contain benchmark text (also tested).
* Benchmark annotators: Validation, plus a second independent pass. **Spec and rule authors (Lex, Syntax, Pipeline, Method, Scholar, Evidence) are never the sole annotator of a component they specified.** Every benchmark label set has a second independent pass and recorded agreement.
* Error analysis and tuning use the dev split only. The benchmark is re-scored once per release, and the number of benchmark runs is counted and reported in `site/data/evaluation.json`.
* Domain vs export ownership: the domain agent owns a file's content and module; Pipeline owns the export code that writes it.
* If labels are produced with AI assistance, they are disclosed as "AI-assisted reference labels, not human gold".

## Preload trimming, resolves TV-022
Skills an agent holds only for review are not preloaded. They stay available on demand through the Skill tool and are listed in the agent file (`on_demand` in `team_data.py`).
