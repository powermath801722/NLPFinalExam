# Nested subagents, the depth limit and the concurrent-subagent limit

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/sub-agents.md

## Nesting: subagents that spawn subagents

By default a subagent **can** spawn its own subagents, **up to three layers below the main conversation**. At the depth limit Claude Code withholds the `Agent` tool from every subagent except a fork, so an agent at the limit does its delegated work itself and returns one summary. A fork at the limit keeps `Agent` in its tool list, but calling it returns an error.

* The limit is set with `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (number of layers below the main conversation). `1` turns nesting off.
* To keep one agent from spawning while nesting is on (for example a read-only reviewer), omit `Agent` from its `tools` or add it to `disallowedTools`.
* The `Agent(worker, researcher)` allowlist syntax only applies to an agent running as the **main thread** (`claude --agent`). Inside a subagent definition, listing `Agent` lets it spawn while the depth limit allows, and **any type list inside the parentheses is ignored**.
* A nested subagent runs on the **spawning subagent's model** by default (including `model: inherit`, built-in Explore/Plan/general-purpose and forks).
* Waiting behaviour: in an interactive terminal session, a subagent that launches background subagents waits for their results before it finishes, so only the top-level summary returns. In `claude -p` and the Agent SDK, the spawning subagent waits only for **foreground** nested subagents; a background nested subagent that outlives its parent reports to the main conversation.
* In the terminal, nested subagents are shown as a tree in the subagent panel, with a `(+N)` descendant count.

```json
// .claude/settings.json: cap nesting at two layers below main
{ "env": { "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "2" } }
```

## Concurrency: how many run at once

* By default **at least 20 subagents can run at once** in a session. At the limit, spawning another with the Agent tool fails with `Concurrent subagent limit reached`, and the error tells Claude **not to retry**. Spawning works again once the running count drops below the limit.
* Change it with `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` (any positive whole number; v2.1.217+). Sessions with ultracode active are exempt.
* Other runs occupy the same slots: a `/subtask` fork takes a slot and is never blocked; resuming a finished subagent takes a fresh slot **without checking the limit**, so resumes can push the count above it.
* Workflow agents and agent-team teammates follow their own limits.
* There is **no limit on the total number** of subagents over a session.

## Context cost

Each subagent's final report returns to the conversation that spawned it. The docs warn that many subagents each returning detailed results "can consume significant context", and each subagent spends its own tokens while running. The remedy is short, structured reports (see `handoff-contracts.md`) and isolating high-volume output (test logs, documentation dumps) inside the subagent.

## What a subagent sees at startup (recap)

System prompt (its own body), the task message, the CLAUDE.md hierarchy (unless `omitClaudeMd`), a git status snapshot, preloaded skills, and a sibling roster only if it has `SendMessage` and other agents are named. It does **not** see the main conversation's auto memory, output style or history (forks excepted).

## Sources

* Claude Code docs, "Let subagents spawn their own subagents", "Concurrent subagent limit", "Restrict which subagents can be spawned", "What loads at startup", "Run parallel research": https://code.claude.com/docs/en/sub-agents.md. Verified: 2026-12-03.
* Environment variables referenced: https://code.claude.com/docs/en/env-vars (linked from the page above; the variable names were taken from the sub-agents page, not re-fetched separately).

## How this applies to EDUINTEL

* **Depth budget.** If the project lead runs Atlas as a subagent from the main conversation, Atlas is layer 1, the specialists are layer 2, and a specialist can spawn one more layer (3). If Atlas runs as the main thread (`claude --agent orchestrator`), specialists are layer 1. Plan reviewer-dispatches-verifier patterns (Meta spawning one verifier per finding in Phase 10) with this budget in mind.
* **Do not rely on `Agent(...)` type lists in `.claude/agents/orchestrator.md`.** They are only honoured when Atlas is the main thread. When Atlas is a subagent, routing discipline comes from its prompt and from `handoff-contracts.md`, not from tool restrictions.
* **Concurrency budget.** 18 specialists fit under the documented default of at least 20. Phase 1 (Scholar, Curator, Method, Ethics) and Phase 7 (Architect, Interface, Visual, Graph) can all run at once. If Atlas also launches verifiers, keep the running count under 20 or the spawn fails. Never treat `Concurrent subagent limit reached` as a reason to retry in a loop; wait for a completion.
* **Read-only reviewers.** Meta's audit agents and Phase 10 reviewers should not edit other agents' files (roster boundary), so their definitions should omit `Write`/`Edit`, and omit `Agent` unless they genuinely dispatch verifiers.
* **Context hygiene.** Ask each specialist for a handoff report capped at roughly one screen, with paths to detail files in `reports/`, so 18 parallel reports do not flood Atlas's context.
