---
name: software-architecture-design
description: Define module boundaries, data flow, interfaces and size budgets for EDUINTEL's Python-build plus static-site plus Pyodide system, and record every significant decision as an Architecture Decision Record (ADR). Use when proposing a new component, changing where something runs (build vs. browser), introducing a dependency, or resolving a conflict with the fixed architecture in docs/technical-recommendations.md.
when_to_use: New module or package; a feature that seems to need a server or runtime Python; choosing between alternatives; size or performance budget questions; a doc or agent contradicts the architecture; Phase 7 application design; Phase 10 architecture review.
---

# Software Architecture Design

## Purpose

EDUINTEL has hard platform constraints: Netlify runs Python only at build time, Functions are TS/JS/Go only, there is no runtime server, and spaCy cannot run in Pyodide. Good architecture here means putting each piece of work in the one place it can run, keeping interfaces between agents explicit, and writing down why. This skill keeps the system simple, consistent with those constraints and easy for 18 agents to build in parallel.

## When to use / when not to

Use it for decisions that affect more than one module or agent, or that are hard to reverse: module layout, data flow, JSON contracts, where computation runs, dependencies, budgets, privacy architecture. Do not use it for local implementation details inside one module; those belong to the module owner.

## Procedure

1. **Consult the fixed architecture.** Read `docs/technical-recommendations.md` (component diagram, data flow, pins, budgets), `docs/netlify-architecture.md` (what runs where) and `knowledge/software-architect/README.md`.
2. **Place the work.** For every new capability, answer: developer machine (acquisition), Netlify build (`python -m pipeline.build`), or browser (static JS, or NLTK in the Pyodide module worker)? Netlify Functions/Edge are not used for Python work. If the answer seems to be "a server", redesign as precomputation or in-browser work.
3. **Define the boundary.** Which package owns it (`nlp/...`, `pipeline/...`, `site/js/...`)? What are its inputs and outputs (function signatures or JSON files)? Who consumes it?
4. **Define the interface.** For cross-boundary data, a versioned JSON contract (see `static-json-data-contracts`). For Python modules, typed public functions returning JSON-serialisable data.
5. **Set budgets.** Bytes per file and per page load (Explorer index under about 1.5 MB; site data about 18.6 MB raw, 4.2 MB gzip (measured 2026-12-04; ADR-0006 budget 25 MB); Pyodide cold load 7.63 MiB measured), build time well within Netlify limits, browser latency targets for "Analyze Your Own Research".
6. **Check privacy and honesty constraints.** User text never leaves the browser; no analytics on content; UI labels for the JS matcher ("not the spaCy model"), VADER ("exploratory") and co-occurrence ("not causation").
7. **Consider alternatives.** At least two options, with trade-offs and evidence.
8. **Record an ADR.** Use [adr-template.md](adr-template.md); save as `docs/adr/NNNN-kebab-title.md` (proposed location; confirm with the orchestrator before creating the folder). Status: Proposed → Accepted / Rejected / Superseded by ADR-NNNN.
9. **Hand off.** Tell affected owners what changes, using `structured-handoff`; ask Meta to review contradictions.

## EDUINTEL conventions

- Fixed decisions (only an accepted ADR can change them): Python only at build; Functions TS/JS/Go only; no runtime server; acquisition offline with a committed dated snapshot in `data/raw/`; build `python -m pipeline.build` writes `site/data/`; publish dir `site/`; Python 3.13 via `PYTHON_VERSION`; `nltk==3.9.4`, spaCy 3.8.x, `en_core_web_sm` 3.8.0 wheel, scikit-learn; vanilla JS + SVG; Pyodide 314.0.8 from jsDelivr in a module Web Worker with NLTK data from `site/nltk_data/`; EntityRuler before `ner`, LOWER, canonical ids, exported to `site/data/entity_patterns.json`.
- Package map: `nlp/nltk_layer.py`, `nlp/nltk_core.py` (pure functions shared with the browser), `nlp/spacy_layer.py`, `nlp/patterns/`, `nlp/lexicons/`, `nlp/classification/`, `nlp/advanced/`, `nlp/evaluation/`, `pipeline/acquisition/`, `pipeline/build.py`, `pipeline/export/`, `schemas/`, `docs/adr/`, `site/{index.html,css/,js/,py/,data/,nltk_data/}`, `tests/{unit,integration,browser,benchmarks}`.
- Dependency direction: `pipeline` → `nlp` (never the reverse); `nlp` modules do no file or network I/O; `site/js` reads only `/data/*.json` and `/nltk_data/*`.
- ADR numbering: zero-padded four digits (`0001`), never reused.

## Quality checklist

- [ ] Every component runs in a place where it can actually run on Netlify/browser.
- [ ] Inputs, outputs and owners are named for each new boundary.
- [ ] JSON contracts are versioned and schema-backed.
- [ ] Size and time budgets are stated and measured where possible.
- [ ] Privacy constraints hold (no user text sent anywhere).
- [ ] Alternatives and trade-offs are written down, with sources.
- [ ] ADR written, linked from the affected docs, and owners notified.
- [ ] No contradiction with `docs/technical-recommendations.md` left unresolved.

## Common pitfalls

- Proposing a Python Netlify Function or an external API server "just for" live spaCy; it is out of scope by design.
- Calling OpenAlex during the Netlify build (non-reproducible, rate limits).
- Adding a JS framework and bundler, which adds an npm build step the architecture avoids.
- One huge JSON file instead of an index plus lazy shards.
- Decisions made in chat and never written down, so the next agent re-opens them.
- Over-engineering: abstraction layers with one implementation.

## Who holds this skill

- **Expert ★:** Architect (`software-architect`).
- **Working:** Atlas (`orchestrator`), Meta (`meta-agent`).

## References

- Template: [adr-template.md](adr-template.md)
- Project: [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/netlify-architecture.md](../../../docs/netlify-architecture.md), [docs/advanced-nlp-methods.md](../../../docs/advanced-nlp-methods.md), [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md), [docs/expert-roster.md](../../../docs/expert-roster.md)
- Knowledge: `knowledge/software-architect/`, `knowledge/pyodide-engineer/`, `knowledge/netlify-engineer/`
- Related skills: `static-json-data-contracts`, `python-build-pipelines`, `netlify-deployment`, `structured-handoff`
- Official (Verified: 2026-12-03): [Michael Nygard, "Documenting Architecture Decisions"](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions); [Netlify Functions: get started](https://docs.netlify.com/build/functions/get-started/); [Pyodide in a web worker](https://pyodide.org/en/stable/usage/webworker.html)
