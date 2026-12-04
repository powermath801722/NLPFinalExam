// Small DOM helpers (no framework). All third-party text goes through textContent / text nodes.

/** Create an element. attrs: class, text, on<Event> handlers, boolean attrs, everything else setAttribute. */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, String(v));
  }
  append(el, children);
  return el;
}

export function append(el, children) {
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export const fmt = (n) => (typeof n === "number" ? n.toLocaleString("en-US") : String(n ?? ""));
export const pct = (share, digits = 0) => (share == null ? "not available" : `${(share * 100).toFixed(digits)}%`);
export const num = (x, d = 2) => (x == null ? "not available" : Number(x).toFixed(d));
export const humanize = (id) => String(id ?? "").replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
export const plural = (n, one, many = `${one}s`) => `${fmt(n)} ${n === 1 ? one : many}`;

let sid = 0;
export const uid = (p = "id") => `${p}-${++sid}`;

/** Polite live-region announcement (#live is in index.html). */
export function announce(msg) {
  const live = document.getElementById("live");
  if (!live) return;
  live.textContent = "";
  setTimeout(() => { live.textContent = msg; }, 30);
}

/** A named panel: heading + visible "method" label (CLAUDE.md section 6) + optional caption. */
export function panel({ title, level = 2, method, exploratory = false, caption, id, className = "" }, ...body) {
  const hid = uid("h");
  const head = h(`h${level}`, { id: hid, class: "panel__title" }, title);
  const badges = h("p", { class: "panel__meta" },
    method ? h("span", { class: "badge badge--method" }, `Method: ${method}`) : null,
    exploratory ? h("span", { class: "badge badge--exploratory" }, "Exploratory") : null);
  return h("section", { class: `panel ${className}`.trim(), "aria-labelledby": hid, id },
    head, badges, caption ? h("p", { class: "caption" }, caption) : null, ...body);
}

const tableNames = new Map();
/** Call before building a new view: scrollable-table region names must be unique within one page. */
export const resetTableNames = () => tableNames.clear();

/** Accessible data table. columns: [{key,label,render?(row),numeric?,th?}] */
export function table({ caption, columns, rows, className = "", scrollLabel }) {
  const capId = uid("cap");
  const t = h("table", { class: `data ${className}`.trim() },
    h("caption", { id: capId }, caption),
    h("thead", {}, h("tr", {}, columns.map((c) => h("th", { scope: "col", class: c.numeric ? "num" : "" }, c.label)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, columns.map((c) => {
      const v = c.render ? c.render(r) : r[c.key];
      return h(c.th ? "th" : "td", { class: c.numeric ? "num" : "", scope: c.th ? "row" : null }, v);
    })))));
  const k = (tableNames.get(caption) ?? 0) + 1; tableNames.set(caption, k);
  // The first table with a caption is named by it; later ones with the same caption get a numbered name so landmark names stay unique.
  return h("div", { class: "table-wrap", role: "region", tabindex: "0", ...(k === 1 ? { "aria-labelledby": capId } : { "aria-label": `${caption} (table ${k})` }) }, t);
}

export function link(href, text, attrs = {}) { return h("a", { href, ...attrs }, text); }
export function external(href, text) {
  return h("a", { href, rel: "noopener noreferrer", target: "_blank", class: "ext" }, text, h("span", { class: "sr-only" }, " (opens in a new tab)"));
}

/** Safe https? URL or null (never render javascript: etc.). */
export function safeUrl(u) { try { const x = new URL(u); return /^https?:$/.test(x.protocol) ? x.href : null; } catch { return null; } }

export function note(text, kind = "info") {
  return h("p", { class: `note note--${kind}`, role: kind === "error" ? "alert" : null }, text);
}

export function loading(msg = "Loading data…") { return h("p", { class: "loading", role: "status" }, msg); }

/** Visible, text-based badge. kind: confidence level / design etc. Filled vs outline conveys level, text always present. */
export function badge(text, variant = "outline") { return h("span", { class: `badge badge--${variant}` }, text); }
export function confBadge(conf) {
  if (!conf) return null;
  return badge(`${conf} confidence`, conf === "high" ? "filled" : conf === "medium" ? "outline" : "dashed");
}

/** Set a CSS custom property via CSSOM (allowed under style-src 'self'). */
export function setVar(el, name, value) { el.style.setProperty(name, value); return el; }
