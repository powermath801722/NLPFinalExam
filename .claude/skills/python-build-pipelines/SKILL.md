---
name: python-build-pipelines
description: Build and maintain EDUINTEL's deterministic, idempotent build entry point python -m pipeline.build, which reads the committed snapshot, runs NLTK, spaCy and classifiers, writes validated static JSON to site/data/, installs nothing at runtime, stamps versions, fails loudly and finishes well within Netlify build limits. Use when changing pipeline/build.py, pipeline/export/, build steps, NLTK data provisioning or build performance.
when_to_use: Adding a stage to the build; build is slow, non-deterministic or failing; wiring a new nlp/ module into the export; provisioning NLTK data for both the build and site/nltk_data/; writing build_info.json; preparing Phase 12 Netlify readiness.
---

# Python Build Pipelines

## Purpose

`python -m pipeline.build` is the single place where EDUINTEL's Python runs in production: once per Netlify deploy, on the Ubuntu 24.04 build image with Python 3.13. Everything the site shows is produced here. The build must give the same output for the same snapshot, never reach out to research APIs, stop with a clear error when something is wrong, and stay fast enough for Netlify.

## When to use / when not to

Use it for `pipeline/build.py`, `pipeline/export/`, the build's stage order, NLTK data provisioning, version stamping and build performance. Data acquisition (`pipeline/acquisition/`) is a separate developer-run step covered by `dataset-acquisition-provenance`; `netlify.toml` itself is covered by `netlify-deployment`.

## Procedure

1. **Consult.** `docs/technical-recommendations.md` §4.4 (build strategy), `docs/netlify-architecture.md` §4.5–4.6, `knowledge/pipeline-engineer/README.md`.
2. **Keep one entry point.** `pipeline/build.py` with a `main()` and `if __name__ == "__main__":` so `python -m pipeline.build` works locally and on Netlify. Optional flags (for example `--snapshot`, `--out site`, `--sample N` for quick runs) default to the production values.
3. **Order the stages** (each a function with explicit inputs and outputs):
   1. Preflight: Python version, installed `nltk`/`spacy`/`en_core_web_sm`/`scikit-learn` versions match pins; `NLTK_DATA` contains the pinned packages (`punkt_tab`, `stopwords`, `vader_lexicon`, plus any others listed); the snapshot exists.
   2. Load the committed snapshot from `data/raw/` and its manifest from `data/metadata/`.
   3. spaCy layer (sentences, entities with the EntityRuler before `ner`, lemmas/POS, noun chunks, relations) with `nlp.pipe` batching.
   4. NLTK layer, consuming spaCy sentence offsets.
   5. Classification (taxonomy, study design, claim/limitation/causal cues).
   6. Advanced (TF-IDF, NMF topics, similarity, trends, gaps, co-occurrence graph).
   7. Evaluation against `data/annotations/` → `evaluation.json`.
   8. Export: validate every object against `pipeline/export/schemas/`, write `site/data/*.json`, `site/data/entity_patterns.json`, copy NLTK data zips to `site/nltk_data/`, write `site/data/build_info.json`.
4. **Install nothing at runtime.** Dependencies come only from `requirements.txt`, which Netlify pip-installs before the command. No `pip install` or `spacy download` inside the build code.
5. **No research-API calls.** The build reads only committed files. The only network use is Netlify's dependency install (and, if the team keeps it, an explicit, pinned NLTK data fetch done before or at the start of the build, never from library code).
6. **Fail loudly.** Exit non-zero with a clear message if: the record count is 0; the spaCy model is missing; any JSON fails schema validation; a size budget is exceeded; a required NLTK package is missing.
7. **Stamp versions.** `build_info.json`: pipeline version (git sha if available via `COMMIT_REF` on Netlify, else local git), snapshot date, corpus sha256, library versions, record counts, per-stage durations, output bytes.
8. **Be idempotent and deterministic.** Clean and rewrite the output directories you own; sorted, rounded output; fixed seeds. Two runs on the same snapshot give identical files except `build_info.json`.
9. **Measure time.** Log per-stage durations; keep the total to a few minutes on the full snapshot (spaCy `sm` measured at about 63–77 abstracts/s on 4 vCPU locally). Netlify's default build timeout is [UNVERIFIED] (15 min per a staff forum post), so leave a wide margin.
10. **Test.** Integration test on `tests/fixtures/mini_snapshot.json`; determinism check; failure-path tests (see `automated-testing`).

## EDUINTEL conventions

- Command: `python -m pipeline.build` (exactly this in `netlify.toml`).
- Output root: `site/` (publish dir); data in `site/data/`, NLTK zips in `site/nltk_data/`.
- Env: `PYTHON_VERSION=3.13`, `NLTK_DATA` pointing to a repo-local directory; read env vars with defaults so local runs work.
- Logs: one line per stage, `[build] stage=<name> n=<records> seconds=<t>`; errors prefixed `[build] ERROR`.
- Local run: `.venv/bin/python -m pipeline.build` (local nltk is 3.9.2; preflight should warn, not silently pass, on the pin mismatch).

## Quality checklist

- [ ] `python -m pipeline.build` runs from a clean checkout with only `requirements.txt` installed.
- [ ] No API calls, no runtime installs, no `nltk.download()` in library code.
- [ ] Every output validated against its schema before writing.
- [ ] Fails non-zero with a clear message on each listed failure condition.
- [ ] Deterministic output verified by a double run.
- [ ] `build_info.json` stamps versions, snapshot, hash, counts, timings, sizes.
- [ ] Total time measured and comfortably below the Netlify limit.

## Common pitfalls

- Using the docs' early draft command (`python -m pipeline --snapshot ...`) instead of the fixed `python -m pipeline.build`.
- Reading files relative to the current directory instead of the repo root.
- Swallowing per-record errors and shipping partial data silently; collect them, report counts, and fail above a threshold.
- Writing timestamps into data files (breaks caching and diffs).
- Leaving stale files in `site/data/` from a previous schema.

## Who holds this skill

- **Expert ★:** Pipeline (`pipeline-engineer`).
- **Working:** Netlify (`netlify-engineer`), Architect (`software-architect`).

## References

- Checklist: [build-preflight-checklist.md](build-preflight-checklist.md)
- Project: [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) §4.1–4.4, [docs/netlify-architecture.md](../../../docs/netlify-architecture.md) §2.2, §2.6, §4.5–4.6, [docs/spacy-research.md](../../../docs/spacy-research.md) (throughput), [docs/nltk-research.md](../../../docs/nltk-research.md) (data packages)
- Knowledge: `knowledge/pipeline-engineer/`, `knowledge/netlify-engineer/`
- Related skills: `python-engineering`, `static-json-data-contracts`, `netlify-deployment`, `automated-testing`
- Official (Verified: 2026-12-03): [Netlify: Manage dependencies (Python)](https://docs.netlify.com/build/configure-builds/manage-dependencies/); [Netlify: File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/); [pip: Repeatable installs](https://pip.pypa.io/en/stable/topics/repeatable-installs/)
