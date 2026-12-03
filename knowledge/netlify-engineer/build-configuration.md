# Netlify build configuration: `netlify.toml`, contexts and precedence

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com (Markdown versions of each page, fetched with curl)

## What the build settings are

Netlify's build overview defines four settings that matter to us ([Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/)):

| Setting | Meaning (paraphrased from the docs) | EDUINTEL value |
|---|---|---|
| Base directory | Where Netlify looks for dependency files (`requirements.txt`, `runtime.txt`, `package.json` ...), installs dependencies, runs the build command and does build caching. Defaults to the repository root. | repo root (leave unset) |
| Build command | Runs "in the Bash shell", so Bash syntax (`&&`, `set -e`, multi-line) works. | `python -m pipeline.build` |
| Publish directory | The deploy-ready output, relative to the base directory. "Only files in the publish directory are deployed." | `site` |
| Functions directory | Default `netlify/functions`. Netlify scans it on every build. | none (we ship no functions) |

A **base directory set in a root-level `netlify.toml` overrides the UI setting** (same page).

## File-based configuration takes precedence

The file-based configuration page carries an explicit caution: when values conflict, "settings specified in `netlify.toml` override any corresponding settings in the Netlify UI" ([File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/)). Consequences for us:

- Treat `netlify.toml` as the single source of truth for build command, publish dir, headers and redirects. A teammate changing the UI will be silently overridden.
- Paths in `netlify.toml` are relative to the base directory (root by default).
- Netlify publishes a JSON schema for the file; adding `"$schema" = "https://open-api.netlify.com/netlify.schema.json"` lets editors validate keys. Netlify ignores that key at build time, and a file that passes the schema can still fail (for example, a missing publish dir is only detected during the build).

### `[build]` keys

The docs list exactly these keys: `base`, `publish`, `command`, `environment` (a table, usually written `[build.environment]`) and `processing` (post-processing such as Pretty URLs). There is also an `ignore` attribute: a Bash or Node command that decides whether to skip a build (by default Netlify skips a build when nothing in the base directory changed).

```toml
[build]
  base    = ""                       # repo root (default)
  command = "python -m pipeline.build"
  publish = "site"

[build.environment]
  PYTHON_VERSION = "3.13"
```

### Environment variables: where to declare them

- `netlify.toml` can declare build variables, but Netlify **recommends the UI** for anything sensitive, because the file lives in the repository and the UI adds scopes, audit logging and CLI/API access (same page). We have **no secrets** in the build (the acquisition script, which uses API keys, runs on developer machines), so declaring `PYTHON_VERSION` and `NLTK_DATA` in the file is fine.
- Values in `netlify.toml` are **not interpolated**: `key = "$VAR"` does not inject `$VAR` (the only exception is signed proxy redirects). Use variables inside `command`, where Bash expands them ([Build environment variables](https://docs.netlify.com/build/configure-builds/environment-variables/)).
- Some variables must be set in the UI because `netlify.toml` is read only after the clone: `GIT_LFS_ENABLED`, `GIT_LFS_FETCH_INCLUDE`, `NETLIFY_BUILD_DEBUG`.
- Netlify sets `CI=true` during builds. Some tools treat warnings as errors under CI; the documented workaround is prefixing the command with `CI=''` (setting `CI=false` may not work because any non-empty string can be read as true).
- Useful read-only variables: `CONTEXT` (`production`, `deploy-preview`, `branch-deploy`, `dev`), `BUILD_ID`, `COMMIT_REF`, `CACHED_COMMIT_REF` (equals `COMMIT_REF` when the build ran without cache), `DEPLOY_PRIME_URL`.

## Deploy contexts (`[context.*]`)

Only **context-aware** keys can be overridden per context: `[build]` and `[[plugins]]` are context-aware; `[[redirects]]` and `[[headers]]` are **not** (they are global for all builds). The resolution order, from least to most specific ([File-based configuration, Deploy contexts](https://docs.netlify.com/build/configure-builds/file-based-configuration/#deploy-contexts)):

1. top-level `[build]` values apply to every context;
2. `[context.production]`, `[context.deploy-preview]`, `[context.branch-deploy]`, `[context.dev]` override them;
3. `[context.<branchname>]` is the most specific and overrides everything else.

`deploy-preview` = a pull/merge request; `branch-deploy` = any non-production branch; `dev` = local `netlify dev` (use `[context.dev]` for local environment variables, because `[dev]` has no `environment` key).

Headers can still differ per context with the documented workaround: keep context-specific header files in a folder and `cp` the right one to `site/_headers` at the end of that context's build command ([Custom headers](https://docs.netlify.com/manage/routing/headers/#custom-headers-for-different-branch-or-deploy-contexts)).

```toml
# Deploy Previews: same pipeline, but stamp the build as a preview
[context.deploy-preview]
  command = "python -m pipeline.build --label preview"

[context.deploy-preview.environment]
  EDUINTEL_ENV = "preview"
```

## How this applies to EDUINTEL

- Commit `netlify.toml` at the repository root with `command = "python -m pipeline.build"` and `publish = "site"`; leave the UI build settings empty so there is nothing to conflict with. The full annotated file is in `annotated-netlify-toml.md`.
- Put `requirements.txt` and (optionally) `runtime.txt` at the root, because the base directory is where Netlify looks for them.
- Use `$CONTEXT` inside `pipeline.build` (read from `os.environ`) to write it into `site/data/build_info.json`, so the UI can show "preview build" banners. Do not branch NLP behaviour on context: previews must produce the same JSON as production.
- Never put API keys in `netlify.toml` or `[build.environment]`; the build must not need any (it reads the committed snapshot in `data/raw/`).
- Risk: because headers and redirects are global, any experimental CSP must be tested on a Deploy Preview with the same global rule, or via the copy-`_headers` workaround.

## Sources

- Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- File-based configuration: https://docs.netlify.com/build/configure-builds/file-based-configuration/ (Verified: 2026-12-03)
- Build environment variables: https://docs.netlify.com/build/configure-builds/environment-variables/ (Verified: 2026-12-03)
- Custom headers (per-context workaround): https://docs.netlify.com/manage/routing/headers/ (Verified: 2026-12-03)
- Project research: `docs/netlify-architecture.md` §2.2, `docs/technical-recommendations.md` §4.4
