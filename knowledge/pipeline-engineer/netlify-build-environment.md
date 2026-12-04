# Netlify build environment for a Python build step

Verified: 2026-12-03 (docs.netlify.com pages fetched as Markdown with curl)

## Build image and languages

- From *Available software at build time*: "Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)".
- **Python:**
  - the default version is listed only as **`3.x`**;
  - available versions are "Any official Python version";
  - set it with the `PYTHON_VERSION` build environment variable, a `Pipfile`, or `runtime.txt`.
- **pip** "Corresponds with the installed Python version". Pipenv is also present.
- Node.js defaults to `24`. Other tools are listed on the same page.

## Choosing the Python version

From *Manage dependencies*, Python section:

- Set a `PYTHON_VERSION` environment variable.
- **Or** add `runtime.txt` to the base directory. It must contain only `x.y` "with no trailing newline".
- **Or** specify a version with Pipenv in a `Pipfile`.
- `runtime.txt` overrides `Pipfile`.
- `.python-version` is **not** listed as a mechanism. Do not rely on it.

## Installing dependencies automatically

- **`requirements.txt`:** if it is in the **base directory**, "Netlify will use [it] to install your dependencies by running `pip install`". The docs point to pip's requirements-file format, so URL requirements and `--hash` options follow pip's rules.
- **Precedence:** if both `requirements.txt` and `Pipfile` exist, Netlify runs `pip install` on `requirements.txt` and ignores the `Pipfile` dependencies.
- **No pip flag variable is documented.** The *Build environment variables* page lists `NPM_FLAGS`, `YARN_FLAGS`, `PNPM_FLAGS` and `BUN_FLAGS`, but **no `PIP_FLAGS`**. Whether pip's own `PIP_*` environment variables (for example `PIP_REQUIRE_HASHES`) are honoured by Netlify's install step was **not verified**.

## Build command, base and publish directories

From *Build configuration overview* and *File-based configuration*:

- **Base directory:** where Netlify looks for dependency files, installs dependencies and runs the build command. Defaults to the repository root.
- **Build command:** "runs in the Bash shell", so Bash syntax such as `&&` and `set -e` in a script works. Netlify warns: "Don't name your build command `build`".
- **Publish directory:** relative to the base directory. **"Only files in the publish directory are deployed."**
- **`netlify.toml [build]` keys:** `base`, `publish`, `command`, `environment` (also written as a `[build.environment]` block) and `processing`.
- **Precedence and paths:** settings in `netlify.toml` override the UI. Paths are relative to the base directory.

## Environment variables

- **Declaring them:** use the UI, CLI, API or `netlify.toml`. If scopes are available, the scope must include **Builds**. The docs recommend the UI over `netlify.toml` for sensitive values, to avoid storing them in the repository.
- **Read-only build metadata:**
  - `NETLIFY` (always `true`);
  - `BUILD_ID`;
  - `CONTEXT` (`production`, `deploy-preview`, `branch-deploy`, `dev`);
  - Git variables such as `BRANCH` and `REPOSITORY_URL`.
- **Behaviour switches:**
  - `CI` defaults to `true`, and some tools then turn warnings into errors;
  - `NETLIFY_BUILD_DEBUG=true` prints extra debug output.

## Dependency cache

- After the first build, Netlify caches dependencies so later builds are faster.
- If requirements change, the install re-runs. An upgrade "isn't guaranteed" while old versions still satisfy the installer, which is another reason to pin with `==`.
- Which directories are cached is defined in the build image's `run-build-functions.sh` (search for `$NETLIFY_CACHE_DIR`). **The Noble script was not inspected** in this session.
- If a build misbehaves, retry with **"clear cache and deploy"**.

## Deploy behaviour worth knowing

- **Atomic deploys:** "your site is never in an inconsistent state while you're uploading a new deploy". A failed build leaves the previous deploy live.
- **File limits:**
  - files over 10 MB "are not well-supported by our CDN" and may fail the deploy;
  - each directory is limited to 54,000 files.
- **Build timeout:** not stated on the pages fetched today. The earlier research found 15 min only in a 2024 staff forum post. **Unverified in the docs.**

## How this applies to EDUINTEL

Draft `netlify.toml` core, consistent with the fixed architecture:

```toml
[build]
  command = "bash scripts/netlify-build.sh"   # not named "build"; script uses set -euo pipefail
  publish = "site"

[build.environment]
  PYTHON_VERSION = "3.13"
  NLTK_DATA = "/opt/build/repo/nltk_data"      # hypothetical absolute path; see nltk-data-at-build-time.md
```

- **`requirements.txt` in the repo root** is installed by Netlify. Do **not** run `pip install` again in the script.
- **The script should:**
  - print `python --version` and `pip --version`, because the default Python is only "3.x";
  - fetch or verify NLTK data;
  - run `python -m pipeline.build`, which writes `site/data/`;
  - exit non-zero on any problem (see `failing-loudly.md`).
- **No API keys in Netlify at all.** The build reads the committed snapshot and never calls OpenAlex or ERIC.
- **Keep `site/data/` shards well under 10 MB each**, and keep directories well under 54,000 files.
- **`NLTK_DATA` path:** the `/opt/build/repo` path in the draft is an assumption about Netlify's checkout location. It was **not verified**. Safer: let the script `export NLTK_DATA="$PWD/nltk_data"`.

## Sources

- Netlify, Available software at build time: https://docs.netlify.com/build/configure-builds/available-software-at-build-time/ (Verified: 2026-12-03)
- Netlify, Manage dependencies (Python; dependency cache): https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Netlify, Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Netlify, File-based configuration: https://docs.netlify.com/build/configure-builds/file-based-configuration/ (Verified: 2026-12-03)
- Netlify, Build environment variables: https://docs.netlify.com/build/configure-builds/environment-variables/ (Verified: 2026-12-03)
- Netlify, Build troubleshooting tips: https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- Netlify, Deploy overview (atomic deploys, 54,000 files): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
