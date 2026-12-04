# Reproducible builds: pinning, pip hash-checking mode, `PIP_*` variables

Verified: 2026-12-03 (pip 26.3 docs *Secure installs* and *Configuration* read via Firecrawl; hash behaviour tested locally with pip 26.2.2)

## What "reproducible" means here

- **The goal:** the same commit, the same snapshot in `data/raw/`, and the same dependency versions produce byte-identical `site/data/` output (see `deterministic-json-export.md` and `content-hashing-and-versioning.md`).
- **This note covers the dependency half:** making `pip install -r requirements.txt` on Netlify install exactly what was tested locally.

## Pinning

- **Pin every top-level requirement with `==`, or a URL for the spaCy model.** EDUINTEL's architecture already fixes:
  - `nltk==3.9.4`;
  - spaCy 3.8.x (pin the exact patch, e.g. `spacy==3.8.18`, as tested locally);
  - the `en_core_web_sm` 3.8.0 wheel URL;
  - scikit-learn (pin the exact version that was tested).
- **Ranges are not enough.** A range such as `spacy>=3.8,<3.9` lets a new patch release change the output.
- **Transitive dependencies** (numpy, thinc, srsly, pydantic, regex, joblib …) are not pinned by top-level pins. There are two options:
  1. **Lock file.** Generate a fully pinned file from a clean venv, with `pip freeze`, or with `pip-compile` from pip-tools if adopted, and commit it as `requirements.txt`. pip's *Repeatable installs* page compares these strategies. It was read on 2026-12-03 as an index entry, not in full.
  2. **Top-level pins only.** Accept transitive drift, and detect it by recording `pip freeze` output in `build_info.json` on every build.
- **Netlify's cache.** The dependency cache can keep old versions when requirements still match ("isn't guaranteed" to upgrade), which is another reason to pin exactly (see `netlify-build-environment.md`).

## pip hash-checking mode (pip 26.3 docs)

- **Purpose.** It "uses local hashes, embedded in a requirements.txt file, to protect against remote tampering and network issues". Hashes are given with the per-requirement option `--hash`.
- **All or nothing.** "Specifying `--hash` against *any* requirement will activate this mode globally."
- **In this mode:**
  - hashes are required for **all** requirements;
  - hashes are required for **all dependencies**, and an unlisted dependency "will result in an error";
  - requirements must be pinned "either to a URL, filesystem path or using `==`".
- **Forcing it.** `--require-hashes` forces the mode, which is "useful in deploy scripts". It also shows the hashes of fetched packages, which helps bootstrap the list.
- **Turning off automatic enforcement.** `--no-require-hashes` (added in 26.2) verifies hashes only where they are given.
- **Algorithms.**
  - sha256 is recommended;
  - md5, sha1 and sha224 are excluded "to avoid giving a false sense of security";
  - multiple `--hash` options per line are allowed, for example one per platform wheel.
- **PyPI's own URL hashes** (`#sha256=` fragments) guard against corruption only. They do **not** satisfy `--require-hashes`.
- **Local wheel cache.** Since pip 23.1 it is also used in hash-checking mode, verified against the original sdist hashes.

## Tested (2026-12-03, pip 26.2.2)

- **Correct hash:** `en_core_web_sm @ https://github.com/.../en_core_web_sm-3.8.0-py3-none-any.whl --hash=sha256:1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85` with `pip install --dry-run --no-deps -r` → exit 0.
- **Wrong hash:** → exit 1, with "THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE".

So a tampered or replaced wheel fails the install, and therefore the Netlify build, loudly.

## Can Netlify's `pip install` be given flags?

- **Netlify:** no `PIP_FLAGS` variable is documented. Netlify documents only `NPM_FLAGS`, `YARN_FLAGS`, `PNPM_FLAGS` and `BUN_FLAGS`.
- **pip itself:** pip's *Configuration* page says "Pip's command line options can be set with environment variables using the format `PIP_<UPPER_LONG_NAME>`". Command-line options override environment variables, which override config files.
- **So in principle** `PIP_REQUIRE_HASHES=1` set as a Netlify build environment variable would apply to Netlify's install step.
- **This was not tested on Netlify.** Netlify's exact pip invocation is not documented beyond "running `pip install`".
- **Simpler and verifiable:** put the `--hash` options in `requirements.txt` itself. Any `--hash` activates the mode, with no flags needed.

## Recommended path for EDUINTEL

1. **Now (low cost):**
   - exact `==` pins for all top-level packages plus the model URL;
   - the CI/build script prints `pip freeze`, which goes into `build_info.json` as `python_packages`;
   - `pipeline.build` asserts the critical versions at start-up (nltk 3.9.4, spaCy 3.8.x, model 3.8.0, Python 3.13).
2. **Hardening (optional):**
   - generate a fully pinned, fully hashed `requirements.txt`, e.g. `pip-compile --generate-hashes`, then verify locally with `pip install --require-hashes -r requirements.txt` in a clean Python 3.13 venv;
   - all platform wheels Netlify could select (manylinux x86_64 for CPython 3.13) must be covered;
   - **do not** hash only the model line, because that switches pip into hash mode for everything and breaks the install.
3. **Run a Deploy Preview** after every dependency change, and compare `output_sha256` with the local build.

## How this applies to EDUINTEL

- **`requirements.txt`** is the only dependency manifest Netlify reads. Keep `Pipfile`/`pyproject` dependency lists out of the base directory to avoid confusion: `requirements.txt` wins over `Pipfile` anyway.
- **`build_info.json` fields:**
  - `python_version`;
  - `python_packages` (from `pip freeze` or `importlib.metadata`);
  - `spacy_model_version`;
  - `requirements_sha256`, the hash of the requirements file itself.
- **The netlify-engineer owns the `netlify.toml` side.** The pipeline-engineer owns `requirements.txt` and the version assertions.

## Sources

- pip, Secure installs (hash-checking mode): https://pip.pypa.io/en/stable/topics/secure-installs/ (Verified: 2026-12-03; docs v26.3)
- pip, Configuration (environment variables, precedence): https://pip.pypa.io/en/stable/topics/configuration/ (Verified: 2026-12-03; docs v26.3)
- pip, Repeatable installs: https://pip.pypa.io/en/stable/topics/repeatable-installs/ (linked from Secure installs; not fully re-read)
- Netlify, Manage dependencies (Python, cache): https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Netlify, Build environment variables: https://docs.netlify.com/build/configure-builds/environment-variables/ (Verified: 2026-12-03)
