# Knowledge graph: entity co-occurrence model

**Question.** Which canonical entities (AI systems, outcomes, populations, methods) are mentioned together in the same abstract, and which records show it, without implying influence?

Sources: ADR-0005 (network view scope), `schemas/graph.schema.json`, `knowledge/knowledge-graph-expert/cooccurrence-statistics-pmi-npmi.md` (NPMI, Bouma 2009), `knowledge/knowledge-graph-expert/cooccurrence-is-not-causation.md`.

## 1. Model [MEASURED values: snapshot 2026-12-04, 3,802 records]

* **Producer:** spaCy EntityRuler ids (`nlp/spacy_layer.py`), aggregated by `nlp/advanced/graph.py::build_graph`. Output is the `data` payload of `site/data/graph.json`.
* **Nodes:** canonical ruler ids with a label from the 7 custom labels. Fields: `id`, `label`, `display` (from `nlp/patterns/entity_kinds.json`), `n_records` (abstracts mentioning it). PERSON, NER-only ORG and all `source: "ner"` entities are excluded; the schema has no ORG label, so institutions are not nodes.
* **Generic ids** (`generic: true` in `entity_kinds.json`, e.g. `ai_in_education`, `ai_chatbot`): **excluded from nodes and edges**. They match almost every abstract of a corpus selected by an "AI in education" query, so their edges carry no information. The schema has no flag field, so exclusion was chosen over flagging.
* **Nodes without edges** are dropped (size budget, readability).
* **Edges:** an unordered pair, counted once per abstract, kept when `n_records >= 5` (`min_support`, ADR-0005; the builder refuses lower values). `source < target`. Fields: `type: "co_occurs_in_abstract"`, `weight` (= `n_records`), `npmi`, `records` (all supporting record ids, sorted, uncapped as the schema requires).
* **NPMI** = ln(p(a,b) / (p(a) p(b))) / -ln(p(a,b)), probabilities over `n_docs` abstracts; 1.0 if the pair is in every abstract; rounded to 3 decimals. It is a secondary association score and a rank aid, not a significance test.
* **Ego networks:** the 15 non-generic nodes with most records (`rank_basis: "n_records"`, ties by id). Each lists the centre plus up to 20 neighbours with the highest edge weight (ties by id) and the centre-neighbour edges as `[source, target]` keys into `edges`. The 20-neighbour cap is a drawing-legibility choice, not in ADR-0005.
* **Caption** (fixed, schema const): "co-occurrence in abstracts, not causation". `causal: false`.
* **Typed claim edges:** not produced. The schema allows only `co_occurs_in_abstract`; claim triples remain in the per-record `claims`.
* Deterministic: sorted ids, sorted record ids, rounded floats, no randomness.

## 2. Measurements

> **Note (Meta audit MA-011, 2026-12-04):** the table below is Graph's development run on all 3,802 snapshot records, before build-time screening. The published `site/data/graph.json` covers only the records in the map (`n_docs`), so its node, edge and size figures differ. Read the current values from `graph.json` and `build_info.json`, not from this table.

Run: `load_snapshot_records("data/raw/snapshot-2026-12-04.json")`, `process_records`, `build_graph` (CPython 3.13 venv).

| Quantity | Value |
|---|---|
| Records / `n_docs` | 3,802 / 3,802 |
| Nodes / edges / ego networks | 106 / 1,149 / 15 |
| JSON payload size (compact, sorted keys) | 502,273 B (budget 1,000,000 B; envelope adds a few hundred bytes) |
| spaCy time / `build_graph` time | 78.5 s / 0.055 s |
| Nodes by label | RESEARCH_METHOD 31, LEARNING_OUTCOME 24, AI_SYSTEM 19, POPULATION 16, EDU_TECH 8, DATASET 7, POLICY_FRAMEWORK 1 |

Largest edges by records: higher_education-survey 288, chatgpt-survey 255, chatgpt-higher_education 228.

## 3. What an edge means and does not mean

* Means: both entities were matched in N abstracts of this corpus; follow `records` to read them.
* Does not mean: that one affects, predicts or is associated with the other in the findings, nor direction, effect or quality. "ChatGPT improved X", "ChatGPT may harm X" and "X was not measured" all create the same edge. A pair may co-occur because one sentence names a population and another a method.
* A missing edge is not a research gap: it may reflect retrieval, abstract availability, pattern misses, or the support floor of 5.
* High-frequency nodes (`survey`, `engagement`) can hide lexical ambiguity of the ruler patterns; the counts are of pattern matches, not verified concepts.

## 4. Limitations

* Entity extraction is rule-based and has not been scored per entity here; edge counts inherit its errors. Use `evaluation.json` for any quoted accuracy.
* Abstract-level units are coarse; a sentence-level variant is not implemented.
* NPMI is sensitive to the corpus selection (all records match the AI-in-education query), so values are small and relative.
* Ego networks show at most 20 neighbours; the full list is in `edges`.
* Corpus is a snapshot (2026-12-04); 2026 is incomplete.
