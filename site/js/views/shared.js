// Building blocks reused by several views.
import { h, fmt, num, humanize, badge, confBadge, panel, note, table, external, safeUrl } from "../dom.js";
import { recordHref, href } from "../router.js";
import { catName, designName, popName, groupName, dirName, entName, taxonomy, fillTemplate, N_BAND, EVIDENCE_CAPTION } from "../labels.js";
import * as chart from "../chartbridge.js";
import { methodLabel } from "../data.js";

export const SOURCE_NAME = { openalex: "OpenAlex", eric: "ERIC" };
export const sourceName = (s) => SOURCE_NAME[s] ?? humanize(s);

/** One record card (index row object). */
export function recordCard(r, { headingLevel = 3 } = {}) {
  const meta = [r.year, humanize(r.type), r.venue, (r.sources ?? []).map(sourceName).join(" + ")].filter(Boolean).join(" · ");
  return h("li", { class: "card" },
    h(`h${headingLevel}`, { class: "card__title" }, h("a", { href: recordHref(r.record_id) }, r.title)),
    h("p", { class: "card__meta" }, meta),
    h("p", { class: "card__labels" },
      h("span", { class: "label-name" }, "Study design: "),
      r.design === "unclassified" ? "unclassified" : designName(r.design),
      r.design_confidence ? [" ", confBadge(r.design_confidence)] : null),
    r.categories.length ? h("p", { class: "card__labels" }, h("span", { class: "label-name" }, "Topics: "),
      r.categories.map((c) => [badge(`${catName(c.id)} (${c.confidence})`, c.confidence === "high" ? "filled" : c.confidence === "medium" ? "outline" : "dashed"), " "])) :
      h("p", { class: "card__labels" }, h("span", { class: "label-name" }, "Topics: "), "none assigned (unclassified)"));
}

export function recordList(items, opts) {
  return h("ul", { class: "cards" }, items.map((r) => recordCard(r, opts)));
}

/** Profiles in display order: categories by id as exported, the "unclassified" profile last. */
export const sortProfiles = (profiles) => [...profiles].sort((x, y) => (x.category === "unclassified") - (y.category === "unclassified"));

const fillCaption = (tpl, vars) => fillTemplate(tpl, vars).replace(/\{\w+\}/g, "").replace(/\s+/g, " ").trim();

/**
 * Evidence profile for one category: counts by facet. No score. Facets added in schema 1.2.0 (label confidence, design group,
 * year, reporting cues, cross tables) are drawn only when present; charts only when `chartable`, cross tables only when `cross_tables_shown`.
 */
export function profileCard(p, env, { level = 3, index = null, evaluation = null, captions = null } = {}) {
  const method = methodLabel(env);
  const cap = (key) => (captions?.[key] ? fillCaption(captions[key], { category_name: catName(p.category), n_records: fmt(p.n_records) }) : null);
  const mk = (label) => (k) => ({ label: label(k), value: k.n, n: k.n });
  /** One count facet: a bar chart when the profile is chartable, otherwise a plain table. */
  const facet = (rows, label, { title, xLabel, caption }) => {
    if (!rows?.length) return null;
    const slot = h("div", { class: "chart-slot" });
    if (p.chartable === false) {
      slot.append(table({ caption: `${title} (n = ${fmt(p.n_records)}; counts only, too few records to chart)`, columns: [{ key: "l", label: xLabel, th: true, render: (k) => label(k) }, { key: "n", label: "Records", numeric: true, render: (k) => fmt(k.n) }], rows }));
    } else {
      chart.bar(slot, { title, data: rows.map(mk(label)), xLabel, yLabel: "Records", n: p.n_records, caption, method });
    }
    return slot;
  };
  const designName2 = (k) => (k.key === "unclassified" ? "Unclassified" : designName(k.key));
  const designBars = facet(p.by_design, designName2, { title: `${catName(p.category)}: records by study design`, xLabel: "Study design", caption: `Records labelled "${catName(p.category)}" by study design (n = ${fmt(p.n_records)}).` });
  const bandBars = facet(p.by_n_band, (k) => `Sample size: ${N_BAND[k.key] ?? humanize(k.key)}`, { title: `${catName(p.category)}: records by reported sample size`, xLabel: "Reported sample size", caption: `Records by reported sample-size band, as stated in abstracts (n = ${fmt(p.n_records)}). Sample sizes are never added up across records.` });
  const dirBars = facet(p.by_direction, (k) => dirName(k.key), { title: `${catName(p.category)}: direction reported in finding sentences`, xLabel: "Direction reported in finding sentences",
    caption: `Direction of findings as worded by the authors (n = ${fmt(p.n_records)}). Not a verdict on effectiveness or a vote count. ${PUBLICATION_BIAS_NOTE} ${accuracyNote(evaluation, "finding_direction")}.` });
  const confBars = facet(p.label_confidence, (k) => `${humanize(k.key)} confidence`, { title: `${catName(p.category)}: confidence of this category label`, xLabel: "Confidence of the category label", caption: cap("confidence") ?? "How confidently the rule-based classifier assigned this category. Low-confidence labels are more often wrong." });
  const groupBars = facet(p.by_design_group, (k) => groupName(k.key), { title: `${catName(p.category)}: records by design group`, xLabel: "Design group", caption: "Design groups collapse the detailed design labels. A grouping, not a ranking." });
  const yearBars = facet(p.by_year, (k) => (k.partial ? `${k.year} (partial year)` : String(k.year)), { title: `${catName(p.category)}: records by publication year`, xLabel: "Publication year",
    caption: "Records per publication year; a partial year is marked. This corpus is a seeded sample, not a census, so yearly counts describe the sample." });

  // Cross tables: counts only, shown when the build says there are enough records.
  const cross = (rows, rowName, title) => {
    if (!p.cross_tables_shown || !rows?.length) return null;
    const rowKeys = [...new Set(rows.map((r) => r.row))], colKeys = [...new Set(rows.map((r) => r.col))];
    return h("div", { class: "cross" }, table({ caption: `${title} (counts only, n = ${fmt(p.n_records)})`,
      columns: [{ key: "r", label: "Row", th: true, render: (r) => rowName(r) }, ...colKeys.map((c) => ({ key: c, label: dirName(c), numeric: true, render: (r) => fmt(rows.find((x) => x.row === r && x.col === c)?.n ?? 0) }))],
      rows: rowKeys }), h("p", { class: "caption" }, cap("n_band_by_direction") ?? "Reporting pattern only: how often each direction is worded within each group. It is not a comparison of effects."));
  };
  const bandCross = cross(p.n_band_by_direction, (k) => `Sample size: ${N_BAND[k] ?? humanize(k)}`, "Sample-size band by reported direction");
  const groupCross = cross(p.design_group_by_direction, (k) => groupName(k), "Design group by reported direction");

  const rc = p.reporting_cues;
  const cues = rc ? h("ul", { class: "plain" },
    [["causal_language_nonexperimental", "records use causal wording in an abstract classified as non-experimental"], ["causal_language_design_uncertain", "records use causal wording where the design is unclassified or uncertain"],
      ["no_comparison_group_cue", "records mention no comparison group"], ["self_report_only_measures", "records mention only self-reported measures"], ["longitudinal_cue", "records mention a longitudinal or follow-up design"], ["structured_abstract", "records have a structured abstract"]]
      .filter(([k]) => rc[k] != null).map(([k, t]) => h("li", {}, `${fmt(rc[k])} ${t}. Reading cue about wording, not study quality.`))) : null;
  const rcLimit = rc?.limitation_by_design_group?.length ? table({ caption: "Records that state a limitation, by design group", columns: [{ key: "g", label: "Design group", th: true, render: (r) => groupName(r.design_group) }, { key: "n", label: "Records", numeric: true, render: (r) => fmt(r.records) }, { key: "w", label: "Stating a limitation", numeric: true, render: (r) => fmt(r.with_limitation) }], rows: rc.limitation_by_design_group }) : null;

  return h("article", { class: "profile" },
    h(`h${level}`, {}, catName(p.category), " ", h("span", { class: "count" }, `(${fmt(p.n_records)} records in this corpus)`)),
    thinNotice(p.category, index),
    h("div", { class: "grid grid--3" }, designBars, bandBars, dirBars),
    h("div", { class: "grid grid--3" }, confBars, groupBars, yearBars),
    bandCross, groupCross,
    cues ?? h("ul", { class: "plain" },
      h("li", {}, `${fmt(p.causal_wording_non_experimental)} records use causal wording in an abstract classified as non-experimental (a reading cue about wording, not a verdict).`)),
    h("p", { class: "caption" }, `Causal-wording cue: ${accuracyNote(evaluation, "causal_language")}.`),
    rcLimit,
    h("ul", { class: "plain" },
      h("li", {}, "Low recall of result sentences means many records that do report results are counted as having no direction."),
      h("li", {}, `${fmt(p.limitation_stated)} records state a limitation; ${fmt(p.limitation_not_detected)} records: no limitation sentence detected.`)),
    cap("cannot_tell") ? note(cap("cannot_tell")) : null);
}

export const profileCaption = () => h("p", { class: "caption" }, EVIDENCE_CAPTION);

export const CONFLICT_SCOPE_NOTE = "Sentences in a group can concern different outcomes, comparisons or questions; they are not necessarily about the same effect. Each is the authors' wording, shown side by side and never counted as a vote.";
export const PUBLICATION_BIAS_NOTE = "Favourable results are more likely to be published, so this corpus likely over-represents them.";

/** "Accuracy not yet evaluated", or the measured macro F1 with n, for one evaluation.json component. */
export function accuracyNote(evaluation, component) {
  const c = evaluation?.components?.find((x) => x.component === component);
  if (!c || c.status !== "evaluated") return "Accuracy not yet evaluated";
  return `Accuracy (AI-assisted reference labels, not human gold): macro F1 ${c.macro_f1 == null ? "n/a" : num(c.macro_f1)} on ${fmt(c.n_items)} items`;
}

/** Visible notice for a thin category: fewer than THIN_N records or no high-confidence label. Returns null otherwise. */
export const THIN_N = 50;
export function thinNotice(categoryId, index) {
  if (!index || categoryId === "unclassified") return null;
  const rows = index.items.filter((r) => r.categories.some((c) => c.id === categoryId));
  const high = rows.filter((r) => r.categories.some((c) => c.id === categoryId && c.confidence === "high")).length;
  if (rows.length >= THIN_N && high > 0) return null;
  return h("p", { class: "note note--thin", role: "note" }, h("strong", {}, `Thin evidence base in this corpus (n = ${fmt(rows.length)}). `),
    `${fmt(high)} of these records have a high-confidence label for ${catName(categoryId)}. Treat counts for this category as a prompt to check the records, not as a pattern.`);
}

/** One side's n from the build ({n_total, n_shown}) worded without comparison between sides; null when not exported. */
function sideShown(g, d) {
  const s = Array.isArray(g.sides) ? g.sides.find((x) => x.direction === d) : g.sides?.[d];
  return s && s.n_total != null && s.n_shown != null ? `${fmt(s.n_shown)} records shown of ${fmt(s.n_total)}` : null;
}

/** Conflicting findings side by side (never netted, no counts in headings). groups: conflicts.data.groups */
export function conflictsBlock(groups, index) {
  if (!groups.length) return note("No category in this selection has findings reported in more than one direction in this corpus. This does not mean the findings agree: many result sentences have no detectable outcome or direction.");
  // Order and ids come from taxonomy.json directions; the list below is only a fallback if it is missing.
  const dirs = taxonomy()?.directions?.map((x) => x.id) ?? ["positive", "mixed", "null", "negative", "unclear", "not_stated"];
  return h("div", {}, note(CONFLICT_SCOPE_NOTE), groups.map((g) => {
    const present = dirs.filter((d) => g.items.some((i) => i.direction === d));
    return h("details", { class: "conflict", open: groups.length <= 2 ? true : null },
      h("summary", {}, `${catName(g.category)}: ${fmt(g.items.length)} sentences shown from ${fmt(g.n_records)} records`, g.population ? ` (${popName(g.population)})` : ""),
      h("div", { class: `grid grid--${Math.min(3, present.length) || 1}` }, present.map((d) =>
        h("section", { class: "conflict__col", "aria-label": dirName(d) },
          h("h4", {}, dirName(d)),
          sideShown(g, d) ? h("p", { class: "caption" }, sideShown(g, d)) : null,
          h("ul", { class: "plain" }, g.items.filter((i) => i.direction === d).map((i) => {
            const rec = index?.byId.get(i.record_id);
            const url = i.doi ? `https://doi.org/${i.doi}` : safeUrl(i.source_url);
            return h("li", { class: "quote" },
              h("p", { class: "quote__label" }, "Reported finding (authors' words)"),
              h("blockquote", {}, h("p", {}, `“${i.text}”`)),
              i.citation ? h("p", { class: "quote__cite" }, i.citation) : null,
              h("p", { class: "quote__meta" },
                i.design === "unclassified" ? "design unclassified" : designName(i.design), i.design_confidence ? ` (${i.design_confidence} confidence)` : "",
                i.sample_n != null ? `, sample size ${fmt(i.sample_n)} as stated` : "", i.hedged ? ", hedged wording" : "", i.negated ? ", negated wording" : "", " · ",
                h("a", { href: recordHref(i.record_id) }, rec ? `Open record: ${rec.title}` : `Open record ${i.record_id}`),
                url ? [" · Source: ", external(url, i.doi ? `doi.org/${i.doi}` : url)] : null));
          })))))
    );
  }));
}

/** Top entities within a record subset (the index holds at most three entities per record). */
export function topEntities(records, limit = 10) {
  const c = new Map();
  for (const r of records) for (const e of r.entities ?? []) c.set(e, (c.get(e) ?? 0) + 1);
  return [...c.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, limit).map(([id, n]) => ({ id, n }));
}

export function entityTable(rows, caption) {
  return table({ caption, columns: [{ key: "id", label: "Entity", th: true, render: (r) => entName(r.id) }, { key: "n", label: "Records", numeric: true, render: (r) => fmt(r.n) }], rows });
}

export const explorerLink = (params, text) => h("a", { href: href("/explorer", params) }, text);

/** Panel with a standard friendly "not available" message. */
export function unavailable(title, err) {
  return panel({ title }, note(err?.message ?? "This data is not available.", "error"));
}
