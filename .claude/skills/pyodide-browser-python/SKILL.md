---
name: pyodide-browser-python
description: Build and debug EDUINTEL's in-browser Analyze Your Own Research tool - Pyodide 314.0.8 from jsDelivr in a module Web Worker, loadPackage nltk (nltk 3.9.4), NLTK data mounted from static zips in site/nltk_data/ (never nltk.download), timeouts, error messages, privacy, and load-size and latency measurement. Use when writing site/js/pyodide-worker.mjs or site/py/live_nltk.py, when the worker fails to start or NLTK cannot find a resource, when checking build/browser parity, or when someone proposes running spaCy, scikit-learn or a server in the browser path.
---

# Pyodide Browser Python

## Purpose
Run the same NLTK functions as the build on text the user pastes, entirely in their browser, with an honest UI about what is computed live (NLTK + JS pattern matcher) and what is not (anything spaCy).

## When to use / when not to
- Use: worker code, NLTK data packaging, the Python module loaded in the worker, readiness/timeout/error UX, performance measurements, browser parity tests.
- Not possible here: spaCy (absent from Pyodide 314.0.8, no wasm wheels), any Netlify runtime Python (Functions are TS/JS/Go), network downloads from Python.

## Procedure
1. **Pin** `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` (never `latest`); jsDelivr serves it with a 1-year cache and CORS, and keeps ~7.5 MiB per cold visitor off Netlify bandwidth.
2. **Module worker only**: `new Worker("/js/pyodide-worker.mjs", {type: "module"})`. Pyodide 314 renamed `pyodide.asm.js` to `.mjs` and dropped classic workers.
3. **Lazy-load** when the user opens the panel; the corpus explorer never waits for Pyodide.
4. **Load** `loadPackage(["nltk"])` (brings `regex`). `joblib`, `click`, `tqdm` are not installed; only rely on modules you have tested.
5. **Mount data**: fetch `site/nltk_data/punkt_tab_en.zip` and `stopwords_en.zip` and `unpackArchive(buf, "zip", {extractDir: "/nltk_data"})`; write `vader_lexicon.zip` as-is to `/nltk_data/sentiment/` (NLTK reads it from the zip). Then `nltk.data.path.insert(0, "/nltk_data")`. English-only zips are ~195 KB total; the full `punkt_tab.zip` is 4.3 MB.
6. **Load shared code**: fetch `/py/nltk_core.py`, write it to `/home/pyodide/nltk_core.py` (on `sys.path`), then **run** `site/py/live_nltk.py`, which imports from `nltk_core`, returning a JSON string (cheap `postMessage`), with the same shape as the build's `record_nlp`.
7. **Patterns**: entities come from the JS matcher over `site/data/entity_patterns.json`, labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
8. **Timeouts and errors**: wrap init (e.g. 60 s) and each analysis (e.g. 15 s); post `{type: "error", id, message}` and show a retry; slow links need 8-12 s or more for a cold load (estimate).
9. **Measure**: time-to-ready, first result, bytes transferred (Playwright, cold cache), main-thread responsiveness.

## EDUINTEL conventions
- Files: `site/js/pyodide-worker.mjs`, `site/py/live_nltk.py` (thin wrapper), `site/py/nltk_core.py` (copied from `nlp/nltk_core.py` by `pipeline/export`, ADR-0004; never edited by hand), `site/nltk_data/{punkt_tab_en,stopwords_en,vader_lexicon}.zip` (copied by `pipeline/export`), versions in `site/data/build_info.json`.
- Messages (binding, ADR-0002): page to worker `{type: "analyze", id, text}`; worker to page `{type: "status", stage: "loading-pyodide" | "loading-nltk" | "loading-data" | "ready" | "analyzing"}`, `{type: "result", id, result}`, `{type: "error", id | null, message}`. The panel label must say sentences are split by NLTK Punkt in the browser while the corpus uses spaCy sentences.
- Result JSON adds `"computed": "in your browser (Pyodide)"` and `env` versions; pasted text never leaves the browser (no fetch/beacon of content, no analytics on content).

## Worker sketch (pattern verified in Chromium in `docs/netlify-architecture.md` §2.5; the timeout wrapper is not browser-tested)
```js
// site/js/pyodide-worker.mjs  (module worker)
const INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const DATA = [
  { url: "/nltk_data/punkt_tab_en.zip", dir: "/nltk_data", unpack: true },
  { url: "/nltk_data/stopwords_en.zip", dir: "/nltk_data", unpack: true },
  { url: "/nltk_data/vader_lexicon.zip", dir: "/nltk_data/sentiment", unpack: false },
];
const withTimeout = (p, ms, stage) => Promise.race([p, new Promise((_, rej) =>
  setTimeout(() => rej(new Error(`${stage} timed out after ${ms} ms`)), ms))]);

const ready = withTimeout((async () => {
  const { loadPyodide } = await import(INDEX_URL + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: INDEX_URL });
  await py.loadPackage(["nltk"]);
  for (const f of DATA) {
    const resp = await fetch(f.url);
    if (!resp.ok) throw new Error(`${f.url}: HTTP ${resp.status}`);
    const buf = await resp.arrayBuffer();
    py.FS.mkdirTree(f.dir);
    if (f.unpack) py.unpackArchive(buf, "zip", { extractDir: f.dir });
    else py.FS.writeFile(`${f.dir}/${f.url.split("/").pop()}`, new Uint8Array(buf));
  }
  // Shared build/browser code (ADR-0004): nltk_core.py is a copy of nlp/nltk_core.py.
  py.FS.writeFile("/home/pyodide/nltk_core.py", await (await fetch("/py/nltk_core.py")).text());
  await py.runPythonAsync(await (await fetch("/py/live_nltk.py")).text());
  return py;
})(), 60000, "init");

ready.then(() => self.postMessage({ type: "status", stage: "ready" }),
           (e) => self.postMessage({ type: "error", id: null, message: "init: " + String(e) }));
self.onmessage = async ({ data }) => {
  try {
    const py = await ready;
    if (data.type !== "analyze") return;
    self.postMessage({ type: "status", stage: "analyzing" });
    const json = await withTimeout(Promise.resolve(py.globals.get("analyze")(data.text)), 15000, "analyze");
    self.postMessage({ type: "result", id: data.id, result: JSON.parse(json) });
  } catch (e) {
    self.postMessage({ type: "error", id: data.id, message: "analyze: " + String(e) });
  }
};
```
A synchronous Python call cannot be interrupted by the JS timeout; it only stops the UI from waiting. To truly abort, terminate the worker and restart it.

## Shared core and thin wrapper (the core logic ran natively and in Pyodide 314.0.8 under Node 22)
`nlp/nltk_core.py` (owned by Lex; copied to `site/py/nltk_core.py` by `pipeline/export`) holds pure functions used by **both** the build and the browser. The browser must not reimplement them:
```python
# nlp/nltk_core.py  (excerpt)
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from nltk.sentiment.vader import SentimentIntensityAnalyzer

NEGATION_SAFE = {"not", "no", "nor", "never", "against"}

def content_tokens(text: str) -> list[str]:
    stop = set(stopwords.words("english")) - NEGATION_SAFE
    return [t.lower() for t in word_tokenize(text) if t.isalpha() and t.lower() not in stop]

def sentence_tone(sents: list[str]) -> list[float]:
    sia = SentimentIntensityAnalyzer()
    return [round(sia.polarity_scores(s)["compound"], 4) for s in sents]
```
```python
# site/py/live_nltk.py  (thin browser wrapper)
import json, sys
import nltk
nltk.data.path.insert(0, "/nltk_data")
from nltk.tokenize import sent_tokenize
from nltk_core import content_tokens, sentence_tone

def analyze(text: str) -> str:
    sents = sent_tokenize(text)   # browser uses NLTK Punkt; the corpus uses spaCy sentences (ADR-0002 label)
    return json.dumps({
        "env": {"python": sys.version.split()[0], "nltk": nltk.__version__},
        "n_sents": len(sents), "content_tokens": content_tokens(text)[:20],
        "tone": {"model": "vader-nltk", "unit": "sentence", "sent_compound": sentence_tone(sents),
                 "caveat": "exploratory lexicon tone; not finding direction or effectiveness"},
        "computed": "in your browser (Pyodide)",
    })
```
Under Node 22 with the `pyodide` 314.0.8 npm package, the same `loadPackage`, `unpackArchive`/`FS.writeFile` mounting and the original single-file version of this logic returned `env {"python": "3.14.2", "nltk": "3.9.4"}`, `sent_compound [0.5574, 0.7543]`, in about 3.6 s. The split core + wrapper above was re-run natively on 2026-12-04 (CPython 3.13.18, nltk 3.9.4) and gave the same `sent_compound [0.5574, 0.7543]`; re-run it in Pyodide in Phase 8. Node's `Buffer` must be converted to an `ArrayBuffer` first (`unpackArchive` raised "Unknown typed array type 'Buffer'"); in browsers `fetch().arrayBuffer()` is already correct.

## Quality checklist
- [ ] Exact Pyodide version pinned in one place and shown on the methodology page with the nltk version.
- [ ] No `nltk.download` anywhere in browser code; data zips are versioned and checksummed.
- [ ] Module worker; UI stays responsive during load; ready, error and timeout states visible and accessible.
- [ ] Live results labelled "computed in your browser"; spaCy-only fields absent or marked "corpus only".
- [ ] Parity test: fixed abstracts give identical NLTK fields in build and browser.
- [ ] Network panel shows no request carrying user text.

## Common pitfalls
- **`nltk.download()` fails in Pyodide** ("TLS not supported in this environment", plus a pathsec warning); ship data as static files.
- **spaCy does not run in Pyodide**: do not try `micropip.install("spacy")`.
- Classic workers fail on Pyodide 314; `pyodide.asm.js` now 404s.
- Build/browser skew: PyPI NLTK is 3.10.x but Pyodide ships 3.9.4; the build must pin `nltk==3.9.4`.
- punkt splits after "et al." and "e.g." in the browser too; apply the same abbreviation patch as the build or consume build-provided offsets.
- Cold load is ~7.5 MiB and ~4.5-4.8 s to first result on a datacenter link; slower on mobile. Say so in the UI.
- A CSP must allow jsDelivr in `script-src`/`connect-src` and `'wasm-unsafe-eval'` (minimal CSP not yet tested).

## Who holds this skill
- Expert: Pyodide (`pyodide-engineer`).
- Working: Interface (`frontend-engineer`), Quality (`qa-engineer`).

## References
- `docs/netlify-architecture.md` §2.4, §2.5, §4.7, §4.8; `docs/nltk-research.md` §2.13, §4.8; `docs/spacy-research.md` §2.12; `docs/technical-recommendations.md` §3–4.
- `knowledge/pyodide-engineer/` (when present).
- https://pyodide.org/en/stable/ · changelog (module workers, `.mjs`): https://pyodide.org/en/stable/project/changelog.html · WASM constraints: https://pyodide.org/en/stable/usage/wasm-constraints.html · `pyodide.http`: https://pyodide.org/en/stable/usage/api/python-api/http.html · lock file: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json (verified 2026-12-03 per the docs above).
