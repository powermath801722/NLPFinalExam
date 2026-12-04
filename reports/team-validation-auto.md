## Automated validation (`scripts/team/validate_team.py`)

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
| Meta (`meta-agent`) | opus | 9 | 6,872 |
| Lex (`nltk-expert`) | opus | 10 | 6,984 |
| Syntax (`spacy-expert`) | opus | 10 | 7,962 |
| Scholar (`academic-research`) | opus | 6 | 6,057 |
| Curator (`dataset-expert`) | sonnet | 8 | 6,986 |
| Method (`methodology-expert`) | opus | 8 | 7,254 |
| Evidence (`evidence-expert`) | opus | 9 | 7,520 |
| Pyodide (`pyodide-engineer`) | sonnet | 9 | 6,147 |
| Architect (`software-architect`) | opus | 7 | 5,878 |
| Pipeline (`pipeline-engineer`) | sonnet | 8 | 6,187 |
| Netlify (`netlify-engineer`) | haiku | 10 | 8,530 |
| Interface (`frontend-engineer`) | sonnet | 7 | 5,846 |
| Visual (`visualization-expert`) | sonnet | 9 | 8,395 |
| Graph (`knowledge-graph-expert`) | sonnet | 7 | 5,385 |
| Quality (`qa-engineer`) | sonnet | 7 | 5,315 |
| Validation (`nlp-evaluator`) | opus | 6 | 4,175 |
| Ethics (`research-ethics`) | sonnet | 9 | 6,596 |
| **Total** | | **146** | **117,915** |

### Skill library

| Skill | SKILL.md words | Files in skill dir |
|---|---|---|
| `evidence-based-citation` | 908 | 2 |
| `knowledge-base-consultation` | 827 | 1 |
| `structured-handoff` | 758 | 2 |
| `technical-documentation` | 765 | 2 |
| `python-engineering` | 836 | 1 |
| `text-preprocessing` | 955 | 1 |
| `static-json-data-contracts` | 880 | 2 |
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
| `spacy-pipeline-engineering` | 907 | 1 |
| `entity-ruler-patterns` | 954 | 3 |
| `dependency-relation-extraction` | 1096 | 1 |
| `displacy-visualization` | 807 | 1 |
| `academic-literature-search` | 851 | 1 |
| `abstract-interpretation` | 847 | 1 |
| `study-design-classification` | 1000 | 2 |
| `prisma-flow-reporting` | 933 | 2 |
| `evidence-appraisal` | 1043 | 1 |
| `dataset-acquisition-provenance` | 928 | 2 |
| `deduplication-record-linkage` | 1013 | 2 |
| `research-ethics-licensing` | 967 | 2 |
| `software-architecture-design` | 845 | 2 |
| `python-build-pipelines` | 895 | 2 |
| `pyodide-browser-python` | 1142 | 1 |
| `netlify-deployment` | 969 | 2 |
| `data-visualization` | 920 | 2 |
| `knowledge-graph-modeling` | 945 | 1 |
| `nlp-evaluation-metrics` | 912 | 2 |
| `orchestration-parallel-planning` | 917 | 2 |
| `team-audit-gap-detection` | 798 | 2 |
