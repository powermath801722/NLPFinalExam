// 15. Research Gap Observatory: "Potential gaps in this corpus, requiring human verification".
import { h, fmt, panel, note, uid, pct, num, link, table, humanize } from "../dom.js";
import { loadMany, loadIndex, loadData, methodLabel } from "../data.js";
import { catName, popName, groupName, GAP_LABEL } from "../labels.js";
import { recordHref } from "../router.js";
import * as chart from "../chartbridge.js";
import { recordList } from "./shared.js";

const STATUS = { not_checked: "Not yet checked by a person", confirmed_in_corpus_and_search: "Checked by a person: few records also found with a targeted search", retrieval_artefact: "Checked: caused by retrieval (search terms or coverage)", classifier_artefact: "Checked: caused by a classifier miss" };
// Only these two signals are flags (data/metadata/gap_matrix_spec.json flag_rules). "none", null and unreliable_cell are not.
const FLAG = new Set(["low_count_vs_expected", "zero_count_vs_expected"]);
const isFlagged = (c) => FLAG.has(c?.signal);
const LOW = 0.5; // hatched/flagged when at least half the labels in the cell are low confidence (gap_matrix_spec); see low_conf_share

export async function render(route, ctx) {
  const d = await loadMany("gap_matrix");
  const index = await loadIndex();
  const g = d.gap_matrix, m = methodLabel(d.env.gap_matrix);
  // The build exports two grids (gap_matrix_spec): category x population (design_group "all") and
  // category x design group (population "all"). No cell crosses all three.
  const AXES = {
    population: { name: popName, ids: g.populations, cell: (c, id) => g.cells.find((x) => x.category === c && x.population === id && x.design_group === "all"), title: "Population" },
    design_group: { name: groupName, ids: g.design_groups, cell: (c, id) => g.cells.find((x) => x.category === c && x.design_group === id && x.population === "all"), title: "Design group" },
  };
  const catId = uid("cat"), colId = uid("col");
  const catSel = h("select", { id: catId }, g.rows.map((c) => h("option", { value: c }, catName(c))));
  const colSel = h("select", { id: colId }, Object.entries(AXES).map(([axis, ax]) =>
    h("optgroup", { label: ax.title }, ax.ids.map((id) => h("option", { value: `${axis}:${id}` }, ax.name(id))))));
  const heats = Object.fromEntries(Object.keys(AXES).map((k) => [k, h("div", { class: "chart-slot" })]));

  const drawHeat = (axis) => {
    const ax = AXES[axis];
    const cells = g.cells.filter((c) => (axis === "population" ? c.design_group === "all" && c.population !== "all" : c.population === "all" && c.design_group !== "all"));
    chart.heat(heats[axis], { rows: g.rows.map((c) => ({ id: c, label: catName(c) })), cols: ax.ids.map((id) => ({ id, label: ax.name(id) })),
      cells: cells.map((c) => ({ row: c.category, col: axis === "population" ? c.population : c.design_group, n: c.n, expected: c.expected, low: c.signal === "unreliable_cell" || (c.low_conf_share != null && c.low_conf_share >= LOW), flagged: isFlagged(c) })),
      rowLabel: "Category", colLabel: ax.title, lowThreshold: LOW, method: m, n: index.n_records, title: `Category by ${ax.title.toLowerCase()}: counts and potential gaps`,
      caption: `${GAP_LABEL}. Records in this corpus by category and ${ax.title.toLowerCase()}. Counts are shown as numbers; low counts can reflect search terms, English-only inclusion, missing abstracts or classifier misses.` });
  };

  const detail = h("div", { class: "subpanel", "aria-live": "polite" });
  const drawDetail = () => {
    const [axis, id] = colSel.value.split(":");
    const c = AXES[axis].cell(catSel.value, id);
    if (!c) { detail.replaceChildren(note("This combination is not in the matrix.")); return; }
    const recs = c.record_ids.map((rid) => index.byId.get(rid)).filter(Boolean);
    const colName = AXES[axis].name(id);
    const fwBtn = h("button", { type: "button", class: "btn btn--secondary" }, `Show authors' future-work sentences for ${catName(c.category)}, ${colName}`);
    const fwOut = h("div", {});
    fwBtn.addEventListener("click", async () => {
      fwBtn.disabled = true;
      try {
        const fw = await loadData("future_work");
        // Sentences the build attached to this cell (future_work_refs), else sentences of the same category (and population when the column is one).
        const refs = new Set(c.future_work_refs);
        const items = fw.items.filter((i) => refs.has(i.ref) || (!refs.size && i.categories.includes(c.category) && (axis !== "population" || !i.populations.length || i.populations.includes(id)))).slice(0, 20);
        fwOut.replaceChildren(h("p", { class: "caption" }, fw.caption),
          items.length ? h("ul", { class: "plain" }, items.map((i) => h("li", { class: "quote" }, h("blockquote", {}, h("p", {}, `“${i.text}”`)), h("p", { class: "quote__meta" }, link(recordHref(i.record_id), index.byId.get(i.record_id)?.title ?? i.record_id))))) : note("No future-work sentence is attached to this combination."));
      } catch (e) { fwOut.replaceChildren(note(e.message, "error")); fwBtn.disabled = false; }
    });
    detail.replaceChildren(
      h("h3", {}, `${catName(c.category)}, ${AXES[axis].title.toLowerCase()}: ${colName}`),
      h("dl", { class: "meta-list" },
        kv("Records in this corpus", fmt(c.n)), kv("Expected count for comparison", c.expected == null ? "not available" : num(c.expected, 1)),
        kv("Share of labels at low confidence", c.low_conf_share == null ? "not available (no records)" : pct(c.low_conf_share)),
        kv("Flag", isFlagged(c) ? GAP_LABEL : c.signal ? `not flagged (${humanize(c.signal)})` : "not flagged"),
        kv("Human verification", STATUS[c.verification.status] ?? c.verification.status)),
      h("p", {}, h("strong", {}, "Other reasons this cell may be low: "), c.possible_artefacts.join("; ") || "none listed"),
      recs.length ? h("div", {}, h("h4", {}, `Records in this cell (${fmt(recs.length)})`), recordList(recs.slice(0, 50), { headingLevel: 5 })) :
        note(c.n ? `This cell holds ${fmt(c.n)} records; the build lists them individually only for small cells. Open the Research Explorer to browse by category and ${AXES[axis].title.toLowerCase()}.` : "No records fall in this cell. An empty cell is not proof that nothing exists."),
      fwBtn, fwOut);
  };
  catSel.addEventListener("change", drawDetail); colSel.addEventListener("change", drawDetail);
  for (const axis of Object.keys(AXES)) drawHeat(axis);
  drawDetail();

  return h("div", { class: "view" },
    h("h1", {}, "Research Gap Observatory"),
    summaryNote(g),
    note(`${GAP_LABEL}. ${g.flag_rule} An empty or low cell can come from search terms, English-only inclusion, abstract-only matching or classifier errors. It is a prompt for a person to check, never a finding that research is missing.`),
    panel({ title: "Apparent gaps in this corpus: category by population", method: m, caption: GAP_LABEL }, heats.population,
      g.captions?.population_grid ? h("p", { class: "caption" }, g.captions.population_grid) : null),
    panel({ title: "Apparent gaps in this corpus: category by design group", method: m, caption: GAP_LABEL }, heats.design_group,
      h("p", { class: "caption" }, g.captions?.design_grid ?? "Design labels come from abstract wording and are not a quality ranking. For questions about experiences, implementation or ethics, qualitative and conceptual work is appropriate evidence, so few experimental records is not a shortcoming for such questions.")),
    panel({ title: "Inspect one cell", method: m, caption: "Choose a category and one population or design group column." },
      h("div", { class: "filters__grid" }, h("div", { class: "field" }, h("label", { for: catId }, "Category"), catSel), h("div", { class: "field" }, h("label", { for: colId }, "Population or design group"), colSel)), detail),
    panel({ title: "Records with no category", method: m, caption: "Records that carry no category label, counted by population and design-group column. They are not in any category row of the grids above." },
      table({ caption: "Records with no category label, by column", columns: [{ key: "key", label: "Column", th: true, render: (r) => columnName(r.key) }, { key: "n", label: "Records with no category", numeric: true, render: (r) => fmt(r.n) }], rows: g.row_unclassified })));
}
/** row_unclassified keys are "population:<id>" or "design:<design group id>". */
function columnName(key) {
  const [axis, id] = key.split(":");
  return axis === "population" ? `Population: ${popName(id)}` : `Design group: ${groupName(id)}`;
}
function kv(k, v) { return h("div", { class: "kv" }, h("dt", {}, k), h("dd", {}, v)); }

/** Why N cells are (not) marked. Uses gap_matrix.summary when exported; otherwise counts from the cells themselves. */
function summaryNote(g) {
  const s = g.summary ?? {};
  const flagged = s.cells_flagged ?? g.cells.filter(isFlagged).length;
  const hatched = s.cells_hatched_low_confidence ?? g.cells.filter((c) => c.signal === "unreliable_cell").length;
  const meet = s.cells_meeting_count_rule, elig = s.cells_eligible, rows = s.rows_reliable;
  return note(`In this build ${fmt(flagged)} of ${fmt(g.cells.length)} cells are marked as potential gaps. ${elig != null ? `${fmt(elig)} cells were eligible for marking. ` : ""}${meet != null ? `${fmt(meet)} cells have far fewer records than expected; ` : ""}${fmt(hatched)} cells are hatched because most of their labels are low-confidence, and hatched cells are never marked. ${rows ? `Only ${fmt(rows.length)} of ${fmt(g.rows.length)} category rows are reliable enough to mark. ` : ""}This reflects this corpus, its rule-based classifiers and these heuristic thresholds; ${flagged === 0 ? "zero marked cells is not evidence that no gaps exist." : "marked cells are prompts for a person to check."}`);
}
