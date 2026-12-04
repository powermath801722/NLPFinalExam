// 1. Executive Research Dashboard
import { h, fmt, panel, note, table, link } from "../dom.js";
import { loadMany, loadIndex, methodLabel } from "../data.js";
import { catName, designName, NOT_A_REVIEW, SECTIONS } from "../labels.js";
import { href } from "../router.js";
import * as chart from "../chartbridge.js";
import { sourceName } from "./shared.js";

export async function render(route, ctx) {
  const d = await loadMany("aggregates", "trends", "flow", "topics");
  const a = d.aggregates, snap = ctx.buildInfo.provenance.snapshot_date;
  const m = methodLabel(d.env.aggregates);
  const years = a.by_year.map((y) => y.key);
  const partial = d.trends.partial_years ?? [];
  const catSlot = h("div", { class: "chart-slot" }), yearSlot = h("div", { class: "chart-slot" }), designSlot = h("div", { class: "chart-slot" }), flowSlot = h("div", { class: "chart-slot" });

  chart.bar(catSlot, {
    title: "Records per category",
    data: [...a.by_category.map((c) => ({ label: catName(c.key), value: c.n, n: c.n, href: href("/explorer", { cat: c.key }) })), { label: "Unclassified (no category)", value: a.n_unclassified_category, n: a.n_unclassified_category }],
    xLabel: "Category (a record can have several)", yLabel: "Records", method: m, n: a.n_records, multiLabel: true,
    caption: `${fmt(a.n_records)} records in this corpus; each bar counts records carrying that category label (titles and abstracts, snapshot ${snap}). ${fmt(a.n_unclassified_category)} records have no category.` });
  chart.bar(yearSlot, {
    title: "Records per publication year",
    data: a.by_year.map((y) => ({ label: partial.includes(y.key) ? `${y.key} (partial year)` : String(y.key), value: y.n, n: y.n })),
    xLabel: "Publication year", yLabel: "Records", method: methodLabel(d.env.aggregates), n: a.n_records, orientation: "vertical",
    caption: `Records per publication year. Raw counts mostly reflect growth in publishing and indexing, so see Temporal Research Trends for shares. ${partial.length ? `Partial year(s): ${partial.join(", ")}.` : ""}` });
  chart.bar(designSlot, {
    title: "Records by primary study design",
    data: a.by_design.map((x) => ({ label: x.key === "unclassified" ? "Unclassified" : designName(x.key), value: x.n, n: x.n })),
    xLabel: "Study design (primary label)", yLabel: "Records", method: m, n: a.n_records,
    caption: `Study design as labelled by a rule-based classifier from abstracts. ${fmt(a.n_unclassified_design)} records are unclassified. Not a quality rating.` });
  chart.flow(flowSlot, d.flow);

  const topics = d.topics;
  const recent = SECTIONS.filter((s) => s.module === "category");
  return h("div", { class: "view" },
    h("h1", {}, "Executive Research Dashboard"),
    h("p", { class: "lede" }, NOT_A_REVIEW),
    panel({ title: "Corpus at a glance", method: m, caption: a.caption },
      h("dl", { class: "stats" },
        stat(fmt(a.n_records), "records in this corpus"),
        stat(fmt(a.by_category.length), "categories with at least one record"),
        stat(`${years[0]} to ${years[years.length - 1]}`, "publication years covered"),
        stat(fmt(a.n_unclassified_design), "records with no study design assigned"),
        ...a.by_source.map((s) => stat(fmt(s.n), `records from ${sourceName(s.key)}`)))),
    panel({ title: "Records per category", method: m }, catSlot),
    panel({ title: "Records per publication year", method: m }, yearSlot),
    panel({ title: "Study designs in the corpus", method: m }, designSlot),
    panel({ title: "How records were selected", method: methodLabel(d.env.flow) }, note(d.flow.honesty_statement), flowSlot,
      h("p", {}, link(href("/methods"), "See the Research Methodology Explorer"), " and ", link(href("/resources"), "dataset provenance"), ".")),
    panel({ title: "Exploratory themes (NMF)", method: methodLabel(d.env.topics), exploratory: true, caption: topics.caption },
      table({ caption: `Top terms of ${fmt(topics.topics.length)} NMF themes (method ${topics.method}, k = ${topics.k}, n = ${fmt(topics.n_docs)} documents)`,
        columns: [{ key: "topic_id", label: "Theme", th: true, render: (t) => `Theme ${t.topic_id + 1}` },
                  { key: "terms", label: "Top terms", render: (t) => t.top_terms.map((x) => x.term).join(", ") },
                  { key: "n", label: "Records where this theme is dominant", numeric: true, render: (t) => fmt(t.n_records_dominant) }],
        rows: topics.topics })),
    panel({ title: "Where to go next" },
      h("ul", { class: "plain" }, recent.map((s) => h("li", {}, link(href(s.path), s.title))))));
}

function stat(value, label) { return h("div", { class: "stat" }, h("dt", {}, label), h("dd", {}, value)); }
