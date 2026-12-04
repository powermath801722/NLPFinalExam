# Deployment diagnostics: reading the deploy log and fixing Python build failures

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com and the Netlify Support Forums · **Re-checked:** 2026-12-04 (Build configuration overview)

**Re-check 2026-12-04: deploy logs are public by default for a public repository.** The "Deploy log visibility" setting defaults to "Public logs", which "makes deploy logs available to anyone with a deploy detail URL". Private logs are a per-site choice. So `pipeline.build` must never print abstract text, excerpts or any user-supplied string. Deleting a deploy also removes its logs (`static-publishing-and-deploys.md`, "Deleting and superseded deploys").

## Where the evidence is

Every deploy has a detail page with a **deploy log**. According to the [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/#deploy-log) the log contains:

- details about the build image, dependency caching and the Netlify Build process, including all standard output from our build command;
- information about any Build Plugins and their execution;
- the success, failure or cancellation of the deploy.

Successful deploys also get a **deploy summary** above the log with highlights (for example, header or redirect rules that could not be processed). Log lines can be linked individually (click a line number; shift-click for a range) and the log can be copied to the clipboard, which is how we attach evidence to issues.

### Log stages

The log UI groups output into collapsible sections. The Netlify Support Guide "Debugging failed builds 101" (last checked by Netlify in July 2025) shows a failed deploy whose failing section is **"Building"** and tells readers to expand that dropdown ([forum guide](https://answers.netlify.com/t/support-guide-debugging-failed-builds-101-or-build-failed-with-non-zero-exit-code/118545)). We could **not** find an official docs page that lists every section name. From experience the sections are usually Initializing, Building, Deploying, Cleanup and Post-processing, but that list is **UNVERIFIED**: confirm it in our first deploy log and update this note.

## Reading a failure, step by step

1. **Reproduce locally first.** Both the troubleshooting page and the forum guide say this is the prerequisite ([Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/)). For us: fresh venv, Python 3.13, `pip install -r requirements.txt`, `python -m pipeline.build`. `netlify build` in the CLI can also mimic a Netlify build locally.
2. **Ignore the last line at first.** "Build script returned non-zero exit code" is a symptom; the cause is a few lines earlier (forum guide).
3. **Check versions next.** Netlify calls mismatched package versions between local and Netlify "the leading cause of build failure". Our build prints `python --version` and `pip freeze`, so compare those lines with the local run.
4. **Use "Why did it fail?"** on the failed deploy for an AI diagnosis. It consumes no credits; "Fix with agent" does consume credits, so avoid it on the Free plan ([Fix a failed deploy](https://docs.netlify.com/resources/troubleshooting/fix-a-failed-deploy/)).
5. **Retry without cache.** "If a build fails, it's worth retrying with a cleared build cache": Deploys > retry from the latest branch commit > "Retry without cache" ([Manage dependencies, Dependency cache](https://docs.netlify.com/build/configure-builds/manage-dependencies/#dependency-cache); [Manage deploys, Retry](https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/#retry-deploy-from-latest-branch-commit)). A retry builds from the branch HEAD, which may differ from the original commit.
6. **Turn on verbose logging** with the `NETLIFY_BUILD_DEBUG=true` environment variable, set in the UI (not `netlify.toml`), and delete it afterwards ([Build environment variables](https://docs.netlify.com/build/configure-builds/environment-variables/)).

## Common failures for a Python build like ours

| Symptom in the log | Likely cause | Fix |
|---|---|---|
| `python: command not found` / wrong Python version | `PYTHON_VERSION` missing or misspelled; `runtime.txt` has a trailing newline | Set `PYTHON_VERSION = "3.13"` in `[build.environment]`; `runtime.txt` must contain `x.y` with no newline ([Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python)) |
| `ModuleNotFoundError: spacy` (or nltk) | `requirements.txt` not in the **base directory**, so Netlify never ran `pip install` | Keep `requirements.txt` at the repo root (troubleshooting page, "Command not found") |
| pip tries to compile spaCy/blis from source, then fails | No wheel for the selected Python (for example a too-new Python) | Stay on 3.13; spaCy 3.8.18 supports `>=3.10,<3.16` with cp313 manylinux wheels (PyPI, checked 2026-12-03) |
| `OSError: [E050] Can't find model 'en_core_web_sm'` | Model wheel line missing or the GitHub download failed | Pin the wheel URL in `requirements.txt`; let the pipeline fail fast with a clear message |
| `LookupError: Resource punkt_tab not found` | NLTK data not downloaded or `NLTK_DATA` path wrong | Download data in the build into a repo-local directory and pass the path explicitly |
| Fails only on Netlify, on a file path | The build file system is case-sensitive (troubleshooting page) | Match the case of imports and paths exactly; use `git mv` to fix renames |
| Warnings treated as errors | `CI=true` is set on Netlify | Fix the warning; or prefix the command with `CI=''` |
| Deploy fails after a successful build | A file above about 10 MB, or more than 54,000 files in one directory | Shard or shrink output (see `static-publishing-and-deploys.md`) |
| Strange log with a command literally named `build` | Netlify warns not to name the build command `build` | Use `python -m pipeline.build` |
| `exit status 128` while cloning | Netlify lost permission to the repository | Relink the repository in the UI |
| Headers or redirects missing after a "successful" deploy | Unprocessable rules are reported but do not fail the deploy | Read the deploy summary; fix the syntax |

Cache-related failures are why "Retry without cache" exists: a stale cached environment can keep an old package that still "satisfies" the requirements.

## How this applies to EDUINTEL

- The first command line of the build prints versions: `python --version && pip --version && pip freeze`. That lets us answer "which versions did Netlify run?" from the log alone.
- `pipeline/build.py` must exit non-zero, with one clear line, for: zero records, missing spaCy model, missing NLTK data, JSON schema failure, oversized file. A failed deploy costs no credits and leaves the previous deploy live.
- Record every failed deploy we debug in `reports/` with the permalink to the relevant log lines, the cause and the fix.
- Iterate on Deploy Previews (0 credits). Use production deploys only for reviewed merges.

## Sources

- Deploy overview (deploy log, deploy summary): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
- Build troubleshooting tips: https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- Manage dependencies (Python, dependency cache): https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Manage deploys (retry from latest commit, clear cache): https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/ (Verified: 2026-12-03)
- Fix a failed deploy ("Why did it fail?"): https://docs.netlify.com/resources/troubleshooting/fix-a-failed-deploy/ (Verified: 2026-12-03)
- Build environment variables (`NETLIFY_BUILD_DEBUG`, `CI`): https://docs.netlify.com/build/configure-builds/environment-variables/ (Verified: 2026-12-03)
- Netlify Support Guide, Debugging failed builds 101 (forum, not official docs): https://answers.netlify.com/t/support-guide-debugging-failed-builds-101-or-build-failed-with-non-zero-exit-code/118545 (Verified: 2026-12-03 via Firecrawl)
- PyPI spaCy 3.8.18: https://pypi.org/project/spacy/3.8.18/ (Verified: 2026-12-03)
