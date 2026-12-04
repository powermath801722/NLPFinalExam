// Boot, nav, footer and view rendering. No inline scripts, no analytics, no storage of user text.
import { h, link, external, note, announce, resetTableNames } from "./dom.js";
import { loadJSON, DataError, USE_FIXTURES } from "./data.js";
import { SECTIONS, setTaxonomy, setAttribution, attribution, ISSUES_URL, NOT_A_REVIEW } from "./labels.js";
import { startRouter, href } from "./router.js";
import { setSnapshot } from "./chartbridge.js";

const main = document.getElementById("main");
const ctx = { buildInfo: null, taxonomy: null };
let first = true;

function buildNav() {
  const nav = document.getElementById("site-nav");
  const groups = [...new Set(SECTIONS.map((s) => s.group))];
  nav.replaceChildren(h("ul", { class: "nav-list" }, groups.map((g) =>
    h("li", { class: "nav-group" }, h("p", { class: "nav-group__title" }, g),
      h("ul", {}, SECTIONS.filter((s) => s.group === g).map((s) =>
        h("li", {}, h("a", { href: href(s.path), "data-path": s.path }, h("span", { class: "nav-n", "aria-hidden": "true" }, `${s.n}`), h("span", {}, s.title)))))))));
  const toggle = document.getElementById("menu-toggle");
  toggle.hidden = false;
  document.documentElement.classList.add("js");
  const set = (open) => { toggle.setAttribute("aria-expanded", String(open)); nav.classList.toggle("is-open", open); };
  set(false);
  toggle.addEventListener("click", () => set(toggle.getAttribute("aria-expanded") !== "true"));
  nav.addEventListener("click", (e) => { if (e.target.closest("a")) set(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") { set(false); toggle.focus(); } });
}

function buildFooter() {
  const p = ctx.buildInfo?.provenance;
  document.getElementById("site-footer").replaceChildren(
    h("p", { class: "footer-line" },
      h("strong", {}, "Data snapshot: "), p ? p.snapshot_date : "not available", " · ",
      h("strong", {}, "Pipeline version: "), p ? p.pipeline_version : "not available",
      USE_FIXTURES ? h("strong", { class: "dev-flag" }, " · DEVELOPMENT FIXTURES, NOT RESEARCH DATA") : null),
    h("p", {}, attribution("footer_short")),
    h("p", {}, NOT_A_REVIEW),
    h("p", { class: "footer-links" },
      link("#/resources", "Resources"), " · ", link("#/privacy", "Privacy notice"), " · ",
      external(ISSUES_URL, "Report a problem (GitHub issues)"), " · ",
      "Code and derived data licences: see Resources. No analytics or cookies."));
}

function setActive(path) {
  for (const a of document.querySelectorAll("#site-nav a, .header-links a")) {
    const p = a.dataset.path ?? a.getAttribute("href").replace(/^#/, "");
    if (p === path) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
}

function errorPanel(err, retry) {
  const e = err instanceof DataError ? err : null;
  return h("section", { class: "panel" },
    h("h1", {}, "This page could not be shown"),
    note(e ? err.message : "Something went wrong while building this page. Please try again.", "error"),
    !e || e.kind !== "stale" ? h("p", {}, h("button", { type: "button", class: "btn", onClick: retry }, "Try again")) :
      h("p", {}, h("button", { type: "button", class: "btn", onClick: () => location.reload() }, "Reload the page")),
    h("p", {}, link("#/", "Go to the dashboard"), " or ", link("#/resources", "Resources"), "."),
    e && USE_FIXTURES ? h("p", { class: "caption" }, `Requested: ${e.url}`) : null);
}

async function render(route, isCurrent) {
  main.setAttribute("aria-busy", "true");
  resetTableNames();
  let node, title, navPath = route.path;
  try {
    if (route.kind === "section") {
      main.replaceChildren(h("p", { class: "loading", role: "status" }, `Loading ${route.section.title}…`));
      const mod = await import(`./views/${route.section.module}.js`);
      node = await mod.render(route, { ...ctx, section: route.section });
    } else if (route.kind === "record") {
      main.replaceChildren(h("p", { class: "loading", role: "status" }, "Loading record…"));
      node = await (await import("./views/record.js")).render(route, ctx);
      navPath = "/explorer";
    } else if (route.kind === "privacy") {
      node = (await import("./views/static.js")).privacy(ctx);
    } else {
      node = (await import("./views/static.js")).notFound(route);
    }
  } catch (err) {
    if (!isCurrent()) return;
    console.error(err);
    node = errorPanel(err, () => render(route, isCurrent));
  }
  if (!isCurrent()) return;
  main.replaceChildren(node);
  main.removeAttribute("aria-busy");
  setActive(navPath);
  const h1 = main.querySelector("h1");
  if (h1) {
    document.title = `${h1.textContent} · EDUINTEL`;
    if (!first) {
      h1.setAttribute("tabindex", "-1");
      h1.focus({ preventScroll: true });
      window.scrollTo({ top: 0 });
      announce(`${h1.textContent} loaded`);
    }
  }
  first = false;
}

async function boot() {
  buildNav();
  try {
    const [bi, tx] = await Promise.all([loadJSON("build_info"), loadJSON("taxonomy")]);
    ctx.buildInfo = bi; ctx.taxonomy = tx.data;
    setTaxonomy(tx.data);
    setSnapshot(bi.provenance.snapshot_date);
    // Attribution strings (resources.json). Not fatal: the footer then says the text is unavailable.
    try { setAttribution((await loadJSON("resources")).data); } catch (e) { console.warn("resources.json not loaded; attribution strings unavailable", e); }
  } catch (e) {
    console.error(e);
    buildFooter();
    main.replaceChildren(errorPanel(e, () => location.reload()));
    document.title = "Data not available · EDUINTEL";
    return;
  }
  buildFooter();
  // Skip link: "#main" is not a route, so move focus by hand.
  document.getElementById("skip-link").addEventListener("click", (e) => { e.preventDefault(); main.focus(); main.scrollIntoView(); });
  const run = startRouter(render);
  await run();
}

boot();
