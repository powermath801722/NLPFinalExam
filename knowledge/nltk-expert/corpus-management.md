# Corpus management in NLTK: LazyCorpusLoader, corpus readers, and our own abstract corpus

Owner: `nltk-expert`. Verified: 2026-12-03. NLTK 3.9.2 in `.venv`. Snippets were run on two SYNTHETIC files.

## How NLTK exposes corpora

- `nltk.corpus.stopwords`, `nltk.corpus.wordnet` and the others are `LazyCorpusLoader` objects (measured: `type(stopwords).__name__ == 'LazyCorpusLoader'`). The underlying reader is built, and the data located through `nltk.data.path`, only on first attribute access. Importing `nltk.corpus` therefore never fails for missing data. The first *use* raises `LookupError`.
- Each corpus is backed by a `CorpusReader` subclass. The corpus HOWTO documents the common interface: `fileids()`, `raw()`, `words()`, `sents()`, `paras()`, with an optional `fileids` argument to restrict the view.
- Readers return lazy "corpus views" that stream from disk, not Python lists. Wrap them in `list()` when you need random access or JSON output.

## Reading our own files: `PlaintextCorpusReader`

Signature (3.9.2):

```python
PlaintextCorpusReader(root, fileids,
    word_tokenizer=WordPunctTokenizer(), sent_tokenizer=None,
    para_block_reader=read_blankline_block, encoding='utf8')
```

```python
from nltk.corpus.reader import PlaintextCorpusReader
r = PlaintextCorpusReader("corp", r"W\d+\.txt")    # fileids may be a regex
r.fileids()            # ['W1.txt', 'W2.txt']
r.words("W1.txt")[:4]  # ['ChatGPT', 'supports', 'feedback', '.']
len(r.sents())         # 3
```

**Tokenizer mismatch (measured).** The default word tokenizer is `WordPunctTokenizer`, not `word_tokenize`:

```python
WordPunctTokenizer().tokenize("AI-based tutors didn't help (p < .05).")
# ['AI', '-', 'based', 'tutors', 'didn', "'", 't', 'help', '(', 'p', '<', '.', '05', ').']
word_tokenize("AI-based tutors didn't help (p < .05).")
# ['AI-based', 'tutors', 'did', "n't", 'help', '(', 'p', '<', '.05', ')', '.']
```

If you use `PlaintextCorpusReader`, pass `word_tokenizer=` explicitly, or the counts will not match the rest of the pipeline.

## Do we need an NLTK corpus reader at all?

Mostly no. The EDUINTEL corpus is a committed JSON snapshot (`data/raw/snapshot-YYYY-MM-DD.json`) with one record per work: `source`, `source_id`, title, the abstract reconstructed from `abstract_inverted_index`, year, and licence note. Writing one `.txt` file per abstract only to read it back through NLTK would:
- lose the record metadata (year, source, dimension labels) that `ConditionalFreqDist` needs as conditions
- add a second, divergent tokenisation path

Recommended pattern: iterate over the JSON records and tokenise each abstract once with our functions. Keep `(record_id, year, tokens)` tuples. `from_documents` and `ConditionalFreqDist` take these directly.

```python
def iter_records(snapshot):
    for rec in snapshot["records"]:
        yield rec["id"], rec["year"], tokenize_record(rec["abstract"])  # our function
```

A reader is still handy for **ad-hoc exploration** in a notebook (concordances over a folder of abstracts), and for the annotation sample if annotators work on plain text files.

## Hygiene rules for the corpus feeding NLTK

1. **Deduplicate before counting** (DOI, then normalised title + year), or duplicates inflate frequencies and collocations.
2. **Language-filter.** The 300-abstract sample contained Spanish and Italian abstracts, which surfaced as PMI collocations.
3. **Spam and boilerplate filter.** Collocations exposed advertisement text (`aiwalah com`, `link https`) from one record. Strip copyright lines ("© 2024 Elsevier") before NLP.
4. Keep **document IDs on every token stream**, so document-frequency floors and error analysis can point to records.
5. Record the snapshot date and corpus hash in every output `meta`.

## How this applies to EDUINTEL

- `pipeline/build.py` loads the committed snapshot. `nlp/nltk_layer.py` receives `(id, year, text)` and never reads a corpus folder.
- `dataset-expert` owns dedup, language and spam filtering upstream. `nltk-expert` adds an assertion that fails the build if the corpus has duplicate IDs or 0 records.
- The held-out annotation sample (`data/annotations/`) is excluded from any lexicon or pattern development reads. Keep it physically separate and check for it in tests (see `nlp-evaluator` notes).
- No corpus data or downloads at runtime. Pyodide gets only the three vendored data zips.

## Sources (Verified: 2026-12-03)

- NLTK corpus HOWTO (reader interface, corpus views): https://www.nltk.org/howto/corpus.html
- NLTK Book ch. 2 (accessing corpora, loading your own corpus with `PlaintextCorpusReader`): https://www.nltk.org/book/ch02.html
- `nltk.data` API (resource lookup): https://www.nltk.org/api/nltk.data.html
- Measurements: `exp/dl.py` and the tokenizer comparison (venv); data-quality observations from `docs/nltk-research.md` §2.6.
