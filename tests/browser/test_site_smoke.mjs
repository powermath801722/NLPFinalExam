// Playwright smoke test of every route at 1280 and 360 px (EDUINTEL front end).
//
//   node tests/browser/test_site_smoke.mjs [--real]      (default: ?fixtures=1; --real reads site/data/)
//
// Per route and width: renders, exactly one <h1>, no console errors / page errors / CSP violations / failed requests,
// no horizontal overflow (document wider than the viewport), landmarks present, and keyboard Tab reaches the skip link,
// the nav and main. Plus targeted checks (explorer filters, record view, labels, analyze page, no inline styles).
// Fixtures are development placeholders (tests/browser/fixtures/build_fixtures.py), not research data.
//
// No expected value is typed in: snapshot date, pipeline version, record count, evaluation n, attribution strings,
// the records opened in the record view, the gap cells inspected and the author-search query are all read from the
// JSON the page itself loads (site/data/ with --real, tests/browser/fixtures/data/ otherwise) or derived from it.
// Author names are never printed (assertion messages and logs use ids and counts only).
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { startServer } from "./serve.mjs";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const REAL = process.argv.includes("--real");
const Q = REAL ? "" : "?fixtures=1";

// ----------------------------------------------------------------------------- expectations read from the data
const DATA_DIR = join(dirname(fileURLToPath(import.meta.url)), REAL ? "../../site/data" : "fixtures/data");
const J = (name) => JSON.parse(readFileSync(join(DATA_DIR, `${name}.json`), "utf8"));
const fmtN = (n) => n.toLocaleString("en-US");
const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const BI = J("build_info").provenance;
const IDX = J("records_index").data;
const ROWS = IDX.records.map((r) => Object.fromEntries(IDX.columns.map((c, i) => [c, r[i]])));
const ROW = new Map(ROWS.map((r) => [r.record_id, r]));
const N = IDX.n_records;
assert.equal(ROWS.length, N, "records_index.n_records equals its row count");
assert.equal(J("aggregates").data.n_records, N, "aggregates.n_records equals records_index.n_records");
const ATTR = Object.fromEntries(J("resources").data.groups.find((g) => g.id === "licences_and_attribution").items.map((i) => [i.title.replace("Attribution text: ", ""), i.description]));
const squash = (t) => t.replace(/\s+/g, " ").trim();

/** One restricted-tier (excerpt) OpenAlex record with entities, cues and similar records; one open-tier record; one ERIC record. */
function pickRecords() {
  const out = { restricted: null, open: null, eric: null };
  const shardDir = join(DATA_DIR, "records");
  for (const f of readdirSync(shardDir).sort()) {
    for (const r of JSON.parse(readFileSync(join(shardDir, f), "utf8")).data.records) {
      const ad = r.abstract_display;
      if (!ad) continue;
      const eric = r.record_id.startsWith("ERIC:");
      if (eric && !out.eric) out.eric = r;
      if (!eric && ad.rights_tier === "open" && !out.open) out.open = r;
      if (!eric && ad.rights_tier === "restricted" && ad.is_excerpt && !out.restricted && r.doi && r.entities.length && r.cues.length && r.similar.length) out.restricted = r;
    }
    if (out.restricted && out.open && out.eric) break;
  }
  for (const [k, v] of Object.entries(out)) assert.ok(v, `data has a ${k} record to test`);
  return out;
}
const PICK = pickRecords();
const REC = { restricted: PICK.restricted.record_id, open: PICK.open.record_id, eric: PICK.eric.record_id };
const MISSING_ID = "W0000000";
assert.ok(!ROW.has(MISSING_ID), "the not-found record id really is absent from the data");

const ROUTES = ["/", "/explorer", "/evidence", "/outcomes", "/tutoring", "/critical-thinking", "/teachers", "/equity", "/ethics", "/integrity",
  "/methods", "/trends", "/researchers", "/graph", "/gaps", "/analyze", "/methodology", "/resources", "/privacy",
  `/record/${REC.restricted}`, `/record/${REC.open}`, `/record/${REC.eric}`, `/record/${MISSING_ID}`, "/no-such-page"];
const WIDTHS = [{ w: 1280, h: 800 }, { w: 360, h: 740 }];

const results = []; let failures = 0;
const check = async (name, fn) => {
  try { await fn(); results.push({ name, ok: true }); }
  catch (e) { failures++; results.push({ name, ok: false, error: e.message.split("\n")[0] }); console.log(`FAIL ${name}: ${e.message.split("\n").slice(0, 3).join(" | ")}`); }
};

const { server, port } = await startServer(0);
const BASE = `http://127.0.0.1:${port}/${Q}`;
const browser = await chromium.launch();

async function newPage(width, height) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const page = await ctx.newPage();
  const problems = [];
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) problems.push(`console.${m.type()}: ${m.text()}`); });
  page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
  page.on("requestfailed", (r) => problems.push(`requestfailed: ${r.url()} ${r.failure()?.errorText}`));
  page.on("response", (r) => { if (r.status() >= 400 && !r.url().includes(MISSING_ID)) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
  return { page, problems, ctx };
}
const goto = async (page, route) => {
  await page.goto(`${BASE}#${route}`, { waitUntil: "load" });
  await page.waitForSelector("main h1", { timeout: 15000 });
  await page.waitForFunction(() => !document.querySelector("main .loading, main[aria-busy]"), null, { timeout: 15000 });
};

// ----------------------------------------------------------------------------- every route, both widths
for (const { w, h } of WIDTHS) {
  const { page, problems, ctx } = await newPage(w, h);
  await page.goto(BASE, { waitUntil: "load" });
  for (const route of ROUTES) {
    await check(`[${w}] ${route}: renders, one h1, no console problems`, async () => {
      problems.length = 0;
      await page.evaluate((r) => { location.hash = r; }, route);
      await page.waitForSelector("main h1", { timeout: 15000 });
      await page.waitForFunction(() => !document.querySelector("main .loading, main[aria-busy]"), null, { timeout: 15000 });
      await page.waitForTimeout(150);
      assert.equal(await page.locator("h1").count(), 1, "exactly one h1");
      assert.ok((await page.locator("main").innerText()).length > 80, "main has content");
      const title = await page.title(); assert.match(title, /EDUINTEL/);
      assert.deepEqual(problems, [], problems.join("\n"));
    });
    await check(`[${w}] ${route}: no horizontal overflow`, async () => {
      const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
      assert.ok(o.sw <= o.cw + 1, `scrollWidth ${o.sw} > clientWidth ${o.cw}`);
    });
  }
  await check(`[${w}] landmarks and skip link`, async () => {
    for (const sel of ["header[role=banner], header", "nav[aria-label=Sections]", "main#main", "footer"]) assert.ok(await page.locator(sel).first().count(), sel);
    assert.equal(await page.locator("a.skip-link").count(), 1);
  });
  await ctx.close();
}

// ----------------------------------------------------------------------------- keyboard: skip link, nav, main
for (const { w, h } of WIDTHS) {
  await check(`[${w}] keyboard Tab reaches skip link, nav and main`, async () => {
    const { page, problems, ctx } = await newPage(w, h);
    await goto(page, "/explorer");
    await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.className), "skip-link", "first Tab stop is the skip link");
    await page.keyboard.press("Enter");
    assert.equal(await page.evaluate(() => document.activeElement.id), "main", "skip link focuses main");
    assert.ok((await page.evaluate(() => location.hash)).startsWith("#/explorer"), "skip link did not change the route");
    // After the skip link the browser's sequential focus starting point is #main (correct behaviour), so Tab continues
    // inside main. To test the order from the top, start again in a fresh document.
    await page.goto("about:blank");
    await goto(page, "/explorer");
    const seen = new Set();
    const order = [];
    for (let i = 0; i < 90; i++) {
      await page.keyboard.press("Tab");
      const info = await page.evaluate(() => { const a = document.activeElement; return { nav: !!a.closest("#site-nav"), main: !!a.closest("main"), toggle: a.id === "menu-toggle", tag: a.tagName }; });
      if (info.toggle && w < 1024) { await page.keyboard.press("Enter"); assert.equal(await page.getAttribute("#menu-toggle", "aria-expanded"), "true"); }
      if (info.nav) seen.add("nav"); if (info.main) seen.add("main");
      order.push(info.main ? "main" : info.nav ? "nav" : "other");
      if (seen.has("nav") && seen.has("main")) break;
    }
    assert.ok(seen.has("nav"), "Tab reaches the nav"); assert.ok(seen.has("main"), "Tab reaches main");
    assert.ok(order.indexOf("nav") < order.indexOf("main"), "the nav comes before main in Tab order");
    assert.deepEqual(problems, [], problems.join("\n"));
    await ctx.close();
  });
}

// ----------------------------------------------------------------------------- content checks (1280 unless noted)
{
  const { page, problems, ctx } = await newPage(1280, 900);
  await goto(page, "/");

  await check("nav lists all 18 sections plus Resources in header and footer", async () => {
    assert.equal(await page.locator("#site-nav a").count(), 18);
    assert.ok(await page.locator("header a[href='#/resources']").count());
    assert.ok(await page.locator("footer a[href='#/resources']").count());
  });
  await check("footer shows snapshot date, pipeline version and attribution from the data, Report a problem", async () => {
    const t = squash(await page.locator("footer").innerText());
    for (const s of [`Data snapshot: ${BI.snapshot_date}`, `Pipeline version: ${BI.pipeline_version}`, "OpenAlex", "CC0", "Report a problem", "not a systematic review"]) assert.ok(t.toLowerCase().includes(s.toLowerCase()), s);
    assert.ok(t.includes(squash(ATTR.footer_short)), "footer carries resources.json attribution footer_short verbatim");
    assert.match(await page.locator("footer a[href*='github.com']").getAttribute("href"), /\/issues$/);
  });
  await check("dashboard: panels labelled with a method; record count matches the data", async () => {
    const t = await page.locator("main").innerText();
    assert.match(t, /Method: /); assert.ok(new RegExp(`${esc(fmtN(N))}\\s*records in this corpus`, "i").test(t), `dashboard shows ${N} records in this corpus`);
    assert.ok(await page.locator(".badge--method").count() >= 4);
  });
  await check("no inline style attributes or inline scripts in generated markup (CSP style-src 'self')", async () => {
    for (const r of ["/", "/explorer", "/evidence", `/record/${REC.restricted}`, "/methodology", "/graph", "/gaps"]) {
      await goto(page, r);
      const n = await page.evaluate(() => document.querySelectorAll("[style]").length + [...document.scripts].filter((s) => !s.src).length);
      assert.equal(n, 0, `${r}: ${n} inline style/script`);
    }
    assert.deepEqual(problems, [], problems.join("\n"));
  });

  // Design with at least one but not all records, from the index (most common labelled design).
  const designCount = new Map();
  for (const r of ROWS) if (r.design !== "unclassified") designCount.set(r.design, (designCount.get(r.design) ?? 0) + 1);
  const [DESIGN, DESIGN_N] = [...designCount.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0];
  assert.ok(DESIGN_N >= 1 && DESIGN_N < N);
  const SOURCE = ROWS[0].sources[0];
  const SEARCH_TITLE = ROW.get(REC.restricted).title;

  await check("explorer: filters, live count, URL state, reset", async () => {
    await goto(page, "/explorer");
    assert.match(await page.locator(".count-line").first().innerText(), new RegExp(`^${esc(fmtN(N))} of ${esc(fmtN(N))} records match`));
    await page.getByLabel("Study design").selectOption(DESIGN);
    await page.waitForFunction((n) => document.querySelector(".count-line").textContent.startsWith(`${n} of`), fmtN(DESIGN_N));
    assert.match(await page.locator(".count-line").first().innerText(), new RegExp(`^${esc(fmtN(DESIGN_N))} of ${esc(fmtN(N))} records match`), "design filter count equals the index count");
    assert.match(await page.evaluate(() => location.hash), new RegExp(`design=${DESIGN}`));
    await page.getByLabel("Search title, venue, topic or entity").fill("zzqxvnonword");
    await page.waitForTimeout(450);
    assert.match(await page.locator(".count-line").first().innerText(), new RegExp(`^0 of ${esc(fmtN(N))}`));
    await page.getByRole("button", { name: "Reset filters" }).click();
    assert.match(await page.locator(".count-line").first().innerText(), new RegExp(`^${esc(fmtN(N))} of ${esc(fmtN(N))}`));
    // a real title finds its record
    await page.getByLabel("Search title, venue, topic or entity").fill(SEARCH_TITLE);
    await page.waitForSelector(`a[href="#/record/${REC.restricted}"]`, { timeout: 5000 });
    // every control has an accessible name
    const unlabeled = await page.evaluate(() => [...document.querySelectorAll("main input, main select, main textarea")].filter((el) => !(el.labels?.length || el.getAttribute("aria-label") || el.getAttribute("aria-labelledby"))).map((e) => e.name || e.id));
    assert.deepEqual(unlabeled, []);
    assert.equal(await page.locator("[role=status][aria-live], #live").count() >= 1, true);
  });
  await check("explorer deep link restores filters", async () => {
    await goto(page, `/explorer?design=${DESIGN}&source=${SOURCE}`);
    assert.equal(await page.getByLabel("Study design").inputValue(), DESIGN);
    assert.equal(await page.getByLabel("Source").inputValue(), SOURCE);
  });

  await check("record view (restricted tier): excerpt wording, attribution, source link, cues, entities, roles, similar", async () => {
    const d = PICK.restricted, ad = d.abstract_display;
    await goto(page, `/record/${REC.restricted}`);
    const main = await page.locator("main").innerText(); const t = squash(main);
    for (const s of ["Excerpt from the abstract (not the full text)", "not the full text", "Why this label?", "Sentence roles", "Similar records", "Report a problem with this record", "Study design", "confidence", "spaCy", "NLTK", "computed at build time"]) assert.ok(t.includes(s), `missing: ${s}`);
    assert.ok(t.includes(squash(ad.attribution)), "abstract_display.attribution is shown verbatim");
    assert.ok(!t.includes("Abstract:") || t.includes("Excerpt from the abstract"), "a restricted record is not labelled as the full abstract");
    assert.equal(await page.locator("blockquote.abstract__text").count(), 1);
    assert.ok(await page.locator("mark.hl--ent").count() >= 1, "entity highlight");
    const hrefs = await page.locator("a").evaluateAll((as) => as.map((a) => a.getAttribute("href")));
    assert.ok(hrefs.includes(`https://doi.org/${d.doi}`), "DOI link");
    assert.ok(hrefs.includes(ad.source_url), "abstract_display.source_url link");
    assert.equal((await page.locator("h1").first().innerText()).trim(), ROW.get(REC.restricted).title.trim());
    await page.locator("#hl-toggle").uncheck();
    assert.equal(await page.locator("#abstract-text.hl-on").count(), 0);
    assert.equal(await page.evaluate(() => document.activeElement === document.querySelector("h1")), false);
  });
  await check("record view: open-tier abstract wording and ERIC record route", async () => {
    const o = PICK.open.abstract_display, e = PICK.eric.abstract_display;
    await goto(page, `/record/${REC.open}`);
    let t = squash(await page.locator("main").innerText());
    assert.ok(t.includes("Abstract:") && !t.includes("Excerpt from the abstract (not the full text)"), "open tier reads 'Abstract:' and is not called an excerpt");
    assert.ok(t.includes(squash(o.attribution)), "open-tier attribution shown verbatim");
    await goto(page, `/record/${REC.eric}`);
    t = squash(await page.locator("main").innerText());
    assert.ok(t.includes("ERIC") && t.includes(squash(e.attribution)), "ERIC record shows its attribution verbatim");
    assert.ok((await page.locator("a").evaluateAll((as) => as.map((a) => a.getAttribute("href")))).includes(e.source_url), "ERIC source link");
    assert.ok(t.includes(squash(ATTR.eric_acknowledgement)), "ERIC acknowledgement comes from resources.json");
  });
  await check("unknown record shows a friendly not-found with snapshot date", async () => {
    await goto(page, `/record/${MISSING_ID}`);
    assert.match(await page.locator("main").innerText(), new RegExp(`Record not found in this snapshot[\\s\\S]*${esc(BI.snapshot_date)}`));
  });
  await check("focus moves to the h1 after in-app navigation", async () => {
    await goto(page, "/");
    await page.locator("#site-nav a", { hasText: "Research Gap Observatory" }).click();
    await page.waitForFunction(() => document.querySelector("main h1")?.textContent === "Research Gap Observatory");
    assert.equal(await page.evaluate(() => document.activeElement?.tagName), "H1");
  });

  await check("required labels and caveats", async () => {
    const want = [["/graph", "co-occurrence in abstracts, not causation"], ["/gaps", "Potential gaps in this corpus, requiring human verification"], ["/evidence", "Not a quality or certainty rating"],
      ["/methodology", "Accuracy not yet evaluated"], ["/methodology", "AI-assisted reference labels, not human gold"], ["/methods", "not a PRISMA-compliant systematic review"],
      ["/analyze", "Your text stays on your device"], ["/analyze", "not the spaCy model"], ["/researchers", "never ranked"], ["/trends", "partial year"], ["/resources", "Retracted"]];
    for (const [r, s] of want) { await goto(page, r); assert.ok((await page.locator("main").innerText()).toLowerCase().includes(s.toLowerCase()), `${r}: "${s}"`); }
  });
  await check("resources: attribution strings shown are the exported ones", async () => {
    await goto(page, "/resources");
    const t = squash(await page.locator("main").innerText());
    for (const k of ["openalex_acknowledgement", "eric_acknowledgement", "software_acknowledgement"]) assert.ok(t.includes(squash(ATTR[k])), k);
  });
  await check("methodology: displaCy sample rendered, no inline style, n shown with metrics (from evaluation.json)", async () => {
    await goto(page, "/methodology");
    assert.ok(await page.locator(".displacy mark").count() >= 1);
    const t = await page.locator("main").innerText();
    const evald = J("evaluation").data.components.filter((c) => c.status === "evaluated");
    assert.ok(evald.length >= 1, "evaluation.json has evaluated components");
    for (const c of evald) assert.ok(t.includes(`Scored ${fmtN(c.n_items)} items in ${fmtN(c.n_docs)} documents`), `${c.component}: n shown`);
  });
  await check("methodology: 'Corpus language' panels show nltk_stats / spacy_stats rows exactly as exported (B5)", async () => {
    await goto(page, "/methodology");
    const nl = J("nltk_stats").data, sp = J("spacy_stats").data;
    const rowsOf = async (panelTitle, captionStart) => {
      const sec = page.locator("main section.panel", { has: page.getByRole("heading", { level: 2, name: panelTitle, exact: true }) });
      assert.equal(await sec.count(), 1, `one panel "${panelTitle}"`);
      const tab = sec.locator("table", { has: page.locator(`caption:text-matches("^${esc(captionStart)}")`) });
      assert.equal(await tab.count(), 1, `one table "${captionStart}" in "${panelTitle}"`);
      return { sec, caption: await tab.locator("caption").innerText(), rows: await tab.locator("tbody tr").evaluateAll((trs) => trs.map((tr) => [...tr.children].map((c) => c.textContent.trim().replace(/,/g, "")))) };
    };
    const secN = page.locator("main section.panel", { has: page.getByRole("heading", { level: 2, name: "Corpus language: NLTK", exact: true }) });
    const labN = await secN.locator(".badge--method").innerText();
    assert.ok(/computed by NLTK at build time/.test(labN), `NLTK method label: ${labN}`);
    assert.ok((await secN.innerText()).includes(nl.stoplists_version), "stoplist version shown");
    assert.ok(new RegExp(`at least ${nl.bigrams.min_freq} occurrences`).test((await secN.innerText()).replace(/,/g, "")), "min-frequency note shown");
    const t = await rowsOf("Corpus language: NLTK", "Top ");
    const nTop = Math.min(30, nl.top_terms.length);
    assert.deepEqual(t.rows, nl.top_terms.slice(0, nTop).map((x) => [x.term, String(x.count), String(x.n_docs)]), "top terms rows = JSON");
    assert.ok(t.caption.replace(/,/g, "").includes(`n = ${nl.n_tokens} tokens in ${nl.n_docs} abstracts`), "n in top-terms caption");
    for (const [key, cap] of [["bigrams", "Bigrams: top "], ["trigrams", "Trigrams: top "], ["trigrams_with_query_bigram", "Trigrams containing the query bigram: top "]]) {
      const c = nl[key];
      if (!c?.items?.length) { continue; }
      const r = await rowsOf("Corpus language: NLTK", cap);
      const want = c.items.slice(0, 20).map((x) => [x.ngram.join(" "), String(x.freq), String(x.n_docs), String(x.score), String(x.pmi), String(x.student_t)]);
      assert.deepEqual(r.rows, want, `${key} rows = JSON`);
      assert.ok(r.caption.includes(c.measure.replace(/_/g, " ")), `${key}: association measure named in caption`);
    }
    if (nl.trigrams_with_query_bigram?.items?.length) assert.ok(/search-query bigram/i.test(await secN.innerText()), "query-bigram trigrams labelled");
    // spaCy panel
    const secS = page.locator("main section.panel", { has: page.getByRole("heading", { level: 2, name: "Corpus language: spaCy", exact: true }) });
    const labS = await secS.locator(".badge--method").innerText();
    assert.ok(/spaCy \(en_core_web_sm [\d.]+\) at build time/.test(labS), `spaCy method label: ${labS}`);
    const txt = squash(await secS.innerText());
    assert.ok(/lemma_/.test(txt) && /Only the head is lemmatised/.test(txt), "concept normalisation explained");
    const c = await rowsOf("Corpus language: spaCy", "Top ");
    assert.deepEqual(c.rows, sp.concepts.slice(0, 30).map((x) => [x.concept, String(x.n_records)]), "concept rows = JSON");
    const sum = (a) => a.reduce((z, r) => z + r.n, 0);
    const pos = await rowsOf("Corpus language: spaCy", "Part-of-speech tag counts");
    assert.deepEqual(pos.rows.map((r) => r.slice(0, 2)), sp.pos_distribution.map((x) => [x.pos, String(x.n)]), "POS rows = JSON");
    assert.ok(pos.caption.replace(/,/g, "").includes(`n = ${sum(sp.pos_distribution)} tokens`), "POS n in caption");
    if (sp.dep_label_distribution) {
      const dep = await rowsOf("Corpus language: spaCy", "Dependency label counts");
      assert.deepEqual(dep.rows.map((r) => r.slice(0, 2)), sp.dep_label_distribution.map((x) => [x.dep, String(x.n)]), "dependency rows = JSON");
      assert.ok(dep.caption.replace(/,/g, "").includes(`n = ${sum(sp.dep_label_distribution)} tokens`), "dependency n in caption");
    }
    assert.ok(await secS.locator("figure[data-chart] details, figure[data-chart] table").count() >= 1, "POS chart has a data-table fallback");
    // unique region names (landmark rule) and no inline style attributes
    const names = await page.locator("main [role=region][aria-labelledby], main [role=region][aria-label]").evaluateAll((els) => els.map((e) => e.getAttribute("aria-label") ?? document.getElementById(e.getAttribute("aria-labelledby"))?.textContent));
    assert.equal(new Set(names).size, names.length, "region names unique on /methodology");
    assert.equal(await page.locator("main [style]:not(svg *):not(.displacy *)").count(), 0, "no inline style attributes in the new panels");
  });
  await check("methodology: empty error_examples says so plainly (B4)", async () => {
    await goto(page, "/methodology");
    const ev = J("evaluation").data;
    const empties = ev.components.filter((c) => c.status === "evaluated" && (c.error_examples ?? []).length === 0).length;
    if (empties) assert.equal(await page.getByText("Error examples are not published: the benchmark abstracts are third-party text; see reports/nlp-evaluation.md for the dev-split error analysis.").count(), empties);
  });
  await check("analyze: per-sentence and measures tables bind to the worker result shape (stub worker, no Pyodide) (B3)", async () => {
    const text = "Alpha may help. Beta did not work.";
    const result = { method_label: "computed in your browser", parity_note: "stub", nltk_version: "3.9.4", n_chars: text.length, hedge_lexicon_version: "stub-1",
      sentences: [{ start: 0, end: 15, tone: 0.4, hedges: [{ cue: "may", start: 6, end: 9 }], boosters: [], negated: false }, { start: 16, end: 34, tone: -0.3, hedges: [], boosters: [], negated: true }],
      tokens: { n_tokens: 7, n_types: 7, ttr: 1, mattr: null, mtld: null }, top_terms: [{ term: "alpha", count: 1 }],
      tone: { n_sents: 2, mean: 0.05, share_pos: 0.5, share_neg: 0.5, caveat: "Evaluative tone (VADER) is exploratory." } };
    const stub = `self.postMessage({type:"status",stage:"ready"});self.onmessage=({data})=>{if(data.type==="analyze")self.postMessage({type:"result",id:data.id,result:${JSON.stringify(result)},computed:"in your browser (Pyodide)",env:{python:"stub",nltk:"3.9.4"}});};`;
    await ctx.route("**/js/pyodide-worker.mjs", (r) => r.fulfill({ status: 200, contentType: "text/javascript", body: stub }));
    const p = await ctx.newPage();   // fresh page: the analyser client is a per-page singleton that may already have started the real worker
    try {
      await goto(p, "/analyze");
      await p.waitForFunction(() => /Ready/.test(document.querySelector("#an-status")?.textContent ?? ""), null, { timeout: 10000 });
      await p.getByLabel("Text to analyse").fill(text);
      await p.getByRole("button", { name: "Analyze" }).click();
      await p.waitForSelector(".results table", { timeout: 10000 });
      const grab = async (cap) => p.locator("table", { has: p.locator(`caption:text-matches("^${esc(cap)}")`) }).first().locator("tbody tr").evaluateAll((trs) => trs.map((tr) => [...tr.children].map((c) => c.textContent.trim())));
      const sent = await grab("Each sentence with tone and cues found");
      assert.deepEqual(sent.map((r) => [r[0], r[1], r[2], r[3], r[4], r[5]]), [["1", "Alpha may help.", "0.40", "may", "none", "none"], ["2", "Beta did not work.", "-0.30", "none", "none", "yes"]]);
      assert.equal((await p.locator(".results thead th").allInnerTexts()).filter((x) => /tone label/i.test(x)).length, 0, "no empty Tone label column");
      const meas = await grab("Number and share of the 2 sentences");
      assert.deepEqual(meas.map((r) => r.slice(0, 3)), [["Positive tone (VADER)", "1", "50%"], ["Negative tone (VADER)", "1", "50%"], ["Hedging cue present", "1", "50%"], ["Booster cue present", "0", "0%"], ["Negated", "1", "50%"]]);
    } finally { await p.close(); await ctx.unroute("**/js/pyodide-worker.mjs"); }
  });

  await check("category sections list exactly the taxonomy categories whose view matches (outcomes section)", async () => {
    const tx = J("taxonomy").data;
    await goto(page, "/outcomes");
    const t = await page.locator("main").innerText();
    const mine = tx.categories.filter((c) => c.view === "learning_outcomes_observatory");
    assert.ok(mine.length >= 1);
    for (const c of mine) assert.ok(t.includes(c.name), `category ${c.id} listed`);
    assert.ok(t.includes("Evidence profile")); assert.ok(t.includes("Example records"));
    const intro = t.match(/A view over these categories: ([^\n]*)/)?.[1] ?? "";
    assert.ok(intro.length > 20, "section intro lists its categories");
    for (const c of tx.categories.filter((x) => x.view !== "learning_outcomes_observatory")) assert.ok(!intro.includes(c.name), `category ${c.id} (another section) is not in this section's list`);
  });

  // ---- author search: query taken from author_index (a name token that exists); the query and names are never logged
  await check("researchers: institutions alphabetical; author search returns records only", async () => {
    const inst = J("institutions").data;
    const collator = new Intl.Collator("en", { sensitivity: "base" });
    const sorted = [...inst.institutions].sort((a, b) => collator.compare(a.name, b.name) || a.ror.localeCompare(b.ror));
    await goto(page, "/researchers");
    const names = await page.locator("table tbody tr th").allInnerTexts();
    const firstPage = sorted.slice(0, 25).map((i) => i.name.trim());
    assert.deepEqual(names.filter((n) => firstPage.includes(n.trim())).map((n) => n.trim()), firstPage, "first institutions page is alphabetical and complete");

    const norm = (x) => x.normalize("NFKD").replace(/\p{M}+/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    const entries = J("author_index").data.entries;
    const e = entries.find((x) => x.display.length >= 8 && x.record_ids.length >= 1 && x.record_ids.length <= 8 && x.key.split(" ").some((w) => w.length >= 5));
    assert.ok(e, "author_index has a usable entry");
    const query = e.key.split(" ").find((w) => w.length >= 5);
    const ids = new Set(); for (const x of entries) if (x.key.includes(norm(query))) x.record_ids.forEach((id) => ids.add(id));
    const expected = [...ids].filter((id) => ROW.has(id)).length;
    assert.ok(expected >= 1);
    await page.getByLabel("Author name (surname or part of a name)").fill(query);
    await page.waitForSelector("#author-results .card", { timeout: 10000 });
    assert.equal(await page.locator("#author-results .card").count(), Math.min(expected, 50), "result cards equal the records in author_index for this query (max 50)");
    const t = await page.locator("#author-results").innerText();
    assert.ok(!t.includes(e.display), "the author's name is not listed in the results (records only)");
    const status = await page.locator("#author-results").locator("xpath=preceding-sibling::p[1]").innerText();
    assert.equal(status, `${fmtN(expected)} records have a citation matching this text`);
  });
  await check("graph: table shows >=5 records per pair; ego network selector", async () => {
    await goto(page, "/graph");
    assert.ok(await page.locator("table").count() >= 1);
    await page.getByRole("button", { name: /Show records/ }).first().click();
    assert.match(await page.locator(".subpanel").first().innerText(), /records mention both/);
  });

  // ---- gaps: cells are read from gap_matrix.json; the build exports two grids (population x category, design group x category)
  const GM = J("gap_matrix").data;
  const FLAGGED = new Set(["low_count_vs_expected", "zero_count_vs_expected"]);
  const axisOf = (c) => (c.design_group === "all" ? `population:${c.population}` : `design_group:${c.design_group}`);
  await check("gaps: heatmaps mark exactly the flagged cells of gap_matrix.json", async () => {
    await goto(page, "/gaps");
    const marks = await page.locator(".chart--heatmap rect.c-flag:not(.c-seq-0)").count();
    const flagged = GM.cells.filter((c) => FLAGGED.has(c.signal)).length;
    assert.equal(marks, flagged, `flag marks (${marks}) equal flagged cells in the data (${flagged}); ${GM.cells.length} cells in total`);
    assert.equal(await page.locator(".chart--heatmap").count(), 2, "population grid and design-group grid");
  });
  await check("gaps: cell inspector shows counts, flag state per signal, and future-work sentences on demand", async () => {
    await goto(page, "/gaps");
    const open = async (c) => { await page.locator("select").first().selectOption(c.category); await page.locator("select").nth(1).selectOption(axisOf(c)); };
    // one example of every signal present in the data, flagged or not
    const bySignal = new Map(); for (const c of GM.cells) if (!bySignal.has(c.signal)) bySignal.set(c.signal, c);
    assert.ok(bySignal.size >= 2, "data has several signal kinds");
    for (const [signal, c] of bySignal) {
      await open(c);
      const text = await page.locator(".subpanel").first().innerText();
      assert.match(text, new RegExp(`Records in this corpus\\s*${esc(fmtN(c.n))}\\b`), `count shown for a '${signal}' cell`);
      assert.match(text, FLAGGED.has(signal) ? /Flag\s*Potential gap/ : /Flag\s*not flagged/, `flag line for signal '${signal}'`);
    }
    // a cell with future-work sentences attached
    const fw = J("future_work").data.items; const fwRefs = new Set(fw.map((i) => i.ref));
    const c = GM.cells.find((x) => x.n > 0 && x.future_work_refs.some((r) => fwRefs.has(r)));
    assert.ok(c, "a cell with future-work sentences exists");
    await open(c);
    await page.getByRole("button", { name: /future-work sentences/ }).click();
    await page.waitForSelector(".subpanel blockquote", { timeout: 10000 });
    const want = Math.min(20, c.future_work_refs.filter((r) => fwRefs.has(r)).length);
    assert.equal(await page.locator(".subpanel blockquote").count(), want, "one quote per attached future-work sentence (max 20)");
  });

  // ---- Phase 10 validity-audit fixes (P10-02/03/04/05/06/08/09/10/13, Lex findings) ----
  // Pipeline fields that may not be exported yet (doi, citation, sides n_total/n_shown, kwic dropped count) are injected with a
  // route handler so the renderer is tested independently of the build; the data as built is checked as well.
  const patched = async (file, mutate, fn) => {
    const { page: p, problems: pr, ctx: c } = await newPage(1280, 900);
    await c.route(`**/${file}.json`, async (route) => { const resp = await route.fetch(); const j = await resp.json(); mutate(j); await route.fulfill({ response: resp, json: j }); });
    try { await fn(p); assert.deepEqual(pr, [], pr.join("\n")); } finally { await c.close(); }
  };
  const TX = J("taxonomy").data;
  const hasUnclearTx = TX.directions.some((d) => d.id === "unclear");
  const UNCLEAR_LABEL = TX.directions.find((d) => d.id === "unclear")?.display ?? "Result sentence(s) found; direction unclear";
  const CONFLICTS = J("conflicts").data;

  await check("Method §15.6: methodology page states selection limitations, numbers from flow.json", async () => {
    await goto(page, "/methodology");
    const txt = await page.locator("main").innerText();
    assert.ok(txt.includes("How records were selected: limitations"), "panel present");
    assert.ok(txt.includes("Some records have no DOI"), "DOI note");
    const st = (J("flow").data.screening?.stages) || [];
    const eric = st.find((x) => x.id === "build_ai_relevance_eric");
    if (eric) {
      const n = Object.values(eric.excluded).reduce((a, b) => a + b, 0);
      assert.ok(txt.includes(`excluded ${n.toLocaleString("en-US")} of ${eric.records_screened.toLocaleString("en-US")}`), "ERIC screening counts bound to flow.json");
      assert.ok(txt.includes("English-only"), "English-only limitation");
    }
  });
  await check("P10-12 / MA-012: profile panels disclose that counts do not link to their records", async () => {
    for (const route of ["/evidence", "/outcomes"]) {
      await goto(page, route);
      const txt = await page.locator("main").innerText();
      assert.ok(txt.includes("Profile counts do not link to their records in this version."), `disclosure on ${route}`);
      assert.ok(!txt.includes("to read the records behind these counts"), `no drill-down claim on ${route}`);
    }
  });
  await check("P10-02 conflicts: no counts in column headings or aria-labels (as built)", async () => {
    await goto(page, "/evidence");
    const heads = await page.locator(".conflict__col h3").allTextContents();
    // MA-017: keep querying aria-labels on the columns and their headings (null treated as empty), so a re-added counted label fails
    const labels = (await page.locator(".conflict__col, .conflict__col h3").evaluateAll((els) => els.map((e) => e.getAttribute("aria-label") || "")));
    assert.ok(heads.length >= 1 || CONFLICTS.groups.length === 0, "conflict columns rendered");
    for (const t of [...heads, ...labels]) assert.ok(!/\d/.test(t), "no digit in a direction heading or aria-label");
  });
  await check("P10-02/03 conflicts: per-side 'n records shown of N' (no comparison), citation and DOI link per entry (fields injected)", async () => {
    const dois = new Map();
    await patched("conflicts", (j) => { j.data.groups.forEach((g, gi) => { g.sides = [...new Set(g.items.map((i) => i.direction))].map((d) => ({ direction: d, n_total: 100 + gi, n_shown: g.items.filter((i) => i.direction === d).length }));
      g.items.forEach((i, k) => { i.doi = `10.1234/inj.${gi}.${k}`; i.citation = `Injected citation ${gi}.${k}`; dois.set(i.doi, i.citation); }); }); }, async (p) => {
      await goto(p, "/evidence");
      const hrefs = await p.locator(".conflict li a").evaluateAll((as) => as.map((a) => a.getAttribute("href")));
      for (const doi of dois.keys()) assert.ok(hrefs.includes(`https://doi.org/${doi}`), "every entry shows its DOI link");
      const t = await p.locator(".conflict").evaluateAll((e) => e.map((x) => x.textContent).join(" "));
      for (const cit of dois.values()) assert.ok(t.includes(cit), "every entry shows its citation");
      assert.match(t, /\d+ records shown of 1\d\d/);
      const lines = await p.locator(".conflict__col > p.caption").allTextContents();
      assert.ok(lines.length >= 1 && lines.every((x) => /^\d+ records shown of \d+$/.test(x.trim())), "per-side line is exactly 'n records shown of N'");
      assert.ok(t.includes("Reported finding (authors' words)"));
    });
  });
  await check("P10-03 conflicts: entries without exported source fields still link the record card; exported DOIs are shown (as built)", async () => {
    await goto(page, "/evidence");
    const n = await page.locator(".conflict li.quote").count();
    const linked = await page.locator(".conflict li.quote a[href^='#/record/']").count();
    assert.equal(linked, n, "each entry opens its record");
    const withDoi = CONFLICTS.groups.flatMap((g) => g.items).filter((i) => i.doi);
    if (withDoi.length) { const hrefs = await page.locator(".conflict li a").evaluateAll((as) => as.map((a) => a.getAttribute("href"))); for (const i of withDoi) assert.ok(hrefs.includes(`https://doi.org/${i.doi}`)); }
  });
  await check("P10-04 trends: the data caption (seeded sample, not a census) is shown; banner says so too", async () => {
    await goto(page, "/trends");
    assert.ok(squash(await page.locator("main").innerText()).includes(squash(J("trends").data.caption)), "trends.json caption shown verbatim");
    assert.match(await page.locator(".map-banner").innerText(), /seeded sample[^.]*not a census/i);
  });
  await check("P10-05 gaps: page carries 'Apparent gaps in this corpus' and explains how many cells are marked (P10-09), design-grid caveat (P10-10)", async () => {
    await goto(page, "/gaps");
    const heads = await page.locator("main h2").allTextContents();
    assert.ok(heads.filter((x) => x.startsWith("Apparent gaps in this corpus")).length >= 2, "both grids titled");
    const t = squash(await page.locator("main").innerText());
    const flagged = GM.cells.filter((c) => FLAGGED.has(c.signal)).length;
    assert.ok(t.includes(`In this build ${fmtN(GM.summary?.cells_flagged ?? flagged)} of ${fmtN(GM.cells.length)} cells are marked`), "marked-cell count explained");
    assert.ok(t.includes("not a shortcoming"), "design-grid caveat shown");
  });
  await check("P10-06 'unclear' direction label is never 'No result sentence found'; label text shown (unclear injected into one profile)", async () => {
    const cat = J("evidence_profile").data.profiles[0].category;
    await patched("evidence_profile", (j) => { const p = j.data.profiles.find((x) => x.category === cat); p.by_direction = [...p.by_direction.filter((k) => k.key !== "unclear"), { key: "unclear", n: 3 }]; }, async (p) => {
      await goto(p, "/evidence");
      await p.locator("main select").first().selectOption(cat);
      await p.waitForTimeout(400);
      const t = await p.locator("main").evaluate((m) => m.textContent);
      assert.ok(t.includes(UNCLEAR_LABEL), `unclear shown as '${UNCLEAR_LABEL}'`);
    });
    await goto(page, "/evidence");
    const t = await page.locator("main").evaluate((m) => m.textContent);
    if (!hasUnclearTx) assert.ok(!t.includes("No result sentence found"), "without an 'unclear' direction in taxonomy.json the page must not claim 'no result sentence'");
  });
  await check("P10-13 thin categories show a 'thin evidence base' notice with n; direction and causal counts carry accuracy status", async () => {
    const count = (id) => ROWS.filter((r) => r.categories.some(([c]) => c === id)).length;
    const high = (id) => ROWS.filter((r) => r.categories.some(([c, conf]) => c === id && conf === "high")).length;
    const cats = J("evidence_profile").data.profiles.map((p) => p.category);
    const thin = cats.find((c) => count(c) < 50 || high(c) === 0);
    assert.ok(thin, "data has a thin category");
    await goto(page, "/evidence");
    await page.locator("main select").first().selectOption(thin);
    await page.waitForSelector(".note--thin", { timeout: 5000 });
    assert.ok((await page.locator(".note--thin").first().innerText()).includes(`Thin evidence base in this corpus (n = ${fmtN(count(thin))})`));
    const t = await page.locator("main").innerText();
    assert.ok(/Accuracy not yet evaluated|Accuracy \(AI-assisted reference labels, not human gold\)/.test(t), "accuracy status beside direction/causal counts");
    const solid = cats.find((c) => count(c) >= 50 && high(c) > 0);
    if (solid) { await page.locator("main select").first().selectOption(solid); await page.waitForTimeout(300); assert.equal(await page.locator(".note--thin").count(), 0, "no thin notice for a well-covered category"); }
  });
  await check("P10-13 'Unclassified' bar and 'Population not stated' column are shown", async () => {
    await goto(page, "/");
    assert.ok((await page.locator("main").evaluate((m) => m.textContent)).includes("Unclassified (no category)"));
    await goto(page, "/evidence");
    assert.ok((await page.locator("main").evaluate((m) => m.textContent)).includes("Population not stated"));
  });
  await check("conflict panel title and scope note (P10-08)", async () => {
    await goto(page, "/evidence");
    const t = squash(await page.locator("main").innerText());
    assert.ok(t.includes("Findings worded in different directions within a category") && t.includes("not necessarily about the same effect"));
  });
  await check("record view: cue caption says highlighted cues are lexical matches (Lex 8)", async () => {
    await goto(page, `/record/${REC.restricted}`);
    assert.ok(squash(await page.locator("main").innerText()).includes("Highlighted cues are lexical matches (NLTK); the hedged/negated flags apply only where the cue scopes over the claim (rule-based classifier)."));
  });
  await check("methodology: KWIC panel shows the withheld-lines count (field injected)", async () => {
    await patched("nltk_stats", (j) => { j.data.kwic = { context_chars: 40, max_lines: 5, selection: "x", display_note: "note", n_dropped: 7, terms: [{ term: "chatgpt", label: "ChatGPT", n_matches: 2, n_records: 1, lines: [{ record_id: REC.open, start: 0, end: 3, left: "a", match: "ChatGPT", right: "b" }] }] }; }, async (p) => {
      await goto(p, "/methodology");
      assert.ok(squash(await p.locator("main").innerText()).includes("7 lines withheld to respect abstract licences"));
    });
  });

  const EP = J("evidence_profile").data;
  await check("evidence profile: facets of schema 1.2.0 (as built): unclassified profile last; cross tables only when cross_tables_shown; partial year marked", async () => {
    await goto(page, "/evidence");
    const opts = await page.locator("main select").first().locator("option").evaluateAll((o) => o.map((x) => x.value));
    const order = EP.profiles.map((q) => q.category).sort((a, b) => (a === "unclassified") - (b === "unclassified"));
    assert.deepEqual(opts, order, "options follow profile order with 'unclassified' last");
    for (const q of EP.profiles.filter((x) => x.cross_tables_shown !== undefined).slice(0, 3)) {
      await page.locator("main select").first().selectOption(q.category); await page.waitForTimeout(300);
      const t = await page.locator("main").evaluate((m) => m.textContent);
      assert.equal(t.includes("Sample-size band by reported direction"), Boolean(q.cross_tables_shown) && Boolean(q.n_band_by_direction?.length), `cross table for ${q.category} follows cross_tables_shown`);
      if (q.by_year?.some((y) => y.partial)) assert.ok(t.includes("(partial year)"), "partial year marked");
      if (q.label_confidence) assert.ok(t.includes("confidence of this category label"));
    }
  });
  await check("evidence profile: new facets render from injected 1.2.0 fields; chartable=false gives tables; not-shown cross tables hidden", async () => {
    const [c0, c1] = EP.profiles.map((q) => q.category);
    const rows = (r) => ["positive", "null"].map((col) => ({ row: r, col, n: 0 }));
    await patched("evidence_profile", (j) => {
      const [a, b] = j.data.profiles;
      Object.assign(a, { chartable: true, cross_tables_shown: true, label_confidence: [{ key: "high", n: 1 }, { key: "low", n: 2 }], by_design_group: [{ key: "experimental", n: 1 }], by_year: [{ year: 2025, n: 2, partial: false }, { year: 2026, n: 1, partial: true }],
        by_n_band: [{ key: "not_reported", n: 2 }, { key: "not_applicable", n: 1 }], n_band_by_direction: rows("lt30"), design_group_by_direction: rows("experimental"),
        reporting_cues: { causal_language_nonexperimental: 4, causal_language_design_uncertain: 5, limitation_by_design_group: [{ design_group: "experimental", records: 3, with_limitation: 1 }] } });
      Object.assign(b, { chartable: false, cross_tables_shown: false, n_band_by_direction: rows("lt30") });
      j.data.captions = { cannot_tell: "What this profile cannot tell you: INJECTED-CAPTION" };
      j.data.profiles.push({ ...JSON.parse(JSON.stringify(a)), category: "unclassified" }); j.data.profiles.unshift(j.data.profiles.pop());
    }, async (p) => {
      await goto(p, "/evidence");
      const sel = p.locator("main select").first();
      const optVals = await sel.locator("option").evaluateAll((o) => o.map((x) => x.value));
      assert.equal(optVals.at(-1), "unclassified", "unclassified profile sorts last");
      await sel.selectOption(c0); await p.waitForTimeout(400);
      let t = await p.locator("main").evaluate((m) => m.textContent);
      for (const x of ["confidence of this category label", "Sample-size band by reported direction", "Design group by reported direction", "2026 (partial year)", "not reported in the abstract", "not applicable (no participant sample)", "records use causal wording", "INJECTED-CAPTION"]) assert.ok(t.includes(x), x);
      assert.ok(await p.locator(".profile svg[role=img]").count() >= 3, "charts drawn when chartable");
      await sel.selectOption(c1); await p.waitForTimeout(400);
      t = await p.locator("main").evaluate((m) => m.textContent);
      assert.ok(!t.includes("Sample-size band by reported direction"), "cross table hidden when cross_tables_shown is false");
      assert.equal(await p.locator(".profile svg[role=img]").count(), 0, "no charts when chartable is false");
      assert.ok(await p.locator(".profile table").count() >= 1, "tables instead");
    });
  });

  // analyze page: renders and shows status without any network dependency on jsDelivr being reachable
  await check("analyze: labelled input, privacy notice associated, file input, button state", async () => {
    await page.route("https://cdn.jsdelivr.net/**", (r) => r.abort());   // never depend on the CDN in a smoke test
    await goto(page, "/analyze");
    const described = await page.getByLabel("Text to analyse").getAttribute("aria-describedby");
    assert.ok(described.includes("privacy-short"));
    assert.ok(await page.getByLabel(/Or load a \.txt or \.md file/).count());
    assert.ok(await page.getByRole("button", { name: "Analyze" }).count());
    assert.ok(await page.locator("#an-status[role=status]").count());
    assert.ok((await page.locator("#an-status").innerText()).length > 0);
  });
  await ctx.close();
}

await browser.close(); server.close();
const total = results.length;
console.log(`\n${total - failures}/${total} checks passed${failures ? `, ${failures} FAILED` : ""} (${REAL ? "site/data" : "fixtures"}; widths 1280 and 360)`);
process.exit(failures ? 1 : 0);
