# ADR template (after Michael Nygard, 2011)

Save as `docs/adr/NNNN-kebab-title.md` (proposed location). Keep it to one page. Never edit an accepted ADR's decision; supersede it with a new ADR.

```markdown
# ADR-NNNN: <Short decision title>

**Status:** Proposed | Accepted | Rejected | Superseded by ADR-NNNN
**Date:** YYYY-MM-DD
**Deciders:** software-architect (owner), <other agent-ids>; project lead for scope changes
**Consulted:** knowledge/<agent-id>/<note>.md, docs/<file>.md §N

## Context

<The forces at play: the requirement, the platform constraints (build-time-only Python on Netlify,
Functions TS/JS/Go only, no runtime server, spaCy not in Pyodide), budgets, privacy, methodology.
Facts carry sources or [MEASURED] notes.>

## Options considered

| Option | Where it runs | Pros | Cons | Evidence |
|---|---|---|---|---|
| A | build / browser / developer machine | | | |
| B | | | | |

## Decision

<"We will ..." in full sentences. Name modules, paths, JSON files and owners.>

## Consequences

- Positive: ...
- Negative / risks: ...
- Follow-up tasks (owner → action): ...
- Docs to update: ...
```

## Example titles

- ADR-0001: Precompute all spaCy analyses at build time; live text uses NLTK in Pyodide plus a JS pattern matcher
- ADR-0002: Commit a dated OpenAlex/ERIC snapshot; the Netlify build never calls the APIs
- ADR-0003: Shard per-record detail JSON (50 records per shard per ADR-0006; this template example predates it) and lazy-load it
