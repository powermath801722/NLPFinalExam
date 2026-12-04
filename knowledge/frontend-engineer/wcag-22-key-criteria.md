# WCAG 2.2: the success criteria that matter most for EDUINTEL

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against the W3C Recommendation text at https://www.w3.org/TR/WCAG22/ (via Firecrawl)

Our target is **WCAG 2.2 Level AA intent** for a data-heavy single-page app: an Explorer table with filters, SVG charts, record detail views and a text-analysis panel. Below, each criterion is paraphrased from the normative text, with short quotes, then turned into concrete checks.

## The ten criteria

### 1.1.1 Non-text Content (Level A)
All non-text content needs "a text alternative that serves the equivalent purpose". Controls and inputs need a name describing their purpose; pure decoration must be ignorable by assistive technology.
- **Charts:** each SVG chart gets `role="img"` plus an accessible name (`<title>` or `aria-labelledby`) and a short summary, **and** a data table or a "View as table" toggle with the same numbers.
- Icon-only buttons (filter reset, close) need `aria-label`; decorative SVG icons get `aria-hidden="true"`.

### 1.3.1 Info and Relationships (Level A)
Structure and relationships "conveyed through presentation can be programmatically determined or are available in text".
- Use real headings, lists, `<table>` with `<th scope>`, `<label for>`, `<fieldset>/<legend>` for filter groups (see `semantic-html.md`). Do not fake headings with bold `<div>`s.

### 1.4.3 Contrast (Minimum) (Level AA)
Text and images of text need a contrast ratio of **at least 4.5:1**; large-scale text (at least 18 pt, or 14 pt bold) needs **3:1**. Inactive components, decoration and logos are exempt.
- Check both light and dark themes (`prefers-color-scheme`), including chart axis labels and placeholder text.

### 1.4.11 Non-text Contrast (Level AA)
Visual information needed to identify UI components and states, and graphical objects needed to understand content, need **at least 3:1** against adjacent colours.
- Input borders, focus rings, checkbox states, chart bars/lines and legend swatches. Do not rely on two similar pastel series colours; add direct labels or patterns.

### 2.1.1 Keyboard (Level A)
"All functionality of the content is operable through a keyboard interface" without timing requirements (path-dependent input such as freehand drawing is the exception).
- Every filter, sort header, chart interaction (tooltips must also be reachable via focus or the table alternative), record link and the analysis panel's "Analyze" button.

### 2.4.3 Focus Order (Level A)
If sequential navigation affects meaning or operation, focus order must preserve "meaning and operability".
- After a hash-route change, move focus to the new view's `<h1>` (with `tabindex="-1"`). After opening a dialog, focus goes into it and returns to the trigger on close.

### 2.4.7 Focus Visible (Level AA)
Keyboard-operable UI has "a mode of operation where the keyboard focus indicator is visible".
- Never `outline: none` without a replacement; use `:focus-visible` styling with at least 3:1 contrast (1.4.11).

### 2.4.11 Focus Not Obscured (Minimum) (Level AA, new in 2.2)
When a component receives keyboard focus, it is "not entirely hidden due to author-created content".
- Sticky headers, sticky filter bars and cookie-style banners must not cover the focused row. Use `scroll-padding-top` equal to the sticky header height.

### 2.5.8 Target Size (Minimum) (Level AA, new in 2.2)
Pointer targets are **at least 24 × 24 CSS pixels**, with exceptions: spacing (undersized targets whose 24 px circles do not intersect), an equivalent control, inline targets in text, user-agent-controlled targets, and essential presentation.
- Pagination buttons, chip-style filter "×" buttons, sort arrows and chart legend toggles: give them `min-width: 24px; min-height: 24px` (we aim for 44 px on touch layouts as a comfort margin, not a WCAG requirement).

### 4.1.2 Name, Role, Value (Level A)
For all UI components, name and role "can be programmatically determined", user-settable states can be set programmatically, and changes are announced to assistive technology. Standard HTML controls already satisfy it when used as specified.
- Prefer `<button>`, `<a href>`, `<input>`, `<select>`, `<details>` over clickable `<div>`s. Custom toggles need `aria-pressed`; expandable panels need `aria-expanded`; result counts after filtering go in an `aria-live="polite"` region.

## Quick test protocol

| Check | Tool |
|---|---|
| Tab through every route; focus visible and never hidden | manual + Playwright keyboard test |
| Contrast of text and UI parts, both themes | browser devtools contrast checker |
| Names/roles of controls | accessibility tree in devtools; axe-core in Playwright |
| Target size | Playwright `boundingBox()` assertions on small controls |
| Charts have table alternatives | manual review per chart |

## How this applies to EDUINTEL

- Each chart in `site/js/charts.js` must render (a) the SVG with an accessible name and description and (b) a visually available table from the same JSON. This also helps the methodology goal: readers can check the numbers.
- The Explorer's result count ("312 records match") is announced via a polite live region after debounced filtering (`search-filter-performance.md`).
- The Analyze panel announces progress ("Loading Python runtime… 3 of 4") in a live region, because Pyodide takes seconds on a cold load.
- QA (`tests/browser/`) runs axe-core plus keyboard-only navigation on every route; failures block merge.

## Sources

- W3C, Web Content Accessibility Guidelines (WCAG) 2.2: https://www.w3.org/TR/WCAG22/ (Verified: 2026-12-03 via Firecrawl; sections 1.1.1, 1.3.1, 1.4.3, 1.4.11, 2.1.1, 2.4.3, 2.4.7, 2.4.11, 2.5.8, 4.1.2 read in full)
- Linked "Understanding" documents for each criterion, e.g. https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html and https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html (linked from the spec; not read in full today)
