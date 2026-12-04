# Module boundaries for the planned EDUINTEL repository

> **Superseded in part by ADR-0004 (2026-12-04):** browser code shares `nlp/nltk_core.py` (not `nltk_layer.py`); `pipeline/export` (Pipeline) copies it to `site/py/nltk_core.py`, and a parity test compares the two outputs.

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 against the fixed architecture in the Step 5 brief, `docs/technical-recommendations.md` and the ownership lists in `docs/expert-roster.md`

This note is a design document, not a summary of external documentation. Its external facts (what runs where, file limits, worker types) are cited from the other notes in this folder.

## Layers and the one-way dependency rule

```text
 data/raw, data/metadata, data/annotations      (committed inputs; no code)
          │ read by
          ▼
 nlp/  (pure analysis library: text in → JSON-serialisable dicts out)
   nltk_layer.py   spacy_layer.py   patterns/   lexicons/
   classification/ (taxonomy, study design, claims/limitations/causal cues)
   advanced/       (tfidf, topics, similarity, trends, gaps, graph)
   evaluation/     (scores against data/annotations benchmark)
          │ imported by
          ▼
 pipeline/  (orchestration and I/O)
   acquisition/  ── developer-run only; network; NEVER imported by build.py
   build.py      ── reads snapshot, calls nlp/, calls export/
   export/       ── writes site/data/**, schemas, sizes report, NLTK zips, patterns
          │ writes files into
          ▼
 site/  (static publish dir; no Python executed on the server)
   index.html  css/  js/  data/  nltk_data/  (py/ for Pyodide-side scripts)
          ▲ verified by
 tests/{unit, integration, browser, benchmarks}      reports/ (human-readable outputs)
```

Rules:

1. **`nlp/` is pure.** No file or network I/O, no `print`, no reading environment variables. Functions take strings/records and return plain dicts/lists. This makes them unit-testable and lets the Pyodide side reuse NLTK-only functions where it makes sense.
2. **`nlp/` must not import `pipeline/`**, and `nlp/nltk_layer.py` must not import spaCy, so that NLTK-only code can run in Pyodide (where spaCy does not exist).
3. **`pipeline/acquisition/` is isolated.** It is the only code that touches the network and the only code that may need API keys (from the developer's environment). `pipeline/build.py` must not import it; a test asserts this (for example by scanning imports).
4. **`pipeline/export/` is the only writer to `site/data/`**, and the only owner of JSON shapes; every file it writes has a schema (`json-schema-data-contracts.md`).
5. **`site/js/` reads only `site/data/`** (same-origin) and jsDelivr (Pyodide). It never assumes Python field names that are not in a schema.
6. **`tests/` may import anything**; production code never imports tests.

## Interfaces between modules

| Boundary | Contract | Owner (from `docs/expert-roster.md`) |
|---|---|---|
| acquisition → build | `data/raw/snapshot-*.json` + `data/metadata/manifest.json` (query, dates, counts, sha256) | Curator (`dataset-expert`) |
| taxonomy → classification | `data/metadata/taxonomy.json` | Scholar (`academic-research`) |
| NLTK layer | `nlp/nltk_layer.py`, `nlp/lexicons/*.json` | Lex (`nltk-expert`) |
| spaCy layer | `nlp/spacy_layer.py`, `nlp/patterns/entity_patterns.jsonl` → `site/data/entity_patterns.json` | Syntax (`spacy-expert`) |
| build → site | `pipeline/build.py`, `pipeline/export/*` → `site/data/*.json` | Pipeline (`pipeline-engineer`) |
| graph | `nlp/advanced/graph.py` → `site/data/graph.json` | Graph (`knowledge-graph-expert`) |
| evaluation | `data/annotations/*`, `nlp/evaluation/*` → `site/data/evaluation.json` | Validation (`nlp-evaluator`) |
| browser Python | `site/js/pyodide-worker.mjs`, `site/py/live_nltk.py`, `site/nltk_data/*.zip` | Pyodide (`pyodide-engineer`) |
| UI | `site/index.html`, `site/css/*`, `site/js/*` | Interface (`frontend-engineer`) |
| charts | `site/js/charts.js` | Visual (`visualization-expert`) |
| deploy | `netlify.toml`, `requirements.txt` (with Pipeline) | Netlify (`netlify-engineer`) |
| tests | `tests/**` | Quality (`qa-engineer`) |

The architect owns the contracts in the middle column (schemas, ADRs), not the implementations.

## Suggested Python signatures

```python
# nlp/nltk_layer.py  (pure; also importable in Pyodide)
def analyse_text(text: str, *, lexicons: dict[str, list[str]]) -> dict: ...

# nlp/spacy_layer.py  (build only)
def build_nlp(patterns_path: Path) -> "spacy.Language": ...       # ruler before "ner", LOWER, ids
def analyse_docs(nlp, records: Iterable[dict], batch_size: int = 64) -> Iterator[dict]: ...

# pipeline/build.py
def main(snapshot: Path, out: Path = Path("site")) -> int: ...     # returns exit code

# pipeline/export/writer.py
def write_json(obj: dict, path: Path, schema: Path) -> int: ...    # validates, returns bytes written
```

## Shared code between build and browser

`site/py/live_nltk.py` runs in Pyodide. To keep build and browser behaviour identical, it should be **generated or copied by `pipeline/export/`** from `nlp/nltk_layer.py` (plus the lexicons as JSON), not hand-maintained twice. A test compares outputs of both on fixed sample sentences (same nltk 3.9.4 on both sides).

## Anti-patterns to reject in review

- `pipeline/build.py` calling OpenAlex or ERIC (breaks reproducibility; acquisition is developer-run).
- `site/js/` computing corpus statistics that should be precomputed (slow and inconsistent with the methodology report).
- A JS module re-implementing spaCy features beyond the exported patterns, or labelling matcher output as spaCy.
- Writing anything outside `site/` that the UI needs (it will not be deployed).
- One giant `site/data/all.json` (breaks the size budgets in `static-data-architecture.md`).

## How this applies to EDUINTEL

Use this note when creating directories in the implementation phase and when reviewing pull requests: check the import direction, check that each new `site/data/` file has an owner and a schema, and check that `nlp/` stays pure. Disagreements about ownership go to the orchestrator; changes to a boundary go into an ADR.

## Sources

- Step 5 brief, fixed architecture and planned layout (project-internal, read 2026-12-03)
- `docs/technical-recommendations.md` §4.1 component diagram (project-internal)
- `docs/expert-roster.md`, agent output lists (project-internal)
- Netlify, Build configuration overview ("Only files in the publish directory are deployed"): https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Pyodide constraints (spaCy unavailable, module worker): `pyodide-constraints.md` in this folder, sourced from https://pyodide.org/en/stable/project/changelog.html (Verified: 2026-12-03)
