---
name: team-audit-gap-detection
description: Independently audit the EDUINTEL team and project for missing expertise, overlapping roles, contradictions between docs, agents, skills and code, unverified claims and missing documentation, and file concrete, prioritised, evidence-backed findings with proposed fixes. Use for the team validation (docs/team-validation.md), the Phase 10 whole-project audit (reports/meta-audit.md), or whenever something looks inconsistent.
when_to_use: After the roster, agents or skills change; before a phase gate or final delivery; when two documents or agents disagree; spot-checking claims in docs/ or reports/; checking .claude/agents and .claude/skills files against team_data.py and the official format.
---

# Team Audit and Gap Detection

## Purpose

A team of 18 agents can drift: a skill nobody really owns, two agents doing the same thing, a doc that still says `python -m pipeline` after the architecture fixed `python -m pipeline.build`, a number in the app with no source. This skill is the independent check. It finds those problems with evidence, ranks them, and proposes concrete fixes, without editing other agents' work directly.

## When to use / when not to

Use it for whole-team or whole-project audits and targeted consistency checks. Do not use it to rewrite other agents' deliverables (file findings; owners fix), and never invent problems to appear thorough: "no issues found in X" is a valid result when it is checked.

## Procedure

1. **Scope.** Agree the scope with the orchestrator: team configuration, a phase, or the whole project. List the artifacts in scope.
2. **Consult.** `knowledge/meta-agent/README.md` (audit checklists, Claude Code configuration rules), `docs/technical-recommendations.md` (fixed architecture), `scripts/team/team_data.py` (single source of truth for the team).
3. **Run mechanical checks first.**
   - `python scripts/team/team_data.py` (its validator prints `OK: ...` or a list of errors).
   - Regenerate and diff generated docs: `python scripts/team/generate_docs.py` then `git diff --stat docs/` (generated docs must not drift).
   - Every skill id in `team_data.py` has `.claude/skills/<id>/SKILL.md`; frontmatter starts on line 1; `name` equals the directory; description plus `when_to_use` under 1,536 characters; no `disable-model-invocation` on skills that agents preload.
   - Every agent has `knowledge/<agent-id>/README.md` and its notes carry `Verified:` dates.
4. **Check coverage.** For each phase and deliverable, is there an expert owner and at least one working holder (reviewer)? Are there needed abilities no skill covers?
5. **Check overlap and complexity.** Two agents or skills with the same responsibility; roles whose work is trivial; steps that add cost without value.
6. **Check contradictions.** Compare claims across `docs/`, `.claude/agents/`, `.claude/skills/`, `knowledge/` and code against the fixed architecture: build command, publish dir, Python version, pins, Pyodide version and worker type, spaCy-in-browser wording, VADER wording, "research map" vs. "systematic review", deploy gate.
7. **Spot-check claims.** Sample factual claims (versions, limits, numbers, quotes) and open their cited sources. Unsourced or unverifiable claims become findings.
8. **Check honesty rules in outputs.** Metrics with n and definitions; AI-assisted labels disclosed; gaps labelled "potential gaps requiring human verification"; co-occurrence not presented as causation; attribution on abstracts.
9. **Write findings** using [audit-rubric.md](audit-rubric.md): ID, severity, location (file and line), evidence, why it matters, proposed fix, owner.
10. **Hand off and re-check.** The orchestrator decides adoption. Mark a finding resolved only after re-checking the fixed artifact yourself.

## EDUINTEL conventions

- Outputs: `docs/team-validation.md` (team audit and its resolution, Step 5; detailed findings in `reports/meta-team-audit.md`), `reports/meta-audit.md` (Phase 10 project audit).
- Severity: **Blocking** (breaks the build, misstates evidence, violates privacy/licensing, contradicts the fixed architecture) · **Major** (likely to cause wrong work or rework) · **Minor** (clarity, consistency) · **Suggestion**.
- Finding ID: `MA-###` for project audit, `TV-###` for team validation.
- Evidence format: `path:line` plus a short quote, or a command and its output.

## Quality checklist

- [ ] Scope and artifact list written down.
- [ ] Mechanical checks run, with commands and outputs recorded.
- [ ] Coverage, overlap, contradiction, claim and honesty checks each done (or explicitly out of scope).
- [ ] Every finding cites a file and line or a source.
- [ ] Blocking issues separated from suggestions.
- [ ] Each finding has a proposed fix and an owner.
- [ ] No finding marked resolved without a re-check.
- [ ] No invented or speculative problems presented as facts.

## Common pitfalls

- Auditing from memory of the architecture instead of the current docs.
- Vague findings ("docs could be clearer") with no location or fix.
- Fixing other agents' files directly, which hides the problem from the owner and the log.
- Treating a style preference as a blocker.
- Missing generated-file drift because the Markdown was checked but `team_data.py` was not.

## Who holds this skill

- **Expert ★:** Meta (`meta-agent`).
- **Working:** Atlas (`orchestrator`).

## References

- Rubric: [audit-rubric.md](audit-rubric.md)
- Project: [docs/expert-roster.md](../../../docs/expert-roster.md), [docs/skill-matrix.md](../../../docs/skill-matrix.md), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/README.md](../../../docs/README.md), `scripts/team/team_data.py`, `scripts/team/generate_docs.py`
- Knowledge: `knowledge/meta-agent/`, `knowledge/orchestrator/`
- Related skills: `evidence-based-citation`, `knowledge-base-consultation`, `orchestration-parallel-planning`
- Official (Verified: 2026-12-03): [Claude Code skills (frontmatter reference, 1,536-character listing cap)](https://code.claude.com/docs/en/skills.md); [Claude Code subagents (frontmatter, preloaded skills)](https://code.claude.com/docs/en/sub-agents.md)
