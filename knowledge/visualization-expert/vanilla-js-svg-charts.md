# Dependency-free SVG charts in vanilla JS: viewBox, scales, ticks, accessibility

**Owner:** Visual (`visualization-expert`) · **Deliverable:** `site/js/charts.js` · **Verified:** 2026-12-03 (MDN; code run in Node 22)

## Why no library

The architecture fixes a vanilla HTML/CSS/JS front end with **no npm build step** and no third-party runtime dependencies (`docs/technical-recommendations.md` §4.2). The charts EDUINTEL needs (bars, share lines, heatmaps, small multiples, a flow diagram) are simple enough to write as about 300 lines of SVG-string or DOM code. A hand-written module is also fully testable in Node.

## Coordinate system: `viewBox`

MDN: the `viewBox` value is "a list of four numbers … `min-x`, `min-y`, `width`, and `height`", defining a rectangle in user space that is mapped "to the bounds of the viewport of an SVG element". With `viewBox` (and the default `preserveAspectRatio`), the drawing scales to the container. Draw in a fixed internal coordinate space (e.g. 640 × 320) and let CSS set the rendered width (`svg { width: 100%; height: auto; }`).

* Width or height values ≤ 0 disable rendering (MDN note).
* Text scales with the drawing, so check legibility at 360 px. On narrow screens, either use a separate narrow `viewBox` (e.g. 360 × 400 with horizontal bars) or set a minimum font size.

## Scales and ticks (tested)

```js
export function linearScale([d0, d1], [r0, r1]) {
  const k = (r1 - r0) / (d1 - d0 || 1);
  const f = (v) => r0 + (v - d0) * k;
  f.invert = (px) => d0 + (px - r0) / k;
  return f;
}
export function bandScale(domain, [r0, r1], padding = 0.2) {
  const step = (r1 - r0) / domain.length, bw = step * (1 - padding);
  const f = (key) => r0 + domain.indexOf(key) * step + (step - bw) / 2;
  f.bandwidth = () => bw;
  return f;
}
export function niceTicks(max, count = 5) {           // 0-based "nice" steps: 1, 2, 5 × 10^k
  const raw = max / count, mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step);
}
```

Node 22 results: `niceTicks(70)` → `[0, 20, 40, 60, 80]`; `niceTicks(7)` → `[0, 2, 4, 6, 8]`; with `y = linearScale([0, 80], [272, 20])`, `y(0) = 272`, `y(80) = 20`, `y.invert(146) = 40`. The SVG y axis points **down**, so the range is `[bottom, top]`.

Edge cases to handle: `max = 0` (all-zero data: `Math.log10(0)` is `-Infinity`, so guard it and use the ticks `[0, 1]`), negative values (not expected for counts), and an empty domain.

## A complete bar chart (tested)

```js
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export function barChartSVG({ id, title, desc, rows, width = 640, height = 320 }) {
  const m = { top: 20, right: 16, bottom: 48, left: 56 };
  const ticks = niceTicks(Math.max(...rows.map((r) => r.value)));
  const y = linearScale([0, ticks.at(-1)], [height - m.bottom, m.top]);      // zero baseline, always
  const x = bandScale(rows.map((r) => r.label), [m.left, width - m.right]);
  const bars = rows.map((r) => `<rect x="${x(r.label).toFixed(1)}" y="${y(r.value).toFixed(1)}" `
    + `width="${x.bandwidth().toFixed(1)}" height="${(y(0) - y(r.value)).toFixed(1)}">`
    + `<title>${esc(r.label)}: ${r.value}</title></rect>`).join("");
  const grid = ticks.map((t) => `<g transform="translate(0,${y(t).toFixed(1)})"><line x1="${m.left}" `
    + `x2="${width - m.right}" stroke="#ccc"/><text x="${m.left - 6}" dy="0.32em" text-anchor="end">${t}</text></g>`).join("");
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="${id}-t ${id}-d" `
    + `xmlns="http://www.w3.org/2000/svg"><title id="${id}-t">${esc(title)}</title>`
    + `<desc id="${id}-d">${esc(desc)}</desc>${grid}<g fill="#0072B2">${bars}</g></svg>`;
}
```

Run in Node 22 with three rows (2023: 40, 2024: 70, "2025*": 10), it returned a 1,148-character SVG beginning `<svg viewBox="0 0 640 320" role="img" aria-labelledby="c1-t c1-d" …><title id="c1-t">Records per year (n = 120)</title><desc id="c1-d">…`. Still to add for production: x-axis labels, axis titles, a partial-year hatch pattern (`<pattern>` in `<defs>`), and the data table.

## Contrast helper (tested)

```js
export function relLum(hex) {          // WCAG relative luminance (sRGB)
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
export const contrast = (a, b) => { const [l1, l2] = [relLum(a), relLum(b)].sort((p, q) => q - p);
  return (l1 + 0.05) / (l2 + 0.05); };
// contrast("#0072B2", "#FFFFFF") -> 5.19
```

## String building vs DOM building

* **SVG strings** (as above) are pure functions, testable in Node without a DOM. Insert them with `container.innerHTML = svg` only for data from our own `site/data/` (escape every label with `esc`).
* **DOM building** (`document.createElementNS("http://www.w3.org/2000/svg", "rect")`) is needed for interactive marks (focus, keyboard handlers). SVG elements **must** be created with the SVG namespace; `createElement("rect")` creates an HTML element that does not render.
* Interactive marks: `tabindex="0"`, an accessible name per mark, and visible focus styles. Do not put `role="img"` on the root of an interactive chart (it makes descendants presentational; see `accessible-svg-charts.md`).

## Testing

* Unit (Node, no DOM): scales, ticks, string output (zero baseline, `viewBox`, `<title>` first, escaped labels).
* Browser (Playwright, owned by QA): render each page at 360 px and 1280 px, assert no console errors, every `svg[role=img]` has an accessible name, and the numbers match the JSON.

## How this applies to EDUINTEL

* `site/js/charts.js` exports `linearScale`, `bandScale`, `niceTicks`, `barChart`, `shareLines`, `heatmap`, `smallMultiples`, `flowDiagram`, plus `contrast` for the palette test. It is an ES module loaded with `<script type="module">`, with no bundler.
* The zero baseline and the shared y-scale for multiples are hard-coded defaults, so the boundary "no encodings that exaggerate small differences" is enforced in code.
* Every chart function takes `title`, `desc` and `n`, and refuses to render without them (it throws), so the furniture standard cannot be skipped.

## Sources

* MDN, `viewBox`: https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/viewBox (Verified: 2026-12-03)
* MDN, SVG `<title>` / `<desc>`, ARIA `img` role: https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/title, https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/desc, https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role (Verified: 2026-12-03)
* W3C WCAG 2.2, relative luminance (in Understanding 1.4.11): https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (Verified: 2026-12-03)
* MDN, `Document.createElementNS`: https://developer.mozilla.org/en-US/docs/Web/API/Document/createElementNS (not fetched; namespace requirement stated from standard DOM behaviour)
* Code run in Node v22.23.5 (scripts in the session scratchpad) (Verified: 2026-12-03)
* Project docs: `docs/technical-recommendations.md` §4.2 (vanilla JS, no npm build)
