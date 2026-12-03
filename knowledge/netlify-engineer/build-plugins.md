# Netlify Build Plugins: what they are and why EDUINTEL does not need one

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com

## What a Build Plugin is

Build Plugins "run JavaScript or TypeScript code in response to different events happening during the build-deploy lifecycle" ([Develop Build Plugins](https://docs.netlify.com/extend/develop-and-share/develop-build-plugins/)). They are Node.js packages, not Python. A plugin is two files: a `manifest.yml` (at minimum a `name`) and an `index.js`/TypeScript module that exports event handlers.

Lifecycle events (paraphrased from the same page):

| Event | When it runs | Can stop the deploy? |
|---|---|---|
| `onPreBuild` | before the build command | yes (via `utils.build.failBuild`) |
| `onBuild` | right after the build command, before Functions bundling | yes |
| `onPostBuild` | after the build command and Functions bundling, before the deploy stage | yes ("Can be used to prevent a build from being deployed") |
| `onError` | when the build or deploy stage fails | no |
| `onSuccess` | when the deploy succeeds | no |
| `onEnd` | after the deploy stage, success or failure; for cleanup | no |
| `onPreDev`, `onDev` | only under `netlify dev` | — |

Handlers receive a `utils` object: `utils.cache` (cache files between builds), `utils.run` (run commands), `utils.git` (changed files), `utils.build.failBuild()` / `failPlugin()` / `cancelBuild()`, and `utils.status.show()` (write to the deploy summary). Netlify asks plugins to use `try/catch` plus `utils.build.failBuild` rather than relying on `onError`.

```js
// plugins/check-site-data/index.js  (example only; NOT planned for EDUINTEL)
export const onPostBuild = async ({ utils }) => {
  try {
    await utils.run.command("python -m pipeline.validate_site site/data");
  } catch (error) {
    utils.build.failBuild("site/data failed schema validation", { error });
  }
};
```

## How plugins are installed

- **UI installation** (Project configuration > Build plugins): runs in all deploy contexts.
- **File-based installation**: a `[[plugins]]` entry in `netlify.toml` with a required `package` key (an npm name, or a local path starting with `.` or `/`) and optional `[plugins.inputs]`. File-based plugins can be scoped per deploy context ([Install and use Build Plugins](https://docs.netlify.com/extend/install-and-use/build-plugins/)).
- An npm-published plugin must also be added to `devDependencies` in `package.json`, i.e. we would need a Node toolchain in the repository.
- Plugins that run in the same stage execute in the order listed in `netlify.toml`.
- Netlify now points new integrations to the Netlify SDK ("extensions"); build plugins remain supported.

```toml
# Example syntax from the docs (we do not use it)
[[plugins]]
  package = "./plugins/check-site-data"
```

## Do we need any? No

Every job a plugin could do for us can be done more simply in the Python build command:

| Possible plugin job | What we do instead |
|---|---|
| Validate generated JSON before deploy | `pipeline.build` validates every file in `site/data/` against JSON Schema and exits non-zero; a non-zero build command already fails the deploy. |
| Cache pip downloads across builds | Rely on Netlify's documented dependency cache. Only if logs show slow repeated downloads would a local `utils.cache` plugin be justified (and then it must be measured). |
| Lighthouse / accessibility audit | Run Playwright and axe/Lighthouse in our own test suite (`tests/browser/`) locally or in CI, not on every Netlify build (adds minutes and npm dependencies). |
| Fail deploys on broken links | A Python link checker over `site/` inside the build command. |

Reasons to stay plugin-free:

1. **One language at build time.** The technical recommendations keep the build Python-only with a vanilla JS front end and no npm build (`docs/technical-recommendations.md` §4.2). A plugin forces `package.json` and a Node install step.
2. **Fewer moving parts in the deploy log.** Plugin output and failures add their own sections to the log ([Deploy overview, Deploy log](https://docs.netlify.com/deploy/deploy-overview/#deploy-log)).
3. **No automatic plugins.** Netlify auto-installs plugins/runtimes only for detected frontend frameworks when a repository is linked; a plain `site/` folder with a Python command should not trigger one. Check the first deploy log and the Build plugins UI to confirm nothing was auto-installed (UNVERIFIED until the first deploy).

## How this applies to EDUINTEL

- Do not add `[[plugins]]` to `netlify.toml`. Put validation and fail-fast checks in `pipeline/build.py` (exit code ≠ 0 fails the deploy; failed deploys cost no credits, see `plans-and-credits.md`).
- Revisit only if a measured problem appears, for example pip re-downloading the 12.8 MB model wheel on every build. Record any such decision as an ADR (`knowledge/software-architect/architecture-decision-records.md`).
- Check the first deploy log for an "installed plugins" section and remove anything Netlify added automatically.

## Sources

- Develop Build Plugins: https://docs.netlify.com/extend/develop-and-share/develop-build-plugins/ (Verified: 2026-12-03)
- Install and use Build Plugins: https://docs.netlify.com/extend/install-and-use/build-plugins/ (Verified: 2026-12-03)
- File-based configuration (`[[plugins]]`, `[[integrations]]`): https://docs.netlify.com/build/configure-builds/file-based-configuration/ (Verified: 2026-12-03)
- Deploy overview (deploy log contents): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
