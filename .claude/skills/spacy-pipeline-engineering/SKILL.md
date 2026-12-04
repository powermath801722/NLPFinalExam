---
name: spacy-pipeline-engineering
description: Configure and run EDUINTEL's build-time spaCy pipeline - en_core_web_sm 3.8.0 on spaCy 3.8.x with the EntityRuler before ner, batching with nlp.pipe(as_tuples=True), disabling or excluding components per pass, parser vs senter sentence segmentation, and exporting character offsets, entities, lemmas, POS and dependencies as static JSON. Use when writing or reviewing nlp/spacy_layer.py, the spaCy part of python -m pipeline.build, model pinning in requirements.txt, build-time performance, or anyone proposing to run spaCy in the browser.
---

# spaCy Pipeline Engineering

## Purpose
Make spaCy EDUINTEL's build-time structural layer (sentences, entities, lemmas, noun-chunk concepts, dependency triples, displaCy samples) and serialise everything the static site needs, because **spaCy does not run in Pyodide**: spacy, thinc, blis, cymem, preshed, murmurhash and srsly are absent from Pyodide 314.0.8 and PyPI has no wasm wheels.

## When to use / when not to
- Use: loading the model, pipeline order, batching, per-pass component selection, JSON export, build timing.
- Not here: pattern design (`entity-ruler-patterns`), relation rules (`dependency-relation-extraction`), rendering (`displacy-visualization`), scoring (`nlp-evaluation-metrics`). Do not duplicate NLTK work: if spaCy sentences and lemmas are stored, NLTK should not recompute them at build time.

## Procedure
1. **Pin**: `spacy==3.8.*` (exact pin at implementation; local venv 3.8.18) and the model wheel from the GitHub release URL `https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl` (12,806,118 bytes; model requires spaCy >=3.8.0,<3.9.0). No md/lg/trf (trf pulls torch).
2. **Load once** in `load_pipeline()`; add the EntityRuler `before="ner"` with `phrase_matcher_attr="LOWER"` and `validate=True`; load patterns with other pipes disabled (see `entity-ruler-patterns`). Fail the build loudly if the model or pattern file is missing.
3. **Batch** with `nlp.pipe(texts, as_tuples=True, batch_size=64)` so record ids travel with docs; `n_process=2` gave about 1.5x on 4 vCPU.
4. **Select components per pass**: `select_pipes(disable=[...])` for a temporary pass; `exclude=` at load time when a component is never needed. The rule-based lemmatizer needs `tagger` + `attribute_ruler`.
5. **Sentences**: keep the parser's sentence boundaries as canonical offsets (the parser was correct where senter and punkt split after "e.g."/"6 mo.").
6. **Serialise** with `doc_to_json(doc, rec_id)`: character offsets for sentences and entities, `ent_id_`, provenance (`source: "ruler" | "ner"`), and optional token arrays.
7. **Stamp versions** (`spacy.__version__`, `nlp.meta["version"]`, `patterns_version`) into every output and `site/data/build_info.json`.

## EDUINTEL conventions
- Module `nlp/spacy_layer.py`: `load_pipeline()`, `process_corpus(records, nlp, batch_size=64, n_process=1)`, `doc_to_json(doc, rec_id)`, `extract_concepts(doc)`, `extract_claims(doc, dep_matcher)`, `aggregate_entities(docs_json)`, `render_displacy_samples(docs, n=30)`, `evaluate_ner(gold_path, nlp)`.
- Per-document JSON: `{"record_id", "model": "en_core_web_sm-3.8.0", "spacy": "3.8.18", "patterns_version", "sentences": [[start, end], ...] (ADR-0002), "ents": [{"start", "end", "text", "label", "id", "source"}], "concepts": [...], "claims": [...], "tokens": {"lemma", "pos", "dep", "head"}}` (`tokens` optional; ship content-word lemmas only if size matters).
- Noun-chunk concept key = lowercased modifier **text** + head **lemma** ("higher education", not "high education").

## Tested code (spaCy 3.8.18, en_core_web_sm 3.8.0)
```python
import json, spacy
nlp = spacy.load("en_core_web_sm")
print(nlp.pipe_names, nlp.disabled)   # [... 'lemmatizer', 'ner'] ['senter']
CUSTOM = {"AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME",
          "POPULATION", "POLICY_FRAMEWORK", "DATASET"}

def doc_to_json(doc, rec_id):
    return {
        "record_id": rec_id,
        "sentences": [[s.start_char, s.end_char] for s in doc.sents],
        "ents": [{"start": e.start_char, "end": e.end_char, "text": e.text, "label": e.label_,
                  "id": e.ent_id_ or None, "source": "ruler" if e.label_ in CUSTOM else "ner"}
                 for e in doc.ents],
        "tokens": {"lemma": [t.lemma_ for t in doc], "pos": [t.pos_ for t in doc],
                   "dep": [t.dep_ for t in doc], "head": [t.head.i for t in doc]},
    }

records = [{"id": "W1", "abstract": "Smith et al. (2023) used ChatGPT, e.g. for feedback (p < .05). "
                                    "Survey data from 1,203 teachers in higher education were analysed."},
           {"id": "W2", "abstract": "No significant differences were found."}]
out = [doc_to_json(doc, rec["id"]) for doc, rec in
       nlp.pipe(((r["abstract"], r) for r in records), as_tuples=True, batch_size=64)]
print(out[0]["sentences"], [(e["text"], e["label"]) for e in out[0]["ents"]])
# [[0, 62], [63, 129]]  [('Smith et al.', 'ORG'), ('2023', 'DATE'), ('1,203', 'CARDINAL')]

with nlp.select_pipes(disable=["parser", "lemmatizer"]):   # temporary NER-only pass
    print(nlp.pipe_names)

nlp_fast = spacy.load("en_core_web_sm", exclude=["parser"])  # senter instead of parser
nlp_fast.enable_pipe("senter")
print(nlp_fast.pipe_names)
print(json.dumps(out[1])[:80])
```

## Quality checklist
- [ ] Model and spaCy versions pinned and stamped into every JSON file.
- [ ] Ruler sits before `ner` (`nlp.pipe_names` asserted in a unit test).
- [ ] Offsets round-trip: `text[start:end] == ent["text"]` for every exported entity.
- [ ] Raw `doc.ents` never shown as "AI systems mentioned" without the ruler and provenance.
- [ ] Build timing logged; spaCy stage expected under about 1-2 minutes for 2,500 abstracts.
- [ ] Nothing in `site/` assumes spaCy at runtime; browser features use exported JSON or the JS pattern matcher.

## Common pitfalls (measured on synthetic sentences)
- **en_core_web_sm misses ChatGPT entirely and tags GPT-4 as PERSON**; also Gemini as PERSON, Duolingo as LOC, AI as ORG/GPE, K-12 as PRODUCT, "EU AI Act" missed, "Smith et al." as ORG.
- Published accuracy (ents_F 0.8433, LAS 0.8992) is OntoNotes news/web; it does not transfer to abstracts. PRODUCT F is 0.309 and LAW 0.417, the labels we would lean on most.
- Lemma damage: `data` -> `datum`, `higher education` -> `high education`, `randomized` -> `randomize`; sentence-initial `Survey` can be tagged VERB. Never lemmatise modifiers inside multiword terms.
- `meta-analysis` and `quasi-experimental` are 3 tokens; `GPT-4` and `K-12` stay 1 token.
- `senter` is disabled by default; enabling it is faster but split wrongly after "e.g." and "6 mo." on the test paragraph.
- Run-to-run throughput varied about plus/minus 15% (63-77 docs/s full pipeline, 4 vCPU).

## Who holds this skill
- Expert: Syntax (`spacy-expert`).
- Working: Pipeline (`pipeline-engineer`), Validation (`nlp-evaluator`).

## References
- `docs/spacy-research.md` §2.1–2.3, §2.6–2.7, §2.9, §2.11–2.12, §4.1–4.4; `docs/netlify-architecture.md` §2.4, §2.6; `docs/technical-recommendations.md` §4.2.
- `knowledge/spacy-expert/`, `knowledge/pipeline-engineer/` (when present).
- https://spacy.io/usage/processing-pipelines · https://spacy.io/api/language · https://spacy.io/usage/linguistic-features · https://spacy.io/models/en · model meta: https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json · Pyodide lock: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json (verified 2026-12-03 per `docs/spacy-research.md`).
