# Performance checks: bytes transferred, payload budgets, timing

**Owner:** Quality (`qa-engineer`), with Pyodide and Pipeline · **Verified:** 2026-12-03

## What to measure

| Metric | Where | Budget or reference (source) |
|---|---|---|
| Size of each `site/data/*.json` on disk | build output (pytest, no browser) | Explorer index below about 1.5 MB; processed data about 4–6 MB total (`docs/technical-recommendations.md` §4.3, **estimates**) |
| Bytes transferred for the first page view | browser (Playwright) | no project budget yet; record and track |
| Pyodide + NLTK bytes (cold) | browser, in the worker | about 7.67 MB over the wire (about 7.5 MiB), measured by curl and a live test (`docs/netlify-architecture.md` §2.4) |
| Time to Pyodide ready (cold) | browser | about 4.5 s in one headless run (same doc); report actual |
| Live analysis latency for one abstract | browser | record and track |
| Build time | `python -m pipeline.build` | about 1–3 min expected; must stay well under the (UNVERIFIED) 15 min Netlify default |

Report every number with its method, environment (browser, CPU, network, cold or warm cache) and n. Do not compare measurements taken under different conditions.

## 1. Payload budgets without a browser (fast, deterministic)

```python
# tests/integration/test_payload_budgets.py
import pytest
BUDGETS = {"data/index.json": 1_500_000}           # bytes; from technical-recommendations §4.3
@pytest.mark.parametrize("rel,limit", BUDGETS.items())
def test_payload_budget(built_site, rel, limit):
    size = (built_site / rel).stat().st_size
    assert size <= limit, f"{rel} is {size:,} B > {limit:,} B"

def test_total_site_data(built_site):
    total = sum(p.stat().st_size for p in (built_site / "data").rglob("*.json"))
    print(f"site/data total: {total:,} B")          # recorded in reports/test-report.md
```

On-disk size is uncompressed. The CDN serves compressed bytes, so also record a gzip estimate (`len(gzip.compress(b))`) and label it as an estimate.

## 2. Bytes transferred in the browser (Resource Timing)

`PerformanceResourceTiming.transferSize` is the encoded body size **plus a fixed 300 octets** standing in for headers. It is `300` if the resource was revalidated, `0` if it came from a local cache, and `0` for a cross-origin resource **without a passing `Timing-Allow-Origin` header**. It is available in Web Workers, and each worker has its **own** performance timeline, so the Pyodide downloads must be read inside the worker. jsDelivr sends `timing-allow-origin: *` (checked with curl on 2026-12-03), so its sizes are visible.

```python
import pytest
from playwright.sync_api import expect

SUM_JS = """() => performance.getEntriesByType('resource')
   .reduce((a, e) => ({bytes: a.bytes + e.transferSize, n: a.n + 1}), {bytes: 0, n: 0})"""

@pytest.mark.browser
def test_first_view_bytes(page):
    page.goto("/")
    page.wait_for_load_state("networkidle")
    main = page.evaluate(SUM_JS)
    print("main thread", main)                       # record; assert once a budget is agreed

@pytest.mark.browser
@pytest.mark.slow
def test_pyodide_cold_bytes(browser):
    ctx = browser.new_context()                      # fresh context = cold cache
    page = ctx.new_page()
    page.goto("/analyze.html")
    expect(page.get_by_test_id("pyodide-status")).to_have_attribute("data-state", "ready", timeout=120_000)
    worker = page.workers[0]
    w = worker.evaluate(SUM_JS)
    assert w["bytes"] < 10_000_000, w                # generous ceiling vs ~7.67 MB measured
    ctx.close()
```

Alternative: count responses with `page.on("response")` and sum `len(response.body())`. Note that this gives **decoded** sizes, not bytes on the wire, so label it accordingly.

## 3. Timing

* **Page-level:** `performance.getEntriesByType('navigation')[0]` (for example `domContentLoadedEventEnd`, `loadEventEnd`) read via `page.evaluate`.
* **App-level marks** are the most robust. The app calls `performance.mark('pyodide-ready')` in the worker and `performance.mark('analysis-done')` on the main thread. The test reads `performance.getEntriesByName(...)`.
* **Wall clock in the test** (`time.perf_counter()` around the readiness assertion) includes Playwright overhead. Use it only as an upper bound.
* Repeat timing runs (for example n = 5) and report the median and range. One run is an anecdote.

## 4. Build timing

```bash
/usr/bin/time -v python -m pipeline.build 2>&1 | tee reports/build-time.log   # wall time + max RSS
```

## Sources

* MDN, `PerformanceResourceTiming.transferSize` (300-octet header stand-in, 0 for cache and cross-origin without TAO, available in workers): https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/transferSize (via Firecrawl; page last modified 2026-10-27). Verified: 2026-12-03.
* jsDelivr response headers: `curl -sI https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` → `timing-allow-origin: *`, `cache-control: public, max-age=31536000`. Verified: 2026-12-03.
* Playwright Python `Worker.evaluate` and `page.workers`: https://playwright.dev/python/docs/api/class-worker. Verified: 2026-12-03.
* Playwright Python network events: https://playwright.dev/python/docs/network. Verified: 2026-12-03.
* Project budgets and measurements: `docs/technical-recommendations.md` §4.3 and §5; `docs/netlify-architecture.md` §2.2 and §2.4. Verified: 2026-12-03 (read, not re-measured).
* The claim that each worker has its own performance timeline follows from MDN's note that the feature is available in Web Workers together with the per-global `performance` object. It was not separately verified against the HR-Time specification. **Confirm empirically** by comparing main-thread and worker entry counts in the first run.

## How this applies to EDUINTEL

* Bandwidth costs Netlify credits (20 credits/GB on the credit-based plan, per `docs/netlify-architecture.md` §2.3). Payload budgets therefore protect cost as well as speed. Pyodide comes from jsDelivr precisely to keep about 7.5 MB per cold visitor off the Netlify bill; a test that finds Pyodide files served from `site/` is a regression.
* The UI must tell users the live tool downloads several MB. The performance test supplies the real number for that message.
* Put measured values in `reports/test-report.md` with date, browser version and network conditions.
