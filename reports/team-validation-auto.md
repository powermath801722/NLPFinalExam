## Automated validation (`scripts/team/validate_team.py`)

**Result: 9/65 checks passed.** FAILURES PRESENT.

| Check | Result | Detail |
|---|---|---|
| team_data.py internal consistency | ✅ pass |  |
| 18 agents in roster | ✅ pass | 18 |
| required roles present (orchestrator, meta, NLTK, spaCy) | ✅ pass |  |
| agent display names unique | ✅ pass |  |
| agent `orchestrator` | ❌ FAIL | unresolved skills ['orchestration-parallel-planning', 'software-architecture-design', 'team-audit-gap-detection', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `meta-agent` | ❌ FAIL | unresolved skills ['team-audit-gap-detection', 'evidence-appraisal', 'software-architecture-design', 'orchestration-parallel-planning', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `nltk-expert` | ❌ FAIL | unresolved skills ['nltk-lexical-analysis', 'vader-evaluative-language', 'hedging-negation-analysis', 'statistical-text-analysis', 'text-preprocessing', 'python-engineering', 'automated-testing', 'nlp-evaluation-metrics', 'static-json-data-contracts', 'research-taxonomy-design', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `spacy-expert` | ❌ FAIL | unresolved skills ['spacy-pipeline-engineering', 'entity-ruler-patterns', 'dependency-relation-extraction', 'displacy-visualization', 'hedging-negation-analysis', 'text-preprocessing', 'python-engineering', 'automated-testing', 'nlp-evaluation-metrics', 'static-json-data-contracts', 'study-design-classification', 'knowledge-graph-modeling', 'research-taxonomy-design', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `academic-research` | ❌ FAIL | unresolved skills ['academic-literature-search', 'abstract-interpretation', 'research-taxonomy-design', 'research-gap-analysis', 'evidence-appraisal', 'statistical-text-analysis', 'annotation-protocols', 'research-ethics-licensing', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `dataset-expert` | ❌ FAIL | unresolved skills ['dataset-acquisition-provenance', 'text-preprocessing', 'academic-literature-search', 'prisma-flow-reporting', 'research-ethics-licensing', 'python-engineering', 'automated-testing', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `methodology-expert` | ❌ FAIL | unresolved skills ['study-design-classification', 'prisma-flow-reporting', 'research-taxonomy-design', 'evidence-appraisal', 'abstract-interpretation', 'academic-literature-search', 'annotation-protocols', 'nlp-evaluation-metrics', 'research-gap-analysis', 'technical-documentation', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff']; knowledge README missing; only 0 knowledge notes |
| agent `evidence-expert` | ❌ FAIL | unresolved skills ['evidence-appraisal', 'research-gap-analysis', 'abstract-interpretation', 'study-design-classification', 'hedging-negation-analysis', 'dependency-relation-extraction', 'vader-evaluative-language', 'research-taxonomy-design', 'annotation-protocols', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `pyodide-engineer` | ❌ FAIL | unresolved skills ['pyodide-browser-python', 'nltk-lexical-analysis', 'vader-evaluative-language', 'entity-ruler-patterns', 'privacy-by-design', 'browser-testing', 'static-json-data-contracts', 'text-preprocessing', 'python-engineering', 'automated-testing', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `software-architect` | ❌ FAIL | unresolved skills ['software-architecture-design', 'static-json-data-contracts', 'python-build-pipelines', 'netlify-deployment', 'privacy-by-design', 'python-engineering', 'structured-handoff', 'technical-documentation', 'evidence-based-citation', 'knowledge-base-consultation']; knowledge README missing; only 0 knowledge notes |
| agent `pipeline-engineer` | ❌ FAIL | unresolved skills ['python-build-pipelines', 'static-json-data-contracts', 'python-engineering', 'spacy-pipeline-engineering', 'dataset-acquisition-provenance', 'netlify-deployment', 'text-preprocessing', 'automated-testing', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `netlify-engineer` | ❌ FAIL | unresolved skills ['netlify-deployment', 'python-build-pipelines', 'privacy-by-design', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `frontend-engineer` | ❌ FAIL | unresolved skills ['frontend-accessibility', 'data-visualization', 'pyodide-browser-python', 'static-json-data-contracts', 'privacy-by-design', 'browser-testing', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `visualization-expert` | ❌ FAIL | unresolved skills ['data-visualization', 'frontend-accessibility', 'knowledge-graph-modeling', 'displacy-visualization', 'statistical-text-analysis', 'research-gap-analysis', 'prisma-flow-reporting', 'static-json-data-contracts', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `knowledge-graph-expert` | ❌ FAIL | unresolved skills ['knowledge-graph-modeling', 'dependency-relation-extraction', 'entity-ruler-patterns', 'statistical-text-analysis', 'research-gap-analysis', 'python-engineering', 'static-json-data-contracts', 'automated-testing', 'data-visualization', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `qa-engineer` | ❌ FAIL | unresolved skills ['automated-testing', 'browser-testing', 'frontend-accessibility', 'pyodide-browser-python', 'netlify-deployment', 'nlp-evaluation-metrics', 'static-json-data-contracts', 'python-engineering', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `nlp-evaluator` | ❌ FAIL | unresolved skills ['nlp-evaluation-metrics', 'annotation-protocols', 'automated-testing', 'nltk-lexical-analysis', 'vader-evaluative-language', 'hedging-negation-analysis', 'spacy-pipeline-engineering', 'entity-ruler-patterns', 'study-design-classification', 'statistical-text-analysis', 'research-taxonomy-design', 'python-engineering', 'evidence-based-citation', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| agent `research-ethics` | ❌ FAIL | unresolved skills ['research-ethics-licensing', 'privacy-by-design', 'evidence-based-citation', 'annotation-protocols', 'dataset-acquisition-provenance', 'knowledge-base-consultation', 'structured-handoff', 'technical-documentation']; knowledge README missing; only 0 knowledge notes |
| skill `evidence-based-citation` | ❌ FAIL | SKILL.md missing |
| skill `knowledge-base-consultation` | ❌ FAIL | SKILL.md missing |
| skill `structured-handoff` | ❌ FAIL | SKILL.md missing |
| skill `technical-documentation` | ❌ FAIL | SKILL.md missing |
| skill `python-engineering` | ❌ FAIL | SKILL.md missing |
| skill `text-preprocessing` | ❌ FAIL | SKILL.md missing |
| skill `static-json-data-contracts` | ❌ FAIL | SKILL.md missing |
| skill `automated-testing` | ❌ FAIL | SKILL.md missing |
| skill `statistical-text-analysis` | ❌ FAIL | SKILL.md missing |
| skill `research-taxonomy-design` | ❌ FAIL | SKILL.md missing |
| skill `annotation-protocols` | ❌ FAIL | SKILL.md missing |
| skill `privacy-by-design` | ❌ FAIL | SKILL.md missing |
| skill `frontend-accessibility` | ❌ FAIL | SKILL.md missing |
| skill `browser-testing` | ❌ FAIL | SKILL.md missing |
| skill `research-gap-analysis` | ❌ FAIL | SKILL.md missing |
| skill `nltk-lexical-analysis` | ❌ FAIL | SKILL.md missing |
| skill `vader-evaluative-language` | ❌ FAIL | SKILL.md missing |
| skill `hedging-negation-analysis` | ❌ FAIL | SKILL.md missing |
| skill `spacy-pipeline-engineering` | ❌ FAIL | SKILL.md missing |
| skill `entity-ruler-patterns` | ❌ FAIL | SKILL.md missing |
| skill `dependency-relation-extraction` | ❌ FAIL | SKILL.md missing |
| skill `displacy-visualization` | ❌ FAIL | SKILL.md missing |
| skill `academic-literature-search` | ❌ FAIL | SKILL.md missing |
| skill `abstract-interpretation` | ❌ FAIL | SKILL.md missing |
| skill `study-design-classification` | ❌ FAIL | SKILL.md missing |
| skill `prisma-flow-reporting` | ❌ FAIL | SKILL.md missing |
| skill `evidence-appraisal` | ❌ FAIL | SKILL.md missing |
| skill `dataset-acquisition-provenance` | ❌ FAIL | SKILL.md missing |
| skill `deduplication-record-linkage` | ✅ pass |  |
| skill `research-ethics-licensing` | ❌ FAIL | SKILL.md missing |
| skill `software-architecture-design` | ❌ FAIL | SKILL.md missing |
| skill `python-build-pipelines` | ❌ FAIL | SKILL.md missing |
| skill `pyodide-browser-python` | ❌ FAIL | SKILL.md missing |
| skill `netlify-deployment` | ❌ FAIL | SKILL.md missing |
| skill `data-visualization` | ❌ FAIL | SKILL.md missing |
| skill `knowledge-graph-modeling` | ❌ FAIL | SKILL.md missing |
| skill `nlp-evaluation-metrics` | ❌ FAIL | SKILL.md missing |
| skill `orchestration-parallel-planning` | ❌ FAIL | SKILL.md missing |
| skill `team-audit-gap-detection` | ❌ FAIL | SKILL.md missing |
| no orphan skill directories | ✅ pass |  |
| every skill appears in docs/skill-matrix.md | ✅ pass |  |
| CLAUDE.md exists | ✅ pass |  |
| docs/agent-brains.md exists | ✅ pass |  |

### Knowledge base coverage

| Agent | Model | Notes (excl. README) | Words |
|---|---|---|---|
| Atlas (`orchestrator`) | opus | 0 | 0 |
| Meta (`meta-agent`) | opus | 0 | 0 |
| Lex (`nltk-expert`) | opus | 0 | 0 |
| Syntax (`spacy-expert`) | opus | 0 | 0 |
| Scholar (`academic-research`) | opus | 0 | 0 |
| Curator (`dataset-expert`) | sonnet | 0 | 0 |
| Method (`methodology-expert`) | opus | 0 | 0 |
| Evidence (`evidence-expert`) | opus | 0 | 0 |
| Pyodide (`pyodide-engineer`) | sonnet | 0 | 0 |
| Architect (`software-architect`) | opus | 0 | 0 |
| Pipeline (`pipeline-engineer`) | sonnet | 0 | 0 |
| Netlify (`netlify-engineer`) | haiku | 0 | 0 |
| Interface (`frontend-engineer`) | sonnet | 0 | 0 |
| Visual (`visualization-expert`) | sonnet | 0 | 0 |
| Graph (`knowledge-graph-expert`) | sonnet | 0 | 0 |
| Quality (`qa-engineer`) | sonnet | 0 | 0 |
| Validation (`nlp-evaluator`) | opus | 0 | 0 |
| Ethics (`research-ethics`) | sonnet | 0 | 0 |
| **Total** | | **0** | **0** |

### Skill library

| Skill | SKILL.md words | Files in skill dir |
|---|---|---|
| `deduplication-record-linkage` | 1013 | 3 |
