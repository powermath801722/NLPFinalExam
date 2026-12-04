# The virtual file system: `pyodide.FS`, `writeFile`, `unpackArchive`, MEMFS

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Owner: `pyodide-engineer`. Verified: 2026-12-03. Pyodide 314.0.8.

## What the docs say

- `pyodide.FS` is "an alias to the Emscripten File System API" (JS API page).
- "The default file system used in Pyodide is MEMFS, which is a virtual in-memory file system. The data stored in MEMFS will be lost when the page is reloaded" ("Dealing with the file system").
- Other Emscripten file systems are available as `FS.filesystems`: IDBFS, NODEFS, PROXYFS, WORKERFS. "Only the default MEMFS is guaranteed to work in all runtime settings" (JS API).
- IDBFS can be mounted for persistence. `pyodide.mountNativeFS` (Chrome only) mounts a real directory.
- Python's `open`, `pathlib` and NLTK's `nltk.data` see the same tree.

### Write and read (docs examples)

```js
pyodide.FS.writeFile("/hello.txt", "hello world!", { encoding: "utf8" });
pyodide.FS.readFile("/hello.txt", { encoding: "utf8" });
pyodide.FS.mkdirTree("/nltk_data/sentiment");      // like mkdir -p
```

### `pyodide.unpackArchive(buffer, format, options)`

- `buffer`: an `ArrayBuffer` or `TypedArray`.
- `format`: one of the `shutil.unpack_archive()` formats, by default `'bztar'`, `'gztar'`, `'tar'`, `'zip'`, `'wheel'`, with synonyms such as `'tgz'`.
- `options.extractDir`: the target directory. It "Defaults to the working directory".

### Python-side alternative

`pyodide.http.pyfetch(url)` returns a `FetchResponse`. Its `await resp.unpack_archive(extract_dir=..., format=...)` passes the arguments "directly on to `shutil.unpack_archive()`" (see `pyfetch-and-networking.md`).

## Measured layout for NLTK (Node 22, 2026-12-03; same pattern in Chromium, `docs/netlify-architecture.md` §2.5)

```js
py.FS.mkdirTree("/nltk_data/sentiment");
py.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", new Uint8Array(vaderBuf)); // kept zipped
py.unpackArchive(punktEnBuf, "zip", { extractDir: "/nltk_data" });   // -> /nltk_data/tokenizers/punkt_tab/english/...
py.unpackArchive(stopwordsEnBuf, "zip", { extractDir: "/nltk_data" });// -> /nltk_data/corpora/stopwords/english
```

- Result of `os.listdir("/nltk_data")`: `['corpora', 'sentiment', 'tokenizers']`.
- NLTK reads `vader_lexicon.zip` in place, because its default `lexicon_file` is `sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt`. `punkt_tab` and `stopwords` were unpacked, and that worked.
- The zips must contain the NLTK directory prefix (`tokenizers/punkt_tab/english/...`, `corpora/stopwords/english`). Otherwise `extractDir` must point one level deeper. Check this when repacking.
- **Gotcha (Node only):** `unpackArchive(fs.readFileSync(...))` failed with `RuntimeError: Unknown typed array type 'Buffer'`. Wrapping in `new Uint8Array(...)` fixed it. In browsers, `await resp.arrayBuffer()` is accepted (it worked in the Chromium test).

## Memory implications

MEMFS files live in the wasm heap (that is what "in-memory" means here), so every unpacked byte costs memory for the life of the worker. That is why we:
- ship **English-only** `punkt_tab` (103,188 B zipped, versus 4,319,076 B for all languages; `docs/netlify-architecture.md`)
- keep `vader_lexicon` zipped (90,486 B)

## Persistence: should we cache data in IDBFS?

Not needed. The zips are served from our own origin with long-lived, versioned cache headers, so the browser HTTP cache already avoids re-downloads. IDBFS adds sync calls (`FS.syncfs`) and failure modes for about 200 KB. Keep MEMFS.

## Privacy

User-pasted text is passed to Python as a string argument. It is **never** written to IDBFS or any persistent store. MEMFS disappears with the worker.

## How this applies to EDUINTEL

- `site/js/pyodide-worker.mjs` has one `installNltkData()` step. It fetches `/nltk_data/v1/{punkt_tab_en,stopwords_en,vader_lexicon}.zip`, does `mkdirTree` + `unpackArchive`/`writeFile`, and then runs `nltk.data.path.insert(0, "/nltk_data")`.
- The build (`pipeline/export`) repacks the zips with the right internal prefixes and writes `SHA256SUMS`. A browser test asserts the files exist in the FS (`os.path.exists`) before the first analysis.
- No IDBFS and no native FS mounts.

## Sources (Verified: 2026-12-03)

- Dealing with the file system: https://pyodide.org/en/stable/usage/file-system.html
- JS API (`pyodide.FS`, `unpackArchive`, `mountNativeFS`): https://pyodide.org/en/stable/usage/api/js-api.html
- Accessing files quick reference: https://pyodide.org/en/stable/usage/accessing-files.html
- `pyodide.http.FetchResponse.unpack_archive`: https://pyodide.org/en/stable/usage/api/python-api/http.html
- Measurements: `pyo/kbtest.mjs` (this session); sizes from `docs/netlify-architecture.md` §2.4.
