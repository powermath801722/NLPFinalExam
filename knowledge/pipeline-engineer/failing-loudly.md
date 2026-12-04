# Failing loudly: exit codes, `set -euo pipefail`, and Netlify build failure

Verified: 2026-12-03 (docs.python.org `sys.exit` via Firecrawl; Netlify docs via curl; Netlify support-forum guide via Firecrawl; exit-code behaviour tested locally)

## Principle

- **A build that silently produces partial or empty data is worse than a failed build.**
- **Netlify's deploys are atomic.** A failed build leaves the previous good deploy live, so failing is safe for users.
- **Every unrecoverable problem must therefore become a non-zero exit code and a clear message.**

## Python exit semantics (docs.python.org, `sys.exit`)

- **Status values.** The argument can be an integer exit status (default zero). Zero is "successful termination" and any nonzero value is "abnormal termination" by shells and the like. Most systems require 0–127.
- **Conventions.** Unix programs generally use 2 for command-line syntax errors and 1 for all other errors.
- **Non-integer arguments.** Any other object "is printed to `stderr` and results in an exit code of 1". `sys.exit("message")` is the documented quick way to exit with an error.
- **How it works.** `sys.exit` raises `SystemExit`. `finally` blocks run, and outer code can intercept it. **Never wrap the build in a bare `except:` or `except BaseException`**, because that would swallow the exit.
- **Flush errors.** If an error occurs while flushing the standard streams during cleanup, the exit status becomes 120 (since 3.6).

Tested locally (2026-12-03):

| Command | Exit status |
|---|---|
| `raise SystemExit('NLTK data missing')` | 1, message on stderr |
| an uncaught `ValueError` | 1 |
| `sys.exit(2)` | 2 |

## Bash: make the build script propagate failures

The Netlify build command "runs in the Bash shell". By default Bash continues after a failing command, and a pipeline's status is that of its **last** command.

Tested locally:

- **Without strict mode:** `python3 -c "import sys; sys.exit(3)" | cat`, followed by `echo reached`, gave script exit **0**. The failure was hidden.
- **With `set -euo pipefail`:** the same script stopped at the pipe and exited **3**.

```bash
#!/usr/bin/env bash
set -euo pipefail
python --version
export NLTK_DATA="$PWD/site/nltk_data"
python -m pipeline.build
```

## How Netlify treats a failing command

- **No single explicit docs.netlify.com sentence was found today** saying "a non-zero exit code fails the build". The behaviour is supported by:
  - Netlify's official support-forum guide *Debugging failed builds 101 or build failed with non-zero exit code*, linked from the deploy docs. It treats a non-zero exit of the build command as a failed build, and the exit code as a symptom whose cause is in the log above it.
  - The *Build troubleshooting tips* page, which discusses builds that "fail with `exit status 128`".
  - The `ignore` command docs, where exit codes are meaningful the other way round: exit `0` **stops** (skips) the build and `1` continues. Do not confuse the two.
  - Build plugins, which can fail a build with `utils.build.failBuild("message")`, shown as "Failed".
- **`CI=true` by default** in Netlify builds. Some tools treat warnings as errors when `CI` is set.

## What EDUINTEL's build should fail on

| Condition | Action |
|---|---|
| Missing or unreadable snapshot in `data/raw/`, or hash mismatch against the manifest | exit 1 |
| Zero records after filters, or a count far below the manifest's count | exit 1 |
| NLTK resource missing (`nltk.data.find(..., paths=[DIR])`); the downloader's own exit code is unreliable, see `nltk-data-at-build-time.md` | exit 1 |
| Wrong library or model version (nltk ≠ 3.9.4, spaCy not 3.8.x, model ≠ 3.8.0) | exit 1 |
| JSON Schema validation failure for any `site/data` file | exit 1 |
| `NaN`/`Infinity` in output (`allow_nan=False` raises) | exit 1 |
| Any file in `site/data` over the size budget (well under Netlify's 10 MB guidance) | exit 1 |
| Attempted network access inside `pipeline.build` | exit 1 (e.g. a socket guard in tests) |
| Non-fatal anomalies (a dimension with 0 hits, slow stage) | warning in log + `build_info.warnings`, not an exit |

## Patterns

- **One top-level `main()`** that returns an int. The module ends with `raise SystemExit(main())`.
- **A `BuildError(Exception)` class** for expected failures. `main()` catches **only** `BuildError`, prints one clear line (`ERROR [stage]: message`) to stderr, and returns 1. Unexpected exceptions propagate with a full traceback, which also exits 1.
- **Write to a temp directory, then swap.** Write outputs to `site/data.tmp/` and rename to `site/data/` only after all validation passes, so a local failed run cannot leave half-written data. Netlify's atomic deploy protects production either way.
- **Log stage timings** so a timeout can be diagnosed. The build time limit was not found in the docs read today (see `netlify-build-environment.md`).

## How this applies to EDUINTEL

- **`pipeline/build.py`** implements `main() -> int` with the checks in the table. **`scripts/netlify-build.sh`**, or an inline command, uses `set -euo pipefail`.
- **`tests/test_build_failures.py`** asserts a non-zero exit for each fatal condition, using small broken fixtures:
  - empty snapshot;
  - missing NLTK dir;
  - schema-violating record.
- **`reports/` and handoffs** never describe a build as passing unless the exit status was 0 **and** the output hashes were recorded.

## Sources

- Python 3 docs, `sys.exit`: https://docs.python.org/3/library/sys.html#sys.exit (Verified: 2026-12-03)
- Netlify, Build configuration overview (Bash shell): https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Netlify, Build troubleshooting tips: https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- Netlify, Ignore builds: https://docs.netlify.com/build/configure-builds/ignore-builds/ (Verified: 2026-12-03)
- Netlify, Create build plugins (`utils.build.failBuild`): https://docs.netlify.com/extend/develop-and-share/develop-build-plugins/ (Verified: 2026-12-03)
- Netlify support forums, "[Support Guide] Debugging failed builds 101 or build failed with non-zero exit code": https://answers.netlify.com/t/support-guide-frequently-encountered-problems-during-builds/213 (read via Firecrawl; Verified: 2026-12-03; URL slug as linked from Netlify docs. Forum guide, not formal docs)
- GNU Bash manual, The Set Builtin (`-e`, `-u`, `-o pipefail`): https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html (not re-fetched today; behaviour tested locally)
