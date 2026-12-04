# NLTK data at build time (`NLTK_DATA`, `python -m nltk.downloader -d`)

Verified: 2026-12-03 (nltk.org/data.html fetched with curl; downloader behaviour tested locally with nltk 3.9.2 and nltk 3.9.4 in a Python 3.13 venv; not tested on Netlify)

## What the NLTK docs say

From *Installing NLTK Data* (nltk.org/data.html):

- **Download location.** The downloader looks for an existing `nltk_data` directory. If there is none, it tries to create one centrally, or otherwise in the user's filespace.
  - The recommended Unix system location is `/usr/share/nltk_data`.
  - "You can use the -d flag to specify a different location (but if you do this, be sure to set the NLTK_DATA environment variable accordingly)."
- **Command-line form:** `python -m nltk.downloader all`, or a central install with `sudo python -m nltk.downloader -d /usr/local/share/nltk_data all`.
- **Manual install:**
  - download individual packages from https://www.nltk.org/nltk_data/;
  - each package zip lives under `https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/<subdir>/<name>.zip`; for example, `corpora/brown.zip` "is to be unzipped to nltk_data/corpora/brown";
  - then point `NLTK_DATA` at the top-level folder.

Options from `python -m nltk.downloader --help` (nltk 3.9.4):

- `-d DIR` (download directory);
- `-q` (quiet);
- `-f` (force);
- `-e` / `--exit-on-error`;
- `-u URL` (alternative index URL).

## Tested behaviour (2026-12-03): the downloader does NOT fail loudly

| Command | nltk 3.9.2 | nltk 3.9.4 |
|---|---|---|
| `python -m nltk.downloader -q -d ./nd stopwords vader_lexicon punkt_tab` | exit 0 | exit 0. Creates `corpora/stopwords.zip` (+ unzipped), `sentiment/vader_lexicon.zip`, `tokenizers/punkt_tab.zip` (+ unzipped) |
| `... -e -q -d DIR no_such_package </dev/null` | **exit 0** | **exit 0** |
| `... -q -d DIR no_such_package </dev/null` (no `-e`) | prompts "Retry? [n/y/e]", exit 1 only via `EOFError` | **exit 0** |

- **The exit code cannot be trusted.** A misspelt package name, or a network failure reported as an error message, can leave the build "green" without the data. Even `-e` did not change the exit code in our test.
- **The default search path gives false positives.** `nltk.data.find("sentiment/vader_lexicon.zip")` found the lexicon in `~/nltk_data` even though it was missing from the target directory. Passing `paths=[DIR]` made it correctly raise `LookupError`.
- **Harmless warning.** The downloader prints a `RuntimeWarning` from `runpy` about `nltk.downloader` already being in `sys.modules`.

## Verifying with `nltk.data.find` (tested pattern)

```python
from pathlib import Path
import nltk

REQUIRED = ["corpora/stopwords/", "sentiment/vader_lexicon.zip", "tokenizers/punkt_tab/english/"]

def require_nltk_data(root: Path) -> None:
    missing = []
    for res in REQUIRED:
        try:
            nltk.data.find(res, paths=[str(root)])   # search ONLY our directory
        except LookupError:
            missing.append(res)
    if missing:
        raise SystemExit(f"NLTK data missing in {root}: {missing}")
```

With `NLTK_DATA=./nd` set before Python started:

- `nltk.data.path[0]` was `./nd`;
- `stopwords.words("english")` had 198 entries;
- `SentimentIntensityAnalyzer().polarity_scores("good results")["compound"]` was 0.4404.

Resource names were tested on 2026-12-03 with nltk 3.9.4 against a directory holding **only the three zips** (no unzipped folders):

- **Found:**
  - `corpora/stopwords/` (trailing slash) → resolved inside `stopwords.zip`;
  - `corpora/stopwords/english`;
  - `corpora/stopwords.zip`;
  - `sentiment/vader_lexicon.zip`;
  - `tokenizers/punkt_tab/english/`.
- **Raised `LookupError`:** `corpora/stopwords` **without** the trailing slash. Use the slash form or the `.zip` form in checks.
- **Loading worked from the zips alone** (with `NLTK_DATA` set and `HOME` pointed at a nonexistent directory):
  - `stopwords.words("english")` → 198 words;
  - `sent_tokenize("Results improved, e.g. scores rose. Dr. Smith agreed.")` → `['Results improved, e.g.', 'scores rose.', 'Dr. Smith agreed.']`;
  - the VADER compound for "good results" → 0.4404.

## Two strategies for EDUINTEL

**A. Commit the zips (preferred; no network at build).**

- Download once on a developer machine with `-d nltk_data`.
- Commit only the needed zips (`stopwords`, `vader_lexicon`, `punkt_tab`) in the same layout, for example `site/nltk_data/corpora/stopwords.zip`. The browser worker needs these zips anyway.
- The build sets `NLTK_DATA` to that directory. Zip-only loading of all three resources was tested locally (see above), so the unzipped copies are not needed.
- Record each zip's sha256 in `build_info` and check it at build start.

**B. Download in the build script.**

- Run `python -m nltk.downloader -q -d "$NLTK_DATA" stopwords vader_lexicon punkt_tab`.
- Then **always** run `require_nltk_data` with `paths=[...]`, because the downloader's exit status proved meaningless.
- This adds a network dependency on raw.githubusercontent.com. It conflicts with the CLAUDE.md rule of "no network access inside `pipeline.build`" unless it runs before, and outside, `pipeline.build`.

## How this applies to EDUINTEL

- **Strategy A is the safest default.** It keeps `pipeline.build` offline and keeps build and browser parity: the same zips are used by NLTK at build time and by Pyodide in the browser.
- **`pipeline/build.py`:** the first step calls `require_nltk_data(Path(os.environ["NLTK_DATA"]))`.
  - A missing variable (`KeyError`) is caught and turned into a clear `SystemExit` message.
  - Every resource search uses an explicit `paths=` list, so a developer's `~/nltk_data` can never mask a gap.
- **`netlify.toml` / build script:** export `NLTK_DATA` to an absolute path inside the repo checkout before `python -m pipeline.build`.
- **`build_info.json`:**
  - `nltk.__version__` (3.9.4);
  - the list of resources;
  - their hashes.
- **Tests:** a pytest case runs `require_nltk_data` against an empty temp directory and asserts that it raises `SystemExit`.

## Sources

- NLTK, Installing NLTK Data: https://www.nltk.org/data.html (Verified: 2026-12-03)
- NLTK data index: https://www.nltk.org/nltk_data/ (Verified: 2026-12-03)
- NLTK `nltk.data` API (`find`, `path`): https://www.nltk.org/api/nltk.data.html (Verified: 2026-12-03)
- Local tests with nltk 3.9.2 and 3.9.4 (`python -m nltk.downloader --help`, exit-code checks), 2026-12-03. Scratch only, not in repo.
