// 13. Researcher & Institution Explorer (ADR-0005): institutions alphabetical and searchable, never ranked;
// author search returns records only; no per-person counts, profiles or rankings.
import { h, fmt, panel, note, table, uid, announce } from "../dom.js";
import { loadMany, loadIndex, loadData, methodLabel } from "../data.js";
import { recordList } from "./shared.js";

const PAGE = 25;
const collator = new Intl.Collator("en", { sensitivity: "base" });
/** Same normalisation as author_index.normalisation: NFKD, accents removed, casefolded, punctuation to single spaces. */
const norm = (s) => s.normalize("NFKD").replace(/\p{M}+/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

export async function render(route, ctx) {
  const d = await loadMany("institutions");
  const index = await loadIndex();
  const inst = d.institutions;
  const insts = [...inst.institutions].sort((a, b) => collator.compare(a.name, b.name) || a.ror.localeCompare(b.ror));
  const countries = [...inst.countries].sort((a, b) => collator.compare(a.name, b.name));

  // ---- institutions (alphabetical, searchable)
  const q = h("input", { type: "search", id: uid("iq"), autocomplete: "off" });
  const qLabel = h("label", { for: q.id }, "Search institution names");
  const instOut = h("div", {}), instCount = h("p", { class: "count-line" }), instRecords = h("div", { class: "subpanel", tabindex: "-1" });
  let page = 1;
  const drawInst = () => {
    const w = norm(q.value);
    const hit = insts.filter((i) => !w || norm(i.name).includes(w));
    const pages = Math.max(1, Math.ceil(hit.length / PAGE)); page = Math.min(page, pages);
    instCount.textContent = `${fmt(hit.length)} of ${fmt(insts.length)} institutions listed, alphabetical`;
    instOut.replaceChildren(hit.length ? table({ caption: `Institutions as reported in affiliations, alphabetical (page ${page} of ${pages})`,
      columns: [{ key: "name", label: "Institution", th: true }, { key: "cc", label: "Country code", render: (i) => i.country_code },
        { key: "n", label: "Records in this corpus", numeric: true, render: (i) => fmt(i.n_records) },
        { key: "a", label: "Records", render: (i) => h("button", { type: "button", class: "btn btn--link", onClick: () => showInst(i) }, `Show records`, h("span", { class: "sr-only" }, ` for ${i.name}`)) }],
      rows: hit.slice((page - 1) * PAGE, page * PAGE) }) : note("No institution name matches."),
      pages > 1 ? h("nav", { class: "pager", "aria-label": "Institution pages" },
        h("button", { type: "button", class: "btn btn--secondary", disabled: page <= 1 ? true : null, onClick: () => { page--; drawInst(); } }, "Previous page"), h("span", { class: "pager__pos" }, `Page ${page} of ${pages}`),
        h("button", { type: "button", class: "btn btn--secondary", disabled: page >= pages ? true : null, onClick: () => { page++; drawInst(); } }, "Next page")) : null);
  };
  const showInst = (i) => {
    const recs = i.record_ids.map((id) => index.byId.get(id)).filter(Boolean);
    instRecords.replaceChildren(h("h3", {}, `Records listing ${i.name} in their affiliations (${fmt(recs.length)})`), recs.length ? recordList(recs, { headingLevel: 4 }) : note("These records are not in the index."));
    instRecords.focus();
  };
  q.addEventListener("input", () => { page = 1; drawInst(); });
  drawInst();

  // ---- author search (records only)
  const aq = h("input", { type: "search", id: uid("aq"), autocomplete: "off", "aria-describedby": "author-hint" });
  const aOut = h("div", { id: "author-results" }), aStatus = h("p", { class: "count-line", role: "status" });
  let authors = null, loadingAuthors = null, timer;
  const ensureAuthors = () => (loadingAuthors ??= loadData("author_index").then((x) => (authors = x)));
  const runAuthor = async () => {
    const w = norm(aq.value);
    if (w.length < 2) { aStatus.textContent = ""; aOut.replaceChildren(); return; }
    try { await ensureAuthors(); } catch (e) { aOut.replaceChildren(note(e.message, "error")); loadingAuthors = null; return; }
    const ids = new Set();
    for (const e of authors.entries) if (e.key.includes(w)) e.record_ids.forEach((id) => ids.add(id));
    const recs = [...ids].map((id) => index.byId.get(id)).filter(Boolean).sort((a, b) => b.year - a.year || a.title.localeCompare(b.title));
    aStatus.textContent = `${fmt(recs.length)} records have a citation matching this text`;
    announce(aStatus.textContent);
    aOut.replaceChildren(recs.length ? recordList(recs.slice(0, 50)) : note("No record's citation matches. Try a surname, or part of a name."),
      recs.length > 50 ? note(`Showing the first 50 of ${fmt(recs.length)} records.`) : null);
  };
  aq.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(runAuthor, 250); });

  return h("div", { class: "view" },
    h("h1", {}, "Researcher & Institution Explorer"),
    h("p", { class: "lede" }, "Find records by institution or by an author's name. As in a library catalogue, a name search returns records; EDUINTEL does not count, rank or profile people or institutions."),
    panel({ title: "Search records by author name", method: methodLabel(d.env.institutions), caption: "Searches the names in record citations and returns the matching records. No author statistics are shown; there are no author pages. Author names are personal data (ADR-0005)." },
      h("div", { class: "field" }, h("label", { for: aq.id }, "Author name (surname or part of a name)"), aq, h("span", { id: "author-hint", class: "hint" }, "Type at least two characters. The author list loads when you start typing.")),
      aStatus, aOut),
    panel({ title: "Institutions", method: methodLabel(d.env.institutions), caption: inst.caption },
      note(`${inst.coverage_note} This list is alphabetical by design and is never ranked.`),
      h("div", { class: "field" }, qLabel, q), instCount, instOut, instRecords),
    panel({ title: "Countries", method: methodLabel(d.env.institutions), caption: "Countries as reported in affiliations, alphabetical. Counts describe records in this corpus, not research output of a country." },
      table({ caption: "Countries, alphabetical", columns: [{ key: "name", label: "Country", th: true }, { key: "country_code", label: "Code" }, { key: "n", label: "Records in this corpus", numeric: true, render: (c) => fmt(c.n_records) }], rows: countries })));
}
