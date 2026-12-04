# spaCy `nlp.pipe`: batching and performance

Verified: 2026-12-03 (spacy.io *Language processing pipelines* and *Language* API pages fetched with curl; local benchmark with spaCy 3.8.18 and en_core_web_sm 3.8.0)

## What the docs say

From *Language processing pipelines*:

- **Stream in batches.** The models are "usually more efficient if you let them work on batches of texts". `nlp.pipe` takes an iterable of texts and yields `Doc` objects, and "The batching is done internally".
- **Tips for efficient processing:**
  - process texts as a stream with `nlp.pipe` rather than one by one;
  - **only run the components you need**, using `disable` when loading or when calling `nlp.pipe`.
- **`nlp.pipe` returns a generator,** not a list.
- **`as_tuples=True`** takes `(text, context)` pairs and yields `(doc, context)`. Use it to carry record IDs alongside each text.
- **Multiprocessing** is available with `n_process`. Process start-up can add "a lot of overhead", especially with the `spawn` start method. With fewer processes, a larger `batch_size` can be faster. "The optimal batch_size setting will depend on the pipeline components, the length of your documents, the number of processes and how much memory is available."
- **`nlp.select_pipes(disable=[...])`** temporarily disables components inside a `with` block.

From the API reference for `Language.pipe`:

- Arguments: `texts`, then keyword-only `as_tuples`, `batch_size` ("The number of texts to buffer"), `disable`, `component_cfg` and `n_process` (default 1).
- Yields "Documents in the order of the original text".
- The `Language` config table lists a default `batch_size` of 1000 "for pipe and evaluate".

## Local benchmark (2026-12-03)

Setup:

- Python 3.13 venv, spaCy 3.8.18, `en_core_web_sm` 3.8.0, one CPU process.
- 1,000 synthetic texts of about 70 words each, built from one repeated education-research sentence pair.

| Run | Wall time |
|---|---|
| `batch_size=1`, all components | 11.51 s |
| `batch_size=64`, all components | 6.89 s |
| `batch_size=256`, all components | 7.05 s |
| `batch_size=256`, `disable=["parser", "lemmatizer"]` | 6.55 s |

**Readings:**

- Batching roughly halved the time compared with one-at-a-time.
- 64 and 256 performed about the same here.
- Disabling unused components saved a little more.
- Entities were identical across runs (e.g. "Kenya" ×4 in the first doc).

These are synthetic texts on one machine. **Re-measure on the real snapshot and on Netlify**, and record the timings in the build timing report.

## Rules for EDUINTEL's build

1. **One load, one stream.** Load the model once with `import en_core_web_sm` and process all abstracts with a single `nlp.pipe(..., as_tuples=True)` so record IDs travel with the docs.
2. **Disable what you do not use.**
   - The parser is needed if noun chunks or dependency relations are used. `doc.sents` also comes from the parser in `en_core_web_sm` (`senter` is disabled by default).
   - Drop the `lemmatizer` only if lemmas are unused.
   - Decide per layer and document the choice in `nlp/spacy_layer.py`.
3. **Start with `n_process=1`.** Netlify's build CPU and memory are not documented in the pages read. Multiprocessing copies the model per process and is not needed for a corpus of about 2.5k–10k abstracts. Try `n_process=2` only after measuring.
4. **Use a fixed, explicit `batch_size`** (e.g. 128) rather than relying on defaults, and record it in `build_info`. Output order is the input order, so sort the input by record ID first for deterministic output.
5. **Convert to plain data immediately.** Turn each `Doc` into small dicts (entity text, label, `ent_id_`, character offsets, sentence offsets) and drop the `Doc`, so memory stays flat.
6. **Measure:**
   - log the docs per second and the total spaCy time with `time.perf_counter()`;
   - fail the build if the corpus is empty;
   - warn if the timing grows unexpectedly.

## How this applies to EDUINTEL

- **`nlp/spacy_layer.py`:** exposes `process(records) -> Iterator[dict]`, implemented with `nlp.pipe(((r.text, r.id) for r in sorted_records), as_tuples=True, batch_size=BATCH)`.
- **EntityRuler:** the custom labels (AI_SYSTEM, EDU_TECH, RESEARCH_METHOD …) are added `before="ner"`, so they take precedence on overlapping spans.
- **`tests/benchmarks/`:** a small benchmark tracks docs/s for 500 abstracts, so regressions show up before deploy.
- **Build time budget:** the earlier estimate (well under a minute for 2,500 abstracts) still needs confirming on Netlify.

## Sources

- spaCy, Language processing pipelines (processing text, multiprocessing, disabling components): https://spacy.io/usage/processing-pipelines (Verified: 2026-12-03)
- spaCy, Language API (`Language.pipe`, config `batch_size`): https://spacy.io/api/language (Verified: 2026-12-03)
- Local benchmark script (scratch, not in repo): `/tmp/claude-0/s/026955201255/scratchpad/kb/sp_bench.py`
