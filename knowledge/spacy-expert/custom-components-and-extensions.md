# Custom components and Doc/Span/Token extensions

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (spacy.io/usage/processing-pipelines + runs in `.venv`)

## Stateless components: `@Language.component`

From the processing-pipelines guide: "The `@Language.component` decorator lets you turn a simple function into a pipeline component." It takes the component's name as an argument. Once registered, the component can be added with `nlp.add_pipe(name)` and listed in a config. Since v3.0, functions must be registered with `@Language.component` or `@Language.factory`. `nlp.add_pipe` takes the **string name**, not the function object, which lets spaCy "validate and track your custom components".

A component receives a `Doc` and must **return** a `Doc`.

```python
from spacy.language import Language
from spacy.tokens import Doc, Span

Doc.set_extension("eduintel_ai_mentions", default=0, force=True)
Span.set_extension("source", getter=lambda s: "ruler" if s.ent_id_ else "ner", force=True)

@Language.component("count_ai")
def count_ai(doc):
    doc._.eduintel_ai_mentions = sum(1 for e in doc.ents if e.label_ == "AI_SYSTEM")
    return doc

nlp.add_pipe("count_ai", last=True)
doc = nlp("ChatGPT and GPT-4 were used at Arizona State University.")
doc._.eduintel_ai_mentions                    # 2
[(e.text, e._.source) for e in doc.ents]
# [('ChatGPT','ruler'), ('GPT-4','ruler'), ('Arizona State University','ner')]   (verified)
```

Placement uses the same keywords as built-ins: `before=`, `after=`, `first=True`, `last=True`. The full signature is in `pipelines-and-processing.md`.

## Stateful components: `@Language.factory`

Use a factory when the component needs configuration or loaded data, such as a lexicon path, thresholds or a Matcher built once. The factory receives `nlp`, `name` and config values, and returns a callable. Settings passed through `config={...}` in `add_pipe` are validated and saved with the pipeline.

```python
@Language.factory("hedge_flagger", default_config={"modals": ["may", "might", "could"]})
def create_hedge_flagger(nlp, name, modals):
    from spacy.matcher import Matcher
    matcher = Matcher(nlp.vocab)
    matcher.add("HEDGE", [[{"LOWER": {"IN": modals}}, {"POS": "VERB"}]])
    def hedge_flagger(doc):
        doc._.hedges = [doc[s:e] for _, s, e in matcher(doc)]
        return doc
    return hedge_flagger
# requires: Doc.set_extension("hedges", default=None)
# and the extension must hold a fresh list per doc (set it inside the component, as above)
```

## Extension attributes: `set_extension`

There are three kinds, defined with `Doc.set_extension`, `Span.set_extension` or `Token.set_extension`:

| Kind | Keyword | Behaviour |
|---|---|---|
| Attribute | `default=` | Writable value. Written values are stored in `Doc.user_data` |
| Property | `getter=` (+ optional `setter=`) | Computed on access, nothing stored |
| Method | `method=` | Callable with arguments, e.g. `doc._.has_label("AI_SYSTEM")` |

* Access goes through the `._` namespace: `doc._.name`, `span._.name`, `token._.name`.
* The guide notes that extension definitions are stored as class attributes on the `Underscore` class, so they are **global** to the process. That is why re-running a notebook or a test needs `force=True`.
* Watch mutable defaults. `default=[]` is shared by every Doc, so assign a fresh list inside the component.
* **Serialization:** written attribute values live in `doc.user_data`, but getters are not stored. For EDUINTEL this does not matter, because we export our own JSON and never pickle Docs.

## When to write a component vs a plain function

| Write a pipeline component when… | Write a post-processing function when… |
|---|---|
| Later components need the result (e.g. sentence or ent fixes before `ner`) | Only the export layer reads the result |
| It must be saved with the pipeline config | It is pure Python over `doc.ents`/tokens |
| It must run inside `nlp.pipe(n_process>1)` workers | Multiprocessing is not used |

Most EDUINTEL logic (concept keys, claim triples, JSON shaping) belongs in **plain functions** in `nlp/spacy_layer.py`. They are easier to unit-test and they do not mutate global extension state. Reserve components for things that must change the Doc before later components run.

## Pitfalls

* Forgetting `return doc` makes the next component receive `None`.
* A component name must be unique within a pipeline.
* Extensions registered in one module are visible everywhere. Prefix them (`eduintel_…`) to avoid clashes.
* With `n_process > 1`, components must be importable (registered at module import time) so the worker processes can rebuild the pipeline.

## How this applies to EDUINTEL

* A `Span` getter such as `_.source` gives one definition of "ruler vs ner" provenance, used by both export and evaluation.
* Keep components few and declared in `nlp/spacy_layer.py` at import time. Prefer pure functions `extract_concepts(doc)` and `extract_claims(doc, matcher)` with unit tests in `tests/unit/`.
* Do not add components that call the network or read files at run time. The Netlify build must be deterministic and offline after `pip install`.

## Sources

* spaCy usage: Processing pipelines, custom components and extension attributes: https://spacy.io/usage/processing-pipelines (Verified: 2026-12-03)
* spaCy API: Language (`component`, `factory`, `add_pipe`): https://spacy.io/api/language (Verified: 2026-12-03)
* spaCy API: Doc (`set_extension`): https://spacy.io/api/doc (Verified: 2026-12-03)
* Component and extension example run in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03). The `@Language.factory` example was also run, with `config={"modals": ["may"]}`, and returned `[may improve]` for "Tutors may improve recall."
