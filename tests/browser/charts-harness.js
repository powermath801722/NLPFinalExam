// Test hook: exposes the charts module and a render helper to Playwright (no inline script, CSP-safe).
import * as charts from "/site/js/charts.js";

window.__charts = charts;
window.__ready = true;

/** Render `fn` into a fresh container (or the one named by `slot`) and return diagnostics. */
window.__render = (fn, args, slot = "slot") => {
  let host = document.getElementById(slot);
  if (!host) {
    host = document.createElement("div");
    host.id = slot;
    host.className = "slot";
    document.getElementById("stage").appendChild(host);
  }
  const root = charts[fn](host, ...args);
  const svg = root.querySelector("svg");
  const ids = svg ? (svg.getAttribute("aria-labelledby") || "").split(/\s+/).filter(Boolean) : [];
  return {
    html: root.outerHTML,
    isFigure: root.tagName === "FIGURE" && host.contains(root),
    hasSvg: !!svg,
    svgRole: svg ? svg.getAttribute("role") : null,
    labelledTexts: ids.map((id) => { const e = document.getElementById(id); return e ? e.textContent.trim() : null; }),
    titleTag: svg ? svg.firstElementChild.tagName : null,
    captionText: root.querySelector("figcaption") ? root.querySelector("figcaption").textContent : "",
    hasDetails: !!root.querySelector("details > summary"),
    tableRows: root.querySelectorAll("details table tbody tr").length,
    tableHeaders: root.querySelectorAll("details table th[scope]").length,
    styleAttrs: document.querySelectorAll("[style]").length,
    rootStyleAttrs: root.querySelectorAll("[style]").length + (root.hasAttribute("style") ? 1 : 0),
    tableOnly: root.getAttribute("data-table-only") === "true",
    dashed: root.querySelectorAll(".c-dashed").length,
    hatchRects: root.querySelectorAll('rect[fill^="url(#"]').length,
    flagRects: root.querySelectorAll("rect.c-flag").length,
    anchors: [...root.querySelectorAll("a")].map((a) => a.getAttribute("href")),
    imgs: root.querySelectorAll("img, script, iframe").length,
    text: root.textContent,
    overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
  };
};
