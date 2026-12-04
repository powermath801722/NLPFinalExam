# EDUINTEL Research Documentation — Index

**EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform**

This folder is the technical and methodological foundation for the expert-agent team and every development decision. Each research document uses the same structure: research question · detailed findings · technical implications · implementation recommendations · limitations and uncertainties · sources (with verification date) · verified facts vs. recommendations.

Research verified on **2026-12-03** against current official documentation, live API responses and live experiments.

| # | Document | What it answers |
|---|---|---|
| 1 | [project-overview.md](project-overview.md) | What EDUINTEL is, its research dimensions (now the 18-category taxonomy v1.0, see research-taxonomy.md), and why it is a research *map* and not a verdict |
| 2 | [nltk-research.md](nltk-research.md) | What NLTK does best here: tokenization, collocations, lexical diversity, VADER (with measured limits), hedging and negation, data packages, Pyodide |
| 3 | [spacy-research.md](spacy-research.md) | What spaCy does best: model choice, NER errors on AI/education text, EntityRuler labels, noun chunks, dependency relations, displaCy, throughput, evaluation |
| 4 | [academic-datasets.md](academic-datasets.md) | OpenAlex, ERIC, Semantic Scholar, Crossref, PubMed, arXiv: access, licences, live counts, abstract coverage, recommended queries and schema |
| 5 | [netlify-architecture.md](netlify-architecture.md) | What runs where on Netlify (build, deploy, runtime, Functions, Edge, browser), Pyodide live test, draft `netlify.toml` |
| 6 | [research-methodology.md](research-methodology.md) | Systematic review principles, PRISMA 2020, inclusion criteria, study-design taxonomy, RoB, GRADE, why sentiment is not synthesis |
| 7 | [advanced-nlp-methods.md](advanced-nlp-methods.md) | TF-IDF, topics, similarity, trends, citations, knowledge graphs, gap mapping, claim extraction: V1 vs future |
| 8 | [ethics-and-responsible-research.md](ethics-and-responsible-research.md) | Licensing, attribution, provenance, privacy, misrepresentation risks, bias, explainability, UI requirements |
| 9 | [evaluation-and-benchmarks.md](evaluation-and-benchmarks.md) | How every NLP output will be measured (P/R/F1, κ), annotation protocol, anti-circularity rules |
| 10 | [technical-recommendations.md](technical-recommendations.md) | **Final architecture**: component diagram, data flow, dependencies, sizes, build strategy, limitations |

## The most important findings

1. **On Netlify, Python runs only at build time.** Netlify Functions support TypeScript, JavaScript and Go, not Python. NLTK and spaCy therefore run during the build and save their results as static JSON.
2. **Pyodide 314.0.8 can run NLTK 3.9.4 in the browser (tested live), but not spaCy.** spaCy's compiled dependencies are not available for WebAssembly. Live "Analyze your own research" therefore uses NLTK in the browser, plus the exported spaCy EntityRuler patterns applied by a clearly labelled JS matcher.
3. **VADER is not evidence.** On real academic abstracts it is overwhelmingly positive and ignores hedging, so it is shown only as an *exploratory* sentence-level "evaluative tone" measure.
4. **OpenAlex (CC0 metadata) is the primary source and ERIC the supplement.** Abstracts may be publisher-copyrighted, so they are shown with attribution and link-back, and there is no bulk export.
5. **EDUINTEL is a descriptive research map, not a systematic review or meta-analysis.** It shows a PRISMA-*style* record flow and says clearly that it is not PRISMA-compliant.

## Team documents (Step 4 onward)

| Document | Contents |
|---|---|
| [expert-roster.md](expert-roster.md) | The 18-agent team: roles, responsibilities, skills, models, personalities, boundaries, and why there is no DBA or backend engineer |
| [skill-matrix.md](skill-matrix.md) | 39 deduplicated skills: definitions, levels, expert and working holders, agent × skill grid |
| [agent-brains.md](agent-brains.md) | Agent names, models (Opus/Sonnet/Haiku), personalities and why each model was chosen |
| [team-validation.md](team-validation.md) | Step 5 validation: automated checks, Meta's independent audit (23 findings) and how each was resolved |
| [adr/README.md](adr/README.md) | Architecture Decision Records 0001–0006 (with amendments): binding decisions that override older notes |

The roster, matrix and agent brains are generated from `scripts/team/team_data.py`.

## Implementation documents (Step 6 onward)

These describe what was actually built. Where they disagree with the Step 3 research documents above, the implementation documents and the ADRs win.

| Area | Document | Owner | Contents |
|---|---|---|---|
| Research design | [research-taxonomy.md](research-taxonomy.md) | Scholar | The 18 AI-in-education categories (taxonomy v1.0): definitions, seed terms, ambiguous cases, abstention |
| Research design | [methodology.md](methodology.md) | Method | Inclusion criteria, PRISMA-*style* flow (not PRISMA-compliant), study-design rules v1.0 |
| Research design | [evidence-framework.md](evidence-framework.md) | Evidence | Claim cues, evidence profiles, conflict and gap-matrix rules; why there is no single evidence score |
| Ethics | [data-licensing.md](data-licensing.md) | Ethics | Rights tiers, the 100-word excerpt budget, attribution, takedowns, no bulk export |
| Ethics | [privacy.md](privacy.md) | Ethics | In-browser analysis, no analytics, CSP, author data minimisation |
| Architecture | [architecture.md](architecture.md) | Architect | Build-time vs browser components, the site/data JSON contracts (25 schemas), size budgets |
| NLP | [nlp-nltk.md](nlp-nltk.md) | Lex | NLTK layer at build time and in Pyodide: tokenisation, VADER tone, hedges and negation, collocations, KWIC |
| NLP | [nlp-spacy.md](nlp-spacy.md) | Syntax | spaCy pipeline, EntityRuler (818 patterns, 7 custom labels), claim relations, displaCy samples |
| NLP | [knowledge-graph.md](knowledge-graph.md) | Graph | Entity co-occurrence graph and ego networks (co-occurrence is not causation) |
| Evaluation | [evaluation-plan.md](evaluation-plan.md) | Validation | Benchmark design, dev/benchmark split, anti-circularity rules |
| Browser | [browser-analysis.md](browser-analysis.md) | Pyodide | "Analyze Your Own Research": Pyodide worker, NLTK data zips, the JS pattern matcher, measured load times |
| Front end | [visualization-guide.md](visualization-guide.md) | Visual | Chart forms, encodings, captions, accessible palette, what each chart must not be read as |
| Deploy | [deploy.md](deploy.md) | Netlify | `netlify.toml`, build settings, previews vs production, verification, rollback (no deploy made) |

## Reports (`../reports/`)

| Report | Contents |
|---|---|
| [dataset-report.md](../reports/dataset-report.md) | Acquisition from OpenAlex and ERIC, deduplication, retractions, screening counts |
| [build-report.md](../reports/build-report.md) | Build stages, timings, file sizes against budgets, topic-model choice |
| [annotation-agreement.md](../reports/annotation-agreement.md) | Agreement between the two AI-assisted annotation passes, and adjudication |
| [nlp-evaluation.md](../reports/nlp-evaluation.md) | Benchmark runs 1 and 2 (n = 80, AI-assisted reference labels, not human gold) and dev-split error analysis |
| [research-analysis.md](../reports/research-analysis.md) | Scholar: descriptive analysis of what the corpus studies, how, what authors report, where evidence is thin, and what it cannot establish |
| [deploy-readiness.md](../reports/deploy-readiness.md) | Step 7: Netlify readiness checks (clean-environment build, published directory, three execution environments); not deployed |
| [pyodide-performance.md](../reports/pyodide-performance.md) | Browser load time, size, parity and CSP measurements |
| [test-report.md](../reports/test-report.md) | Phase 9 QA: pytest, browser, privacy canary, accessibility (axe), determinism |
| [validity-audit.md](../reports/validity-audit.md) | Evidence (written with Scholar's perspective as a brief; Scholar did not co-author): overclaiming scan and validity audit of the built outputs |
| [review-licensing-provenance.md](../reports/review-licensing-provenance.md) | Ethics (Curator's provenance perspective as a brief; Curator did not co-author): licensing, provenance and privacy review |
| [review-architecture-deploy.md](../reports/review-architecture-deploy.md) | Architect (Netlify's runbook reviewed; Netlify did not co-author): deploy feasibility and schema review |
| [review-nltk-spacy.md](../reports/review-nltk-spacy.md) | Lex, reviewing both directions (Syntax applied the resulting fixes): cross-review of the NLTK and spaCy outputs |
| [meta-audit.md](../reports/meta-audit.md) | Meta: whole-project audit |
| [integration-log.md](../reports/integration-log.md) | Atlas: every handoff, verification re-run and decision, in order |
| [lead-decisions.md](../reports/lead-decisions.md) | Decisions reserved for the project lead |
