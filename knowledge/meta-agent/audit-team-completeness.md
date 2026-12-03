# Audit checklist: team completeness, overlap and complexity

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03 · **Deliverable fed:** `docs/team-validation.md`

The aim is to find **missing expertise, redundant roles, excess complexity and broken configuration** in the 18-agent team, and to report each as a numbered, cited finding. Every check below names the evidence to collect, so a result can be re-checked.

## A. Required roles and coverage

- [ ] The four required roles exist: `orchestrator`, `meta-agent`, `nltk-expert`, `spacy-expert` (project brief; `validate_team.py REQUIRED_ROLES`).
- [ ] Every deliverable named in `docs/technical-recommendations.md` §4 and the planned repo layout has exactly **one** owning agent in `docs/expert-roster.md` (for example `pipeline/build.py` → Pipeline, `schemas/*.json` → Architect, `site/data/evaluation.json` → Validation, `netlify.toml` → Netlify).
- [ ] Every phase 1–13 in "Execution phases and owners" has at least one lead, and every lead's profile lists a deliverable for that phase.
- [ ] Each required collaboration (Lex↔Syntax contract; Scholar+Method+Evidence; Curator+Method+Ethics; Validation+Lex+Syntax) appears in **both** partners' "Depends on" or responsibilities.
- [ ] Every skill in `docs/skill-matrix.md` has at least two holders (no single point of failure), and each ★ expert holder is plausible for the role.

## B. Overlap and redundancy

- [ ] No two agents own the same output path (grep the Deliverables lists for duplicates).
- [ ] Shared skills are justified by different **uses** (for example `hedging-negation-analysis` is used by Lex for lexicons and by Evidence for claim rules). Flag pairs whose responsibilities are word-for-word similar.
- [ ] Review pairs in Phase 10 never review their own work (Architect+Netlify review deploy feasibility, not code they wrote alone).

## C. Configuration actually loads

- [ ] One file per agent in `.claude/agents/`; frontmatter on line 1; `name` == roster id; `description` present (see `subagent-config-rules-and-failure-modes.md`).
- [ ] `model` matches the roster table (9 Opus, 8 Sonnet, 1 Haiku), and the model reason in `docs/agent-brains.md` matches the task risk.
- [ ] `tools` match each role's boundaries: reviewers/auditors without Write/Edit where they must not edit; only agents that delegate have `Agent`.
- [ ] Every `skills:` entry exists as `.claude/skills/<id>/SKILL.md`; ≤ 32 per agent; none set `disable-model-invocation: true`.
- [ ] Every agent has `knowledge/<id>/README.md` plus ≥ 5 notes with links and "Verified:" dates; each note ends with "How this applies to EDUINTEL".
- [ ] **Live check:** in a session, each of the 18 agents is visible (`/agents` or the `@` typeahead). A file that exists but is skipped fails silently.

## D. Excess complexity

- [ ] Is any agent's whole job a sub-bullet of another's? Candidates to examine: Graph vs Visual (graph rendering), Netlify vs Pipeline (build command). Recommend a merge only with evidence of duplicated deliverables, not on intuition.
- [ ] Is any Opus assignment hard to justify against the roster's stated rule (Opus where a reasoning error would invalidate research conclusions or cascade)? Is any Sonnet/Haiku role actually high-risk?
- [ ] The number of handoffs on the critical path (see `knowledge/orchestrator/phase-plan-dependency-graph.md`). Every extra hop is latency and a context-loss risk.

## E. Instructions and boundaries

- [ ] Each agent file instructs reading `CLAUDE.md` and `knowledge/<id>/` before acting (`validate_team.py` checks this text).
- [ ] Boundaries cover each prohibited assumption in `CLAUDE.md` §10 for the agent most likely to make it (for example Pyodide: "spaCy does not run in Pyodide"; Lex: "VADER is not evidence").
- [ ] No agent instruction contradicts `CLAUDE.md` (run the contradiction procedure in `audit-contradiction-detection.md`).

## Finding format

```markdown
### F-<nn> [blocking|major|minor] <one-line problem>
Evidence: <file>:<line> (what it says) and <file>:<line> (what conflicts)
Impact: <who or what breaks, and how>
Recommendation: <smallest change; name the owner>. Atlas decides.
Re-check: <the exact command or read that will show it is fixed>
```

(Template only. Fill every field with real evidence; an empty Evidence line means there is no finding.)

## Sources

* `docs/expert-roster.md` (team table, profiles, execution phases); `docs/skill-matrix.md` (holders, "Specialist-only vs shared"); `docs/technical-recommendations.md` §4; `CLAUDE.md` §3 and §10. Verified: 2026-12-03.
* `scripts/team/validate_team.py` (automated checks list in its docstring). Verified: 2026-12-03.
* Claude Code subagent loading rules: https://code.claude.com/docs/en/sub-agents.md ("Subagent files Claude Code skips"). Verified: 2026-12-03.

## How this applies to EDUINTEL

* Run section C's automated part with `python scripts/team/validate_team.py`, but report the live check separately. The validator proves that files are well-formed, not that Claude Code loaded them.
* Meta's roster boundary is "must not invent problems to appear thorough". A checklist item with no evidence of a problem is recorded as **passed**, not turned into a speculative finding.
* Findings go to `docs/team-validation.md`. Atlas decides which to adopt; Meta does not edit agent files directly.
