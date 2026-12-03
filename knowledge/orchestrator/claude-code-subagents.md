# Claude Code subagents: definition, models, skills, running and resuming

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/sub-agents.md (Claude Code installed locally: v2.1.336)

## What a subagent is

A subagent is a Markdown file with YAML frontmatter. The frontmatter configures it, and the Markdown body becomes its system prompt. A subagent receives its own prompt plus environment details such as the working directory, **not** the Claude Code system prompt. Each non-fork subagent starts with a **fresh, isolated context**: it does not see the main conversation, the skills already invoked or the files already read. It works only from the delegation message Claude writes, its own prompt, the CLAUDE.md hierarchy, a git status snapshot and any preloaded skills.

Consequence for Atlas: **every delegation message must be self-contained** (see `handoff-contracts.md`).

## Where definitions live (scope and priority)

| Location | Scope | Priority |
|---|---|---|
| Managed settings | Organisation | 1 (highest) |
| `--agents` CLI JSON | Current session | 2 |
| `.claude/agents/` | Project | 3 |
| `~/.claude/agents/` | User | 4 |
| Plugin `agents/` | Where the plugin is enabled | 5 |

Project agents are found by walking up from the working directory; the closest definition wins when names collide. Folders under `.claude/agents/` are scanned recursively, but identity comes only from the `name` field. Claude Code watches `.claude/agents/` and picks up edits within seconds without a restart (directories added with `--add-dir` are the exception).

## Frontmatter fields

Only `name` and `description` are required. Multi-word fields use camelCase and must match exactly; an unrecognised field is **ignored without an error**.

```yaml
---
name: qa-engineer                 # required, <=256 chars, no ":", must not start with "-"
description: Use proactively ...  # required: when Claude should delegate here
tools: Read, Grep, Glob, Bash     # omit = inherit all subagent tools
disallowedTools: Write            # removed from the inherited/listed set
model: sonnet                     # sonnet | opus | haiku | fable | full ID | inherit
permissionMode: default           # ignored for plugin subagents
maxTurns: 40                      # output marked partial at the limit; can be resumed
skills:                           # preloaded at startup (full content, first 32 names)
  - automated-testing
  - browser-testing
memory: project                   # user | project | local
background: false
effort: high                      # low | medium | high | xhigh | max
isolation: worktree               # temporary git worktree
color: green
---
You are Quality, the EDUINTEL QA engineer ...
```

Other documented fields: `mcpServers`, `hooks`, `autoCompactWindow` (≥ 100000, v2.1.296+), `omitClaudeMd` (v2.1.271+), `initialPrompt` (only when run as the main session agent), and `experimental.cacheTtl`.

## Model selection order

When several sources set a model, Claude Code uses the **first** in this order:

1. The per-invocation `model` parameter Claude passes on the Agent call (an alias only, not a full ID or `inherit`).
2. The `model` field in the definition (including `inherit`).
3. The `CLAUDE_CODE_SUBAGENT_MODEL` environment variable.
4. The main conversation's model (or the spawning subagent's model for a nested subagent).

`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (v2.1.257+) together with `CLAUDE_CODE_SUBAGENT_MODEL` overrides every `model` field and blocks the per-invocation parameter. A family alias such as `opus` resolves to the parent's version when the parent runs in the same family. `/tasks` shows which model each running subagent is using (v2.1.242+).

## The `skills` preload field

The **full content** of each listed skill is injected at startup, up to the **first 32 distinct names**. The field controls preloading, not access: a subagent can still invoke unlisted skills through the Skill tool unless `Skill` is removed from `tools`. Skills with `disable-model-invocation: true` cannot be preloaded. A missing or disabled skill is skipped with a warning in the debug log only. Built-in agents do not preload skills.

## Foreground and background

* **Foreground** subagents block the main conversation; permission prompts pass through to the user.
* **Background** subagents run concurrently. Their permission prompts surface in the main session and name the asking subagent. They run with a **smaller built-in tool set**. Results arrive as a completion notification in a later turn, and Claude waits for it before reporting.
* With nothing configured, a subagent spawned from the main conversation starts in the background (interactive sessions, where fork mode is on by default). In `claude -p` and the Agent SDK, Claude can choose to wait. Setting `CLAUDE_CODE_FORK_SUBAGENT=0` lets Claude wait in interactive sessions; `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` makes it always wait.

## Resuming

Each invocation creates a new instance. To continue earlier work, Claude resumes the agent with `SendMessage` using the agent ID or name. The resumed agent keeps its full history, including tool calls and reasoning. Points to remember:

* Built-in Explore and Plan may finish without an ID; use `general-purpose` or a custom agent for work that will continue.
* A subagent stopped at `maxTurns` returns partial output and can be resumed.
* A subagent the user stopped (with `x` in `/tasks`) is not auto-resumed.
* Transcripts are stored at `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl` and deleted after `cleanupPeriodDays` (30 by default).
* Resuming an already finished subagent takes a fresh concurrency slot without checking the limit.

## Sources

* Claude Code docs, "Create custom subagents": https://code.claude.com/docs/en/sub-agents.md, sections *Configure subagents*, *Frontmatter reference*, *Choose a model*, *Preload skills into subagents*, *Run subagents in foreground or background*, *Resume subagents*. Verified: 2026-12-03.
* Local check: `claude --version` → 2.1.336 (2026-12-03). The version-gated features above (for example `autoCompactWindow` needs v2.1.296) are therefore available locally.

## How this applies to EDUINTEL

* The 18 agent files in `.claude/agents/` are generated by `scripts/team/generate_agents.py` from `scripts/team/team_data.py`. That generator emits `name`, `description`, `tools`, `model`, `skills` and `color` and asserts `len(skills) <= 32`, which matches the documented preload cap.
* The roster's model mix (9 Opus, 8 Sonnet, 1 Haiku) is set by the `model` field. Atlas may override it for one hard task with the per-invocation parameter, which takes precedence, and must log why.
* Because subagents start blind, Atlas never writes "continue as discussed". Each delegation names the files to read (for example `docs/technical-recommendations.md` and the agent's `knowledge/<id>/` folder).
* Use foreground runs when Atlas needs the result before the next phase (for example the Phase 9 test report before Phase 10). Use background runs for independent Phase 1 research tasks.
* Keep work that will be continued (the Phase 10 peer reviews) on custom agents so they can be resumed by ID.
