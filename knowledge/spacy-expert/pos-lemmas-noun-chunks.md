# POS tagging, lemmatization and noun chunks

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (spacy.io + runs in `.venv`)

## Token attributes

| Attribute | Content | Set by (sm) |
|---|---|---|
| `token.pos_` | Coarse Universal POS (NOUN, VERB, PROPN, ADJ, AUX, PART, X …) | `attribute_ruler` mapping from tags |
| `token.tag_` | Fine-grained Penn Treebank tag (NN, NNS, VBD, NNP …); 50 labels in sm | `tagger` |
| `token.lemma_` | Base form | `lemmatizer` |
| `token.is_stop`, `is_punct`, `like_num` | Lexical flags | tokenizer / vocab |

`spacy.explain("VBZ")` returns "verb, 3rd person singular present", which is the example given in the docs. Published accuracy for sm is `tag_acc` 0.9729 on OntoNotes. **No coarse `pos_acc` is published** in the 3.8.0 meta.

Verified parse of "AI chatbots did not significantly increase K-12 learning outcomes.":

```
AI PROPN NNP AI compound | chatbots NOUN NNS chatbot nsubj | did AUX VBD do aux | not PART RB not neg
significantly ADV RB | increase VERB VB ROOT | K-12 X ADD k-12 dobj | learning VERB VBG learn acl
outcomes NOUN NNS outcome dobj
```

`K-12` gets the tag `ADD` (`spacy.explain("ADD")` returns "email") and POS `X`. `learning` becomes a verb. One tagging error here cascades into the lemma, the parse and the noun chunks.

## Lemmatizer: rule vs lookup

* The API page describes the `Lemmatizer` as assigning base forms "using rules based on part-of-speech tags, or lookup tables". Its `mode` is `"rule"` or `"lookup"`. The default data comes from the `spacy-lookups-data` package. For a trainable alternative it points to `EditTreeLemmatizer`.
* en_core_web_sm runs in **rule** mode (verified: `nlp.get_pipe("lemmatizer").mode == "rule"`). Rule mode depends on correct POS. A wrong POS gives a wrong lemma.
* Lookup mode ignores context: one table entry per word form. It is cheaper and less accurate on ambiguous forms. EDUINTEL has no need for it.

Verified lemma behaviour (sm):

| Input | Lemma(s) | Verdict |
|---|---|---|
| `studies` | `study` | correct |
| `outperformed` | `outperform` | correct |
| `data` | `datum` | correct by dictionary, but harmful for EDUINTEL keys |
| `higher education` | `high`, `education` | **damages the concept** |
| `randomized controlled trial` | `randomize`, `control`, … | modifiers lemmatized as verbs (`docs/spacy-research.md`) |
| `LLMs` | `LLMs` (tagged PROPN) | plural not reduced |

Compared with NLTK's `WordNetLemmatizer`, which needs an explicit POS argument and treats words as nouns by default, spaCy lemmatizes in context automatically. That is the reason EDUINTEL takes lemmas from spaCy at build time.

## Noun chunks

`Doc.noun_chunks` yields base noun phrases. The `Doc` API defines a base NP as one that does not permit other NPs inside it: "no NP-level coordination, no prepositional phrases, and no relative clauses." It needs a parsed doc. If a language has no syntax iterator it raises `NotImplementedError`. To customize the iterator in a loaded pipeline, modify `nlp.vocab.get_noun_chunks`.

Verified on "The use of generative AI tools in higher education raises our concerns about it.":

```
[('The use','use','nsubj'), ('generative AI tools','tools','pobj'),
 ('higher education','education','pobj'), ('our concerns','concerns','dobj'), ('it','it','pobj')]
```

The raw chunks include pronouns (`it`), determiners (`The`, `our`) and generic heads (`use`). Filtering is required:

```python
GENERIC_HEADS = {"study", "paper", "result", "use", "finding", "approach", "article", "research"}

def concept_key(chunk):
    toks = [t for t in chunk if t.pos_ not in {"DET", "PRON"} and not t.is_stop and not t.is_punct]
    if not toks or chunk.root.pos_ == "PRON" or chunk.root.lemma_.lower() in GENERIC_HEADS:
        return None
    # lowercase modifier TEXT + head LEMMA: keeps "higher education", not "high education"
    mods = [t.text.lower() for t in toks if t.i != chunk.root.i]
    return " ".join(mods + [chunk.root.lemma_.lower()])
```

Applied to the sentence above (verified), this gives `generative ai tool`, `higher education` and `concern`, and drops `The use` (generic head) and `it` (pronoun). Whether a bare head such as `concern` is worth keeping is a separate stoplist decision.

Because chunks depend on the parse, parse errors propagate. In "K-12 learning outcomes", sm produced only the chunk `outcomes`.

## How this applies to EDUINTEL

* Store `lemma_`/`pos_` only where something consumes them (NLTK `FreqDist` over spaCy lemmas, the concept index). Content-word lemmas are enough and keep the JSON small.
* `extract_concepts()` in `nlp/spacy_layer.py` must use head-lemma-only keys and a generic-head stoplist, and must reject pronoun chunks. Keep the surface text and character offsets for display.
* Never lemmatize the inside of EntityRuler matches. Use `ent_id_` as the key for those.
* QA check: list the top 100 concept keys and count the junk (pronouns, generic heads, lemma damage such as "high education"). Report the junk rate in `reports/nlp-evaluation.md`.

## Sources

* spaCy usage: Linguistic features (POS, `spacy.explain`, noun chunks): https://spacy.io/usage/linguistic-features (Verified: 2026-12-03)
* spaCy API: Lemmatizer (rule/lookup modes, spacy-lookups-data): https://spacy.io/api/lemmatizer (Verified: 2026-12-03)
* spaCy API: Doc (`noun_chunks` definition, NotImplementedError): https://spacy.io/api/doc (Verified: 2026-12-03)
* Runs in `/home/user/NLPFinalExam/.venv` (token table, lemma mode, noun chunks) (Verified: 2026-12-03)
* Project research: `docs/spacy-research.md` §2.6–2.7
