# EDUINTEL Skill Matrix

39 skills, deduplicated so that no two skills cover the same ability under different names. Each skill becomes `.claude/skills/<skill-id>/SKILL.md` in Step 5.

> Generated from `scripts/team/team_data.py`. **Proficiency:** ★ Expert = owns the skill, writes its standards and reviews others' use of it · ○ Working = applies it correctly under those standards.

**Summary:** 4 foundational · 11 intermediate · 24 specialist. 39 of 39 skills are shared by two or more agents; 0 are specialist-only.

## Foundational skills (every agent)

| Skill (id) | Definition | ★ Expert | ○ Working | # agents |
|---|---|---|---|---|
| **Evidence-Based Citation** (`evidence-based-citation`) | Ground every factual or technical claim in a named, linkable source (official docs, peer-reviewed paper, live measurement) with a verification date. Never fabricate citations, statistics, versions or findings, and mark anything unverified explicitly. | Scholar (`academic-research`), Ethics (`research-ethics`), Meta (`meta-agent`) | all other agents | 18 |
| **Knowledge-Base Consultation** (`knowledge-base-consultation`) | Before any technical recommendation, read your own knowledge/<agent>/ folder and the relevant docs/ research file, cite which note you relied on, and flag when the knowledge is stale or missing. | Meta (`meta-agent`) | all other agents | 18 |
| **Structured Handoff** (`structured-handoff`) | Exchange work through explicit contracts: state inputs consumed, outputs produced (paths and JSON shapes), assumptions, open risks and the next owner. Handoffs are written, not implied. | Atlas (`orchestrator`), Architect (`software-architect`) | all other agents | 18 |
| **Technical Documentation** (`technical-documentation`) | Write clear Markdown documentation using the project's research-doc structure (question, findings, implications, recommendations, limitations, sources, verified vs. recommended). | Architect (`software-architect`), Method (`methodology-expert`) | all other agents | 18 |

## Intermediate shared skills

| Skill (id) | Definition | ★ Expert | ○ Working | # agents |
|---|---|---|---|---|
| **Python Engineering** (`python-engineering`) | Write typed, tested, deterministic Python 3.13 modules with pinned dependencies, no hidden network access, and pure functions that return JSON-serialisable data. | Pipeline (`pipeline-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`) | Curator (`dataset-expert`), Pyodide (`pyodide-engineer`), Graph (`knowledge-graph-expert`), Quality (`qa-engineer`), Validation (`nlp-evaluator`), Architect (`software-architect`) | 9 |
| **Text Preprocessing** (`text-preprocessing`) | Normalise academic text safely: Unicode/whitespace cleanup, abstract reconstruction from inverted indexes, boilerplate and copyright-line removal, language filtering. Never strip negations or hedges before the analyses that need them. | Lex (`nltk-expert`), Curator (`dataset-expert`) | Syntax (`spacy-expert`), Pipeline (`pipeline-engineer`), Pyodide (`pyodide-engineer`) | 5 |
| **Static JSON Data Contracts** (`static-json-data-contracts`) | Design and validate the versioned JSON files that connect the Python build to the static front end: schemas, field naming, size budgets, lazy-loading splits, provenance fields. | Architect (`software-architect`), Pipeline (`pipeline-engineer`) | Interface (`frontend-engineer`), Visual (`visualization-expert`), Graph (`knowledge-graph-expert`), Pyodide (`pyodide-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`), Quality (`qa-engineer`) | 9 |
| **Automated Testing** (`automated-testing`) | Write pytest unit, integration, schema and benchmark tests that prove behaviour (not just execution), including failure cases and regression fixtures. | Quality (`qa-engineer`) | Pipeline (`pipeline-engineer`), Lex (`nltk-expert`), Syntax (`spacy-expert`), Validation (`nlp-evaluator`), Pyodide (`pyodide-engineer`), Curator (`dataset-expert`), Graph (`knowledge-graph-expert`) | 8 |
| **Statistical Text Analysis** (`statistical-text-analysis`) | Apply and correctly interpret corpus statistics: frequency distributions, association measures (PMI, log-likelihood, t-score) with frequency floors, TF-IDF, NMF topics, normalised trends with partial-year handling. | Lex (`nltk-expert`) | Graph (`knowledge-graph-expert`), Validation (`nlp-evaluator`), Scholar (`academic-research`), Visual (`visualization-expert`) | 5 |
| **Research Taxonomy Design** (`research-taxonomy-design`) | Build multi-label classification schemes with definitions, inclusion rules, ambiguous cases and examples; allow uncertainty and 'unclassified' rather than forcing a label. | Scholar (`academic-research`), Method (`methodology-expert`) | Evidence (`evidence-expert`), Validation (`nlp-evaluator`), Lex (`nltk-expert`), Syntax (`spacy-expert`) | 6 |
| **Annotation Protocols** (`annotation-protocols`) | Write annotation guidelines, build held-out gold samples, run independent passes, compute agreement (Cohen's kappa, span F1), adjudicate, and disclose whether labels are human or AI-assisted. | Validation (`nlp-evaluator`) | Method (`methodology-expert`), Scholar (`academic-research`), Evidence (`evidence-expert`), Ethics (`research-ethics`) | 5 |
| **Privacy by Design** (`privacy-by-design`) | Keep user-submitted text in the browser, collect no analytics on content, avoid author profiling and leaderboards, and enforce this with architecture and Content-Security-Policy. | Ethics (`research-ethics`) | Pyodide (`pyodide-engineer`), Interface (`frontend-engineer`), Architect (`software-architect`), Netlify (`netlify-engineer`) | 5 |
| **Front-end Accessibility** (`frontend-accessibility`) | Build semantic, keyboard-navigable, responsive interfaces meeting WCAG 2.2 AA intent: labelled controls, visible focus, sufficient contrast, text alternatives for charts, reduced-motion support. | Interface (`frontend-engineer`) | Visual (`visualization-expert`), Quality (`qa-engineer`) | 3 |
| **Browser Testing (Playwright)** (`browser-testing`) | Drive the production build in headless Chromium: navigation, filters, console errors, mobile viewports, Pyodide worker readiness and output, screenshots for review. | Quality (`qa-engineer`) | Pyodide (`pyodide-engineer`), Interface (`frontend-engineer`) | 3 |
| **Research Gap Analysis** (`research-gap-analysis`) | Identify apparent gaps (low-count topic x population x design cells, missing longitudinal work, conflicting findings) and label them as potential gaps requiring human verification, never as discoveries. | Evidence (`evidence-expert`) | Scholar (`academic-research`), Graph (`knowledge-graph-expert`), Visual (`visualization-expert`), Method (`methodology-expert`) | 5 |

## Specialist skills

| Skill (id) | Definition | ★ Expert | ○ Working | # agents |
|---|---|---|---|---|
| **NLTK Lexical Analysis** (`nltk-lexical-analysis`) | Use NLTK tokenizers (punkt_tab), stopwords with a domain extension, FreqDist/ConditionalFreqDist, bigram/trigram collocation finders and lexical diversity (TTR, MATTR, MTLD) on academic text. | Lex (`nltk-expert`) | Pyodide (`pyodide-engineer`), Validation (`nlp-evaluator`) | 3 |
| **VADER Evaluative-Language Analysis** (`vader-evaluative-language`) | Apply VADER at sentence level as an exploratory measure of evaluative tone, report its known failure modes (saturation, ignored hedges, domain words), and never present it as evidence of effectiveness. | Lex (`nltk-expert`) | Validation (`nlp-evaluator`), Evidence (`evidence-expert`), Pyodide (`pyodide-engineer`) | 4 |
| **Hedging and Negation Analysis** (`hedging-negation-analysis`) | Detect hedges, boosters, negation and their scope with documented lexicons (Hyland-informed) and POS/dependency filters; separate findings from author interpretation. | Lex (`nltk-expert`) | Syntax (`spacy-expert`), Evidence (`evidence-expert`), Validation (`nlp-evaluator`) | 4 |
| **spaCy Pipeline Engineering** (`spacy-pipeline-engineering`) | Configure en_core_web_sm pipelines, batch with nlp.pipe, disable unneeded components, control sentence segmentation, and export offsets, lemmas, POS and dependencies as JSON. | Syntax (`spacy-expert`) | Pipeline (`pipeline-engineer`), Validation (`nlp-evaluator`) | 3 |
| **EntityRuler Pattern Engineering** (`entity-ruler-patterns`) | Design case-insensitive token/phrase patterns with canonical ids for AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK and DATASET; place the ruler before 'ner'; export patterns for the in-browser JS matcher. | Syntax (`spacy-expert`) | Graph (`knowledge-graph-expert`), Pyodide (`pyodide-engineer`), Validation (`nlp-evaluator`) | 4 |
| **Dependency Relation Extraction** (`dependency-relation-extraction`) | Extract subject-verb-object relations (e.g., AI system -> improved -> outcome) with DependencyMatcher, carry negation and hedge flags, and mark every relation low-confidence and non-causal by default. | Syntax (`spacy-expert`) | Graph (`knowledge-graph-expert`), Evidence (`evidence-expert`) | 3 |
| **displaCy Visualization** (`displacy-visualization`) | Render dependency and entity visualizations to static SVG/HTML at build time for representative sentences. | Syntax (`spacy-expert`) | Visual (`visualization-expert`) | 2 |
| **Academic Literature Search** (`academic-literature-search`) | Design reproducible scholarly search strategies (terms, filters, date ranges, sources), document query strings, and interpret scholarly metadata. | Scholar (`academic-research`) | Curator (`dataset-expert`), Method (`methodology-expert`) | 3 |
| **Abstract Interpretation** (`abstract-interpretation`) | Read abstracts critically: separate objective, design, sample, reported results, author interpretation, limitations and recommendations. | Scholar (`academic-research`) | Evidence (`evidence-expert`), Method (`methodology-expert`) | 3 |
| **Study Design Classification** (`study-design-classification`) | Classify study designs (RCT, quasi-experimental, observational, survey, qualitative, mixed, case study, DBR, system evaluation, systematic/scoping review, meta-analysis, conceptual, position) with cue lexicons, precedence rules, confidence and abstention. | Method (`methodology-expert`) | Evidence (`evidence-expert`), Syntax (`spacy-expert`), Validation (`nlp-evaluator`) | 4 |
| **PRISMA-Style Flow Reporting** (`prisma-flow-reporting`) | Report identification, deduplication, screening and inclusion counts in a PRISMA 2020-style flow with an explicit statement that the platform is not a PRISMA-compliant systematic review. | Method (`methodology-expert`) | Curator (`dataset-expert`), Visual (`visualization-expert`) | 3 |
| **Evidence Appraisal** (`evidence-appraisal`) | Distinguish correlation from causation, recognise confounding, small samples, publication bias, retractions and conflicting results, and describe evidence profiles without collapsing them into a single score. | Evidence (`evidence-expert`) | Method (`methodology-expert`), Scholar (`academic-research`), Meta (`meta-agent`) | 4 |
| **Dataset Acquisition and Provenance** (`dataset-acquisition-provenance`) | Acquire records from OpenAlex/ERIC within documented rate limits, record query ids, timestamps and licences per record, strip keys from saved URLs, and produce versioned snapshots and manifests. | Curator (`dataset-expert`) | Pipeline (`pipeline-engineer`), Ethics (`research-ethics`) | 3 |
| **Deduplication and Record Linkage** (`deduplication-record-linkage`) | Merge cross-source records by normalised DOI, then normalised title + year, then fuzzy match; log every merge decision. | Curator (`dataset-expert`) | Method (`methodology-expert`) | 2 |
| **Research Ethics and Licensing** (`research-ethics-licensing`) | Assess licences (CC0 metadata vs. copyrighted abstracts), attribution, takedown processes, misrepresentation risks, bias and explainability requirements. | Ethics (`research-ethics`) | Curator (`dataset-expert`), Scholar (`academic-research`) | 3 |
| **Software Architecture Design** (`software-architecture-design`) | Define module boundaries, data flow, interfaces and size budgets for a Python-build + static-site + Pyodide system; record decisions as ADRs. | Architect (`software-architect`) | Atlas (`orchestrator`), Meta (`meta-agent`) | 3 |
| **Python Build Pipelines** (`python-build-pipelines`) | Build a deterministic, idempotent build entry point (python -m pipeline.build) that installs nothing at runtime, fails loudly, stamps versions, and finishes well within Netlify build limits. | Pipeline (`pipeline-engineer`) | Netlify (`netlify-engineer`), Architect (`software-architect`) | 3 |
| **Pyodide Browser Python** (`pyodide-browser-python`) | Load Pyodide 314.x in a module Web Worker, loadPackage nltk, provision NLTK data from static zips, handle errors and timeouts, and measure load size and latency. | Pyodide (`pyodide-engineer`) | Interface (`frontend-engineer`), Quality (`qa-engineer`) | 3 |
| **Netlify Deployment** (`netlify-deployment`) | Write and validate netlify.toml (build command, publish dir, PYTHON_VERSION, headers, caching), diagnose build logs, and confirm nothing depends on runtime Python. | Netlify (`netlify-engineer`) | Pipeline (`pipeline-engineer`), Architect (`software-architect`), Quality (`qa-engineer`) | 4 |
| **Data Visualization** (`data-visualization`) | Choose honest chart forms (counts with n, shares over time, heatmaps for gap matrices), label axes and units, provide accessible text alternatives, and avoid decorative or misleading encodings. | Visual (`visualization-expert`) | Interface (`frontend-engineer`), Graph (`knowledge-graph-expert`) | 3 |
| **Knowledge Graph Modeling** (`knowledge-graph-modeling`) | Model entities and relations as a graph (nodes, typed edges, supporting record ids, weights), compute co-occurrence with thresholds, and caption that co-occurrence is not causation. | Graph (`knowledge-graph-expert`) | Visual (`visualization-expert`), Syntax (`spacy-expert`) | 3 |
| **NLP Evaluation Metrics** (`nlp-evaluation-metrics`) | Compute span-level and class-level precision, recall, F1, confusion matrices and bootstrap intervals; run error analysis; report n and metric definitions; prevent circular evaluation. | Validation (`nlp-evaluator`) | Lex (`nltk-expert`), Syntax (`spacy-expert`), Method (`methodology-expert`), Quality (`qa-engineer`) | 5 |
| **Orchestration and Parallel Planning** (`orchestration-parallel-planning`) | Break work into a dependency graph, launch every task whose inputs are ready in parallel, wait only on true dependencies, track milestones, and integrate results. | Atlas (`orchestrator`) | Meta (`meta-agent`) | 2 |
| **Team Audit and Gap Detection** (`team-audit-gap-detection`) | Independently inspect the team and project for missing expertise, overlapping roles, contradictions, unverified claims and missing documentation, and propose concrete fixes. | Meta (`meta-agent`) | Atlas (`orchestrator`) | 2 |

## Agent × skill grid (intermediate and specialist skills)

Columns are numbered; the key follows the grid.

| Agent | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Atlas |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  |  |  |  |  |  | ★ | ○ |
| Meta |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  |  |  | ○ |  |  |  |  |  |  | ○ | ★ |
| Lex | ★ | ★ | ○ | ○ | ★ | ○ |  |  |  |  |  | ★ | ★ | ★ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  |  |
| Syntax | ★ | ○ | ○ | ○ |  | ○ |  |  |  |  |  |  |  | ○ | ★ | ★ | ★ | ★ |  |  | ○ |  |  |  |  |  |  |  |  |  |  | ○ | ○ |  |  |
| Scholar |  |  |  |  | ○ | ★ | ○ |  |  |  | ○ |  |  |  |  |  |  |  | ★ | ★ |  |  | ○ |  |  | ○ |  |  |  |  |  |  |  |  |  |
| Curator | ○ | ★ |  | ○ |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  |  | ○ |  | ★ | ★ | ○ |  |  |  |  |  |  |  |  |  |
| Method |  |  |  |  |  | ★ | ○ |  |  |  | ○ |  |  |  |  |  |  |  | ○ | ○ | ★ | ★ | ○ |  | ○ |  |  |  |  |  |  |  | ○ |  |  |
| Evidence |  |  |  |  |  | ○ | ○ |  |  |  | ★ |  | ○ | ○ |  |  | ○ |  |  | ○ | ○ |  | ★ |  |  |  |  |  |  |  |  |  |  |  |  |
| Pyodide | ○ | ○ | ○ | ○ |  |  |  | ○ |  | ○ |  | ○ | ○ |  |  | ○ |  |  |  |  |  |  |  |  |  |  |  |  | ★ |  |  |  |  |  |  |
| Architect | ○ |  | ★ |  |  |  |  | ○ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ★ | ○ |  | ○ |  |  |  |  |  |
| Pipeline | ★ | ○ | ★ | ○ |  |  |  |  |  |  |  |  |  |  | ○ |  |  |  |  |  |  |  |  | ○ |  |  |  | ★ |  | ○ |  |  |  |  |  |
| Netlify |  |  |  |  |  |  |  | ○ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  | ★ |  |  |  |  |  |
| Interface |  |  | ○ |  |  |  |  | ○ | ★ | ○ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  | ○ |  |  |  |  |
| Visual |  |  | ○ |  | ○ |  |  |  | ○ |  | ○ |  |  |  |  |  |  | ○ |  |  |  | ○ |  |  |  |  |  |  |  |  | ★ | ○ |  |  |  |
| Graph | ○ |  | ○ | ○ | ○ |  |  |  |  |  | ○ |  |  |  |  | ○ | ○ |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ | ★ |  |  |  |
| Quality | ○ |  | ○ | ★ |  |  |  |  | ○ | ★ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ | ○ |  |  | ○ |  |  |
| Validation | ○ |  |  | ○ | ○ | ○ | ★ |  |  |  |  | ○ | ○ | ○ | ○ | ○ |  |  |  |  | ○ |  |  |  |  |  |  |  |  |  |  |  | ★ |  |  |
| Ethics |  |  |  |  |  |  | ○ | ★ |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ○ |  | ★ |  |  |  |  |  |  |  |  |  |

**Key:** 1 = `python-engineering` · 2 = `text-preprocessing` · 3 = `static-json-data-contracts` · 4 = `automated-testing` · 5 = `statistical-text-analysis` · 6 = `research-taxonomy-design` · 7 = `annotation-protocols` · 8 = `privacy-by-design` · 9 = `frontend-accessibility` · 10 = `browser-testing` · 11 = `research-gap-analysis` · 12 = `nltk-lexical-analysis` · 13 = `vader-evaluative-language` · 14 = `hedging-negation-analysis` · 15 = `spacy-pipeline-engineering` · 16 = `entity-ruler-patterns` · 17 = `dependency-relation-extraction` · 18 = `displacy-visualization` · 19 = `academic-literature-search` · 20 = `abstract-interpretation` · 21 = `study-design-classification` · 22 = `prisma-flow-reporting` · 23 = `evidence-appraisal` · 24 = `dataset-acquisition-provenance` · 25 = `deduplication-record-linkage` · 26 = `research-ethics-licensing` · 27 = `software-architecture-design` · 28 = `python-build-pipelines` · 29 = `pyodide-browser-python` · 30 = `netlify-deployment` · 31 = `data-visualization` · 32 = `knowledge-graph-modeling` · 33 = `nlp-evaluation-metrics` · 34 = `orchestration-parallel-planning` · 35 = `team-audit-gap-detection`

## Specialist-only vs shared

* Specialist-only skills: none. Every skill has at least one second holder, so there is a reviewer for each skill and no single point of failure.
* Most widely shared non-foundational skills: `python-engineering` (9), `static-json-data-contracts` (9), `automated-testing` (8), `research-taxonomy-design` (6), `text-preprocessing` (5), `statistical-text-analysis` (5)

## Deduplication decisions

* One `statistical-text-analysis` skill covers FreqDist, collocations, TF-IDF, NMF and trends, instead of separate 'keyword extraction', 'topic modeling' and 'trend analysis' skills.
* `hedging-negation-analysis` is one skill shared by NLTK (lexicon) and spaCy (dependency scope); they are not two near-duplicates.
* `static-json-data-contracts` replaces both 'API design' and 'database schema design', because the JSON files *are* the API and the database.
* `evidence-appraisal` (judging claims) is kept separate from `study-design-classification` (labelling designs), because they have different owners, outputs and failure modes.
