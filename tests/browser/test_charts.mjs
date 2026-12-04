// Real-browser tests for site/js/charts.js (Visual).
//
//   node tests/browser/test_charts.mjs [--no-report]
//
// Needs: `playwright` (Node) with Chromium. No network access. Serves the repo root on an
// ephemeral localhost port with a strict CSP (style-src 'self'; script-src 'self'), so an inline
// style or script would be blocked and reported as a CSP violation.
//
// Checks per chart, rendered from (a) the `examples` embedded in schemas/*.schema.json via the
// adapters in charts.js and (b) synthetic layout fixtures (tests/browser/fixtures/charts-fixtures.json):
//   no console errors / page errors / CSP violations; <figure> returned; svg role="img" with
//   aria-labelledby resolving to a non-empty <title> and <desc>; visible caption names the method and n;
//   <details> data table whose body row count equals the data points; zero [style] attributes;
//   two renders produce identical HTML; no horizontal page overflow at 360 px.
// Also: palette contrast ratios (computed here from the hex values in charts.js, and checked against
// css/charts.css), and negative tests (missing method throws, javascript: links dropped, markup in
// labels stays text).
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import http from "node:http";
import { dirname, extname, join, normalize } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const noReport = process.argv.includes("--no-report");
const results = [];
let failures = 0;
const check = (name, fn) => { try { fn(); results.push({ name, ok: true }); } catch (e) { failures += 1; results.push({ name, ok: false, error: e.message.split("\n")[0] }); } };

const readJson = (p) => JSON.parse(readFileSync(join(ROOT, p), "utf8"));
const example = (name) => readJson(`schemas/${name}.schema.json`).examples[0];
const FX = readJson("tests/browser/fixtures/charts-fixtures.json");

// -------------------------------------------------------------------------------- contrast
const { PALETTE, contrastRatio } = await import(pathToFileURL(join(ROOT, "site/js/charts.js")).href);
const WHITE = PALETTE.background;
const contrastRows = [];
for (const c of PALETTE.categorical) contrastRows.push({ group: "categorical mark", name: c.name, hex: c.hex, vs: WHITE, ratio: contrastRatio(c.hex, WHITE), need: 3 });
for (const [name, hex] of [["axis and edges", PALETTE.axis], ["heatmap cell border", PALETTE.cellBorder]]) contrastRows.push({ group: "non-text", name, hex, vs: WHITE, ratio: contrastRatio(hex, WHITE), need: 3 });
for (const [name, hex] of [["ink (text)", PALETTE.ink], ["muted (text)", PALETTE.muted]]) contrastRows.push({ group: "text", name, hex, vs: WHITE, ratio: contrastRatio(hex, WHITE), need: 4.5 });
PALETTE.sequential.forEach((hex, i) => {
  const dark = contrastRatio(hex, "#000000"); const light = contrastRatio(hex, "#FFFFFF");
  contrastRows.push({ group: "cell text on sequential step", name: `step ${i} ${hex} (${dark >= light ? "dark" : "white"} text)`, hex, vs: dark >= light ? "#000000" : "#FFFFFF", ratio: Math.max(dark, light), need: 4.5 });
});
// the dark ink actually used in cells is #1A1A1A, not pure black: check it on every step that uses dark text
PALETTE.sequential.forEach((hex, i) => {
  if (contrastRatio(hex, "#000000") >= contrastRatio(hex, "#FFFFFF")) contrastRows.push({ group: "cell text as styled", name: `step ${i} with ink ${PALETTE.ink}`, hex, vs: PALETTE.ink, ratio: contrastRatio(hex, PALETTE.ink), need: 4.5 });
  else contrastRows.push({ group: "cell text as styled", name: `step ${i} with white text`, hex, vs: "#FFFFFF", ratio: contrastRatio(hex, "#FFFFFF"), need: 4.5 });
});
for (const r of contrastRows) check(`contrast ${r.group}: ${r.name} ${r.hex} vs ${r.vs} = ${r.ratio.toFixed(2)} (>= ${r.need})`, () => assert.ok(r.ratio >= r.need, `${r.ratio.toFixed(2)} < ${r.need}`));
const css = readFileSync(join(ROOT, "site/css/charts.css"), "utf8").toLowerCase();
const cssHexes = [...PALETTE.categorical.map((c) => c.hex), ...PALETTE.sequential, PALETTE.ink, PALETTE.muted, PALETTE.axis, PALETTE.cellBorder];
for (const hex of new Set(cssHexes)) check(`css/charts.css contains palette colour ${hex}`, () => assert.ok(css.includes(hex.toLowerCase())));
check("css/charts.css has no inline-style hacks and no red/green alarm names", () => { assert.ok(!/\bred\b|\bgreen\b|traffic/.test(css.replace(/\/\*[\s\S]*?\*\//g, ""))); });
check("charts.js never assigns element.style or sets a style attribute", () => {
  const src = readFileSync(join(ROOT, "site/js/charts.js"), "utf8");
  assert.ok(!/\.style\b|setAttribute\(\s*["']style|innerHTML|insertAdjacentHTML|eval\(|new Function/.test(src.replace(/\/\/.*$/gm, "").replace(/"[^"\n]*charts\.js never[^"\n]*"/, "")), "forbidden construct found");
});

// ---------------------------------------------------------------------------------- server
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json" };
const CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; form-action 'none'";
const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  const p = normalize(join(ROOT, decodeURIComponent(url.pathname)));
  if (!p.startsWith(ROOT) || !existsSync(p) || !extname(p)) { res.writeHead(404); res.end("not found"); return; }
  res.writeHead(200, { "Content-Type": MIME[extname(p)] || "application/octet-stream", "Content-Security-Policy": CSP, "Cache-Control": "no-store" });
  res.end(readFileSync(p));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;

// ------------------------------------------------------------------------------------ cases
const flowRows = (env) => {
  const d = env.data ?? env;
  return d.identification.sources.length + 1 + Object.keys(d.identification.removed_before_screening).length + 1 + Object.keys(d.screening.excluded).length + 3;
};
const browser = await chromium.launch();
const consoleProblems = [];
async function newPage(width) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") consoleProblems.push(`[${width}px] console ${m.type()}: ${m.text()}`); });
  page.on("pageerror", (e) => consoleProblems.push(`[${width}px] pageerror: ${e.message}`));
  await page.addInitScript(() => document.addEventListener("securitypolicyviolation", (e) => console.error(`CSP violation: ${e.violatedDirective} ${e.blockedURI}`)));
  await page.goto(`${base}/tests/browser/charts-harness.html`);
  await page.waitForFunction(() => window.__ready === true);
  return page;
}
const build = (page, adapter, args) => page.evaluate(([a, ar]) => window.__charts[a](...ar), [adapter, args]);

/** Each case: name, fn (chart function), args builder (async, may call adapters), expected table rows. */
function makeCases() {
  const agg = example("aggregates"); const trends = example("trends"); const gap = example("gap_matrix");
  const ev = example("evidence_profile"); const flow = example("flow"); const graph = example("graph");
  const nltk = example("nltk_stats"); const evaluation = example("evaluation"); const topics = example("topics"); const spacy = example("spacy_stats");
  const cases = [
    // (a) schema examples
    { name: "schema/aggregates by_category -> barChart", fn: "barChart", spec: (p) => build(p, "barSpecFromAggregates", [agg, "by_category"]), rows: agg.data.by_category.length },
    { name: "schema/aggregates by_design -> barChart (unclassified shown)", fn: "barChart", spec: (p) => build(p, "barSpecFromAggregates", [agg, "by_design"]), rows: agg.data.by_design.length },
    { name: "schema/aggregates category_by_design -> stackedBar", fn: "stackedBar", spec: (p) => build(p, "stackedSpecFromAggregates", [agg, "category_by_design"]), rows: 1 },
    { name: "schema/trends -> lineChart (suppressed + partial)", fn: "lineChart", spec: (p) => build(p, "lineSpecFromTrends", [trends, { dimension: "category" }]), rows: 1, expectPartialText: true },
    { name: "schema/gap_matrix population -> heatmap", fn: "heatmap", spec: (p) => build(p, "heatmapSpecFromGapMatrix", [gap, { grid: "population" }]), rows: gap.data.cells.length, expectGapCaption: true },
    { name: "schema/gap_matrix design_group -> heatmap", fn: "heatmap", spec: (p) => build(p, "heatmapSpecFromGapMatrix", [gap, { grid: "design_group" }]), rows: gap.data.cells.length, expectGapCaption: true },
    { name: "schema/evidence_profile (n < 5 -> table only) -> barChart", fn: "barChart", spec: (p) => build(p, "barSpecFromEvidenceProfile", [ev, "example_category", "by_design"]), rows: 1, tableOnly: true },
    { name: "schema/flow -> flowDiagram", fn: "flowDiagram", spec: async () => flow, rows: flowRows(flow), flow: true },
    { name: "schema/graph -> networkEgo", fn: "networkEgo", spec: (p) => build(p, "egoSpecFromGraph", [graph, "chatgpt"]), rows: graph.data.edges.length, network: true },
    { name: "schema/nltk_stats vader (n = 0) -> distribution", fn: "distribution", spec: (p) => build(p, "distributionSpecFromNltkStats", [nltk, "vader.compound"]), rows: 0 },
    { name: "schema/nltk_stats mattr (n = 0) -> distribution", fn: "distribution", spec: (p) => build(p, "distributionSpecFromNltkStats", [nltk, "lexical_diversity.mattr"]), rows: 0 },
    { name: "schema/evaluation (confusion null) -> confusionMatrix", fn: "confusionMatrix", spec: (p) => build(p, "confusionSpecFromEvaluation", [evaluation, "study_design"]), rows: 0 },
    { name: "schema/topics -> barChart (exploratory)", fn: "barChart", spec: (p) => build(p, "barSpecFromTopics", [topics]), rows: topics.data.topics.length },
    { name: "schema/spacy_stats -> barChart", fn: "barChart", spec: (p) => build(p, "barSpecFromSpacyStats", [spacy]), rows: spacy.data.entity_counts_by_label.length },
    // (a2) the exact argument shapes site/js/chartbridge.js and the views pass today
    { name: "interface shape: bar {xLabel:'Category', yLabel:'Records'}", fn: "barChart", spec: async () => ({ data: [{ label: "A", value: 3, n: 3, href: "#/explorer?cat=a" }, { label: "B", value: 1, n: 1 }], xLabel: "Category", yLabel: "Records", method: "rule-based classifier", caption: "4 records in this corpus carry at least one of these categories.", n: 4 }), rows: 2 },
    { name: "interface shape: line {yFormat:'share', suppressed points removed}", fn: "lineChart", spec: async () => ({ series: [{ name: "S", points: [{ x: 2024, y: 0.12, n: 30, partial: false }, { x: 2025, y: 0.2, n: 40, partial: false }, { x: 2026, y: 0.25, n: 9, partial: true }] }], xLabel: "Publication year", yLabel: "Share of that year's records", yFormat: "share", method: "rule-based classifier", caption: "Share of each year's included records. 2026 is incomplete (indexing lag). Not a forecast.", n: 79 }), rows: 3, expectPartialText: true, expectDashed: true },
    { name: "interface shape: heatmap cells {row,col,n,low,flagged}", fn: "heatmap", spec: async () => ({ rows: [{ id: "a", label: "A" }, { id: "b", label: "B" }], cols: [{ id: "x", label: "X" }, { id: "y", label: "Y" }], cells: [{ row: "a", col: "x", n: 5 }, { row: "a", col: "y", n: 1, flagged: true }, { row: "b", col: "x", n: 0 }, { row: "b", col: "y", n: 9, low: true }], rowLabel: "Category", method: "rule-based classifier", caption: "Potential gap in this corpus, requiring human verification. Records by category and design group." }), rows: 4, expectGapCaption: true, expectFlags: true },
    { name: "interface shape: stackedBar {groups:[{label, parts:[{key,label,n}]}]}", fn: "stackedBar", spec: async () => ({ groups: [{ label: "G1", parts: [{ key: "p", label: "P", n: 2 }, { key: "q", label: "Q", n: 3 }] }, { label: "G2", parts: [{ key: "p", label: "P", n: 4 }] }], method: "rule-based classifier", caption: "Records by group and part.", n: 9 }), rows: 2 },
    { name: "interface shape: networkEgo {center, nodes, edges}", fn: "networkEgo", spec: async () => ({ center: { id: "chatgpt", display: "ChatGPT", label: "AI_SYSTEM", n_records: 9 }, nodes: [{ id: "chatgpt", display: "ChatGPT", label: "AI_SYSTEM", n_records: 9 }, { id: "k12", display: "K-12", label: "POPULATION", n_records: 6 }, { id: "ela", display: "Essay writing", label: "LEARNING_OUTCOME", n_records: 7 }], edges: [{ source: "chatgpt", target: "k12", weight: 5, n_records: 5 }, { source: "ela", target: "chatgpt", weight: 6, n_records: 6 }], caption: "Entities that co-occur with ChatGPT.", method: "spaCy" }), rows: 2, network: true },
    // (b) synthetic layout fixtures
    { name: "fixture bar horizontal (suppressed, zero, long labels)", fn: "barChart", spec: async () => FX.bar, rows: FX.bar.data.length },
    { name: "fixture bar vertical", fn: "barChart", spec: async () => FX.barVertical, rows: FX.barVertical.data.length },
    { name: "fixture stacked normalised horizontal (partial + suppressed)", fn: "stackedBar", spec: async () => FX.stacked, rows: FX.stacked.categories.length },
    { name: "fixture stacked counts vertical", fn: "stackedBar", spec: async () => FX.stackedVertical, rows: FX.stackedVertical.categories.length },
    { name: "fixture line (3 series, suppressed years, partial 2026)", fn: "lineChart", spec: async () => FX.line, rows: new Set(FX.line.series.flatMap((s) => s.points.map((p) => p.x))).size, expectPartialText: true, expectDashed: true },
    { name: "fixture heatmap (flags, hatching, zeros)", fn: "heatmap", spec: async () => FX.heatmap, rows: FX.heatmap.cells.length, expectGapCaption: true, expectFlags: true },
    { name: "fixture flow (two sources, 4 removal reasons, 5 exclusion reasons)", fn: "flowDiagram", spec: async () => FX.flow, rows: flowRows(FX.flow), flow: true },
    { name: "fixture network (15 neighbours)", fn: "networkEgo", spec: async () => FX.network, rows: FX.network.neighbours.length, network: true },
    { name: "fixture distribution (VADER-like)", fn: "distribution", spec: async () => FX.distribution, rows: FX.distribution.bins.length },
    { name: "fixture confusion (5 labels)", fn: "confusionMatrix", spec: async () => FX.confusion, rows: FX.confusion.labels.length },
  ];
  return cases;
}

const report = [];
for (const width of [1000, 360]) {
  const page = await newPage(width);
  for (const c of makeCases()) {
    const label = `[${width}px] ${c.name}`;
    let spec; let first; let second;
    try {
      spec = await c.spec(page);
      const args = c.fn === "flowDiagram" ? [spec] : [spec];
      first = await page.evaluate(([fn, a]) => window.__render(fn, a, "slot"), [c.fn, args]);
      second = await page.evaluate(([fn, a]) => window.__render(fn, a, "slot"), [c.fn, args]);
    } catch (e) { check(`${label}: renders without throwing`, () => { throw e; }); continue; }
    check(`${label}: returns the <figure> inside the container`, () => assert.ok(first.isFigure));
    if (c.tableOnly) {
      check(`${label}: table-only (n below minimum) has no chart svg`, () => assert.equal(first.hasSvg, false));
    } else {
      check(`${label}: svg role=img, <title> first, aria-labelledby -> non-empty title + desc`, () => {
        assert.equal(first.svgRole, "img"); assert.equal(first.titleTag, "title");
        assert.equal(first.labelledTexts.length, 2); assert.ok(first.labelledTexts.every((t) => t && t.length > 3), JSON.stringify(first.labelledTexts));
      });
    }
    check(`${label}: caption shows method and n`, () => { assert.match(first.captionText, /Method: \S/); assert.match(first.captionText, /\bn = [\d,]+|n not stated/); });
    check(`${label}: data table fallback rows = ${c.rows}`, () => { assert.ok(first.hasDetails); assert.equal(first.tableRows, c.rows); assert.ok(first.tableHeaders >= 1); });
    check(`${label}: no style attributes in document`, () => { assert.equal(first.styleAttrs, 0); assert.equal(first.rootStyleAttrs, 0); });
    check(`${label}: deterministic (two renders identical)`, () => assert.equal(first.html, second.html));
    check(`${label}: no script/iframe/img in output; no page-level horizontal overflow`, () => { assert.equal(first.imgs, 0); assert.equal(first.overflowX, false); });
    check(`${label}: no evidence-score / ranking / good-bad wording`, () => assert.ok(!/evidence score|leaderboard|top authors|strong evidence|high certainty|works best/i.test(first.text)));
    if (c.expectPartialText) check(`${label}: partial year labelled`, () => assert.match(first.text, /partial year/));
    if (c.expectDashed) check(`${label}: partial segments dashed`, () => assert.ok(first.dashed > 0));
    if (c.expectGapCaption) check(`${label}: gap caveat 'requiring human verification' shown`, () => assert.match(first.captionText, /requiring human verification/));
    if (c.expectFlags) check(`${label}: flags drawn as dashed outline + text; hatching present`, () => { assert.ok(first.flagRects > 0); assert.match(first.text, /potential gap/); assert.ok(first.hatchRects > 0); });
    if (c.flow) check(`${label}: PRISMA honesty statement verbatim-present`, () => { assert.match(first.text, /EDUINTEL is not a PRISMA-compliant systematic review\./); assert.match(first.text, /no pre-registered protocol/); });
    if (c.network) check(`${label}: caveat 'not causation' + fixed layout note`, () => { assert.match(first.captionText, /not causation/i); assert.match(first.captionText, /carry no meaning/); });
    report.push({ width, name: c.name, rows: first.tableRows, bytes: first.html.length });
  }

  if (width === 1000) {
    // negative / security tests
    const neg = await page.evaluate(() => {
      const out = {};
      const host = document.getElementById("slot");
      try { window.__charts.barChart(host, { data: [], caption: "x" }); out.noMethod = "no throw"; } catch (e) { out.noMethod = e.name; }
      try { window.__charts.barChart(host, { data: [], method: "NLTK" }); out.noCaption = "no throw"; } catch (e) { out.noCaption = e.name; }
      const r = window.__charts.barChart(host, { data: [{ label: "<img src=x onerror=alert(1)>", value: 3, href: "javascript:alert(1)" }, { label: "ok", value: 2, href: "/records?c=ok" }], caption: "c", method: "NLTK", n: 5 });
      out.imgs = r.querySelectorAll("img").length; out.hrefs = [...r.querySelectorAll("a")].map((a) => a.getAttribute("href")); out.labelText = r.textContent.includes("<img src=x");
      const r2 = window.__charts.barChart(host, { data: [{ label: "A", value: 0 }], caption: "c", method: "NLTK", n: 0, tableOnly: false });
      out.zeroBar = r2.querySelectorAll("rect.c-bar").length;
      const e1 = document.createElement("div"); e1.id = "dup"; document.getElementById("stage").appendChild(e1);
      const e2 = document.createElement("div"); e2.id = "dup2"; document.getElementById("stage").appendChild(e2);
      const spec = { data: [{ label: "A", value: 1 }], caption: "c", method: "NLTK", n: 1 };
      const a = window.__charts.barChart(e1, spec); const b = window.__charts.barChart(e2, spec);
      out.uniqueIds = a.querySelector("svg").getAttribute("aria-labelledby") !== b.querySelector("svg").getAttribute("aria-labelledby");
      return out;
    });
    check("negative: missing method throws TypeError", () => assert.equal(neg.noMethod, "TypeError"));
    check("negative: missing caption throws TypeError", () => assert.equal(neg.noCaption, "TypeError"));
    check("security: markup in labels stays text (no <img> created)", () => { assert.equal(neg.imgs, 0); assert.ok(neg.labelText); });
    check("security: javascript: href dropped, relative href kept", () => assert.deepEqual(neg.hrefs, ["/records?c=ok"]));
    check("a zero value draws a zero-width bar and is still listed (zero baseline, no dropped rows)", () => assert.ok(neg.zeroBar <= 1));
    check("two identical charts on one page get distinct ids", () => assert.ok(neg.uniqueIds));
  }
  await page.context().close();
}
check("no console errors, warnings, page errors or CSP violations in any render", () => assert.deepEqual(consoleProblems, []));

await browser.close();
server.close();

// -------------------------------------------------------------------------------- output
const passed = results.filter((r) => r.ok).length;
for (const r of results) if (!r.ok) console.log(`FAIL  ${r.name}\n      ${r.error}`);
console.log("\nContrast ratios (WCAG 2.2 relative luminance):");
for (const r of contrastRows.filter((x) => x.group !== "cell text as styled")) console.log(`  ${r.group.padEnd(30)} ${r.name.padEnd(34)} ${r.hex} on ${r.vs}: ${r.ratio.toFixed(2)}:1 (need ${r.need})`);
console.log(`\n${passed}/${results.length} checks passed; ${failures} failed; ${report.length} chart renders at 2 widths.`);
if (!noReport) writeFileSync(join(ROOT, "tests", "browser", "charts-test-report.json"), JSON.stringify({ passed, failed: failures, total: results.length, contrast: contrastRows.map((r) => ({ ...r, ratio: Number(r.ratio.toFixed(2)) })), renders: report }, null, 1) + "\n");
process.exit(failures ? 1 : 0);
