# NLTK data downloads, NLTK_DATA, nltk.data.path, punkt_tab, and 3.9.x/3.10 security changes

Owner: `nltk-expert`. Verified: 2026-12-03. Local: NLTK 3.9.2. Build pin: 3.9.4. Latest on PyPI: 3.10.4.

## Downloading data

API checked on 3.9.2:

```python
nltk.download(info_or_id=None, download_dir=None, quiet=False, force=False,
              prefix='[nltk_data] ', halt_on_error=True, raise_on_error=False,
              print_error_to=sys.stderr)
```

Command line (nltk.org/data):

```
python -m nltk.downloader -d <dir> punkt_tab stopwords vader_lexicon
```

The data page says that if you use `-d` to a non-standard location, you should "be sure to set the NLTK_DATA environment variable accordingly".

## Where NLTK looks: `nltk.data.path`

`nltk.data.path` is a list searched in order. `NLTK_DATA` entries come first, followed by home and system locations.

Measured in `.venv`: `['/root/nltk_data', '<venv>/nltk_data', '<venv>/share/nltk_data', ...]`.
Measured in Pyodide 314.0.8: `['/home/pyodide/nltk_data', '/nltk_data', '/share/nltk_data', '/lib/nltk_data', '/usr/share/nltk_data', ...]`.

```python
import nltk
nltk.data.path.insert(0, "/abs/project/nlp_data/nltk_data")   # explicit, first
nltk.data.find("tokenizers/punkt_tab/english/")   # -> path, or LookupError
nltk.data.find("sentiment/vader_lexicon.zip")     # zips are read in place
```

A missing resource raises `LookupError` with a "Resource ... not found" message and download instructions. We measured this for `tokenizers/punkt` (we only have `punkt_tab`).

## The punkt to punkt_tab change

- **3.9 (2024-08-18)**: "Fix security vulnerability CVE-2024-39705 (breaking change)" and "Replace pickled models (punkt, chunker, taggers) by new pickle-free '_tab' packages" (ChangeLog).
  - The ChangeLog's contributor line for that block says "3.8.2", but the PyPI 3.8.2 release has no files (`docs/nltk-research.md` §2.2).
- **3.10.4**: requesting `punkt` now downloads `punkt_tab` (PR #3505).
- **3.10.5 (unreleased)**: `nltk.data.load()` will refuse the retired pickles with a `ValueError` that names the replacement, for example `nltk.download('punkt_tab')` then `PunktTokenizer('english')`.

## Security timeline (ChangeLog + PyPI)

| version | PyPI upload | relevant changes |
|---|---|---|
| 3.9.2 | 2025-10-01 | "Update download checksums to use SHA256 in built index" |
| 3.9.3 | 2026-02-24 (ChangeLog: 02-21) | CVE-2025-14009 secure ZIP extraction in the downloader; blocks path traversal in `nltk.data` and corpus readers |
| 3.9.4 | 2026-03-24 | Python 3.14 support; GHSA-rf74-v2fm-23pw (unbounded recursion in JSONTaggedDecoder); "Several security enhancements"; downloader falls back to md5 if sha256 is missing |
| 3.10.0 | 2026-07-08 (ChangeLog: 06-11) | enforces the stricter `nltk.pathsec` policy by default; hardens resource loading against path traversal and SSRF/DNS-rebinding; blocks XML entity expansion |
| 3.10.4 | 2026-10-21 (ChangeLog: 10-20) | one sandbox for all file, archive, URL and tool access (details below) |

3.10.4 details:
- Resources are read only inside `nltk.data.path` roots. Roots writable by other accounts are skipped with a warning.
- The downloader "refuses a proxied fetch unless `NLTK_ALLOW_PROXIED_URLOPEN`" is set.
- Pickles load as plain data only.
- Every regex goes through `nltk.redos`, including `RegexpTokenizer` patterns.
- Errors start with "Security Violation".

PyPI: latest is 3.10.4; `requires_python >= 3.10`; runtime deps `defusedxml, click, joblib, regex>=2021.8.3, tqdm`. The nltk.org news page still lists 3.9.2 as the newest release, so use PyPI and the ChangeLog.

## Reproducibility rules

1. NLTK data packages are **not versioned with the library**. `nltk.download` installs whatever the index currently serves. Pinning `nltk==3.9.4` does not pin `stopwords` or `vader_lexicon`.
2. Therefore vendor or checksum the zips we use. Keep a `SHA256SUMS` file and fail the build on a mismatch.
3. Set `NLTK_DATA` to a project-local directory **and** insert it into `nltk.data.path` in code. Never rely on `~/nltk_data`.
4. Under 3.10.x, `/tmp` is not a data root and proxied downloads are refused by default. Re-test the build before moving past 3.9.4.
5. `nltk.download()` fails in Pyodide (measured: `RuntimeError: TLS not supported in this environment`). See `pyodide-compatibility.md`.

## How this applies to EDUINTEL

- `nlp/nltk_layer.py::setup_nltk_data(data_dir)` sets `nltk.data.path[0]`, verifies the SHA-256 of each vendored zip, and raises if anything is missing. The build must fail loudly, not download silently.
- `netlify.toml` `[build.environment]` sets `NLTK_DATA` to the repo-local directory. The same zips (English `punkt_tab` only, `stopwords`, `vader_lexicon`) are copied to `site/nltk_data/`.
- `site/data/build_info.json` records `nltk.__version__`, the data checksums and the Pyodide version.
- Upgrading to 3.10.x is a deliberate task. Pyodide 314.0.8 ships 3.9.4, so upgrading the build alone would break build/browser parity.

## Sources (Verified: 2026-12-03)

- NLTK data installation: https://www.nltk.org/data.html
- `nltk.data` API: https://www.nltk.org/api/nltk.data.html
- `nltk.downloader` API: https://www.nltk.org/api/nltk.downloader.html
- NLTK ChangeLog: https://github.com/nltk/nltk/blob/develop/ChangeLog
- PyPI JSON (versions, upload dates, requires_dist): https://pypi.org/pypi/nltk/json ; project page https://pypi.org/project/nltk/
- NLTK news page (lags): https://www.nltk.org/news.html
- Measurements: `exp/dl.py` (venv), `pyo/kbtest.mjs` (Pyodide default path).
