// 3. Evidence Landscape: category x design / population counts, evidence profiles (descriptive, no score), conflicts.
import { h, fmt, panel, note, uid, link } from "../dom.js";
import { loadMany, loadIndex, methodLabel } from "../data.js";
import { catName, designName, popName, EVIDENCE_CAPTION, NOT_A_REVIEW } from "../labels.js";
import { href } from "../router.js";
import * as chart from "../chartbridge.js";
import { profileCard, conflictsBlock, sortProfiles, PUBLICATION_BIAS_NOTE } from "./shared.js";

export async function render(route, ctx) {
  const d = await loadMany("evidence_profile", "conflicts", "aggregates", "evaluation");
  const index = await loadIndex();
  const a = d.aggregates;
  const cats = a.by_category.map((c) => c.key);
  const rows = cats.map((c) => ({ id: c, label: catName(c) }));
  const designCols = a.by_design.map((x) => ({ id: x.key, label: x.key === "unclassified" ? "Unclassified" : designName(x.key) }));
  // "Population not stated": records with no population label, counted from the index (aggregates.by_population omits them).
  const NONE_POP = "__not_stated";
  const popCols = [...a.by_population.map((x) => ({ id: x.key, label: popName(x.key) })), { id: NONE_POP, label: "Population not stated" }];
  const noPopCells = cats.map((c) => ({ row: c, col: NONE_POP, n: index.items.filter((r) => !r.populations.length && r.categories.some((x) => x.id === c)).length }));
  const heatDesign = h("div", { class: "chart-slot" }), heatPop = h("div", { class: "chart-slot" });
  chart.heat(heatDesign, { title: "Category by primary study design", rows, cols: designCols, cells: a.category_by_design, rowLabel: "Category", lowThreshold: 0, n: a.n_records, method: methodLabel(d.env.aggregates),
    caption: `Records in this corpus by category and primary study design (n = ${fmt(a.n_records)}; a record can have several categories). Counts, not a quality rating.` });
  chart.heat(heatPop, { title: "Category by population label", rows, cols: popCols, cells: [...a.category_by_population, ...noPopCells], rowLabel: "Category", lowThreshold: 0, n: a.n_records, method: methodLabel(d.env.aggregates),
    caption: "Records in this corpus by category and population label. A record can name several populations." });

  const profiles = sortProfiles(d.evidence_profile.profiles);
  const slot = h("div", {});
  const selId = uid("sel");
  const sel = h("select", { id: selId }, profiles.map((p) => h("option", { value: p.category }, `${catName(p.category)} (${fmt(p.n_records)})`)));
  const show = () => slot.replaceChildren(profileCard(profiles.find((p) => p.category === sel.value), d.env.evidence_profile, { index, evaluation: d.evaluation, captions: d.evidence_profile.captions }));
  sel.addEventListener("change", show);
  if (profiles.length) show();

  return h("div", { class: "view" },
    h("h1", {}, "Evidence Landscape"),
    h("p", { class: "lede" }, "What kinds of studies, populations and reported directions appear under each category in this corpus. ", EVIDENCE_CAPTION),
    note(NOT_A_REVIEW),
    panel({ title: "Category by study design", method: methodLabel(d.env.aggregates) }, heatDesign),
    panel({ title: "Category by population", method: methodLabel(d.env.aggregates) }, heatPop),
    panel({ title: "Evidence profile by category", method: methodLabel(d.env.evidence_profile), caption: d.evidence_profile.caption },
      h("div", { class: "field field--inline" }, h("label", { for: selId }, "Category"), sel), slot,
      h("p", {}, "Profile counts do not link to their records in this version. The Research Explorer filters by category, design, population, source, type and year, but not by reported direction or causal-wording cue, so those counts cannot be reproduced there. ", link(href("/explorer"), "Open the Research Explorer"), " to browse records by category, design or population.")),
    panel({ title: "Findings worded in different directions within a category", method: methodLabel(d.env.conflicts), caption: d.conflicts.caption },
      conflictsBlock(d.conflicts.groups, index)),
    panel({ title: "Limitations of this view" },
      h("ul", {}, [
        "Labels come from a rule-based classifier reading titles and abstracts. Accuracy is reported on the NLP Methodology & Validation page and may be “not yet evaluated”.",
        "Direction is the wording of finding sentences, not a verified result. A count of positive-sounding sentences is not evidence that an intervention works.",
        "A missing design, sample size or limitation usually means the abstract did not state it, not that the study lacked it.",
        "The corpus is published, indexed, English-language work with abstracts. " + PUBLICATION_BIAS_NOTE,
      ].map((t) => h("li", {}, t)))));
}
