# Python on the Netlify build image (Noble)

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com and pypi.org · **Re-checked:** 2026-12-04 (Manage build dependencies, last updated 2026-10-03; Available software; Build configuration overview)

**Re-check 2026-12-04.** Confirmed: the Python pins are `PYTHON_VERSION`, `runtime.txt` and `Pipfile`; `.python-version` is not listed. The intro of Manage build dependencies says Netlify installs declared dependencies "before running your build command", and `requirements.txt` is installed with `pip install`. The Noble default remains `3.x`. Build timeout and build memory are still not stated on any page checked, and the sitemap has no build-limits page. EDUINTEL's measured figures are in `docs/deploy.md` §2.1 (194.8 s in-process; 1,690 MiB peak, n = 1).

## The build image

"Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)" ([Available software at build time](https://docs.netlify.com/build/configure-builds/available-software-at-build-time/)). When a build starts, Netlify boots a virtual machine from the selected build image; the image choice applies to production deploys, branch deploys and Deploy Previews alike ([Build configuration overview, Build image selection](https://docs.netlify.com/build/configure-builds/overview/#build-image-selection)).

Relevant rows of the software table (as published on 2026-12-03):

| Software | Default | How to choose |
|---|---|---|
| Python | `3.x` (no minor version stated) | `PYTHON_VERSION` build variable, `Pipfile`, or `runtime.txt` |
| pip | "Corresponds with the installed Python version" | — |
| Pipenv | Corresponds with Python; defaults to `latest` | — |
| Node.js | `24` | `.nvmrc`, `.node-version`, `NODE_VERSION`, UI |
| Deno | `1.x` | — |
| GNU Make | `4.3` | — |

The exact default Python minor/patch on Noble is **not documented** (UNVERIFIED). Note also that on a project's first build Netlify pins the Node, Ruby, Go and Yarn versions to the image defaults, but **Python is not in that list** ([overview](https://docs.netlify.com/build/configure-builds/overview/#build-image-defaults-and-project-dependencies)). If we do not pin Python ourselves, a future image change can silently change it.

## Pinning the Python version

From [Manage dependencies, Python](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python):

1. Set a `PYTHON_VERSION` environment variable (UI or `[build.environment]` in `netlify.toml`).
2. Or add `runtime.txt` to the base directory containing the version number only, `x.y`, "with no trailing newline".
3. Or declare it in a `Pipfile`. If both `runtime.txt` and `Pipfile` exist, `runtime.txt` wins.

`.python-version` is **not** listed for Python (it is only mentioned for other languages, such as `.ruby-version`), so do not rely on it.

```toml
[build.environment]
  PYTHON_VERSION = "3.13"
```

```bash
# Alternative: runtime.txt without a trailing newline
printf '3.13' > runtime.txt
```

## Dependency installation

- If the base directory contains `requirements.txt`, Netlify installs it with `pip install` before the build command runs. If both `requirements.txt` and a `Pipfile` exist, pip installs `requirements.txt` and **the Pipfile dependencies are ignored** (same page). With Pipenv only, Netlify runs `pipenv install` (and a committed `Pipfile.lock` makes it reproducible).
- Do **not** repeat `pip install -r requirements.txt` in the build command: it doubles install time and can bypass the cache logic.
- PEP 508 direct references work in `requirements.txt`, which lets us pin the spaCy model wheel by URL.

```text
# requirements.txt (build-time only; these never run on Netlify at request time)
nltk==3.9.4
spacy==3.8.18
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
scikit-learn==1.9.1
jsonschema==4.26.0
```

Wheel availability re-checked on PyPI on 2026-12-03: spaCy 3.8.18 (`requires_python >=3.10,<3.16`) and scikit-learn 1.9.1 both publish `cp313` manylinux x86_64 wheels; nltk 3.9.4 is a pure-Python wheel; the `en_core_web_sm-3.8.0` release asset resolves (HTTP 200, 12,806,118 bytes). So Python 3.13 installs binaries without compiling. (Versions of scikit-learn and jsonschema above are today's latest; the pipeline engineer fixes the final pins.)

## Dependency cache

After the first build Netlify caches installed dependencies to speed up later builds. A changed requirements file re-runs the install, but nothing guarantees an upgrade if the old packages still satisfy the requirement. The cached directories can be found by searching `$NETLIFY_CACHE_DIR` in the image's `run-build-functions.sh` ([Dependency cache](https://docs.netlify.com/build/configure-builds/manage-dependencies/#dependency-cache)). For Noble we could not inspect that script (the public `netlify/build-image` repository only has older branches), so **which pip directories are cached is UNVERIFIED**. Cache keys follow the deploy type: production loads the production cache; branch deploys and Deploy Previews load their own cache, falling back to production's ([Build troubleshooting tips, Build cache key behavior](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/#build-cache-key-behavior)).

## Build limits we could not verify

- **Build timeout:** no current docs page states it. A Netlify staff forum post (April 2024) mentions a 15-minute default raisable by support. UNVERIFIED for 2026.
- **Build memory/CPU:** not stated in Netlify's docs (UNVERIFIED). The spaCy model alone needs well under 1 GB, but the **full `python -m pipeline.build` peaked at 1,690 MiB process-tree RSS with `n_process=2`** (one run, 4 vCPU, measured 2026-12-04, `reports/review-architecture-deploy.md` finding 3; that report's summary rounds this to "1.69 GiB", which is a unit slip, 1,690 MiB ≈ 1.65 GiB). `EDUINTEL_N_PROCESS=1` lowers the peak (`pipeline/build.py`); its peak has not been measured. Updated 2026-12-04 by Meta (audit MA-009).

## How this applies to EDUINTEL

- Pin Python in exactly one place: `PYTHON_VERSION = "3.13"` in `netlify.toml`. Do not also add `runtime.txt` (two sources of truth drift).
- Start the build command with `python --version && pip --version && pip freeze | head -50` so every deploy log records the actual interpreter and resolved packages; this is our evidence for the build-environment claims in reports.
- Keep `nltk==3.9.4` exactly: Pyodide 314.0.8 ships nltk 3.9.4, and the browser and build must run the same tokenizer and VADER code (`docs/technical-recommendations.md` §3).
- NLTK data is not a pip package: `pipeline.build` must download or vendor `vader_lexicon`, `punkt_tab` and `stopwords` into a repo-local directory and copy the English-only zips to `site/nltk_data/`. The build must fail loudly if they are missing.
- Risk: an unpinned transitive dependency can change between builds. Freeze the full set with a lock step locally (`pip freeze > requirements.txt` from a clean venv is the documented approach) before the final submission.

## Sources

- Available software at build time: https://docs.netlify.com/build/configure-builds/available-software-at-build-time/ (Verified: 2026-12-03)
- Manage dependencies (Python, dependency cache): https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Build configuration overview (build image selection): https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Build troubleshooting tips (build cache): https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- PyPI JSON API: https://pypi.org/pypi/spacy/3.8.18/json, https://pypi.org/pypi/nltk/3.9.4/json, https://pypi.org/pypi/scikit-learn/json (Verified: 2026-12-03)
- Forum post on the 15-minute default (not official docs): https://answers.netlify.com/t/extending-build-time/116675 (cited in `docs/netlify-architecture.md`; not re-fetched today)
