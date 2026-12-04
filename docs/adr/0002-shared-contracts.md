# ADR-0002: Shared contracts (sentence offsets, Pyodide worker protocol, entity ids)

**Status:** Accepted, 2026-12-04

## 1. Sentence-offset contract (Lex ↔ Syntax), resolves TV-002
spaCy owns corpus sentence boundaries (its parser handled *et al.* and *e.g.* correctly, `docs/spacy-research.md`). For every record, the spaCy layer emits:
```json
{"record_id": "W123", "sentences": [[0, 142], [143, 301]]}
```
Each entry is a `[start_char, end_char)` pair into the cleaned abstract text, sorted and non-overlapping. The NLTK layer consumes these offsets and never re-splits corpus text. Both `spacy-pipeline-engineering` and `structured-handoff` use exactly this shape.

## 2. Pyodide worker message protocol (Pyodide ↔ Interface), resolves TV-007
Defined once here, implemented in `site/js/pyodide-worker.mjs` (owner: Pyodide). The UI (owner: Interface) only consumes it.

| Direction | Message |
|---|---|
| page → worker | `{"type": "analyze", "id": <int>, "text": <string>}` |
| worker → page | `{"type": "status", "stage": "loading-pyodide" \| "loading-nltk" \| "loading-data" \| "ready" \| "analyzing"}` |
| worker → page | `{"type": "result", "id": <int>, "result": {...}}` (shape: `schemas/live_result.schema.json`) |
| worker → page | `{"type": "error", "id": <int \| null>, "message": <string>}` |

The page applies a 60 s readiness timeout (a starting value; the CSP failure mode is a silent hang, `knowledge/pyodide-engineer/security-csp.md`). Interface depends on Pyodide for this contract, but Pyodide does not depend on Interface.

## 3. Entity ids, resolves TV-016
Canonical EntityRuler ids are lower-case **snake_case** (`gpt_4`, `chatgpt`, `k_12`, `randomized_controlled_trial`).

## 4. Browser/corpus parity labelling, resolves TV-017
The browser splits sentences with NLTK Punkt (with the abbreviation patch), while the corpus uses spaCy sentences. The live panel must state: **"Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus uses spaCy sentence boundaries, so results can differ slightly."**
