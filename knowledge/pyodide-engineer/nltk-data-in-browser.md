# NLTK data in the browser: packaging, mounting, verifying

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

Owner: `pyodide-engineer` (with `nltk-expert`). Verified: 2026-12-03. Pyodide 314.0.8 with NLTK 3.9.4.

## The constraint

`nltk.download()` does **not** work in Pyodide:
- measured `RuntimeError: TLS not supported in this environment`, in both Node and headless Chromium
- see `pyfetch-and-networking.md`

NLTK finds data only through `nltk.data.path`. We therefore ship the data as static files and put them into the Emscripten FS before importing anything that needs them.

## What to ship

| resource | used by | form in `site/nltk_data/v1/` | size |
|---|---|---|---:|
| `sentiment/vader_lexicon.zip` | `SentimentIntensityAnalyzer()` | original zip, written as a file | 90,486 B |
| `tokenizers/punkt_tab/english/` | `sent_tokenize`, `word_tokenize`, `PunktTokenizer` | repacked English-only zip | 103,188 B |
| `corpora/stopwords/english` | `stopwords.words("english")` | repacked English-only zip | 1,213 B |
| our lexicons (`stoplists-v1.json`, `eduintel-hedge-v1.json`, `vader-neutralise-v1.json`) | `live_nltk.py` | JSON, fetched and passed in | small |

Sizes are from `docs/netlify-architecture.md` §2.4. Not shipped: WordNet and the full multi-language `punkt_tab` (4.3 MB).

## How NLTK locates each resource (3.9.x)

- VADER's default `lexicon_file` is `sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt`. NLTK reads **inside the zip**, so write the zip unchanged to `<root>/sentiment/vader_lexicon.zip`.
- `PunktTokenizer("english")` loads `tokenizers/punkt_tab/english/` (a directory of tab files). Unpack it.
- The stopwords reader looks for `corpora/stopwords/english`. Unpack it.
- Pyodide's default `nltk.data.path` already includes `/home/pyodide/nltk_data` and `/nltk_data` (measured in Node). We still `insert(0, "/nltk_data")` explicitly.

## Mounting (tested in Chromium and Node)

```js
async function installNltkData(py, base = "/nltk_data/v1/") {
  const get = async (name) => {
    const r = await fetch(base + name);
    if (!r.ok) throw new Error(`NLTK data ${name}: HTTP ${r.status}`);
    return new Uint8Array(await r.arrayBuffer());
  };
  py.FS.mkdirTree("/nltk_data/sentiment");
  py.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", await get("vader_lexicon.zip"));
  py.unpackArchive(await get("punkt_tab_en.zip"), "zip", { extractDir: "/nltk_data" });
  py.unpackArchive(await get("stopwords_en.zip"), "zip", { extractDir: "/nltk_data" });
  await py.runPythonAsync(`
import nltk
nltk.data.path.insert(0, "/nltk_data")
for res in ("tokenizers/punkt_tab/english/", "corpora/stopwords/english",
            "sentiment/vader_lexicon.zip"):
    nltk.data.find(res)          # LookupError here = packaging bug, fail fast
`);
}
```

Result in Node (this session): `os.listdir('/nltk_data')` gave `['corpora', 'sentiment', 'tokenizers']`, 198 stopwords, and VADER −0.1027 on "No significant differences were found." (identical to the `.venv` value).

## Repacking at build time (Python, `pipeline/export`)

```python
import zipfile, pathlib, hashlib
def repack(src_root: pathlib.Path, rel_dir: str, out: pathlib.Path) -> str:
    """Zip src_root/rel_dir keeping the 'tokenizers/punkt_tab/english/...' prefix."""
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((src_root / rel_dir).rglob("*")):
            if p.is_file():
                zi = zipfile.ZipInfo(str(p.relative_to(src_root)), date_time=(1980, 1, 1, 0, 0, 0))
                z.writestr(zi, p.read_bytes(), zipfile.ZIP_DEFLATED)
    return hashlib.sha256(out.read_bytes()).hexdigest()
```

- Fixed timestamps and sorted entries make the zip byte-for-byte reproducible.
- The returned SHA-256 goes into `site/nltk_data/v1/SHA256SUMS` and `build_info.json`.
- Tested 2026-12-04 on `~/nltk_data/tokenizers/punkt_tab/english`: two runs gave identical SHA-256 hashes. The zip was 100,822 B, and its entries start with `tokenizers/punkt_tab/english/`. Our zip is smaller than the 103,188 B one used in the browser test, which was packed differently. Add the check to `tests/unit/`.

## Integrity in the browser

Optionally compute the SHA-256 in the worker with `crypto.subtle.digest("SHA-256", buf)` and compare it to `SHA256SUMS` before mounting. This protects against a stale cached file after a redeploy. Versioned paths (`/v1/`) protect against the same thing more simply.

## Parity with the build

- The build reads the **same** data files (vendored with checksums; see `knowledge/nltk-expert/nltk-data-and-security.md`) and the same lexicon JSONs.
- NLTK versions match (3.9.4). A parity test runs fixed abstracts through both paths and diffs the JSON.
- The data is not versioned by NLTK releases. If someone re-downloads `stopwords` and it changes, the checksum check fails the build, so the drift is caught.

## How this applies to EDUINTEL

- `pipeline/export` writes `site/nltk_data/v1/{vader_lexicon.zip, punkt_tab_en.zip, stopwords_en.zip, SHA256SUMS}`.
- `site/js/pyodide-worker.mjs` calls `installNltkData()` before defining `analyze`.
- Headers: `/nltk_data/*` is served with long-lived `immutable` caching, which is safe only because the path is versioned.
- Tests: the browser test asserts the three `nltk.data.find` calls succeed. A unit test asserts the zips contain the right internal prefixes.

## Sources (Verified: 2026-12-03)

- Pyodide file system and `unpackArchive`: https://pyodide.org/en/stable/usage/file-system.html ; https://pyodide.org/en/stable/usage/api/js-api.html
- NLTK data installation (`NLTK_DATA`, directory layout): https://www.nltk.org/data.html
- NLTK VADER API (default `lexicon_file`): https://www.nltk.org/api/nltk.sentiment.vader.html
- MDN `SubtleCrypto.digest()`: https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/digest (not fetched in this session; a standard API cited by name only)
- Measurements: `docs/netlify-architecture.md` §2.4–2.5; `pyo/kbtest.mjs` (this session).
