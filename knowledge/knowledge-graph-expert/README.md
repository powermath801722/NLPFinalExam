# Knowledge base: Graph, Knowledge Graph Expert (`knowledge-graph-expert`)

Reference notes for EDUINTEL's entity co-occurrence and relation layer (`nlp/advanced/graph.py` → `site/data/graph.json`). Sources were checked on **2026-12-03**. NetworkX behaviour was checked against networkx 3.7 installed in `/home/user/NLPFinalExam/.venv` for this purpose. Each note ends with a "How this applies to EDUINTEL" section.

| Note | One-line summary |
|---|---|
| [property-graph-modelling.md](property-graph-modelling.md) | Nodes, typed edges and properties (Neo4j definition), NetworkX equivalents, and the EDUINTEL node and edge schema with mandatory `records` |
| [cooccurrence-statistics-pmi-npmi.md](cooccurrence-statistics-pmi-npmi.md) | Document-level co-occurrence, PMI (Church & Hanks 1990), NPMI (Bouma 2009), minimum support, and a tested reference implementation |
| [centrality-and-its-limits.md](centrality-and-its-limits.md) | `degree_centrality` and `betweenness_centrality` (weights = distances!), what centrality can and cannot mean in a co-mention graph |
| [json-graph-formats.md](json-graph-formats.md) | `json_graph.node_link_data` (3.7 defaults to `"edges"`, not `"links"`), deterministic output, and the proposed `graph.json` contract |
| [network-visualization-practice.md](network-visualization-practice.md) | Force-directed layouts (Fruchterman–Reingold, ForceAtlas2), the authors' own warnings, misreadings and mitigations |
| [relation-extraction-from-dependency-parses.md](relation-extraction-from-dependency-parses.md) | DependencyMatcher SVO edges, negation, hedge and attribution handling, measured failures, and why typed edges stay low-confidence |
| [cooccurrence-is-not-causation.md](cooccurrence-is-not-causation.md) | The broken inference chain from co-mention to causation, required wording, and a pre-publication checklist |

**Standing constraints:** V1 shows a co-occurrence **table**. Graph visualisation and typed relations are future work (`docs/advanced-nlp-methods.md`). Every edge lists supporting record ids. Co-occurrence is never presented as causation, and the fixed caption is "Co-occurrence means mentioned together, not that one affects the other."
