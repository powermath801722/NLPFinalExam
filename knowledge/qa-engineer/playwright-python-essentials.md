# Playwright for Python: launch, navigation, locators, assertions, console, emulation, interception, screenshots

**Owner:** Quality (`qa-engineer`) · **Verified:** 2026-12-03 against playwright.dev/python (via Firecrawl). PyPI latest: **playwright 1.65.3**, **pytest-playwright 0.10.0**.

Python is chosen over Node because the project is Python-only at build time and already uses pytest. The Node-only guides (for example accessibility testing with `@axe-core/playwright`) are adapted in `accessibility-testing.md`.

## Install and launch

```bash
pip install pytest-playwright      # brings playwright
playwright install chromium        # browser binaries (add firefox/webkit if needed)
```

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch()          # headless by default; headless=False, slow_mo=50 to watch
    page = browser.new_page()
    page.goto("http://127.0.0.1:8000/")
    print(page.title())
    browser.close()
```

Notes from the docs: use `page.wait_for_timeout()` rather than `time.sleep()` (and avoid fixed waits; Playwright auto-waits). The API is **not thread-safe**: one Playwright instance per thread.

## pytest-playwright plugin

It provides function-scoped `page` and `context` fixtures and session-scoped `browser`, `browser_type`, `playwright` and `browser_name`. CLI options include `--browser`, `--headed`, `--device`, `--tracing`, `--video`, `--screenshot only-on-failure` and `--output`. These apply only to the default fixtures, not to contexts you create yourself. `--base-url http://localhost:8000` makes `page.goto("/")` relative. Override context options by redefining the session fixture `browser_context_args`, or per test with `@pytest.mark.browser_context_args(...)`.

## Locators and assertions

Recommended locators: `get_by_role`, `get_by_text`, `get_by_label`, `get_by_placeholder`, `get_by_alt_text`, `get_by_title`, `get_by_test_id` (`data-testid`). The docs discourage CSS and XPath as brittle. Locators are **strict**: an action on a locator matching more than one element throws.

`expect(...)` assertions **auto-retry** until they pass or time out. The default assertion timeout is **5 seconds**; change it globally with `expect.set_options(timeout=...)` or per call with `timeout=`. Useful ones: `to_be_visible`, `to_have_text`, `to_contain_text`, `to_have_count`, `to_have_attribute`, `to_have_accessible_name`, `to_be_focused`, `to_have_url`, `to_have_title`. `expect.soft` needs pytest-playwright ≥ 0.8.0.

```python
import re
from playwright.sync_api import Page, expect

def test_explorer_filters(page: Page, base_url):
    page.goto("/")
    page.get_by_role("link", name="Explorer").click()
    page.get_by_label("Study design").select_option("rct")
    expect(page.get_by_test_id("result-count")).to_have_text(re.compile(r"^\d+ records$"))
    expect(page.get_by_role("article")).not_to_have_count(0)
```

## Console capture (page and worker)

`page.on("console", handler)` receives a `ConsoleMessage` with `.type` (`"error"`, `"warning"`, `"log"`…), `.text`, `.location`, `.page` and, since v1.57, `.worker`. Messages from web workers also have a non-null `.page`. Uncaught exceptions arrive through the separate `page.on("pageerror")` event.

```python
@pytest.fixture
def console_errors(page):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    return errors

def test_home_has_no_console_errors(page, console_errors):
    page.goto("/")
    page.wait_for_load_state("networkidle")
    assert console_errors == []
```

## Viewport and mobile emulation

Use `browser.new_context(viewport={"width": 360, "height": 740})` or a device descriptor (`**playwright.devices["iPhone 13"]`), `page.set_viewport_size(...)`, `is_mobile`, `device_scale_factor`, `color_scheme`, `reduced_motion`, `forced_colors`, `contrast`, `offline=True` and `java_script_enabled=False`. Device descriptors carry a platform user agent; pass `user_agent=None` to keep the host's.

## Request interception

`page.on("request")` / `page.on("response")` observe traffic. `page.route(glob, handler)` intercepts it: `route.fulfill(...)` answers without the network, `route.continue_(...)` passes it on (optionally modified), and `route.abort()` fails it. `page.expect_response(pattern)` waits for a response. Globs: `*` matches anything except `/`, `**` matches anything including `/`, and a glob must match the **whole** URL. A Service Worker can hide requests from routing; `service_workers="block"` on the context avoids that.

```python
def test_live_tool_reports_cdn_failure(page):
    page.route("**/cdn.jsdelivr.net/pyodide/**", lambda r: r.abort())
    page.goto("/analyze.html")
    page.get_by_role("button", name="Analyze").click()
    expect(page.get_by_role("alert")).to_contain_text("could not load")
```

## Screenshots

`page.screenshot(path=..., full_page=True)`, `locator.screenshot(path=...)`, or capture into bytes (no `path`). Use them as failure evidence (`--screenshot only-on-failure`) and in `reports/`.

## Sources

* Getting started, Library: https://playwright.dev/python/docs/library. Verified: 2026-12-03.
* Pytest plugin reference: https://playwright.dev/python/docs/test-runners. Verified: 2026-12-03.
* Locators: https://playwright.dev/python/docs/locators. Verified: 2026-12-03.
* Assertions: https://playwright.dev/python/docs/test-assertions. Verified: 2026-12-03.
* ConsoleMessage: https://playwright.dev/python/docs/api/class-consolemessage. Verified: 2026-12-03.
* Emulation: https://playwright.dev/python/docs/emulation. Verified: 2026-12-03.
* Network: https://playwright.dev/python/docs/network. Verified: 2026-12-03.
* Screenshots: https://playwright.dev/python/docs/screenshots. Verified: 2026-12-03.
* Versions: https://pypi.org/pypi/playwright/json, https://pypi.org/pypi/pytest-playwright/json. Verified: 2026-12-03.
* `page.on("pageerror")` and `wait_for_load_state` are referenced from the Page API (https://playwright.dev/python/docs/api/class-page). That page was **not** fetched for this note; confirm the signatures there before relying on them.

## How this applies to EDUINTEL

* Required browser coverage (`CLAUDE.md` §8): navigation, filters, console errors, mobile layout (360 px width, §6) and the Pyodide worker (`testing-pyodide-web-worker.md`).
* Every page test asserts **data**, not just loading. For example, the Explorer count equals the number of records in `site/data/` that match the filter, computed in the test from the JSON.
* Prefer role and label locators. They double as accessibility checks, because a control without an accessible name cannot be found by `get_by_role(..., name=...)`.
* Serve `site/` with `python -m http.server` (see `netlify-deploy-verification.md`) and pass `--base-url`. Never test against production.
