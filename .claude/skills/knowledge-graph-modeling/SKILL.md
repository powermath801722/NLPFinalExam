---
name: knowledge-graph-modeling
description: Model EDUINTEL entities and relations as a graph - nodes keyed by canonical EntityRuler ids, abstract-level co-occurrence edges with minimum-support thresholds and NPMI weights, optional typed edges from extracted claim phrasing, supporting record ids on every edge, and the fixed caption that co-occurrence is not causation. Use when writing nlp/advanced/graph.py or site/data/graph.json, building the entity co-occurrence explorer, choosing thresholds or weights, or reviewing any graph, edge label or caption that could suggest one entity affects another.
---

# Knowledge Graph Modeling

## Purpose
Help readers navigate which concepts are **discussed together** in the corpus (AI systems, outcomes, populations, methods, policies) and jump to the source records, without implying influence. V1 (ADR-0005) is a co-occurrence table plus small precomputed ego-network SVGs for the 15 most frequent entities; a full interactive force-directed graph and typed relations are Future.

## When to use / when not to
- Use: aggregating ruler entities across records, edge thresholds and weights, graph JSON contracts, captions and tooltips.
- Do not use for: evidence claims, effect directions, gap verdicts (gaps are "potential gaps requiring human verification", see `research-gap-analysis`), or citation networks (Future).

## Procedure
1. **Nodes** = canonical `ent_id_` values from the EntityRuler (never raw text, never statistical NER labels like PERSON for GPT-4). Carry `label` (one of the 7 custom labels) and `doc_count`.
2. **Unit** = abstract (each pair counted once per record); a sentence-level variant may be added, labelled as such.
3. **Edges**: keep a pair only if it co-occurs in at least `min_support` records (default 5 per ADR-0005; report the value). Weight = number of records; add NPMI as a secondary association column.
4. **Evidence links**: every edge lists its supporting record ids (capped, with `n_records` total) so the UI can open the source sentences.
5. **Typed edges (Future / optional)**: from `extract_claims` only, as `type: "claim_phrasing"` with `negated`, `hedged`, `attributed`, `causal: false`, `confidence: "low"`, and the quoted sentence; never merged into co-occurrence weights.
6. **Caption** every view with: *"Co-occurrence means mentioned together in the same abstract, not that one affects the other."*
7. **Size budget**: drop nodes without edges, round weights, cap records per edge; measure the JSON size.

## EDUINTEL conventions
- Module `nlp/advanced/graph.py` -> `site/data/graph.json`; input from `aggregate_entities` in `nlp/spacy_layer.py`.
- Shape (the `data` payload of `site/data/graph.json`; ADR-0001 envelope added by `pipeline/export`): `{"meta": {"unit": "abstract", "n_docs", "min_support", "weight": "number of abstracts mentioning both", "caption", "causal": false}, "nodes": [{"id", "label", "doc_count"}], "edges": [{"source", "target", "type": "co_occurs_in_abstract", "weight", "npmi", "records": [...], "n_records"}]}`.
- Edge type vocabulary: `co_occurs_in_abstract`, `co_occurs_in_sentence`, `claim_phrasing` (Future). No verbs like "improves" or "causes" as edge types.

## Tested code
```python
import json, math
from collections import defaultdict
from itertools import combinations

CAPTION = "Co-occurrence means mentioned together in the same abstract, not that one affects the other."

def cooccurrence_graph(docs, min_support=5, max_records_per_edge=50):
    """docs: [{"id": rec_id, "ents": [{"id": canonical_id, "label": LABEL}, ...]}]"""
    n_docs = len(docs)
    node_docs, node_label, pair_docs = defaultdict(set), {}, defaultdict(set)
    for d in docs:
        ids = sorted({e["id"] for e in d["ents"] if e.get("id")})
        for e in d["ents"]:
            if e.get("id"):
                node_label[e["id"]] = e["label"]
        for i in ids:
            node_docs[i].add(d["id"])
        for a, b in combinations(ids, 2):
            pair_docs[(a, b)].add(d["id"])
    edges = []
    for (a, b), recs in sorted(pair_docs.items()):
        k = len(recs)
        if k < min_support:
            continue
        p_ab, p_a, p_b = k / n_docs, len(node_docs[a]) / n_docs, len(node_docs[b]) / n_docs
        npmi = math.log(p_ab / (p_a * p_b)) / -math.log(p_ab) if p_ab < 1 else 1.0
        edges.append({"source": a, "target": b, "type": "co_occurs_in_abstract", "weight": k,
                      "npmi": round(npmi, 3), "records": sorted(recs)[:max_records_per_edge],
                      "n_records": k})
    used = {x for e in edges for x in (e["source"], e["target"])}
    return {"meta": {"unit": "abstract", "n_docs": n_docs, "min_support": min_support,
                     "weight": "number of abstracts mentioning both", "caption": CAPTION,
                     "causal": False},
            "nodes": [{"id": i, "label": node_label[i], "doc_count": len(node_docs[i])}
                      for i in sorted(used)],
            "edges": edges}

ents = [[("chatgpt", "AI_SYSTEM"), ("critical_thinking", "LEARNING_OUTCOME")],
        [("chatgpt", "AI_SYSTEM"), ("critical_thinking", "LEARNING_OUTCOME"), ("k12", "POPULATION")],
        [("chatgpt", "AI_SYSTEM"), ("critical_thinking", "LEARNING_OUTCOME")],
        [("chatgpt", "AI_SYSTEM"), ("k12", "POPULATION")],
        [("khanmigo", "AI_SYSTEM")]]
docs = [{"id": f"W{i}", "ents": [{"id": a, "label": b} for a, b in e]} for i, e in enumerate(ents)]
g = cooccurrence_graph(docs, min_support=3)  # toy corpus; EDUINTEL default is 5
print(json.dumps(g["edges"]))   # one edge chatgpt-critical_thinking, weight 3, npmi 0.437, records W0-W2
```
The chatgpt-k12 pair (2 records) and the isolated khanmigo node are dropped with `min_support=3` (the example uses 3 so the toy corpus has edges; EDUINTEL uses 5).

## Quality checklist
- [ ] Every edge has supporting record ids and `n_records`; every node has a canonical id from the ruler.
- [ ] The caption appears on every graph/table view and in `meta`; `causal: false` in meta.
- [ ] Threshold and weight definitions shown in the UI; threshold chosen on the dev split.
- [ ] No edge type, colour or arrow implies direction or effect for co-occurrence.
- [ ] Typed claim edges (if any) keep negation/hedge/attribution flags and the source sentence.
- [ ] JSON size measured; deterministic ordering (sorted ids) so rebuilds are identical.

## Common pitfalls
- **Co-occurrence is not causation**: "ChatGPT - critical thinking" arises equally from "ChatGPT improved critical thinking", "ChatGPT may undermine critical thinking" and "we did not measure critical thinking".
- Low thresholds produce hairballs of one-off pairs; as with raw PMI, rare pairs get extreme association scores, so use a support floor before NPMI.
- Using raw `doc.ents` text as node keys splits one concept into many ("GPT-4", "gpt4") and imports sm errors (GPT-4 as PERSON).
- Frequent hub nodes (the query concept itself) connect to everything; consider showing them separately.
- A missing edge is not evidence of a gap: it may be retrieval coverage, English-only filtering, or a pattern miss.
- Force-directed layouts make distance look meaningful; V1 uses the table plus fixed-layout ego-network SVGs (ADR-0005), not a force-directed graph.

## Who holds this skill
- Expert: Graph (`knowledge-graph-expert`).
- Working: Visual (`visualization-expert`), Syntax (`spacy-expert`).

## References
- `docs/advanced-nlp-methods.md` §2.8, §2.9, §2.12, §3; `docs/spacy-research.md` §2.5, §4.3–4.4; `docs/research-methodology.md` (co-occurrence and causal language).
- `knowledge/knowledge-graph-expert/` (when present).
- spaCy EntityRuler ids: https://spacy.io/api/entityruler · networkx (Future option, BSD-3-Clause): https://pypi.org/project/networkx/ (verified 2026-12-03 per `docs/advanced-nlp-methods.md`).
