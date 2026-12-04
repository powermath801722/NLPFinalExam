// Sections 4-10: one module, parameterised by the section (taxonomy categories[].view).
import { h, fmt, panel, note, link, table, humanize } from "../dom.js";
import { loadMany, loadIndex, methodLabel } from "../data.js";
import { catName, designName, sectionCategories, NOT_A_REVIEW } from "../labels.js";
import { href } from "../router.js";
import * as chart from "../chartbridge.js";
import { profileCard, conflictsBlock, topEntities, entityTable, recordList, thinNotice, PUBLICATION_BIAS_NOTE } from "./shared.js";

export async function render(route, ctx) {
  const section = route.section;
  const cats = sectionCategories(section);
  const d = await loadMany("aggregates", "trends", "evidence_profile", "conflicts", "tfidf", "evaluation");
  const index = await loadIndex();
  const inSection = index.items.filter((r) => r.categories.some((c) => cats.includes(c.id)));
  const a = d.aggregates;
  const count = (id) => a.by_category.find((c) => c.key === id)?.n ?? 0;

  const bars = h("div", { class: "chart-slot" }), trend = h("div", { class: "chart-slot" });
  chart.bar(bars, { title: `Records per category, ${section.title}`, data: cats.map((id) => ({ label: catName(id), value: count(id), n: count(id), href: href("/explorer", { cat: id }) })),
    xLabel: "Category", yLabel: "Records", method: methodLabel(d.env.aggregates), n: inSection.length, multiLabel: true,
    caption: `${fmt(inSection.length)} records in this corpus carry at least one of these categories (titles and abstracts, snapshot ${ctx.buildInfo.provenance.snapshot_date}). Records can carry several labels.` });

  const partial = d.trends.partial_years ?? [];
  const series = d.trends.series.filter((s) => s.dimension === "category" && cats.includes(s.key));
  const suppressed = [...new Set(series.flatMap((s) => s.points.filter((p) => p.suppressed).map((p) => p.year)))].sort();
  chart.line(trend, { title: `Share of each year's records, ${section.title}`, series: series.map((s) => ({ name: catName(s.key), points: s.points.map((p) => ({ x: p.year, y: p.suppressed ? null : p.share, n: p.n, partial: p.partial_year, suppressed: p.suppressed })) })),
    xLabel: "Publication year", yLabel: "Share of that year's records", yFormat: "share", minN: d.trends.min_n_year, n: d.trends.year_totals.reduce((x, y) => x + y.n, 0), method: methodLabel(d.env.trends),
    caption: `Share of each year's included records. ${partial.length ? `${partial.join(", ")} is incomplete (indexing lag). ` : ""}${suppressed.length ? `Years with fewer than ${d.trends.min_n_year} records in total are suppressed (${suppressed.join(", ")}). ` : ""}Not a forecast.` });

  const profiles = d.evidence_profile.profiles.filter((p) => cats.includes(p.category));
  const groups = d.conflicts.groups.filter((g) => cats.includes(g.category));
  const terms = d.tfidf.by_category.filter((t) => cats.includes(t.key));
  const exemplars = [...inSection].sort((x, y) => rank(y, cats) - rank(x, cats) || y.year - x.year || x.record_id.localeCompare(y.record_id)).slice(0, 5);

  return h("div", { class: "view" },
    h("h1", {}, section.title),
    h("p", { class: "lede" }, `A view over these categories: ${cats.map(catName).join("; ")}. ${NOT_A_REVIEW}`),
    ...cats.map((id) => thinNotice(id, index)).filter(Boolean),
    panel({ title: "Records per category", method: methodLabel(d.env.aggregates) }, bars,
      h("p", {}, link(href("/explorer", { cat: cats[0] }), "Browse these records in the Research Explorer"))),
    panel({ title: "Trend over time", method: methodLabel(d.env.trends) }, trend),
    panel({ title: "Evidence profile", method: methodLabel(d.env.evidence_profile), caption: d.evidence_profile.caption },
      profiles.length ? [...profiles.map((p) => profileCard(p, d.env.evidence_profile, { index, evaluation: d.evaluation, captions: d.evidence_profile.captions })), note("Profile counts do not link to their records in this version. The Research Explorer filters by category, design, population, source, type and year, but not by reported direction or causal-wording cue, so those counts cannot be reproduced there.")] : note("No evidence profile is available for these categories in this build.")),
    panel({ title: "Findings worded in different directions within a category", method: methodLabel(d.env.conflicts), caption: d.conflicts.caption }, conflictsBlock(groups, index)),
    panel({ title: "Top entities in these records", method: "spaCy (EntityRuler + NER)", caption: "Counted from the up to three entities the records index lists per record, so this is a partial view. N records in this corpus mention each entity." },
      inSection.length ? entityTable(topEntities(inSection), "Entities most often listed for these records") : note("No records carry these categories in this build.")),
    terms.length ? panel({ title: "Distinctive vocabulary", method: methodLabel(d.env.tfidf), exploratory: true, caption: d.tfidf.caption },
      table({ caption: "Distinctive terms by category (TF-IDF)", columns: [{ key: "key", label: "Category", th: true, render: (t) => catName(t.key) }, { key: "terms", label: "Terms", render: (t) => t.terms.map((x) => x.term).join(", ") }, { key: "n", label: "Records", numeric: true, render: (t) => fmt(t.n_docs) }], rows: terms })) : null,
    panel({ title: "Example records", method: "source metadata + rule-based classifier", caption: "A short list that favours high-confidence labels, then newer records. It is not a ranking of quality or importance." },
      exemplars.length ? recordList(exemplars) : note("No records to show.")),
    panel({ title: "Limitations" },
      h("ul", {}, ["Category labels are assigned by rules from wording in titles and abstracts; a record can be missed or mislabelled.",
        "Counts describe this corpus (published, indexed, English, abstract available), not all research.",
        "Direction counts describe how authors worded findings; they are not a verdict on any intervention.",
        PUBLICATION_BIAS_NOTE,
        "Accuracy of the category rules is reported on the NLP Methodology & Validation page."].map((t) => h("li", {}, t)))));
}
const W = { high: 3, medium: 2, low: 1 };
const rank = (r, cats) => Math.max(0, ...r.categories.filter((c) => cats.includes(c.id)).map((c) => W[c.confidence] ?? 0));
