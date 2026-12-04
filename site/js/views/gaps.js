// 15. Research Gap Observatory: "Potential gaps in this corpus, requiring human verification".
import { h, fmt, panel, note, uid, pct, num, link, table } from "../dom.js";
import { loadMany, loadIndex, loadData, methodLabel } from "../data.js";
import { catName, popName, groupName, GAP_LABEL } from "../labels.js";
import { recordHref } from "../router.js";
import * as chart from "../chartbridge.js";
import { recordList } from "./shared.js";

const STATUS = { not_checked: "Not yet checked by a person", confirmed_in_corpus_and_search: "Confirmed by a person in the corpus and a fresh search", retrieval_artefact: "Checked: caused by retrieval (search terms or coverage)", classifier_artefact: "Checked: caused by a classifier miss" };
// Only these two signals are flags (data/metadata/gap_matrix_spec.json flag_rules). "none", null and unreliable_cell are not.
const FLAG = new Set(["low_count_vs_expected", "zero_count_vs_expected"]);
const isFlagged = (c) => FLAG.has(c?.signal);
const LOW = 0.5; // hatched/flagged when at least half the labels in the cell are low confidence (gap_matrix_spec); see low_conf_share

export async function render(route, ctx) {
  const d = await loadMany("gap_matrix");
  const index = await loadIndex();
  const g = d.gap_matrix, m = methodLabel(d.env.gap_matrix);
  const cell = (c, p, dg) => g.cells.find((x) => x.category === c && x.population === p && x.design_group === dg);
  const popId = uid("pop"), catId = uid("cat"), dgId = uid("dg");
  const popSel = h("select", { id: popId }, g.populations.map((p) => h("option", { value: p }, popName(p))));
  const catSel = h("select", { id: catId }, g.rows.map((c) => h("option", { value: c }, catName(c))));
  const dgSel = h("select", { id: dgId }, g.design_groups.map((x) => h("option", { value: x }, groupName(x))));
  const heat = h("div", { class: "chart-slot" }), detail = h("div", { class: "subpanel", "aria-live": "polite" });

  const drawHeat = () => {
    const p = popSel.value;
    chart.heat(heat, { rows: g.rows.map((c) => ({ id: c, label: catName(c) })), cols: g.design_groups.map((x) => ({ id: x, label: groupName(x) })),
      cells: g.cells.filter((c) => c.population === p).map((c) => ({ row: c.category, col: c.design_group, n: c.n, low: c.signal === "unreliable_cell" || (c.low_conf_share != null && c.low_conf_share >= LOW), flagged: isFlagged(c) })),
      rowLabel: "Category", lowThreshold: LOW, method: m, n: g.cells.filter((c) => c.population === p).reduce((a, c) => a + c.n, 0), title: `Category by design group, ${popName(p)}`,
      caption: `${GAP_LABEL}. Records for population “${popName(p)}” by category and design group. Counts are shown as numbers; low counts can reflect search terms, English-only inclusion, missing abstracts or classifier misses.` });
  };
  const drawDetail = async () => {
    const c = cell(catSel.value, popSel.value, dgSel.value);
    if (!c) { detail.replaceChildren(note("This combination is not in the matrix.")); return; }
    const recs = c.record_ids.map((id) => index.byId.get(id)).filter(Boolean);
    const fwBtn = h("button", { type: "button", class: "btn btn--secondary" }, "Show authors' future-work sentences for this category and population");
    const fwOut = h("div", {});
    fwBtn.addEventListener("click", async () => {
      fwBtn.disabled = true;
      try {
        const fw = await loadData("future_work");
        const items = fw.items.filter((i) => (c.future_work_refs.includes(i.ref)) || (i.categories.includes(c.category) && (!i.populations.length || i.populations.includes(c.population)))).slice(0, 20);
        fwOut.replaceChildren(h("p", { class: "caption" }, fw.caption),
          items.length ? h("ul", { class: "plain" }, items.map((i) => h("li", { class: "quote" }, h("blockquote", {}, h("p", {}, `“${i.text}”`)), h("p", { class: "quote__meta" }, link(recordHref(i.record_id), index.byId.get(i.record_id)?.title ?? i.record_id))))) : note("No future-work sentence is attached to this combination."));
      } catch (e) { fwOut.replaceChildren(note(e.message, "error")); fwBtn.disabled = false; }
    });
    detail.replaceChildren(
      h("h3", {}, `${catName(c.category)}, ${popName(c.population)}, ${groupName(c.design_group)}`),
      h("dl", { class: "meta-list" },
        kv("Records in this corpus", fmt(c.n)), kv("Expected count for comparison", c.expected == null ? "not available" : num(c.expected, 1)),
        kv("Share of labels at low confidence", c.low_conf_share == null ? "not available (no records)" : pct(c.low_conf_share)),
        kv("Flag", isFlagged(c) ? GAP_LABEL : "not flagged"),
        kv("Human verification", STATUS[c.verification.status] ?? c.verification.status)),
      h("p", {}, h("strong", {}, "Other reasons this cell may be low: "), c.possible_artefacts.join("; ") || "none listed"),
      recs.length ? [h("h4", {}, `Records in this cell (${fmt(recs.length)})`), recordList(recs, { headingLevel: 5 })] : note("No records fall in this cell. An empty cell is not proof that nothing exists."),
      fwBtn, fwOut);
  };
  popSel.addEventListener("change", () => { drawHeat(); drawDetail(); });
  catSel.addEventListener("change", drawDetail); dgSel.addEventListener("change", drawDetail);
  drawHeat(); drawDetail();

  return h("div", { class: "view" },
    h("h1", {}, "Research Gap Observatory"),
    note(`${GAP_LABEL}. ${g.flag_rule} An empty or low cell can come from search terms, English-only inclusion, abstract-only matching or classifier errors. It is a prompt for a person to check, never a finding that research is missing.`),
    panel({ title: "Category by design group", method: m, caption: GAP_LABEL },
      h("div", { class: "field field--inline" }, h("label", { for: popId }, "Population"), popSel), heat),
    panel({ title: "Inspect one cell", method: m, caption: "Choose a category and design group for the population selected above." },
      h("div", { class: "filters__grid" }, h("div", { class: "field" }, h("label", { for: catId }, "Category"), catSel), h("div", { class: "field" }, h("label", { for: dgId }, "Design group"), dgSel)), detail),
    panel({ title: "Records outside the matrix", method: m, caption: "Records that could not be placed in a population or design column, so they are not in any cell above." },
      table({ caption: "Per category: records with unclassified population or design", columns: [{ key: "key", label: "Category row", th: true, render: (r) => catName(r.key) }, { key: "n", label: "Records with unclassified population or design", numeric: true, render: (r) => fmt(r.n) }], rows: g.row_unclassified })));
}
function kv(k, v) { return h("div", { class: "kv" }, h("dt", {}, k), h("dd", {}, v)); }
