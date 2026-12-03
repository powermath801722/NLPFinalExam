# Co-occurrence statistics: document-level counts, PMI, NPMI and minimum support

**Owner:** Graph (`knowledge-graph-expert`) · **Skill:** `statistical-text-analysis` (working) · **Verified:** 2026-12-03

## Document-level co-occurrence

Unit of observation: one **record** (an abstract). Each record contributes the **set** of canonical entity ids it mentions. Repeated mentions inside one abstract count once.

* `N` = number of records in the corpus (or in the slice being analysed, e.g. one year)
* `df(a)` = records mentioning `a`
* `n(a,b)` = records mentioning both `a` and `b`

Maximum-likelihood probabilities are `p(a) = df(a)/N` and `p(a,b) = n(a,b)/N`.

Sentence-level co-occurrence (both entities in the same sentence) is a tighter window, closer to "discussed together". It is also sparser. Report which window was used.

## PMI

Church & Hanks (1990) brought pointwise mutual information into lexicography (as Bouma 2009 notes):

```
PMI(a,b) = log( p(a,b) / (p(a) p(b)) )
```

* 0 means the pair co-occurs exactly as often as independence predicts. Positive values mean more often; negative values mean less often.
* **Low-frequency bias.** Bouma (2009) states the common observation that "low frequency events receive relatively high scores". When two items only ever occur together, PMI = −log p(a,b), so **the rarer the pair, the higher the score**. PMI also has no fixed upper bound, so a value does not tell you how close a pair is to perfect association.

## NPMI (Bouma 2009)

Bouma normalizes PMI by −log p(a,b):

```
NPMI(a,b) = PMI(a,b) / −log p(a,b)
```

This gives a fixed scale: +1 when the two always co-occur (Bouma's stated aim is a maximum of 1 for perfect positive association), 0 at independence, and −1 in the limit for pairs that never co-occur. The −1 lower bound is the standard reading of Bouma §3.1, but the page that states it was beyond the pages read in this pass. Bouma introduced the normalization to make the measure "more easily interpretable and at the same time less sensitive to occurrence frequency". NPMI **reduces** the low-frequency bias but does not remove it. A **minimum support** threshold is still needed.

## Minimum support and other guards

* Drop pairs with `n(a,b) < min_support` before ranking. Choose the threshold from the corpus size and state it in the output. Starting points: 3–5 records for 2,500 abstracts, and higher for small slices.
* Also require `df(a)` and `df(b)` to be at least the threshold, so single-mention entities cannot dominate.
* Edge case: if `p(a,b) == 1` (every record mentions both), −log p = 0. Define NPMI = 1 there.
* For slices (one year, one population), recompute everything inside the slice with its own `N`. Do not compare NPMI across slices of very different sizes without saying so.
* Report raw `n(a,b)` next to any association score. Users understand "12 abstracts" better than "NPMI 0.41".

## Reference implementation (run in `.venv`)

```python
import math
from itertools import combinations
from collections import Counter, defaultdict

def cooccurrence(docs, min_support=3):
    """docs: {record_id: set(entity_ids)} -> list of edge dicts (document-level)."""
    N = len(docs); df = Counter(); pair_records = defaultdict(list)
    for rid, ents in docs.items():
        ents = sorted(set(ents)); df.update(ents)
        for a, b in combinations(ents, 2):
            pair_records[(a, b)].append(rid)
    edges = []
    for (a, b), recs in pair_records.items():
        n_ab = len(recs)
        if n_ab < min_support or min(df[a], df[b]) < min_support:
            continue
        p_ab, p_a, p_b = n_ab / N, df[a] / N, df[b] / N
        pmi = math.log(p_ab / (p_a * p_b))
        npmi = 1.0 if p_ab == 1 else pmi / -math.log(p_ab)
        edges.append({"source": a, "target": b, "n_docs": n_ab,
                      "pmi": round(pmi, 3), "npmi": round(npmi, 3), "records": sorted(recs)})
    return sorted(edges, key=lambda e: (-e["n_docs"], e["source"], e["target"]))
```

On a 7-record toy corpus with `min_support=2`, the pair `its–math` (always together, 3 records) got NPMI **1.0**, and `chatgpt–writing` (3 records, but chatgpt also appears alone) got **0.66**. Both have the same support, and NPMI separates "always together" from "often together". The sort order is deterministic, which keeps the build byte-reproducible.

## Interpretation limits

* Association is **not** causation and not even topical relatedness (see `cooccurrence-is-not-causation.md`).
* Corpus construction drives the counts. EDUINTEL's search query already selects AI-in-education records, so "AI" co-occurs with everything.
* Entity extraction errors (missed ChatGPT, false Claude) propagate straight into the counts. Use ruler ids, not raw NER.
* The values are descriptive statistics with no significance test. Do not add p-values unless a test is actually specified (e.g. Fisher's exact test with multiple-comparison control), which V1 does not do.

## How this applies to EDUINTEL

* `nlp/advanced/graph.py` implements `cooccurrence()` at abstract level and records `window`, `min_support` and `N` in `site/data/graph.json` metadata.
* The V1 UI is the **co-occurrence table** (`docs/advanced-nlp-methods.md`), with columns `pair · n_docs · NPMI · open records`, and the fixed caption "Co-occurrence means mentioned together, not that one affects the other."
* NLTK's `BigramCollocationFinder` with PMI and a frequency filter is the word-level analogue (owned by Lex). Keep the two consistent: the same "frequency floor first" rule.

## Sources

* Church, K. W. & Hanks, P. (1990). Word Association Norms, Mutual Information, and Lexicography. *Computational Linguistics* 16(1):22–29. https://aclanthology.org/J90-1003/ (Verified: 2026-12-03, ACL Anthology record; full text not re-read)
* Bouma, G. (2009). Normalized (Pointwise) Mutual Information in Collocation Extraction. *Proceedings of the Biennial GSCL Conference 2009*, 31–40. Author PDF: https://svn.spraakdata.gu.se/repos/gerlof/pub/www/Docs/npmi-pfd.pdf (Verified: 2026-12-03; pages 1–5 read: PMI definition, low-frequency bias, normalization by −ln p(x,y))
* Toy-corpus results from running the snippet in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
* Project docs: `docs/advanced-nlp-methods.md` §2.8, `docs/nltk-research.md` (collocations)
