# Installing the spaCy model from a wheel URL in `requirements.txt`

Verified: 2026-12-03 (spacy.io/usage/models fetched with curl; wheel downloaded and hash-checked with pip 26.2.2 locally)

## What spaCy's docs recommend

From *Models & Languages* (spacy.io/usage/models):

- **Trained pipelines are Python packages.** They are "versioned and can be defined as a dependency in your requirements.txt".
- **Use pip with a direct link in automated processes.** "If you need to download pipeline packages as part of an automated process, we recommend using pip with a direct link, instead of relying on spaCy's download command."
- **The downloads live on GitHub Releases.** "Pretrained pipeline distributions are hosted on Github Releases". `spacy info <name> --url` prints the URL compatible with the installed spaCy, and needs internet access.
- **The docs' own `requirements.txt` example** (written for spaCy 3.7.x):

  ```
  spacy>=3.0.0,<4.0.0
  en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
  ```

- **Versioning:** "All pipeline packages are versioned and specify their spaCy dependency".
- **Loading:** native import (`import en_core_web_sm; nlp = en_core_web_sm.load()`) is recommended for larger code bases. A missing package then raises `ImportError` immediately, instead of failing "somewhere down the line". Each package exposes `__version__`, and `nlp.meta["version"]` gives the pipeline version.

## EDUINTEL's pinned lines

```
spacy==3.8.18
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

The local venv (Python 3.13) runs spaCy 3.8.18 with `en_core_web_sm` 3.8.0. `nlp.meta["version"]` = `3.8.0`, and the pipe names are `['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'ner']`, checked on 2026-12-03.

## Pinning the wheel by hash (tested)

On 2026-12-03 the release asset `en_core_web_sm-3.8.0-py3-none-any.whl` was downloaded, and `pip hash` gave:

```
--hash=sha256:1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85
```

Two dry-run installs with pip 26.2.2 (`pip install --dry-run --no-deps -r req.txt`) tested the line:

- `en_core_web_sm @ <url> --hash=sha256:1932…fb85` → exit **0**.
- The same line with an all-zero hash → exit **1**, with `THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE` plus the expected and actual hashes.

**Caveat:** adding a `--hash` to *any* line switches pip into hash-checking mode for the whole file. Every requirement and every transitive dependency must then be pinned and hashed (see `reproducible-builds-pinning-and-hashes.md`). Without `--no-deps` this means hashing spaCy's whole dependency tree.

## Practical notes

- **Model and library versions must match.** `en_core_web_sm` 3.8.0 declares its spaCy dependency, so pip will refuse or replace an incompatible spaCy. Upgrade both together.
- **Do not use `python -m spacy download` on Netlify.** It looks up compatibility online and installs outside `requirements.txt`, so it is less reproducible.
- **Size:** the 3.8.0 wheel is about 12.8 MB (12,806,118 B measured in the earlier research). The download is cheap. Whether pip's cache on Netlify keeps it between builds is **unverified**.
- **Check the model when the build starts:**

  ```python
  import en_core_web_sm, spacy
  nlp = en_core_web_sm.load()
  assert nlp.meta["version"] == "3.8.0", nlp.meta["version"]
  assert "ner" in nlp.pipe_names
  ```

## How this applies to EDUINTEL

- **`requirements.txt`** (repo root, auto-installed by Netlify) contains the two lines above plus the `nltk==3.9.4` and scikit-learn pins. Optionally add the verified `--hash`, but only if the whole file is fully hashed.
- **`nlp/spacy_layer.py`:**
  - loads via `import en_core_web_sm`, so a missing model fails the build at once;
  - adds the EntityRuler `before="ner"` with `phrase_matcher_attr="LOWER"`;
  - records `spacy.__version__` and `nlp.meta["version"]` in `build_info`.
- **When bumping spaCy:** update the wheel URL and its hash, re-run the benchmark, and re-export `site/data/entity_patterns.json`.

## Sources

- spaCy, Models & Languages (installation via pip, pipeline URLs, production use): https://spacy.io/usage/models (Verified: 2026-12-03)
- spaCy models release asset: https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl (downloaded and hashed: 2026-12-03)
- pip, Secure installs (hash-checking mode): https://pip.pypa.io/en/stable/topics/secure-installs/ (Verified: 2026-12-03)
