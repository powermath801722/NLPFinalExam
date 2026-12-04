// 11. Research Methodology Explorer: how records were selected, which designs and populations appear.
import { h, fmt, panel, note, link, uid } from "../dom.js";
import { loadMany, loadIndex, methodLabel } from "../data.js";
import { catName, designName, popName, NOT_A_REVIEW } from "../labels.js";
import { href } from "../router.js";
import * as chart from "../chartbridge.js";
import { profileCard, sortProfiles } from "./shared.js";

export async function render(route, ctx) {
  const d = await loadMany("aggregates", "flow", "retracted", "evidence_profile", "evaluation");
  const a = d.aggregates;
  const index = await loadIndex();
  const flowSlot = h("div", { class: "chart-slot" }), designSlot = h("div", { class: "chart-slot" }), popSlot = h("div", { class: "chart-slot" }), heatSlot = h("div", { class: "chart-slot" });
  const m = methodLabel(d.env.aggregates);
  chart.flow(flowSlot, d.flow);
  chart.bar(designSlot, { title: "Records by primary study design", data: a.by_design.map((x) => ({ label: x.key === "unclassified" ? "Unclassified" : designName(x.key), value: x.n, n: x.n })), xLabel: "Primary study design", yLabel: "Records", method: m, n: a.n_records,
    caption: `Primary study design per record (n = ${fmt(a.n_records)}); ${fmt(a.n_unclassified_design)} records are unclassified. Rule-based labels from abstracts, not a quality rating.` });
  chart.bar(popSlot, { title: "Records by population named in the abstract", data: [...a.by_population.map((x) => ({ label: popName(x.key), value: x.n, n: x.n })), { label: "Population not stated", value: index.items.filter((r) => !r.populations.length).length, n: index.items.filter((r) => !r.populations.length).length }], xLabel: "Population named in the abstract", yLabel: "Records", method: m, n: a.n_records, multiLabel: true,
    caption: "Records naming each population. A record can name several; many name none." });
  chart.heat(heatSlot, { title: "Category by primary study design", rows: a.by_category.map((c) => ({ id: c.key, label: catName(c.key) })), cols: a.by_design.map((x) => ({ id: x.key, label: x.key === "unclassified" ? "Unclassified" : designName(x.key) })),
    cells: a.category_by_design, rowLabel: "Category", lowThreshold: 0, n: a.n_records, method: m, caption: "Records by category and primary study design. Counts only." });

  const profiles = sortProfiles(d.evidence_profile.profiles), slot = h("div", {}), selId = uid("sel");
  const sel = h("select", { id: selId }, profiles.map((p) => h("option", { value: p.category }, `${catName(p.category)} (${fmt(p.n_records)})`)));
  const show = () => slot.replaceChildren(profileCard(profiles.find((p) => p.category === sel.value), d.env.evidence_profile, { index, evaluation: d.evaluation, captions: d.evidence_profile.captions }));
  sel.addEventListener("change", show); if (profiles.length) show();

  return h("div", { class: "view" },
    h("h1", {}, "Research Methodology Explorer"),
    h("p", { class: "lede" }, "How the records in this corpus were selected, and which study designs, populations and sample-size bands their abstracts report."),
    panel({ title: "How records were selected", method: methodLabel(d.env.flow), caption: d.flow.generated_from }, note(d.flow.honesty_statement), flowSlot,
      h("p", {}, `${fmt(d.retracted.n_retracted)} retracted works were removed before screening and are counted, not analysed. `, link(href("/resources"), "See the retracted list and dataset provenance"), ".")),
    panel({ title: "Study designs", method: m }, designSlot),
    panel({ title: "Populations", method: m }, popSlot),
    panel({ title: "Category by study design", method: m }, heatSlot),
    panel({ title: "Sample-size and direction profile by category", method: methodLabel(d.env.evidence_profile), caption: d.evidence_profile.caption },
      h("div", { class: "field field--inline" }, h("label", { for: selId }, "Category"), sel), slot),
    note(NOT_A_REVIEW));
}
