// 18. Research Sources & Resources: resources.json, licences, dataset provenance, retracted list.
import { h, fmt, panel, note, table, link, external, safeUrl, humanize } from "../dom.js";
import { loadMany, methodLabel } from "../data.js";
import { attribution, ISSUES_URL, NOT_A_REVIEW } from "../labels.js";
import * as chart from "../chartbridge.js";

export async function render(route, ctx) {
  const d = await loadMany("resources", "flow", "retracted");
  const p = ctx.buildInfo.provenance, bi = ctx.buildInfo.data;
  const flowSlot = h("div", { class: "chart-slot" });
  chart.flow(flowSlot, d.flow);
  return h("div", { class: "view" },
    h("h1", {}, "Research Sources & Resources"),
    h("p", { class: "lede" }, "Where the data come from, how they may be reused, and the references behind the methods. ", NOT_A_REVIEW),
    panel({ title: "Dataset provenance", method: "source metadata (build_info.json, flow.json)" },
      h("dl", { class: "meta-list" },
        kv("Snapshot date", p.snapshot_date), kv("Snapshot file", h("code", {}, p.snapshot)), kv("Corpus checksum (SHA-256)", h("code", {}, p.corpus_sha256)), kv("Pipeline version", p.pipeline_version),
        kv("Sources", p.sources.join("; ")), kv("Records in the map", fmt(bi.counts.n_records)), kv("Retracted works removed before screening", fmt(bi.counts.n_retracted_excluded)), kv("Built", bi.built_at)),
      table({ caption: "Retrieval per source", columns: [{ key: "source", label: "Source", th: true, render: (s) => humanize(s.source) }, { key: "q", label: "Query ids", render: (s) => s.query_ids.join(", ") }, { key: "t", label: "Retrieved at", render: (s) => s.retrieved_at },
        { key: "rep", label: "Total reported by source", numeric: true, render: (s) => (s.reported_total == null ? "not reported" : fmt(s.reported_total)) }, { key: "n", label: "Records retrieved", numeric: true, render: (s) => fmt(s.records_retrieved) }], rows: d.flow.identification.sources }),
      note(d.flow.honesty_statement), flowSlot),
    panel({ title: "Licences and attribution", method: "curated specification" },
      h("ul", {}, ["openalex_acknowledgement", "eric_acknowledgement", "software_acknowledgement"].map((k) => h("li", {}, attribution(k)))),
      h("p", {}, "Abstract text is shown only as an attributed excerpt (or in full when the source reports an open licence) with a link to the source. EDUINTEL offers no bulk abstract download. Licences for EDUINTEL's own code and derived data have not been declared in this repository at the time of this build; the project lead decides."),
      h("p", {}, "Retractions, takedowns and corrections: ", external(ISSUES_URL, "open an issue"), " with the label ", h("code", {}, "correction"), ", ", h("code", {}, "takedown"), " or ", h("code", {}, "privacy"), ". See the ", link("#/privacy", "privacy notice"), ".")),
    ...d.resources.groups.map((g) => panel({ title: g.title, level: 2, method: "curated specification", id: `res-${g.id}` },
      h("ul", { class: "resources" }, g.items.map((i) => h("li", {}, safeUrl(i.url) ? external(i.url, i.title) : i.title, " ", h("span", { class: "badge badge--outline" }, humanize(i.kind)),
        h("br"), i.description, i.doi ? [" DOI: ", external(`https://doi.org/${i.doi}`, i.doi), "."] : null, i.licence ? ` Licence: ${i.licence}.` : "", h("span", { class: "caption" }, ` Link checked ${i.verified}.`)))))),
    panel({ title: "Retracted works excluded", method: methodLabel(d.env.retracted), caption: d.retracted.caption },
      h("p", {}, `${fmt(d.retracted.n_retracted)} retracted works were excluded and are listed here, not analysed.`),
      d.retracted.records.length ? table({ caption: "Retracted works (excluded)", columns: [{ key: "title", label: "Title", th: true }, { key: "year", label: "Year", render: (r) => r.year ?? "n/a" }, { key: "venue", label: "Venue", render: (r) => r.venue ?? "not reported" },
        { key: "doi", label: "Link", render: (r) => external(r.doi ? `https://doi.org/${r.doi}` : r.url, r.doi ?? "source record") }, { key: "c", label: "Cited by (at snapshot)", numeric: true, render: (r) => (r.cited_by_count == null ? "n/a" : fmt(r.cited_by_count)) }], rows: d.retracted.records }) : null));
}
function kv(k, v) { return h("div", { class: "kv" }, h("dt", {}, k), h("dd", {}, v)); }
