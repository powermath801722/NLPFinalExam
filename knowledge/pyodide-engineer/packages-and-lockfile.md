# Packages: `loadPackage` vs `micropip`, the package list and `pyodide-lock.json`

Owner: `pyodide-engineer`. Verified: 2026-12-03. Pyodide 314.0.8.

## Two ways to install

From "Loading packages":
- Only the Python standard library is available after loading Pyodide.
- **`micropip.install()`** (Python, async) installs pure-Python wheels from PyPI and Pyodide packages from jsDelivr or other URLs, **with dependency resolution**. The docs say "In most cases you should be using micropip".
- **`pyodide.loadPackage()`** (JS) loads packages built with Pyodide. It has "less overhead but also more limited functionality".
- The docs recommend `loadPackage` "to load micropip itself", and "when you are optimizing for size, do not want to install the micropip package, and do not need to install packages from PyPI with dependency resolution". That is our case.

```js
await pyodide.loadPackage("nltk");                 // also loads its lockfile deps (regex)
await pyodide.loadPackage(["nltk", "micropip"]);   // list form, one Promise
// micropip, if ever needed:
await pyodide.loadPackage("micropip");
const micropip = pyodide.pyimport("micropip");
await micropip.install("snowballstemmer");          // pure-Python wheel from PyPI
```

Signature (JS API): `async pyodide.loadPackage(names, options)`.
- `options.messageCallback` and `options.errorCallback` report progress and errors.
- `options.checkIntegrity` (default `true`) checks the downloaded packages.
- When names come from the official repository, "all of the package's dependencies are also loaded".
- For custom wheel URLs there is "no dependency resolution", and Python/Emscripten compatibility is not checked at install time (it fails at import).
- `loadPackagesFromImports(code)` installs known packages imported by a code string. This is convenient in a REPL, but **we do not use it**: we know exactly what we need.
- 314.0.6 fix: `loadPackage("numpy>=1.0")` now points users to `micropip.install()`. `loadPackage` does not take requirement specifiers.

## The lockfile

`https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json` (119,077 bytes; 24,708 bytes on the wire, `docs/netlify-architecture.md`):

```json
"info": {"abi_version": "2026_0", "arch": "wasm32", "platform": "emscripten_5_0_3", "python": "3.14.2"}
```

There are 357 packages. Each entry has `name, version, file_name, depends, imports, sha256, package_type, install_dir, ...`.

Entries relevant to us (fetched 2026-12-03):

| package | version | file | depends |
|---|---|---|---|
| nltk | 3.9.4 | `nltk-3.9.4-py3-none-any.whl` | regex |
| regex | 2026.3.32 | `regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl` | — |
| micropip | 0.11.1 | `micropip-0.11.1-py3-none-any.whl` | — |
| joblib / click / tqdm | 1.5.3 / 8.3.1 / 4.67.3 | pure-Python wheels | not nltk deps in the lock |
| scikit-learn | 1.8.0 | wasm32 wheel | scipy, joblib, threadpoolctl |
| spacy | **absent** | — | — |

The docs page "Packages built in Pyodide" lists the same distribution (it shows `nltk 3.9.4`).

Read the lockfile in CI to detect drift:

```python
import json, urllib.request
lock = json.load(urllib.request.urlopen(
    "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json"))
assert lock["info"]["python"] == "3.14.2"
assert lock["packages"]["nltk"]["version"] == "3.9.4"   # must equal the build pin
```

(This is the check we ran by hand on the downloaded file. Run it at dev time, never in the Netlify build: the build must not depend on network calls beyond pip.)

## Integrity

- `loadPackage` checks integrity by default (`checkIntegrity: true`).
- micropip "implements file integrity validation by checking the hash of the downloaded wheel against pre-recorded hash digests from the PyPI JSON API" (loading-packages page).
- Loading from third-party CORS proxies defeats this. The docs warn that this "has security implications".

## How this applies to EDUINTEL

- The worker loads exactly `["nltk"]`. No micropip, no PyPI at runtime, no `loadPackagesFromImports`. This is smaller, faster and has a fixed supply chain.
- `requirements.txt` pins `nltk==3.9.4` **because** the lockfile says 3.9.4. A dev-time script compares the pin to the lockfile when Pyodide is bumped.
- scikit-learn exists in Pyodide, but it is not needed in the browser: TF-IDF and NMF are precomputed at build time. Loading it would add scipy and many MB (not measured).
- spaCy's absence is why entity hints in the browser come from `site/data/entity_patterns.json` via a labelled JS matcher.

## Sources (Verified: 2026-12-03)

- Loading packages: https://pyodide.org/en/stable/usage/loading-packages.html
- Packages built in Pyodide: https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- JS API (`loadPackage`, `lockFileURL`): https://pyodide.org/en/stable/usage/api/js-api.html
- Micropip API (moved): https://pyodide.org/en/stable/usage/api/micropip-api.html → https://micropip.pyodide.org (the new site was not fetched)
- Lockfile: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json
- Changelog (314.0.6 `loadPackage` fix): https://pyodide.org/en/stable/project/changelog.html
