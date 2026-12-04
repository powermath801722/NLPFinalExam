# EDUINTEL privacy notice

**Status:** Phase 1 text for the site's privacy page, by Ethics, 2026-12-04. It describes how the site is *designed* to behave. Parts marked `[TO VERIFY]` are claims that tests or the deployed headers must confirm before the page is published. This is not legal advice.

## 1. Research question

What must visitors, users of the "Analyze Your Own Research" page and the people named in the indexed literature be told about personal data, and what design promises can we make and check?

## 2. Notice text (for `site/privacy.html`)

> ### Privacy notice
>
> **What EDUINTEL is.** EDUINTEL is a descriptive map of published research on AI in education. It is a course project. It does not test whether AI interventions work.
>
> **Text you paste into "Analyze Your Own Research".** Your text is processed in your browser and is never sent to us or to anyone else. The analysis runs on your device, in a background browser worker. We have no server that could receive it. The page does not store your text unless you tick an opt-in box, and then only on your device, with a "clear" button. To use the page your browser downloads program files and language data from this site and from the jsDelivr content network (Pyodide). Those downloads do not include your text.
>
> **No analytics, no cookies.** EDUINTEL uses no analytics, advertising, tracking scripts, third-party fonts or cookies. We do not know who visits or what they do. `[TO VERIFY by browser test]`
>
> **What the hosts can see.** Like any website, the site's host (Netlify) and the content network that serves Pyodide (jsDelivr) receive standard technical request data such as your IP address and browser type when your browser loads a file. We do not receive or use that data. Their own policies apply: [Netlify privacy policy](https://www.netlify.com/privacy/) and [jsDelivr](https://www.jsdelivr.com/terms/privacy-policy-jsdelivr-net). `[UNVERIFIED: not fetched; check the exact URLs and wording before publishing]`
>
> **People in the research records.** The records come from OpenAlex and ERIC and describe published works. Author names are personal data. We show them only inside a work's citation. We do not build author profiles, rankings, "most prolific" lists or person-level scores. Searching by author name returns the matching works only, as a library catalogue does. Institution and country counts describe records "as reported in affiliations" and are never shown as a ranked list. We do not extract or index the names of people mentioned inside abstracts, and we do not try to identify study participants or schools.
>
> **Why we hold this data.** To produce a scholarly, descriptive map of published literature. We keep only what the citations and counts need.
>
> **Corrections and removal.** If something about you or your work is wrong, or you want an abstract excerpt or a record removed, open an issue at https://github.com/powermath801722/NLPFinalExam/issues with the label `privacy`, `takedown` or `correction`. Please do not post sensitive details in the issue: give the record id and say what is wrong. We aim to hide disputed text first and decide within 15 working days (a team target). See the [data and licensing policy](data-licensing.md).
>
> **Changes.** The date of the last change is shown at the foot of this page.

## 3. The short notice on the Analyze page (exact text)

Place next to the input box, visible without scrolling, linked to the privacy page:

> **Your text stays on your device.** It is analysed in your browser and is never uploaded or stored by EDUINTEL. No cookies, no analytics. [Privacy notice](privacy.html)

Second line under the results, labelling the method (from `CLAUDE.md` §6):

> Computed in your browser: NLTK (in Pyodide) and a JavaScript matcher using spaCy-style patterns. This is not the spaCy model.

## 4. Content-Security-Policy summary

`[RECOMMENDATION]`, a starting point from `.claude/skills/privacy-by-design/SKILL.md`. **It has not been tested with Pyodide 314.0.8** (`knowledge/research-ethics/privacy-by-design-browser-csp.md`; `docs/netlify-architecture.md` marks the minimal CSP untested). Netlify engineer sets it in `netlify.toml` for `/analyze*` and for the worker script, first as `Content-Security-Policy-Report-Only`, then enforcing once a headless-browser run shows no violations.

| Directive | Value | Effect |
|---|---|---|
| `default-src` | `'self'` | Everything not listed loads only from our own origin |
| `script-src` | `'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net` | Our scripts, WebAssembly, and the pinned Pyodide CDN; no inline scripts |
| `worker-src` | `'self' blob:` | Our module worker (`blob:` only if the test shows it is needed) |
| `connect-src` | `'self' https://cdn.jsdelivr.net` | Network requests only to our origin and the CDN; the main control against sending text out |
| `img-src` / `style-src` / `font-src` | `'self'` (and `data:` for images) | No third-party images, styles or fonts |
| `form-action` | `'none'` | No form can submit |
| `base-uri` | `'self'` | |
| `frame-ancestors` | `'none'` | Page cannot be framed |

Also `Referrer-Policy: no-referrer` and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.

**Limit of the guarantee.** `connect-src` still allows jsDelivr, so a header alone cannot prove that no text is sent there. The promise rests on the combination of: the CSP, public source code with no upload path, no server endpoint to receive text, and a browser test (below). If Pyodide is later self-hosted, remove jsDelivr from the policy and from the notice.

## 5. How the promise is checked

| Check | Where | Phase |
|---|---|---|
| A canary string typed into the Analyze box appears in no request URL or body, and browser storage is empty afterwards | `tests/browser/` (Playwright) | QA, Phase 10 |
| Zero CSP violations in the console on `/analyze` | `tests/browser/` | QA, Phase 10 |
| No `fetch`, XHR, `sendBeacon`, WebSocket or form carries user text | code review of `site/js/` and the worker | Ethics, Phase 10 |
| No third-party script, font or analytics tag in any page template | `grep -rn "<script\|<link" site/*.html` plus review | Ethics, Phase 10 |
| No per-author or leaderboard fields in `site/data/` | schema review and a unit test | Pipeline, Phase 10 |
| No API keys in the repo or `site/` | secrets scan | QA, Phase 10 |

## 6. Limitations and uncertainties

* This notice makes design promises. (Updated 2026-12-04 by Meta, audit MA-011: the site now exists and some checks in §5 have run: a privacy canary on the Analyze page found 0 leaks in 29 requests, Chromium only, n = 1 run (`reports/test-report.md` §2), and the enforced CSP header gave 0 CSP violations in Chromium (`docs/browser-analysis.md`). Firefox, WebKit and a deployed Netlify preview are not verified.) Each promise must be backed by the checks in §5 before launch.
* The CSP is untested. How a module worker's own response headers govern its fetches was not verified (`knowledge/research-ethics/privacy-by-design-browser-csp.md`).
* Netlify and jsDelivr data handling is outside our control and was not fetched here.
* Whether GDPR applies to the project lead's or any visitor's situation is not decided here. The high-level orientation (Art. 4(1) author names are personal data; Art. 5 principles; Art. 14(5)(b) and Art. 89(1) for research) is in `knowledge/research-ethics/gdpr-basics.md` and is not legal advice.
* OpenAlex and ERIC are the original sources of the author data; correcting it at the source fixes it in EDUINTEL only at the next snapshot.

## 7. Sources

- Project: ADR-0005 (`docs/adr/0005-privacy-safe-researcher-explorer.md`); `docs/ethics-and-responsible-research.md` §2.4; `.claude/skills/privacy-by-design/SKILL.md`; `knowledge/research-ethics/privacy-by-design-browser-csp.md`, `gdpr-basics.md`, `takedown-notice-policy.md`.
- [MDN, Content-Security-Policy header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy): directives and `'wasm-unsafe-eval'`. Verified 2026-12-03 via the knowledge note; not re-fetched.
- [GDPR Art. 4](https://gdpr-info.eu/art-4-gdpr/), [Art. 25](https://gdpr-info.eu/art-25-gdpr/): verified 2026-12-03 via the knowledge notes; not re-fetched.
- [ACM Code of Ethics 1.6](https://www.acm.org/code-of-ethics): minimum personal information. Verified 2026-12-03 via the knowledge note.
