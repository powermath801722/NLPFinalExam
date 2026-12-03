# Graph modelling basics: the property graph for EDUINTEL

**Owner:** Graph (`knowledge-graph-expert`) · **Skill:** `knowledge-graph-modeling` · **Verified:** 2026-12-03

## The property graph model

Neo4j's documentation describes the model that most graph tools share, including NetworkX's attribute dicts:

* **Nodes** are entities. They "can be tagged with labels representing their different roles in a domain" and "hold any number of key-value pairs as properties".
* **Relationships** are "named connections between two nodes". Each "must always have a start node, an end node, and exactly one type", "must have a direction", and "can have properties, like nodes".
* **Properties** are "key-value pairs that are used for storing data on nodes and relationships".

EDUINTEL does not use a graph database. The graph is computed in Python at build time and shipped as static JSON. The property-graph vocabulary is still the right way to design it: typed nodes, typed edges, and attributes on both.

## NetworkX equivalents (verified, networkx 3.7)

| Concept | NetworkX |
|---|---|
| Undirected simple graph (co-occurrence) | `nx.Graph()` |
| Directed graph (relation "A → verb → B") | `nx.DiGraph()` |
| Several typed edges between the same pair | `nx.MultiDiGraph()` ("A directed graph class that can store multiedges") |
| Node properties | `G.add_node("chatgpt", label="AI_SYSTEM", display="ChatGPT", doc_count=3)` |
| Edge type + properties | `G.add_edge("chatgpt", "writing", kind="cooccurs_with", weight=2, records=["W1","W2"])` |

```python
import networkx as nx
G = nx.Graph()
G.add_node("chatgpt", label="AI_SYSTEM", display="ChatGPT", doc_count=3)
G.add_node("writing", label="LEARNING_OUTCOME", display="writing", doc_count=2)
G.add_edge("chatgpt", "writing", kind="cooccurs_with", weight=2, records=["W1", "W2"])
G.edges(data=True)
# [('chatgpt','writing',{'kind':'cooccurs_with','weight':2,'records':['W1','W2']})]   (verified)
```

## EDUINTEL schema (recommended)

**Node types** (one per EntityRuler label): AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK, DATASET. Optionally add taxonomy dimensions as a separate node type.

| Node property | Meaning |
|---|---|
| `id` | canonical EntityRuler `ent_id_` (e.g. `gpt_4`). Never the surface text |
| `label` | entity type |
| `display` | human-readable name from the concepts side table |
| `doc_count` | number of records mentioning the entity (document frequency) |
| `years` | `{year: doc_count}` for timelines |

**Edge types.** Keep them separate, because they mean different things:

| `kind` | Direction | Source | Meaning |
|---|---|---|---|
| `cooccurs_with` | undirected | same abstract (or sentence) | mentioned together. **Not** a relationship claim |
| `phrased_as_affecting` | directed | DependencyMatcher SVO triple | an abstract **phrases** A as acting on B, with `negated`, `hedged`, `verb` |

| Edge property | Meaning |
|---|---|
| `n_docs` | support: number of records with the pair |
| `records` | sorted list of supporting record ids (**mandatory**) |
| `npmi` | association strength (see `cooccurrence-statistics-pmi-npmi.md`) |
| `window` | `"abstract"` or `"sentence"` |
| for relations: `verb`, `negated`, `hedged`, `confidence: "low"`, `sent_offsets` | provenance and polarity |

## Modelling rules

1. **One node per concept, not per surface form.** Merge with EntityRuler ids, so ChatGPT and "Chat GPT" become one node.
2. **Every edge is traceable.** Without `records`, an edge cannot be checked, and the quality standard for this agent forbids it.
3. **Do not mix edge semantics.** A co-occurrence edge and a phrased-relation edge between the same pair stay separate (MultiDiGraph, or two files). Do not add their weights together.
4. **Store counts and the universe size.** `N` (records in the corpus or slice) must sit in the graph metadata, or edge weights cannot be interpreted.
5. **Snapshot-stamp the graph.** Graph-level properties: `snapshot_date`, `pipeline_version`, `patterns_version`, `min_support`.
6. **Prefer simple structures.** For V1, EDUINTEL's methods doc recommends a co-occurrence **table**. A graph object is an implementation detail that also feeds that table.

## How this applies to EDUINTEL

* `nlp/advanced/graph.py` builds `nx.Graph` (co-occurrence) and, later, `nx.MultiDiGraph` (phrased relations) from the spaCy JSON. Node ids are EntityRuler ids. Output goes to `site/data/graph.json` (format in `json-graph-formats.md`).
* The quality standard "every edge lists supporting record ids" is enforced by a schema test that fails the build if any edge has an empty `records`.
* The boundary "must not present co-occurrence as causation" starts here, in the schema: the edge kind is named `cooccurs_with`, not `relates_to`/`affects`.

## Sources

* Neo4j Docs, "What is a graph database" (nodes, relationships, properties): https://neo4j.com/docs/getting-started/graph-database/ (Verified: 2026-12-03)
* NetworkX 3.7 documentation, graph types: https://networkx.org/documentation/stable/reference/classes/index.html (URL not fetched; class behaviour verified against the installed networkx 3.7 in `.venv` on 2026-12-03)
* Project docs: `docs/advanced-nlp-methods.md` §2.8 (co-occurrence table as V1), `docs/expert-roster.md` §15
