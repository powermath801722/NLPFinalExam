// 14. Entity & Relationship Knowledge Graph (ADR-0005): co-occurrence table + ego networks.
// "co-occurrence in abstracts, not causation".
import { h, fmt, panel, note, table, uid, num } from "../dom.js";
import { loadMany, loadIndex, methodLabel } from "../data.js";
import { entName, entLabelName, COOCCURRENCE_CAPTION } from "../labels.js";
import { recordHref } from "../router.js";
import * as chart from "../chartbridge.js";

export async function render(route, ctx) {
  const d = await loadMany("graph");
  const index = await loadIndex();
  const g = d.graph;
  const nodeBy = new Map(g.nodes.map((n) => [n.id, n]));
  const nm = (id) => nodeBy.get(id)?.display ?? entName(id);
  const m = methodLabel(d.env.graph);

  // ---- co-occurrence table with expandable supporting records
  const rows = [...g.edges].sort((a, b) => b.n_records - a.n_records || nm(a.source).localeCompare(nm(b.source)) || nm(a.target).localeCompare(nm(b.target)));
  const detail = h("div", { class: "subpanel", tabindex: "-1", "aria-live": "polite" });
  const showEdge = (e) => {
    const recs = e.records.map((id) => index.byId.get(id));
    detail.replaceChildren(h("h3", {}, `${nm(e.source)} and ${nm(e.target)}: ${fmt(e.n_records)} records mention both`),
      h("ul", { class: "plain" }, recs.map((r, i) => h("li", {}, r ? h("a", { href: recordHref(r.record_id) }, r.title) : e.records[i]))),
      h("p", { class: "caption" }, "Mentioned together in the same abstract. This does not mean that one affects the other."));
    detail.focus();
  };
  const tbl = table({ caption: `Entity pairs mentioned together in at least ${g.min_support} abstracts (n = ${fmt(g.n_docs)} abstracts)`,
    columns: [{ key: "a", label: "Entity A", th: true, render: (e) => `${nm(e.source)} (${entLabelName(nodeBy.get(e.source)?.label ?? "")})` },
      { key: "b", label: "Entity B", render: (e) => `${nm(e.target)} (${entLabelName(nodeBy.get(e.target)?.label ?? "")})` },
      { key: "n", label: "Records mentioning both", numeric: true, render: (e) => fmt(e.n_records) },
      { key: "npmi", label: "NPMI (association strength)", numeric: true, render: (e) => (e.npmi == null ? "n/a" : num(e.npmi)) },
      { key: "r", label: "Records", render: (e) => h("button", { type: "button", class: "btn btn--link", onClick: () => showEdge(e) }, "Show records", h("span", { class: "sr-only" }, ` for ${nm(e.source)} and ${nm(e.target)}`)) }],
    rows });

  // ---- ego networks
  const egoSlot = h("div", { class: "chart-slot" }), selId = uid("ego");
  const sel = h("select", { id: selId }, g.ego_networks.map((e) => h("option", { value: e.center }, nm(e.center))));
  const drawEgo = () => {
    const e = g.ego_networks.find((x) => x.center === sel.value);
    if (!e) return;
    const edges = g.edges.filter((x) => e.edges.some(([a, b]) => (a === x.source && b === x.target) || (a === x.target && b === x.source)));
    chart.ego(egoSlot, { title: `Entities co-occurring with ${nm(e.center)}`, center: nodeBy.get(e.center) ?? { id: e.center, display: nm(e.center) }, nodes: e.node_ids.map((id) => nodeBy.get(id) ?? { id, display: nm(id) }), edges,
      caption: `Entities that co-occur with ${nm(e.center)} in at least ${g.min_support} abstracts: ${COOCCURRENCE_CAPTION}. Distances and positions carry no meaning.`, method: m });
  };
  sel.addEventListener("change", drawEgo);
  if (g.ego_networks.length) drawEgo();

  return h("div", { class: "view" },
    h("h1", {}, "Entity & Relationship Knowledge Graph"),
    h("p", { class: "lede" }, `Which entities (AI systems, educational technologies, methods, outcomes, populations) are mentioned together in abstracts. ${g.caption[0].toUpperCase()}${g.caption.slice(1)}.`),
    note(`${g.caption[0].toUpperCase()}${g.caption.slice(1)}. A co-occurrence or a grammatical relation does not show that one thing affects another. Only pairs found in at least ${g.min_support} records are shown.`),
    panel({ title: "Co-occurrence table", method: m, caption: `${COOCCURRENCE_CAPTION}. Entities found by spaCy (EntityRuler + NER); pairs counted over abstracts at build time.` }, tbl, detail),
    panel({ title: "Ego networks", method: m, caption: `Each network shows one entity (among the most frequent) and the entities mentioned alongside it. ${COOCCURRENCE_CAPTION}.` },
      g.ego_networks.length ? [h("div", { class: "field field--inline" }, h("label", { for: selId }, "Centre entity"), sel), egoSlot] : note("No entity has enough co-occurring partners to draw a network in this build.")));
}
