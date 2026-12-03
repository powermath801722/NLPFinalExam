# EDUINTEL audit rubric

## Severity

| Severity | Use when | Example |
|---|---|---|
| Blocking | Breaks the build or site; misstates evidence; privacy or licensing violation; contradicts the fixed architecture | A skill tells agents to run spaCy in Pyodide; `netlify.toml` publishes the repo root; evaluation figures without n |
| Major | Likely to cause wrong work, rework or reviewer failure | A skill with only one holder; Lex and Syntax both claim sentence segmentation |
| Minor | Clarity, consistency, small drift | A doc says "Pyodide 314" without the patch version |
| Suggestion | Improvement, not a defect | Merge two near-duplicate checklists |

## Check areas

| Area | Questions | Typical evidence |
|---|---|---|
| Coverage | Does every phase deliverable have an expert owner and a reviewer? Any needed ability with no skill? | `docs/skill-matrix.md`, `team_data.py` |
| Overlap | Do two agents/skills own the same output? | roster responsibilities, deliverables |
| Complexity | Does a role, step or dependency add cost without value? | phase table, plans |
| Contradiction | Do docs, agents, skills, knowledge and code agree on: `python -m pipeline.build`; `publish = "site"`; `PYTHON_VERSION=3.13`; `nltk==3.9.4`; spaCy 3.8.x; `en_core_web_sm` 3.8.0; Pyodide 314.0.8 module worker; Functions TS/JS/Go only; no runtime server; EntityRuler before `ner`, LOWER, canonical ids; research map (not systematic review); VADER exploratory; deploy gate? | `grep -rn` across `docs/ .claude/ knowledge/ nlp/ pipeline/ site/` |
| Claims | Are versions, limits, numbers and quotes sourced and dated? Do sources say what is claimed? | opened URLs, `Verified:` lines |
| Honesty in outputs | n and definitions on metrics; AI-assisted labels disclosed; gaps as potential; co-occurrence not causation; attribution on abstracts | `site/data/*.json`, UI text |
| Configuration | Skill frontmatter on line 1; `name` = directory; description + `when_to_use` under 1,536 chars; no `disable-model-invocation` on preloaded skills; agents' `skills` lists match `team_data.py` | `.claude/skills/*/SKILL.md`, `.claude/agents/*.md` |
| Documentation | Does every module/folder have its doc? Are new docs indexed in `docs/README.md`? | file tree |

## Useful commands

```bash
python scripts/team/team_data.py                      # team data validator
python scripts/team/generate_docs.py && git diff --stat docs/   # generated-doc drift
for d in .claude/skills/*/; do head -1 "$d/SKILL.md"; grep -m1 '^name:' "$d/SKILL.md"; done
grep -rn "python -m pipeline\b" docs/ .claude/ knowledge/ | grep -v "pipeline.build"
grep -rln "spaCy.*Pyodide\|Pyodide.*spaCy" .claude/ knowledge/
```

## Finding format

```markdown
### MA-007 [Blocking] Draft build command contradicts fixed architecture
- **Location:** docs/netlify-architecture.md:<line>
- **Evidence:** "<short quote>" vs. docs/technical-recommendations.md §4.4 `python -m pipeline.build`
- **Why it matters:** an agent copying the draft would configure a command that does not exist.
- **Proposed fix:** <specific edit>
- **Owner:** netlify-engineer    **Status:** open | fixed (re-checked YYYY-MM-DD by meta-agent)
```
