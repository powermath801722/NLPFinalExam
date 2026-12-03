# Build preflight and release checklist

Run before handing the build to the Netlify engineer, and after any change to `pipeline/`.

## Preflight checks the build itself must perform (fail non-zero if any fails)

| Check | How | Failure message example |
|---|---|---|
| Python major.minor is 3.13 on Netlify | `sys.version_info[:2]` (warn locally, fail on Netlify when `NETLIFY=true`) | `[build] ERROR python 3.12 found, expected 3.13 (PYTHON_VERSION)` |
| Library pins | `importlib.metadata.version("nltk")` == `3.9.4`; spaCy 3.8.x; `en_core_web_sm` 3.8.0; scikit-learn as pinned | `[build] ERROR nltk 3.9.2 != pinned 3.9.4` |
| spaCy model loadable | `spacy.load("en_core_web_sm")` | `[build] ERROR en_core_web_sm not installed (requirements.txt wheel URL)` |
| NLTK data present | `nltk.data.find("tokenizers/punkt_tab")`, `corpora/stopwords`, `sentiment/vader_lexicon` | `[build] ERROR NLTK package punkt_tab missing from NLTK_DATA=...` |
| Snapshot present and non-empty | load `data/raw/snapshot-*.json` named in the manifest | `[build] ERROR snapshot has 0 records` |
| Schemas valid | every object validated before write | `[build] ERROR records_index.json: 'year' is not of type 'integer' (record W123)` |
| Size budgets | bytes per file after write | `[build] ERROR records_index.json 2.1 MB > 1.5 MB budget` |

## Manual checks before handoff

- [ ] Clean checkout, fresh venv: `python -m venv /tmp/v && /tmp/v/bin/pip install -r requirements.txt && /tmp/v/bin/python -m pipeline.build` succeeds.
- [ ] Second run produces identical `site/data/*.json` (except `build_info.json`): `sha256sum site/data/*.json` compared.
- [ ] `grep -rn "requests\.\|urllib\|httpx\|nltk.download" nlp/ pipeline/build.py pipeline/export/` returns nothing unexpected.
- [ ] `build_info.json` shows the expected snapshot date, record count and versions.
- [ ] Total build time recorded (local, n cores) and noted in the handoff.
- [ ] `pytest -q` green with exact counts reported (nothing skipped to get green).
