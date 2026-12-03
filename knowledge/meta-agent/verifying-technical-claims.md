# Guide: verifying a technical claim (re-fetch the source, check the version, check the date)

**Owner:** Meta (`meta-agent`); applies to every agent · **Verified:** 2026-12-03

Technical facts about Claude Code, Netlify, Pyodide, NLTK and spaCy change quickly. The Claude Code docs alone gate many features by version (for example `autoCompactWindow` needs v2.1.296, `/doctor prompt-audit` v2.1.283, and the `Task` tool was renamed `Agent` in v2.1.63). A claim that was correct last month can be wrong today. Verify in three moves.

## Move 1: re-fetch the source (never trust the copy)

1. Open the **primary** source the claim cites: official docs, a lockfile, a package registry, a spec, or the paper's DOI. A project doc that quotes it is a secondary source.
2. Prefer machine-readable endpoints that show the current state:

```bash
# Claude Code docs as Markdown
curl -s https://code.claude.com/docs/en/sub-agents.md | grep -n "Concurrent subagent limit" -A3
# Package versions (PyPI JSON API / npm registry)
curl -s https://pypi.org/pypi/pytest/json | python3 -c "import json,sys;print(json.load(sys.stdin)['info']['version'])"
curl -s https://registry.npmjs.org/axe-core/latest | python3 -c "import json,sys;print(json.load(sys.stdin)['version'])"
# Pyodide package availability (authoritative for "is X in Pyodide?")
curl -s https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json | python3 -c \
  "import json,sys;p=json.load(sys.stdin)['packages'];print(p.get('nltk',{}).get('version'), 'spacy' in p)"
# HTTP behaviour claims (headers, caching)
curl -sI https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs | grep -i cache-control
```

3. Find the exact passage. If you quote it, keep the quote short (under about 25 words) and quote it exactly. Otherwise paraphrase and give the section name.
4. If a host cannot be reached directly, use another sanctioned fetcher (the project uses Firecrawl for playwright.dev, docs.pytest.org, MDN and similar). Say which route was used.

## Move 2: check the version

* **Which version does the claim describe?** "spaCy 3.8", "Pyodide 314.0.8", "Claude Code v2.1.x", "pytest 9".
* **Which version does the project use?** Check the pin (`requirements.txt`, `netlify.toml`, the Pyodide URL), and the *actual* environment (`pip show nltk`, `claude --version`).
* **Do the docs page and the project agree?** "stable" or "latest" docs may describe a newer version than the pin. For example, pytest's `[tool.pytest]` native-TOML table needs pytest ≥ 9.0, while `[tool.pytest.ini_options]` works from 6.0.
* Record all three: claim version, pinned version, observed version. A mismatch is a finding even when the claim was true for its own version.

Observed on 2026-12-03 (for reference, re-check before relying on them): pytest 9.2.0 (PyPI and the local venv), playwright 1.65.3 (PyPI), pytest-playwright 0.10.0 (PyPI), jsonschema 4.26.0 (PyPI), axe-core 4.14.1 (npm), @axe-core/playwright 4.14.1 (npm), Claude Code 2.1.336 (local).

## Move 3: check the date

* Note the date **you** verified it ("Verified: YYYY-MM-DD") and, where the page shows one, the page's own last-modified date (MDN pages show one; for example the `transferSize` page was last modified 2026-10-27).
* Treat forum posts, blog posts and changelog entries as dated evidence. They describe a moment, not the present. The project already applies this to Netlify's "15 min default build timeout", which comes from a staff forum post (April 2024) and is marked [UNVERIFIED] in `docs/netlify-architecture.md`.
* A claim older than the last release of the thing it describes needs re-checking before reuse.

## Decision table

| Re-fetch result | Version | Date | Label to write |
|---|---|---|---|
| Passage found, same meaning | matches pin | today | **Verified (date)** |
| Passage found | docs newer than pin | today | Verified for vX; **check behaviour on pinned vY** |
| Passage changed | — | today | **Stale**: give the old and new value |
| Not found / page gone | — | — | **UNVERIFIED**: say what would verify it |
| Only a secondary source | — | — | **Secondary**: cite it and look for the primary |
| Measured locally | stated env | today | **Measurement** (method, n, environment) |

## Common traps

* Mixing up the stage or environment ("Python on Netlify" is true for the build, false at runtime).
* Copying a number from a project doc that itself marks it [ESTIMATE].
* Assuming the docs default equals the configured value (for example the Playwright `expect` timeout defaults to 5 s, but `expect.set_options` can change it).
* Trusting a 200 status from a scraper without reading the content (playwright.dev returns a "not available for Python" page for some Node-only guides).

## Sources

* Claude Code docs (version-gated features, rename note): https://code.claude.com/docs/en/sub-agents.md and https://code.claude.com/docs/en/memory.md. Verified: 2026-12-03.
* PyPI JSON API (live calls above): https://pypi.org/pypi/pytest/json, https://pypi.org/pypi/playwright/json, https://pypi.org/pypi/jsonschema/json, https://pypi.org/pypi/pytest-playwright/json. Verified: 2026-12-03.
* npm registry (live calls): https://registry.npmjs.org/axe-core/latest, https://registry.npmjs.org/@axe-core/playwright/latest. Verified: 2026-12-03.
* pytest configuration (version notes on `[tool.pytest]`): https://docs.pytest.org/en/stable/reference/customize.html (via Firecrawl). Verified: 2026-12-03.
* MDN `transferSize` (example of a page date): https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/transferSize (via Firecrawl). Verified: 2026-12-03.
* `docs/netlify-architecture.md` §2.2 (build timeout marked UNVERIFIED). Verified: 2026-12-03.

## How this applies to EDUINTEL

* Every knowledge note and doc carries "Verified: <date>". During audits, Meta re-runs Move 1 on any architecture-critical claim older than the newest release of the tool it describes.
* The Pyodide lockfile check is the definitive test for R2 (spaCy not in Pyodide) and R3 (nltk 3.9.4) in `project-rules-summary.md`. If Pyodide is upgraded, both rules must be re-verified on the same day.
