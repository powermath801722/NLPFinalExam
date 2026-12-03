# Netlify deploy verification: clean-venv build, local serving, link checks

**Owner:** Quality (`qa-engineer`), with Netlify (`netlify-engineer`) and Pipeline · **Verified:** 2026-12-03

Goal: prove **before any deploy** that the exact Netlify build succeeds from scratch and that the publish directory works as a static site. This is Phase 12's evidence. Even when it passes, **no production deploy happens without the project lead's explicit go-ahead** (`CLAUDE.md` §5); verification ends at local checks and a Deploy Preview.

## Facts from Netlify's docs (as verified in the project)

* The build command runs in **Bash** on the Ubuntu 24.04 (Noble) image, and "Only files in the publish directory are deployed" (re-checked today on the build configuration overview).
* `requirements.txt` in the base directory is installed with `pip install` automatically before the build command; Python is pinned with `PYTHON_VERSION` (or `runtime.txt`).
* No Python runs at request time; Functions are TS/JS/Go. Deploys are atomic.
* `netlify build` in the Netlify CLI mimics a Netlify build locally (`docs/netlify-architecture.md` §2.1). Optional; the steps below need only Python.

## Step 1: run the exact build command in a clean venv

```bash
set -euo pipefail
rm -rf /tmp/eduintel-clean && git clone --depth 1 "file://$PWD" /tmp/eduintel-clean   # committed state only
cd /tmp/eduintel-clean
python3.13 -m venv .venv-clean && . .venv-clean/bin/activate   # same minor as PYTHON_VERSION
python --version                                                 # expect 3.13.x
pip install -r requirements.txt                                  # what Netlify does automatically
grep -E '^\s*command' netlify.toml                               # read the command; do not paraphrase it
python -m pipeline.build                                         # must be byte-for-byte the netlify.toml command
test -s site/data/build_info.json
```

Why a fresh clone: it proves that nothing uncommitted (the local `~/nltk_data`, a cached model, an untracked snapshot) is needed. Why a clean venv: the developer `.venv` has nltk **3.9.2**, while the build pins **3.9.4**, so only a clean install exercises the real pins. Record `pip freeze` into the report.

Assertions after the build (as a pytest `integration` test or a script):

- [ ] Exit code 0, and the build fails loudly on 0 records, a missing spaCy model or invalid JSON (deliberately break one to prove it).
- [ ] `pip freeze` shows `nltk==3.9.4`, spaCy 3.8.x and en_core_web_sm 3.8.0 (installed from the GitHub release wheel URL).
- [ ] No network access during `pipeline.build` (run it once with networking disabled, or with `HTTPS_PROXY` pointing to a dead port, and expect success).
- [ ] `site/` contains `index.html`, `data/*.json`, `nltk_data/*.zip`, `js/pyodide-worker.mjs`, and **no** secrets, `.env`, raw snapshots or bulk abstract exports.
- [ ] Build time recorded.

## Step 2: serve the publish directory

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory site    # -d site also works
```

From the Python docs: the server listens on port 8000 by default; `-b/--bind` sets the address; `-d/--directory` sets the served directory; and `http.server` is **not recommended for production** (basic security checks only). Python 3.13's `mimetypes` maps `.mjs` → `text/javascript`, `.wasm` → `application/wasm` and `.json` → `application/json` (checked locally), so a module worker loads. It does **not** apply `_headers`, `[[headers]]` or redirects from `netlify.toml`; test those on a Deploy Preview (or with `netlify dev`).

A pytest fixture to start and stop it:

```python
import subprocess, sys, time, urllib.request, pytest

@pytest.fixture(scope="session")
def served_site(built_site):
    proc = subprocess.Popen([sys.executable, "-m", "http.server", "8765",
                             "--bind", "127.0.0.1", "--directory", str(built_site)])
    url = "http://127.0.0.1:8765/"
    for _ in range(50):
        try: urllib.request.urlopen(url, timeout=1); break
        except OSError: time.sleep(0.1)
    yield url
    proc.terminate(); proc.wait(timeout=5)
```

## Step 3: check for broken links and missing assets

```python
# tests/integration/test_links.py: crawl same-origin links and assets
import re, urllib.parse, urllib.request
from html.parser import HTMLParser

class Refs(HTMLParser):
    def __init__(self): super().__init__(); self.refs = []
    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v and not v.startswith(("mailto:", "#", "data:")):
                self.refs.append(v)

def test_no_broken_internal_links(served_site):
    seen, todo, broken = set(), [served_site], []
    while todo:
        url = todo.pop()
        if url in seen: continue
        seen.add(url)
        try:
            resp = urllib.request.urlopen(url, timeout=5)
        except Exception as e:
            broken.append((url, str(e))); continue
        if "text/html" in resp.headers.get("Content-Type", ""):
            p = Refs(); p.feed(resp.read().decode("utf-8", "replace"))
            for ref in p.refs:
                nxt = urllib.parse.urljoin(url, ref).split("#")[0]
                if nxt.startswith(served_site): todo.append(nxt)
    assert not broken, broken
```

External links (DOIs, OpenAlex and ERIC record pages) are checked separately, rate-limited, and reported, not failed on, because third-party outages are not regressions. Also verify that every `fetch('data/…')` path in `site/js/*.js` exists, since a static crawler does not see JS-built URLs; a Playwright run with `page.on("response")` that asserts no 404 covers this.

## Step 4: Deploy Preview (not production)

Deploy Previews cost 0 credits and production deploys 15 on the credit-based plans (`docs/netlify-architecture.md` §2.3). On the preview, re-run the Playwright smoke tests against its URL, check the response headers (`curl -sI`), and confirm the worker loads. Then hand the results to Atlas, who asks the project lead for the go-ahead.

## Sources

* Netlify, Build configuration overview ("The build command runs in the Bash shell"; "Only files in the publish directory are deployed"): https://docs.netlify.com/build/configure-builds/overview/. Verified: 2026-12-03 (curl).
* Netlify Python dependencies and `PYTHON_VERSION`, Noble image, Functions languages, credits: as cited in `docs/netlify-architecture.md` §2.1–2.3 (https://docs.netlify.com/build/configure-builds/manage-dependencies/, https://docs.netlify.com/build/configure-builds/available-software-at-build-time/). Read 2026-12-03; not re-fetched for this note.
* Python `http.server` (CLI options, not for production): https://docs.python.org/3/library/http.server.html (via Firecrawl, Python 3.15 docs). Verified: 2026-12-03.
* MIME mapping: local check `.venv/bin/python` 3.13.18, `mimetypes.guess_type` for `.mjs`, `.wasm` and `.json`. Verified: 2026-12-03.
* `CLAUDE.md` §2, §5, §7, §11; `docs/technical-recommendations.md` §4.4. Verified: 2026-12-03.

## How this applies to EDUINTEL

* The command in `netlify.toml` and `python -m pipeline.build` in `CLAUDE.md` must be identical. The draft in `docs/netlify-architecture.md` §4.6 uses a different invocation (`python -m pipeline --snapshot ... --out site`), so Step 1 reads the command from the real `netlify.toml` and fails if it differs from the documented one.
* The clean build is the only valid evidence for "Phase 9 green → Phase 12 ready". A build that passed only in the developer venv is reported as **not verified**.
