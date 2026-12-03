# Dependency parsing: `dep_`, `head`, `children`, `subtree` and the ClearNLP label set

**Owner:** Syntax (`spacy-expert`) · **Skill:** `dependency-relation-extraction` · **Verified:** 2026-12-03

## Navigating the tree

Every token has exactly one `head` (the root's head is itself) and a relation label `dep_`:

| API | Returns |
|---|---|
| `token.dep_` | Relation to its head (`nsubj`, `dobj`, `amod`, `neg`, `ROOT` …) |
| `token.head` | Governing token |
| `token.children` | Immediate dependents (generator) |
| `token.lefts` / `token.rights` | Dependents to the left or right |
| `token.subtree` | The token and all its descendants, in order |
| `token.left_edge` / `token.right_edge` | First and last token of the subtree, for span slicing |
| `token.ancestors` | Heads up to the root |
| `doc.sents` | Sentences; in sm these are set by the parser |

```python
doc = nlp("AI chatbots did not significantly increase K-12 learning outcomes.")
verb = [t for t in doc if t.dep_ == "ROOT"][0]          # increase
[c.dep_ for c in verb.children]   # ['nsubj','aux','neg','advmod','dobj','punct']   (verified)
obj = [c for c in verb.children if c.dep_ == "dobj"][0] # K-12
doc[obj.left_edge.i: obj.right_edge.i + 1].text         # 'K-12 learning outcomes'
```

## Label set

The sm model meta lists the **ClearNLP Constituent-to-Dependency Conversion** (Emory University) as a source. The parser was trained on OntoNotes trees converted with that scheme, so its labels are ClearNLP-style and **not** Universal Dependencies. The installed parser has 45 labels (verified):

`ROOT acl acomp advcl advmod agent amod appos attr aux auxpass case cc ccomp compound conj csubj csubjpass dative dep det dobj expl intj mark meta neg nmod npadvmod nsubj nsubjpass nummod oprd parataxis pcomp pobj poss preconj predet prep prt punct quantmod relcl xcomp`

Labels that matter for claim phrasing, with `spacy.explain` output from the venv:

| Label | `spacy.explain` | Role in EDUINTEL |
|---|---|---|
| `nsubj` | nominal subject | actor of an active verb |
| `nsubjpass` | nominal subject (passive) | patient in "X was improved" |
| `agent` | agent | the "by"-phrase in passives |
| `dobj` | direct object | affected outcome |
| `prep` / `pobj` | prepositional modifier / object of preposition | "associated **with** Y" |
| `neg` | negation modifier | polarity flag |
| `aux` / `auxpass` | auxiliary / auxiliary (passive) | modal hedges (may/might/could) |
| `ccomp` | clausal complement | "found **that** …", "feared **that** …" (attribution) |
| `compound`, `amod` | compound / adjectival modifier | expanding the head into a phrase |
| `relcl`, `acl` | relative clause modifier / clausal modifier of noun (adjectival clause) | sources of overlong subtrees |

`spacy.explain` covers dependency labels as well as POS tags and entity types (the API says so explicitly). Use it to generate UI tooltips. Do not hand-write glosses.

## Published accuracy and observed errors

* OntoNotes: UAS 0.9177, LAS 0.8992 (sm 3.8.0 meta). These figures say nothing about long academic sentences.
* Observed errors on synthetic abstracts (`docs/spacy-research.md` §2.3): `214` was labelled `nsubj` instead of `nummod` in "214 undergraduates"; "Survey" was tagged VERB/`nsubj`; `K-12` became `X/dobj` with `learning` as `acl`. Relation extraction inherits every one of these errors.

## What a parse can and cannot tell you

Measured with a DependencyMatcher SVO pattern (§2.8 of the spaCy research):

| Sentence | Result | Problem |
|---|---|---|
| "…AI chatbots did not significantly increase K-12 learning outcomes" | neg=True, correct | none |
| "We found no evidence that ChatGPT improved learning." | neg=False | negation sits on "evidence" in the matrix clause, so polarity flips |
| "Teachers feared that chatbots could reduce critical thinking." | extracted like a finding | attribution and modality are lost |
| "Higher self-efficacy was associated with increased use of AI tools." | no match | needs a passive + `prep`/`pobj` pattern |
| "Students who practiced with … improved their algebra scores" | subject = whole relative-clause subtree | use head + `compound`/`amod`, not the full `subtree` |

Rules derived from these cases:

1. Polarity: set negated if the verb has a `neg` child, **or** if an ancestor clause contains a negating determiner or verb ("no evidence that", "fail to").
2. Hedge: an `aux` in {may, might, could}, or an ancestor verb lemma in {suggest, fear, claim, believe, hypothesize}.
3. Phrase extraction: head token plus its `compound`/`amod`/`nummod` children. Cut `relcl`/`acl`/`prep` subtrees.
4. Every relation gets `confidence: "low"` and the note "surface phrasing, not causal evidence".

## How this applies to EDUINTEL

* `extract_claims()` emits `{sent, subj, subj_ent, verb, negated, hedged, obj, obj_ent, confidence: "low"}`. The Graph agent may draw typed edges only from these records, and every edge carries those flags (see `knowledge/knowledge-graph-expert/relation-extraction-from-dependency-parses.md`).
* The UI calls them "extracted claim phrasing". They are never "evidence that X improves Y".
* Hand-check 100 triples for span, polarity and attribution. Report precision only.

## Sources

* spaCy usage: Linguistic features, dependency parse and navigating the tree: https://spacy.io/usage/linguistic-features (Verified: 2026-12-03)
* spaCy API: top-level `spacy.explain`: https://spacy.io/api/top-level (Verified: 2026-12-03)
* ClearNLP dependency conversion guidelines (cited in the model meta `sources`): https://github.com/clir/clearnlp-guidelines/blob/master/md/components/dependency_conversion.md (URL taken from `nlp.meta`; page not fetched in this pass)
* en_core_web_sm 3.8.0 meta (UAS/LAS, sources): https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json (Verified: 2026-12-03)
* Label list, `spacy.explain` output and parse examples run in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
* Project research: `docs/spacy-research.md` §2.3, §2.8
