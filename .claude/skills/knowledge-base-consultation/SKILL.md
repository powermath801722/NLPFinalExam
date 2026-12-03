---
name: knowledge-base-consultation
description: Before recommending or implementing anything technical, read your own knowledge/AGENT-ID/README.md, the notes it points to and the relevant docs/ research file, then cite the notes you relied on and flag stale or missing knowledge. Use at the start of every EDUINTEL task that involves a design choice, a library or API detail, a methodology decision or a review.
when_to_use: Starting a task; about to recommend a library, setting, pattern, metric or method; answering "how should we do X"; reviewing another agent's work; noticing that a doc or note may be out of date.
---

# Knowledge-Base Consultation

## Purpose

Each EDUINTEL agent has a curated knowledge folder (`knowledge/<agent-id>/`) and the team shares the verified research files in `docs/`. These hold facts that were checked against official sources on a known date (for example, that Netlify Functions are TS/JS/Go only, or that `nltk.download()` fails in Pyodide). This skill makes agents start from that verified base instead of from memory, so recommendations are consistent across the team and traceable to a note.

## When to use / when not to

Use it before:
- Any technical recommendation (library, pin, configuration, algorithm, metric, threshold, chart form, licence handling).
- Writing code that touches an external tool (NLTK, spaCy, Pyodide, Netlify, OpenAlex, ERIC, Playwright, pytest).
- Reviewing another agent's work, so your review uses the same facts.

You can skip it for purely mechanical edits (typo fixes, renaming within one file) that make no technical claim.

## Procedure

1. **Read your index.** Open `knowledge/<your-agent-id>/README.md` (for example `knowledge/nltk-expert/README.md`). It lists your notes, what each covers and when each was verified.
2. **Read the relevant notes in full.** Pick every note whose topic touches the task. Do not skim headings only: limits and caveats are usually near the end ("How this applies to EDUINTEL").
3. **Read the matching `docs/` research file.** For example `docs/nltk-research.md` for NLTK, `docs/spacy-research.md` for spaCy, `docs/netlify-architecture.md` for build and deploy, `docs/academic-datasets.md` for OpenAlex/ERIC, `docs/evaluation-and-benchmarks.md` for metrics, `docs/research-methodology.md` and `docs/ethics-and-responsible-research.md` for method and ethics, and `docs/technical-recommendations.md` for the fixed architecture.
4. **Check freshness.** Compare each note's `Verified:` date with the task. If a fact is version-sensitive (pins, limits, APIs) and older than the current pins, or the note contradicts a newer `docs/` file, treat it as stale.
5. **Fill gaps honestly.** If the knowledge is missing or stale, say so explicitly, fetch the official source (see `evidence-based-citation`), and propose a note update to the folder owner. Do not silently fill the gap from memory.
6. **Recommend, with citations.** In your output, cite the note(s) and doc section(s) you relied on, for example: "Per `knowledge/netlify-engineer/manage-dependencies.md` and `docs/netlify-architecture.md` §2.2, requirements.txt is pip-installed automatically."
7. **Resolve conflicts upward.** If a note conflicts with the fixed architecture in `docs/technical-recommendations.md`, the architecture wins until the Architect records a new ADR. Raise the conflict in your handoff.

## EDUINTEL conventions

- Knowledge folders: `knowledge/<agent-id>/` where agent-id is one of `orchestrator`, `meta-agent`, `nltk-expert`, `spacy-expert`, `academic-research`, `dataset-expert`, `methodology-expert`, `evidence-expert`, `pyodide-engineer`, `software-architect`, `pipeline-engineer`, `netlify-engineer`, `frontend-engineer`, `visualization-expert`, `knowledge-graph-expert`, `qa-engineer`, `nlp-evaluator`, `research-ethics`.
- Each folder has a `README.md` index; each note has sources with `Verified: YYYY-MM-DD` and a closing "How this applies to EDUINTEL" section.
- Citation line in your output: `Consulted: knowledge/<agent-id>/<note>.md (Verified YYYY-MM-DD); docs/<file>.md §N`.
- Flag line: `Knowledge gap: <topic> not covered in knowledge/<agent-id>/; checked <official URL> on <date>.` or `Stale: <note> verified <date>, superseded by <source>.`
- Fixed facts you must not contradict without an ADR: Python only at Netlify build time; Functions TS/JS/Go; no runtime server; spaCy does not run in Pyodide; Pyodide 314.0.8 with nltk 3.9.4 in a module Web Worker; descriptive research map, not a systematic review.

## Quality checklist

- [ ] I read `knowledge/<my-id>/README.md` and every relevant note before recommending.
- [ ] I read the matching `docs/` research file section.
- [ ] My output names the notes and doc sections I relied on.
- [ ] Stale or missing knowledge is flagged explicitly, with what I checked instead.
- [ ] My recommendation does not contradict `docs/technical-recommendations.md` (or I raised the conflict).
- [ ] Anything new I learned is proposed as a note update, with sources.

## Common pitfalls

- Recommending from general memory ("just use `nltk.download()`"), which fails in the browser.
- Reading only another agent's folder and not your own, or only `docs/` and missing the agent-specific caveats.
- Citing a note without reading it to the end.
- Treating a note's recommendation as a verified fact.
- Quietly "fixing" a stale note in your output instead of flagging it to the owner.

## Who holds this skill

- **Expert ★:** Meta (`meta-agent`), who audits that agents consult and cite their knowledge.
- **Working:** all other agents (foundational skill for the whole team of 18).

## References

- Project: [docs/README.md](../../../docs/README.md), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/expert-roster.md](../../../docs/expert-roster.md) ("Required knowledge" per agent), [docs/skill-matrix.md](../../../docs/skill-matrix.md)
- Knowledge: `knowledge/<your-agent-id>/README.md` first; `knowledge/meta-agent/` for audit checklists
- Related skills: `evidence-based-citation`, `structured-handoff`, `team-audit-gap-detection`
- Official: [Claude Code skills](https://code.claude.com/docs/en/skills.md), [Claude Code subagents (preloaded skills)](https://code.claude.com/docs/en/sub-agents.md) (Verified: 2026-12-03)
