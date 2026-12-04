# NLTK in Pyodide 314.0.8: what works, what does not, and how to keep build parity

Owner: `nltk-expert` (with `pyodide-engineer`). Verified: 2026-12-03. Pyodide 314.0.8 (CPython 3.14.2, Emscripten 5.0.3, wasm32) with NLTK 3.9.4.

## What the distribution contains (lockfile, fetched 2026-12-03)

`https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json`:
- `info = {python: 3.14.2, platform: emscripten_5_0_3, abi_version: 2026_0, arch: wasm32}`
- 357 packages

The `nltk` entry:

```json
{"version": "3.9.4", "file_name": "nltk-3.9.4-py3-none-any.whl",
 "depends": ["regex"], "imports": ["nltk"],
 "sha256": "6bfff444defdb2ee354f005ba85b2a1bbb9bd4f9d373045c18c9a7a09461ae7f"}
```

- `regex` 2026.3.32 is a wasm32 wheel.
- `joblib`, `click` and `tqdm` **are** in the distribution, but are **not** listed as nltk dependencies, so `loadPackage("nltk")` does not load them.
- An earlier Node test found them not installed, yet VADER, the tokenizers, stopwords and collocations all worked (`docs/nltk-research.md` §2.13).
- **spaCy is not in the lockfile.** spaCy, thinc, blis, cymem, preshed and murmurhash publish no wasm wheels on PyPI (`docs/netlify-architecture.md` §2.4).

## Measured run (Node 22, Pyodide npm 314.0.8, 2026-12-03)

```js
const py = await loadPyodide({ packages: ["nltk"] });
py.FS.mkdirTree("/nltk_data/sentiment");
py.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", vaderBytes);              // read in place
py.unpackArchive(new Uint8Array(punktEnZip), "zip", { extractDir: "/nltk_data" });  // punkt_tab/english
py.unpackArchive(new Uint8Array(stopwordsEnZip), "zip", { extractDir: "/nltk_data" });
```

```python
import nltk; nltk.data.path.insert(0, "/nltk_data")
# nltk.__version__ == '3.9.4', Python 3.14.2
# stopwords.words('english') -> 198 words
# VADER "No significant differences were found." -> -0.1027 (same as .venv 3.9.2)
# sent_tokenize splits after "e.g." and "et al." as natively; the PunktTokenizer
#   abbrev_types patch fixes both (same as native; see tokenizers.md)
```

Other results:
- Load time with `packages:["nltk"]`: 2,053 ms. Analysis call: 1,513 ms. These are Node timings on a datacenter machine, not browser numbers.
- Under Node, `unpackArchive` rejected a Node `Buffer` ("Unknown typed array type 'Buffer'"). Wrap it in `new Uint8Array(...)`. In the browser, pass the `ArrayBuffer` from `fetch`.
- The default `nltk.data.path` in Pyodide already contains `/home/pyodide/nltk_data` and `/nltk_data`. Insert the path explicitly anyway.

The headless-Chromium module-worker test (`docs/netlify-architecture.md` §2.5) reached the first result at about 4.6–4.7 s cold, with 7.51 MiB transferred.

## What does not work

- **`nltk.download()`**. Measured under Node: `RuntimeError: TLS not supported in this environment`, after a `Security Violation [pathsec.urlopen]` warning.
  - In headless Chromium, the browser additionally logged a failed WebSocket to `raw.githubusercontent.com:443`.
  - Pyodide's `ssl` is a stub since 314.0.0 (changelog), and the `pyodide.http` docs list "No raw socket access" among network limits.
  - Ship the data instead.
- **Threads and multiprocessing**. The Pyodide FAQ says threading, multiprocessing and subprocess raise `RuntimeError`. Avoid NLTK code paths that use joblib parallelism.
- **Plots and GUIs**: `FreqDist.plot`, `nltk.download()` GUI, `dispersion_plot`.
- **spaCy**: not available (see above). Browser entity hints come from the exported EntityRuler patterns, matched in JS and labelled as such.

## Rules for code that must run in both places

1. Pure Python plus NLTK 3.9.4 APIs only. No file writes outside the data dir, no network, no subprocess.
2. All resource paths go through `nltk.data.path` / `nltk.data.find`. No hard-coded `~/nltk_data`.
3. Return JSON-serialisable dicts. The worker posts JSON strings to the UI.
4. Version-specific features are banned: no `english-extended` stopwords and no 3.10 APIs while Pyodide ships 3.9.4.
5. Big-but-optional resources (WordNet, a 10+ MB resource whose size we have not measured) stay out of the browser unless measured and justified.

## How this applies to EDUINTEL

- `site/py/live_nltk.py` imports the *same* functions as `nlp/nltk_layer.py`. Share the module, or copy it at build time with a hash check, so the "Analyze Your Own Research" output has the same JSON shape as `record_nlp/<id>.json`.
- `requirements.txt` pins `nltk==3.9.4`. A CI parity test runs fixed abstracts through the build and through Pyodide under Node, and diffs the JSON.
- When Pyodide is bumped (for example to 315.x), re-read the lockfile's `nltk.version` first. If it changes, re-pin the build and re-run parity.
- UI wording: "computed in your browser with NLTK 3.9.4 (Pyodide)". spaCy results are "available only for the precomputed corpus".

## Sources (Verified: 2026-12-03)

- Pyodide lockfile: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json
- Pyodide changelog (314.0.0 ssl stub, `.mjs` rename; 314.0.8 date): https://pyodide.org/en/stable/project/changelog.html
- Pyodide FAQ (threading): https://pyodide.org/en/stable/usage/faq.html
- `pyodide.http` (network limitations): https://pyodide.org/en/stable/usage/api/python-api/http.html
- Pyodide JS API (`unpackArchive`, `FS`, `packages` option): https://pyodide.org/en/stable/usage/api/js-api.html
- Pyodide nltk recipe: https://github.com/pyodide/pyodide-recipes/blob/main/packages/nltk/meta.yaml (via `docs/nltk-research.md`)
- Measurements: `pyo/kbtest.mjs` (this note); `docs/nltk-research.md` §2.13; `docs/netlify-architecture.md` §2.4–2.5.
