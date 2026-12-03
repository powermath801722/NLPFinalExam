# JSON graph formats: NetworkX node-link data and EDUINTEL's `graph.json`

**Owner:** Graph (`knowledge-graph-expert`) · **Skill:** `static-json-data-contracts` (working) · **Verified:** 2026-12-03 (NetworkX 3.7)

## `json_graph.node_link_data`

The NetworkX docs describe node-link format as "suitable for JSON serialization and use in JavaScript documents". Signatures in networkx 3.7 (verified):

```python
from networkx.readwrite import json_graph
json_graph.node_link_data(G, *, source="source", target="target", name="id",
                          key="key", edges="edges", nodes="nodes")
json_graph.node_link_graph(data, directed=False, multigraph=True, *, source="source",
                           target="target", name="id", key="key", edges="edges", nodes="nodes")
```

* In 3.7 the default top-level edge key is **`"edges"`**. Older NetworkX releases and many D3 examples use `"links"`. If a consumer expects `links`, pass `edges="links"` explicitly. The docstring example shows `node_link_data(H, edges="links", source="from", target="to", nodes="vertices")`.
* The docstring says graph, node and edge attributes are all stored. It raises `NetworkXError` if the `source`, `target` or `key` names are not unique.
* Round-trip: `node_link_graph(...)` takes `directed=False, multigraph=True` as defaults, but the stored `"directed"`/`"multigraph"` flags in the data are what count. Pass the same `edges=` name you used on the way out.

Verified output for a 3-node co-occurrence graph:

```json
{"directed": false, "multigraph": false, "graph": {},
 "nodes": [{"label": "AI_SYSTEM", "display": "ChatGPT", "doc_count": 3, "id": "chatgpt"}, ...],
 "edges": [{"weight": 2, "records": ["W1", "W2"], "kind": "cooccurs_with",
            "source": "chatgpt", "target": "writing"}, ...]}
```

## Making it deterministic and small

`node_link_data` keeps insertion order. Builds must be byte-reproducible, so:

* add nodes and edges in sorted order (sort nodes by id, and edges by `(-n_docs, source, target)`);
* `json.dump(data, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`;
* round floats (`round(npmi, 3)`);
* keep `records` sorted. Cap very long lists only if the UI loads the full list lazily from per-record files. Never silently truncate support.

## EDUINTEL contract: `site/data/graph.json` (proposed v1)

```json
{
  "schema_version": "1.0",
  "directed": false, "multigraph": false,
  "graph": {
    "snapshot_date": "YYYY-MM-DD", "pipeline_version": "…", "patterns_version": "…",
    "window": "abstract", "N": 2500, "min_support": 3,
    "caption": "Co-occurrence means mentioned together, not that one affects the other."
  },
  "nodes": [{"id": "chatgpt", "label": "AI_SYSTEM", "display": "ChatGPT", "doc_count": 412}],
  "edges": [{"source": "chatgpt", "target": "writing", "kind": "cooccurs_with",
             "n_docs": 37, "npmi": 0.21, "records": ["W…", "W…"]}]
}
```

Rules:

* `nodes[].id` equals the EntityRuler `id`, and those ids are the join key with `entity_patterns.json` and the per-record entity lists.
* `edges[].records` is **required and non-empty**, and every record id must exist in the records index. A schema test enforces both.
* No layout coordinates in V1. If a network view is added later, store precomputed `x`/`y` only together with the layout algorithm, seed and parameters (see `network-visualization-practice.md`).
* Size budget: the methods doc targets under about 5 MB of JSON for the whole site. Record-id lists dominate the size. Estimate it as `sum(len(records)) × ~12 bytes`.

## Alternatives considered

| Format | Why not (for V1) |
|---|---|
| `json_graph.adjacency_data` | Nested adjacency is awkward for table views and JS iteration |
| GraphML / GEXF (`nx.write_graphml`, `nx.write_gexf`) | XML; useful for exporting to Gephi as an optional download, not for the site |
| Cytoscape JSON (`json_graph.cytoscape_data`) | Only worth it if a Cytoscape.js front end is adopted, which conflicts with the vanilla-JS, no-dependency rule |

## How this applies to EDUINTEL

* `pipeline/export` writes `site/data/graph.json` with `edges="edges"` (or `edges="links"`, chosen once and documented in the schema). The front-end table reads `edges` directly. No JS graph library is needed for V1.
* `tests/unit/test_graph_schema.py` checks: unique node ids, every edge endpoint exists, `n_docs == len(records)`, `n_docs >= min_support`, all records exist, the caption is present, and the JSON is byte-identical across two builds.

## Sources

* NetworkX 3.7 docs: `node_link_data`: https://networkx.org/documentation/stable/reference/readwrite/generated/networkx.readwrite.json_graph.node_link_data.html (Verified: 2026-12-03, page title "node_link_data — NetworkX 3.7 documentation"; parameters confirmed from the installed docstring)
* NetworkX 3.7 `node_link_graph` signature and output: run in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
* Project docs: `docs/advanced-nlp-methods.md` §4 (size budget, evidence-linked outputs), `docs/technical-recommendations.md`
