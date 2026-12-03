---
name: browser-testing
description: Drive EDUINTEL's built static site in headless Chromium with Playwright - navigation, filters, console errors, mobile viewports, Pyodide module-worker readiness and NLTK output for Analyze Your Own Research, and screenshots for review. Use when testing site/ locally or a Netlify Deploy Preview, verifying a front-end or worker change, or checking that user text never leaves the browser.
when_to_use: After python -m pipeline.build produces site/; a front-end, chart or worker change; verifying a Deploy Preview; reproducing a browser-only bug; Phase 9 QA and Phase 12 readiness.
---

# Browser Testing (Playwright)

## Purpose

Much of EDUINTEL only exists in the browser: the Explorer and filters over static JSON, SVG charts, and the "Analyze Your Own Research" tool that runs NLTK in Pyodide inside a module Web Worker plus a JS matcher over exported spaCy patterns. Python unit tests cannot see any of that. This skill proves, in a real headless browser, that the production build works, shows the right data and labels, and keeps user text local.

## When to use / when not to

Use it on the output of `python -m pipeline.build` (served locally) and on Deploy Preview URLs. Python logic is tested with `automated-testing`; accessibility rules come from `frontend-accessibility` (browser tests can include automated checks, but they do not replace a manual review).

## Procedure

1. **Consult.** `knowledge/qa-engineer/README.md` (Playwright, deploy verification), `knowledge/pyodide-engineer/README.md`, `docs/netlify-architecture.md` §2.5 (the live Pyodide + NLTK test and its timings).
2. **Build and serve.** `python -m pipeline.build`, then `python -m http.server 8000 -d site` (no COOP/COEP needed; the live test ran without them). For previews, use the Deploy Preview URL.
3. **Set up Playwright for Python.** `pip install pytest-playwright` and `playwright install chromium` in the dev environment (not in `requirements.txt`, which is the Netlify build). Tests live in `tests/browser/` and run headless Chromium by default.
4. **Fail on console errors.** Attach `page.on("console")` and `page.on("pageerror")` listeners; any error (and unexpected warnings) fails the test, listing the messages.
5. **Test navigation and data.** Each page loads; counts shown match `site/data/aggregates.json` (read the same file in the test and compare); filters change the visible records correctly; record details lazy-load from shards; abstracts show attribution and a source link.
6. **Test labels and caveats.** The JS matcher output is labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model"; VADER is labelled exploratory; graph caption says co-occurrence is not causation; gaps are "potential gaps requiring human verification"; evaluation figures show n.
7. **Test the Pyodide worker.** Paste a known abstract; wait for a readiness signal from the worker (not a fixed sleep) with a generous timeout (cold load about 4.5 s and about 7.5 MiB in the measured test; allow tens of seconds on slow links); assert specific outputs (token count, a known hedge such as "may", sentence count, an `AI_SYSTEM` match such as "ChatGPT"). Test the error path (worker load failure shows a readable message).
8. **Prove privacy.** Record all requests (`page.on("request")`) during analysis: none may carry the pasted text, and none may go anywhere except the site origin and `cdn.jsdelivr.net`.
9. **Check viewports.** Run key pages at desktop (1280×800) and mobile (for example 390×844) sizes; no horizontal overflow, controls reachable.
10. **Capture evidence.** Save screenshots to `reports/screenshots/` (or test artifacts) and report results with exact counts; never report unexecuted browser tests as passed.

## EDUINTEL conventions

- Location: `tests/browser/test_<page>.py`; mark with `@pytest.mark.browser` so they can be selected (`pytest -m browser`).
- Base URL from an env var or pytest option (local server or Deploy Preview).
- Worker: a module worker (`new Worker(url, { type: "module" })`); Pyodide 314.0.8 from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`; NLTK data from `/nltk_data/`.
- Selectors: prefer roles and labels (`get_by_role`, `get_by_label`), which also checks accessibility; add `data-testid` only where no accessible name exists.
- Skips: a browser test may skip only when Chromium is genuinely unavailable, with a reason; never to get green.

## Quality checklist

- [ ] Tests run against the real production build output, not a dev mock.
- [ ] Zero console errors and page errors on every tested page.
- [ ] Displayed numbers are asserted against the JSON files.
- [ ] Methodological labels and attribution are asserted.
- [ ] Pyodide readiness and specific NLTK outputs asserted, with an error-path test.
- [ ] Network log shows pasted text never leaves the browser.
- [ ] Desktop and mobile viewports covered.
- [ ] Screenshots saved; results reported with exact counts.

## Common pitfalls

- Fixed `sleep` waits for Pyodide; wait for a readiness message or DOM state instead.
- Asserting only that a page "loads" (title present).
- Testing against `file://` URLs, where `fetch` and module workers behave differently; always serve over HTTP.
- Forgetting the CDN dependency in CI: Pyodide comes from jsDelivr, so a network-restricted runner will fail for environmental reasons; report that as not run, not as passed.
- Installing Playwright into the Netlify `requirements.txt`.

## Who holds this skill

- **Expert ★:** Quality (`qa-engineer`).
- **Working:** Pyodide (`pyodide-engineer`), Interface (`frontend-engineer`).

## References

- Project: [docs/netlify-architecture.md](../../../docs/netlify-architecture.md) §2.4–2.5, §4.7–4.8, [docs/technical-recommendations.md](../../../docs/technical-recommendations.md), [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md) (privacy and UI requirements)
- Knowledge: `knowledge/qa-engineer/`, `knowledge/pyodide-engineer/`, `knowledge/frontend-engineer/`
- Related skills: `automated-testing`, `netlify-deployment`, `pyodide-browser-python`, `frontend-accessibility`
- Official (Verified: 2026-12-03): [Playwright for Python: installation and pytest plugin](https://playwright.dev/python/docs/intro); [Pyodide: using Pyodide in a web worker](https://pyodide.org/en/stable/usage/webworker.html); [Netlify Deploy Previews](https://docs.netlify.com/deploy/deploy-types/deploy-previews/)
