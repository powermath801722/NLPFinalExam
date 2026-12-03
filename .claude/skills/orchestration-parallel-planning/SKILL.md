---
name: orchestration-parallel-planning
description: Break EDUINTEL work into a dependency graph, launch every task whose inputs are ready in parallel, wait only on real handoffs, track milestones across Phases 1-13 and integrate results; no Netlify production deploy without the project lead's explicit go-ahead. Use when planning a phase or feature, dispatching specialist subagents, re-planning after a blocker, or integrating outputs into the final delivery.
when_to_use: The project lead gives a goal; starting or re-planning a phase; deciding which agents to launch now; a specialist is blocked or two outputs conflict; writing the integration log or executive summary.
---

# Orchestration and Parallel Planning

## Purpose

EDUINTEL has 18 agents and 13 phases. Running them one after another wastes most of the team's time; running them without a plan produces conflicting outputs. This skill turns the project lead's goals into a dependency graph, starts everything that can start, waits only where one task truly needs another's output, and integrates the results into one verified product.

## When to use / when not to

Use it for multi-agent work: phases, features that span NLP, pipeline and front end, reviews and final delivery. Do not use it to do specialist work yourself; route each task to its single accountable owner (see `docs/expert-roster.md`).

## Procedure

1. **Consult.** Read `CLAUDE.md` (if present), `docs/README.md`, `docs/technical-recommendations.md`, `docs/expert-roster.md` (phases and owners) and `knowledge/orchestrator/README.md`.
2. **Restate the goal and acceptance criteria.** Concrete, testable criteria (files, tests, measurements), confirmed with the project lead when ambiguous.
3. **Decompose.** One task = one owner, one deliverable, explicit inputs and outputs (paths, JSON shapes). Use [plan-template.md](plan-template.md).
4. **Draw the dependency graph.** An edge exists only when a task needs another task's *output* (a file, contract, decision). Shared topic, the same phase number or "it would be nice to see it first" are not dependencies.
5. **Break false dependencies.** Agree the contract first (Architect), then let producers and consumers work in parallel on fixtures; for example, Interface and Visual build against fixture JSON while Pipeline builds the real export (Phase 7 "can start on fixtures").
6. **Launch every task whose inputs are ready in parallel.** In one dispatch, start all ready subagents (background subagents run concurrently). Give each a self-contained brief: goal, inputs, outputs, constraints, skills to apply, handoff format.
7. **Wait only on real handoffs.** When a task finishes, read its structured handoff, mark its outputs available, and immediately launch every task that just became ready. Do not wait for a whole phase to finish if downstream inputs already exist.
8. **Track milestones.** Keep a status table (ready / running / blocked-on / done / verified) and an integration log with evidence (commands, test counts, file paths).
9. **Integrate and verify.** Check outputs against their contracts; run or request the tests; resolve conflicts by evidence and the fixed architecture, never by overruling a specialist's verified finding without a written reason.
10. **Run reviews in parallel.** Phase 10 pairings (Lex↔Syntax, Scholar+Evidence, Curator+Ethics, Architect+Netlify, Meta) run at the same time; material findings are resolved before delivery.
11. **Gate deployment.** Netlify readiness (Phase 12) can be prepared and verified on Deploy Previews, but **there is no Netlify production deploy without the project lead's explicit go-ahead**.
12. **Summarise with verified claims only.** The executive summary states what was built and measured, with evidence, and what remains open.

## EDUINTEL conventions

- Phases (from `docs/expert-roster.md`): 1 research and data acquisition (Scholar, Curator, Method, Ethics; waits on nothing); 2 taxonomy; 3 NLTK (Lex); 4 spaCy (Syntax); 5 evidence and methodology analysis; 6 advanced intelligence; 7 application; 8 interactive analysis (Pyodide, Interface); 9 evaluation and QA; 10 peer review; 11 documentation (ongoing); 12 Netlify readiness; 13 final delivery.
- Typical parallel starts: Phase 1 agents all at once; Architect's JSON contracts alongside Phase 1; Lex and Syntax as soon as the development sample and contracts exist; Validation's annotation guidelines and benchmark selection before rules are tuned; Interface/Visual on fixtures.
- Real handoffs to wait for: development sample (Curator) → Lex/Syntax; sentence-offset contract (Syntax) → Lex; NLTK functions (Lex) → Pyodide; JSON contracts (Architect) → everyone who exports or reads data; benchmark annotations → Phase 9 metrics.
- Status file (recommended): `reports/integration-log.md`.

## Quality checklist

- [ ] Goal and acceptance criteria written down.
- [ ] Every task has exactly one owner and a defined output.
- [ ] Every dependency edge points to a concrete output, not a phase.
- [ ] All ready tasks were launched in parallel; none waited without a real handoff.
- [ ] Every completed task has a structured handoff with evidence.
- [ ] Conflicts resolved with documented reasons.
- [ ] No production deploy without the project lead's explicit go-ahead.
- [ ] Summary contains only verified claims.

## Common pitfalls

- Serialising work "to be safe": waiting for Phase 3 to finish before starting Phase 4 when both only need the development sample.
- Launching dependants before their contract exists, which produces incompatible JSON.
- Doing specialist work silently instead of routing it.
- Accepting "done" without a handoff or evidence.
- Briefs that rely on context the subagent does not have; subagents start fresh.
- Deploying to production because the build is green.

## Who holds this skill

- **Expert ★:** Atlas (`orchestrator`).
- **Working:** Meta (`meta-agent`).

## References

- Template: [plan-template.md](plan-template.md)
- Project: [docs/expert-roster.md](../../../docs/expert-roster.md) (phases, owners, "Depends on"), [docs/skill-matrix.md](../../../docs/skill-matrix.md), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md)
- Knowledge: `knowledge/orchestrator/`, `knowledge/meta-agent/`
- Related skills: `structured-handoff`, `team-audit-gap-detection`, `software-architecture-design`
- Official (Verified: 2026-12-03): [Claude Code subagents (background and parallel runs, preloaded skills)](https://code.claude.com/docs/en/sub-agents.md); [Claude Code skills](https://code.claude.com/docs/en/skills.md)
