# EDUINTEL: Final examination submission package

**EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform**

An NLP final project that maps the academic literature on AI in education with **NLTK** and **spaCy**, built as a static site for **Netlify**.

Prepared 2026-12-04. Every claim below links to the file that proves it. Nothing is reported as working unless it was verified, and anything not verified is marked.

## Links

| Deliverable | Value | Status |
|---|---|---|
| **Netlify URL** | **https://nlpfinal-eduintel.netlify.app** | **LIVE**, production deploy of `main` (verified 2026-12-04). Live checklist: 29 PASS, 2 PARTIAL, 0 FAIL; deploy confirmed through the Netlify API (`reports/live-verification.md`). |
| **GitHub URL** | https://github.com/powermath801722/NLPFinalExam (branch `main`) | `main` receives one squashed commit of the final tree. Development history is on `claude/intelligent-goodall-32cdjb`. |

## Deliverables checklist

| Deliverable | Requirement | Where | Evidence |
|---|---|---|---|
| Netlify URL | Public, working deployment | https://nlpfinal-eduintel.netlify.app | **Live.** Netlify verifies the committed build (ADR-0007). Live headers are correct, 0 console errors over 48 page loads, and the in-browser NLTK gives the same output as native Python (0 differing fields). |
| GitHub URL | Repository on `main` | GitHub | Pushed as the final step. |
| Research documentation | A full `docs/` folder | `docs/` (28 documents plus 6 ADRs), indexed in `docs/README.md` | Research documents, implementation documents, binding ADRs 0001–0006. |
| Agent team | All 18 subagents | `.claude/agents/` (18 files) | `docs/expert-roster.md`, `docs/agent-brains.md`. `scripts/team/validate_team.py`: 65/65. |
| Skills | A complete skill library | `.claude/skills/` (39 skills) | `docs/skill-matrix.md`. |
| Knowledge bases | One per agent | `knowledge/<agent-id>/` (18 folders, 146 notes plus READMEs) | Every note has sources and a verification date (checked by the validator). |
| NLTK | Working, tested implementation | `nlp/nltk_core.py`, `nlp/nltk_layer.py`, `site/py/live_nltk.py`, `site/js/pyodide-worker.mjs` | `docs/nlp-nltk.md`. Unit tests pass. The Pyodide worker passes 13/13. Checklist items 7–13 PASS. |
| spaCy | Working, tested implementation | `nlp/spacy_layer.py`, `nlp/patterns/` (818 patterns), `site/js/pattern-matcher.js` | `docs/nlp-spacy.md`. spaCy unit tests pass. Checklist items 14–18 PASS; item 19 is PARTIAL (no published error examples, for licensing). |
| Dataset | Documented and reproducible | `data/raw/snapshot-2026-12-04.json`, `data/metadata/`, `pipeline/acquisition/` | `reports/dataset-report.md`. Flow: 4,000 identified, 3,969 screened, 3,555 in the map; all 6 arithmetic checks pass. Abstracts are kept in a git-ignored local file because they may be copyrighted. |
| Research methodology | Transparent and documented | `docs/methodology.md`, `docs/research-taxonomy.md`, `docs/evidence-framework.md` | Inclusion criteria v1.1, design rules v1.0, claim cues v1.0.1, taxonomy v1.0 (18 categories). PRISMA-*style* flow, labelled as not PRISMA-compliant. |
| NLP evaluation | Actual measured results | `reports/nlp-evaluation.md`, `site/data/evaluation.json` | Benchmark n = 80, 3 counted runs, AI-assisted reference labels (not human gold). Final: entities F1 0.587, design accuracy 0.5625, taxonomy micro-F1 0.560, roles 0.443, hedges F1 0.612, negation F1 0.647. |
| Resources page | Academic and technical references | Site `#/resources`; `data/metadata/resources.json` | 35 verified links in 6 groups, with licences and link-check dates. Checklist item 29 PASS. |
| Final report | `reports/final-project-report.md` | `reports/final-project-report.md` | The 10 required sections plus "What the application cannot establish". |

Additional reports: `reports/research-analysis.md` (descriptive analysis of the corpus), `reports/live-verification.md` (Step 8), `reports/deploy-readiness.md` (Step 7), `reports/test-report.md`, the Phase 10 peer reviews (`reports/review-*.md`, `reports/validity-audit.md`, `reports/meta-audit.md`), `reports/integration-log.md` (every handoff and decision) and `reports/lead-decisions.md`.

## Executive summary

- **Dataset size:** 3,555 research records in the map (OpenAlex 2,862; ERIC 693), from 4,000 identified in snapshot 2026-12-04. This yields 30,072 sentences and 51,131 entity mentions.
- **Completed features:**
  - 18 sections, including the dashboard, explorer, evidence intelligence, 7 thematic observatories, research methods, trends, the privacy-safe researcher explorer, the knowledge graph, the research gap observatory, in-browser NLTK analysis (Pyodide), the methodology and validation page, and resources.
  - Every panel is labelled with the method that produced it.
  - Full list: `reports/final-project-report.md` §1.
- **Measured evaluation results** (n = 80, benchmark run 3; AI-assisted reference labels, not human gold):

  | Component | Result |
  |---|---|
  | Entities | exact-span F1 0.587 (P 0.722, R 0.494) |
  | Study design | accuracy 0.5625 |
  | Taxonomy | micro-F1 0.560 |
  | Sentence roles | accuracy 0.443 |
  | Hedges | F1 0.612 |
  | Negation | F1 0.647 |

  Agreement between the two annotation passes: kappa 0.76–0.92; entity span F1 0.90.

- **Test results** (frozen tree, 2026-12-04):

  | Suite | Result |
  |---|---|
  | pytest | 844 passed, 0 failed, 1 skipped |
  | Site smoke, sample data and real data | 137/137 each |
  | Charts | 543/543 |
  | Pyodide worker | 13/13 |
  | Pattern matcher | 10 passed |
  | Team validator | 65/65 |
  | 32-item checklist (live site) | 29 PASS, 2 PARTIAL, 0 FAIL; item 32 (production deploy) confirmed through the Netlify API |

  The skip is the guard that refuses benchmark scoring outside a release run. The earlier licensing-test failure was resolved by lead decision 9.

- **Known limitations:**
  - a seeded, English-only, two-source sample weighted to 2025–2026;
  - modest classifier accuracy;
  - no human gold labels;
  - conflicts grouped by category × population, not by outcome;
  - 0 flagged gap cells at the spec thresholds;
  - known dedup errors affecting 3 records, deferred;
  - Firefox and WebKit not tested.

  Details: `reports/final-project-report.md` §7.

- **Remaining work:**
  - the lead's decisions 1–10 (`reports/lead-decisions.md`);
  - after decision 1 and the go-ahead: a Netlify Deploy Preview, then the post-deploy checks (`node tests/browser/test_checklist.mjs --base <url>`, `docs/deploy.md` §9), then production;
  - an optional human spot-check of the benchmark labels.

## What the application cannot establish

A polished dashboard can make weak evidence look more convincing than it is. In short (the full section is in `reports/final-project-report.md`):

1. **Dataset coverage.** The corpus is a seeded sample: 4,000 of more than 40,000 reported hits, from two sources (OpenAlex and ERIC), English only (83 non-English abstracts excluded by heuristic rules), and heavily weighted to 2025–2026. If a topic is absent from the map, that does not mean it is absent from the literature. Known-item recall per category has never been measured.
2. **Language-model and NLP errors.** spaCy's published OntoNotes accuracy does not apply to academic abstracts. Measured on this benchmark:
   - entity recall about 0.49;
   - sentence-role accuracy about 0.44;
   - VADER saturates on whole abstracts, so it is shown only as exploratory sentence-level tone and never as effectiveness.
3. **Classification uncertainty.**
   - 28.2% of records have no category, and 632 have no classified design.
   - Over half of the category labels are low-confidence.
   - All reference labels are AI-assisted, with a human spot-check of n = 0.
   - Direction, causal-wording and booster outputs are not benchmarked.
4. **Publication bias.** Abstracts over-report positive findings, and authors may describe results more favourably than the data support ("spin"). Counts of positive-sounding sentences are therefore not vote counts and not evidence that AI interventions work. Only 15 records are classified as randomised controlled trials.
5. **Research mapping vs. a formal systematic review.** EDUINTEL has no registered protocol, no full-text screening, no risk-of-bias assessment, no GRADE certainty and no meta-analysis. Its flow diagram only borrows the PRISMA 2020 layout, and it is not PRISMA-compliant. It describes what a sample of abstracts says. It can help plan a systematic review but cannot replace one. Co-occurrence is not causation, and an empty gap-matrix cell is only a potential gap requiring human verification.

## How to reproduce

```bash
python3.13 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
```

```bash
python -m pipeline.build
```

```bash
pytest -q
```

```bash
node tests/browser/test_checklist.mjs
```

The build needs the local abstracts file (see `README.md`). `python -m pipeline.acquisition` refreshes the snapshot; it is developer-only and rate-limited.

## AI assistance and academic integrity

This project was built by a team of Claude agents directed by the project lead. The agents wrote the code, documents, annotation labels and reports. All annotation labels are disclosed as AI-assisted reference labels, not human gold. Sources are cited with verification dates, and every number traces to a file in this repository. Follow your course's rules on disclosing AI assistance.
