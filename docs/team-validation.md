# EDUINTEL Team Validation (Step 5)

**Date:** 2026-12-04 · **Owner:** Atlas (`orchestrator`), with Meta (`meta-agent`) as independent auditor.

This document validates the 18-agent EDUINTEL team built in Step 5: the agents (`.claude/agents/`), skills (`.claude/skills/`), knowledge bases (`knowledge/`), `CLAUDE.md` and `docs/agent-brains.md`. It has three parts:

1. **Automated validation.** `scripts/team/validate_team.py` checks file format against the Claude Code subagent and skill documentation (https://code.claude.com/docs/en/sub-agents and https://code.claude.com/docs/en/skills, verified 2026-12-03).
2. **Independent audit.** Meta ran as a real subagent (`subagent_type: meta-agent`) and produced 23 findings. The full findings, evidence and a 14-claim spot-check are in [`reports/meta-team-audit.md`](../reports/meta-team-audit.md).
3. **Resolution.** Every finding has been resolved, either by a binding Architecture Decision Record in [`docs/adr/`](adr/README.md) or by a direct edit. The fix for each is listed below.

## How to re-run

```bash
python scripts/team/validate_team.py      # exit 0 = all checks pass; writes reports/team-validation-auto.md
python scripts/team/validate_team.py -v   # also prints the full table
```

## Resolution of Meta's audit findings

| ID | Severity | Finding (short) | Resolution | Status |
|---|---|---|---|---|
| TV-001 | blocking | Three incompatible static-data layouts (paths, schema location, caching) | **ADR-0001**: flat `site/data/<name>.json`, `site/nltk_data/<pkg>.zip`, schemas in `schemas/`, one provenance envelope, no `immutable` on un-hashed paths. `static-json-data-contracts` skill + template, `netlify.toml.example` and every `pipeline/export/schemas` reference updated. Notes describing the older hashed layout carry a "Superseded in part by ADR-0001" banner (13 notes + `docs/netlify-architecture.md`). | Resolved |
| TV-002 | major | Sentence-offset contract in two shapes | **ADR-0002**: `{"record_id", "sentences": [[start, end], ...]}`. `structured-handoff` and `spacy-pipeline-engineering` skills now use it. | Resolved |
| TV-003 | major | Snapshot/manifest paths differ between Curator and Pipeline | **ADR-0001**: `data/raw/snapshot-YYYY-MM-DD.json`, `data/metadata/{manifest,dedup_log,flow_counts}.json`. Superseded banner in `docs/academic-datasets.md` §snapshot layout and `docs/netlify-architecture.md`. | Resolved |
| TV-004 | major | No implementing owner for the Phase 5–6 Python modules | **ADR-0004** ownership table. Pipeline (`pipeline-engineer`) now owns `nlp/classification/` and `nlp/advanced/{tfidf,topics,trends,gaps}.py`, and holds the matching skills; Scholar, Method and Evidence write the specs in `data/metadata/{taxonomy,design_rules,claim_cues}.json`. | Resolved |
| TV-005 | major | Phase table omits real work and dependencies | `PHASES` in `scripts/team/team_data.py` rewritten (13 phases with true dependencies). `docs/expert-roster.md` is regenerated from it. | Resolved |
| TV-006 | major | Overlapping or two-owner deliverables | **ADR-0004**: exactly one owner per deliverable; reviewers are listed separately. `team_data.py` deliverables de-duplicated. | Resolved |
| TV-007 | major | Pyodide worker protocol defined twice, inside a circular dependency | **ADR-0002** message protocol (`analyze` / `status` / `result` / `error`, 60 s timeout). `pyodide-browser-python` skill and its worker example rewritten to match. Pyodide no longer depends on Interface, which breaks the cycle. | Resolved |
| TV-008 | major | Year window 2010 vs 2015 | **ADR-0003**: 2015–2026. `docs/research-methodology.md` I2 and §window corrected. | Resolved |
| TV-009 | major | Acquisition skills omit OpenAlex `include_pulled` | `dataset-acquisition-provenance` and `academic-literature-search` skills now require `&include_pulled=true` (verified 2026-12-03). It was already in the `docs/academic-datasets.md` errata. | Resolved |
| TV-010 | major | Corpus size undecided | **ADR-0003**: about 3,000 OpenAlex records (seeded per-year sample, minimum 50 per year, no citation floor) plus about 1,000 ERIC records (seeded). Actual counts will be reported from the snapshot, not these targets. | Resolved (decision) |
| TV-011 | major | Researcher & Institution Explorer conflicts with the no-profiling rule | **ADR-0005**: only institution and country aggregates; author-name search returns records only; no per-person counts, rankings or profiles. | Resolved |
| TV-012 | major | Benchmark integrity rests on instructions only | **ADR-0004**: dev and benchmark sets are disjoint; `data/annotations/benchmark/FROZEN.json` holds a hash; `tests/benchmarks/test_benchmark_integrity.py` enforces it; rule authors don't annotate the benchmark. AI-assisted labels are disclosed as "AI-assisted reference labels, not human gold". | Resolved (test to be built in Step 6) |
| TV-013 | minor | Three versions of the fuzzy dedup thresholds | **ADR-0003**: ≥ 0.95 merge, 0.90–0.95 review, never merge different DOIs. Both research docs and the `deduplication-record-linkage` skill point to it. | Resolved |
| TV-014 | minor | Retraction placement in the flow inconsistent | **ADR-0003**: retracted records are removed before screening and counted. `docs/research-methodology.md` I7 and the dedup skill updated; `prisma-flow-reporting` already matched. | Resolved |
| TV-015 | minor | `requirements-build.txt` vs `requirements.txt` | `docs/nltk-research.md` now says `requirements.txt` (Netlify auto-installs it). | Resolved |
| TV-016 | minor | EntityRuler id style differs (`gpt-4` vs `gpt_4`) | snake_case ids everywhere (ADR-0002). `docs/spacy-research.md` corrected. | Resolved |
| TV-017 | minor | Browser vs build sentence segmentation, with no UI label | **ADR-0002** parity label: "Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus uses spaCy sentence boundaries, so results can differ slightly." Added to the Pyodide skill. | Resolved |
| TV-018 | minor | Network view scope ambiguous | **ADR-0005**: co-occurrence table + ego-network SVGs for the top 15 entities, minimum support ≥ 5, caption "co-occurrence in abstracts, not causation". | Resolved |
| TV-019 | minor | Two documents could each claim to be "the architecture" | `docs/technical-recommendations.md` + the ADRs are authoritative. `docs/architecture.md` is now defined as implementation detail that defers to them (ADR-0001, Architect's deliverables). | Resolved |
| TV-020 | minor | Method's role wording ("systematic review", "research quality") | Changed to "Review-method standards (PRISMA-style flow), study-design classification, reporting cues." | Resolved |
| TV-021 | minor | Stale "early draft" warnings; local nltk 3.9.2 vs pinned 3.9.4 | Skill warnings reworded. The local venv was upgraded to nltk **3.9.4** (measured: `nltk.__version__ == "3.9.4"`, spaCy 3.8.18, scikit-learn 1.9.1). | Resolved |
| TV-022 | minor | Context load from preloaded skills; Evidence missing `nltk-research.md` | Review-only skills moved to `on_demand` (not preloaded; invoked with the Skill tool) for Lex, Syntax and Validation. Evidence's read list now includes `docs/nltk-research.md`. | Resolved |
| TV-023 | minor | Meta's own notes and deliverable paths stale | `knowledge/meta-agent/audit-contradiction-detection.md` updated; canonical paths are `docs/team-validation.md` (this file, team audit) and `reports/meta-audit.md` (Phase 10 project audit); `docs/README.md` now indexes `agent-brains.md`, this file and the ADRs. | Resolved |

**Result:** 23 of 23 findings were resolved: 1 blocking, 11 major, 11 minor. Two items are decisions whose evidence comes later: TV-010 (actual counts come from the real snapshot) and TV-012 (the integrity test is written in Step 6). Those are tracked into Step 6 and are not reported as tested.

## Meta's verdict, in brief

Meta's verdict was **"Not ready for Step 6 as-is"** until the blocking finding and the contract-level major findings were fixed. Those are the ADRs above. In its 14-claim spot-check (`reports/meta-team-audit.md` §5), 13 claims were verified and none was fabricated. One was **misleading as stated**: the 5,478 count in `docs/technical-recommendations.md` holds only with a citation floor. That line now gives both counts (28,696 without the floor).

## Automated validation results (`scripts/team/validate_team.py`)

**Result: 65/65 checks passed.** All checks passed.

| Check | Result | Detail |
|---|---|---|
| team_data.py internal consistency | ✅ pass |  |
| 18 agents in roster | ✅ pass | 18 |
| required roles present (orchestrator, meta, NLTK, spaCy) | ✅ pass |  |
| agent display names unique | ✅ pass |  |
| agent `orchestrator` | ✅ pass |  |
| agent `meta-agent` | ✅ pass |  |
| agent `nltk-expert` | ✅ pass |  |
| agent `spacy-expert` | ✅ pass |  |
| agent `academic-research` | ✅ pass |  |
| agent `dataset-expert` | ✅ pass |  |
| agent `methodology-expert` | ✅ pass |  |
| agent `evidence-expert` | ✅ pass |  |
| agent `pyodide-engineer` | ✅ pass |  |
| agent `software-architect` | ✅ pass |  |
| agent `pipeline-engineer` | ✅ pass |  |
| agent `netlify-engineer` | ✅ pass |  |
| agent `frontend-engineer` | ✅ pass |  |
| agent `visualization-expert` | ✅ pass |  |
| agent `knowledge-graph-expert` | ✅ pass |  |
| agent `qa-engineer` | ✅ pass |  |
| agent `nlp-evaluator` | ✅ pass |  |
| agent `research-ethics` | ✅ pass |  |
| skill `evidence-based-citation` | ✅ pass |  |
| skill `knowledge-base-consultation` | ✅ pass |  |
| skill `structured-handoff` | ✅ pass |  |
| skill `technical-documentation` | ✅ pass |  |
| skill `python-engineering` | ✅ pass |  |
| skill `text-preprocessing` | ✅ pass |  |
| skill `static-json-data-contracts` | ✅ pass |  |
| skill `automated-testing` | ✅ pass |  |
| skill `statistical-text-analysis` | ✅ pass |  |
| skill `research-taxonomy-design` | ✅ pass |  |
| skill `annotation-protocols` | ✅ pass |  |
| skill `privacy-by-design` | ✅ pass |  |
| skill `frontend-accessibility` | ✅ pass |  |
| skill `browser-testing` | ✅ pass |  |
| skill `research-gap-analysis` | ✅ pass |  |
| skill `nltk-lexical-analysis` | ✅ pass |  |
| skill `vader-evaluative-language` | ✅ pass |  |
| skill `hedging-negation-analysis` | ✅ pass |  |
| skill `spacy-pipeline-engineering` | ✅ pass |  |
| skill `entity-ruler-patterns` | ✅ pass |  |
| skill `dependency-relation-extraction` | ✅ pass |  |
| skill `displacy-visualization` | ✅ pass |  |
| skill `academic-literature-search` | ✅ pass |  |
| skill `abstract-interpretation` | ✅ pass |  |
| skill `study-design-classification` | ✅ pass |  |
| skill `prisma-flow-reporting` | ✅ pass |  |
| skill `evidence-appraisal` | ✅ pass |  |
| skill `dataset-acquisition-provenance` | ✅ pass |  |
| skill `deduplication-record-linkage` | ✅ pass |  |
| skill `research-ethics-licensing` | ✅ pass |  |
| skill `software-architecture-design` | ✅ pass |  |
| skill `python-build-pipelines` | ✅ pass |  |
| skill `pyodide-browser-python` | ✅ pass |  |
| skill `netlify-deployment` | ✅ pass |  |
| skill `data-visualization` | ✅ pass |  |
| skill `knowledge-graph-modeling` | ✅ pass |  |
| skill `nlp-evaluation-metrics` | ✅ pass |  |
| skill `orchestration-parallel-planning` | ✅ pass |  |
| skill `team-audit-gap-detection` | ✅ pass |  |
| no orphan skill directories | ✅ pass |  |
| every skill appears in docs/skill-matrix.md | ✅ pass |  |
| CLAUDE.md exists | ✅ pass |  |
| docs/agent-brains.md exists | ✅ pass |  |

### Knowledge base coverage

| Agent | Model | Notes (excl. README) | Words |
|---|---|---|---|
| Atlas (`orchestrator`) | opus | 7 | 5,826 |
| Meta (`meta-agent`) | opus | 9 | 6,865 |
| Lex (`nltk-expert`) | opus | 10 | 6,984 |
| Syntax (`spacy-expert`) | opus | 10 | 7,962 |
| Scholar (`academic-research`) | opus | 6 | 6,057 |
| Curator (`dataset-expert`) | sonnet | 8 | 6,986 |
| Method (`methodology-expert`) | opus | 8 | 7,254 |
| Evidence (`evidence-expert`) | opus | 9 | 7,520 |
| Pyodide (`pyodide-engineer`) | sonnet | 9 | 6,337 |
| Architect (`software-architect`) | opus | 7 | 5,992 |
| Pipeline (`pipeline-engineer`) | sonnet | 8 | 6,187 |
| Netlify (`netlify-engineer`) | haiku | 10 | 8,644 |
| Interface (`frontend-engineer`) | sonnet | 7 | 5,884 |
| Visual (`visualization-expert`) | sonnet | 9 | 8,395 |
| Graph (`knowledge-graph-expert`) | sonnet | 7 | 5,385 |
| Quality (`qa-engineer`) | sonnet | 7 | 5,315 |
| Validation (`nlp-evaluator`) | opus | 6 | 4,175 |
| Ethics (`research-ethics`) | sonnet | 9 | 6,596 |
| **Total** | | **146** | **118,364** |

### Skill library

| Skill | SKILL.md words | Files in skill dir |
|---|---|---|
| `evidence-based-citation` | 908 | 2 |
| `knowledge-base-consultation` | 827 | 1 |
| `structured-handoff` | 761 | 2 |
| `technical-documentation` | 765 | 2 |
| `python-engineering` | 836 | 1 |
| `text-preprocessing` | 955 | 1 |
| `static-json-data-contracts` | 887 | 2 |
| `automated-testing` | 901 | 2 |
| `statistical-text-analysis` | 1006 | 1 |
| `research-taxonomy-design` | 1060 | 2 |
| `annotation-protocols` | 789 | 2 |
| `privacy-by-design` | 961 | 1 |
| `frontend-accessibility` | 1034 | 1 |
| `browser-testing` | 880 | 1 |
| `research-gap-analysis` | 829 | 1 |
| `nltk-lexical-analysis` | 926 | 1 |
| `vader-evaluative-language` | 887 | 1 |
| `hedging-negation-analysis` | 1064 | 2 |
| `spacy-pipeline-engineering` | 908 | 1 |
| `entity-ruler-patterns` | 954 | 3 |
| `dependency-relation-extraction` | 1096 | 1 |
| `displacy-visualization` | 807 | 1 |
| `academic-literature-search` | 875 | 1 |
| `abstract-interpretation` | 847 | 1 |
| `study-design-classification` | 1000 | 2 |
| `prisma-flow-reporting` | 933 | 2 |
| `evidence-appraisal` | 1043 | 1 |
| `dataset-acquisition-provenance` | 974 | 2 |
| `deduplication-record-linkage` | 995 | 2 |
| `research-ethics-licensing` | 967 | 2 |
| `software-architecture-design` | 845 | 2 |
| `python-build-pipelines` | 887 | 2 |
| `pyodide-browser-python` | 1196 | 1 |
| `netlify-deployment` | 978 | 2 |
| `data-visualization` | 920 | 2 |
| `knowledge-graph-modeling` | 945 | 1 |
| `nlp-evaluation-metrics` | 912 | 2 |
| `orchestration-parallel-planning` | 917 | 2 |
| `team-audit-gap-detection` | 805 | 2 |
