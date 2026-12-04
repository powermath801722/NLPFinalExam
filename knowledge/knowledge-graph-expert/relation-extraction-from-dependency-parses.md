# Relation extraction from dependency parses (spaCy DependencyMatcher)

**Owner:** Graph (`knowledge-graph-expert`, working) with Syntax (`spacy-expert`, expert) · **Skill:** `dependency-relation-extraction` · **Verified:** 2026-12-03

## What it is

Typed edges such as `AI_SYSTEM —improve→ LEARNING_OUTCOME` come from matching **dependency-tree patterns** in a sentence. The spaCy `DependencyMatcher` "lets you match on dependency trees using Semgrex operators" and requires a component that sets `Token.dep` and `Token.head` (the parser). The pattern anchors on a verb and walks to its subject and object with the `>` (immediate head of) operator.

## Pattern (verified in `.venv`)

```python
from spacy.matcher import DependencyMatcher
EFFECT_VERBS = ["improve", "increase", "enhance", "reduce", "decrease", "predict", "affect", "outperform"]
dm = DependencyMatcher(nlp.vocab)
dm.add("SVO", [[
  {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": EFFECT_VERBS}, "POS": "VERB"}},
  {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": {"IN": ["nsubj", "nsubjpass"]}}},
  {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj",  "RIGHT_ATTRS": {"DEP": "dobj"}},
]])
```

From match to edge:

```python
def head_phrase(tok):
    """Head plus compound/amod/nummod children; avoids overlong relcl/acl subtrees."""
    keep = [c for c in tok.lefts if c.dep_ in {"compound", "amod", "nummod"}] + [tok]
    return tok.doc[min(t.i for t in keep): tok.i + 1]

def ent_id_covering(tok):
    for e in tok.doc.ents:
        if e.start <= tok.i < e.end and e.ent_id_:
            return e.ent_id_
    return None

for _, (v, s, o) in dm(doc):
    verb, subj, obj = doc[v], doc[s], doc[o]
    edge = {"subj_ent": ent_id_covering(subj), "obj_ent": ent_id_covering(obj),
            "verb": verb.lemma_, "negated": any(c.dep_ == "neg" for c in verb.children),
            "hedged": any(c.dep_ == "aux" and c.lower_ in {"may", "might", "could"} for c in verb.children),
            "subj_text": head_phrase(subj).text, "obj_text": head_phrase(obj).text,
            "confidence": "low"}
```

An edge enters the graph only if **both** ends resolve to EntityRuler ids. All others stay as sentence-level "claim phrasing" records.

## Measured behaviour (from `docs/spacy-research.md` §2.8 and re-runs)

| Sentence (synthetic) | Result | Correct? |
|---|---|---|
| "AI chatbots did not significantly increase K-12 learning outcomes." | chatbots → increase → K-12, negated=True | Polarity yes. The object token is `K-12` (a parse error), and the phrase must be expanded |
| "The intervention did not improve engagement." | negated=True | Yes |
| "We found no evidence that ChatGPT improved learning." | negated=False | **No**: the negation is in the matrix clause |
| "Teachers feared that chatbots could reduce critical thinking." | chatbots → reduce → critical thinking | Extracted like a finding. Attribution is lost; only the hedge flag (could) helps |
| "Higher self-efficacy was associated with increased use of AI tools." | no match | Needs a passive + `prep`/`pobj` pattern |
| "Students who practiced with … improved their algebra scores" | subject = whole relative clause subtree | Use `head_phrase`, not `subtree` |

## Required extensions before relations are shown anywhere

1. **Matrix-clause negation:** walk `verb.ancestors`. If an ancestor has a `neg` child or a `det` "no" on its object ("no evidence that"), or its lemma is in {fail, lack}, set `negated=True`.
2. **Attribution and hedging:** an ancestor verb lemma in {suggest, fear, claim, believe, hypothesize, argue, report} sets `hedged=True` and `attributed=True`.
3. **Passives and associations:** add patterns for `nsubjpass` + `agent` → `pobj`, and for `associate` + `prep(with)` → `pobj`. Map the passive back to the logical subject and object.
4. **Comparison** ("than controls") is not modelled. Flag it with a `prep` "than" check and do not create an edge.

## Why these edges are still not evidence

A dependency triple records **how one sentence is phrased**. It does not record study design, effect size, sample, risk of bias or replication. The parser itself has LAS 0.899 on in-domain news, which is lower on long academic sentences (unmeasured magnitude). One abstract can phrase a hypothesis, a background claim and a finding with the same syntax.

## How this applies to EDUINTEL

* Future phase only. The V1 graph is co-occurrence. Phrased relations appear as **quoted sentences** with `negated`/`hedged`/`attributed` tags in the record view (`docs/advanced-nlp-methods.md` §2.8).
* When relation edges are added, they are a separate `kind: "phrased_as_affecting"` with `records` **and** sentence offsets, `confidence: "low"`, and they are never merged with co-occurrence weights.
* Evaluation: hand-check 100 triples for span, polarity and attribution, and report precision (Validation agent). No relation edge is shown without that report.

## Sources

* spaCy API: DependencyMatcher (Semgrex operators, parser requirement): https://spacy.io/api/dependencymatcher (Verified: 2026-12-03)
* spaCy usage: Rule-based matching, dependency matcher section: https://spacy.io/usage/rule-based-matching (Verified: 2026-12-03)
* The pattern, `head_phrase`, `ent_id_covering` and the negation check were run in `/home/user/NLPFinalExam/.venv` with two toy ruler patterns (Verified: 2026-12-03). "AI chatbots did not significantly increase student engagement." gave `{subj_ent: ai_chatbot, obj_ent: engagement, verb: increase, negated: True, subj_text: 'AI chatbots', obj_text: 'student engagement'}`. The relative-clause sentence gave `subj_text: 'Students'` instead of the whole subtree.
* Project research: `docs/spacy-research.md` §2.8; `knowledge/spacy-expert/dependency-parsing.md`
