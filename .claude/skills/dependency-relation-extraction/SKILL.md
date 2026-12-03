---
name: dependency-relation-extraction
description: Extract subject-verb-object claim phrasing from EDUINTEL abstracts with spaCy's DependencyMatcher (for example AI system - improve - outcome, or X associated with Y), carrying negated, hedged and attributed flags and marking every relation low-confidence and non-causal by default. Use when writing or reviewing extract_claims in nlp/spacy_layer.py, claim triples in record JSON, typed edges for the knowledge graph, or any UI text that might present an extracted relation as evidence that something works.
---

# Dependency Relation Extraction

## Purpose
Record **how a sentence is phrased** ("AI chatbots did not increase K-12 learning outcomes") as a structured triple with polarity and modality flags, so readers can browse claims back to their source sentences. A triple is never evidence that X affects Y.

## When to use / when not to
- Use: `claims` arrays per record, verb-class tags (causal wording vs associational), the "causal wording in a non-experimental design" cue, typed edges handed to `knowledge-graph-modeling`.
- Do not use for: effect sizes, study quality, evidence scores, or any aggregate like "N papers show AI improves X".

## Procedure
1. **Patterns** (`DependencyMatcher`): active SVO on a target-verb list (`improve, increase, enhance, reduce, decrease, predict, affect, outperform`) with `nsubj` and `dobj`; passive/associational `associate|correlate|link` + `nsubjpass` + `prep(with)` + `pobj`. Add patterns only from the dev split.
2. **Spans**: use the head plus its `compound/amod/nummod/poss` left children, not the whole subtree (the full subtree pulled in entire relative clauses).
3. **Skip** pronoun and relativiser subjects (`that`, `which`, `who`).
4. **Flags**: `negated` from a `neg` child of the verb **or** a negator in the matrix clause ("found no evidence that"); `hedged` from aux `may/might/could` (and the hedge lexicon); `attributed` from an ancestor verb such as `suggest, fear, claim, believe, hypothesize, argue, expect`.
5. **Defaults**: `causal: false`, `confidence: "low"`, `note: "surface phrasing, not causal evidence"`, `verb_class` = `causal_wording` or `associational`. Nothing upgrades `causal`; at most the UI cross-checks verb class against the study-design label and raises a reader cue.
6. **Link entities**: map subject/object tokens to ruler entity ids when they overlap (`subj_ent`, `obj_ent`).
7. **Evaluate**: hand-check 100 triples for span correctness, polarity and hedging/attribution; report precision with n (recall is hard to define).

## EDUINTEL conventions
- Function `extract_claims(doc, dep_matcher)` in `nlp/spacy_layer.py`; consumers: `nlp/classification/claims.py`, `nlp/advanced/graph.py`.
- Claim JSON: `{"sent": 0, "subj": "AI chatbots", "subj_ent": "ai_chatbot", "verb": "increase", "pattern": "SVO_ACTIVE", "obj": "K-12 learning outcomes", "obj_ent": "k12", "negated": true, "hedged": false, "attributed": false, "verb_class": "causal_wording", "causal": false, "confidence": "low", "note": "surface phrasing, not causal evidence"}`.
- UI label: "extracted claim phrasing", always next to the quoted source sentence.

## Tested code (spaCy 3.8.18, en_core_web_sm 3.8.0)
```python
import spacy
from spacy.matcher import DependencyMatcher
nlp = spacy.load("en_core_web_sm")

TARGET_VERBS = ["improve", "increase", "enhance", "reduce", "decrease", "predict", "affect", "outperform"]
HEDGE_AUX = {"may", "might", "could"}
ATTRIBUTION = {"suggest", "fear", "claim", "believe", "hypothesize", "argue", "expect"}
NEG_WORDS = {"no", "never", "without", "not", "n't"}

dm = DependencyMatcher(nlp.vocab)
dm.add("SVO_ACTIVE", [[
    {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": TARGET_VERBS}, "POS": "VERB"}},
    {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "nsubj"}},
    {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "dobj"}},
]])
dm.add("ASSOC_WITH", [[
    {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": ["associate", "correlate", "link"]}}},
    {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "nsubjpass"}},
    {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "prep", "RIGHT_ATTRS": {"DEP": "prep", "LOWER": "with"}},
    {"LEFT_ID": "prep", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "pobj"}},
]])

def phrase(tok):
    left = [c for c in tok.lefts if c.dep_ in ("compound", "amod", "nummod", "poss")]
    first = min([tok] + left, key=lambda t: t.i)
    return tok.doc[first.i: tok.i + 1].text

def flags(verb):
    negated = any(c.dep_ == "neg" for c in verb.children)
    hedged = any(c.dep_ == "aux" and c.lower_ in HEDGE_AUX for c in verb.children)
    attributed = False
    for anc in verb.ancestors:
        attributed |= anc.lemma_ in ATTRIBUTION
        if any(c.dep_ in ("neg", "det") and c.lower_ in NEG_WORDS
               for a in [anc, *anc.children] for c in a.children):
            negated = True          # matrix clause: "found no evidence that ..."
    return negated, hedged, attributed

def extract_claims(doc):
    claims = []
    for match_id, ids in dm(doc):
        pattern = nlp.vocab.strings[match_id]
        verb, subj, obj = doc[ids[0]], doc[ids[1]], doc[ids[-1]]
        if subj.pos_ == "PRON" or subj.lower_ in {"that", "which", "who"}:
            continue
        negated, hedged, attributed = flags(verb)
        sent = next(i for i, s in enumerate(doc.sents) if s.start <= verb.i < s.end)
        claims.append({"sent": sent, "subj": phrase(subj), "verb": verb.lemma_, "pattern": pattern,
                       "obj": phrase(obj), "negated": negated, "hedged": hedged,
                       "attributed": attributed,
                       "verb_class": "associational" if pattern == "ASSOC_WITH" else "causal_wording",
                       "causal": False, "confidence": "low",
                       "note": "surface phrasing, not causal evidence"})
    return claims

for s in ["AI chatbots did not significantly increase K-12 learning outcomes.",
          "We found no evidence that ChatGPT improved learning.",
          "Teachers feared that chatbots could reduce critical thinking.",
          "Higher self-efficacy was associated with increased use of AI tools."]:
    print([(c["subj"], c["verb"], c["obj"], c["negated"], c["hedged"], c["attributed"]) for c in extract_claims(nlp(s))])
```
Measured output: `('AI chatbots', 'increase', 'K-12', True, False, False)`; `('ChatGPT', 'improve', 'learning', True, False, False)`; `('chatbots', 'reduce', 'critical thinking', False, True, True)`; `('Higher self-efficacy', 'associate', 'increased use', False, False, False)` with `verb_class` associational. Note the first object: the parser made `K-12` the `dobj`, so the object span is wrong. That is why every triple is low-confidence.

## Quality checklist
- [ ] Every claim has `causal: false`, `confidence: "low"` and the note; no code path sets `causal: true`.
- [ ] Negation checked on the verb and in the matrix clause; attribution and hedging flagged.
- [ ] Each claim links to record id + sentence index (character offsets) for display.
- [ ] UI never aggregates triples into "evidence that X improves Y".
- [ ] Precision of 100 hand-checked triples reported with n before claims appear in the app.

## Common pitfalls
- "We found no evidence that ChatGPT improved learning": the verb has no `neg` child; without the ancestor check the claim flips polarity (measured).
- "Teachers feared that chatbots could reduce critical thinking" is a reported fear, not a finding.
- Passive/prepositional phrasing ("was associated with") needs its own pattern; the SVO pattern finds nothing.
- Relative-clause subjects produce duplicate matches with subject `that`; filter them.
- Parse errors are common in long academic sentences (`K-12` as `dobj`, `learning` as VERB, `214` as `nsubj`); LAS 0.899 is an OntoNotes figure.
- The matrix-clause negation heuristic can over-flag when a negator sits elsewhere in the sentence; keep it a flag for review.
- Co-occurring entities in one sentence are not a relation; only matched patterns are claims.

## Who holds this skill
- Expert: Syntax (`spacy-expert`).
- Working: Graph (`knowledge-graph-expert`), Evidence (`evidence-expert`).

## References
- `docs/spacy-research.md` §2.8, §4.3–4.4, Evaluation plan item 4; `docs/research-methodology.md` (verb class, causal-wording flag); `docs/advanced-nlp-methods.md` §2.8, §2.10.
- `knowledge/spacy-expert/`, `knowledge/evidence-expert/` (when present).
- https://spacy.io/api/dependencymatcher · https://spacy.io/usage/rule-based-matching#dependencymatcher · https://spacy.io/usage/linguistic-features#dependency-parse (verified 2026-12-03 per `docs/spacy-research.md`).
