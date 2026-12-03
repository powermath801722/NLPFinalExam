# Knowledge base: Syntax, spaCy Expert (`spacy-expert`)

Reference notes for EDUINTEL's spaCy build layer (spaCy 3.8.18, en_core_web_sm 3.8.0, run only at Netlify build time). Every note was checked against spacy.io and/or by running code in `/home/user/NLPFinalExam/.venv` on **2026-12-03**. Each note ends with a "How this applies to EDUINTEL" section. Read the relevant note before making a spaCy recommendation, and cite it.

| Note | One-line summary |
|---|---|
| [pipelines-and-processing.md](pipelines-and-processing.md) | `Language`, `nlp.pipe` (`batch_size`, `n_process`, `as_tuples`), disable vs exclude, `select_pipes`, and which components depend on which |
| [models-en-core-web-sm.md](models-en-core-web-sm.md) | en_core_web_sm 3.8.0 components, labels and OntoNotes accuracy from meta.json, plus the sm/md/lg/trf trade-off table |
| [named-entities-ontonotes.md](named-entities-ontonotes.md) | `Doc.ents`/`Span.label_`, the 18 OntoNotes labels with `spacy.explain` glosses and per-label F, and why they miss EDUINTEL concepts |
| [entity-ruler.md](entity-ruler.md) | EntityRuler before `ner`, LOWER phrase vs token patterns, `overwrite_ents`, canonical `id`s, JSONL `to_disk`/`from_disk`, the W012 gotcha |
| [rule-based-matchers.md](rule-based-matchers.md) | Matcher, PhraseMatcher and DependencyMatcher: when to use which, operators, verified examples |
| [pos-lemmas-noun-chunks.md](pos-lemmas-noun-chunks.md) | `pos_`/`tag_`/`lemma_`, rule vs lookup lemmatizer, `Doc.noun_chunks` and a concept-key filter |
| [dependency-parsing.md](dependency-parsing.md) | `dep_`, `head`, `children`, `subtree`, the 45-label ClearNLP scheme, and the limits of claim phrasing |
| [custom-components-and-extensions.md](custom-components-and-extensions.md) | `@Language.component`/`@Language.factory`, `set_extension` (attribute/property/method), and when to use plain functions instead |
| [displacy.md](displacy.md) | `displacy.render` (dep/ent, `page`, `jupyter=False`, options), output structure, non-deterministic ids, build-time recipe |
| [model-limitations-domain-shift.md](model-limitations-domain-shift.md) | OntoNotes vs academic abstracts: the measured failure catalogue, mitigations and evaluation obligations |

**Related project docs:** `docs/spacy-research.md` (primary research), `docs/technical-recommendations.md` (fixed architecture), `docs/evaluation-and-benchmarks.md`.

**Standing constraints:** spaCy does not run in Pyodide. EntityRuler patterns are exported to `site/data/entity_patterns.json` for a JS matcher, which the UI labels "spaCy patterns applied in-browser by a JS matcher — not the spaCy model". Relations are low-confidence surface phrasing, never causal evidence.
