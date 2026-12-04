# Why co-occurrence is not causation (and not even a relationship claim)

**Owner:** Graph (`knowledge-graph-expert`) · **Boundary:** "Must not present co-occurrence as causation" · **Verified:** 2026-12-03

## The chain of inference that breaks

A co-occurrence edge `ChatGPT — critical thinking` with `n_docs = 23` means one thing only: **23 abstracts in this snapshot mention both strings (after entity normalization).** To get from there to "ChatGPT affects critical thinking", a reader would have to assume all of the following. **Each assumption fails for abstract-level text mining:**

1. **The mention is a claim.** It might not be. The methods doc points out that the same edge can come from "ChatGPT improved critical thinking", "ChatGPT may undermine critical thinking" and "we did not measure critical thinking". Background sentences, research questions, limitations and future work all create edges.
2. **The claim has a direction and a sign.** Co-occurrence has neither. Negated findings ("did not improve") count the same as positive ones.
3. **The study design supports causal inference.** Most AI-in-education studies are surveys, case studies, or quasi-experiments without randomization. A co-occurrence count pools all designs.
4. **The finding is reliable.** Small samples, publication bias and retractions are invisible to the count. EDUINTEL's own methodology research found a retracted AI-in-education meta-analysis that is still heavily cited (`docs/research-methodology.md`).
5. **The corpus is representative.** The snapshot is a query result (OpenAlex precision query + ERIC), limited to English abstracts. Counts reflect what gets written and indexed, not what is true.
6. **Extraction is correct.** NER and pattern errors add and remove edges (`knowledge/spacy-expert/model-limitations-domain-shift.md`).

## Statistical framing

Association measures such as PMI and NPMI quantify **dependence between mention indicators** in a document collection. Church & Hanks (1990) introduced PMI for *word association norms* in lexicography: the measure describes how language is used, and it is not a test of causal relations in the world. Even a strong, frequent association can be explained by:

* **a common cause:** a topic ("generative AI in higher education") makes both terms likely;
* **selection:** the search query requires AI terms, which inflates every AI–X pair;
* **time trends:** both terms rose after 2023, so they co-occur in recent abstracts without any link between them;
* **reporting conventions:** structured abstracts that list outcomes in a fixed vocabulary.

## Required wording and design (project rules)

| Context | Use | Never use |
|---|---|---|
| Edge caption | "mentioned together in N abstracts" | "linked to", "associated with improved", "impact of" |
| Table header | "Co-mentions" | "Relationships", "Effects" |
| Fixed caption | "Co-occurrence means mentioned together, not that one affects the other." | (no omission) |
| Strength | "NPMI (association of mentions)" | "strength of effect" |
| Gaps | "potential gaps requiring human verification" | "under-researched", "proven gap" |

Design consequences:

* Undirected edges with no arrowheads. No red/green "positive/negative" colouring of co-occurrence edges.
* Every edge links to its supporting abstracts, so users can read the actual sentences.
* No single evidence score is derived from co-occurrence, centrality or relation counts (project methodology stance).
* Phrased relations (dependency triples) are shown as quoted sentences with negation and hedge tags, never aggregated into "X improves Y (12 studies)".

## Checklist before publishing any graph output

- [ ] The caption is present in the JSON (`graph.caption`) and rendered next to the view
- [ ] `N`, `window`, `min_support`, `snapshot_date` are shown or one click away
- [ ] No causal verbs in labels, tooltips or the text summary (grep for: affect, impact, improve, cause, drive, lead to, effect)
- [ ] Edges are undirected and uncoloured by sign
- [ ] Each edge opens its supporting records
- [ ] The Evidence and Methodology agents have reviewed the wording

## How this applies to EDUINTEL

* This note is the Graph agent's boundary in written form. The text checks can be automated: `tests/unit/test_graph_schema.py` can assert that the caption exists, and a lint step can grep exported UI strings for the banned verbs.
* `nlp/advanced/graph.py` names the edge kind `cooccurs_with`, which keeps the semantics honest from the data layer up.
* The methodology page links here, and it repeats that EDUINTEL is a descriptive research map, not a systematic review or meta-analysis.

## Sources

* Church, K. W. & Hanks, P. (1990). Word Association Norms, Mutual Information, and Lexicography. *Computational Linguistics* 16(1):22–29. https://aclanthology.org/J90-1003/ (Verified: 2026-12-03, bibliographic record)
* Bouma, G. (2009). Normalized (Pointwise) Mutual Information in Collocation Extraction. GSCL 2009. https://svn.spraakdata.gu.se/repos/gerlof/pub/www/Docs/npmi-pfd.pdf (Verified: 2026-12-03)
* Project docs (internal, verified 2026-12-03 by their authors): `docs/advanced-nlp-methods.md` §2.8 (the three-sentence example and fixed caption), `docs/research-methodology.md` (retraction case, research-map stance), `docs/ethics-and-responsible-research.md`
* The confounding mechanisms listed (common cause, selection, time trends) are standard methodological reasoning, stated here without a specific external citation.
