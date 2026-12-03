# Accessibility checks: axe-core rules, axe with Playwright (Python), keyboard tests

**Owner:** Quality (`qa-engineer`), with Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against github.com/dequelabs/axe-core and playwright.dev (via Firecrawl). npm latest: **axe-core 4.14.1**, **@axe-core/playwright 4.14.1**.

## What axe-core is (and is not)

* An open-source accessibility rules engine by Deque. Its README states it finds "on average 57% of WCAG issues automatically" and returns elements as **incomplete** when it cannot decide, which then need manual review. It aims for zero false positives ("bugs notwithstanding").
* Rules are grouped in `doc/rule-descriptions.md` as WCAG 2.0, 2.1 and 2.2 Level A/AA, best practices, AAA, experimental and deprecated. Each rule carries tags such as `wcag2a`, `wcag2aa`, `wcag21aa`, `wcag22aa`, `best-practice`, and per-criterion tags like `wcag111` (SC 1.1.1).
* Every violation has an `impact`: `minor`, `moderate`, `serious` or `critical`.
* The Playwright docs add the necessary caveat: automated tests catch some problems, but many are only found through manual testing; combine automated, manual and inclusive user testing.

Rules most relevant to a static app with SVG charts (from `rule-descriptions.md`, axe 4.14): `color-contrast`, `image-alt`, `svg-img-alt` (SVG with an `img` role needs accessible text), `role-img-alt`, `button-name`, `link-name`, `label`, `html-has-lang`, `document-title`, `duplicate-id-aria`, `aria-valid-attr`, `list`/`listitem`, `nested-interactive`, `scrollable-region-focusable`, `target-size` (WCAG 2.2 AA), and best practices `landmark-one-main`, `region`, `page-has-heading-one`, `heading-order`.

## Running axe from Python Playwright

The official Playwright guide uses the Node package `@axe-core/playwright` (`new AxeBuilder({ page }).withTags([...]).analyze()`, with `include()`, `exclude()` and `disableRules()`). In Python, the dependency-free equivalent is to inject a **pinned, vendored** `axe.min.js` (from the axe-core package) and call `axe.run`, which returns a Promise when no callback is given:

```python
# tests/browser/test_a11y.py
import json, pathlib, pytest
from playwright.sync_api import Page, expect

AXE = pathlib.Path(__file__).parent / "vendor" / "axe.min.js"   # axe-core 4.14.1, committed; never fetched at test time
WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
PAGES = ["/", "/explorer.html", "/evidence.html", "/gaps.html", "/analyze.html", "/methodology.html"]

def run_axe(page: Page, tags=WCAG, context=None):
    page.add_script_tag(path=str(AXE))
    return page.evaluate(
        "([ctx, tags]) => axe.run(ctx || document, {runOnly: {type: 'tag', values: tags}})",
        [context, tags])

@pytest.mark.browser
@pytest.mark.parametrize("path", PAGES)
def test_no_serious_wcag_violations(page: Page, path, tmp_path):
    page.goto(path)
    page.wait_for_load_state("networkidle")              # scan the rendered state, charts included
    results = run_axe(page)
    (tmp_path / "axe.json").write_text(json.dumps(results, indent=2))   # evidence
    bad = [(v["id"], v["impact"], [n["target"] for n in v["nodes"]])
           for v in results["violations"] if v["impact"] in ("serious", "critical")]
    assert bad == [], bad
```

Report minor and moderate violations as findings, not silent passes. Record `results["incomplete"]` for manual review. The docs warn that a scan reflects the page **as it is when called**, so open menus and dialogs (and wait for them) before scanning them. A third-party PyPI wrapper, `axe-playwright-python` (0.1.10), also exists; it is not an official Deque or Microsoft package, so prefer the vendored approach unless the team reviews it.

To suppress a known issue, follow the Playwright guidance: `exclude` a specific selector or disable one rule temporarily, and never snapshot the whole violations array. Each suppression needs a finding id.

## Keyboard navigation tests

axe cannot judge focus order or keyboard traps. Test them directly:

```python
@pytest.mark.browser
def test_filters_are_keyboard_operable(page: Page):
    page.goto("/explorer.html")
    page.keyboard.press("Tab")                                   # first stop: skip link
    expect(page.get_by_role("link", name="Skip to main content")).to_be_focused()
    page.keyboard.press("Enter")
    for _ in range(20):                                          # reach the design filter by Tab only
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement?.id") == "filter-design":
            break
    else:
        pytest.fail("design filter not reachable by keyboard")
    page.keyboard.press("ArrowDown")
    expect(page.get_by_test_id("result-count")).not_to_have_text("")

def test_focus_is_visible(page: Page):
    page.goto("/")
    page.keyboard.press("Tab")
    outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    assert outline != "none"
```

Also check that Escape closes dialogs and returns focus, that no element has a positive `tabindex`, and that `to_have_accessible_name` holds for icon buttons and chart containers.

## Sources

* axe-core README (57% figure, incomplete results, manifesto): https://github.com/dequelabs/axe-core (raw README on the `develop` branch). Verified: 2026-12-03.
* axe-core rule descriptions (rule list and tags, 4.14): https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md. Verified: 2026-12-03.
* axe-core API (`axe.run`, `runOnly`, tags table, Promise return, `impact` values): https://github.com/dequelabs/axe-core/blob/develop/doc/API.md. Verified: 2026-12-03.
* Playwright, Accessibility testing (Node/TS guide; there is no Python page): https://playwright.dev/docs/accessibility-testing. Verified: 2026-12-03. `https://playwright.dev/python/docs/accessibility-testing` returns "not available for Python".
* Playwright Python assertions (`to_be_focused`, `to_have_accessible_name`): https://playwright.dev/python/docs/test-assertions. Verified: 2026-12-03.
* Versions: https://registry.npmjs.org/axe-core/latest, https://registry.npmjs.org/@axe-core/playwright/latest, https://pypi.org/pypi/axe-playwright-python/json. Verified: 2026-12-03.
* `page.add_script_tag(path=...)` and `page.keyboard.press` are Page API methods; that API page was not fetched for this note, so confirm the signatures there before use.

## How this applies to EDUINTEL

* `CLAUDE.md` §6 sets "accessible per WCAG 2.2 AA intent" and a 360 px layout, so run the axe suite at desktop size **and** at a 360 px viewport. Use the `wcag22aa` tag in addition to 2.0/2.1.
* SVG charts are the biggest risk: each needs `role="img"` with an accessible name (or a data-table alternative). `svg-img-alt` and `role-img-alt` catch missing names, but not misleading ones, so review chart text manually.
* Serious and critical violations are **major** findings (see `knowledge/meta-agent/finding-severity-rubric.md`); a keyboard trap is at least major.
* Vendoring `axe.min.js` keeps the test offline and reproducible; record its version in `reports/test-report.md`.
