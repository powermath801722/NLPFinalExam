# ADR-0007: Commit the prebuilt `site/data/`; Netlify verifies and publishes (lead decision 1, option c1)

**Status:** Accepted, 2026-12-04. Decided by the project lead, who approved lead decisions 1–10 on 2026-12-04. Recorded by Atlas (orchestrator).
**Supersedes:** the part of ADR-0001 and of `docs/technical-recommendations.md` §4 that has Netlify run `python -m pipeline.build`.
**Consulted:**
* `reports/review-architecture-deploy.md` finding 1 (options a–d; Architect recommended c1);
* `docs/deploy.md` §7;
* `docs/data-licensing.md` §2.4 and §2.6;
* `reports/deploy-readiness.md`;
* the first Netlify build log, which failed as designed on the missing abstracts file.

## Context

`python -m pipeline.build` needs `data/raw/abstracts-2026-12-04.json`. That file holds about 2,650 abstracts that are copyrighted by their authors and publishers. It is deliberately **not** in the public repository (`docs/data-licensing.md` §2.4, Plan B), so a Netlify clone cannot run the NLP build, and the first Netlify build stopped with the designed error. The options:
* **(a)** commit the abstracts: the most licensing risk, and permanent in git history;
* **(b)** use a private repository: this breaks the public takedown route;
* **(c1)** build locally and commit only the generated `site/data/`, then have Netlify validate and publish;
* **(c2)** build locally and deploy with the CLI;
* **(d)** a CI artefact.

## Decision

1. The NLP build (`python -m pipeline.build`) runs on a **developer machine** that holds the git-ignored abstracts file. Its output, `site/data/`, is **committed**. `site/data/` is no longer git-ignored.
2. Netlify's build command is **`python -m pipeline.verify`**. It is offline, needs no abstracts and no NLP models, and checks the committed site before anything is published. It exits non-zero if any of these fail:
   * the file set and byte sizes match `build_info.json`;
   * every file is canonical JSON;
   * every file validates against its schema and is within its budget;
   * one provenance (snapshot, corpus sha256, pipeline version) runs through all files and matches `data/metadata/manifest.json`;
   * the record counts agree;
   * there is no `abstract` field anywhere;
   * every displayed abstract has attribution and a source link;
   * restricted excerpts are 100 words or fewer;
   * the required browser assets are present;
   * the NLTK data zips match `nlp/nltk_data/SHA256SUMS`.
3. `site/data/` may only be changed by re-running `python -m pipeline.build`. Hand edits are detected: byte sizes recorded in `build_info.json`, and canonical-form checks.
4. The publish directory stays `site/`. Nothing else changes at runtime: static files only, no Functions, the same headers and CSP.

## Consequences

* **Licensing.**
  * What enters the repository is exactly what the public site already serves: the open-tier abstracts in full, and restricted ones only as excerpts of at most 100 words per record, attributed and linked.
  * The bulk abstracts file is still never committed, and the "no bulk abstract export" rule (§2.6) holds.
  * The cumulative excerpt test, `tests/integration/test_licensing.py` (lead decision 9: a 20-word window, with titles excluded by path), runs locally before committing.
* **Reproducibility.**
  * Anyone with the abstracts file can rebuild byte-identically (verified: a clean-clone build equals the committed build except `build_info.json`).
  * Reviewers without it can still check the committed output with `python -m pipeline.verify` and the test suite.
* **Takedowns.**
  1. Add the id to `data/metadata/takedowns.json`.
  2. Rebuild locally.
  3. Commit `site/data/`.
  4. Push.

  Old Netlify deploys may keep the text until they are deleted (`docs/deploy.md` §10).
* **Cost.**
  * The repository grows by about 18 MB per data change. Text diffs are reviewable, but large.
  * Netlify's build is now quick. It still pip-installs `requirements.txt`, because Netlify installs that file automatically.
* **CLAUDE.md** §2 and §11 are updated by the project lead's approval (decisions 4 and 10).

## Verification

* `python -m pipeline.verify` passes on the committed build: 94 files, 3,555 records, 2,421 restricted excerpts.
* `tests/unit/test_verify.py` shows it fails on a tampered excerpt, a missing file, an unlisted file, a forbidden `abstract` field and a modified NLTK zip.
* `tests/deploy/test_netlify_config.py` asserts the new build command.
