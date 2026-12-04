# EDUINTEL — Project Overview

**The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform**
Academic research intelligence · Version 1 · NLP final project

## 1. Research question

Can a static web application, built with NLTK and spaCy and deployed on Netlify, map the published research on artificial intelligence in education, so that a reader can see what is studied, how it is studied, what the authors report and where the evidence is thin or contested? And can it do this without overstating what that literature demonstrates?

## 2. Detailed findings: what EDUINTEL is (and is not)

EDUINTEL is a **descriptive research map**. It acquires bibliographic metadata and abstracts for a few thousand research records on AI in education, runs a reproducible NLP pipeline over them, and publishes the results as an explorable static site.

It is **not** a systematic review, a meta-analysis or a verdict on whether any AI intervention "works". Counting positive-sounding abstracts is not evidence of effectiveness. The platform therefore keeps these apart:

| Layer | Example | How EDUINTEL treats it |
|---|---|---|
| Reported finding | "Students in the treatment group scored higher on the post-test" | Extracted as a *claim sentence*, linked to its source |
| Author interpretation | "This suggests AI tutors can transform learning" | Flagged as interpretation; hedging cues highlighted |
| Limitation | "The small sample limits generalizability" | Extracted as a *limitation sentence* |
| Correlational vs causal language | "was associated with" vs "caused / improved" | Classified by cue type and shown with a warning |
| Open question | "Future research should examine long-term effects" | Collected into the Research Gap Observatory |

### Guiding research questions (the twelve dimensions)

> **Updated 2026-12-04:** the project lead's Step 6 brief sets **18 taxonomy categories** (taxonomy v1.0, `data/metadata/taxonomy.json`, documented in `docs/research-taxonomy.md`, including a 12→18 crosswalk in §2.2). The twelve dimensions below are the original framing and remain as guiding questions.

1. Generative AI and student learning outcomes
2. AI tutoring compared with traditional tutoring
3. Critical thinking, creativity and independent reasoning
4. Student engagement, motivation and retention
5. Teacher productivity, workload and instructional quality
6. Educational equity, accessibility and socioeconomic disparities
7. Student privacy, data protection and surveillance
8. Algorithmic bias, fairness and transparency
9. Academic integrity, plagiarism and AI-assisted cheating
10. Automated assessment, grading and feedback
11. Long-term educational and cognitive consequences (dependency, skill development)
12. Educational policy, governance and institutional adoption

### Division of labour between the two NLP libraries

| NLTK: lexical and statistical layer | spaCy: structural and semantic layer |
|---|---|
| Sentence and word tokenization (punkt_tab) | Named entities (en_core_web_sm) |
| Stopwords + domain stopword list | EntityRuler for AI systems, ed-tech, methods, outcomes, populations, policy |
| FreqDist / ConditionalFreqDist of research terms by year and topic | Lemmas and part-of-speech tags |
| Bigram/trigram collocations (PMI, likelihood ratio) | Noun chunks → research concepts |
| Lexical diversity | Dependency parse → "AI system → verb → outcome" relations |
| VADER evaluative tone (*exploratory only*) | Sentence structure for claim/limitation extraction |
| Negation, hedging and booster lexicons | displaCy visualizations |
| Runs **live in the browser** via Pyodide for "Analyze your own research" | Runs at **build time**; its rule patterns are also exported for an in-browser matcher |

### Planned application modules

Executive Research Dashboard · Research Explorer · Evidence Landscape · Learning Outcomes Observatory · AI Tutoring & Personalized Learning · Critical Thinking & Cognitive Outcomes · Teachers & Institutional Impact · Equity & Accessibility · Ethics, Privacy & Algorithmic Bias · Academic Integrity · Research Methodology Explorer · Temporal Research Trends · Researcher & Institution Explorer · Entity & Relationship Knowledge Graph · Research Gap Observatory · Analyze Your Own Research · NLP Methodology & Validation · Research Sources & Resources

## 3. Technical implications

* The corpus is **abstracts plus metadata**, not full text. All coverage claims must say so.
* The target is 2,500+ records. The real count is whatever the acquisition actually returns after deduplication and screening, and it is reported as measured.
* Every derived value (topic tag, entity, design label, claim sentence) must carry its source record ID, the method that produced it and the pipeline version.
* Netlify constraints (see `netlify-architecture.md`) shape everything: Python runs during the build, not per request.

## 4. Implementation recommendations

* Treat evaluation as a first-class feature: a human-annotated benchmark sample with precision, recall and F1 reported in the app.
* Prefer a few validated methods over many unvalidated ones.
* Label every panel with the library or method that produced it (NLTK, spaCy, both, or rule-based classifier).

## 5. Limitations and uncertainties

* Abstract language is promotional and compressed, and abstracts omit many study details.
* Database indexing is biased toward English-language, Global-North journals.
* Rule-based classifiers make systematic errors, which must be measured and shown.
* The platform cannot assess risk of bias or compute effect sizes.

## 6. Sources

See the individual research documents. Each lists its authoritative sources with a verification date.

## 7. Verified facts vs. recommendations

| Statement | Type |
|---|---|
| EDUINTEL is a descriptive map, not a systematic review | Design decision (recommendation) |
| Library division above | Recommendation, justified in `nltk-research.md` and `spacy-research.md` |
| Corpus size | Unknown until acquisition; reported as measured in `reports/dataset-report.md` |
