# Rule-based matching: Matcher, PhraseMatcher, DependencyMatcher

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (spacy.io + runs in `.venv`)

## Which matcher for which job

| Matcher | Matches | Use in EDUINTEL |
|---|---|---|
| `Matcher` | Sequences of adjacent tokens, described by token attributes (`LOWER`, `LEMMA`, `POS`, `DEP`, `IN`, `OP` …) | Hedge cues ("may improve"), study-design phrases, hyphen-split terms |
| `PhraseMatcher` | Exact phrases from a term list (Doc patterns) on one attribute (`ORTH` by default, or `LOWER`) | Large gazetteers: the EntityRuler uses it internally |
| `DependencyMatcher` | Token relations in the parse tree, written with Semgrex-style operators | Subject–verb–object claim phrasing |

The usage guide's rule of thumb: the PhraseMatcher suits a "large terminology list or gazetteer" of exact phrases. Token patterns are for anything that needs attributes or quantifiers.

## Matcher

```python
from spacy.matcher import Matcher
m = Matcher(nlp.vocab)
m.add("HEDGE", [[{"LOWER": {"IN": ["may", "might", "could"]}}, {"POS": "VERB"}]])
doc = nlp("These tools may improve writing, but teachers might resist them.")
[(nlp.vocab.strings[i], doc[s:e].text) for i, s, e in m(doc)]
# [('HEDGE', 'may improve'), ('HEDGE', 'might resist')]      (verified)
m(doc, as_spans=True)   # [may improve, might resist] as Span objects labelled HEDGE
```

* Signature (venv): `Matcher.add(self, key, patterns, *, on_match=None, greedy=None)`.
* `OP` quantifiers, from the docs table: `!` (match exactly 0 times), `?` (0 or 1), `+` (1 or more), `*` (0 or more), `{n}`, `{n,m}` and related forms. The docs also note that there are "no nested or scoped quantifiers".
* `as_spans=True` (v3.0) returns `Span`s with the match id as the label.

## PhraseMatcher

```python
from spacy.matcher import PhraseMatcher
pm = PhraseMatcher(nlp.vocab, attr="LOWER")
pm.add("OUTCOME", [nlp.make_doc("learning outcomes"), nlp.make_doc("self-efficacy")])
doc = nlp("Learning Outcomes and Self-Efficacy rose.")
[doc[s:e].text for _, s, e in pm(doc)]   # ['Learning Outcomes', 'Self-Efficacy']  (verified)
```

Build pattern docs with `nlp.make_doc` (tokenizer only). Running the full pipeline on patterns is slow and unnecessary for LOWER/ORTH matching. spaCy warns about it (W012).

## DependencyMatcher

The API page says it matches "on dependency trees using Semgrex operators" and "requires a pretrained DependencyParser or other component that sets the Token.dep and Token.head attributes."

A pattern is a list of dicts. The first dict names an anchor with `RIGHT_ID` + `RIGHT_ATTRS`. Each later dict adds `LEFT_ID`, `REL_OP`, `RIGHT_ID` and `RIGHT_ATTRS`.

Operators, as listed in the API docs:

| Op | Meaning |
|---|---|
| `A < B` | A is the immediate dependent of B |
| `A > B` | A is the immediate head of B |
| `A << B` | A is a dependent in a chain to B (dep → head paths) |
| `A >> B` | A is the head in a chain to B (head → dep paths) |
| `A . B` | A immediately precedes B |
| `.*`, `;`, `;*`, `$+`, `$-` and others | precedence and sibling relations (see the API table) |

```python
from spacy.matcher import DependencyMatcher
dm = DependencyMatcher(nlp.vocab)
dm.add("SVO", [[
  {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": ["improve", "increase", "reduce"]}}},
  {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": {"IN": ["nsubj", "nsubjpass"]}}},
  {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj",  "RIGHT_ATTRS": {"DEP": "dobj"}},
]])
doc = nlp("AI chatbots did not significantly increase K-12 learning outcomes.")
for match_id, (v, s, o) in dm(doc):
    verb, subj, obj = doc[v], doc[s], doc[o]
    neg = any(c.dep_ == "neg" for c in verb.children)
    print(subj.text, verb.lemma_, obj.text, neg, doc[obj.left_edge.i: obj.right_edge.i + 1].text)
# chatbots increase K-12 True K-12 learning outcomes          (verified)
```

Note what the matcher returns. The token ids follow the pattern order. The object token is the **parse head** that sm chose, here the mis-tagged `K-12` (POS X, dep dobj, with `learning` as `acl`). You must expand it (subtree or compound/amod children) to recover the phrase.

The usage guide also warns about speed. Matching can be slow when operators allow long paths (`<<`, `>>`, `.*`, `;*`), so prefer `>` and include `DEP` in the token attributes.

## How this applies to EDUINTEL

* `nlp/classification/` hedge, causal-cue and limitation detectors can use `Matcher` on LOWER/LEMMA. Lexicon-only cues must also exist as plain lists, so the NLTK/browser side can reproduce them.
* The EntityRuler (a PhraseMatcher plus Matcher inside) is the gazetteer. Do not duplicate it with a separate PhraseMatcher.
* `extract_claims()` uses the DependencyMatcher with active, passive (`nsubjpass` + `agent`) and `associate … with` patterns. It always records `negated`, `hedged` and `confidence: "low"`, because the matcher sees surface syntax, not truth (`dependency-parsing.md`).
* Tests: one positive and one negative regression sentence for every pattern, including "We found no evidence that ChatGPT improved learning." This sentence is a known polarity failure.

## Sources

* spaCy usage: Rule-based matching (operators table, OP quantifiers, PhraseMatcher vs Matcher, DependencyMatcher speed note): https://spacy.io/usage/rule-based-matching (Verified: 2026-12-03)
* spaCy API: Matcher (`as_spans`): https://spacy.io/api/matcher (Verified: 2026-12-03)
* spaCy API: PhraseMatcher (`attr`): https://spacy.io/api/phrasematcher (Verified: 2026-12-03)
* spaCy API: DependencyMatcher (Semgrex, operator table): https://spacy.io/api/dependencymatcher (Verified: 2026-12-03)
* All snippets run in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
