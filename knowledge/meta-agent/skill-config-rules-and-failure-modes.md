# Skill configuration rules and silent failure modes

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/skills.md and https://agentskills.io/specification

## Name rules: two layers

**1. Agent Skills open standard** (the format Claude Code skills follow). The `name` field:

* must be 1–64 characters;
* may only contain lowercase alphanumerics (`a-z`, `0-9`) and hyphens;
* must not start or end with a hyphen, and must not contain `--`;
* must **match the parent directory name**.

The standard also requires `description` (1–1,024 characters). Packaging for claude.ai uploads or the Skills API accepts only `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools`; any other key is a **hard error** ("Unexpected key(s) in SKILL.md frontmatter").

**2. Claude Code itself** is more permissive. In Claude Code, `name` is optional and defaults to the directory name. Claude Code **refuses** a command name or frontmatter `name` containing a zero-width or control character, private-use or unassigned characters, bidirectional-override characters, any blank other than single spaces between words, or `<` / `>`. A refused **directory** name means the skill does not load at all; a refused frontmatter `name` means the `/` menu doesn't show it and typing it doesn't invoke it. The refusal appears in the debug log under `[names]` and as a startup notice.

Audit rule for EDUINTEL: use the **stricter standard** (lowercase-hyphen, ≤ 64 characters, equal to the directory name) so skills stay portable.

## Description cap

The combined `description` + `when_to_use` text is **truncated at 1,536 characters** in the skill listing (configurable with `skillListingMaxDescChars`). In addition, the whole listing has a budget of about **1% of the context window**. When it overflows, descriptions of the least-used skills are dropped first, removing the keywords Claude matches on. `/doctor` estimates the listing cost. Put the key use case first. `<` and `>` in descriptions display as `&lt;` and `&gt;`.

## The 32-skill preload cap (subagents)

A subagent's `skills:` list preloads the full content of only the **first 32 distinct names**. Names after the 32nd are not preloaded, and no error appears in the transcript. A skill with `disable-model-invocation: true` cannot be preloaded. A missing or policy-disabled skill is skipped with only a **debug-log** warning.

## Silent failure modes

| Failure | Effect | How to detect |
|---|---|---|
| Field name misspelt (`allowed_tools`, `disableModelInvocation`) | Field ignored, no error | Compare against the frontmatter table |
| Opening `---` not on line 1 | Whole file, markers included, becomes skill **content** | `head -1 SKILL.md` |
| YAML does not parse | Skill loads with **no fields**; `/name` works but Claude can't match the description | `claude --debug`; `claude plugin validate .claude/skills` (v2.1.233+) |
| Description over 1,536 characters | Tail truncated | `wc -m` on description + `when_to_use` |
| `disable-model-invocation: true` on a preloaded skill | Not preloaded | grep |
| `context: fork` on a guidelines-only skill | Subagent gets no actionable task and returns nothing useful | Read the body: is there a task? |
| `paths:` patterns relative to the wrong directory | Skill never activates | Patterns relative to the primary working directory |
| Body too long | After compaction only the first 5,000 tokens are re-attached | Keep `SKILL.md` under about 500 lines |

Boolean fields also accept `yes/no/on/off/1/0`, so `disable-model-invocation: yes` is **true**.

## Audit script sketch

```python
import re, pathlib
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
for skill in pathlib.Path(".claude/skills").iterdir():
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{skill.name}: frontmatter not on line 1"
    fm = text.split("\n---", 1)[0]
    name = re.search(r"^name:\s*(.+)$", fm, re.M)
    if name:
        n = name.group(1).strip().strip('"')
        assert NAME.match(n) and len(n) <= 64 and n == skill.name, skill.name
    assert "disable-model-invocation: true" not in fm, f"{skill.name}: cannot be preloaded"
```

(Description length must be measured after YAML parsing, because quoting and folding change the character count.)

## Sources

* Claude Code docs, "Frontmatter reference", "Characters a skill name can't hold", "Control who invokes a skill", "Skill content lifecycle", "Run skills in a subagent", "Troubleshooting" (*Skill not triggering*, *Skill descriptions are cut short*): https://code.claude.com/docs/en/skills.md. Verified: 2026-12-03.
* Claude Code docs, "Preload skills into subagents": https://code.claude.com/docs/en/sub-agents.md. Verified: 2026-12-03.
* Agent Skills specification, `name` and `description` fields: https://agentskills.io/specification (via Firecrawl). Verified: 2026-12-03.

## How this applies to EDUINTEL

* Every EDUINTEL skill id in `docs/skill-matrix.md` (for example `evidence-based-citation`, `nltk-lexical-analysis`) is already lowercase-hyphen. Audit that each `.claude/skills/<id>/SKILL.md` has `name: <id>` exactly.
* Agents preload between 7 and 17 skills (from the roster), well under 32. A Meta finding is warranted only if the matrix grows past 32 for one agent; `generate_agents.py` asserts `len(skills) <= 32`.
* Four foundational skills are preloaded into all 18 agents. Their size is a context cost paid 18 times, which is a legitimate **minor** finding if they are long.
* `validate_team.py` checks name == directory and the 1,536-character cap, using its own parser. Confirm with `claude plugin validate .claude/skills` before marking the check passed.
