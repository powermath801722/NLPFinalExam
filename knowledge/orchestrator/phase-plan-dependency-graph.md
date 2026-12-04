# EDUINTEL phase plan (Phases 1–13) as a dependency graph

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 · **Derived from:** `docs/expert-roster.md`, section "Execution phases and owners" (the authoritative table), plus the agents' "Depends on" and "Deliverables" fields in the same file.

> **Project rule: no Netlify production deploy without the project lead's explicit go-ahead.** Phase 12 ends at *deploy-ready*, with Deploy Previews only. A production deploy is a separate action that Atlas requests and the project lead approves in writing. No agent, script or skill deploys to production on its own judgement. (Sources: `CLAUDE.md` §5; `docs/expert-roster.md` Phase 12 row and Atlas's boundaries.)

## Phases, owners and real dependencies

| Phase | Leads | Hard inputs (waits on) | Key outputs |
|---|---|---|---|
| 1 Research and data acquisition | Scholar, Curator, Method, Ethics; Architect writes `schemas/*.json` from ADR-0001 | none (ADR-0003 fixes scope) | search strategy; `pipeline/acquisition/*.py`; `data/raw/snapshot-*.json`; `data/metadata/manifest.json`; `inclusion_criteria.json`; licence review; `schemas/*.json` |
| 2 Research taxonomy | Scholar, Method, Evidence | Phase 1 search strategy | `data/metadata/taxonomy.json`; term lists |
| 3 NLTK implementation | Lex, with Validation fixing evaluation criteria first; Pipeline builds the integration skeleton | Phase 1 dev sample; ADR-0001/0002 contracts | `nlp/nltk_layer.py`; `nlp/lexicons/*.json`; tests |
| 4 spaCy implementation | Syntax, with Validation fixing evaluation criteria first | Phase 1 dev sample; Phase 2 term lists; ADR-0002 | `nlp/spacy_layer.py`; `nlp/patterns/entity_patterns.jsonl`; `site/data/entity_patterns.json`; sentence-offset contract |
| 5 Evidence and methodology analysis | Pipeline implements specs from Scholar, Method, Evidence (ADR-0004) | Phases 2–4 | `nlp/classification/*`; evidence-profile and gap-matrix specs |
| 6 Advanced research intelligence | Pipeline (tfidf, topics, trends, gaps), Graph (graph.json), Evidence (review) | Phases 3–5 outputs | `nlp/advanced/*`; `site/data/graph.json` |
| 7 Application development | Architect, Interface, Visual, Graph | ADR-0001 schemas (can start on fixtures) | `site/index.html`, `site/js/*`, `site/css/*` |
| 8 Interactive analysis | Pyodide, Interface | Phase 3 NLTK functions | `site/js/pyodide-worker.mjs`; `site/py/live_nltk.py` (Pipeline exports `site/py/nltk_core.py` and `site/nltk_data/*.zip`) |
| 9 Evaluation and QA | Quality, Validation | benchmark annotations and builds | `tests/**`; `reports/test-report.md`; `site/data/evaluation.json` |
| 10 Independent peer review | Lex↔Syntax, Scholar+Evidence, Curator+Ethics, Architect+Netlify, Meta | Phase 9 | numbered findings (blocking/major/minor); `reports/meta-audit.md` |
| 11 Documentation | all, coordinated by Atlas | ongoing | docs, reports, README |
| 12 Netlify readiness | Netlify, Pipeline | Phase 9 green; **no production deploy without the project lead's go-ahead** | `netlify.toml`; `docs/deploy.md`; deploy-readiness checklist |
| 13 Final delivery | Atlas | all | executive summary (verified claims only) |

## Dependency graph

```mermaid
graph LR
  P1[1 Research & data] --> P2[2 Taxonomy]
  P1 -->|dev sample| P3[3 NLTK]
  P1 -->|dev sample| P4[4 spaCy]
  A[Architect JSON contract / schemas] --> P3
  A --> P7[7 Application]
  P2 -->|term lists| P4
  P4 -->|sentence offsets| P3
  P2 --> P5[5 Evidence & method]
  P3 --> P5
  P4 --> P5
  P3 --> P6[6 Advanced]
  P4 --> P6
  P5 --> P6
  P3 -->|NLTK functions| P8[8 Pyodide live analysis]
  P7 --> P8
  P3 & P4 & P5 & P6 & P7 & P8 --> P9[9 Evaluation & QA]
  B[Benchmark annotations, held out] --> P9
  P9 --> P10[10 Peer review]
  P9 -->|green| P12[12 Netlify readiness]
  P10 --> P13[13 Final delivery]
  P12 --> G{Project lead go-ahead?}
  G -->|yes, explicit| D[Production deploy]
  G -->|no| P13
  P11[11 Documentation, ongoing] -.-> P13
```

Note: `P4 -> P3` is the shared sentence-offset contract (spaCy owns sentence boundaries). Lex can build tokenisation, FreqDist and collocations before it arrives; only sentence-level VADER and hedge scoring wait for it.

## Parallel waves (recommended schedule)

| Wave | Run in parallel | Gate to next wave |
|---|---|---|
| W1 | Phase 1 (4 leads) · Architect drafts `schemas/` · Validation writes annotation guidelines | snapshot + dev sample + search strategy exist |
| W2 | Phase 2 · Phase 3 (non-sentence parts) · Phase 7 on fixtures · benchmark annotation (held out) | term lists + sentence-offset contract |
| W3 | Phase 4 → rest of Phase 3 · Phase 7 continues · Phase 8 starts once NLTK functions are stable | Phases 3–4 tests pass |
| W4 | Phase 5 · Phase 6 · Phase 8 | full build runs locally |
| W5 | Phase 9 (Quality + Validation) | all tests green, evaluation.json produced |
| W6 | Phase 10 reviews (5 pairs in parallel) · Phase 12 readiness (Deploy Preview only) | no open **blocking** finding |
| W7 | Phase 13 summary → request go-ahead from the project lead | written approval |

Phase 11 runs through every wave.

## Gate checks Atlas applies

* **Held-out benchmark:** the benchmark is never shared with Lex or Syntax during rule development (Validation owns it).
* **Phase 9 green** means the tests were actually run, with the command and result recorded, not just written.
* **Phase 12 → deploy:** requires (a) Phase 9 green, (b) no open blocking findings from Phase 10, (c) the project lead's explicit go-ahead recorded in the integration log. Without (c), stop at Deploy Preview.

## Sources

* `docs/expert-roster.md`, "Execution phases and owners" and agent profiles (Depends on, Deliverables, Boundaries). Verified: 2026-12-03.
* `CLAUDE.md` §5 Collaboration rules. Verified: 2026-12-03.
* Deploy Previews cost 0 credits on credit-based Netlify plans and production deploys cost 15: `docs/netlify-architecture.md` §2.3, citing https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/ (not re-fetched for this note).
* Parallelisation rules: https://code.claude.com/docs/en/sub-agents.md, "Run parallel research" and "Chain subagents". Verified: 2026-12-03.

## How this applies to EDUINTEL

* This graph is Atlas's execution plan deliverable. Update it, with a date, whenever a phase's inputs change.
* The longest chain (critical path) is P1 → P2 → P4 → P3 (sentence parts) → P5 → P6 → P9 → P10 → P13. Phase 7 and Phase 8 must not be put on the critical path by waiting for real data; they start on fixtures.
* The deploy gate is deliberately outside the automatic graph. It exists because a production deploy costs credits and publishes copyrighted abstract text, so it needs a human decision.
