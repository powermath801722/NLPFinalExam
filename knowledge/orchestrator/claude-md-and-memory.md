# CLAUDE.md, rules and memory: how project instructions reach agents

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/memory.md and https://code.claude.com/docs/en/sub-agents.md

## Two mechanisms

| | CLAUDE.md files | Auto memory |
|---|---|---|
| Written by | You | Claude |
| Contains | Instructions and rules | Learnings and patterns |
| Loaded | Every session | First 200 lines or 25 KB of `MEMORY.md` |

Both are **context, not enforced configuration**. To block an action regardless of what Claude decides, the docs point to a `PreToolUse` hook instead.

## Where CLAUDE.md files live (load order, broad to specific)

1. Managed policy (for example `/etc/claude-code/CLAUDE.md` on Linux).
2. User: `~/.claude/CLAUDE.md`.
3. Project: `./CLAUDE.md` or `./.claude/CLAUDE.md` (shared through git).
4. Local: `./CLAUDE.local.md` (personal; add to `.gitignore`).

Files in the directories above the working directory load at launch and are **concatenated**, not overridden: root first, working directory last, with `CLAUDE.local.md` after `CLAUDE.md` at each level. CLAUDE.md files in subdirectories load **on demand** when Claude reads or edits a file there. Block-level HTML comments are stripped before injection.

## Writing effective instructions

* Be concrete and verifiable ("Run `pytest -q` before committing", not "test your changes").
* **Target under 200 lines per file.** Longer files cost context and reduce adherence. A file over 4 MiB is skipped entirely.
* `@path` imports help organise but do **not** reduce context cost; imports can nest up to four hops.
* If two instructions contradict each other, "Claude may pick one arbitrarily". Review periodically; `/doctor prompt-audit` (v2.1.283+) reports outdated or conflicting instructions across CLAUDE.md, rules, skills and subagents.
* Multi-step procedures, or rules that matter only for part of the codebase, belong in a **skill** or a **path-scoped rule** (`.claude/rules/*.md` with `paths:` frontmatter), not in CLAUDE.md.

```markdown
---
paths:
  - "site/js/**"
---
# Front-end rules
- The Pyodide worker is a module worker: `new Worker(url, { type: "module" })`.
```

## How CLAUDE.md reaches subagents

* A non-fork subagent's initial context **includes every level of the CLAUDE.md hierarchy** the main conversation loads (user, project, local, managed, and AGENTS.md if used as project instructions).
* Exceptions: built-in Explore, Plan and web-fetch skip it; a subagent with `omitClaudeMd: true` loads only managed policy files.
* The main conversation's **auto memory is not loaded** into subagents. A subagent can have its own persistent memory with the `memory:` field (`user` → `~/.claude/agent-memory/<name>/`, `project` → `.claude/agent-memory/<name>/`, `local` → `.claude/agent-memory-local/<name>/`). The docs recommend `project` as the default scope. Enabling memory also adds Read, Write and Edit to the subagent's tools.
* If a rule must reach a subagent that skips CLAUDE.md, restate it in the delegation prompt.

## Compaction

The project-root CLAUDE.md survives `/compact` (it is re-read from disk). Instructions given only in conversation do not; put lasting rules in CLAUDE.md.

## Sources

* "How Claude remembers your project": https://code.claude.com/docs/en/memory.md, sections *CLAUDE.md vs auto memory*, *Choose where to put CLAUDE.md files*, *Write effective instructions*, *How CLAUDE.md files load*, *Organize rules with .claude/rules/*, *Auto memory*, *Instructions seem lost after /compact*. Verified: 2026-12-03.
* "Create custom subagents", *What loads at startup* and *Enable persistent memory*: https://code.claude.com/docs/en/sub-agents.md. Verified: 2026-12-03.

## How this applies to EDUINTEL

* The repository's `CLAUDE.md` holds the non-negotiable project rules (architecture, licensing, testing, citation, prohibited assumptions, and "no Netlify production deploy without the project lead's explicit go-ahead"). Every specialist inherits it automatically because none of the agent files set `omitClaudeMd`. **Do not add `omitClaudeMd` to any EDUINTEL agent**, or the rules stop reaching it.
* Keep CLAUDE.md near the documented 200-line target. Detail belongs in `docs/`, in skills, or in path-scoped rules (for example a rule for `site/js/**` about the module worker and the "spaCy patterns applied in-browser by a JS matcher — not the spaCy model" label).
* CLAUDE.md is guidance, not enforcement. Hard guarantees (no deploy, no secrets in `site/`) need a hook or a test, for example a pytest that fails if `site/` contains an API key pattern.
* When Atlas resolves a conflict between a specialist's output and CLAUDE.md, it records the decision in the integration log, because Claude may otherwise "pick one arbitrarily" next session.
* Agent memory is optional. If used, prefer `memory: project` so learnings are versioned and reviewable by Meta.
