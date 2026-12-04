# EDUINTEL on Netlify: what runs where

Status: research note. Date verified: 2026-12-03.
Scope: the EDUINTEL AI-in-education research intelligence platform. NLP libraries: NLTK and spaCy (Python). Hard constraint: it is deployed on Netlify and uses no external application server.

Conventions in this document:
- **[VERIFIED]** means the claim was checked against the linked page, or measured by us on 2026-12-03.
- **[UNVERIFIED]** means we could not confirm the claim from an official source. Do not rely on it until you confirm it yourself, for example in the first Netlify deploy log.
- **[ESTIMATE]** means a number we calculated, not one we measured on Netlify.

---


> **Superseded in part by ADR-0001 and ADR-0003 (2026-12-04):** the snapshot path is `data/raw/snapshot-YYYY-MM-DD.json`, acquisition runs as `python -m pipeline.acquisition`, and `/data/*` and `/nltk_data/*` keep Netlify's default revalidating cache (no `immutable`, because the names are not content-hashed). Examples below that use `data/snapshots/`, `acquire.py` or long immutable caching are the original research and are not the build plan.

## 1. Research question

> Given that EDUINTEL must use Python NLP (NLTK and spaCy) and must be deployed on Netlify with no external application server, **exactly what code can run in each phase and execution environment**: local development, Netlify build, deployment, runtime requests, Netlify Functions, Netlify Edge Functions, and the visitor's browser? What is the architecture that gives real NLTK/spaCy results for the corpus and still lets users analyse their own text?

Sub-questions:
1. Netlify build: which Python version is the default, how do we pin it, is `requirements.txt` installed automatically, and what are the limits?
2. Can Python run at request time on Netlify (Functions, Edge Functions, or the new Netlify Server)?
3. Can NLTK and spaCy run in the browser through Pyodide? How large is the download, and does `nltk.download()` work there?
4. What is the best honest way to offer spaCy-like features for user-supplied text?

---

## 2. Detailed findings

### 2.1 Execution-environment matrix

| Phase / environment | What can run | Python (NLTK/spaCy)? | Evidence |
|---|---|---|---|
| **Local development** (developer laptop) | Anything. Full CPython plus NLTK, spaCy and `en_core_web_sm`. Corpus acquisition scripts (API calls to OpenAlex and similar). `netlify dev` gives a local proxy with headers, redirects, env vars and Functions. `netlify build` mimics a Netlify build locally. | **Yes, full** | [Local development](https://docs.netlify.com/api-and-cli-guides/cli-guides/local-development/): "the CLI provides a proxy server that includes edge logic for custom headers and redirects, environment variables, and Netlify Functions". [Get started with CLI, Run builds locally](https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/): "You can run builds in Netlify CLI to mimic the behavior of running a build on Netlify". |
| **Netlify build** (CI VM, once per deploy) | The build command runs in Bash on an Ubuntu 24.04 (Noble) build image. Python, pip and Pipenv are available. `requirements.txt` in the base directory is installed with `pip install` automatically. Arbitrary build commands run; EDUINTEL uses `python -m pipeline.build`. | **Yes, full CPython.** This is the only place on Netlify where real spaCy runs. | [Available software at build time](https://docs.netlify.com/build/configure-builds/available-software-at-build-time/): "Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)". [Manage dependencies, Python](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python). [Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/): "The build command runs in the Bash shell". |
| **Deployment** (upload and atomic publish) | No user code runs. The contents of the publish dir are uploaded to the CDN and published atomically. `_headers` and `_redirects` (or `netlify.toml`) rules are applied. | No | [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/): "Netlify enforces a strict concept of atomic deploys". [Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/): "Only files in the publish directory are deployed". |
| **Runtime requests** (visitor hits the site) | Static files are served from the CDN cache. Headers and redirects are applied. No Python. | No | [Caching overview](https://docs.netlify.com/build/caching/caching-overview/): "Static asset responses can only change with new deploys." |
| **Netlify Functions** (serverless) | **TypeScript, JavaScript (Node.js), Go.** Defaults: 60 s synchronous limit, 1024 MB memory, 6 MB buffered payload. Background functions get 15 min. | **No. Python is not a supported Functions language.** | [Get started with functions](https://docs.netlify.com/build/functions/get-started/) offers only the TypeScript, JavaScript and Go tabs. Go: "use the Lambda-compatible functions API". [Configuration for functions](https://docs.netlify.com/build/functions/configuration/): defaults table. |
| **Netlify Server** (new, Early Access) | A long-lived **Node.js** server (Express, Hono and similar) at `netlify/server/index.ts`. | **No.** "Servers run on Node.js, so you write them in JavaScript or TypeScript." It would also be an "application server", which the project rules out. | [Server](https://docs.netlify.com/build/server/), [Get started](https://docs.netlify.com/build/server/get-started/), [Limits](https://docs.netlify.com/build/server/limits/) ("Netlify Server is in Early Access"). |
| **Edge Functions** | **TypeScript and JavaScript** in a **Deno**-based runtime. Limits: 20 MB compressed code, 512 MB memory, **50 ms CPU per request**. WebAssembly is supported. | **Practically no.** Pyodide needs seconds of CPU to start (see §2.4), which is far above 50 ms per request. | [Edge Functions overview](https://docs.netlify.com/build/edge-functions/overview/): "Using TypeScript and JavaScript ... a secure runtime based on Deno". [Edge Functions limits](https://docs.netlify.com/build/edge-functions/limits/). |
| **Browser** (visitor's device) | Static HTML, CSS and JS; precomputed JSON; **Pyodide 314.0.8 (CPython 3.14.2 in WebAssembly)** with **NLTK 3.9.4 + regex**. JS libraries (compromise, wink-nlp, custom matchers). | **NLTK: yes (tested live). spaCy: no.** spaCy and its compiled dependencies are not in the Pyodide distribution, and PyPI has no wasm wheels for them. | §2.4 and §2.5 below. Lockfile: <https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json> |

**Bottom line [VERIFIED]:** on Netlify, Python runs **only at build time**. At request time, nothing on Netlify's side can run Python: Functions, Edge Functions and Server are all JS/TS (or Go for Functions). The only runtime Python is **Pyodide in the visitor's browser**, which supports NLTK and does not support spaCy.

### 2.2 Netlify build: Python facts

| Fact | Status | Quote / source |
|---|---|---|
| Build image OS is Ubuntu 24.04 Noble | [VERIFIED] | "Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)" ([Available software](https://docs.netlify.com/build/configure-builds/available-software-at-build-time/)) |
| Default Python version | [VERIFIED] the docs list only **`3.x`**. [UNVERIFIED] the exact minor or patch version. | Table row: "Python \| `3.x` \| Any official Python version \| Build environment variable `PYTHON_VERSION`, `Pipfile` file, or `runtime.txt` file". The Noble image source is not public: the public `netlify/build-image` repo has only `trusty`/`xenial`/`focal` branches and an archive note from 2023-01-25. The old Focal script had `PIPENV_DEFAULT_PYTHON_VERSION=3.8`, but that is **outdated** and must not be repeated as current. |
| Pin with the `PYTHON_VERSION` env var | [VERIFIED] | "Set a `PYTHON_VERSION` environment variable" ([Manage dependencies](https://docs.netlify.com/build/configure-builds/manage-dependencies/#python)) |
| Pin with `runtime.txt` | [VERIFIED] | "Add a `runtime.txt` file to the site's base directory ... The file must include the version number _only_: `x.y`, with no trailing newline." |
| Pin with a `Pipfile` | [VERIFIED] | "`runtime.txt` overrides `Pipfile`" |
| `.python-version` file | [UNVERIFIED] / **not documented** | Netlify's docs do not list `.python-version` for Python. They do list `.nvmrc`/`.node-version` for Node and `.ruby-version` for Ruby. Do not rely on it. |
| `requirements.txt` is auto-installed | [VERIFIED] | "This creates a `requirements.txt` file that Netlify will use to install your dependencies by running `pip install`." and "If the site's base directory includes both a `requirements.txt` file and a `Pipfile`, Netlify will run `pip install` ... and ignore the dependencies in the `Pipfile`." |
| Dependency cache | [VERIFIED] general behaviour. [UNVERIFIED] which pip directories Noble caches. | "After the initial build, we'll cache the dependencies so we don't have to install them every time" ([Dependency cache](https://docs.netlify.com/build/configure-builds/manage-dependencies/#dependency-cache)). The archived Focal script cached `$NETLIFY_CACHE_DIR/.cache/pip`. We could not inspect the Noble equivalent. |
| Default build timeout | [UNVERIFIED in current docs] **15 min** default, raisable by support. | Not stated on any current docs.netlify.com page we fetched. Netlify staff on the forum: "I've increased the build timelimit for the site to 30 minutes (from the default 15 minutes)" ([answers.netlify.com, Apr 2024](https://answers.netlify.com/t/extending-build-time/116675)). The "18 min" figure could not be found and should not be quoted. |
| Build memory / CPU | [UNVERIFIED] | Not found in the current docs. Our pipeline needs about 0.5–1 GB RAM (spaCy `en_core_web_sm`), so this should not matter. |
| `netlify.toml` `[build]` keys | [VERIFIED] | "`base` ... `publish` ... `command` ... `environment` ... `processing`" and `[build.environment] VARIABLE = "value"` ([File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/)) |
| Only the publish dir is deployed | [VERIFIED] | "Only files in the publish directory are deployed" ([Build overview](https://docs.netlify.com/build/configure-builds/overview/)) |
| Node default on the build image | [VERIFIED] | Node.js `24` ([Available software](https://docs.netlify.com/build/configure-builds/available-software-at-build-time/)) |

### 2.3 Netlify runtime, deploy and plan limits

| Item | Value | Status / source |
|---|---|---|
| Functions languages | TypeScript, JavaScript, Go (Go through the Lambda-compatible API) | [VERIFIED] [Get started with functions](https://docs.netlify.com/build/functions/get-started/), [Lambda compatibility](https://docs.netlify.com/build/functions/lambda-compatibility/) |
| Functions: synchronous / scheduled / background limits | 60 s / 30 s / 15 min, not configurable | [VERIFIED] [Configuration for functions](https://docs.netlify.com/build/functions/configuration/) |
| Functions: memory | 1024 MB default. 1024–4096 MB configurable on credit-based Pro/Enterprise only | [VERIFIED] same page |
| Functions: payloads | 6 MB buffered (about 4.5 MB for binary), 20 MB streamed, 256 KB background | [VERIFIED] same page |
| Functions: unzipped bundle size limit | Not stated on the pages fetched | [UNVERIFIED]. Irrelevant here because we use no Python Functions. |
| Edge Functions | Deno runtime, TS/JS; 20 MB compressed code; 512 MB memory; 50 ms CPU per request; 40 s response-header timeout | [VERIFIED] [Edge Functions limits](https://docs.netlify.com/build/edge-functions/limits/) |
| Edge Functions and custom headers | "If a site is using Netlify's Custom Headers ... they will not apply to edge functions." | [VERIFIED] same page |
| Deploy file limits | "While Netlify doesn't have a limit on the number of files per deploy, we do have a limit of 54,000 files per directory." | [VERIFIED] [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/) |
| Many-file deploys | "Sites with tens of thousands of html files can lead to long processing times." | [VERIFIED] [Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/) |
| Custom headers | `_headers` file in the publish dir, or `[[headers]]` in `netlify.toml`. They apply only to files Netlify serves from its own store, not to function output. | [VERIFIED] [Custom headers](https://docs.netlify.com/manage/routing/headers/) |
| Default static caching | `Cache-Control: public, max-age=0, must-revalidate` (browser) and `Netlify-CDN-Cache-Control: public, s-maxage=31536000, must-revalidate`. The CDN cache is invalidated on each deploy. | [VERIFIED] [Caching overview](https://docs.netlify.com/build/caching/caching-overview/) |
| Plans (credit-based, accounts since 2025-09-04) | Free: **300 credits/month, hard limit**. Production deploy: **15 credits each**. Deploy Previews and branch deploys: 0. Bandwidth: **20 credits/GB**. Web requests: 2 credits per 10,000. Compute: 10 credits/GB-hour. | [VERIFIED] [How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/) |
| Build minutes | "Build minutes are not calculated as their own metric in our Credit-based pricing plans." | [VERIFIED] [Billing FAQ for credit-based plans](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/billing-faq-for-credit-based-plans/) |

What the credit figures mean for EDUINTEL [ESTIMATE]: on the Free plan, about 20 production deploys a month would use the whole 300 credits if nothing else were consumed. Each GB served costs 20 credits. Self-hosting Pyodide (about 7.5 MB per cold visitor) would therefore cost roughly 0.15 credits per cold visitor. Loading Pyodide from jsDelivr keeps those bytes off the Netlify bandwidth bill. Use Deploy Previews (0 credits) for iteration.

### 2.4 Pyodide: version, packages, sizes

**Version [VERIFIED]:**
- npm `pyodide` dist-tags: `latest` = **314.0.8**, released 2026-11-13; `next` = 315.0.0-alpha.3.
- `pyodide-lock.json` `info`: `{"python": "3.14.2", "platform": "emscripten_5_0_3", "abi_version": "2026_0"}`, with 357 packages.
- Changelog for 314.0.0 (2026-06-09): "Upgraded to Python 3.14.2".
- Breaking change in 314.0.0: "`pyodide.asm.js` has been renamed to `pyodide.asm.mjs` ... Classic (non-module) workers: No longer supported". A Web Worker must therefore be created with `{ type: "module" }`. Source: <https://pyodide.org/en/stable/project/changelog.html>.

**Package availability in Pyodide 314.0.8 [VERIFIED from the lockfile]:**

| Package | In Pyodide? | Version / file |
|---|---|---|
| nltk | **Yes** | 3.9.4, `nltk-3.9.4-py3-none-any.whl`. Lockfile `depends: ["regex"]`. |
| regex | **Yes** | 2026.3.32, `regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl` |
| spacy | **No** | absent |
| thinc, blis, cymem, preshed, murmurhash, srsly, wasabi, catalogue, weasel, typer, langcodes | **No** | absent |
| numpy, scikit-learn, joblib, click, tqdm, pydantic, micropip, pyodide-http | Yes | e.g. numpy 2.4.6, scikit-learn 1.8.0, pyodide-http 0.2.2 |

PyPI check [VERIFIED]: spaCy 3.8.18, thinc 10.0.0, blis 1.3.4, cymem 2.0.16, preshed 3.0.15 and murmurhash 1.0.16 publish **no** `emscripten`/`wasm32` or pure-Python wheels. Only srsly 3.0.1 has a `py3-none-any` wheel. `micropip.install("spacy")` therefore cannot work. **spaCy in Pyodide is not feasible** without building a custom Pyodide distribution with five or more Cython/C extensions cross-compiled, which is out of scope for this project.

**Download sizes from cdn.jsdelivr.net, v314.0.8 [VERIFIED by curl, 2026-12-03]:**

| File | Uncompressed bytes | Over the wire (brotli/gzip, as served) |
|---|---:|---:|
| `pyodide.mjs` | 17,758 | 7,220 |
| `pyodide.asm.mjs` | 1,250,259 | 262,080 |
| `pyodide.asm.wasm` | 9,597,892 | 3,439,687 |
| `python_stdlib.zip` | 2,545,550 | 2,505,155 |
| `pyodide-lock.json` | 119,077 | 24,708 |
| `nltk-3.9.4-py3-none-any.whl` | 1,244,614 | 1,227,619 |
| `regex-2026.3.32-...wasm32.whl` | 203,281 | 203,286 |
| **Total Pyodide + NLTK** | **~14.98 MB** | **~7.67 MB** |

(`pyodide.asm.js` now returns 404, because it was renamed to `.mjs`.) jsDelivr sends `cache-control: public, max-age=31536000` and `access-control-allow-origin: *` for these versioned URLs [VERIFIED], so repeat visits are served from the browser cache.

NLTK data we would ship as static files [VERIFIED sizes]:
- `vader_lexicon.zip`: 90,486 B.
- `punkt_tab` English only, repacked: 103,188 B. The full multi-language `punkt_tab.zip` is 4,319,076 B, so do not ship that.
- `stopwords` English only, repacked: 1,213 B.

**Does `nltk.download()` work in Pyodide? [VERIFIED: no]**

We tested it live (§2.5). `nltk.download("words", raise_on_error=True)` failed with:

```
RuntimeError: TLS not supported in this environment
```

The NLTK downloader also logged:

```
/lib/python3.14/site-packages/nltk/downloader.py:980: RuntimeWarning: Security Violation [pathsec.urlopen]: SSRF attempt to restricted IP 172.29.1.0
```

Chromium logged a failed Emscripten socket attempt:

```
WebSocket connection to 'ws://raw.githubusercontent.com:443/' failed
```

Pyodide has no real sockets. `urllib`/`http.client` cannot reach the network unless it is patched (for example with `pyodide-http`, which is in the distribution). Even then, NLTK's downloader would fetch from `raw.githubusercontent.com` at runtime, a third-party dependency we do not want. **Recommendation:** ship the needed NLTK data as static files in our own publish dir. Fetch them with `fetch`/`pyfetch`, write or unpack them into the Emscripten FS, and add the path to `nltk.data.path`. This is what the test does.

### 2.5 Live test: Pyodide + NLTK in headless Chromium [VERIFIED, 2026-12-03]

Setup:
- Test files: `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/site/index.html` (main thread) and `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/site/worker.html` + `worker.mjs` (module Web Worker).
- Driver: `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/drive.js`, Playwright 1.63.0 with headless Chromium. It used the agent HTTPS proxy through `launch({proxy})`. TLS worked without `ignoreHTTPSErrors`.
- Pages were served by `python -m http.server` with **no COOP/COEP headers**. Pyodide did not need cross-origin isolation.
- Pyodide was loaded from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`, followed by `pyodide.loadPackage(["nltk"])`.
- The NLTK data came from our local server:
  - `vader_lexicon.zip` was written as-is to `/nltk_data/sentiment/vader_lexicon.zip`. NLTK read it straight from the zip.
  - `punkt_tab_en.zip` and `stopwords_en.zip` were unpacked with `pyodide.unpackArchive(buf, "zip", {extractDir: "/nltk_data"})`.
  - Python then ran `nltk.data.path.insert(0, "/nltk_data")`.
- Python code: `import nltk; from nltk.sentiment.vader import SentimentIntensityAnalyzer`, then `word_tokenize`, `sent_tokenize` (punkt_tab) and `stopwords.words("english")`.

Results. Every run used a cold cache and a fresh browser context, on a datacenter link.

| Metric | Main-thread page (3 runs) | Module-worker page |
|---|---|---|
| `loadPyodide()` resolved | 2.59–2.70 s | – |
| `loadPackage(['nltk'])` done | 3.04–3.11 s | – |
| NLTK data in FS | 3.05–3.13 s | – |
| First NLP result (import nltk, VADER init, punkt load, analysis) | **4.45–4.76 s** | worker "ready" at **4.64 s**, first result at 4.69 s |
| Total bytes transferred | **7.51 MiB (≈7.87 MB)** | 7.51 MiB |
| Main-thread responsiveness | not measured (Python runs on the UI thread) | 93 of about 94 expected 50 ms timer ticks fired, so the **UI thread was not blocked** |

Output (excerpt):
- Python `3.14.2`, nltk `3.9.4`.
- Sentences split correctly. Tokens: `["Generative","AI","tutors",...,"bias","!"]`.
- VADER: sentence 1 compound `0.7269`, sentence 2 compound `0.0752`.
- Worker test sentence: compound `0.6124`.

**Errors:** none in the NLP path. The only failure was the deliberate `nltk.download()` probe, quoted in §2.4.

Caveats: these are datacenter timings. [ESTIMATE] On a 10 Mbit/s connection the 7.5 MiB alone takes about 6 s, so expect roughly 8–12 s to first result on a cold load. Warm loads come from the browser cache (1-year `max-age` on jsDelivr).

### 2.6 Build-time spaCy simulation (local, Python 3.13.18) [VERIFIED locally; not on Netlify]

- We ran `pip install` on `nltk==3.9.4`, `spacy==3.8.18` and `en_core_web_sm` from the GitHub release URL. It took **13 s** on a fast link, produced a **303 MB** venv and used **101 MB** of pip cache.
- The `en_core_web_sm-3.8.0-py3-none-any.whl` release asset is **12,806,118 B**.
- spaCy 3.8.18 ships manylinux x86_64 wheels for cp310 through cp315 [VERIFIED on PyPI], so Python 3.12 or 3.13 on Netlify will install binary wheels without compiling.
- `spacy.load("en_core_web_sm")` took 2.7 s. `nlp.pipe` processed 500 short (~45-word) docs in 1.67 s. [ESTIMATE] 2,500 abstracts of about 200–250 words should take well under 1 minute, far below a 15-minute build limit.
- NLTK version skew: PyPI's latest is **3.10.4**; Pyodide ships **3.9.4**. Pin `nltk==3.9.4` in the build so build-time and browser-side VADER and tokenizers are the same code.

### 2.7 Options for spaCy-like features on user text

| Option | What it gives | Size | License | Honesty / labelling | Verdict |
|---|---|---|---|---|---|
| **(a)** NLTK-only in the browser (Pyodide); spaCy only for the precomputed corpus | Real NLTK: tokenization, VADER, stopwords, n-grams, FreqDist, collocations. Real spaCy output (NER, noun chunks, lemmas) for corpus records, from the build. | ~7.5 MiB one-time (CDN) | NLTK Apache-2.0; Pyodide MPL-2.0 | Clear: "spaCy results available only for the precomputed corpus". | **Baseline. Always do this.** |
| **(b)** JS port of the EntityRuler gazetteer: export `ruler.patterns` (or `patterns.jsonl`) to JSON at build time and match in JS | The same domain entities (AI_TOOL, EDU_LEVEL, METHOD, …) on user text, consistent with the corpus labels. Phrase patterns plus a simple `LOWER`/`ORTH` token-pattern subset. | A few KB of JSON plus ~2–5 KB of JS [ESTIMATE] | Our own code | Label: "spaCy EntityRuler patterns, applied in-browser by a JS matcher — not spaCy". | **Recommended add-on.** |
| **(c1)** compromise | Rule-based English POS, nouns, people/places/orgs | npm `compromise` 14.21.0, **MIT**. `builds/compromise.min.js` is 348,065 B (132,748 B brotli) [VERIFIED] | MIT | It is not spaCy, and its tags and entities differ from spaCy's. | Optional; adds a third, inconsistent NLP system. |
| **(c2)** wink-nlp + `wink-eng-lite-web-model` | Tokenization, POS, NER, sentiment, lemmas in JS | `wink-nlp` 2.4.0 **MIT** (17,814 B raw core file). `wink-eng-lite-web-model` 1.8.1 **MIT**, npm unpackedSize 3,825,047 B. CommonJS, so it needs a bundler; bundled size not measured [UNVERIFIED]. | MIT | It is not spaCy. | Viable, but adds a bundler and another model that disagrees with spaCy. |
| **(d)** spaCy in Pyodide | — | — | — | — | **Not feasible.** spaCy, thinc, blis, cymem, preshed and murmurhash are absent from Pyodide 314.0.8 and have no wasm wheels on PyPI. |

**Recommendation: (a) + (b).**
- Run real spaCy for the whole corpus at build time.
- In the browser, run real NLTK through Pyodide for user text.
- Run a small JS matcher over the build-exported EntityRuler patterns, explicitly labelled as not spaCy.

This keeps every result traceable to the stated libraries. It adds no new NLP dependencies, and it never presents a JS model's output as spaCy output. Do not adopt (c), because it would introduce a third NLP system whose labels disagree with the corpus.

---

## 3. Technical implications

1. **"Netlify + Python" means "Python at build time".** Every spaCy-derived artifact (entities, noun chunks, lemmas, topic features, similarity) must be computed in the Netlify build (or locally) and published as static JSON. No request ever runs spaCy.
2. **Data acquisition must not run on Netlify builds.**
   - External APIs (OpenAlex and others) are rate-limited and non-deterministic. A 15-minute build limit [UNVERIFIED] and unreliable network make them a poor fit for the build.
   - Developers therefore run the acquisition script locally and commit a **versioned snapshot**, for example `data/snapshots/2026-12-01/records.jsonl` plus a `manifest.json` with query, date, counts and sha256.
   - The build only reads the snapshot, so builds are reproducible.
3. **User-text analysis is client-side only.** It is NLTK in Pyodide plus the JS gazetteer matcher. It costs a ~7.5 MiB cold download and ~3–5 s startup on a fast link (more on slow links). Load Pyodide **lazily**, only when the user opens the "Analyse your text" panel. Corpus browsing must not wait for it.
4. **Run Pyodide in a Web Worker.** Pyodide 314 requires a **module** worker (`new Worker(url, {type: "module"})`). Classic workers are no longer supported. Our test showed the UI thread stayed responsive while Python loaded in the worker.
5. **Version alignment.** Pin `nltk==3.9.4` in `requirements.txt` to match Pyodide 314.0.8's NLTK. Record both versions in `build-info.json` and show them in the UI's methodology page.
6. **NLTK data is our responsibility.**
   - The build needs `vader_lexicon`, `punkt_tab` and `stopwords`. Set `NLTK_DATA` and download them during the build (or vendor them in the repo).
   - The browser needs the same files under `/nltk_data/`, English-only repacks (~195 KB total).
   - `nltk.download()` cannot run in the browser.
7. **Caching headers.** Netlify's static default is `max-age=0, must-revalidate` for browsers. Put a content hash or the snapshot version in data file names (for example `data/v2026-12-01/records.json`) so they can be served `immutable` for a year. `index.html` stays revalidated.
8. **File-count limits are not an issue.** 2,500 per-record JSON files is far below the 54,000-files-per-directory limit, but chunked files (e.g. 25 shards of 100 records) are kinder to deploy time and HTTP request count.
9. **Credit budget (Free plan).**
   - Each production deploy is 15 of 300 credits/month, so iterate on Deploy Previews (0 credits).
   - Bandwidth is 20 credits/GB, so keep Pyodide on jsDelivr. The corpus JSON (a few MB, brotli-compressed by the CDN [UNVERIFIED: Netlify's compression behaviour is not stated on the pages we read]) is the main Netlify-served payload.

---

## 4. Implementation recommendations

### 4.1 Component diagram

```mermaid
flowchart LR
  subgraph DEV["Developer machine (local)"]
    A["acquire.py<br/>(OpenAlex etc. API calls)"] --> S[("data/snapshots/&lt;date&gt;/<br/>records.jsonl + manifest.json<br/>(committed to git)")]
    G["gazetteer/patterns.yml<br/>(EntityRuler patterns, committed)"]
  end
  subgraph BUILD["Netlify build VM (Ubuntu 24.04, CPython 3.13)"]
    P1["pip install -r requirements.txt<br/>(nltk==3.9.4, spacy==3.8.18,<br/>en_core_web_sm wheel URL)"] --> P2["python -m pipeline.build<br/>clean → NLTK (VADER, tokens, n-grams)<br/>→ spaCy (NER, noun chunks, lemmas, EntityRuler)<br/>→ aggregates (trends, topics, co-occurrence)"]
    P2 --> OUT["site/ (publish dir)<br/>index.html, js/app.js, js/pyodide-worker.mjs<br/>data/vX/index.json, records-*.json, aggregates.json<br/>data/vX/entity_patterns.json<br/>nltk_data/*.zip, build-info.json, _headers"]
  end
  subgraph CDN["Netlify CDN (static only, no code)"]
    OUT2["static files"]
  end
  subgraph BROWSER["Visitor browser"]
    UI["Static app (HTML/JS)<br/>corpus explorer reads JSON"]
    W["Module Web Worker<br/>Pyodide 314.0.8 + NLTK 3.9.4<br/>(lazy-loaded)"]
    M["JS gazetteer matcher<br/>(spaCy EntityRuler patterns,<br/>not spaCy)"]
  end
  JSD["cdn.jsdelivr.net/pyodide/v314.0.8"]
  S --> P2
  G --> P2
  OUT -- atomic deploy --> OUT2
  OUT2 --> UI
  UI <--> W
  UI --> M
  JSD --> W
  OUT2 -- nltk_data zips --> W
```

ASCII summary:

```
[dev] acquire.py --> data/snapshots/<date>/records.jsonl (git) --+
[dev] gazetteer/patterns.yml (git) ------------------------------+
                                                                  v
[Netlify build] pip install -r requirements.txt --> python -m pipeline.build --> site/ (publish)
                                                                  |
                                               atomic deploy      v
[Netlify CDN] static files only (HTML, JS, JSON, nltk_data zips, _headers)
                                                                  |
[Browser] static app -- reads --> data/vX/*.json (spaCy+NLTK corpus results)
          + module Worker: Pyodide (jsDelivr) + NLTK  --> user-text NLTK analysis
          + JS matcher over entity_patterns.json       --> "EntityRuler patterns, not spaCy"
```

### 4.2 Data flow

1. **Acquisition (local, by developers).** `python -m acquire --query ... --out data/snapshots/2026-12-01/` writes `records.jsonl` and `manifest.json` (query, API, retrieval date, record count, sha256). Commit the snapshot. It is never fetched during a Netlify build.
2. **Netlify build.**
   - Netlify auto-installs `requirements.txt`.
   - The build command runs `python -m nltk.downloader -d ./nltk_data vader_lexicon punkt_tab stopwords` (or uses data vendored in the repo), then `python -m pipeline.build` (which reads the committed snapshot in `data/raw/` and writes `site/data/`).
3. **Pipeline outputs** in `site/data/v<snapshot>/`:
   - `index.json`: a light list of id, title, year, venue, top concepts, sentiment compound.
   - `records-000.json`…: sharded full records plus processed NLP fields.
   - `aggregates.json`: trends by year, entity frequencies, co-occurrence, topic terms.
   - `entity_patterns.json`: exported `ruler.patterns`.
   - `build-info.json`: versions of Python, spaCy, the model, NLTK, the snapshot hash and the build time.
4. **Deploy.** Netlify uploads `site/` atomically.
5. **Browser.**
   - The static app loads `index.json` and `aggregates.json` immediately.
   - On "Analyse your text", it starts the module worker. The worker imports Pyodide from jsDelivr, runs `loadPackage(["nltk"])`, fetches `/nltk_data/*.zip`, unpacks them into the FS, and sets `nltk.data.path`.
   - In parallel, the JS matcher applies `entity_patterns.json` to the text.

### 4.3 Dependencies

Build (`requirements.txt`, in the base directory, so Netlify auto-installs it):

```
nltk==3.9.4
spacy==3.8.18
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

These pins installed cleanly together on CPython 3.13 in our local simulation (§2.6). Add any pipeline extras you actually use (for example `pandas`) with exact pins.

Browser:
- Pyodide 314.0.8 from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` (pin the exact version; never use `latest`).
- NLTK 3.9.4 and regex from the same Pyodide distribution.
- Our own static `nltk_data/{vader_lexicon.zip, punkt_tab_en.zip, stopwords_en.zip}`.
- Optional, not recommended: compromise or wink-nlp.

### 4.4 Estimated sizes [ESTIMATE]

These are scaled from a measured 142-word sample record: 1,412 B raw JSON and 1,556 B processed JSON (entities with offsets, noun chunks, sentence VADER, keywords). Typical abstracts are about 200–250 words.

| Artifact | Per record | 2,500 records | Over the wire (gzip/brotli ~0.3–0.5×) |
|---|---|---|---|
| Raw snapshot (`records.jsonl`, metadata + abstract) | ~2.0–2.5 KB | ~5–6 MB | ~1.5–3 MB |
| Processed NLP output (compact keys, no repeated text) | ~1.5–2.5 KB | ~4–6 MB | ~1.2–3 MB |
| `index.json` (list view) | ~200–300 B | ~0.5–0.75 MB | ~0.15–0.3 MB |
| `aggregates.json` | — | ~0.1–0.5 MB | small |
| Pyodide + NLTK (jsDelivr, cold) | — | — | 7.51 MiB measured |
| `nltk_data` (English-only) | — | ~195 KB | ~195 KB (already zipped) |

Keep the first paint under about 1 MB by loading `index.json` and `aggregates.json` first and loading record shards on demand.

### 4.5 Build strategy

- **Pin Python** with `PYTHON_VERSION = "3.13"` in `[build.environment]` (documented). Alternatively, use a `runtime.txt` containing `3.13` with no trailing newline. Do not rely on `.python-version`, which is undocumented. Print `python --version` and `pip --version` at the start of the build command so the deploy log records the actual version, because the default is only documented as `3.x`.
- **Let Netlify install `requirements.txt`.** Do not run `pip install` a second time in the build command.
- **Model download:**
  - Install `en_core_web_sm` through the GitHub release wheel URL in `requirements.txt`, not through `python -m spacy download`, which goes through a separate compatibility-table lookup. That keeps it pinned and lets pip handle caching.
  - [UNVERIFIED] Whether pip's HTTP cache hits for GitHub release redirects (signed object URLs) on Netlify. At 12.8 MB the download is cheap either way.
- **Pip cache:** Netlify's documented dependency cache should keep installs fast after the first build. [UNVERIFIED] Which Python directories the Noble image caches. If builds are slow, add a build plugin that uses `utils.cache` to save `~/.cache/pip`, or vendor wheels. Measure first.
- **Fail fast:** the pipeline should validate the snapshot hash against `manifest.json`, assert record counts, and exit non-zero on schema errors. A failed deploy costs no credits [VERIFIED: "Failed deploys ... do not consume credits"].
- **Keep the build well under 15 min [UNVERIFIED limit].** Expected total is about 1–3 min: dependency install plus about 1 min of spaCy work for 2,500 abstracts.

### 4.6 Draft `netlify.toml`

```toml
"$schema" = "https://open-api.netlify.com/netlify.schema.json"

[build]
  # requirements.txt in the base dir is pip-installed automatically before this runs
  command = """
    python --version && pip --version &&
    python -m nltk.downloader -d ./nltk_data vader_lexicon punkt_tab stopwords &&
    NLTK_DATA=./nltk_data python -m pipeline.build
  """
  publish = "site"

[build.environment]
  PYTHON_VERSION = "3.13"
  NLTK_DATA = "./nltk_data"
  PYODIDE_VERSION = "314.0.8"   # consumed by the pipeline when templating app.js

# Versioned, content-addressed data: safe to cache for a year
[[headers]]
  for = "/data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

[[headers]]
  for = "/nltk_data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

# The worker script must be served as JS and revalidated (it pins the Pyodide version)
[[headers]]
  for = "/js/pyodide-worker.mjs"
  [headers.values]
    Content-Type = "text/javascript; charset=utf-8"
    Cache-Control = "public, max-age=0, must-revalidate"

[[headers]]
  for = "/*"
  [headers.values]
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
```

Notes on this draft:
- Put the version in the path (`/data/v2026-12-01/…`, `/nltk_data/v1/…`) before using `immutable`. Otherwise a redeploy could leave browsers with stale files for a year.
- `nltk.downloader` fetches from `raw.githubusercontent.com` during the build. If that is flaky, vendor the three zips in the repo instead, which is better for reproducibility.
- If you add a Content-Security-Policy, it must allow `script-src` and `connect-src` for `https://cdn.jsdelivr.net` and `'wasm-unsafe-eval'` for Pyodide. [UNVERIFIED] The exact minimal CSP for Pyodide was not tested.
- [UNVERIFIED] Whether a multi-line `command` string works exactly as written. A single line joined with `&&`, or `command = "bash scripts/netlify-build.sh"`, is the safest form.

### 4.7 Browser worker sketch (pattern tested in §2.5)

```js
// app.js
const worker = new Worker("/js/pyodide-worker.mjs", { type: "module" });  // classic workers unsupported in Pyodide 314
// js/pyodide-worker.mjs
const INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const { loadPyodide } = await import(INDEX_URL + "pyodide.mjs");
const py = await loadPyodide({ indexURL: INDEX_URL });
await py.loadPackage(["nltk"]);
const buf = await (await fetch("/nltk_data/v1/punkt_tab_en.zip")).arrayBuffer();
py.unpackArchive(buf, "zip", { extractDir: "/nltk_data" });
py.FS.mkdirTree("/nltk_data/sentiment");
py.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip",
  new Uint8Array(await (await fetch("/nltk_data/v1/vader_lexicon.zip")).arrayBuffer()));
await py.runPythonAsync(`import nltk; nltk.data.path.insert(0, "/nltk_data")`);
```

### 4.8 Should Pyodide run in a Web Worker? Yes.

Reasons:
- The 2.5–5 s of init and any longer Python call would otherwise freeze the UI. With the worker, the main thread stayed responsive in our measurement.
- A worker isolates crashes.
- A worker lets the corpus explorer work while Python loads.

Costs:
- `postMessage` serialisation. Return JSON strings, as the test does.
- Pyodide 314 requires a module worker. Browsers without module-worker support cannot run it [UNVERIFIED: which browsers lack it; modern evergreen browsers support it].

---

## 5. Limitations and uncertainties

1. **The exact default Python version** on Netlify's Noble image is undocumented ("3.x"). Pin it, and read it from the first deploy log.
2. **The build timeout (15 min)** comes from a 2024 forum post by Netlify staff, not from the current docs. **Build memory/CPU** is not documented on the pages we read. The often-quoted "18 min" could not be confirmed.
3. **Noble image caching internals** (which pip/venv dirs are cached) are not public. The Focal script we inspected is archived and outdated.
4. **The `.python-version` file** is not a documented pinning mechanism on Netlify.
5. **The Functions bundle size limit** was not found on the pages fetched. It is not relevant because we use no Functions.
6. **Pyodide timings** were measured on a datacenter link in headless Chromium. Real users on mobile or slow networks will see longer cold starts. Memory use on low-end phones was not measured. Safari and Firefox were not tested.
7. **jsDelivr dependency.** The browser path depends on a third-party CDN. If jsDelivr is unavailable, user-text analysis fails, though corpus browsing still works. Mitigation: self-host Pyodide's needed files (~15 MB uncompressed) in the publish dir. That costs Netlify bandwidth credits and needs `.wasm` served as `application/wasm` [UNVERIFIED: Netlify's MIME mapping for `.wasm` not checked].
8. **Browser NLTK vs build NLTK** are identical only if `nltk==3.9.4` is pinned in the build. Pyodide upgrades (for example to 315.x) may change the NLTK version, so re-check the lockfile when bumping.
9. **The JS EntityRuler port** reproduces phrase patterns and a token-attribute subset (`LOWER`, `ORTH`, simple `OP`). It does not reproduce spaCy's tokenizer exactly, so boundary cases can differ. That is why the output label says "not spaCy".
10. **Size estimates** for 2,500 records are extrapolated from one synthetic sample record. Re-measure on the real snapshot.
11. **Netlify Server** (Node.js, Early Access) is new. Even if it gained Python support later, it would be an application server and would conflict with the project constraint.

---

## 6. Sources (all accessed/verified 2026-12-03)

Netlify (official docs, fetched as Markdown via the `.md` suffix documented in <https://docs.netlify.com/llms.txt>):
- Available software at build time: <https://docs.netlify.com/build/configure-builds/available-software-at-build-time/>
- Manage dependencies (Python, dependency cache): <https://docs.netlify.com/build/configure-builds/manage-dependencies/>
- Build configuration overview (build command, publish dir, build image): <https://docs.netlify.com/build/configure-builds/overview/>
- File-based configuration (`netlify.toml`): <https://docs.netlify.com/build/configure-builds/file-based-configuration/>
- Build troubleshooting tips (build cache, many files): <https://docs.netlify.com/build/configure-builds/troubleshooting-tips/>
- Functions overview: <https://docs.netlify.com/build/functions/overview/>
- Get started with functions (language tabs): <https://docs.netlify.com/build/functions/get-started/>
- Configuration for functions (limits): <https://docs.netlify.com/build/functions/configuration/>
- Lambda compatibility (Go): <https://docs.netlify.com/build/functions/lambda-compatibility/>
- Edge Functions overview: <https://docs.netlify.com/build/edge-functions/overview/>
- Edge Functions limits: <https://docs.netlify.com/build/edge-functions/limits/>
- Edge Functions API (Deno runtime): <https://docs.netlify.com/build/edge-functions/api/>
- Netlify Server (Early Access): <https://docs.netlify.com/build/server/>, <https://docs.netlify.com/build/server/get-started/>, <https://docs.netlify.com/build/server/limits/>
- Deploy overview (atomic deploys, 54,000 files/dir): <https://docs.netlify.com/deploy/deploy-overview/>
- Custom headers: <https://docs.netlify.com/manage/routing/headers/>
- Caching overview: <https://docs.netlify.com/build/caching/caching-overview/>
- Local development (Netlify Dev): <https://docs.netlify.com/api-and-cli-guides/cli-guides/local-development/>
- Get started with CLI (`netlify build`): <https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/>
- How credits work: <https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/>
- Billing FAQ for credit-based plans: <https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/billing-faq-for-credit-based-plans/>
- Forum (non-official docs; build timeout): <https://answers.netlify.com/t/extending-build-time/116675>
- Archived build image source (Focal, outdated): <https://github.com/netlify/build-image> (branch `focal`, last commit 2023-01-25)

Pyodide:
- Changelog: <https://pyodide.org/en/stable/project/changelog.html>
- npm package metadata: <https://registry.npmjs.org/pyodide>
- Lockfile: <https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json>
- Asset URLs measured: `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/{pyodide.mjs, pyodide.asm.mjs, pyodide.asm.wasm, python_stdlib.zip, nltk-3.9.4-py3-none-any.whl, regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl}`

PyPI / GitHub / npm:
- <https://pypi.org/pypi/spacy/json> (3.8.18), <https://pypi.org/pypi/nltk/json> (3.10.4 latest; 3.9.4 exists), plus thinc, blis, cymem, preshed, murmurhash, srsly JSON endpoints
- en_core_web_sm 3.8.0 wheel: <https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl>
- <https://registry.npmjs.org/compromise/latest>, <https://registry.npmjs.org/wink-nlp/latest>, <https://registry.npmjs.org/wink-eng-lite-web-model/latest>

Own experiments (scratch, not in repo):
- `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/site/index.html`
- `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/site/worker.html`
- `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/site/worker.mjs`
- `/tmp/claude-0/s/026955201255/scratchpad/pyodide-test/drive.js`
- `/tmp/claude-0/s/026955201255/scratchpad/buildsim/est.py`

---

## 7. Verified facts vs. recommendations

| # | Statement | Type | Basis |
|---|---|---|---|
| 1 | The Netlify build image is Ubuntu 24.04 Noble | Verified fact | Available software page |
| 2 | Default Python is documented only as `3.x`; the exact version is unknown | Verified fact (gap) | Available software page; Noble source not public |
| 3 | Python is pinned via `PYTHON_VERSION`, `runtime.txt` (`x.y`, no trailing newline) or `Pipfile`; `runtime.txt` beats `Pipfile` | Verified fact | Manage dependencies page |
| 4 | `requirements.txt` is auto-installed with `pip install` and beats `Pipfile` | Verified fact | Manage dependencies page |
| 5 | `.python-version` is honoured | **Unverified** (undocumented) | — |
| 6 | Default build timeout is 15 min | **Unverified in docs** (forum, 2024) | answers.netlify.com |
| 7 | Functions support TS/JS/Go, not Python | Verified fact | Functions get-started / configuration |
| 8 | Functions: 60 s sync, 1024 MB, 6 MB buffered payload | Verified fact | Configuration for functions |
| 9 | Edge Functions: Deno TS/JS; 20 MB compressed; 50 ms CPU per request; 512 MB | Verified fact | Edge limits page |
| 10 | Netlify Server is Node.js only and in Early Access | Verified fact | Server docs |
| 11 | 54,000 files per directory limit | Verified fact | Deploy overview |
| 12 | Free plan: 300 credits/month; production deploy = 15 credits; bandwidth = 20 credits/GB | Verified fact | How credits work |
| 13 | Pyodide latest stable is 314.0.8 (Python 3.14.2) | Verified fact | npm dist-tags, lockfile, changelog |
| 14 | `nltk` 3.9.4 and `regex` are in Pyodide; spaCy and its compiled deps are not | Verified fact | Lockfile |
| 15 | No wasm wheels for spaCy/thinc/blis/cymem/preshed/murmurhash on PyPI | Verified fact | PyPI JSON |
| 16 | Pyodide + NLTK cold load is 7.51 MiB and ~4.5–4.8 s to first VADER/punkt result (datacenter, headless Chromium) | Verified (measured) | §2.5 live test |
| 17 | `nltk.download()` fails in Pyodide ("TLS not supported in this environment") | Verified (measured) | §2.5 live test |
| 18 | NLTK reads `vader_lexicon.zip` directly from the Pyodide FS; `punkt_tab` works after `unpackArchive` | Verified (measured) | §2.5 live test |
| 19 | Pyodide 314 needs a module Web Worker; the UI stays responsive | Verified (changelog + measured) | Changelog; worker test |
| 20 | spaCy 3.8.18 + en_core_web_sm 3.8.0 + nltk 3.9.4 install on CPython 3.13 in ~13 s | Verified locally, **not on Netlify** | §2.6 |
| 21 | Pin `PYTHON_VERSION = "3.13"` and `nltk==3.9.4` | Recommendation | Rows 3, 14, 20 |
| 22 | Run acquisition locally and commit versioned snapshots; never call APIs in the Netlify build | Recommendation | §3.2 |
| 23 | Precompute all spaCy output at build time and publish static JSON | Recommendation | Rows 7–10 |
| 24 | Browser: NLTK in a lazily started Pyodide module worker, loaded from jsDelivr | Recommendation | Rows 12, 16, 19 |
| 25 | spaCy-like features on user text: JS matcher over exported EntityRuler patterns, labelled "not spaCy"; do not adopt compromise/wink-nlp | Recommendation | §2.7 |
| 26 | Per-record ~1.5–2.5 KB processed; ~4–6 MB for 2,500 records | **Estimate** | §4.4 |
