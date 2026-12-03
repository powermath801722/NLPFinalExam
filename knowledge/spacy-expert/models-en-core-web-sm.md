# English trained pipelines: en_core_web_sm 3.8.0 and the sm/md/lg/trf trade-offs

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (model meta JSON + installed `nlp.meta`)

## Where the numbers come from

The page https://spacy.io/models/en loads its model details from GitHub on the client side. In the static HTML the details show as "Unable to load model details from GitHub". The authoritative figures are in `explosion/spacy-models/meta/en_core_web_*-3.8.0.json`. For `sm` they match the installed `nlp.meta["performance"]` exactly.

## en_core_web_sm 3.8.0 (installed in `.venv`)

| Property | Value (verified) |
|---|---|
| Active pipeline | `tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner` (+ `senter` disabled) |
| Size (meta) | 12 MB. The wheel is 12,806,118 bytes (`docs/spacy-research.md`) |
| Vectors | none (0) |
| spaCy requirement | `>=3.8.0,<3.9.0` |
| Licence | MIT |
| Training sources (meta) | OntoNotes 5 (LDC2013T19); ClearNLP Constituent-to-Dependency Conversion; WordNet 3.0 |
| `tag_acc` | 0.9729 (fine-grained Penn tags) |
| `dep_uas` / `dep_las` | 0.9177 / 0.8992 |
| `sents_f` | 0.9068 |
| `ents_p` / `ents_r` / `ents_f` | 0.8430 / 0.8436 / **0.8433** |
| Published speed | 9,426 words/s (Explosion's hardware) |
| Labels | 18 NER labels, 50 tagger labels, 45 parser labels (counted from `get_pipe(...).labels`) |

Per-label NER F from `meta["performance"]["ents_per_type"]`:
GPE 0.904, NORP 0.903, MONEY 0.910, PERCENT 0.896, PERSON 0.880, DATE 0.867, CARDINAL 0.841, ORDINAL 0.820, ORG 0.805, TIME 0.732, LANGUAGE 0.690, QUANTITY 0.679, LOC 0.668, EVENT 0.406, LAW 0.417, WORK_OF_ART 0.393, FAC 0.349, **PRODUCT 0.309**.

The labels most tempting for AI-in-education text (PRODUCT for AI tools, LAW for policy) are the **weakest** in the model.

There is **no `pos_acc` key** in the 3.8.0 performance block. The keys are `dep_*`, `ents_*`, `sents_*`, `tag_acc`, `token_*` and `speed`. Do not quote a "POS accuracy" for these models.

## Family comparison (meta 3.8.0, verified)

| Model | Size | First component | ents_F | dep_LAS | tag_acc | Speed (w/s) | Vectors | Extra requirement |
|---|---|---|---|---|---|---|---|---|
| sm | 12 MB | tok2vec | 0.8433 | 0.8992 | 0.9729 | 9,426 | 0 | none |
| md | 31 MB | tok2vec | 0.8473 | 0.8998 | 0.9731 | 8,701 | 20,000 | none |
| lg | 382 MB | tok2vec | 0.8554 | 0.9021 | 0.9738 | 8,839 | 342,918 | none |
| trf | 436 MB | transformer | 0.8993 | 0.9384 | 0.9812 | 4,180 | 0 | `spacy-curated-transformers>=0.2.2,<1.0.0` (needs torch) |

How to read the comparison:

* **sm → md** gains +0.004 ents_F. md's real addition is static word vectors (`Token.vector`, `Doc.similarity`). Choose md only if EDUINTEL needs vector similarity between noun chunks.
* **lg** costs about 370 MB more for +0.012 ents_F on OntoNotes.
* **trf** is the most accurate in-domain (+0.056 ents_F, +0.039 LAS). It needs PyTorch and a 436 MB model in the build image, and its published speed is less than half of sm's.
* All four were trained and evaluated on **OntoNotes 5** (news, broadcast, web text). None of these scores describes performance on academic abstracts (see `model-limitations-domain-shift.md`).

## Loading and pinning

```python
import spacy
nlp = spacy.load("en_core_web_sm")
assert nlp.meta["version"] == "3.8.0"
print(nlp.meta["performance"]["ents_f"])        # 0.8433...
print(nlp.get_pipe("ner").labels)                # 18 OntoNotes labels
```

In `requirements.txt`, pin the wheel URL instead of running `python -m spacy download` at build time:

```
https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

## How this applies to EDUINTEL

* The architecture fixes **en_core_web_sm 3.8.0**, and this note supports that choice. The extra accuracy of md and lg on OntoNotes is too small to matter. The domain gap (custom labels, product names) is closed by the EntityRuler, not by a larger model. trf would bring torch into a Netlify build that should finish in minutes.
* Never show OntoNotes F-scores as EDUINTEL accuracy. `reports/nlp-evaluation.md` must report P/R/F1 on the held-out 60–100 abstract benchmark instead.
* `build_info.json` should record `en_core_web_sm-3.8.0` and the spaCy version, so the published numbers can be traced to a model.

## Sources

* spaCy English models page: https://spacy.io/models/en (Verified: 2026-12-03; details load dynamically)
* Model meta files:
  https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json ·
  https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_md-3.8.0.json ·
  https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_lg-3.8.0.json ·
  https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_trf-3.8.0.json (Verified: 2026-12-03, fetched and parsed)
* spaCy usage: Models: https://spacy.io/usage/models (Verified: 2026-12-03)
* OntoNotes 5 (LDC2013T19): https://catalog.ldc.upenn.edu/LDC2013T19 (cited in model meta; catalogue page not fetched in this pass)
* Installed `nlp.meta` in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
* Project research: `docs/spacy-research.md` §2.1
