# Accessible charts: WCAG 2.2 (1.1.1, 1.4.1, 1.4.11) and accessible SVG

**Owner:** Visual (`visualization-expert`), with Interface (`frontend-engineer`, expert in `frontend-accessibility`) · **Verified:** 2026-12-03

## The three success criteria that govern charts

**1.1.1 Non-text Content (Level A).** "All non-text content that is presented to the user has a text alternative that serves the equivalent purpose", with listed exceptions. The Understanding document puts charts and diagrams in the general case, where "short and long text alternatives can be used as needed". Its long-description techniques include **ARIA15** (`aria-describedby`), **G73**/**G74** (a long description adjacent or nearby) and **G92**.

**1.4.1 Use of Color (Level A).** "Color is not used as the only visual means of conveying information, indicating an action, prompting a response, or distinguishing a visual element."
* Notes from the Understanding document: if two colours also differ in lightness with a contrast ratio of **3:1 or more**, that counts as an additional visual distinction. If users must identify a **particular** colour (e.g. "green = valid"), another indicator is needed regardless of contrast.
* Failure **F13** applies directly to charts: a chart "that conveys information by color" whose text alternative omits the colour-coded information.
* Sufficient technique **G111**: "Using color and pattern".

**1.4.11 Non-text Contrast (Level AA).** "Graphical Objects" (the "parts of graphics required to understand the content") need a contrast ratio of **at least 3:1 against adjacent color(s)**.
* The Understanding document's line-graph example: the lines "should have 3:1 contrast against their background", but "they do not need to contrast with each other" when they do not overlap.
* Its pie-chart example: if the slice values are also presented in a conforming way (e.g. as text labels), the slices are no longer "required for understanding".

### What this means for the Okabe–Ito palette on a white background

Contrast ratios computed with the WCAG relative-luminance formula:

| Colour | Hex | vs #FFFFFF | vs #1A1A1A |
|---|---|---|---|
| blue | #0072B2 | **5.19** | 3.36 |
| vermillion | #D55E00 | **3.87** | 4.50 |
| bluish green | #009E73 | **3.42** | 5.09 |
| reddish purple | #CC79A7 | **3.06** | 5.69 |
| gray | #999999 | 2.85 ✗ | 6.11 |
| sky blue | #56B4E9 | 2.31 ✗ | 7.54 |
| orange | #E69F00 | 2.25 ✗ | 7.73 |
| yellow | #F0E442 | 1.32 ✗ | 13.16 |

On white, orange, sky blue, yellow and grey **fail 3:1** as fills or lines. Give those marks a dark outline (`stroke="#333"`), use them only behind text labels, or keep them for the dark theme.

## Accessible SVG structure

From MDN:
* `<title>` gives an accessible **short-text** description of an SVG container or graphics element. For SVG 1.1 compatibility it should be the **first child** of its parent. If visible text already describes the element, reference it with `aria-labelledby` instead.
* `<desc>` gives an accessible **long-text** description. It is not rendered. If `aria-describedby` is used, it "will take precedence over `<desc>`".
* ARIA `role="img"`: "it is a good idea to set `role="img"` on the outer `<svg>` element and give it a label". Screen readers then treat the SVG as one entity and do not read every child node. Descendants of `role="img"` become presentational. An accessible name is **required**: use `aria-labelledby` when a visible label exists, otherwise `aria-label`.

```html
<figure>
  <svg viewBox="0 0 640 320" role="img" aria-labelledby="c1-t c1-d">
    <title id="c1-t">Records per year, 2015–2026 (n = 2,487)</title>
    <desc id="c1-d">Bar chart. Records rise from 41 in 2015 to 612 in 2024; 2026 is a partial year (to snapshot date).</desc>
    <!-- marks; individual <title> on each rect gives a hover tooltip -->
  </svg>
  <figcaption>Counts of OpenAlex+ERIC records classified as … Snapshot 2026-MM-DD.
    <button aria-controls="c1-table" aria-expanded="false">Show data table</button></figcaption>
  <table id="c1-table" hidden>…</table>
</figure>
```

Choosing the pattern:

* **Static summary chart:** `role="img"` + `<title>` + `<desc>` + an adjacent data table (the long description, technique G74/G92).
* **Interactive chart** (focusable bars, tooltips): do **not** put `role="img"` on the root, because it would hide the focusable children. Make each mark a keyboard-focusable element with its own accessible name, and keep the data table.
* Tooltips are not enough on their own. Keyboard users need focus access, and the values must also exist in the table.

## Checklist (per chart)

- [ ] Accessible name (`<title>` or `aria-label`) states what is shown, with n
- [ ] Long description gives the main pattern **and** names any colour-coded groups (avoids F13)
- [ ] Data table available (toggle) with the same numbers
- [ ] Categories distinguished by colour **and** label, shape or pattern (1.4.1)
- [ ] Marks and gridlines needed for reading have ≥ 3:1 contrast (1.4.11); text ≥ 4.5:1 (1.4.3)
- [ ] Works at 200% zoom and on narrow screens (`viewBox`, no fixed px width)
- [ ] `prefers-reduced-motion` disables transitions

## How this applies to EDUINTEL

* `site/js/charts.js` builds every SVG with `role="img"`, `aria-labelledby` → `<title>` + `<desc>`, and generates the `<desc>` text from the same data, so the summary never drifts from the picture.
* The palette module stores the contrast table above and picks outline or no outline automatically for light themes.
* Playwright tests (QA) assert that every `svg[role=img]` has a non-empty accessible name and a sibling table.

## Sources

* W3C, Understanding SC 1.1.1 Non-text Content (WCAG 2.2): https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html (Verified: 2026-12-03)
* W3C, Understanding SC 1.4.1 Use of Color (WCAG 2.2): https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html (Verified: 2026-12-03)
* W3C, Understanding SC 1.4.11 Non-text Contrast (WCAG 2.2), including the relative-luminance definition used for the table: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (Verified: 2026-12-03)
* MDN, `<title>` (SVG): https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/title (Verified: 2026-12-03)
* MDN, `<desc>` (SVG): https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/desc (Verified: 2026-12-03)
* MDN, ARIA `img` role (SVG and `role="img"`): https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role (Verified: 2026-12-03)
* Contrast values computed with Node 22 from the WCAG formula (script in the session scratchpad) (Verified: 2026-12-03)
* SC 1.4.3 (text contrast 4.5:1) is cited from general WCAG knowledge; its Understanding page was not fetched in this pass.
