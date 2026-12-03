# Network centrality and the limits of its interpretation

**Owner:** Graph (`knowledge-graph-expert`) · **Verified:** 2026-12-03 (NetworkX 3.7 docs and docstrings; runs in `.venv`)

## Degree centrality

From the NetworkX docstring: "The degree centrality for a node v is the fraction of nodes it is connected to." For directed graphs it is the average of in- and out-edges per node, so "values are in [0, 2]". The docstring suggests `in_degree_centrality` / `out_degree_centrality` for those cases.

```python
nx.degree_centrality(G)          # signature: (G, *, backend=None, **backend_kwargs)
# toy graph: chatgpt–writing, chatgpt–k12  ->  {'chatgpt': 1.0, 'writing': 0.5, 'k12': 0.5}   (verified)
```

Formally this is degree / (n − 1). It **ignores edge weights**. A node linked once to everything outranks a node linked strongly to a few. For weighted strength, use `G.degree(weight="n_docs")` and label it "weighted degree", not "centrality".

## Betweenness centrality

Signature (verified): `nx.betweenness_centrality(G, k=None, normalized=True, weight=None, endpoints=False, seed=None, ...)`.

From the docstring: betweenness of `v` is "the sum of the fraction of all-pairs shortest paths that pass through v". `normalized=True` rescales by the number of possible (s, t) pairs. `k` samples `k` source nodes to approximate (with `seed` for reproducibility).

**Critical trap: weights are distances.** The docstring says: "Weights are used to calculate weighted shortest paths, so they are interpreted as distances." If you pass `weight="n_docs"` (or NPMI), **strong** co-occurrences become **long** paths, which inverts the meaning. If weighting is needed, derive a distance attribute first, e.g. `dist = 1 / n_docs`. Otherwise use `weight=None`.

```python
for u, v, d in G.edges(data=True):
    d["dist"] = 1.0 / d["n_docs"]
bc = nx.betweenness_centrality(G, weight="dist", normalized=True, seed=42)
```

## What centrality means in a co-occurrence graph, and what it does not

| Statement | Defensible? |
|---|---|
| "ChatGPT co-occurs with the most distinct entity types in this corpus." | Yes (degree), with N and the threshold stated |
| "Self-efficacy often sits on shortest paths between otherwise separate entity clusters." | Weakly (betweenness), and only for this corpus and threshold |
| "ChatGPT is the most important technology in AI-in-education research." | **No.** Importance is not measured |
| "Self-efficacy mediates the effect of AI on outcomes." | **No.** Betweenness is a path statistic, not mediation |
| "Entity X is central, so it is well established." | **No.** Mention breadth is not evidence quality |

Why the scores are fragile:

1. **The threshold shapes the graph.** Changing `min_support` from 3 to 5 deletes edges and can reorder the centrality ranking completely. Report the threshold, or show a sensitivity check (the rank at two thresholds).
2. **Corpus selection.** The search query is about AI, so AI-generic nodes connect to everything. High degree for "AI" or "students" is an artefact of the query and of entity granularity.
3. **Extraction noise.** A missed or false entity adds or removes edges. Betweenness reacts strongly to single bridging edges, and degree less so.
4. **Granularity choices.** Merging "LLM" into "ChatGPT", or splitting "writing" from "writing quality", changes both scores.
5. **Sampling.** With `k`, betweenness is approximate. Fix `seed` or use exact computation (the graph is small).
6. **Small graphs.** With tens of nodes, normalized values carry large relative differences on tiny absolute differences.

## Reporting rules

* Show raw counts (`degree`, `n_docs`) first. Show centrality, if at all, as a secondary rank with its definition one click away.
* Never show centrality as node **size** without a legend and a caption saying what it measures.
* Recompute per slice (year, population). Do not compare scores across graphs of different sizes.
* Default V1 position: **no centrality in the UI**. Use it for the developer-facing QA report (to spot hub artefacts such as "AI" or "students").

## How this applies to EDUINTEL

* `nlp/advanced/graph.py` may compute `degree` and `betweenness_centrality(weight="dist", seed=…)` for QA. The output goes to `reports/`, not to the public UI, unless the visualization and methodology agents sign off with a caption.
* Tests: assert that the betweenness call passes either `weight=None` or a distance attribute, never `n_docs` or `npmi`.
* Captions must avoid "key", "influential", "driver" and "mediator". Use "most co-mentioned" and "often bridges".

## Sources

* NetworkX 3.7: `degree_centrality`: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.degree_centrality.html (URL not fetched; docstring read from installed networkx 3.7 on 2026-12-03)
* NetworkX 3.7: `betweenness_centrality`: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.betweenness_centrality.html (URL not fetched; docstring read from installed networkx 3.7, including the "interpreted as distances" note, on 2026-12-03)
* The toy example was run in `/home/user/NLPFinalExam/.venv`, with networkx 3.7 installed for this check (Verified: 2026-12-03)
