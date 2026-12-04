# Network visualization practice: force-directed layouts and how they are misread

**Owner:** Graph (`knowledge-graph-expert`), with Visual (`visualization-expert`) · **Verified:** 2026-12-03

## How force-directed layouts work

Fruchterman & Reingold (1991) is the classic algorithm, and NetworkX's `spring_layout` implements it. The ForceAtlas2 paper gives a plain description of the family: nodes "repulse each other like charged particles, while edges attract their nodes, like springs", until the system "converges to a balanced state".

NetworkX 3.7 signature (verified):

```python
nx.spring_layout(G, k=None, pos=None, fixed=None, iterations=50, threshold=0.0001,
                 weight="weight", scale=1, center=None, dim=2, seed=None,
                 store_pos_as=None, *, method="auto", gravity=1.0)
```

Here `weight` is an **attraction** strength. The docstring says "Larger means a stronger attractive force", and describes the function as positioning nodes "using Fruchterman-Reingold force-directed algorithm". That is the opposite convention from betweenness, where weight means distance. `seed` fixes the random initial positions.

## What the authors of ForceAtlas2 say you cannot read from the picture

Jacomy et al. (2014) list the drawbacks directly. The result "varies depending on the initial state". The process "can get stuck in a local minimum". It "is not deterministic", and "the coordinates of each point do not reflect any specific variable". The result "cannot be read as a Cartesian projection", and "the position of a node cannot be interpreted on its own, it has to be compared to the others". They also state the benefit: the technique turns "structural proximities into visual proximities".

Common misreadings, and what to do about each:

| Misreading | Reality | Mitigation |
|---|---|---|
| "Central on screen = important" | Position comes from the force equilibrium and gravity, not from any importance measure | Encode importance explicitly (or not at all), with a legend |
| "Close together = strongly related" | Proximity reflects the overall structure. Two nodes can be close because of shared neighbours, with no edge between them | Show edges and support counts on hover. Offer a table view |
| "Far apart = unrelated" | Distance is not a metric. Repulsion and canvas bounds distort it | Caption: "positions are not measurements" |
| "This cluster is a research field" | Cluster visibility depends on the energy model. The paper notes that the LinLog mode shows clusters better than Fruchterman–Reingold | Report community detection separately, if at all, with its parameters |
| "The picture is the data" | A different seed gives a different picture (non-deterministic) | Fix the seed, or precompute positions at build time and store the seed |
| Edge thickness read as effect size | Thickness encodes `n_docs` (mentions), not impact | Legend: "line width = number of abstracts mentioning both" |
| Hairball → "everything is connected" | Low thresholds create dense graphs | Raise `min_support`, filter by type, or use small multiples |

## Design practice for a research-map network view

1. **Prefer a table first.** EDUINTEL's methods doc defers graph visualisation to a later phase, because "attractive but easily over-read visuals (2-D maps, force graphs)" carry high misreading risk. The V1 deliverable is a sortable co-occurrence table.
2. If a network view is built later:
   * Precompute layout positions in Python at build time with a fixed `seed`, then ship `x`/`y`. The browser stays dependency-free and every visitor sees the same picture.
   * Limit the view to top-N nodes and edges above `min_support`, and state both numbers.
   * Colour nodes by **entity type** with a colour-blind-safe categorical palette, plus a shape or text label. Colour alone is not enough (WCAG 1.4.1).
   * Size nodes by `doc_count` using **area**, not radius, and add a legend. People judge area less accurately than position, so print the counts as well.
   * Give every visual an equivalent accessible table (WCAG 1.1.1). A network SVG with `role="img"` needs a text summary, and the table is the long description.
   * Keep the fixed caption: "Co-occurrence means mentioned together, not that one affects the other. Positions are produced by a layout algorithm and are not measurements."
3. Use **ego networks** (one entity and its neighbours) instead of the whole graph. They answer the real user question, "what is discussed with chatbots?", and avoid the hairball.
4. **Never imply direction.** Draw co-occurrence edges without arrowheads. Show phrased relations only as quoted sentences with negation and hedge tags, not as arrows.

## How this applies to EDUINTEL

* V1: no force-directed graph. Ship the co-occurrence table and per-entity "co-mentioned with" lists. Each pair links to the supporting abstracts.
* Future: `nlp/advanced/graph.py` computes `spring_layout(G_sub, seed=42, weight="n_docs")` for small ego networks and exports positions together with `layout: {algorithm, seed, iterations}`. `site/js/charts.js` only draws them.
* The Visual agent reviews any network view against `knowledge/visualization-expert/misleading-chart-pitfalls.md` before release.

## Sources

* Fruchterman, T. M. J. & Reingold, E. M. (1991). Graph drawing by force-directed placement. *Software: Practice and Experience* 21(11):1129–1164. https://doi.org/10.1002/spe.4380211102 (Verified: 2026-12-03 via Crossref metadata; full text not read)
* Jacomy, M., Venturini, T., Heymann, S. & Bastian, M. (2014). ForceAtlas2, a Continuous Graph Layout Algorithm for Handy Network Visualization Designed for the Gephi Software. *PLoS ONE* 9(6):e98679. https://doi.org/10.1371/journal.pone.0098679 (Verified: 2026-12-03; quoted passages read on journals.plos.org)
* NetworkX 3.7 `spring_layout` signature, from the installed package in `.venv` (Verified: 2026-12-03); docs page: https://networkx.org/documentation/stable/reference/generated/networkx.drawing.layout.spring_layout.html (URL not fetched)
* WCAG 2.2 Understanding 1.1.1 and 1.4.1: https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html, https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html (Verified: 2026-12-03)
* Project docs: `docs/advanced-nlp-methods.md` §2.8, §4 ("Why this set is defensible")
