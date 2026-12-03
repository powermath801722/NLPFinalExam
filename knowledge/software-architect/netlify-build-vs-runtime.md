# Netlify build vs runtime: what can run where (architect's summary)

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 against docs.netlify.com (details and limits live in `knowledge/netlify-engineer/`)

## The execution matrix

| Phase | Who runs it | Languages | Python? | What EDUINTEL does there |
|---|---|---|---|---|
| Developer machine | team members, on demand | anything | yes | `pipeline/acquisition/` calls OpenAlex/ERIC with rate limits, dedups, screens, writes a dated snapshot to `data/raw/` and a manifest to `data/metadata/`; annotation and benchmark work |
| Netlify build | Netlify build VM (Ubuntu 24.04 Noble), once per deploy | Bash command; Python, Node, Go ... from the image | **yes, full CPython** | `pip install -r requirements.txt` (automatic), then `python -m pipeline.build`: NLTK + spaCy + classifiers + scikit-learn → `site/data/` JSON + NLTK zips + entity patterns |
| Deploy | Netlify | none (upload and atomic publish) | no | `site/` is uploaded; header rules applied |
| Request time (CDN) | Netlify edge | none for static files | no | serve files, apply headers |
| Netlify Functions | Netlify, per request | TypeScript, JavaScript, Go | **no** | not used |
| Edge Functions | Netlify edge, per request | TypeScript/JavaScript on Deno, 50 ms CPU | **no** | not used |
| Netlify Server (Early Access) | long-lived | Node.js | **no** | not used (would be an application server) |
| Visitor's browser | the visitor's device | HTML/CSS/JS; WebAssembly | **Pyodide** (CPython 3.14.2 in WebAssembly) | static app + SVG charts; "Analyze Your Own Research" runs nltk 3.9.4 in a module worker; JS matcher applies exported spaCy patterns |

Key documentation points behind the matrix:

- The build command "runs in the Bash shell" and the build image is "based on Ubuntu version 24.04 (also called Noble Numbat)" ([Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/), [Available software](https://docs.netlify.com/build/configure-builds/available-software-at-build-time/)).
- `requirements.txt` in the base directory is installed with `pip install` ([Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python)).
- "Only files in the publish directory are deployed" ([Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/#definitions)).
- Static responses "can only change with new deploys" ([Caching overview](https://docs.netlify.com/build/caching/caching-overview/)).
- Functions are offered in TypeScript, JavaScript and Go (Lambda-compatible API) ([Get started with Functions](https://docs.netlify.com/build/functions/get-started/)); defaults 60 s synchronous, 1024 MB ([Functions configuration](https://docs.netlify.com/build/functions/configuration/)).
- Edge Functions are TypeScript/JavaScript on Deno with 50 ms CPU per request ([Edge Functions overview](https://docs.netlify.com/build/edge-functions/overview/), [limits](https://docs.netlify.com/build/edge-functions/limits/)).
- Netlify Server runs Node.js and "is in Early Access" ([Netlify Server](https://docs.netlify.com/build/server/)).

## Architectural consequences

1. **Compute moves left.** Anything that needs spaCy or scikit-learn happens in the build. The cost of a feature is build minutes (not billed as a separate metric on credit plans) plus JSON bytes, never per-request compute.
2. **The build must be hermetic.** It reads only committed inputs (`data/raw/`, `data/annotations/`, `nlp/patterns/`, `nlp/lexicons/`) and pinned packages; it makes no API calls. Two builds of the same commit should produce the same `data_version` hash.
3. **The only network dependency at runtime is jsDelivr** for Pyodide; everything else is same-origin.
4. **User text never leaves the browser.** There is no endpoint that could receive it; the CSP's `connect-src` makes that enforceable (see `static-site-security.md`).
5. **Parity is partial by design.** Corpus records have real spaCy output; user text gets real NLTK (same 3.9.4 version as the build) plus the JS pattern matcher, and the UI labels the difference.

## Failure modes to design for

| Failure | Where it shows | Design response |
|---|---|---|
| Build exceeds the (UNVERIFIED, ~15 min) timeout | Deploy log | keep the pipeline to a few minutes; cache nothing fragile; profile spaCy batch size |
| Package drift between builds | different JSON from the same commit | exact pins; print `pip freeze`; compare `data_version` |
| jsDelivr outage | Analyze panel cannot start | clear error message in the panel; corpus pages unaffected |
| Stale tab after deploy | 404 on a versioned shard | detect and prompt reload |

## How this applies to EDUINTEL

Use this matrix when reviewing any proposal: if it needs Python at request time, it is out of scope; if it needs Python on user text, it must work in Pyodide (NLTK yes, spaCy no); otherwise it belongs in `pipeline.build`. Every exception requires an ADR.

## Sources

- Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Available software at build time: https://docs.netlify.com/build/configure-builds/available-software-at-build-time/ (Verified: 2026-12-03)
- Manage dependencies: https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Verified: 2026-12-03)
- Caching overview: https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03)
- Get started with Functions: https://docs.netlify.com/build/functions/get-started/ (Verified: 2026-12-03)
- Functions configuration: https://docs.netlify.com/build/functions/configuration/ (Verified: 2026-12-03)
- Edge Functions overview and limits: https://docs.netlify.com/build/edge-functions/overview/, https://docs.netlify.com/build/edge-functions/limits/ (Verified: 2026-12-03)
- Netlify Server: https://docs.netlify.com/build/server/ (Verified: 2026-12-03)
- Detailed notes: `knowledge/netlify-engineer/runtime-constraints-and-functions.md`, `python-build-environment.md`
