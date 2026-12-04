---
name: structured-handoff
description: Hand work between EDUINTEL agents through an explicit written contract listing inputs consumed, outputs produced (paths and JSON shapes), assumptions, verification done, open risks and the next owner. Use whenever you finish a task, pass files or a JSON contract to another agent, report back to the orchestrator, or depend on someone else's output.
when_to_use: Finishing a subtask; returning results to Atlas; delivering a data file, module or fixture another agent consumes; blocking on another agent; changing a shape someone else reads.
---

# Structured Handoff

## Purpose

EDUINTEL is built by 18 agents working in parallel. Work moves between them constantly: Curator's snapshot feeds Pipeline, Syntax's sentence offsets feed Lex, Lex's NLTK functions feed Pyodide, the JSON files feed Interface and Visual. If a handoff is implied ("it's in the folder") the next agent guesses, and guesses break contracts silently. This skill makes every handoff a short written contract that the next owner can act on without asking.

## When to use / when not to

Use it:
- At the end of every task, in your final report to the orchestrator.
- When you produce a file, module, schema, fixture or decision another agent will consume.
- When you are blocked on another agent (write what you need, in the same format).
- When you change an existing shape or path (also bump the schema version; see `static-json-data-contracts`).

You do not need a full handoff for an answer to a quick question that produces no artifact, but still state the evidence behind it.

## Procedure

1. **List inputs consumed.** Exact paths, versions and dates, for example `data/raw/snapshot-2026-12-01.json` (sha256 prefix), `docs/spacy-research.md` §4.
2. **List outputs produced.** Exact paths, and for JSON the top-level shape and `schema_version`. Point to the schema file (`schemas/<name>.schema.json`) or include a short example.
3. **State what was verified.** Commands you ran and their results (`pytest tests/unit -q` → 42 passed), measurements with n. Do not report unexecuted checks as passed.
4. **State assumptions.** Anything you took as given that, if false, breaks the output (for example "spaCy owns sentence boundaries; offsets are character offsets into the cleaned abstract").
5. **State open risks and known gaps.** Unverified items, failing edge cases, TODOs, size-budget concerns.
6. **Name the next owner and the action.** One agent id and what they should do next; name reviewers separately.
7. **Write it down.** Use [handoff-template.md](handoff-template.md). Put it in your final message; for long-lived contracts also add it to the relevant doc or `reports/` file.

## EDUINTEL conventions

- Agent ids (use these, not display names alone): `orchestrator`, `meta-agent`, `nltk-expert`, `spacy-expert`, `academic-research`, `dataset-expert`, `methodology-expert`, `evidence-expert`, `pyodide-engineer`, `software-architect`, `pipeline-engineer`, `netlify-engineer`, `frontend-engineer`, `visualization-expert`, `knowledge-graph-expert`, `qa-engineer`, `nlp-evaluator`, `research-ethics`.
- Paths are repo-relative: `nlp/nltk_layer.py`, `nlp/spacy_layer.py`, `pipeline/build.py`, `pipeline/export/`, `data/raw/`, `data/processed/`, `data/annotations/`, `site/data/*.json`, `tests/{unit,integration,browser,benchmarks}`, `reports/`.
- Key standing contracts:
  - Syntax → Lex: spaCy owns sentence boundaries; NLTK consumes `{"record_id": "W123", "sentences": [[start, end], ...]}` character offsets (ADR-0002).
  - Syntax → Pyodide/Interface: `site/data/entity_patterns.json` for the JS matcher, labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
  - Curator → Pipeline: dated snapshot in `data/raw/` plus `data/metadata/manifest.json`.
  - Pipeline → front end: `site/data/*.json` with `schema_version` and provenance.
  - Validation → app: `site/data/evaluation.json` (no hand-typed metrics).
- The handoff header is `## Handoff: <task> → <next-owner-id>`.

## Quality checklist

- [ ] Inputs: exact paths, versions or dates.
- [ ] Outputs: exact paths, JSON shapes or schema references, `schema_version`.
- [ ] Verification: real commands and results; nothing claimed that was not run.
- [ ] Assumptions listed.
- [ ] Open risks and unverified items listed (or "none known").
- [ ] Exactly one next owner, with a concrete action.
- [ ] Breaking changes flagged with the consumers that must update.

## Common pitfalls

- "Done, see the folder." Without paths and shapes the next agent has to reverse-engineer your work.
- Claiming tests passed without running them, or summarising a partial run as green.
- Changing a JSON field name without bumping `schema_version` or telling consumers.
- Handing off to "the team". A handoff without one named owner is not picked up.
- Hiding a known failure in prose; put it under open risks.

## Who holds this skill

- **Expert ★:** Atlas (`orchestrator`), Architect (`software-architect`).
- **Working:** all other agents (foundational skill for the whole team of 18).

## References

- Template: [handoff-template.md](handoff-template.md)
- Project: [docs/expert-roster.md](../../../docs/expert-roster.md) (collaboration structure, phases, "Depends on"), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) (data flow), [docs/spacy-research.md](../../../docs/spacy-research.md) and [docs/nltk-research.md](../../../docs/nltk-research.md) (the Lex↔Syntax offset contract)
- Knowledge: `knowledge/orchestrator/`, `knowledge/software-architect/`
- Related skills: `static-json-data-contracts`, `orchestration-parallel-planning`
- Official: [Claude Code subagents](https://code.claude.com/docs/en/sub-agents.md) (Verified: 2026-12-03)
