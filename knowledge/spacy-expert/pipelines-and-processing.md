# Pipelines and processing: `Language`, `nlp.pipe`, disable/exclude, `select_pipes`

**Owner:** Syntax (`spacy-expert`) · **Skill:** `spacy-pipeline-engineering` · **Verified:** 2026-12-03 against spaCy 3.8.18 in `.venv` and spacy.io

## What the documentation says

A loaded pipeline is a `Language` object (`nlp`). Calling `nlp(text)` tokenizes the text and then runs each component in `nlp.pipe_names` in order. For `en_core_web_sm` 3.8.0 the active order is `['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'ner']`. A seventh component, `senter`, ships disabled (`nlp.disabled == ['senter']`, `nlp.component_names` lists all seven).

Signatures checked with `inspect.signature` in the project venv:

```python
spacy.load(name, *, vocab=True, disable=[], enable=[], exclude=[], config={}) -> Language
Language.pipe(self, texts, *, as_tuples=False, batch_size=None, disable=[],
              component_cfg=None, n_process=1)
Language.select_pipes(self, *, disable=None, enable=None) -> DisabledPipes
Language.add_pipe(self, factory_name, name=None, *, before=None, after=None,
                  first=None, last=None, source=None, config={}, raw_config=None, validate=True)
```

### `nlp.pipe` for corpora

* `nlp.pipe` streams documents and processes them in batches. It is much faster than calling `nlp()` in a loop.
* `batch_size`: the API docs describe it as "The number of texts to buffer". If it is `None`, the pipeline's own default is used. `Language.batch_size` is documented as "Default batch size for pipe and evaluate. Defaults to 1000", but the `en_core_web_sm` config sets **256** (measured: `nlp.batch_size == 256`).
* `as_tuples=True` takes `(text, context)` pairs and yields `(doc, context)`. Use it to carry the record id through the pipeline.
* `n_process`: the processing-pipelines guide says multiprocessing "can add a lot of overhead". On macOS and Windows the `spawn` start method copies model data into each process, which is slow for larger models. On the 4-vCPU container, `n_process=2` gave about 1.5× throughput (`docs/spacy-research.md` §2.11). Scripts that use `n_process > 1` must protect their entry point with `if __name__ == "__main__":`.

### Disable vs exclude (spaCy v3 semantics)

The guide makes the distinction explicit:

* **Disable**: the component "will be loaded with the pipeline, but it will be disabled by default and not run". You can turn it back on with `nlp.enable_pipe(name)`.
* **Exclude**: the component is not loaded, and "there will be no reference to the excluded component."
* `nlp.select_pipes(disable=[...])` or `select_pipes(enable=[...])` is a context manager that switches components off for a block and restores them "automatically" at the end of it.

Verified in the venv:

```python
nlp = spacy.load("en_core_web_sm", disable=["ner"])
nlp.pipe_names   # [..., 'lemmatizer']   nlp.disabled -> ['senter', 'ner']
nlp = spacy.load("en_core_web_sm", exclude=["ner"])
nlp.disabled     # ['senter']  (ner is gone entirely)
with nlp.select_pipes(disable=["ner"]):
    ...          # ner is skipped only inside this block
```

### Component dependencies (what breaks if you disable something)

* `parser` provides `token.dep_`, `token.head`, `doc.sents` (the parser sets sentence boundaries) and `doc.noun_chunks`.
* `lemmatizer` is in **rule** mode and needs POS from `tagger` + `attribute_ruler`. If you disable the tagger, the lemmas degrade.
* `ner` and `entity_ruler` produce `doc.ents`.
* With `exclude=["parser"]` you can turn on `senter` for sentences only. The docs note that senter recall "is typically slightly lower than for the parser". On our abbreviation-heavy test paragraph, senter split wrongly after "6 mo." and "e.g.", while the parser did not (`docs/spacy-research.md` §2.9).

## Recommended build pattern

```python
import spacy

def load_pipeline(patterns_path):
    nlp = spacy.load("en_core_web_sm")              # keep parser: sents, deps, chunks
    ruler = nlp.add_pipe("entity_ruler", before="ner",
                         config={"phrase_matcher_attr": "LOWER", "validate": True})
    ruler.from_disk(patterns_path)
    return nlp

def annotate(records, nlp, batch_size=64, n_process=1):
    stream = ((r["abstract"], r["id"]) for r in records)
    for doc, rec_id in nlp.pipe(stream, as_tuples=True,
                                batch_size=batch_size, n_process=n_process):
        yield rec_id, doc_to_json(doc)              # never keep 2,500 Docs in memory
```

Measured cost on this machine (`docs/spacy-research.md` §2.11): the full sm pipeline ran at about 63–77 docs/s on synthetic 212-word abstracts, which is about 32–40 s for 2,500 abstracts. With the ruler added it was about 64–68 docs/s. Run-to-run variance was about ±15%.

## Pitfalls

* Throughput figures came from synthetic text in this container. Netlify build hardware is unmeasured, so budget 1–2 minutes.
* Do not disable the parser "for speed" without checking what reads it downstream. Sentence offsets, noun chunks and claim triples all depend on it.
* `n_process > 1` adds start-up overhead and can make a short build slower. Benchmark before you enable it.
* Store plain-JSON results inside the loop. Holding every `Doc` in memory is unnecessary.

## How this applies to EDUINTEL

* `nlp/spacy_layer.py` should expose `load_pipeline()` and a generator built on `nlp.pipe(..., as_tuples=True)`, so each record id travels with its `Doc` into `pipeline/export`.
* Keep the parser enabled. EDUINTEL's canonical sentence offsets (consumed by the NLTK layer and by the browser) come from parser sentences. Do not use senter or Punkt.
* Stamp `spacy.__version__`, `nlp.meta["name"]`/`["version"]` and the pipe names into `site/data/build_info.json`. Fail the build loudly if `en_core_web_sm` is missing.
* Python runs only at Netlify build time, so none of this code may run in the browser. spaCy is not available in Pyodide.

## Sources

* spaCy usage: Processing pipelines (multiprocessing, disabling/excluding, `select_pipes`): https://spacy.io/usage/processing-pipelines (Verified: 2026-12-03)
* spaCy API: `Language` (`pipe`, `batch_size`, `add_pipe`, `select_pipes`): https://spacy.io/api/language (Verified: 2026-12-03)
* spaCy usage: Linguistic features (senter vs parser): https://spacy.io/usage/linguistic-features (Verified: 2026-12-03)
* Signatures and pipe names: `inspect.signature` and `nlp.pipe_names` run in `/home/user/NLPFinalExam/.venv` (spaCy 3.8.18, en_core_web_sm 3.8.0) (Verified: 2026-12-03)
* Project measurements: `docs/spacy-research.md` §2.9, §2.11
