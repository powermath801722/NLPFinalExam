// The only module that talks to site/js/charts.js (owned by Visual). Each call tries the real chart function and
// falls back to an accessible data table if charts.js is missing, lacks the function or throws.
// Interface assumed (task brief): fn(el, opts) returns an SVGElement or DocumentFragment (appended here if the
// function did not append it itself) and includes its own data-table fallback.
import { h, fmt, num, setVar, table } from "./dom.js";

let modPromise = null;
let snapshot = null;
/** Set once at boot so every chart caption can state the data snapshot date. */
export function setSnapshot(date) { snapshot = date; }
function charts() {
  modPromise ??= import("./charts.js").catch(() => null);
  return modPromise;
}
export const chartsAvailable = () => charts().then(Boolean);

const stops = new WeakMap();
async function draw(name, el, opts, fallback, extra) {
  stops.get(el)?.();            // a redraw replaces the previous width observer
  stops.delete(el);
  el.replaceChildren();
  const m = await charts();
  if (m && typeof m[name] === "function") {
    try {
      const withSnap = opts && typeof opts === "object" && !Array.isArray(opts) && name !== "flowDiagram" ? { snapshot, ...opts } : opts;
      const out = name === "flowDiagram" ? m[name](el, opts, { snapshot, ...(extra ?? {}) }) : m[name](el, withSnap);
      if (out instanceof Node && !el.contains(out)) el.append(out);
      if (el.childNodes.length) {
        // Re-render on container width change (rotation, window resize), as the charts layout depends on the measured width.
        if (typeof m.autoResize === "function") {
          const stop = m.autoResize(el, () => { if (el.isConnected) draw(name, el, opts, fallback, extra); else stops.get(el)?.(); });
          stops.set(el, stop);
        }
        return el;
      }
    } catch (e) {
      console.warn(`charts.${name} failed, using the data table instead:`, e);
      el.replaceChildren();
    }
  }
  el.append(fallback(opts));
  return el;
}

const figure = (opts, ...body) =>
  h("figure", { class: "chart chart--table" },
    h("figcaption", {}, opts.caption ?? "", opts.method ? h("span", { class: "chart__method" }, ` Method: ${opts.method}.`) : null),
    ...body);

/** barChart(el, {data:[{label,value,n?,href?}], xLabel, yLabel, caption, method}) */
export function bar(el, opts) {
  return draw("barChart", el, opts, (o) => {
    const max = Math.max(1, ...o.data.map((d) => d.value));
    const t = table({
      caption: `${o.caption ?? "Counts"} (data table)`,
      columns: [
        { key: "label", label: o.xLabel ?? "Category", th: true, render: (d) => (d.href ? h("a", { href: d.href }, d.label) : d.label) },
        { key: "value", label: o.yLabel ?? "Records", numeric: true, render: (d) => fmt(d.value) },
        { key: "bar", label: "Relative size", render: (d) => {
          const fill = h("span", { class: "bar__fill" });
          setVar(fill, "--w", `${Math.round((d.value / max) * 100)}%`);
          return h("span", { class: "bar", "aria-hidden": "true" }, fill);
        } },
      ],
      rows: o.data,
    });
    return figure(o, t);
  });
}

/** lineChart(el, {series:[{name, points:[{x,y,partial?}]}], xLabel, yLabel, caption, method, yFormat:"share"}) */
export function line(el, opts) {
  return draw("lineChart", el, opts, (o) => {
    const xs = [...new Set(o.series.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b);
    const fy = (v) => (v == null ? "n/a" : o.yFormat === "share" ? `${(v * 100).toFixed(1)}%` : fmt(v));
    const t = table({
      caption: `${o.caption ?? "Series"} (data table)`,
      columns: [{ key: "x", label: o.xLabel ?? "Year", th: true }, ...o.series.map((s, i) => ({ key: i, label: s.name, numeric: true,
        render: (r) => { const p = s.points.find((q) => q.x === r.x); return p ? `${fy(p.y)}${p.partial ? " (partial year)" : ""}` : "n/a"; } }))],
      rows: xs.map((x) => ({ x })),
    });
    return figure(o, t);
  });
}

/** heatmap(el, {rows:[{id,label}], cols:[{id,label}], cells:[{row,col,n,low?}], lowThreshold, caption, method}) */
export function heat(el, opts) {
  return draw("heatmap", el, opts, (o) => {
    const at = new Map(o.cells.map((c) => [`${c.row}|${c.col}`, c]));
    const t = table({
      caption: `${o.caption ?? "Counts"} (data table)`,
      columns: [{ key: "label", label: o.rowLabel ?? "Row", th: true }, ...o.cols.map((c) => ({ key: c.id, label: c.label, numeric: true,
        render: (r) => { const c2 = at.get(`${r.id}|${c.id}`); return c2 ? `${fmt(c2.n)}${c2.low ? " (mostly low-confidence labels)" : ""}` : "0"; } }))],
      rows: o.rows,
    });
    return figure(o, t);
  });
}

/** stackedBar(el, {groups:[{label, parts:[{key,label,n}]}], caption, method}) */
export function stacked(el, opts) {
  return draw("stackedBar", el, opts, (o) => {
    const keys = [...new Map(o.groups.flatMap((g) => g.parts).map((p) => [p.key, p.label])).entries()];
    const t = table({
      caption: `${o.caption ?? "Counts"} (data table)`,
      columns: [{ key: "label", label: "Group", th: true }, ...keys.map(([k, label]) => ({ key: k, label, numeric: true,
        render: (g) => fmt(g.parts.find((p) => p.key === k)?.n ?? 0) }))],
      rows: o.groups,
    });
    return figure(o, t);
  });
}

/** flowDiagram(el, flowData) — flowData is flow.json `data`. Fallback: nested list with the counts. */
export function flow(el, flowData, extra = {}) {
  return draw("flowDiagram", el, flowData, (d) => {
    const lab = d.labels ?? {};
    const rm = Object.entries(d.identification.removed_before_screening ?? {});
    const ex = Object.entries(d.screening.excluded ?? {});
    return h("figure", { class: "chart chart--table" },
      h("figcaption", {}, "Record flow, adapted from the PRISMA 2020 layout (", d.layout_basis ? d.layout_basis : "", ")."),
      h("ol", { class: "flow" },
        h("li", {}, h("strong", {}, "Identification: "), `${fmt(d.identification.records_identified)} records identified`,
          h("ul", {}, d.identification.sources.map((s) => h("li", {}, `${s.source}: ${fmt(s.records_retrieved)} retrieved`)),
            rm.map(([k, n]) => h("li", {}, `${lab[k] ?? k}: ${fmt(n)}`)))),
        h("li", {}, h("strong", {}, "Screening (automated, rule-based): "), `${fmt(d.screening.records_screened)} records screened`,
          h("ul", {}, ex.map(([k, n]) => h("li", {}, `${lab[k] ?? k}: ${fmt(n)} excluded`)))),
        h("li", {}, h("strong", {}, "Included in the research map: "), `${fmt(d.included.records_in_map)} records`,
          h("ul", {}, h("li", {}, `${fmt(d.included.classified_to_at_least_one_category)} classified to at least one category`),
            h("li", {}, `${fmt(d.included.design_confidence_medium_or_high)} with a study design at medium or high confidence`)))));
  }, extra);
}

/** distribution(el, {bins:[{lo,hi,n}], stats, xLabel, yLabel, caption, method, caveat, exploratory}) */
export function dist(el, opts) {
  return draw("distribution", el, opts, (o) => figure(o, table({ caption: `${o.caption ?? "Distribution"} (data table)`,
    columns: [{ key: "r", label: o.xLabel ?? "Bin", th: true, render: (b) => `${num(b.lo, 2)} to ${num(b.hi, 2)}` }, { key: "n", label: o.yLabel ?? "Count", numeric: true, render: (b) => fmt(b.n) }], rows: o.bins })));
}

/** confusionMatrix(el, {labels, matrix, caption, method, provenance}) */
export function confusion(el, opts) {
  return draw("confusionMatrix", el, opts, (o) => figure(o, table({ caption: `${o.caption ?? "Confusion matrix"} (rows: reference labels; columns: predictions)`,
    columns: [{ key: "l", label: "Reference label", th: true }, ...o.labels.map((l, i) => ({ key: i, label: l, numeric: true, render: (r) => fmt(r.v[i]) }))],
    rows: o.labels.map((l, i) => ({ l, v: o.matrix[i] })) })));
}

/** networkEgo(el, {center, nodes:[{id,label,display,n_records}], edges:[{source,target,n_records}], caption, method}) */
export function ego(el, opts) {
  return draw("networkEgo", el, opts, (o) => {
    const rows = o.edges.map((e) => ({ other: e.source === o.center.id ? e.target : e.source, n: e.n_records }))
      .map((r) => ({ ...r, node: o.nodes.find((n) => n.id === r.other) }))
      .sort((a, b) => (a.node?.display ?? a.other).localeCompare(b.node?.display ?? b.other));
    const t = table({
      caption: `Entities co-occurring with ${o.center.display} (data table)`,
      columns: [{ key: "d", label: "Entity", th: true, render: (r) => r.node?.display ?? r.other },
                { key: "l", label: "Type", render: (r) => r.node?.label ?? "" },
                { key: "n", label: "Records in which both appear", numeric: true, render: (r) => fmt(r.n) }],
      rows,
    });
    return figure(o, t);
  });
}
export { num };
