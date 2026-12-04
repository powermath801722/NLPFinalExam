// 2. Research Explorer: search + filters over records_index only (shards load only when a record is opened).
import { h, fmt, announce, panel, note, uid, humanize } from "../dom.js";
import { loadIndex } from "../data.js";
import { replaceQuery } from "../router.js";
import { catName, designName, popName, taxonomy, NOT_A_REVIEW, entName } from "../labels.js";
import { recordList, sourceName } from "./shared.js";

const PAGE = 25;
const KEYS = ["q", "from", "to", "cat", "design", "source", "type", "pop", "sort", "page"];

export async function render(route, ctx) {
  const index = await loadIndex();
  const items = index.items;
  const tx = taxonomy();
  const years = items.map((r) => r.year).filter(Number.isFinite);
  const yMin = Math.min(...years), yMax = Math.max(...years);
  const state = Object.fromEntries(KEYS.map((k) => [k, route.params.get(k) ?? ""]));
  const haystack = new Map(items.map((r) => [r.record_id, [r.title, r.venue, r.type, designName(r.design), ...r.categories.map((c) => catName(c.id)), ...r.entities.map(entName)].filter(Boolean).join(" ").toLowerCase()]));

  const results = h("div", { id: "results" });
  const count = h("p", { class: "count-line" });
  const pager = h("nav", { class: "pager", "aria-label": "Result pages" });

  const field = (label, control, hint) => { const id = uid("f"); control.id = id; return h("div", { class: "field" }, h("label", { for: id }, label), control, hint ? h("span", { class: "hint", id: `${id}-hint` }, hint) : null); };
  const select = (key, options, anyLabel) => {
    const s = h("select", { name: key }, h("option", { value: "" }, anyLabel), options.map(([v, l]) => h("option", { value: v, selected: state[key] === v ? true : null }, l)));
    s.addEventListener("change", () => { state[key] = s.value; state.page = ""; apply(); });
    return s;
  };
  const num = (key, ph) => { const i = h("input", { type: "number", name: key, inputmode: "numeric", min: yMin, max: yMax, value: state[key], placeholder: ph }); i.addEventListener("input", () => { state[key] = i.value; state.page = ""; apply(); }); return i; };

  const q = h("input", { type: "search", name: "q", value: state.q, autocomplete: "off", spellcheck: "false" });
  let timer;
  q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { state.q = q.value; state.page = ""; apply(); }, 200); });
  const distinct = (f) => [...new Set(items.flatMap(f))].filter(Boolean).sort();
  const catsPresent = new Set(items.flatMap((r) => r.categories.map((c) => c.id)));
  const sortSel = h("select", { name: "sort" }, [["newest", "Year, newest first"], ["oldest", "Year, oldest first"], ["title", "Title A to Z"]].map(([v, l]) => h("option", { value: v, selected: (state.sort || "newest") === v ? true : null }, l)));
  sortSel.addEventListener("change", () => { state.sort = sortSel.value; state.page = ""; apply(); });
  const reset = h("button", { type: "button", class: "btn btn--secondary" }, "Reset filters");

  const form = h("form", { class: "filters", role: "search", "aria-label": "Search and filter records" }, h("fieldset", {},
    h("legend", {}, "Search and filter"),
    h("div", { class: "filters__grid" },
      field("Search title, venue, topic or entity", q, "Matches all words you type."),
      field(`Year from (${yMin} to ${yMax})`, num("from", String(yMin))),
      field("Year to", num("to", String(yMax))),
      field("Topic (category)", select("cat", (tx.categories ?? []).filter((c) => catsPresent.has(c.id)).map((c) => [c.id, c.name]), "All topics")),
      field("Study design", select("design", distinct((r) => [r.design]).map((d) => [d, d === "unclassified" ? "Unclassified" : designName(d)]), "All designs")),
      field("Population", select("pop", (tx.populations ?? []).map((p) => [p.id, p.display]), "All populations")),
      field("Source", select("source", distinct((r) => r.sources).map((s) => [s, sourceName(s)]), "All sources")),
      field("Publication type", select("type", distinct((r) => [r.type]).map((t) => [t, humanize(t)]), "All types")),
      field("Sort by", sortSel)),
    h("p", {}, reset)));
  form.addEventListener("submit", (e) => e.preventDefault());
  reset.addEventListener("click", () => { for (const k of KEYS) state[k] = ""; q.value = ""; form.querySelectorAll("select").forEach((s) => { s.value = s.name === "sort" ? "newest" : ""; }); form.querySelectorAll("input[type=number]").forEach((i) => { i.value = ""; }); apply(true); q.focus(); });

  function matches(r) {
    if (state.q) { const hay = haystack.get(r.record_id); if (!state.q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w))) return false; }
    if (state.from && r.year < Number(state.from)) return false;
    if (state.to && r.year > Number(state.to)) return false;
    if (state.cat && !r.categories.some((c) => c.id === state.cat)) return false;
    if (state.design && r.design !== state.design) return false;
    if (state.pop && !r.populations.includes(state.pop)) return false;
    if (state.source && !r.sources.includes(state.source)) return false;
    if (state.type && r.type !== state.type) return false;
    return true;
  }
  const sorters = { newest: (a, b) => b.year - a.year || a.title.localeCompare(b.title), oldest: (a, b) => a.year - b.year || a.title.localeCompare(b.title), title: (a, b) => a.title.localeCompare(b.title) };

  function apply(silent) {
    const hit = items.filter(matches).sort(sorters[state.sort || "newest"] ?? sorters.newest);
    const pages = Math.max(1, Math.ceil(hit.length / PAGE));
    const page = Math.min(pages, Math.max(1, Number(state.page) || 1));
    const msg = `${fmt(hit.length)} of ${fmt(items.length)} records match`;
    count.textContent = msg + (pages > 1 ? ` (page ${page} of ${pages})` : "");
    if (!silent) announce(msg);
    results.replaceChildren(hit.length ? recordList(hit.slice((page - 1) * PAGE, page * PAGE)) : note("No records match these filters. Try removing a filter or a search word."));
    pager.replaceChildren(...(pages > 1 ? [
      h("button", { type: "button", class: "btn btn--secondary", disabled: page <= 1 ? true : null, onClick: () => go(page - 1) }, "Previous page"),
      h("span", { class: "pager__pos" }, `Page ${page} of ${pages}`),
      h("button", { type: "button", class: "btn btn--secondary", disabled: page >= pages ? true : null, onClick: () => go(page + 1) }, "Next page")] : []));
    replaceQuery("/explorer", Object.fromEntries(KEYS.map((k) => [k, k === "sort" && state[k] === "newest" ? "" : k === "page" && page === 1 ? "" : (k === "page" ? page : state[k])])));
  }
  function go(p) { state.page = String(p); apply(true); document.getElementById("results").scrollIntoView(); results.setAttribute("tabindex", "-1"); results.focus({ preventScroll: true }); }

  const view = h("div", { class: "view" },
    h("h1", {}, "Research Explorer"),
    h("p", { class: "lede" }, "Search and filter the records in this corpus. Filters use only the lightweight records index; a record's abstract excerpt and labels load when you open it."),
    form,
    panel({ title: "Results", method: "source metadata + rule-based classifier labels", caption: `Study design and topic labels are EDUINTEL's own (rule-based, from titles and abstracts). ${NOT_A_REVIEW}` },
      count, results, pager));
  apply(true);
  return view;
}
