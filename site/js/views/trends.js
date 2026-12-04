// 12. Temporal Research Trends: shares of each year's records (raw counts mostly show publishing growth).
import { h, fmt, panel, note, table, uid, pct, humanize } from "../dom.js";
import { loadMany, methodLabel } from "../data.js";
import { catName, designName, popName, entName } from "../labels.js";
import * as chart from "../chartbridge.js";

const NAMERS = { category: catName, design: designName, population: popName, entity: entName, term: (x) => x };
const DIMS = { category: "Category", design: "Study design", population: "Population", entity: "Entity", term: "Term" };

export async function render(route, ctx) {
  const d = await loadMany("trends", "tfidf", "nltk_stats");
  const t = d.trends;
  const dimsPresent = Object.keys(DIMS).filter((k) => t.series.some((s) => s.dimension === k));
  const slot = h("div", { class: "chart-slot" }), boxes = h("fieldset", { class: "checks" }), live = h("p", { class: "caption" });
  const dimId = uid("dim");
  const dimSel = h("select", { id: dimId }, dimsPresent.map((k) => h("option", { value: k }, DIMS[k])));
  const total = (s) => s.points.reduce((x, p) => x + p.n, 0);
  const chosen = new Set();

  function fillBoxes() {
    const list = t.series.filter((s) => s.dimension === dimSel.value).sort((a, b) => total(b) - total(a) || a.key.localeCompare(b.key));
    chosen.clear(); list.slice(0, 5).forEach((s) => chosen.add(s.key));
    boxes.replaceChildren(h("legend", {}, `Series to show (${DIMS[dimSel.value]}; first five preselected, ordered by records in the corpus)`),
      h("div", { class: "checks__grid" }, list.map((s) => { const id = uid("c"); const cb = h("input", { type: "checkbox", id, checked: chosen.has(s.key) ? true : null });
        cb.addEventListener("change", () => { cb.checked ? chosen.add(s.key) : chosen.delete(s.key); draw(); });
        return h("div", { class: "check" }, cb, h("label", { for: id }, NAMERS[dimSel.value](s.key))); })));
    draw();
  }
  function draw() {
    const series = t.series.filter((s) => s.dimension === dimSel.value && chosen.has(s.key));
    const sup = [...new Set(series.flatMap((s) => s.points.filter((p) => p.suppressed).map((p) => p.year)))].sort();
    chart.line(slot, { title: `Share of each year's records by ${dimSel.value.replace(/_/g, " ")}`, series: series.map((s) => ({ name: NAMERS[dimSel.value](s.key), points: s.points.map((p) => ({ x: p.year, y: p.suppressed ? null : p.share, n: p.n, partial: p.partial_year, suppressed: p.suppressed })) })),
      xLabel: "Publication year", yLabel: "Share of that year's records", yFormat: "share", minN: t.min_n_year, n: t.year_totals.reduce((x, y) => x + y.n, 0), method: methodLabel(d.env.trends),
      caption: `Share of each year's included records. ${t.partial_years.join(", ")} ${t.partial_years.length > 1 ? "are" : "is"} incomplete (indexing lag). Not a forecast.` });
    live.textContent = sup.length ? `Years with fewer than ${t.min_n_year} records in total are not plotted: ${sup.join(", ")}.` : "";
  }
  dimSel.addEventListener("change", fillBoxes);
  fillBoxes();

  const tone = d.nltk_stats.tone_by_year, cue = d.nltk_stats.cue_rates?.filter((c) => c.group === "year") ?? [];
  return h("div", { class: "view" },
    h("h1", {}, "Temporal Research Trends"),
    t.caption ? note(t.caption) : null,
    h("p", { class: "lede" }, "The corpus is heavily weighted to recent years, so raw yearly counts mostly show growth in publishing and indexing. This page therefore shows shares of each year's records, with counts in the data table."),
    panel({ title: "Share of records per year", method: methodLabel(d.env.trends) },
      h("div", { class: "field field--inline" }, h("label", { for: dimId }, "Dimension"), dimSel), boxes, slot, live,
      table({ caption: "Records per year in the corpus (denominators for the shares)", columns: [{ key: "key", label: "Year", th: true, render: (y) => String(y.key) + (t.partial_years.includes(y.key) ? " (partial year)" : "") }, { key: "n", label: "Records", numeric: true, render: (y) => fmt(y.n) }], rows: t.year_totals })),
    tone ? panel({ title: "Evaluative tone by year (VADER)", method: methodLabel(d.env.nltk_stats), exploratory: true, caption: tone.caveat },
      table({ caption: "Sentence-level VADER tone shares by year", columns: [{ key: "year", label: "Year", th: true }, { key: "n_records", label: "Records", numeric: true, render: (r) => fmt(r.n_records) }, { key: "n_sentences", label: "Sentences", numeric: true, render: (r) => fmt(r.n_sentences) },
        ...["positive", "negative", "neutral"].map((k) => ({ key: k, label: `${humanize(k)} sentences`, numeric: true, render: (r) => (r.suppressed ? "suppressed (too few)" : pct(r[`share_${k}`], 1)) }))], rows: tone.rows })) : null,
    cue.length ? panel({ title: "Hedging, booster and negation rates by year", method: methodLabel(d.env.nltk_stats), exploratory: true, caption: "Share of sentences containing lexicon cues. Describes wording, not certainty of findings." },
      table({ caption: "Cue rates per year", columns: [{ key: "key", label: "Year", th: true, render: (r) => String(r.key) }, { key: "n", label: "Sentences", numeric: true, render: (r) => fmt(r.n_sents) },
        { key: "h", label: "Hedge rate", numeric: true, render: (r) => (r.suppressed ? "suppressed" : pct(r.hedge_rate, 1)) }, { key: "b", label: "Booster rate", numeric: true, render: (r) => (r.suppressed ? "suppressed" : pct(r.booster_rate, 1)) }, { key: "ng", label: "Negation rate", numeric: true, render: (r) => (r.suppressed ? "suppressed" : pct(r.negation_rate, 1)) }], rows: cue })) : null,
    panel({ title: "Distinctive vocabulary by period", method: methodLabel(d.env.tfidf), exploratory: true, caption: d.tfidf.caption + " Vocabulary changes over time, so term trends can reflect wording drift." },
      d.tfidf.by_period.length ? table({ caption: "Distinctive terms per period", columns: [{ key: "key", label: "Period", th: true }, { key: "n", label: "Records", numeric: true, render: (r) => fmt(r.n_docs) }, { key: "t", label: "Terms", render: (r) => r.terms.map((x) => x.term).join(", ") }], rows: d.tfidf.by_period }) : note("No period vocabulary is available in this build.")));
}
