---
name: privacy-by-design
description: Keep EDUINTEL privacy-preserving by architecture - user-pasted text in "Analyze Your Own Research" is processed only in the browser (Pyodide worker + JS matcher) and never sent, logged or stored; no analytics on content; no author profiles or leaderboards; enforced with a Content-Security-Policy in netlify.toml. Use when building or reviewing the analyser page, its Web Worker, netlify.toml headers, any analytics or third-party script, localStorage use, author/institution views, or the privacy notice.
---

# Privacy by Design

## Purpose

Users may paste unpublished manuscripts, student work or confidential reports into the analyser. Published records also contain personal data (author names). EDUINTEL protects both by design: the architecture makes leaking user text impossible rather than merely discouraged, and the data model contains no per-person aggregates. A promise in the UI is not enough; the CSP and the code must make it verifiable.

## When to use / when not to

Use it when:
- building `site/analyze.html` (or the analyser route), the module Web Worker (`site/js/pyodide-worker.mjs`, ADR-0002, running Pyodide 314.0.8 + nltk 3.9.4) and the JS EntityRuler matcher;
- editing `netlify.toml` `[[headers]]`;
- adding any third-party script, font, analytics, error reporting or CDN;
- adding a "save my text" or history feature;
- designing any view that groups by author or institution.

Do not use it for:
- copyright of abstracts (see `research-ethics-licensing`);
- general accessibility of the page (see `frontend-accessibility`).

## Procedure

1. **Data flow first.** Draw the analyser's flow: textarea → `postMessage` to the module worker → Pyodide/NLTK + JS pattern matcher over `site/data/entity_patterns.json` → results back to the main thread → DOM. There must be no `fetch`, `XMLHttpRequest`, `sendBeacon`, WebSocket or form submission that carries the text. The only network requests are static assets: Pyodide from jsDelivr, NLTK data zips from `site/nltk_data/`, JSON from `site/data/`.
2. **No persistence by default.** No `localStorage`, `sessionStorage`, IndexedDB or cookies holding text. An opt-in "remember my text on this device" is allowed only with an explicit checkbox and a "clear" button.
3. **No analytics on content.** No analytics or session-replay script on the analyser route at all. Elsewhere, if analytics is ever added, it must not capture input values, URLs with query text, or DOM snapshots.
4. **Content-Security-Policy** for the analyser path in `netlify.toml`. Starting point to test, not a verified policy (`docs/netlify-architecture.md` marks the minimal Pyodide CSP as untested); tighten after measuring what Pyodide actually requests:

```toml
[[headers]]
  for = "/analyze*"
  [headers.values]
    Content-Security-Policy = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self'; font-src 'self'; form-action 'none'; base-uri 'self'; frame-ancestors 'none'"
    Referrer-Policy = "no-referrer"
    Permissions-Policy = "camera=(), microphone=(), geolocation=()"
```

   Verify in a headless browser (Playwright) that the analyser works under this policy and that the console shows no CSP violations. If Pyodide is self-hosted later, drop jsDelivr from the policy.
5. **Plain-language notice** next to the input box: "Your text is processed in your browser and never leaves this device." Link to the privacy page, which explains sources, purpose, the absence of tracking, and a correction contact.
6. **Errors stay local.** Error messages and worker exceptions are shown to the user, never posted to a logging service, and never echo large chunks of the user's text into URLs.
7. **People in the corpus.** Author names appear only inside citations. Build no author profiles, rankings, "most prolific researcher" or institution leaderboards (institution counts appear only via search or an alphabetical table, ADR-0005), and no searchable index of NER-extracted person names. A bibliographic author search over citation metadata that returns records only is allowed (ADR-0005). The data model ships no per-author aggregates. Geography and institution facets describe records, labelled "as reported in affiliations".
8. **Test it.** A browser test (`tests/browser/`) types a unique canary string, runs the analysis, and asserts that no network request body or URL contains it, and that storage is empty afterwards.

## EDUINTEL conventions

- Netlify Functions are not used for the analyser; there is no server endpoint that could receive text.
- The worker is a **module** worker; Pyodide loads with `loadPackage('nltk')`; `nltk.download()` is never called in the browser.
- The JS matcher is labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
- The "Report a misclassification" link is a mailto or issue-tracker link, so the site itself collects nothing.
- GDPR orientation (high level, not legal advice): author names are personal data (Art. 4(1)); purpose limitation and data minimisation apply; Art. 14(5)(b) research exemption is subject to Art. 89(1) safeguards.

## Quality checklist

- [ ] No code path sends user text over the network (code review + canary browser test).
- [ ] CSP header present on the analyser route and verified with zero violations.
- [ ] No analytics, tag manager or third-party fonts on the analyser route.
- [ ] Storage empty after analysis unless the user opted in.
- [ ] Privacy notice visible next to the input and on a dedicated page.
- [ ] No per-author or leaderboard data in `site/data/`.
- [ ] No API keys or secrets in the repo or in `site/`.

## Common pitfalls

- A Google Fonts or analytics snippet added to the shared page template, which then loads on the analyser page.
- Putting user text in the URL hash or query to "share results".
- Logging worker errors with the input attached.
- An "Researcher Explorer" that quietly becomes an author ranking.
- A CSP that is so loose (`connect-src *`) that it proves nothing.

## Who holds this skill

- ★ Expert: **Ethics** (`research-ethics`).
- ○ Working: **Pyodide** (`pyodide-engineer`), **Interface** (`frontend-engineer`), **Architect** (`software-architect`), **Netlify** (`netlify-engineer`).

## References

- `docs/ethics-and-responsible-research.md` §2.4 (privacy), §3.5, §3.8, R9
- `docs/netlify-architecture.md` (headers, Pyodide loading, no runtime Python)
- `docs/technical-recommendations.md` §4.1
- `knowledge/research-ethics/`, `knowledge/pyodide-engineer/`, `knowledge/netlify-engineer/`
- Netlify custom headers: https://docs.netlify.com/manage/routing/headers/
- MDN Content-Security-Policy: https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy
- Pyodide documentation: https://pyodide.org/en/stable/
- GDPR Art. 4: https://gdpr-info.eu/art-4-gdpr/ · ACM Code 1.6: https://www.acm.org/code-of-ethics
