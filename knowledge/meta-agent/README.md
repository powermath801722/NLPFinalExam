# Knowledge base: Meta (`meta-agent`)

Reference notes Meta reads before auditing the team (`docs/team-validation.md`) or the project (`reports/meta-audit.md`). Each note cites official documentation or project files with "Verified: 2026-12-03" and ends with "How this applies to EDUINTEL".

| Note | One line |
|---|---|
| [subagent-config-rules-and-failure-modes.md](subagent-config-rules-and-failure-modes.md) | Agent files Claude Code skips, fields it ignores silently, model and tool rules, and the commands to detect each problem. |
| [skill-config-rules-and-failure-modes.md](skill-config-rules-and-failure-modes.md) | Skill name rules (Agent Skills standard and Claude Code), the 1,536-character description cap, the 32-skill preload cap, and silent skill failures. |
| [project-rules-summary.md](project-rules-summary.md) | EDUINTEL's fixed decisions (Python only at build time, no spaCy in the browser, VADER exploratory, research map rather than systematic review, AI-assisted label disclosure) as checkable rules. |
| [audit-team-completeness.md](audit-team-completeness.md) | Checklist for required roles, ownership coverage, overlap, configuration that actually loads, and excess complexity. |
| [audit-contradiction-detection.md](audit-contradiction-detection.md) | Four-step procedure for finding and resolving contradictions across CLAUDE.md, docs, agents, skills and code, plus known high-risk pairs. |
| [audit-claim-verification.md](audit-claim-verification.md) | How to extract, sample, re-check and record verdicts on technical and numeric claims in `docs/` and `reports/`. |
| [audit-documentation-completeness.md](audit-documentation-completeness.md) | Checklist for house structure, required deliverable documents, reproducibility and user-facing honesty statements. |
| [finding-severity-rubric.md](finding-severity-rubric.md) | Definitions and tie-breakers for blocking / major / minor findings, the finding record format, and the readiness rule. |
| [verifying-technical-claims.md](verifying-technical-claims.md) | Re-fetch the source, check the version, check the date: commands, a decision table and common traps. |

Primary sources: https://code.claude.com/docs/en/sub-agents.md, https://code.claude.com/docs/en/skills.md, https://code.claude.com/docs/en/memory.md, https://agentskills.io/specification, and `CLAUDE.md` and `docs/`. Verified: 2026-12-03.
