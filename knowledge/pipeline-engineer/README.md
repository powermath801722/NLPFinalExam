# Knowledge base: `pipeline-engineer` (Pipeline, Build Pipeline and Static Data)

Reference notes for EDUINTEL's build-time pipeline: `python -m pipeline.build` on Netlify (Ubuntu Noble, Python 3.13), which reads the committed snapshot in `data/raw/` and writes deterministic JSON to `site/data/`.

- **Verification:** all notes were verified against official documentation, or by local tests, on **2026-12-03**.
- **Origin:** they extend `docs/netlify-architecture.md`.
- **Unverified points:** each note marks what is unverified.

| Note | One line |
|---|---|
| [netlify-build-environment.md](netlify-build-environment.md) | Noble image, `PYTHON_VERSION`/`runtime.txt`, `requirements.txt` auto-install, Bash build command, publish dir, env vars, dependency cache, atomic deploys and file limits. |
| [spacy-model-install-via-wheel-url.md](spacy-model-install-via-wheel-url.md) | Installing `en_core_web_sm` 3.8.0 from its GitHub release URL in `requirements.txt`, with a tested sha256 pin and a start-up version check. |
| [spacy-nlp-pipe-performance.md](spacy-nlp-pipe-performance.md) | `nlp.pipe` batching, `as_tuples`, disabling components and `n_process`, with a local benchmark (batching about halves the time). |
| [nltk-data-at-build-time.md](nltk-data-at-build-time.md) | `NLTK_DATA` and `nltk.downloader -d`. The downloader exits 0 even for bad packages, so verify with `nltk.data.find(paths=[DIR])`. Zip-only loading was tested. |
| [deterministic-json-export.md](deterministic-json-export.md) | `sort_keys`, compact `separators`, `ensure_ascii=False`, `allow_nan=False`, plus explicit list sorting. Tested `write_json` helper. |
| [content-hashing-and-versioning.md](content-hashing-and-versioning.md) | `hashlib.file_digest`, a tested snapshot tree hash, output hash and per-file hashes in `build_info.json`, and cache-busting. |
| [reproducible-builds-pinning-and-hashes.md](reproducible-builds-pinning-and-hashes.md) | Exact pins, transitive drift, pip hash-checking mode (all-or-nothing, tested), and `PIP_*` env vars (documented by pip, untested on Netlify). |
| [failing-loudly.md](failing-loudly.md) | `sys.exit` semantics, `set -euo pipefail` (tested), how Netlify treats a non-zero exit, and the list of fatal build conditions. |

## Key cautions

- **`python -m nltk.downloader` returned exit 0 for a nonexistent package** on nltk 3.9.2 and 3.9.4, even with `-e`. Never rely on its exit code.
- **Hashing a single line of `requirements.txt` switches pip into hash mode for every requirement.**
- **The Netlify docs give the default Python only as "3.x".** Always set `PYTHON_VERSION=3.13`.
- **Not found in the docs today:**
  - the build timeout;
  - the exact cached pip directories;
  - an explicit sentence that a non-zero exit fails the build (this comes from the official forum support guide).
