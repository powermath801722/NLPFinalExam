# Responsive layout: viewport meta, grid, flexbox, media queries and user preferences

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl)

EDUINTEL must work at **360 px wide** (CLAUDE.md §6) and up to wide desktop screens, with no horizontal scrolling of the page body. Wide data tables may scroll inside their own container.

## 1. The viewport meta tag

[MDN, `<meta name="viewport">`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport):

- `width=device-width` sets the layout viewport to the device width. `initial-scale` sets the zoom level when the page first loads.
- `maximum-scale`, `minimum-scale` and `user-scalable` exist, but MDN notes iOS 10+ ignores `maximum-scale` and `user-scalable`. MDN also warns that disabling zoom harms people with low vision. WCAG requires text to be resizable to 200%, and MDN recommends allowing at least 5× zoom as good practice.
- Newer keys exist: `interactive-widget` (how the virtual keyboard resizes the viewport) and `viewport-fit` (notched displays). We do not need either.

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

Never add `user-scalable=no` or `maximum-scale=1`.

## 2. Grid for two dimensions, flexbox for one

[MDN, CSS grid layout](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_grid_layout/Basic_concepts_of_grid_layout) describes grid as a **two-dimensional** system of rows and columns. The `fr` unit shares out free space, so `grid-template-columns: repeat(3, 1fr)` creates three equal tracks. `minmax(100px, auto)` sets a track's minimum and maximum size.

[MDN, Flexbox basics](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_flexible_box_layout/Basic_concepts_of_flexbox) describes flexbox as **one-dimensional**. `flex-direction` sets the main axis, and the cross axis is perpendicular to it.

| Region | Tool | Why |
|---|---|---|
| Page shell (header / filters / results) | grid | rows and columns change with width |
| Card grid on Overview | grid with `repeat(auto-fill, minmax(…))` | wraps without media queries |
| Filter chips, toolbar buttons, legend | flexbox with `flex-wrap: wrap` | one row that wraps |
| Record card internals | flexbox column | simple stacking |

```css
/* site/css/layout.css — mobile first */
.shell {
  display: grid;
  grid-template-columns: 1fr;          /* 360 px: one column */
  gap: 1rem;
}
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
  gap: 1rem;
}
.chips { display: flex; flex-wrap: wrap; gap: .5rem; }
.table-wrap { overflow-x: auto; }      /* wide tables scroll inside, not the page */

@media (min-width: 48rem) {
  .shell { grid-template-columns: 18rem 1fr; }   /* filters beside results */
}
```

The `auto-fill` + `minmax()` combination is a standard grid idiom built from the features above. The exact breakpoint (48rem) is our choice, not a standard.

## 3. Media queries

[MDN, Using media queries](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_media_queries/Using_media_queries):

- A query has an optional **media type** (`all`, `print`, `screen`) and **media features** in parentheses.
- Logical operators are `not`, `and` and `only`. A comma-separated list matches if any query matches.
- Queries are case-insensitive.
- A `<link rel="stylesheet" media="…">` whose query does not match is **still downloaded**, at low priority. So splitting CSS by media does not save bytes on first load.

We use `rem`-based `min-width` breakpoints (mobile first) and a `print` block that hides navigation and filters.

## 4. `prefers-reduced-motion`

[MDN, `prefers-reduced-motion`](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion):

- Values are `no-preference` and `reduce`.
- In boolean form, `@media (prefers-reduced-motion)` matches the same as `reduce`.
- MDN ties it to people with vestibular motion disorders.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

The same check is available to JavaScript (for chart transitions or `scrollIntoView({behavior})`):

```js
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
heading.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
```

## 5. `prefers-color-scheme`

[MDN, `prefers-color-scheme`](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-color-scheme):

- Values are `light` and `dark`.
- MDN notes that `light` also covers the case where the user has expressed no active preference.

Drive every colour, chart colours included, from custom properties so one block switches the theme:

```css
:root {
  color-scheme: light dark;
  --bg: #ffffff; --fg: #1a1a1a; --muted: #555; --focus: #0b57d0;
  --series-1: #1f5fa8; --series-2: #b3541e;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #121212; --fg: #ececec; --muted: #b0b0b0; --focus: #8ab4f8;
          --series-1: #7fb2ef; --series-2: #f0a070; }
}
```

The hex values are placeholders. Each pair must be **measured** against WCAG 1.4.3 (4.5:1 text) and 1.4.11 (3:1 for UI and graphics) in both themes before shipping.

## How this applies to EDUINTEL

- `site/index.html` carries `<meta name="viewport" content="width=device-width, initial-scale=1">` and nothing that blocks zoom.
- `site/css/*` is mobile first. At 360 px the filters collapse into a `<details>` disclosure above the results. The Explorer table sits in `.table-wrap` so only the table scrolls sideways.
- Charts from `site/js/charts.js` read colours from CSS custom properties (`getComputedStyle`), so dark mode needs no second code path. Visual owns the palette; Interface owns the variables.
- All transitions respect `prefers-reduced-motion`. Route changes never animate scroll when it is set.
- QA's Playwright suite runs each route at 360×800 and 1280×800 and asserts `document.documentElement.scrollWidth <= innerWidth` (no page-level horizontal scroll).

## Sources

- MDN, `<meta name="viewport">`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport (Verified: 2026-12-03 via Firecrawl)
- MDN, Basic concepts of grid layout: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_grid_layout/Basic_concepts_of_grid_layout (Verified: 2026-12-03 via Firecrawl)
- MDN, Basic concepts of flexbox: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_flexible_box_layout/Basic_concepts_of_flexbox (Verified: 2026-12-03 via Firecrawl)
- MDN, Using media queries: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_media_queries/Using_media_queries (Verified: 2026-12-03 via Firecrawl)
- MDN, `prefers-reduced-motion`: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion (Verified: 2026-12-03 via Firecrawl)
- MDN, `prefers-color-scheme`: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-color-scheme (Verified: 2026-12-03 via Firecrawl)
- Unverified here: the `color-scheme` property and `matchMedia()` pages were not re-read today; they are standard and widely supported, but check MDN before relying on edge cases.
