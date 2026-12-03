# Knowledge base: Atlas (`orchestrator`)

Reference notes Atlas reads before planning, delegating or integrating. Each note cites official documentation or project docs with "Verified: 2026-12-03" and ends with "How this applies to EDUINTEL".

| Note | One line |
|---|---|
| [claude-code-subagents.md](claude-code-subagents.md) | Subagent files, scopes, frontmatter fields, model selection order, the `skills` preload field, foreground/background runs and resuming. |
| [nested-subagents-and-limits.md](nested-subagents-and-limits.md) | Nested subagents (three layers by default), what `Agent(...)` lists do and don't do, the concurrent limit (at least 20) and context cost. |
| [claude-code-skills.md](claude-code-skills.md) | SKILL.md frontmatter, supporting files, invocation control (`disable-model-invocation`, `user-invocable`), `context: fork`, the 1,536-character description cap. |
| [claude-md-and-memory.md](claude-md-and-memory.md) | CLAUDE.md locations and load order, writing effective rules, path-scoped rules, and how CLAUDE.md and memory reach subagents. |
| [parallel-orchestration-patterns.md](parallel-orchestration-patterns.md) | Documented patterns (isolate high-volume work, parallel research, chaining) turned into EDUINTEL fan-out and fan-in rules. |
| [phase-plan-dependency-graph.md](phase-plan-dependency-graph.md) | Phases 1–13 as a dependency graph with parallel waves, gates, and the rule of no Netlify production deploy without the project lead's explicit go-ahead. |
| [handoff-contracts.md](handoff-contracts.md) | Required content of every delegation message, handoff report and JSON data handoff, plus Atlas's acceptance checklist. |

Primary sources: https://code.claude.com/docs/en/sub-agents.md, https://code.claude.com/docs/en/skills.md, https://code.claude.com/docs/en/memory.md, and `docs/expert-roster.md`, `CLAUDE.md`. Verified: 2026-12-03.
