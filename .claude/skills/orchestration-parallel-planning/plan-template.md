# Execution plan template

Rule: launch every task whose inputs are ready in parallel; wait only on real handoffs. No Netlify production deploy without the project lead's explicit go-ahead.

```markdown
# Plan: <goal>    (orchestrator, YYYY-MM-DD)

## Acceptance criteria
1. <testable criterion: file exists and validates / test passes / metric reported with n>

## Tasks
| ID | Task | Owner (agent-id) | Inputs (path / contract) | Output (path / shape) | Depends on (task IDs) | Status |
|---|---|---|---|---|---|---|
| T1 | Search strategy | academic-research | docs/academic-datasets.md | docs/... | — | ready |
| T2 | JSON contracts | software-architect | docs/technical-recommendations.md | pipeline/export/schemas/*.json | — | ready |
| T3 | NLTK layer | nltk-expert | dev sample (T?), contracts (T2) | nlp/nltk_layer.py | T?, T2 | blocked |

Status values: ready · running · blocked-on <ID> · done (handoff received) · verified (evidence checked)

## Launch waves
- Wave 1 (now, in parallel): T1, T2, ...
- Then: launch each task the moment its last dependency is `done` — do not wait for the wave.

## Integration log
| Time | Event | Evidence |
|---|---|---|
| ... | T2 done | handoff; `pytest tests/integration -q` → N passed |

## Risks and decisions
- ...

## Deployment gate
- Deploy Preview verified: <URL, date, evidence>
- Project lead go-ahead for production: <not given | given on YYYY-MM-DD, quote>
```

## Subagent brief checklist

- [ ] Goal in one sentence and why it matters
- [ ] Exact inputs (paths) and expected outputs (paths, JSON shape, schema_version)
- [ ] Constraints (fixed architecture, honesty rules, what not to touch)
- [ ] Skills to apply and knowledge folder to read first
- [ ] Verification expected (commands to run)
- [ ] Handoff format (`structured-handoff`) and next owner
