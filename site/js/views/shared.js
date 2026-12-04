// Building blocks reused by several views.
import { h, fmt, humanize, badge, confBadge, panel, note, table } from "../dom.js";
import { recordHref, href } from "../router.js";
import { catName, designName, popName, dirName, entName, taxonomy, N_BAND, EVIDENCE_CAPTION } from "../labels.js";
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

/** Evidence profile for one category: counts by design / N band / direction. No score. */
export function profileCard(p, env, { level = 3 } = {}) {
  const designBars = h("div", { class: "chart-slot" });
  const bandBars = h("div", { class: "chart-slot" });
  const dirBars = h("div", { class: "chart-slot" });
  const method = methodLabel(env);
  const mk = (k, label) => ({ label, value: k.n, n: k.n });
  chart.bar(designBars, { title: `${catName(p.category)}: records by study design`, data: p.by_design.map((k) => mk(k, k.key === "unclassified" ? "Unclassified" : designName(k.key))), xLabel: "Study design", yLabel: "Records", n: p.n_records,
    caption: `Records labelled "${catName(p.category)}" by study design (n = ${fmt(p.n_records)}).`, method });
  chart.bar(bandBars, { title: `${catName(p.category)}: records by reported sample size`, data: p.by_n_band.map((k) => mk(k, `Sample size: ${N_BAND[k.key] ?? humanize(k.key)}`)), xLabel: "Reported sample size", yLabel: "Records", n: p.n_records,
    caption: `Records by reported sample-size band, as stated in abstracts (n = ${fmt(p.n_records)}).`, method });
  chart.bar(dirBars, { title: `${catName(p.category)}: direction reported in finding sentences`, data: p.by_direction.map((k) => mk(k, dirName(k.key))), xLabel: "Direction reported in finding sentences", yLabel: "Records", n: p.n_records, multiLabel: true,
    caption: `Direction of findings as worded by the authors (n = ${fmt(p.n_records)}). Not a verdict on effectiveness.`, method });
  return h("article", { class: "profile" },
    h(`h${level}`, {}, catName(p.category), " ", h("span", { class: "count" }, `(${fmt(p.n_records)} records in this corpus)`)),
    h("div", { class: "grid grid--3" }, designBars, bandBars, dirBars),
    h("ul", { class: "plain" },
      h("li", {}, `${fmt(p.causal_wording_non_experimental)} records use causal wording in an abstract classified as non-experimental (a reading cue about wording, not a verdict).`),
      h("li", {}, `${fmt(p.limitation_stated)} records state a limitation; ${fmt(p.limitation_not_detected)} records: no limitation sentence detected.`)));
}

export const profileCaption = () => h("p", { class: "caption" }, EVIDENCE_CAPTION);

/** Conflicting findings side by side (never netted). groups: conflicts.data.groups */
export function conflictsBlock(groups, index) {
  if (!groups.length) return note("No category in this selection has findings reported in more than one direction in this corpus.");
  // Order and ids come from taxonomy.json directions; the list below is only a fallback if it is missing.
  const dirs = taxonomy()?.directions?.map((x) => x.id) ?? ["positive", "mixed", "null", "negative", "unclear", "not_stated"];
  return h("div", {}, groups.map((g) => {
    const present = dirs.filter((d) => g.items.some((i) => i.direction === d));
    return h("details", { class: "conflict", open: groups.length <= 2 ? true : null },
      h("summary", {}, `${catName(g.category)}: ${fmt(g.n_records)} records, ${fmt(g.items.length)} finding sentences`, g.population ? ` (${popName(g.population)})` : ""),
      h("div", { class: `grid grid--${Math.min(3, present.length) || 1}` }, present.map((d) =>
        h("section", { class: "conflict__col", "aria-label": `${dirName(d)} (${g.items.filter((i) => i.direction === d).length})` },
          h("h4", {}, dirName(d), " ", h("span", { class: "count" }, `(${fmt(g.items.filter((i) => i.direction === d).length)})`)),
          h("ul", { class: "plain" }, g.items.filter((i) => i.direction === d).map((i) => {
            const rec = index?.byId.get(i.record_id);
            return h("li", { class: "quote" },
              h("blockquote", {}, h("p", {}, `“${i.text}”`)),
              h("p", { class: "quote__meta" },
                i.design === "unclassified" ? "design unclassified" : designName(i.design), i.design_confidence ? ` (${i.design_confidence} confidence)` : "",
                i.sample_n != null ? `, sample size ${fmt(i.sample_n)} as stated` : "", i.hedged ? ", hedged wording" : "", i.negated ? ", negated wording" : "", " · ",
                h("a", { href: recordHref(i.record_id) }, rec ? `Open record: ${rec.title}` : `Open record ${i.record_id}`)));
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
