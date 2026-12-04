// EDUINTEL charts: dependency-free, hand-built SVG (Visual, `visualization-expert`).
//
// Contract (agreed with Interface): every chart function takes (container, spec), renders an
// accessible <figure> into `container` and returns that <figure> element.
//   * <svg role="img" aria-labelledby="<title-id> <desc-id>"> with <title> and <desc>;
//   * a visible <figcaption>: title, caption, "Method: ... · n = ... · Snapshot ..." line, caveats;
//   * a <details> "Show data table" with a real <table> built from the same data;
//   * units and labelled axes; zero baselines for counts; colour never the only encoding;
//   * NO inline `style` attributes (CSP style-src 'self'): all styling is in css/charts.css classes.
// Text is only ever set with textContent (never innerHTML), so spec strings cannot inject markup.
// Output is deterministic: no random ids, no dates, ids derive from a hash of the spec.
// Descriptive only: no function here can draw an "evidence score" or rank authors/institutions.

const SVG_NS = "http://www.w3.org/2000/svg";

/** Method labels used in captions (CLAUDE.md section 6). Any non-empty string is accepted. */
export const METHOD_LABELS = Object.freeze([
  "NLTK", "spaCy", "NLTK + spaCy", "rule-based classifier", "computed in your browser",
  "scikit-learn NMF", "source metadata", "benchmark scoring",
]);

/**
 * Palette (single source of truth; css/charts.css repeats these hex values and the test
 * tests/browser/test_charts.mjs checks that they match and recomputes the contrast ratios).
 * Categorical: Okabe-Ito with orange, sky blue, reddish purple adjusted so every mark has at
 * least 3:1 contrast against white (WCAG 2.2 SC 1.4.11); yellow is dropped (1.32:1);
 * grey is darkened to #767676.
 */
export const PALETTE = Object.freeze({
  background: "#FFFFFF",
  ink: "#1A1A1A",
  muted: "#595959",
  axis: "#767676",
  categorical: Object.freeze([
    { name: "blue", hex: "#0072B2", source: "Okabe-Ito blue (unchanged)" },
    { name: "vermillion", hex: "#D55E00", source: "Okabe-Ito vermillion (unchanged)" },
    { name: "bluish green", hex: "#009E73", source: "Okabe-Ito bluish green (unchanged)" },
    { name: "reddish purple", hex: "#B6709F", source: "Okabe-Ito #CC79A7 darkened (was 3.06:1)" },
    { name: "dark orange", hex: "#B07A00", source: "Okabe-Ito orange #E69F00 darkened (was 2.25:1)" },
    { name: "mid blue", hex: "#4890C8", source: "Okabe-Ito sky blue #56B4E9 darkened (was 2.31:1)" },
    { name: "grey", hex: "#767676", source: "Okabe-Ito grey #999999 darkened (was 2.85:1)" },
  ]),
  // Single-hue sequential ramp for counts; step 0 = zero records. Lighter = fewer.
  sequential: Object.freeze(["#FFFFFF", "#E3EDF7", "#B7D0E8", "#86AED6", "#4F86BE", "#1F5F9E"]),
  cellBorder: "#767676",
});

// ------------------------------------------------------------------------------------ helpers
const FS = 12; // base font size in px (CSS sets the same size; used only for width estimates)
const CHAR_W = 6.6; // approximate average character width at FS, in px

const rnd = (n) => { const v = Math.round(n * 100) / 100; return Object.is(v, -0) ? 0 : v; };
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const isNum = (v) => typeof v === "number" && Number.isFinite(v);

/** Integer with thousands separators, locale independent. */
export function fmtInt(n) {
  if (!isNum(n)) return "n/a";
  return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}
/** Share 0-1 as a percentage with one decimal. */
export function fmtPct(share) { return isNum(share) ? `${(share * 100).toFixed(1)}%` : "n/a"; }
/** Decimal with at most `d` places, no trailing zeros. */
export function fmtNum(v, d = 2) { return isNum(v) ? String(Number(v.toFixed(d))) : "n/a"; }
const fmtVal = (v, kind) => (kind === "percent" ? fmtPct(v) : fmtInt(v));

function humanize(key) {
  const s = String(key).replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** FNV-1a hash (32-bit) as base-36: deterministic ids. */
function hash(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i += 1) { h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(36);
}

/** Wrap text on spaces, underscores and hyphens into lines of at most maxChars characters. */
export function wrapText(text, maxChars) {
  const words = String(text).split(/(?<=[\s_-])/);
  const lines = [];
  let cur = "";
  for (const w of words) {
    if (cur && (cur + w).trimEnd().length > maxChars) { lines.push(cur.trimEnd()); cur = w.trimStart(); }
    else cur += w;
  }
  if (cur.trim()) lines.push(cur.trimEnd());
  return lines.length ? lines : [""];
}

/** Links in data tables: only same-site relative URLs or http(s). Never javascript: or data:. */
function safeHref(href) {
  if (typeof href !== "string" || !href) return null;
  if (/^\s*(javascript|data|vbscript):/i.test(href)) return null;
  return href;
}

function niceScale(max) {
  if (!(max > 0)) return { max: 1, ticks: [0, 1] };
  const raw = max / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const ticks = [];
  for (let i = 0; i * step <= max + step * 0.999999; i += 1) {
    ticks.push(Number((i * step).toPrecision(12)));
    if (i * step >= max) break;
  }
  return { max: ticks[ticks.length - 1], ticks };
}

/** Black or white, whichever has more contrast with the background hex. */
function relLum(hex) {
  const n = parseInt(hex.slice(1), 16);
  const f = (c) => { const x = c / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; };
  return 0.2126 * f((n >> 16) & 255) + 0.7152 * f((n >> 8) & 255) + 0.0722 * f(n & 255);
}
/** WCAG 2.2 contrast ratio between two #RRGGBB colours. */
export function contrastRatio(a, b) {
  const x = relLum(a); const y = relLum(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
const textOn = (bg) => (contrastRatio(bg, "#000000") >= contrastRatio(bg, "#FFFFFF") ? "dark" : "light");

// ------------------------------------------------------------------------------- DOM builders
function setAttrs(node, attrs) {
  if (!attrs) return node;
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") throw new Error("charts.js never sets inline style attributes (CSP style-src 'self')");
    if (v === null || v === undefined || v === false) continue;
    node.setAttribute(k, typeof v === "number" ? String(rnd(v)) : String(v));
  }
  return node;
}
const html = (doc, tag, attrs, text, parent) => {
  const n = doc.createElement(tag);
  setAttrs(n, attrs);
  if (text !== undefined && text !== null) n.textContent = String(text);
  if (parent) parent.appendChild(n);
  return n;
};
const svgEl = (doc, tag, attrs, parent, text) => {
  const n = doc.createElementNS(SVG_NS, tag);
  setAttrs(n, attrs);
  if (text !== undefined && text !== null) n.textContent = String(text);
  if (parent) parent.appendChild(n);
  return n;
};

/** Draw (possibly multi-line) text. Returns the number of lines drawn. */
function drawText(doc, parent, x, y, text, { cls = "", anchor = "start", lh = 14, rotate = null } = {}) {
  const lines = Array.isArray(text) ? text : [text];
  const t = svgEl(doc, "text", {
    x, y, class: `c-text ${cls}`.trim(), "text-anchor": anchor === "start" ? null : anchor,
    transform: rotate === null ? null : `rotate(${rotate} ${rnd(x)} ${rnd(y)})`,
  }, parent);
  lines.forEach((ln, i) => svgEl(doc, "tspan", { x, dy: i === 0 ? 0 : lh }, t, ln));
  return lines.length;
}

// ----------------------------------------------------------------------------- figure frame
/**
 * Build the <figure>, <figcaption>, and return helpers to mount the svg, notes and table.
 * `info`: { n, unit, summary, exploratory, caveats[], fixedCaption }
 */
function frame(container, spec, type, info) {
  if (!container || !container.ownerDocument) throw new TypeError(`${type}: container must be a DOM element`);
  if (!spec || typeof spec !== "object") throw new TypeError(`${type}: spec must be an object`);
  if (typeof spec.method !== "string" || !spec.method.trim()) {
    throw new TypeError(`${type}: spec.method is required (e.g. "NLTK", "spaCy", "rule-based classifier")`);
  }
  const caption = spec.caption || info.fixedCaption;
  if (!caption) throw new TypeError(`${type}: spec.caption is required (plain-language caption)`);
  const title = spec.title || String(caption).split(/(?<=[.!?])\s/)[0].slice(0, 110);
  const doc = container.ownerDocument;
  container.replaceChildren();

  const measured = container.clientWidth || 0;
  const W = Math.round(clamp(spec.width || measured || 640, 320, 960));
  const seed = hash(`${type}|${W}|${JSON.stringify(spec)}`);
  let prefix = spec.id ? String(spec.id) : `c${seed}`;
  for (let i = 2; doc.getElementById(`${prefix}-t`); i += 1) prefix = `${spec.id || `c${seed}`}-${i}`;

  const root = html(doc, "figure", { class: `chart chart--${type}`, id: `${prefix}-fig`, "data-chart": type });
  container.appendChild(root);
  const cap = html(doc, "figcaption", { class: "chart__caption" }, null, root);
  const titleRow = html(doc, "p", { class: "chart__titlerow" }, null, cap);
  html(doc, "strong", { class: "chart__title" }, title, titleRow);
  if (spec.exploratory ?? info.exploratory) {
    html(doc, "span", { class: "chart__badge" }, "Exploratory", titleRow);
  }
  html(doc, "span", { class: "chart__caption-text" }, caption, html(doc, "p", { class: "chart__text" }, null, cap));
  const metaParts = [`Method: ${spec.method}`];
  metaParts.push(info.n !== undefined && info.n !== null ? `n = ${isNum(info.n) ? fmtInt(info.n) : info.n} ${info.unit || "records"}` : "n not stated by the caller");
  const snap = spec.snapshot || info.snapshot;
  if (snap) metaParts.push(`Snapshot ${snap}`);
  html(doc, "p", { class: "chart__meta" }, metaParts.join(" · "), cap);
  for (const c of [...(info.caveats || []), ...(spec.caveat ? [spec.caveat] : [])]) {
    html(doc, "p", { class: "chart__caveat" }, c, cap);
  }

  const api = {
    doc, root, W, prefix, title,
    /** Visible note placed before the svg (e.g. the PRISMA honesty statement). */
    note(text, cls = "chart__statement") { return html(doc, "p", { class: cls, role: "note" }, text, root); },
    /** Create the <svg>; natural width > W makes the wrapper a keyboard-focusable scroller. */
    mount(height, desc, naturalW = W) {
      const wide = naturalW > W + 0.5;
      const wrap = html(doc, "div", {
        class: wide ? "chart__scroll chart__scroll--active" : "chart__scroll",
        tabindex: wide ? "0" : null, role: wide ? "group" : null,
        "aria-label": wide ? `Scrollable chart: ${title}` : null,
      }, null, root);
      const width = Math.max(W, naturalW);
      const svg = svgEl(doc, "svg", {
        class: "chart__svg", viewBox: `0 0 ${rnd(width)} ${rnd(height)}`, width: rnd(width), height: rnd(height),
        role: "img", "aria-labelledby": `${prefix}-t ${prefix}-d`, focusable: "false",
      }, wrap);
      svgEl(doc, "title", { id: `${prefix}-t` }, svg, `${title}${info.n !== undefined && info.n !== null ? ` (n = ${isNum(info.n) ? fmtInt(info.n) : info.n} ${info.unit || "records"})` : ""}`);
      svgEl(doc, "desc", { id: `${prefix}-d` }, svg, `${desc || info.summary || ""} Method: ${spec.method}. ${caption}`.trim());
      api.svg = svg;
      return svg;
    },
    /** Data-table fallback. cells: string | number | {text, href}. First column becomes a row header. */
    table({ caption: tcap, head, rows }) {
      const det = html(doc, "details", { class: "chart__data" }, null, root);
      html(doc, "summary", null, "Show data table", det);
      const wrap = html(doc, "div", { class: "chart__tablewrap" }, null, det);
      const tbl = html(doc, "table", { class: "chart__table" }, null, wrap);
      html(doc, "caption", null, tcap, tbl);
      const trh = html(doc, "tr", null, null, html(doc, "thead", null, null, tbl));
      head.forEach((h) => html(doc, "th", { scope: "col" }, h, trh));
      const tb = html(doc, "tbody", null, null, tbl);
      rows.forEach((r) => {
        const tr = html(doc, "tr", null, null, tb);
        r.forEach((cell, i) => {
          const td = html(doc, i === 0 ? "th" : "td", i === 0 ? { scope: "row" } : null, null, tr);
          const c = cell !== null && typeof cell === "object" ? cell : { text: cell };
          const href = safeHref(c.href);
          if (href) html(doc, "a", { href }, c.text, td);
          else td.textContent = c.text === null || c.text === undefined ? "" : String(c.text);
        });
      });
      return tbl;
    },
  };
  return api;
}

/** Shared <defs>: patterns for series (colour + texture) and hatch for low-confidence cells. */
function defs(doc, svg, prefix, { series = 0, hatch = false, arrow = false } = {}) {
  const d = svgEl(doc, "defs", null, svg);
  for (let i = 0; i < series; i += 1) {
    const p = svgEl(doc, "pattern", { id: `${prefix}-p${i}`, width: 8, height: 8, patternUnits: "userSpaceOnUse" }, d);
    svgEl(doc, "rect", { width: 8, height: 8, class: `c-fill-${i % 7}` }, p);
    const t = i % 7;
    if (t === 1) svgEl(doc, "path", { d: "M-2 2L2 -2M0 8L8 0M6 10L10 6", class: "c-pat" }, p);
    else if (t === 2) { svgEl(doc, "circle", { cx: 2, cy: 2, r: 1.1, class: "c-pat-dot" }, p); svgEl(doc, "circle", { cx: 6, cy: 6, r: 1.1, class: "c-pat-dot" }, p); }
    else if (t === 3) svgEl(doc, "path", { d: "M0 2H8M0 6H8", class: "c-pat" }, p);
    else if (t === 4) svgEl(doc, "path", { d: "M2 0V8M6 0V8", class: "c-pat" }, p);
    else if (t === 5) svgEl(doc, "path", { d: "M-2 6L2 10M0 0L8 8M6 -2L10 2", class: "c-pat" }, p);
    else if (t === 6) svgEl(doc, "path", { d: "M0 0L8 8M8 0L0 8", class: "c-pat" }, p);
  }
  if (hatch) {
    const p = svgEl(doc, "pattern", { id: `${prefix}-hatch`, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, d);
    svgEl(doc, "line", { x1: 0, y1: 0, x2: 0, y2: 6, class: "c-hatch-line" }, p);
  }
  if (arrow) {
    const m = svgEl(doc, "marker", { id: `${prefix}-arrow`, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, d);
    svgEl(doc, "path", { d: "M0 0L10 5L0 10z", class: "c-arrowhead" }, m);
  }
  return d;
}

function emptyState(doc, svg, W, msg) {
  svgEl(doc, "rect", { x: 0.5, y: 0.5, width: W - 1, height: 59, class: "c-empty" }, svg);
  drawText(doc, svg, W / 2, 34, msg, { cls: "c-text--muted", anchor: "middle" });
}

/** Height in px that legend() will need (same wrapping rule). */
function legendHeight(items, maxW) {
  let x = 0; let rows = 1;
  for (const it of items) {
    const w = 22 + it.text.length * CHAR_W + 16;
    if (x > 0 && x + w > maxW) { x = 0; rows += 1; }
    x += w;
  }
  return rows * 20 + 6;
}

function legend(doc, svg, items, x0, y0, maxW, prefix) {
  // items: {kind:"fill"|"series"|"seq"|"hatch"|"flag"|"line"|"marker", cls, idx, text, shape}
  let x = x0; let y = y0; const rowH = 20;
  for (const it of items) {
    const w = 22 + it.text.length * CHAR_W + 16;
    if (x > x0 && x + w > x0 + maxW) { x = x0; y += rowH; }
    const sy = y - 11;
    if (it.kind === "series") svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, fill: `url(#${prefix}-p${it.idx})`, class: "c-swatch" }, svg);
    else if (it.kind === "seq") svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, class: `c-seq-${it.idx} c-cell-border` }, svg);
    else if (it.kind === "hatch") { svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, class: "c-seq-0 c-cell-border" }, svg); svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, fill: `url(#${prefix}-hatch)` }, svg); }
    else if (it.kind === "flag") svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, class: "c-seq-0 c-flag" }, svg);
    else if (it.kind === "line") svgEl(doc, "line", { x1: x, y1: y - 5, x2: x + 16, y2: y - 5, class: `c-line c-stroke-${it.idx}${it.dashed ? " c-dashed" : ""}` }, svg);
    else if (it.kind === "diag") svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, class: "c-seq-0 c-diag" }, svg);
    else svgEl(doc, "rect", { x, y: sy, width: 16, height: 12, class: `c-fill-${it.idx}` }, svg);
    if (it.kind === "line" && it.shape) marker(doc, svg, it.shape, x + 8, y - 5, 4, it.idx, false);
    drawText(doc, svg, x + 22, y, it.text, { cls: "c-text--small" });
    x += w;
  }
  return y - y0 + rowH;
}

function marker(doc, parent, shape, cx, cy, r, idx, hollow) {
  const cls = `c-marker c-stroke-${idx % 7} ${hollow ? "c-hollow" : `c-fill-${idx % 7}`}`;
  if (shape === "square") return svgEl(doc, "rect", { x: cx - r, y: cy - r, width: 2 * r, height: 2 * r, class: cls }, parent);
  if (shape === "triangle") return svgEl(doc, "path", { d: `M${rnd(cx)} ${rnd(cy - r - 1)}L${rnd(cx + r + 1)} ${rnd(cy + r)}L${rnd(cx - r - 1)} ${rnd(cy + r)}z`, class: cls }, parent);
  if (shape === "diamond") return svgEl(doc, "path", { d: `M${rnd(cx)} ${rnd(cy - r - 1)}L${rnd(cx + r + 1)} ${rnd(cy)}L${rnd(cx)} ${rnd(cy + r + 1)}L${rnd(cx - r - 1)} ${rnd(cy)}z`, class: cls }, parent);
  return svgEl(doc, "circle", { cx, cy, r, class: cls }, parent);
}
const SHAPES = ["circle", "square", "triangle", "diamond", "circle", "square", "triangle"];

// -------------------------------------------------------------------------------- bar chart
/**
 * Bar chart of records per category. Zero baseline, values printed on bars, order as supplied.
 * spec: {data:[{label,value,n?,suppressed?,href?}], xLabel, yLabel, caption, method, orientation,
 *        title?, n?, valueFormat?: "count"|"percent", unit?, multiLabel?, tableOnly?, snapshot?,
 *        sortNote?, caveat?, exploratory?, minN?}
 * Axis titles are semantic, in both orientations: xLabel names the CATEGORIES (what the bars are),
 * yLabel names the VALUE (e.g. "Records"). Horizontal bars draw the category title at top left and the
 * value title under the axis; vertical bars draw them at the bottom and left.
 */
export function barChart(container, spec) {
  const data = Array.isArray(spec?.data) ? spec.data : null;
  if (!data) throw new TypeError("barChart: spec.data must be an array");
  const kind = spec.valueFormat === "percent" ? "percent" : "count";
  const vertical = spec.orientation === "vertical";
  const unit = spec.unit || "records";
  const live = data.filter((d) => !d.suppressed && isNum(d.value));
  const n = spec.n ?? (kind === "count" ? live.reduce((s, d) => s + d.value, 0) : undefined);
  const caveats = [];
  if (spec.multiLabel) caveats.push("Records can carry several labels, so bars can overlap and need not add up to n.");
  if (spec.sortNote) caveats.push(`Order: ${spec.sortNote}`);
  if (data.some((d) => d.suppressed)) caveats.push(`Suppressed: categories with fewer than ${spec.minN ?? "the minimum number of"} records are not plotted.`);
  const summary = `Bar chart of ${unit} per category. ${live.map((d) => `${d.label}: ${fmtVal(d.value, kind)}`).join("; ")}.`;
  const f = frame(container, spec, "bar", { n, unit, summary, caveats });
  const { doc, W } = f;

  const table = () => f.table({
    caption: `Data for: ${f.title}`,
    head: [spec.xLabel || "Category", spec.yLabel || (kind === "percent" ? "Share" : humanize(unit)), "n", "Records"],
    rows: data.map((d) => [d.label, d.suppressed ? "suppressed" : fmtVal(d.value, kind),
      d.n !== undefined && d.n !== null ? fmtInt(d.n) : "", d.href ? { text: "View records", href: d.href } : ""]),
  });
  if (spec.tableOnly) { f.root.setAttribute("data-table-only", "true"); table(); return f.root; }
  if (!data.length) {
    const svg = f.mount(60, "No data in this snapshot.");
    emptyState(doc, svg, W, "No data in this snapshot.");
    table();
    return f.root;
  }

  const maxV = Math.max(0, ...live.map((d) => d.value));
  const sc = niceScale(kind === "percent" ? Math.max(maxV, 0.0001) : maxV);
  const valueText = (d) => {
    if (d.suppressed) return "suppressed";
    const base = fmtVal(d.value, kind);
    return d.n !== undefined && d.n !== null && (kind === "percent" || d.n !== d.value) ? `${base} (n = ${fmtInt(d.n)})` : base;
  };
  const tickText = (v) => (kind === "percent" ? `${Number((v * 100).toPrecision(6))}%` : fmtInt(v));

  if (!vertical) {
    const longest = Math.max(...data.map((d) => String(d.label).length));
    const labelW = clamp(longest * CHAR_W, 90, W * 0.38);
    const maxChars = Math.max(8, Math.floor(labelW / CHAR_W));
    const x0 = Math.round(labelW + 14);
    const valueRoom = 112;
    const plotW = Math.max(60, W - x0 - valueRoom);
    const top = spec.xLabel ? 26 : 8;
    const rows = data.map((d) => wrapText(d.label, maxChars));
    const rowH = rows.map((l) => Math.max(30, l.length * 14 + 10));
    const plotH = rowH.reduce((a, b) => a + b, 0);
    const H = top + plotH + 22 + (spec.yLabel ? 24 : 6);
    const svg = f.mount(H, summary, x0 + 60 + valueRoom > W ? x0 + 60 + valueRoom : W);
    const X = (v) => x0 + (v / sc.max) * plotW;
    if (spec.xLabel) drawText(doc, svg, 0, 14, spec.xLabel, { cls: "c-text--axistitle" });
    sc.ticks.forEach((t) => {
      svgEl(doc, "line", { x1: X(t), y1: top, x2: X(t), y2: top + plotH, class: t === 0 ? "c-axis" : "c-grid" }, svg);
      drawText(doc, svg, X(t), top + plotH + 14, tickText(t), { cls: "c-text--small c-text--muted", anchor: "middle" });
    });
    let y = top;
    data.forEach((d, i) => {
      const cy = y + rowH[i] / 2;
      drawText(doc, svg, x0 - 8, cy - ((rows[i].length - 1) * 14) / 2 + 4, rows[i], { anchor: "end" });
      if (!d.suppressed && isNum(d.value)) {
        svgEl(doc, "rect", { x: x0, y: cy - 9, width: Math.max(0, X(d.value) - x0), height: 18, class: "c-fill-0 c-bar" }, svg);
      }
      drawText(doc, svg, (d.suppressed || !isNum(d.value) ? x0 : X(d.value)) + 6, cy + 4, valueText(d), { cls: d.suppressed ? "c-text--muted c-text--small" : "c-text--small" });
      y += rowH[i];
    });
    if (spec.yLabel) drawText(doc, svg, x0 + plotW / 2, H - 6, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle" });
  } else {
    const left = 58;
    const plotW = W - left - 10;
    const colW = plotW / data.length;
    const maxChars = Math.max(6, Math.floor(colW / CHAR_W));
    const lab = data.map((d) => wrapText(d.label, maxChars));
    const labH = Math.max(...lab.map((l) => l.length)) * 14 + 8;
    const plotH = 200;
    const top = 22;
    const H = top + plotH + labH + (spec.xLabel ? 26 : 6);
    const svg = f.mount(H, summary, Math.max(W, left + data.length * 44 + 10));
    const Y = (v) => top + plotH - (v / sc.max) * plotH;
    sc.ticks.forEach((t) => {
      svgEl(doc, "line", { x1: left, y1: Y(t), x2: left + plotW, y2: Y(t), class: t === 0 ? "c-axis" : "c-grid" }, svg);
      drawText(doc, svg, left - 6, Y(t) + 4, tickText(t), { cls: "c-text--small c-text--muted", anchor: "end" });
    });
    if (spec.yLabel) drawText(doc, svg, 14, top + plotH / 2, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle", rotate: -90 });
    data.forEach((d, i) => {
      const cx = left + colW * (i + 0.5);
      const bw = Math.min(40, colW * 0.7);
      if (!d.suppressed && isNum(d.value)) svgEl(doc, "rect", { x: cx - bw / 2, y: Y(d.value), width: bw, height: top + plotH - Y(d.value), class: "c-fill-0 c-bar" }, svg);
      drawText(doc, svg, cx, (d.suppressed || !isNum(d.value) ? top + plotH : Y(d.value)) - 5, d.suppressed ? "suppr." : valueText(d).split(" (")[0], { cls: "c-text--small", anchor: "middle" });
      drawText(doc, svg, cx, top + plotH + 16, lab[i], { cls: "c-text--small", anchor: "middle", lh: 13 });
    });
    if (spec.xLabel) drawText(doc, svg, left + plotW / 2, H - 6, spec.xLabel, { cls: "c-text--axistitle", anchor: "middle" });
  }
  table();
  return f.root;
}

// ------------------------------------------------------------------------------ stacked bar
/**
 * Stacked bars (counts, or shares of each category's total when normalize is true).
 * spec: {categories:[string|{label,partial?,suppressed?}], series:[{name,values:[number|null]}],
 *        xLabel (names the categories), yLabel (names the value, e.g. "Records"), caption, method,
 *        orientation?: "horizontal"|"vertical", normalize?, n?, unit?, title?, multiLabel?}
 * Also accepts Interface's shape {groups:[{label, parts:[{key,label,n}]}]}, converted to categories/series.
 * Series are told apart by colour AND texture AND a direct legend. Include "Unclassified" and
 * "Not stated" as ordinary series: they are never dropped.
 */
export function stackedBar(container, specIn) {
  let spec = specIn;
  if (spec && Array.isArray(spec.groups) && !spec.categories) {
    const keys = [...new Map(spec.groups.flatMap((g) => g.parts).map((x) => [x.key, x.label ?? humanize(x.key)])).entries()];
    spec = { ...spec, categories: spec.groups.map((g) => ({ label: g.label, partial: g.partial, suppressed: g.suppressed })),
      series: keys.map(([k, name]) => ({ name, values: spec.groups.map((g) => (g.parts.find((x) => x.key === k) || { n: 0 }).n) })) };
  }
  if (!Array.isArray(spec?.categories) || !Array.isArray(spec?.series)) throw new TypeError("stackedBar: spec.categories and spec.series must be arrays");
  const cats = spec.categories.map((c) => (typeof c === "string" ? { label: c } : c));
  const series = spec.series;
  const unit = spec.unit || "records";
  const totals = cats.map((c, i) => (c.suppressed ? null : series.reduce((s, sr) => s + (isNum(sr.values[i]) ? sr.values[i] : 0), 0)));
  const n = spec.n ?? totals.reduce((s, t) => s + (t || 0), 0);
  const caveats = [];
  if (spec.normalize) caveats.push("Bars show each category's share of its own records (100% = that category's n, printed in brackets); compare shares, not heights.");
  if (cats.some((c) => c.partial)) caveats.push("Categories marked (partial) are incomplete (indexing lag).");
  if (spec.multiLabel) caveats.push("Records can carry several labels, so totals can exceed the number of distinct records.");
  const summary = `Stacked bar chart of ${unit}${spec.normalize ? " as shares" : ""}. Series: ${series.map((s) => s.name).join(", ")}. Categories: ${cats.map((c) => c.label).join(", ")}.`;
  const f = frame(container, spec, "stacked", { n, unit, summary, caveats });
  const { doc, W } = f;
  const table = () => f.table({
    caption: `Data for: ${f.title}`,
    head: [spec.xLabel || "Category", ...series.map((s) => s.name), "Total"],
    rows: cats.map((c, i) => [`${c.label}${c.partial ? " (partial)" : ""}`,
      ...series.map((s) => (c.suppressed ? "suppressed" : (isNum(s.values[i]) ? fmtInt(s.values[i]) : "n/a"))),
      c.suppressed ? "suppressed" : fmtInt(totals[i])]),
  });
  if (!cats.length || !series.length) {
    const svg = f.mount(60, "No data in this snapshot.");
    emptyState(doc, svg, W, "No data in this snapshot.");
    table();
    return f.root;
  }
  const vertical = spec.orientation === "vertical";
  const maxTotal = Math.max(0, ...totals.map((t) => t || 0));
  const sc = spec.normalize ? { max: 1, ticks: [0, 0.25, 0.5, 0.75, 1] } : niceScale(maxTotal);
  const tickText = (v) => (spec.normalize ? `${v * 100}%` : fmtInt(v));
  const labelFor = (c, i) => `${c.label}${c.partial ? " (partial)" : ""}${spec.normalize && !c.suppressed ? ` (n = ${fmtInt(totals[i])})` : ""}`;
  const legendItems = series.map((s, i) => ({ kind: "series", idx: i % 7, text: s.name }));

  const drawSeg = (svg, x, y, w, h, i, val, pct) => {
    svgEl(doc, "rect", { x, y, width: Math.max(0, w), height: Math.max(0, h), fill: `url(#${f.prefix}-p${i % 7})`, class: "c-seg" }, svg);
    const txt = fmtInt(val);
    if (w >= txt.length * 7 + 8 && h >= 16 && val > 0) {
      svgEl(doc, "rect", { x: x + w / 2 - (txt.length * 3.4 + 3), y: y + h / 2 - 8, width: txt.length * 6.8 + 6, height: 16, class: "c-chip" }, svg);
      drawText(doc, svg, x + w / 2, y + h / 2 + 4, txt, { cls: "c-text--small", anchor: "middle" });
    }
    return pct;
  };

  if (!vertical) {
    const longest = Math.max(...cats.map((c, i) => labelFor(c, i).length));
    const labelW = clamp(longest * CHAR_W, 90, W * 0.4);
    const maxChars = Math.max(8, Math.floor(labelW / CHAR_W));
    const x0 = Math.round(labelW + 14);
    const plotW = Math.max(80, W - x0 - 56);
    const rows = cats.map((c, i) => wrapText(labelFor(c, i), maxChars));
    const rowH = rows.map((l) => Math.max(34, l.length * 14 + 12));
    const top = spec.xLabel ? 26 : 8;
    const plotH = rowH.reduce((a, b) => a + b, 0);
    const natH = Math.max(W, x0 + 80 + 56);
    const lgH = legendHeight(legendItems, natH - 10);
    const H = top + plotH + 22 + (spec.yLabel ? 24 : 6) + lgH + 8;
    const svg = f.mount(H, summary, natH);
    defs(doc, svg, f.prefix, { series: series.length });
    const X = (v) => x0 + (v / sc.max) * plotW;
    if (spec.xLabel) drawText(doc, svg, 0, 14, spec.xLabel, { cls: "c-text--axistitle" });
    sc.ticks.forEach((t) => {
      svgEl(doc, "line", { x1: X(t), y1: top, x2: X(t), y2: top + plotH, class: t === 0 ? "c-axis" : "c-grid" }, svg);
      drawText(doc, svg, X(t), top + plotH + 14, tickText(t), { cls: "c-text--small c-text--muted", anchor: "middle" });
    });
    let y = top;
    cats.forEach((c, i) => {
      const cy = y + rowH[i] / 2;
      drawText(doc, svg, x0 - 8, cy - ((rows[i].length - 1) * 14) / 2 + 4, rows[i], { anchor: "end" });
      if (c.suppressed) drawText(doc, svg, x0 + 6, cy + 4, "suppressed (too few records)", { cls: "c-text--small c-text--muted" });
      else {
        let acc = 0;
        series.forEach((s, k) => {
          const v = isNum(s.values[i]) ? s.values[i] : 0;
          const share = totals[i] > 0 ? v / totals[i] : 0;
          const a = spec.normalize ? acc : acc; const b = spec.normalize ? acc + share : acc + v;
          drawSeg(svg, X(a), cy - 11, X(b) - X(a), 22, k, v, share);
          acc = b;
        });
        if (!spec.normalize) drawText(doc, svg, X(acc) + 6, cy + 4, fmtInt(totals[i]), { cls: "c-text--small c-text--bold" });
      }
      y += rowH[i];
    });
    if (spec.yLabel) drawText(doc, svg, x0 + plotW / 2, top + plotH + 38, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle" });
    legend(doc, svg, legendItems, 0, H - lgH + 14, natH - 10, f.prefix);
  } else {
    const left = 58;
    const plotW = W - left - 10;
    const colW = plotW / cats.length;
    const natural = Math.max(W, left + cats.length * 46 + 10);
    const maxChars = Math.max(5, Math.floor(Math.max(colW, 46) / CHAR_W));
    const lab = cats.map((c, i) => wrapText(labelFor(c, i), maxChars));
    const labH = Math.max(...lab.map((l) => l.length)) * 13 + 8;
    const plotH = 220;
    const top = 22;
    const lgH = legendHeight(legendItems, natural - 10);
    const H = top + plotH + labH + (spec.xLabel ? 26 : 6) + lgH + 8;
    const svg = f.mount(H, summary, natural);
    defs(doc, svg, f.prefix, { series: series.length });
    const cw = (natural - left - 10) / cats.length;
    const Y = (v) => top + plotH - (v / sc.max) * plotH;
    sc.ticks.forEach((t) => {
      svgEl(doc, "line", { x1: left, y1: Y(t), x2: natural - 10, y2: Y(t), class: t === 0 ? "c-axis" : "c-grid" }, svg);
      drawText(doc, svg, left - 6, Y(t) + 4, tickText(t), { cls: "c-text--small c-text--muted", anchor: "end" });
    });
    if (spec.yLabel) drawText(doc, svg, 14, top + plotH / 2, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle", rotate: -90 });
    cats.forEach((c, i) => {
      const cx = left + cw * (i + 0.5);
      const bw = Math.min(40, cw * 0.72);
      if (c.suppressed) drawText(doc, svg, cx, top + plotH - 6, "suppr.", { cls: "c-text--small c-text--muted", anchor: "middle" });
      else {
        let acc = 0;
        series.forEach((s, k) => {
          const v = isNum(s.values[i]) ? s.values[i] : 0;
          const a = acc; const b = spec.normalize ? acc + (totals[i] > 0 ? v / totals[i] : 0) : acc + v;
          drawSeg(svg, cx - bw / 2, Y(b), bw, Y(a) - Y(b), k, v, null);
          acc = b;
        });
        if (!spec.normalize) drawText(doc, svg, cx, Y(acc) - 5, fmtInt(totals[i]), { cls: "c-text--small c-text--bold", anchor: "middle" });
      }
      drawText(doc, svg, cx, top + plotH + 16, lab[i], { cls: "c-text--small", anchor: "middle", lh: 13 });
    });
    if (spec.xLabel) drawText(doc, svg, left + (natural - left - 10) / 2, H - lgH - 6, spec.xLabel, { cls: "c-text--axistitle", anchor: "middle" });
    legend(doc, svg, legendItems, 0, H - lgH + 14, natural - 10, f.prefix);
  }
  table();
  return f.root;
}

// -------------------------------------------------------------------------------- line chart
/**
 * Line chart, intended for SHARES of each year's records (y from 0).
 * spec: {series:[{name, points:[{x, y, n?, partial?, suppressed?}]}], xLabel, yLabel, caption, method,
 *        yFormat?: "percent"|"count", title?, n?, unit?, minN?, partialLabel?}
 * Partial points are drawn hollow with a dashed segment, inside a shaded band labelled "partial year".
 * Suppressed points (y null, too few records) are not drawn: the line breaks, and they are listed.
 */
export function lineChart(container, spec) {
  if (!Array.isArray(spec?.series)) throw new TypeError("lineChart: spec.series must be an array");
  const kind = spec.yFormat === "count" ? "count" : "percent"; // "share" and "percent" are the same: y is 0-1
  const unit = spec.unit || "records";
  const series = spec.series;
  const xs = [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b);
  const isSupp = (p) => p.suppressed || !isNum(p.y);
  const partialXs = new Set(series.flatMap((s) => s.points.filter((p) => p.partial).map((p) => p.x)));
  const suppressedXs = [...new Set(series.flatMap((s) => s.points.filter(isSupp).map((p) => p.x)))].sort((a, b) => a - b);
  const n = spec.n ?? undefined;
  const caveats = [];
  if (partialXs.size) caveats.push(`${[...partialXs].join(", ")} ${partialXs.size > 1 ? "are" : "is"} incomplete (partial year, indexing lag): drawn dashed with hollow markers. Not a forecast.`);
  if (suppressedXs.length) caveats.push(`Not plotted (fewer than ${spec.minN ?? 20} records in the year, so shares are unstable): ${suppressedXs.join(", ")}.`);
  const summary = `Line chart of ${kind === "percent" ? "share of each year's records" : unit} over time for ${series.length} series: ${series.map((s) => s.name).join(", ")}. Years ${xs[0] ?? "n/a"} to ${xs[xs.length - 1] ?? "n/a"}.`;
  const f = frame(container, spec, "line", { n, unit, summary, caveats, exploratory: spec.exploratory ?? true });
  const { doc, W } = f;
  const cellText = (p) => (!p ? "no point" : isSupp(p) ? "suppressed" : `${fmtVal(p.y, kind)}${p.n !== undefined && p.n !== null ? ` (n = ${fmtInt(p.n)})` : ""}${p.partial ? " (partial year)" : ""}`);
  const table = () => f.table({
    caption: `Data for: ${f.title}`,
    head: [spec.xLabel || "x", ...series.map((s) => s.name)],
    rows: xs.map((x) => [`${x}${partialXs.has(x) ? " (partial)" : ""}`, ...series.map((s) => cellText(s.points.find((p) => p.x === x)))]),
  });
  if (!xs.length) {
    const svg = f.mount(60, "No data in this snapshot.");
    emptyState(doc, svg, W, "No data in this snapshot.");
    table();
    return f.root;
  }
  const left = 58; const right = partialXs.size ? 34 : 16; const top = 30;
  const natural = Math.max(W, left + right + xs.length * 28);
  const plotW = natural - left - right;
  const plotH = 220;
  const lgItems = series.map((sr, i) => ({ kind: "line", idx: i % 7, shape: SHAPES[i % 7], text: sr.name }));
  if (partialXs.size) lgItems.push({ kind: "line", idx: 6, dashed: true, text: "dashed + hollow = partial year" });
  const lgH = legendHeight(lgItems, natural - 10);
  const H = top + plotH + 24 + (spec.xLabel ? 26 : 6) + lgH + 8;
  const svg = f.mount(H, summary, natural);
  const yMax = Math.max(0, ...series.flatMap((s) => s.points.filter((p) => !isSupp(p)).map((p) => p.y)));
  const sc = niceScale(yMax > 0 ? yMax : (kind === "percent" ? 0.1 : 1));
  const x0 = xs[0]; const x1 = xs[xs.length - 1];
  const span = x1 - x0 || 1;
  const pad = xs.length > 1 ? 12 : plotW / 2;
  const X = (x) => left + pad + ((x - x0) / span) * (plotW - 2 * pad);
  const Y = (v) => top + plotH - (v / sc.max) * plotH;
  const tickText = (v) => (kind === "percent" ? `${Number((v * 100).toPrecision(6))}%` : fmtInt(v));

  // partial band(s)
  [...partialXs].sort((a, b) => a - b).forEach((px) => {
    const step = xs.length > 1 ? plotW / (xs.length) : 40;
    svgEl(doc, "rect", { x: X(px) - step / 2, y: top, width: step, height: plotH, class: "c-band" }, svg);
    drawText(doc, svg, X(px) + step / 2, top - 8, spec.partialLabel || "partial year", { cls: "c-text--small c-text--muted", anchor: "end" });
  });
  sc.ticks.forEach((t) => {
    svgEl(doc, "line", { x1: left, y1: Y(t), x2: left + plotW, y2: Y(t), class: t === 0 ? "c-axis" : "c-grid" }, svg);
    drawText(doc, svg, left - 6, Y(t) + 4, tickText(t), { cls: "c-text--small c-text--muted", anchor: "end" });
  });
  const every = Math.max(1, Math.ceil(xs.length / Math.max(2, Math.floor((plotW - 2 * pad) / 40))));
  xs.forEach((x, i) => {
    if (i % every === 0 || i === xs.length - 1) drawText(doc, svg, X(x), top + plotH + 16, String(x), { cls: "c-text--small", anchor: "middle" });
    svgEl(doc, "line", { x1: X(x), y1: top + plotH, x2: X(x), y2: top + plotH + 4, class: "c-axis" }, svg);
  });
  if (spec.yLabel) drawText(doc, svg, 14, top + plotH / 2, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle", rotate: -90 });
  if (spec.xLabel) drawText(doc, svg, left + plotW / 2, top + plotH + 40, spec.xLabel, { cls: "c-text--axistitle", anchor: "middle" });

  series.forEach((s, si) => {
    const pts = [...s.points].sort((a, b) => a.x - b.x);
    // path pieces: consecutive non-suppressed points; a segment into a partial point is dashed
    let run = [];
    const flush = () => {
      for (let i = 1; i < run.length; i += 1) {
        svgEl(doc, "line", { x1: X(run[i - 1].x), y1: Y(run[i - 1].y), x2: X(run[i].x), y2: Y(run[i].y), class: `c-line c-stroke-${si % 7}${run[i].partial ? " c-dashed" : ""}` }, svg);
      }
      run = [];
    };
    pts.forEach((p) => { if (isSupp(p)) flush(); else run.push(p); });
    flush();
    pts.filter((p) => !isSupp(p)).forEach((p) => marker(doc, svg, SHAPES[si % 7], X(p.x), Y(p.y), 4, si, !!p.partial));
  });
  legend(doc, svg, lgItems, 0, H - lgH + 14, natural - 10, f.prefix);
  table();
  return f.root;
}

// ----------------------------------------------------------------------------------- heatmap
/**
 * Heatmap of record counts (numbers printed in every cell; sequential single-hue palette).
 * spec: {rows:[string|{id,label}], cols:[string|{id,label}], cells:[{row,col,value,flag?,lowConfidence?,
 *        expected?, lowConfShare?, href?, note?}], caption, method, legend?, title?, n?, rowLabel?, colLabel?,
 *        gap?: boolean}
 * flag: "potential gap" marker = dashed outline + the words "potential gap" (never red, never colour alone).
 * lowConfidence: diagonal hatch pattern; such cells are never flagged by the build.
 * Zero is drawn white with a printed "0": no records is the cell readers care about.
 */
export function heatmap(container, specIn) {
  let spec = specIn;
  if (!Array.isArray(spec?.rows) || !Array.isArray(spec?.cols) || !Array.isArray(spec?.cells)) throw new TypeError("heatmap: spec.rows, spec.cols and spec.cells must be arrays");
  const norm = (a) => a.map((x) => (typeof x === "string" ? { id: x, label: humanize(x) } : { id: x.id, label: x.label ?? humanize(x.id) }));
  const rows = norm(spec.rows); const cols = norm(spec.cols);
  // accept {n, low} as aliases of {value, lowConfidence}
  const cellsIn = spec.cells.map((c) => ({ ...c, value: c.value ?? c.n, lowConfidence: c.lowConfidence ?? c.low, lowConfShare: c.lowConfShare ?? c.low_conf_share, flag: c.flag ?? c.flagged }));
  spec = { ...spec, cells: cellsIn };
  const cellMap = new Map(spec.cells.map((c) => [`${c.row}\u0000${c.col}`, c]));
  const isGap = spec.gap ?? (spec.cells.some((c) => c.flag) || /potential gap/i.test(`${spec.title || ""} ${spec.caption || ""}`));
  const unit = spec.unit || "records";
  const vals = spec.cells.filter((c) => isNum(c.value)).map((c) => c.value);
  const maxV = Math.max(0, ...vals);
  const n = spec.n;
  const caveats = ["A record with several labels is counted in every matching cell, so cells do not add up to the number of records."];
  if (isGap) caveats.push("Potential gaps in this corpus, requiring human verification. Low counts can reflect search terms, English-only inclusion, missing abstracts or classifier misses. An empty cell is not proof that nothing has been studied.");
  const step = Math.max(1, Math.ceil(maxV / 5));
  const bin = (v) => (v <= 0 ? 0 : Math.min(5, 1 + Math.floor((v - 1) / step)));
  const summary = `Heatmap with ${rows.length} rows (${spec.rowLabel || "rows"}) and ${cols.length} columns (${spec.colLabel || "columns"}); cell values are numbers of ${unit}. ${spec.cells.filter((c) => c.flag).length} cells carry the potential gap marker; ${spec.cells.filter((c) => c.lowConfidence).length} are hatched as low-confidence.`;
  const f = frame(container, { exploratory: isGap, ...spec }, "heatmap", { n, unit, summary, caveats });
  const { doc, W } = f;
  const extraCols = {
    expected: spec.cells.some((c) => isNum(c.expected)),
    low: spec.cells.some((c) => isNum(c.lowConfShare)),
    href: spec.cells.some((c) => c.href),
  };
  f.table({
    caption: `Data for: ${f.title}`,
    head: [`${spec.rowLabel || "Row"} / ${spec.colLabel || "Column"}`, humanize(unit), ...(extraCols.expected ? ["Expected from row and column totals"] : []),
      ...(extraCols.low ? ["Low-confidence share"] : []), "Marker", ...(extraCols.href ? ["Records"] : [])],
    rows: spec.cells.map((c) => {
      const r = rows.find((x) => x.id === c.row); const k = cols.find((x) => x.id === c.col);
      return [`${r ? r.label : c.row} / ${k ? k.label : c.col}`, isNum(c.value) ? fmtInt(c.value) : "n/a",
        ...(extraCols.expected ? [isNum(c.expected) ? fmtNum(c.expected, 1) : ""] : []),
        ...(extraCols.low ? [isNum(c.lowConfShare) ? fmtPct(c.lowConfShare) : ""] : []),
        [c.flag ? "potential gap (needs human verification)" : "", c.lowConfidence ? "hatched: mostly low-confidence labels" : ""].filter(Boolean).join("; ") || "none",
        ...(extraCols.href ? [c.href ? { text: "View records", href: c.href } : ""] : [])];
    }),
  });
  // The table was appended before the svg; move the svg wrapper ahead of it below.
  const tableNode = f.root.querySelector("details.chart__data");
  f.root.removeChild(tableNode);

  if (!rows.length || !cols.length) {
    const svg = f.mount(60, "No data in this snapshot.");
    emptyState(doc, svg, W, "No data in this snapshot.");
    f.root.appendChild(tableNode);
    return f.root;
  }
  const labelW = clamp(Math.max(...rows.map((r) => r.label.length)) * CHAR_W, 90, 190);
  const gutter = Math.round(labelW + 12);
  const cellW = Math.max(64, Math.min(120, Math.floor((W - gutter - 4) / cols.length)));
  const cellH = spec.cells.some((c) => c.flag) && cellW < 84 ? 56 : 46;
  const colChars = Math.max(7, Math.floor(cellW / 6.2));
  const colLines = cols.map((c) => wrapText(c.label, colChars));
  const headH = Math.max(...colLines.map((l) => l.length)) * 13 + 14 + (spec.colLabel ? 16 : 0);
  const natural = gutter + cols.length * cellW + 4;
  const plotTop = headH;
  const lgItems = [];
  for (let b = 1; b <= 5; b += 1) {
    const lo = 1 + (b - 1) * step; const hi = b === 5 ? Math.max(maxV, lo) : lo + step - 1;
    if (lo <= maxV || b === 1) lgItems.push({ kind: "seq", idx: b, text: lo === hi ? `${lo}` : (b === 5 && hi >= maxV ? `${lo}+` : `${lo}-${hi}`) });
  }
  lgItems.unshift({ kind: "seq", idx: 0, text: "0 (none)" });
  if (spec.cells.some((c) => c.lowConfidence)) lgItems.push({ kind: "hatch", text: spec.legend?.hatch || "hatched: mostly low-confidence labels, count unreliable" });
  if (spec.cells.some((c) => c.flag)) lgItems.push({ kind: "flag", text: spec.legend?.flag || "dashed outline + 'potential gap': needs human verification" });
  const lgH = legendHeight(lgItems, Math.max(W, natural) - 10);
  const H = plotTop + rows.length * cellH + lgH + 28;
  const svg = f.mount(H, summary, natural);
  f.root.appendChild(tableNode);
  defs(doc, svg, f.prefix, { hatch: true });
  if (spec.colLabel) drawText(doc, svg, gutter + (cols.length * cellW) / 2, 12, spec.colLabel, { cls: "c-text--axistitle", anchor: "middle" });
  if (spec.rowLabel) drawText(doc, svg, 0, plotTop - 6, spec.rowLabel, { cls: "c-text--axistitle" });
  cols.forEach((c, j) => drawText(doc, svg, gutter + j * cellW + cellW / 2, plotTop - 8 - (colLines[j].length - 1) * 13, colLines[j], { cls: "c-text--small", anchor: "middle", lh: 13 }));
  rows.forEach((r, i) => {
    const y = plotTop + i * cellH;
    const lines = wrapText(r.label, Math.floor(labelW / CHAR_W));
    drawText(doc, svg, gutter - 8, y + cellH / 2 - ((lines.length - 1) * 13) / 2 + 4, lines, { anchor: "end", lh: 13 });
    cols.forEach((c, j) => {
      const cell = cellMap.get(`${r.id}\u0000${c.id}`);
      const x = gutter + j * cellW;
      const v = cell && isNum(cell.value) ? cell.value : null;
      const b = v === null ? 0 : bin(v);
      svgEl(doc, "rect", { x: x + 1, y: y + 1, width: cellW - 2, height: cellH - 2, class: `c-seq-${b} c-cell-border` }, svg);
      if (cell && cell.lowConfidence) svgEl(doc, "rect", { x: x + 1, y: y + 1, width: cellW - 2, height: cellH - 2, fill: `url(#${f.prefix}-hatch)` }, svg);
      if (cell && cell.flag) svgEl(doc, "rect", { x: x + 3, y: y + 3, width: cellW - 6, height: cellH - 6, class: "c-flag" }, svg);
      const dark = textOn(PALETTE.sequential[b]) === "dark";
      const hatched = cell && cell.lowConfidence;
      if (hatched) svgEl(doc, "rect", { x: x + cellW / 2 - 20, y: y + 11, width: 40, height: 24, class: "c-chip" }, svg);
      drawText(doc, svg, x + cellW / 2, y + (cell && cell.flag ? (cellW >= 84 ? 22 : 20) : cellH / 2 + 5), v === null ? "n/a" : fmtInt(v), { cls: `c-text--cell ${hatched || dark ? "" : "c-text--inv"}`, anchor: "middle" });
      if (cell && cell.flag) {
        drawText(doc, svg, x + cellW / 2, y + (cellW >= 84 ? 38 : 33), cellW >= 84 ? "potential gap" : ["potential", "gap"], { cls: `c-text--small c-text--bold ${dark ? "" : "c-text--inv"}`, anchor: "middle", lh: 12 });
      }
    });
  });
  legend(doc, svg, lgItems, 0, plotTop + rows.length * cellH + 24, natural - 10, f.prefix);
  return f.root;
}

// ------------------------------------------------------------------------------ flow diagram
const FLOW_STATEMENT = "This diagram follows the layout of the PRISMA 2020 flow diagram so that readers can see how records were selected. EDUINTEL is not a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out.";
const SOURCE_NAMES = { openalex: "OpenAlex", eric: "ERIC" };

/**
 * PRISMA-style flow of RECORDS (not studies), read from site/data/flow.json.
 * flowData: the envelope (with .data) or its data object. opts: {method?, caption?, title?, snapshot?}.
 * The mandatory statement is always shown next to the diagram, verbatim from the data when it
 * contains the full text, otherwise the full statement from docs/methodology.md.
 */
export function flowDiagram(container, flowData, opts = {}) {
  const d = flowData && flowData.data ? flowData.data : flowData;
  if (!d || !d.identification || !d.screening || !d.included) throw new TypeError("flowDiagram: flow.json data with identification, screening and included is required");
  const snapshot = opts.snapshot || flowData?.provenance?.snapshot_date;
  const labels = d.labels || {};
  const lab = (k) => labels[k] || humanize(k);
  const statement = typeof d.honesty_statement === "string" && /not a PRISMA-compliant systematic review/.test(d.honesty_statement) && /pre-registered/.test(d.honesty_statement) ? d.honesty_statement : FLOW_STATEMENT;
  const ident = d.identification; const scr = d.screening; const inc = d.included;
  const sum = (o) => Object.values(o || {}).reduce((a, b) => a + b, 0);
  // Keys ending in "_total" are derived subtotals (e.g. duplicates_total = duplicates_doi + duplicates_title); never add them again.
  const parts = (o) => Object.fromEntries(Object.entries(o || {}).filter(([k]) => !k.endsWith("_total")));
  const removed = Object.entries(parts(ident.removed_before_screening));
  const excluded = Object.entries(scr.excluded || {});
  const okIdent = ident.records_identified - sum(parts(ident.removed_before_screening)) === scr.records_screened;
  const okScr = scr.records_screened - sum(scr.excluded) === inc.records_in_map;
  const okSrc = ident.sources.reduce((a, s) => a + s.records_retrieved, 0) === ident.records_identified;
  const reconciles = okIdent && okScr && okSrc;
  const caveats = [reconciles ? `Arithmetic re-checked in your browser: identified minus removed equals screened; screened minus excluded equals included (${d.checks ? d.checks.length : 0} build checks recorded).`
    : "Warning: the displayed counts do not reconcile. Treat this diagram as unreliable and report the issue."];
  const summary = `PRISMA-style flow of records: ${fmtInt(ident.records_identified)} identified, ${fmtInt(sum(parts(ident.removed_before_screening)))} removed before screening, ${fmtInt(scr.records_screened)} screened, ${fmtInt(sum(scr.excluded))} excluded, ${fmtInt(inc.records_in_map)} included in the research map.`;
  const f = frame(container, {
    method: opts.method || "rule-based classifier", snapshot, title: opts.title || "How records were selected for the EDUINTEL research map",
    caption: opts.caption || "Counts are records (title and abstract), not studies. Layout adapted from the PRISMA 2020 flow diagram; selection was automated and rule-based.",
    id: opts.id, width: opts.width, exploratory: false,
  }, "flow", { n: inc.records_in_map, unit: "records included in the research map", summary, caveats });
  const { doc, W } = f;
  f.note(statement);

  // table rows (documented: one row per displayed count)
  const trows = [];
  ident.sources.forEach((s) => trows.push(["Identification", `Identified from ${SOURCE_NAMES[s.source] || s.source} (query ${s.query_ids.join(", ")}; retrieved ${String(s.retrieved_at).slice(0, 10)}${isNum(s.reported_total) ? `; API-reported total ${fmtInt(s.reported_total)}` : ""})`, fmtInt(s.records_retrieved)]));
  trows.push(["Identification", "Records identified", fmtInt(ident.records_identified)]);
  removed.forEach(([k, v]) => trows.push(["Identification", `Removed before screening: ${lab(k)}`, fmtInt(v)]));
  trows.push(["Screening", `Records screened (${scr.method})`, fmtInt(scr.records_screened)]);
  excluded.forEach(([k, v]) => trows.push(["Screening", `Excluded: ${lab(k)}`, fmtInt(v)]));
  trows.push(["Included", "Included in the research map", fmtInt(inc.records_in_map)]);
  trows.push(["Included", "Classified to at least one category", fmtInt(inc.classified_to_at_least_one_category)]);
  trows.push(["Included", "Study design classified with medium or high confidence", fmtInt(inc.design_confidence_medium_or_high)]);

  // layout
  const Wn = Math.max(W, 560);
  const gap = 24; const pad = 4;
  const colL = Math.round(Wn * 0.5); const colR = Wn - colL - gap - pad * 2;
  const boxLines = (lines, w) => lines.flatMap((l) => wrapText(l.t, Math.max(10, Math.floor((w - 16) / 6.4))).map((t, i) => ({ t, b: l.b && i === 0 || l.b })));
  const measure = (lines, w) => { const ls = boxLines(lines, w); return { ls, h: ls.length * 15 + 14 }; };
  const els = []; // {type, x, y, w, h, ls, cls}
  let y = 0;
  const bands = [];
  const band = (text) => { bands.push({ text, y }); y += 24; };
  const addBox = (x, w, m, cls, yy) => els.push({ x, y: yy, w, h: m.h, ls: m.ls, cls });
  const arrow = (d, head = true) => els.push({ path: d, head });

  band("Identification");
  const nS = ident.sources.length;
  const sw = (Wn - pad * 2 - gap * (nS - 1)) / nS;
  const sMeasures = ident.sources.map((s) => measure([
    { t: `Records identified from ${SOURCE_NAMES[s.source] || s.source}`, b: true }, { t: `n = ${fmtInt(s.records_retrieved)}` },
    { t: `Query: ${s.query_ids.join(", ")}` }, { t: `Retrieved ${String(s.retrieved_at).slice(0, 10)}` },
    { t: isNum(s.reported_total) ? `API-reported total at retrieval: ${fmtInt(s.reported_total)} (drifts)` : "API-reported total: not recorded" },
  ], sw));
  const sH = Math.max(...sMeasures.map((m) => m.h));
  ident.sources.forEach((s, i) => addBox(pad + i * (sw + gap), sw, { ls: sMeasures[i].ls, h: sH }, "c-flowbox", y));
  const srcBottom = y + sH;
  y += sH + 26;
  const totM = measure([{ t: "Records identified", b: true }, { t: `n = ${fmtInt(ident.records_identified)}` }], colL);
  const xt = pad + colL - 14; // vertical arrows run at the right of the main column, clear of the band labels
  const busY = srcBottom + 13;
  ident.sources.forEach((_, i) => arrow(`M${rnd(pad + i * (sw + gap) + sw / 2)} ${rnd(srcBottom)}V${rnd(busY)}H${rnd(xt)}`, false));
  arrow(`M${rnd(xt)} ${rnd(busY)}V${rnd(y - 1)}`);
  const idY = y;
  addBox(pad, colL, totM, "c-flowbox", idY);
  let rowH1 = totM.h;
  if (removed.length) {
    const rm = measure([{ t: "Removed before screening", b: true }, ...removed.map(([k, v]) => ({ t: `${lab(k)}: n = ${fmtInt(v)}` }))], colR);
    addBox(pad + colL + gap, colR, rm, "c-flowbox c-flowbox--side", idY);
    arrow(`M${rnd(pad + colL)} ${rnd(idY + totM.h / 2)}H${rnd(pad + colL + gap - 1)}`);
    rowH1 = Math.max(rowH1, rm.h);
  }
  y = idY + rowH1 + 26;
  band("Screening (automated, rule-based)");
  const scrLines = [{ t: "Records screened", b: true }, { t: `n = ${fmtInt(scr.records_screened)}` }, { t: `Method: ${scr.method}` }];
  if (isNum(scr.relevance_threshold_tau)) scrLines.push({ t: `Relevance threshold: ${scr.relevance_threshold_tau}` });
  if (scr.borderline_flagged) scrLines.push({ t: `Borderline records flagged: ${fmtInt(scr.borderline_flagged)}` });
  const scM = measure(scrLines, colL);
  arrow(`M${rnd(xt)} ${rnd(idY + totM.h)}V${rnd(y - 1)}`);
  const scY = y;
  addBox(pad, colL, scM, "c-flowbox", scY);
  let rowH2 = scM.h;
  if (excluded.length) {
    const ex = measure([{ t: "Excluded (first failing criterion only)", b: true }, ...excluded.map(([k, v]) => ({ t: `${lab(k)}: n = ${fmtInt(v)}` }))], colR);
    addBox(pad + colL + gap, colR, ex, "c-flowbox c-flowbox--side", scY);
    arrow(`M${rnd(pad + colL)} ${rnd(scY + scM.h / 2)}H${rnd(pad + colL + gap - 1)}`);
    rowH2 = Math.max(rowH2, ex.h);
  }
  y = scY + rowH2 + 26;
  band("Included in the research map");
  const inM = measure([{ t: "Included in the research map", b: true }, { t: `n = ${fmtInt(inc.records_in_map)}` },
    { t: `Classified to at least one category: ${fmtInt(inc.classified_to_at_least_one_category)}` },
    { t: `Study design classified with medium or high confidence: ${fmtInt(inc.design_confidence_medium_or_high)}` }], colL);
  arrow(`M${rnd(xt)} ${rnd(scY + scM.h)}V${rnd(y - 1)}`);
  addBox(pad, colL, inM, "c-flowbox c-flowbox--final", y);
  const H = y + inM.h + 10;

  const svg = f.mount(H, summary, Wn);
  defs(doc, svg, f.prefix, { arrow: true });
  bands.forEach((b) => drawText(doc, svg, pad, b.y + 14, b.text.toUpperCase(), { cls: "c-text--band" }));
  els.forEach((e) => {
    if (e.path) {
      svgEl(doc, "path", { d: e.path, class: "c-flowarrow", "marker-end": e.head ? `url(#${f.prefix}-arrow)` : null }, svg);
      return;
    }
    svgEl(doc, "rect", { x: e.x, y: e.y, width: e.w, height: e.h, rx: 3, class: e.cls }, svg);
    e.ls.forEach((l, i) => drawText(doc, svg, e.x + 8, e.y + 17 + i * 15, l.t, { cls: l.b ? "c-text--bold" : "" }));
  });
  f.table({ caption: "Counts shown in the flow diagram (records)", head: ["Stage", "Item", "Records"], rows: trows });
  return f.root;
}

// ---------------------------------------------------------------------------------- ego network
/**
 * Fixed radial (ring) layout; deterministic; NOT force-directed. Distance and angle carry no meaning:
 * neighbours sit on one ring in order of weight (descending, then label). Edges have equal width.
 * spec: {center:{id,label,n_records?}|string, neighbours:[{id,label,weight,n_records?,kind?,href?}],
 *        caption?, method?, title?, n?, minSupport?}
 * weight = number of records mentioning both entities (co-occurrence in abstracts).
 */
export function networkEgo(container, specIn) {
  let spec = specIn;
  // Interface's shape: {center:{id,display|label,n_records?}, nodes:[{id,label,display,n_records}], edges:[{source,target,weight?,n_records}]}
  if (spec && !Array.isArray(spec.neighbours) && Array.isArray(spec.edges) && spec.center) {
    const cid = typeof spec.center === "string" ? spec.center : spec.center.id;
    const byId = new Map((spec.nodes || []).map((x) => [x.id, x]));
    const neighbours = spec.edges.filter((e) => e.source === cid || e.target === cid).map((e) => {
      const id = e.source === cid ? e.target : e.source; const nd = byId.get(id) || {};
      return { id, label: nd.display || nd.label_display || humanize(id), weight: e.weight ?? e.n_records, n_records: nd.n_records, kind: nd.label, href: e.href };
    });
    const cn = byId.get(cid) || (typeof spec.center === "object" ? spec.center : {});
    spec = { ...spec, neighbours, center: { id: cid, label: cn.display || humanize(cid), n_records: cn.n_records } };
  }
  if (!spec || !Array.isArray(spec.neighbours)) throw new TypeError("networkEgo: spec.neighbours must be an array");
  const center = typeof spec.center === "string" ? { id: spec.center, label: humanize(spec.center) } : { ...(spec.center || { id: "?" }), label: spec.center?.label || spec.center?.display || humanize(spec.center?.id || "?") };
  const nb = [...spec.neighbours].sort((a, b) => (b.weight - a.weight) || String(a.label).localeCompare(String(b.label)) || String(a.id).localeCompare(String(b.id)));
  const fixed = "Co-occurrence in abstracts, not causation: entities are connected when they are mentioned together in the same abstract, not because one affects the other.";
  const method = spec.method || "spaCy";
  const caveats = [`Layout is fixed: neighbours are placed on a ring in order of the number of records mentioning both (largest first). Distance, angle and line length carry no meaning.${spec.minSupport ? ` Only pairs with at least ${spec.minSupport} records are shown.` : ""}`];
  const summary = `Ego network for ${center.label}: ${nb.length} neighbours, ${nb.map((x) => `${x.label} (${fmtInt(x.weight)} records together)`).join("; ")}.`;
  const f = frame(container, { ...spec, method, caption: spec.caption ? `${spec.caption} ${fixed}` : fixed, title: spec.title || `Entities mentioned together with ${center.label}`, exploratory: spec.exploratory ?? true },
    "network", { n: spec.n ?? center.n_records, unit: "records mention the centre entity", summary, caveats });
  const { doc, W } = f;
  const table = () => f.table({
    caption: `Data for: ${f.title}`,
    head: ["Neighbour", "Entity type", "Records mentioning both", "Records mentioning the neighbour", "Records"],
    rows: nb.map((x) => [x.label, x.kind || "", fmtInt(x.weight), isNum(x.n_records) ? fmtInt(x.n_records) : "", x.href ? { text: "View records", href: x.href } : ""]),
  });
  if (!nb.length) {
    const svg = f.mount(60, "No neighbours reach the minimum support.");
    emptyState(doc, svg, W, "No neighbours reach the minimum support in this snapshot.");
    table();
    return f.root;
  }
  const Wn = Math.max(W, 700);
  const R = nb.length > 10 ? 175 : 140;
  const labelRoom = (Wn - 2 * R) / 2;
  const cx = Wn / 2; const cy = R + 44;
  const H = 2 * R + 88;
  const svg = f.mount(H, summary, Wn);
  nb.forEach((x, i) => {
    const th = -Math.PI / 2 + ((i + 0.5) * 2 * Math.PI) / nb.length;
    const px = cx + R * Math.cos(th); const py = cy + R * Math.sin(th);
    svgEl(doc, "line", { x1: cx, y1: cy, x2: px, y2: py, class: "c-edge" }, svg);
    x._p = { px, py, th };
  });
  nb.forEach((x, i) => {
    const { px, py, th } = x._p;
    marker(doc, svg, "circle", px, py, 7, 0, false);
    const right = Math.cos(th) >= 0;
    const lx = px + (right ? 12 : -12);
    const maxC = Math.max(10, Math.floor((labelRoom - 20) / CHAR_W));
    const lines = [...wrapText(x.label, maxC), `${fmtInt(x.weight)} records together`, ...(x.kind ? [String(x.kind).replace(/_/g, " ").toLowerCase()] : [])];
    drawText(doc, svg, lx, py - ((lines.length - 1) * 13) / 2 + 4, lines, { anchor: right ? "start" : "end", cls: "c-text--small", lh: 13 });
    delete x._p;
    return i;
  });
  svgEl(doc, "circle", { cx, cy, r: 38, class: "c-centre" }, svg);
  const cl = wrapText(center.label, 11).slice(0, 3);
  drawText(doc, svg, cx, cy + 4 - ((cl.length - 1) * 12) / 2, cl, { cls: "c-text--inv c-text--small c-text--bold", anchor: "middle", lh: 12 });
  table();
  return f.root;
}

// ----------------------------------------------------------------------------- distribution
/**
 * Histogram (equal-width bins, zero baseline) for a numeric distribution, e.g. sentence-level VADER
 * compound scores or lexical diversity per abstract.
 * spec: {bins:[{lo,hi,n}], stats?:{n,min,q1,median,q3,max,mean}, xLabel, yLabel, caption, method,
 *        caveat?, markers?:[{x,label}], title?, exploratory?, unit?}
 * Bars are one neutral colour: tone is never coloured good/bad. Medians are summaries, not verdicts.
 */
export function distribution(container, spec) {
  if (!Array.isArray(spec?.bins)) throw new TypeError("distribution: spec.bins must be an array");
  const bins = spec.bins;
  const stats = spec.stats || {};
  const unit = spec.unit || "items";
  const total = bins.reduce((s, b) => s + b.n, 0);
  const n = spec.n ?? stats.n ?? total;
  const caveats = [];
  if (isNum(stats.median)) caveats.push(`Summary: median ${fmtNum(stats.median)}, quartiles ${fmtNum(stats.q1)} to ${fmtNum(stats.q3)}, mean ${fmtNum(stats.mean)}, range ${fmtNum(stats.min)} to ${fmtNum(stats.max)}.`);
  const summary = `Histogram of ${bins.length} equal-width bins over ${unit}${isNum(stats.median) ? `; median ${fmtNum(stats.median)}` : ""}.`;
  const f = frame(container, spec, "distribution", { n, unit, summary, caveats, exploratory: spec.exploratory ?? true });
  const { doc, W } = f;
  const table = () => f.table({
    caption: `Data for: ${f.title}`,
    head: [spec.xLabel || "Bin", `Number of ${unit}`, "Share of n"],
    rows: bins.map((b, i) => [`${fmtNum(b.lo)} to ${fmtNum(b.hi)}${i === bins.length - 1 ? " (inclusive)" : ""}`, fmtInt(b.n), total > 0 ? fmtPct(b.n / total) : "n/a"]),
  });
  if (!bins.length || total === 0) {
    const svg = f.mount(60, "No data in this snapshot.");
    emptyState(doc, svg, W, "No data in this snapshot.");
    table();
    return f.root;
  }
  const hasMarks = isNum(stats.median) || (spec.markers || []).length > 0;
  const left = 58; const right = 16; const top = hasMarks ? 56 : 26; const plotH = 190;
  const natural = Math.max(W, left + right + bins.length * 16);
  const plotW = natural - left - right;
  const H = top + plotH + 28 + (spec.xLabel ? 26 : 6);
  const svg = f.mount(H, summary, natural);
  const lo = bins[0].lo; const hi = bins[bins.length - 1].hi;
  const X = (v) => left + ((v - lo) / (hi - lo || 1)) * plotW;
  const sc = niceScale(Math.max(...bins.map((b) => b.n)));
  const Y = (v) => top + plotH - (v / sc.max) * plotH;
  sc.ticks.forEach((t) => {
    svgEl(doc, "line", { x1: left, y1: Y(t), x2: left + plotW, y2: Y(t), class: t === 0 ? "c-axis" : "c-grid" }, svg);
    drawText(doc, svg, left - 6, Y(t) + 4, fmtInt(t), { cls: "c-text--small c-text--muted", anchor: "end" });
  });
  bins.forEach((b) => svgEl(doc, "rect", { x: X(b.lo) + 0.5, y: Y(b.n), width: Math.max(0, X(b.hi) - X(b.lo) - 1), height: top + plotH - Y(b.n), class: "c-fill-0 c-bar" }, svg));
  const edges = [...bins.map((b) => b.lo), hi];
  const every = Math.max(1, Math.ceil(edges.length / Math.max(2, Math.floor(plotW / 48))));
  edges.forEach((e, i) => { if (i % every === 0 || i === edges.length - 1) drawText(doc, svg, X(e), top + plotH + 16, fmtNum(e), { cls: "c-text--small", anchor: "middle" }); });
  const marks = [...(spec.markers || [])];
  if (isNum(stats.median)) marks.push({ x: stats.median, label: `median ${fmtNum(stats.median)}`, solid: true });
  marks.forEach((m, i) => {
    svgEl(doc, "line", { x1: X(m.x), y1: top - 4 - (i % 3) * 13 - 10, x2: X(m.x), y2: top + plotH, class: `c-ref${m.solid ? " c-ref--solid" : ""}` }, svg);
    drawText(doc, svg, X(m.x) + 4, top - 6 - (i % 3) * 13, m.label, { cls: "c-text--small c-text--bold" });
  });
  if (spec.yLabel) drawText(doc, svg, 14, top + plotH / 2, spec.yLabel, { cls: "c-text--axistitle", anchor: "middle", rotate: -90 });
  if (spec.xLabel) drawText(doc, svg, left + plotW / 2, H - 6, spec.xLabel, { cls: "c-text--axistitle", anchor: "middle" });
  table();
  return f.root;
}

// ------------------------------------------------------------------------- confusion matrix
/**
 * Confusion matrix: rows = reference (gold) label, columns = predicted label, counts printed.
 * matrix[i][j] = items whose reference label is labels[i] and predicted label is labels[j].
 * spec: {labels, matrix, caption, method, provenance?, title?, n?}
 * Diagonal cells (reference and prediction agree) have a heavy outline; colour is count-based.
 * Include `provenance` ("AI-assisted reference labels, not human gold") whenever it applies.
 */
export function confusionMatrix(container, spec) {
  if (!Array.isArray(spec?.labels) || !Array.isArray(spec?.matrix)) throw new TypeError("confusionMatrix: spec.labels and spec.matrix must be arrays");
  const L = spec.labels; const M = spec.matrix;
  const total = M.reduce((s, r) => s + r.reduce((a, b) => a + b, 0), 0);
  const maxV = Math.max(0, ...M.flat());
  const caveats = [];
  if (spec.provenance) caveats.push(spec.provenance);
  caveats.push("Counts of items in the held-out benchmark. Rows are reference labels, columns are the system's predictions; a heavy outline marks agreement. Accuracy on this benchmark does not transfer automatically to other abstracts.");
  const summary = `Confusion matrix with ${L.length} labels over ${fmtInt(total)} items. Rows are reference labels, columns are predicted labels.`;
  const f = frame(container, { exploratory: false, ...spec }, "confusion", { n: spec.n ?? total, unit: "benchmark items", summary, caveats });
  const { doc, W } = f;
  const table = () => f.table({
    caption: `Data for: ${f.title} (rows: reference label; columns: predicted label)`,
    head: ["Reference label", ...L.map((l) => `Predicted: ${l}`), "Row total"],
    rows: L.map((l, i) => [l, ...M[i].map((v) => fmtInt(v)), fmtInt(M[i].reduce((a, b) => a + b, 0))]),
  });
  if (!L.length || total === 0) {
    const svg = f.mount(60, "Not yet evaluated.");
    emptyState(doc, svg, W, "Not yet evaluated, or no items in the benchmark for this component.");
    table();
    return f.root;
  }
  const step = Math.max(1, Math.ceil(maxV / 5));
  const bin = (v) => (v <= 0 ? 0 : Math.min(5, 1 + Math.floor((v - 1) / step)));
  const labelW = clamp(Math.max(...L.map((l) => l.length)) * CHAR_W, 70, 170);
  const gutter = Math.round(labelW + 14);
  const cell = clamp(Math.floor((W - gutter - 4) / L.length), 52, 76);
  const colLines = L.map((l) => wrapText(l, Math.floor(cell / 6.2)));
  const headH = Math.max(...colLines.map((l) => l.length)) * 13 + 36;
  const natural = gutter + L.length * cell + 4;
  const lgItems = [{ kind: "seq", idx: 0, text: "0" }, { kind: "seq", idx: 3, text: "darker = more items" }, { kind: "diag", text: "heavy outline = reference and prediction agree" }];
  const lgH = legendHeight(lgItems, Math.max(W, natural) - 10);
  const H = headH + L.length * cell + lgH + 24;
  const svg = f.mount(H, summary, natural);
  drawText(doc, svg, gutter + (L.length * cell) / 2, 12, "Predicted label", { cls: "c-text--axistitle", anchor: "middle" });
  drawText(doc, svg, 0, headH - 6, "Reference label", { cls: "c-text--axistitle" });
  L.forEach((l, j) => drawText(doc, svg, gutter + j * cell + cell / 2, headH - 10 - (colLines[j].length - 1) * 13, colLines[j], { cls: "c-text--small", anchor: "middle", lh: 13 }));
  L.forEach((l, i) => {
    const y = headH + i * cell;
    const lines = wrapText(l, Math.floor(labelW / 6.2));
    drawText(doc, svg, gutter - 8, y + cell / 2 - ((lines.length - 1) * 13) / 2 + 4, lines, { anchor: "end", cls: "c-text--small", lh: 13 });
    L.forEach((_, j) => {
      const v = M[i][j] ?? 0; const b = bin(v); const x = gutter + j * cell;
      svgEl(doc, "rect", { x: x + 1, y: y + 1, width: cell - 2, height: cell - 2, class: `c-seq-${b} c-cell-border` }, svg);
      if (i === j) svgEl(doc, "rect", { x: x + 3, y: y + 3, width: cell - 6, height: cell - 6, class: "c-diag" }, svg);
      drawText(doc, svg, x + cell / 2, y + cell / 2 + 5, fmtInt(v), { cls: `c-text--cell ${textOn(PALETTE.sequential[b]) === "dark" ? "" : "c-text--inv"}`, anchor: "middle" });
    });
  });
  legend(doc, svg, lgItems, 0, headH + L.length * cell + 24, Math.max(W, natural) - 10, f.prefix);
  table();
  return f.root;
}

// --------------------------------------------------------------------------------- utilities
/** Re-render a chart when its container width changes (debounced, no animation). */
export function autoResize(container, render, delay = 150) {
  if (typeof ResizeObserver === "undefined") return () => {};
  let last = container.clientWidth; let timer = null;
  const ro = new ResizeObserver(() => {
    if (container.clientWidth === last) return;
    last = container.clientWidth;
    clearTimeout(timer);
    timer = setTimeout(render, delay);
  });
  ro.observe(container);
  return () => { clearTimeout(timer); ro.disconnect(); };
}

// ---------------------------------------------------------- adapters: site/data JSON -> specs
// Convenience converters. They accept the ADR-0001 envelope or its `data` payload and never
// invent numbers: every value comes from the JSON. `labels` maps ids to display names
// (from taxonomy.json); missing ids fall back to a humanised id.
const unwrap = (env) => (env && env.data ? env.data : env);
const snapOf = (env) => env?.provenance?.snapshot_date;
const nameOf = (labels, k) => (labels && labels[k]) || humanize(k);

/** aggregates.json facet (by_category, by_design, by_population, by_direction, by_source, ...) -> barChart spec. */
export function barSpecFromAggregates(env, facet, o = {}) {
  const a = unwrap(env);
  const rows = a[facet] || [];
  return {
    data: rows.map((r) => ({ label: nameOf(o.labels, r.key), value: r.n, n: r.n, href: o.href ? o.href(r.key) : undefined })),
    xLabel: o.xLabel || humanize(facet.replace(/^by_/, "")), yLabel: o.yLabel || "Records in this corpus",
    title: o.title, caption: o.caption || a.caption, method: o.method || "rule-based classifier", orientation: "horizontal",
    n: o.n ?? a.n_records, snapshot: snapOf(env), multiLabel: o.multiLabel ?? facet !== "by_year", sortNote: o.sortNote,
  };
}

/** trends.json series for one dimension -> lineChart spec of SHARES (suppressed years not plotted). */
export function lineSpecFromTrends(env, o = {}) {
  const t = unwrap(env);
  const pick = (t.series || []).filter((s) => (!o.dimension || s.dimension === o.dimension) && (!o.keys || o.keys.includes(s.key)));
  return {
    series: pick.map((s) => ({ name: nameOf(o.labels, s.key), points: s.points.map((p) => ({ x: p.year, y: p.suppressed ? null : p.share, n: p.n, partial: !!p.partial_year, suppressed: !!p.suppressed })) })),
    xLabel: "Publication year", yLabel: "Share of that year's records (%)", yFormat: "percent",
    title: o.title, caption: o.caption || t.caption, method: o.method || "rule-based classifier", minN: t.min_n_year, snapshot: snapOf(env),
    n: (t.year_totals || []).reduce((s, y) => s + y.n, 0), exploratory: true,
  };
}

/** gap_matrix.json -> heatmap spec for one grid ("population" or "design_group"). */
export function heatmapSpecFromGapMatrix(env, o = {}) {
  const g = unwrap(env);
  const grid = o.grid === "design_group" ? "design_group" : "population";
  const cols = grid === "population" ? g.populations : g.design_groups;
  const cells = g.cells.map((c) => ({
    row: c.category, col: c[grid], value: c.n, expected: c.expected, lowConfShare: c.low_conf_share,
    flag: c.signal === "low_count_vs_expected" || c.signal === "zero_count_vs_expected" || undefined,
    lowConfidence: c.signal === "unreliable_cell" || (isNum(c.low_conf_share) && c.low_conf_share >= (o.hatchAt ?? 0.5)) || undefined,
    href: o.href ? o.href(c) : undefined,
  }));
  return {
    rows: g.rows.map((id) => ({ id, label: nameOf(o.labels, id) })), cols: cols.map((id) => ({ id, label: nameOf(o.colLabels, id) })),
    cells, gap: true, rowLabel: "Category", colLabel: grid === "population" ? "Population" : "Study design group",
    title: o.title || "Potential gaps in this corpus (requiring human verification)",
    caption: o.caption || `${g.label}. ${g.flag_rule}`, method: o.method || "rule-based classifier", snapshot: snapOf(env), n: o.n,
  };
}

/** evidence_profile.json facet for ONE category -> barChart spec. Counts only; no percentages, no net direction. */
export function barSpecFromEvidenceProfile(env, categoryId, facet, o = {}) {
  const e = unwrap(env);
  const p = (e.profiles || []).find((x) => x.category === categoryId);
  if (!p) throw new Error(`evidence profile for ${categoryId} not found`);
  const tooFew = p.n_records < (o.minN ?? 5);
  return {
    data: (p[facet] || []).map((r) => ({ label: nameOf(o.labels, r.key), value: r.n })),
    xLabel: humanize(facet.replace(/^by_/, "")), yLabel: "Records in this corpus", orientation: "horizontal",
    title: o.title || `Evidence profile: ${nameOf(o.categoryLabels, categoryId)}, by ${facet.replace(/^by_/, "").replace(/_/g, " ")}`,
    caption: o.caption || e.caption, caveat: tooFew ? `Too few records in this corpus to chart this category (n = ${p.n_records}). The numbers are listed in the data table.` : o.caveat,
    method: o.method || "rule-based classifier + spaCy + NLTK", n: p.n_records, snapshot: snapOf(env), sortNote: "fixed facet order, not sorted by count", tableOnly: tooFew,
  };
}

/** nltk_stats.json distribution (e.g. "vader.compound", "lexical_diversity.mattr") -> distribution spec. */
export function distributionSpecFromNltkStats(env, path, o = {}) {
  const s = unwrap(env);
  const dist = path.split(".").reduce((x, k) => (x ? x[k] : undefined), s);
  if (!dist) throw new Error(`nltk_stats: ${path} not found`);
  const tone = path.startsWith("vader");
  return {
    bins: dist.histogram, stats: dist,
    xLabel: o.xLabel || (tone ? "VADER compound score of a sentence (-1 to +1)" : humanize(path.split(".").pop())),
    yLabel: o.yLabel || (tone ? "Number of sentences" : "Number of abstracts"), unit: tone ? "sentences" : "abstracts",
    title: o.title || (tone ? "Evaluative tone of sentences" : `Lexical diversity: ${path.split(".").pop().toUpperCase()}`),
    caption: o.caption || (tone ? "Distribution of sentence-level VADER compound scores across abstracts in this corpus. Dotted lines mark the conventional neutral-tone thresholds (plus and minus 0.05); the solid line is the median." : "Distribution of lexical diversity across abstracts in this corpus."),
    caveat: tone ? s.vader.caveat : o.caveat, method: "NLTK", snapshot: snapOf(env), exploratory: true,
    markers: tone && Array.isArray(s.vader.thresholds) ? s.vader.thresholds.map((x) => ({ x, label: `${x > 0 ? "+" : ""}${x}` })) : undefined,
  };
}

/** evaluation.json component -> confusionMatrix spec (null confusion renders a "not yet evaluated" state). */
export function confusionSpecFromEvaluation(env, componentId, o = {}) {
  const e = unwrap(env);
  const c = (e.components || []).find((x) => x.component === componentId);
  if (!c) throw new Error(`evaluation component ${componentId} not found`);
  return {
    labels: c.confusion ? c.confusion.labels.map((l) => l.replace(/_/g, " ")) : [], matrix: c.confusion ? c.confusion.matrix : [],
    title: o.title || `Confusion matrix: ${humanize(componentId)}`,
    caption: o.caption || `Reference labels versus predictions of the ${c.system} on the held-out benchmark${c.status === "not_yet_evaluated" ? " (not yet evaluated)" : ""}.`,
    method: "benchmark scoring", provenance: c.label_provenance ? c.label_provenance.text : undefined, snapshot: snapOf(env),
  };
}

/** graph.json -> networkEgo spec for one centre entity (uses data.ego_networks, edges and nodes). */
export function egoSpecFromGraph(env, centerId, o = {}) {
  const g = unwrap(env);
  const node = new Map(g.nodes.map((x) => [x.id, x]));
  const c = node.get(centerId);
  if (!c) throw new Error(`graph: node ${centerId} not found`);
  const neighbours = g.edges.filter((e) => e.source === centerId || e.target === centerId).map((e) => {
    const id = e.source === centerId ? e.target : e.source; const nd = node.get(id) || { display: humanize(id), label: "", n_records: undefined };
    return { id, label: nd.display || humanize(id), weight: e.weight, n_records: nd.n_records, kind: nd.label, href: o.href ? o.href(centerId, id) : undefined };
  });
  return { center: { id: c.id, label: c.display || humanize(c.id), n_records: c.n_records }, neighbours, caption: g.caption, method: "spaCy", minSupport: g.min_support, snapshot: snapOf(env), n: c.n_records };
}

/** aggregates.json matrix (category_by_design, category_by_population, category_by_year) -> stackedBar spec. */
export function stackedSpecFromAggregates(env, matrix, o = {}) {
  const a = unwrap(env);
  const cells = a[matrix] || [];
  const rowIds = [...new Set(cells.map((c) => c.row))];
  const colIds = [...new Set(cells.map((c) => c.col))];
  const get = (r, c) => (cells.find((x) => x.row === r && x.col === c) || { n: 0 }).n;
  return {
    categories: rowIds.map((r) => ({ label: nameOf(o.labels, r) })),
    series: colIds.map((c) => ({ name: nameOf(o.colLabels, c), values: rowIds.map((r) => get(r, c)) })),
    xLabel: o.xLabel || "Category", yLabel: o.yLabel || "Records in this corpus", orientation: "horizontal",
    title: o.title, caption: o.caption || a.caption, method: o.method || "rule-based classifier", n: o.n ?? a.n_records,
    snapshot: snapOf(env), multiLabel: true,
  };
}

/** topics.json -> barChart spec (records whose dominant theme this is); always labelled exploratory. */
export function barSpecFromTopics(env, o = {}) {
  const t = unwrap(env);
  return {
    data: (t.topics || []).map((x) => ({ label: `Theme ${x.topic_id + 1}: ${x.top_terms.slice(0, 4).map((w) => w.term).join(", ")}`, value: x.n_records_dominant, n: x.n_records_dominant })),
    xLabel: "Theme (top terms)", yLabel: "Records whose strongest theme this is", orientation: "horizontal",
    title: o.title || `Exploratory themes (NMF, k = ${t.k})`, caption: o.caption || t.caption,
    caveat: t.stability === null || t.stability === undefined ? "Theme stability across random seeds has not been reported." : undefined,
    method: "scikit-learn NMF", n: t.n_docs, snapshot: snapOf(env), exploratory: true,
  };
}

/** spacy_stats.json entity_counts_by_label -> barChart spec (records mentioning an entity of each label). */
export function barSpecFromSpacyStats(env, o = {}) {
  const s = unwrap(env);
  return {
    data: (s.entity_counts_by_label || []).map((x) => ({ label: nameOf(o.labels, x.label), value: x.n_records, n: x.n_records })),
    xLabel: "Entity label", yLabel: "Records with at least one mention", orientation: "horizontal",
    title: o.title || "Records mentioning each entity type", caption: o.caption || s.caption,
    method: "spaCy", n: o.n, snapshot: snapOf(env), multiLabel: true,
  };
}
