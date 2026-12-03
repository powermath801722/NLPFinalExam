# Claude Code skills: SKILL.md, supporting files, invocation control

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/skills.md

## What a skill is

A skill is a directory containing `SKILL.md` (YAML frontmatter plus Markdown instructions). In a normal session only the skill's **description** sits in context; the full body loads when the skill is invoked, by the user typing `/skill-name` or by Claude deciding it is relevant. Subagents with a `skills` field are the exception: the full content is injected at startup. Claude Code skills follow the open Agent Skills standard (https://agentskills.io) and add Claude-Code-only features such as invocation control, `context: fork` and dynamic context injection.

## Where skills load

| Location | Path | Loads in |
|---|---|---|
| Personal | `~/.claude/skills/<name>/SKILL.md` | All your projects on this machine |
| Project | `.claude/skills/<name>/SKILL.md` | Sessions in this repository (commit it) |
| Nested | `<subdir>/.claude/skills/<name>/SKILL.md` | Sessions in or below `<subdir>` |
| Plugin | `<plugin>/skills/<name>/SKILL.md` | As `/plugin-name:skill-name` |
| Enterprise | managed settings directory | Organisation-wide |

The older `.claude/commands/<name>.md` format still works and accepts the same frontmatter except `name` and `paths`.

## Frontmatter reference (main fields)

All fields are optional; `description` is recommended. Names use lowercase-hyphen style (except `when_to_use`). A field name that does not match exactly is **ignored silently**. Frontmatter is read only if the opening `---` is on line 1; if the YAML does not parse, the skill still loads **with no fields set**.

```yaml
---
name: structured-handoff            # command name; defaults to the directory name
description: Write the EDUINTEL handoff report (summary, files, evidence, risks, next owner). Use at the end of every task.
when_to_use: "end of task", "handoff", "report back to Atlas"
disable-model-invocation: false     # true = only the user can invoke it
user-invocable: true                # false = hidden from the / menu; Claude only
allowed-tools: Read Grep            # pre-approved for the invoking turn only
context: fork                       # run in a subagent (see below)
agent: general-purpose              # agent type for context: fork
paths: "reports/**"                 # activate for matching files
---
```

Other fields: `argument-hint`, `arguments`, `disallowed-tools`, `model`, `effort`, `background`, `hooks`, `shell`, `metadata`, `license`, `compatibility`.

**Description cap:** the combined `description` + `when_to_use` text is truncated at **1,536 characters** in the skill listing (configurable with `skillListingMaxDescChars`). Put the key use case first.

## Supporting files

Keep `SKILL.md` focused (the docs suggest **under 500 lines**) and move detail into sibling files that Claude reads only when needed:

```text
structured-handoff/
├── SKILL.md          # overview + when to read the others
├── template.md       # the handoff template
└── examples.md       # good and bad handoffs
```

Reference each file from `SKILL.md` ("For the template, see [template.md](template.md)") so Claude knows what it holds.

## Invocation control

| Frontmatter | User can invoke | Claude can invoke | In context |
|---|---|---|---|
| default | yes | yes | description always; body on invoke |
| `disable-model-invocation: true` | yes | not on its own | description **not** in context |
| `user-invocable: false` | no | yes | description in context |

Use `disable-model-invocation: true` for side-effecting workflows such as deploys ("You don't want Claude deciding to deploy because your code looks ready"). Such a skill **cannot be preloaded into a subagent**.

## Running a skill in a subagent

`context: fork` starts a subagent of the type named in `agent`, with the skill body as its task. It does **not** see the conversation history, so the skill must stand alone. It runs in the background by default (`background: false` waits). The inverse is a subagent with a `skills:` field: there the subagent's own body is the system prompt and the skills are reference material.

## Lifecycle notes

Invoked skill content stays in the conversation; Claude Code does not re-read the file on later turns. After auto-compaction, the most recent invocation of each skill is re-attached up to 5,000 tokens each within a combined 25,000-token budget, so put the most important instructions **at the top**.

## Sources

* Claude Code docs, "Extend Claude with skills": https://code.claude.com/docs/en/skills.md, sections *Choose where skills load*, *Frontmatter reference*, *Add supporting files*, *Control who invokes a skill*, *Skill content lifecycle*, *Run skills in a subagent*. Verified: 2026-12-03.
* Agent Skills specification: https://agentskills.io/specification (via Firecrawl). Verified: 2026-12-03.

## How this applies to EDUINTEL

* The team's skills live in `.claude/skills/<skill-id>/SKILL.md`, one per skill in `docs/skill-matrix.md`, and are preloaded through each agent's `skills:` list. Preloading puts the **full** body into every holder's context, so keep each `SKILL.md` short and push examples into supporting files.
* Foundational skills (`evidence-based-citation`, `knowledge-base-consultation`, `structured-handoff`, `technical-documentation`) are preloaded into all 18 agents; any bloat there is paid 18 times.
* None of the team skills may set `disable-model-invocation: true`, or the preload silently fails (it is only logged in the debug log).
* If the team ever adds a deploy skill, it **must** set `disable-model-invocation: true`, consistent with the rule that there is no Netlify production deploy without the project lead's go-ahead.
* `scripts/team/validate_team.py` checks that each skill's `name` matches its directory and that description plus `when_to_use` stays within 1,536 characters.
