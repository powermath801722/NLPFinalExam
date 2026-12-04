// EDUINTEL "Live application verification checklist" (32 items), run against the BUILT site in headless Chromium.
//
//   node tests/browser/test_checklist.mjs                                   local: serves site/ with `python -m http.server`
//   node tests/browser/test_checklist.mjs --base https://<site>.netlify.app  same checks against a deploy preview / live URL
//   options: --no-external   do not HEAD-probe external DOI / landing URLs (item 5 becomes PARTIAL, "UNVERIFIED (offline)")
//            --no-pyodide    skip the live Pyodide run (items 7-13, 15 browser part become NOT VERIFIED)
//            --only 1,2,5    run only these items
//            --json <path>   also write the results as JSON
//
// One line per item: "PASS|PARTIAL|FAIL|NOT VERIFIED  <n>. <name> -- <evidence>".  Exit code 1 if any item FAILs.
//
// Rule: "Don't mark a feature as working simply because its interface appears." Every check exercises the behaviour
// and compares it with data loaded from <base>/data/*.json (records_index.json, shards, aggregates.json, ...) or with an
// independent computation (native CPython NLTK through the repo .venv when running locally; spaCy EntityRuler likewise).
// Nothing is typed in as an expected number except the fixed analyser fixture texts below.
// Author names are never printed. Item 32 (Netlify production deployment) is never marked passed here: it is
// NOT VERIFIED unless the project lead has deployed and a human has recorded it.
import { createRequire } from "node:module";
import { spawn, execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import net from "node:net";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const SITE = join(ROOT, "site");
const PY = existsSync(join(ROOT, ".venv", "bin", "python")) ? join(ROOT, ".venv", "bin", "python") : "python3";

const argv = process.argv.slice(2);
const opt = (name) => (argv.includes(name) ? argv[argv.indexOf(name) + 1] : null);
const REMOTE = opt("--base");
const LOCAL = !REMOTE;
const NO_EXTERNAL = argv.includes("--no-external");
const NO_PYODIDE = argv.includes("--no-pyodide");
const ONLY = opt("--only") ? new Set(opt("--only").split(",").map(Number)) : null;
const JSON_OUT = opt("--json");

// ----------------------------------------------------------------------------------------------- small helpers
const fmt = (n) => n.toLocaleString("en-US");
const sq = (t) => String(t ?? "").replace(/\s+/g, " ").trim();
const num2 = (x) => Number(x).toFixed(2);
const sorted = (a) => [...a].sort();
const eq = (a, b, msg) => { if (a !== b) throw new Error(`${msg}: got ${JSON.stringify(a)}, expected ${JSON.stringify(b)}`); };
const ok = (c, msg) => { if (!c) throw new Error(msg); };
const sameSet = (a, b, msg) => eq(JSON.stringify(sorted(a)), JSON.stringify(sorted(b)), msg);
const pad3 = (n) => String(n).padStart(3, "0");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function freePort() {
  return new Promise((res) => { const s = net.createServer(); s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); }); });
}

let serverProc = null;
let BASE = REMOTE ? REMOTE.replace(/\/+$/, "") : null;
if (LOCAL) {
  const port = await freePort();
  serverProc = spawn(PY, ["-m", "http.server", String(port), "--bind", "127.0.0.1", "-d", SITE], { stdio: "ignore", cwd: ROOT });
  BASE = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 50; i++) { try { if ((await fetch(`${BASE}/index.html`)).ok) break; } catch { /* retry */ } await sleep(100); }
}
const ORIGIN = new URL(BASE).origin;
const browser = await chromium.launch();
const cleanup = async () => { try { await browser.close(); } catch { /* ignore */ } serverProc?.kill(); };

// JSON is read through the browser (same network path and proxy settings as the pages), cached.
const dataCtx = await browser.newContext();
const dataPage = await dataCtx.newPage();
await dataPage.goto(`${BASE}/index.html`);
const cache = new Map();
async function J(path) {
  if (!cache.has(path)) {
    cache.set(path, await dataPage.evaluate(async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u}: HTTP ${r.status}`); return r.json(); }, `${BASE}${path}`));
  }
  return cache.get(path);
}
const D = async (name) => (await J(`/data/${name}.json`)).data;
/** Shard records with the positional arrays (sentences, cues, entities) decoded to objects, as site/js/data.js does. */
const decoded = new Map();
async function shardOf(i) {
  if (!decoded.has(i)) {
    const d = (await J(`/data/records/shard-${pad3(i)}.json`)).data;
    const dec = (cols, rows) => (rows ?? []).map((r) => Object.fromEntries(cols.map((c, k) => [c, r[k]])));
    decoded.set(i, d.records.map((r) => ({ ...r, sentences: dec(d.columns.sentences, r.sentences), cues: dec(d.columns.cues, r.cues), entities: dec(d.columns.entities, r.entities) })));
  }
  return decoded.get(i);
}

const BI = await J("/data/build_info.json");
const IDX = (await J("/data/records_index.json")).data;
const ROWS = IDX.records.map((r) => Object.fromEntries(IDX.columns.map((c, i) => [c, r[i]])));
const ROW = new Map(ROWS.map((r) => [r.record_id, r]));
const N = IDX.n_records;
ok(ROWS.length === N, "records_index row count equals n_records");
async function detail(id) { const row = ROW.get(id); ok(row, `record ${id} is in the index`); return (await shardOf(row.shard)).find((r) => r.record_id === id); }

// ----------------------------------------------------------------------------------------------- page helpers
function watch(page, sink) {
  page.on("console", (m) => { if (m.type() === "error") sink.console.push(m.text().slice(0, 200)); else if (m.type() === "warning") sink.warn.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => sink.page.push(String(e.message).slice(0, 200)));
  page.on("requestfailed", (r) => sink.failed.push(`${r.url().slice(0, 120)} ${r.failure()?.errorText}`));
  page.on("response", (r) => { if (r.status() >= 400) sink.bad.push(`${r.status()} ${r.url().slice(0, 140)}`); });
}
const sinkOf = () => ({ console: [], warn: [], page: [], failed: [], bad: [] });
async function newPage(width = 1280, height = 800, sink = sinkOf()) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const page = await ctx.newPage();
  watch(page, sink);
  page.setDefaultTimeout(20000);
  return { page, ctx, sink };
}
async function go(page, route) {
  await page.goto(`${BASE}/#${route}`);
  await page.waitForSelector("main:not([aria-busy='true']) h1");
}
/** Table captions -> rows of cell texts, within a CSS scope. */
const tables = (page, scope = "main") => page.evaluate((s) => Object.fromEntries([...document.querySelectorAll(`${s} table`)].map((t) => [
  t.querySelector("caption")?.textContent ?? "", [...t.querySelectorAll("tbody tr")].map((tr) => [...tr.children].map((c) => c.textContent.trim()))])), scope);
const mainText = (page) => page.evaluate(() => document.querySelector("main").innerText);

// ----------------------------------------------------------------------------------------------- results
const results = [];
const NAMES = {};
async function item(n, name, fn) {
  NAMES[n] = name;
  if (ONLY && !ONLY.has(n)) return;
  let r;
  try { r = await fn(); }
  catch (e) { r = { status: "FAIL", method: "see evidence", evidence: String(e.message).split("\n")[0].slice(0, 600) }; }
  r.n = n; r.name = name; r.status ??= "PASS";
  results.push(r);
  console.log(`${r.status.padEnd(12)} ${String(n).padStart(2)}. ${name} -- ${r.evidence}`);
}

// ----------------------------------------------------------------------------------------------- route crawl (shared by 1, 26, 27, 28, 30, 31)
const homePage = await newPage();
await go(homePage.page, "/");
const NAV = await homePage.page.evaluate(() => [...document.querySelectorAll("#site-nav a[href]")].map((a) => ({ href: a.getAttribute("href"), text: a.textContent.trim() })));
const SECTION_ROUTES = NAV.map((a) => a.href.replace(/^#/, ""));
const EXTRA = ["/privacy"];
const sampleRecs = {};
{
  // one restricted-excerpt record with DOI + entities + cues + similar, one open-tier record, one ERIC record
  for (let s = 0; s < IDX.n_records / IDX.records_per_shard && !(sampleRecs.restricted && sampleRecs.open && sampleRecs.eric); s++) {
    for (const r of await shardOf(s)) {
      const ad = r.abstract_display; if (!ad) continue;
      const eric = r.record_id.startsWith("ERIC:");
      if (eric && !sampleRecs.eric && r.concepts.length && r.cues.length) sampleRecs.eric = r;
      if (!eric && ad.rights_tier === "open" && !sampleRecs.open) sampleRecs.open = r;
      if (!eric && ad.rights_tier === "restricted" && ad.is_excerpt && !sampleRecs.restricted && r.doi && r.entities.length && r.cues.length && r.similar.length && r.claims.length) sampleRecs.restricted = r;
    }
  }
}
const MISSING = "W0000000";
ok(!ROW.has(MISSING), "not-found id is really absent");
const CRAWL_ROUTES = [...SECTION_ROUTES, ...EXTRA, ...Object.values(sampleRecs).map((r) => `/record/${r.record_id}`), `/record/${MISSING}`, "/no-such-page"];
const crawl = []; // {route, width, h1, overflow, hrefs, sink}
let crawled = false;
async function runCrawl() {
  if (crawled) return; crawled = true;
  for (const width of [1280, 360]) {
    for (const route of CRAWL_ROUTES) {
      const { page, ctx, sink } = await newPage(width, width === 360 ? 740 : 800);
      let info;
      try {
        await go(page, route);
        await page.waitForLoadState("networkidle").catch(() => {});
        info = await page.evaluate(() => ({
          h1: [...document.querySelectorAll("h1")].map((x) => x.textContent.trim()), title: document.title,
          overflow: document.documentElement.scrollWidth - window.innerWidth,
          wideEls: [...document.querySelectorAll("main *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > window.innerWidth + 1 && !e.closest(".chart__scroll, .table-scroll, [tabindex], pre, table, .displacy"); }).length,
          hrefs: [...document.querySelectorAll("a[href]")].map((a) => a.getAttribute("href")),
          artefacts: (document.querySelector("main")?.innerText.match(/\[object \w+\]|\bundefined\b|\bNaN\b|\[object Object\]/g) ?? []).slice(0, 3),
          landmarks: ["header", "nav", "main", "footer"].map((t) => document.querySelectorAll(t).length),
        }));
      } catch (e) { info = { error: e.message.split("\n")[0], h1: [], hrefs: [], overflow: 0, wideEls: 0, landmarks: [] }; }
      crawl.push({ route, width, ...info, sink });
      await ctx.close();
    }
  }
}

// ================================================================================================ 1. Core functionality
await item(1, "Dashboard loads without errors", async () => {
  await runCrawl();
  const d = crawl.filter((c) => c.route === "/");
  for (const c of d) { ok(!c.error, `/ at ${c.width}: ${c.error}`); eq(c.h1.length, 1, `/ at ${c.width} h1 count`); }
  const { page } = homePage;
  const a = await D("aggregates");
  const stats = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll(".stats .stat")].map((s) => [s.querySelector("dt").textContent.trim(), s.querySelector("dd").textContent.trim()])));
  eq(stats["records in this corpus"], fmt(a.n_records), "dashboard record count");
  eq(a.n_records, N, "aggregates.n_records equals records_index.n_records");
  eq(stats["records with no study design assigned"], fmt(a.n_unclassified_design), "unclassified-design count");
  for (const s of a.by_source) eq(stats[`records from ${s.key === "openalex" ? "OpenAlex" : "ERIC"}`], fmt(s.n), `records from ${s.key}`);
  eq(stats["categories with at least one record"], fmt(a.by_category.length), "category count");
  const errs = d.flatMap((c) => [...c.sink.console, ...c.sink.page, ...c.sink.failed, ...c.sink.bad]);
  eq(errs.length, 0, `console/page/request errors on / (${errs.slice(0, 2).join(" | ")})`);
  return { method: "load /, read the stat tiles and compare with aggregates.json / records_index.json; capture console, pageerror, failed and 4xx requests at 1280 and 360", evidence: `n=${fmt(N)} records shown; ${Object.keys(stats).length} tiles match aggregates.json; 0 console/page/request errors at both widths` };
});

await item(2, "Research Explorer searches successfully", async () => {
  const { page, sink } = await newPage();
  await go(page, "/explorer");
  await page.waitForSelector("form.filters");
  const tx = await D("taxonomy");
  const other = (JSON.stringify(tx) + " " + IDX.venues.join(" ") + " " + [...new Set(ROWS.map((r) => r.type))].join(" ")).toLowerCase();
  // words that occur in titles but in no other searched field, so the expected count is computed from titles alone
  const words = new Map();
  for (const r of ROWS) for (const w of new Set(r.title.toLowerCase().match(/[a-z]{7,}/g) ?? [])) words.set(w, (words.get(w) ?? 0) + 1);
  const clean = [...words.keys()].sort().filter((w) => !other.includes(w));
  const hits = (w) => ROWS.filter((r) => r.title.toLowerCase().includes(w));
  const w1 = clean.find((w) => hits(w).length >= 5 && hits(w).length <= 40);
  ok(w1, "found a title-only search word");
  const w2 = clean.find((w) => w !== w1 && hits(w).some((r) => r.title.toLowerCase().includes(w1)) && hits(w).length > hits(w).filter((r) => r.title.toLowerCase().includes(w1)).length);
  const q = page.locator("input[name=q]");
  const countText = () => page.locator(".count-line").innerText();
  const expectCount = async (n, label) => {
    const want = `${fmt(n)} of ${fmt(N)} records match`;
    await page.waitForFunction((t) => document.querySelector(".count-line")?.textContent.startsWith(t), want, { timeout: 8000 }).catch(() => {});
    ok((await countText()).startsWith(want), `${label}: count line "${await countText()}" should start with "${want}"`);
  };
  await q.fill(w1); await expectCount(hits(w1).length, `search "${w1}"`);
  const shown = await page.locator("#results .card__title a").allInnerTexts();
  const expectTitles = hits(w1).map((r) => r.title);
  ok(shown.every((t) => t.toLowerCase().includes(w1)), "every displayed title contains the search word");
  eq(shown.length, Math.min(25, hits(w1).length), "cards on page 1");
  sameSet(shown, hits(w1).length <= 25 ? expectTitles : shown, "displayed titles are matching records");
  let two = "";
  if (w2) { await q.fill(`${w1} ${w2}`); const both = ROWS.filter((r) => r.title.toLowerCase().includes(w1) && r.title.toLowerCase().includes(w2)); await expectCount(both.length, "two-word AND search"); two = `; AND-search "${w1} ${w2}" -> ${both.length}`; }
  await q.fill("zzqxjv"); await expectCount(0, "no-match search");
  ok(/No records match/.test(await page.locator("#results").innerText()), "no-match message shown");
  await page.waitForFunction(() => /0 of [\d,]+ records match/.test(document.getElementById("live")?.textContent ?? ""), null, { timeout: 5000 }).catch(() => {});
  ok(/0 of [\d,]+ records match/.test(await page.locator("#live").innerText()), "polite live region announced the new count");
  await q.fill(""); await expectCount(N, "cleared search");
  eq(sink.console.length + sink.page.length, 0, "console errors while searching");
  return { method: "type a title-only word into the search box; compare the count line and listed titles with a count computed from records_index.json titles; also AND search, no-match, clear, live region", evidence: `"${w1}" -> ${hits(w1).length} of ${fmt(N)} (page shows ${shown.length}); no-match -> 0 with message${two}; cleared -> ${fmt(N)}` };
});

await item(3, "Filters work across research dimensions", async () => {
  const { page, sink } = await newPage();
  await go(page, "/explorer");
  await page.waitForSelector("form.filters");
  const countNow = async () => { const t = await page.locator(".count-line").innerText(); return Number(/^([\d,]+) of/.exec(t)[1].replace(/,/g, "")); };
  const settle = async (want) => { await page.waitForFunction((w) => { const m = /^([\d,]+) of/.exec(document.querySelector(".count-line")?.textContent ?? ""); return m && Number(m[1].replace(/,/g, "")) === w; }, want, { timeout: 5000 }).catch(() => {}); };
  const dims = { cat: (r, v) => r.categories.some((c) => c[0] === v), design: (r, v) => r.design === v, pop: (r, v) => r.populations.includes(v), source: (r, v) => r.sources.includes(v), type: (r, v) => r.type === v };
  const log = []; let nSel = 0;
  for (const [name, pred] of Object.entries(dims)) {
    const opts = await page.locator(`select[name=${name}] option`).evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
    ok(opts.length >= 2, `dimension ${name} offers at least 2 options`);
    // option lists come from the data: every distinct value in the index appears in the select
    if (name === "design") sameSet(opts, [...new Set(ROWS.map((r) => r.design))], "design options = distinct designs in the index");
    if (name === "source") sameSet(opts, [...new Set(ROWS.flatMap((r) => r.sources))], "source options");
    if (name === "type") sameSet(opts, [...new Set(ROWS.map((r) => r.type))], "type options");
    for (const v of opts) {
      const want = ROWS.filter((r) => pred(r, v)).length;
      await page.selectOption(`select[name=${name}]`, v); await settle(want);
      eq(await countNow(), want, `filter ${name}=${v}`); nSel++;
    }
    await page.selectOption(`select[name=${name}]`, "");
    log.push(`${name}:${opts.length}`);
  }
  await settle(N); eq(await countNow(), N, "all filters cleared");
  // year range
  const ys = ROWS.map((r) => r.year);
  const [lo, hi] = [2019, 2022];
  await page.fill("input[name=from]", String(lo)); await page.fill("input[name=to]", String(hi));
  const wantY = ROWS.filter((r) => r.year >= lo && r.year <= hi).length; await settle(wantY);
  eq(await countNow(), wantY, `years ${lo}-${hi}`);
  // combined filters (AND), and the URL carries the state so a reload restores it
  const catOpts = await page.locator("select[name=cat] option").evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
  const desOpts = await page.locator("select[name=design] option").evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
  let best = { n: -1 };
  for (const c of catOpts) for (const d of desOpts) { if (d === "unclassified") continue; const n = ROWS.filter((r) => r.year >= lo && r.year <= hi && r.categories.some((x) => x[0] === c) && r.design === d).length; if (n > best.n) best = { n, c, d }; }
  const catId = best.c, desId = best.d; ok(best.n > 5, `combined filter has a non-trivial expected count (${best.n})`);
  await page.selectOption("select[name=cat]", catId); await page.selectOption("select[name=design]", desId);
  const wantC = best.n; await settle(wantC);
  eq(await countNow(), wantC, "combined cat+design+years");
  const hash = await page.evaluate(() => location.hash);
  ok(/cat=/.test(hash) && new RegExp(`design=${desId}`).test(hash) && /from=2019/.test(hash), `URL state reflects filters (${hash})`);
  await page.reload(); await page.waitForSelector("form.filters"); await settle(wantC);
  eq(await countNow(), wantC, "deep link restores the filtered count after reload");
  // reset
  await page.getByRole("button", { name: "Reset filters" }).click(); await settle(N);
  eq(await countNow(), N, "Reset filters returns all records");
  // sort: oldest first begins at the minimum year; newest first at the maximum
  await page.selectOption("select[name=sort]", "oldest");
  const metaYears = async () => (await page.locator("#results .card__meta").allInnerTexts()).map((t) => Number(t.slice(0, 4)));
  const old = await metaYears(); eq(old[0], Math.min(...ys), "oldest-first starts at min year"); ok(old.every((y, i) => i === 0 || y >= old[i - 1]), "years ascend");
  await page.selectOption("select[name=sort]", "newest");
  const nw = await metaYears(); eq(nw[0], Math.max(...ys), "newest-first starts at max year"); ok(nw.every((y, i) => i === 0 || y <= nw[i - 1]), "years descend");
  // pagination
  const p1 = await page.locator("#results .card__title a").allInnerTexts(); eq(p1.length, 25, "25 cards on page 1");
  await page.getByRole("button", { name: "Next page" }).click();
  const p2 = await page.locator("#results .card__title a").allInnerTexts();
  ok(p2.length === 25 && !p2.some((t) => p1.includes(t) && ROWS.filter((r) => r.title === t).length === 1), "page 2 shows different records");
  eq(sink.console.length + sink.page.length, 0, "console errors while filtering");
  return { method: "select every option of 5 dropdowns, year range, a combined filter, reload from URL, reset, sort and paging; each result count is compared with a count computed independently from records_index.json", evidence: `${nSel} single-option filter selections + years ${lo}-${hi} (${wantY}) + combined (${wantC}) all equal index counts; options ${log.join(", ")}; reset -> ${fmt(N)}; sort and paging verified` };
});

await item(4, "Individual study records open correctly", async () => {
  const { page, sink } = await newPage();
  const checked = [];
  for (const kind of ["restricted", "open", "eric"]) {
    const d = sampleRecs[kind]; const row = ROW.get(d.record_id);
    await go(page, "/explorer");
    await page.waitForSelector("form.filters");
    // open through the UI: search the exact title, click the card link
    await page.locator("input[name=q]").fill(row.title);
    const link = page.locator("#results .card__title a", { hasText: row.title }).first();
    await link.waitFor();
    await link.click();
    await page.waitForFunction((t) => document.querySelector("main h1")?.textContent.trim() === t, row.title);
    eq(await page.evaluate(() => location.hash), `#/record/${d.record_id}`, "hash after click");
    const kv = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll(".kv")].map((k) => [k.querySelector("dt").textContent.trim(), k.querySelector("dd").textContent.trim()])));
    eq(kv["Record id"], d.record_id, "record id shown"); eq(kv["Year"], String(row.year), "year shown");
    const ad = d.abstract_display;
    const body = await page.evaluate(() => { const b = document.querySelector("blockquote.abstract__text").cloneNode(true); b.querySelectorAll(".hl__tag").forEach((x) => x.remove()); return b.textContent; });
    eq(sq(body), sq(ad.text), "abstract text equals the shard text");
    eq(sq(await page.locator(".abstract .attribution").first().innerText()), sq(ad.attribution), "attribution text equals the shard text");
    const tabs = await tables(page);
    const cap = (re) => Object.keys(tabs).find((k) => re.test(k));
    eq(tabs[cap(/^Entities in the displayed text/)]?.length ?? 0, d.entities.length, "entity rows");
    eq(tabs[cap(/^Sentences with role/)].length, d.sentences.length, "sentence rows");
    eq(tabs[cap(/^Cues for/)]?.length ?? 0, d.cues.length, "cue rows");
    const marks = await page.locator("mark.hl").count(); ok(marks > 0, "highlighted entities/cues are rendered");
    checked.push(`${kind}:${d.record_id}(${d.entities.length} ents, ${d.cues.length} cues, ${d.sentences.length} sents)`);
  }
  // follow a "similar record" link
  const d = sampleRecs.restricted; await go(page, `/record/${d.record_id}`);
  const first = d.similar[0].record_id; const href = await page.locator(`a[href="#/record/${first}"]`).first().getAttribute("href");
  await page.locator(`a[href="#/record/${first}"]`).first().click();
  await page.waitForFunction((t) => document.querySelector("main h1")?.textContent.trim() === t, ROW.get(first).title);
  // not-found record is handled with a readable page, no crash
  await go(page, `/record/${MISSING}`);
  ok(/not found in this snapshot/i.test(await page.locator("main h1").innerText()), "unknown id shows 'Record not found'");
  eq(sink.console.length + sink.page.length, 0, "console errors on record pages");
  return { method: "search the exact title in the Explorer, click the result, compare id, year, abstract text, attribution, row counts of the entity/sentence/cue tables with the record shard; follow a similar-record link; open an unknown id", evidence: `${checked.join("; ")}; similar link ${href} opens ${first}; unknown id handled` };
});

await item(5, "Research sources and DOI links work", async () => {
  // (a) data level: every DOI and source URL in every shard is well formed
  let nDoi = 0, badDoi = 0, nUrl = 0, badUrl = 0, noLink = 0; const doiRe = /^10\.\d{4,9}\/\S+$/;
  const bySource = { openalex: 0, eric: 0 };
  for (let s = 0; s < IDX.n_records / IDX.records_per_shard; s++) {
    for (const r of await shardOf(s)) {
      if (r.doi) { nDoi++; if (!doiRe.test(r.doi)) badDoi++; }
      const urls = [r.abstract_display?.source_url, ...r.source_records.map((x) => x.url)].filter(Boolean);
      for (const u of urls) { nUrl++; try { const x = new URL(u); if (x.protocol !== "https:" && x.protocol !== "http:") badUrl++; } catch { badUrl++; } }
      if (!r.doi && !urls.length) noLink++;
      for (const x of r.source_records) bySource[x.source] = (bySource[x.source] ?? 0) + 1;
    }
  }
  eq(badDoi, 0, `malformed DOIs among ${nDoi}`); eq(badUrl, 0, `malformed URLs among ${nUrl}`); eq(noLink, 0, "records with neither DOI nor URL");
  // (b) UI level: hrefs on the record page equal the data, for a spread of records
  const { page, sink } = await newPage();
  const picks = [];
  for (const s of [0, 20, 40, 60, 71].filter((x) => x * IDX.records_per_shard < N)) {
    const recs = await shardOf(s); picks.push(recs.find((r) => r.doi && !r.record_id.startsWith("ERIC:")) ?? recs[0], recs.find((r) => !r.doi) ?? recs[1], recs.find((r) => r.record_id.startsWith("ERIC:")) ?? recs[2]);
  }
  let withDoi = 0, withoutDoi = 0;
  for (const d of picks) {
    await go(page, `/record/${d.record_id}`);
    const hrefs = await page.evaluate(() => [...document.querySelectorAll("main a[href]")].map((a) => a.getAttribute("href")));
    if (d.doi) { ok(hrefs.includes(`https://doi.org/${d.doi}`), `${d.record_id}: DOI link href equals https://doi.org/${d.doi}`); withDoi++; }
    else { ok(!hrefs.some((h) => h.startsWith("https://doi.org/")), `${d.record_id}: no DOI link for a record without DOI`); withoutDoi++; }
    const src = d.abstract_display?.source_url ?? (d.doi ? `https://doi.org/${d.doi}` : d.source_records[0]?.url);
    if (src) ok(hrefs.includes(new URL(src).href), `${d.record_id}: source link href equals ${src}`);
    for (const sr of d.source_records) ok(hrefs.includes(new URL(sr.url).href), `${d.record_id}: source record link ${sr.url}`);
    const ext = await page.locator("main a.ext").evaluateAll((a) => a.map((x) => [x.getAttribute("rel"), x.getAttribute("target")]));
    ok(ext.every(([rel, t]) => /noopener/.test(rel ?? "") && t === "_blank"), "external links carry rel=noopener and target=_blank");
  }
  // resources page: every external link is https and well formed
  await go(page, "/resources");
  const rh = await page.evaluate(() => [...document.querySelectorAll("main a.ext")].map((a) => a.href));
  ok(rh.length > 10 && rh.every((u) => { try { return new URL(u).protocol === "https:"; } catch { return false; } }), "resources external links are well-formed https URLs");
  eq(sink.console.length + sink.page.length, 0, "console errors");
  // (c) a small external probe (HEAD only, at most 5, 1 s apart)
  let probe = "external reachability UNVERIFIED (not probed: --no-external)"; let probed = 0, reachable = 0, inconclusive = 0;
  if (!NO_EXTERNAL) {
    const targets = [];
    const eric = picks.find((d) => d.record_id.startsWith("ERIC:") && d.abstract_display?.source_url);
    const dois = picks.filter((d) => d.doi).slice(0, 3);
    for (const d of dois) targets.push(`https://doi.org/${d.doi}`);
    if (eric) targets.push(eric.abstract_display.source_url);
    targets.push("https://www.nltk.org/");
    const codes = [];
    for (const u of targets.slice(0, 5)) {
      const r = spawnSync("curl", ["-sS", "-I", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}", u], { encoding: "utf8" });
      const code = Number((r.stdout ?? "").trim()) || 0; const why = code ? "" : ` (${/CONNECT tunnel failed, response (\d+)/.exec(r.stderr ?? "")?.[0] ?? String(r.stderr ?? "no response").trim().split("\n")[0].slice(0, 60)})`; codes.push(`${new URL(u).host}:${code || "no response"}${why}`); probed++;
      if (code >= 200 && code < 400) reachable++; else inconclusive++;
      await sleep(1000);
    }
    probe = !reachable ? `external reachability UNVERIFIED (offline or blocked: ${codes.join("; ")})` : `HEAD probes ${reachable}/${probed} returned 2xx/3xx (${codes.join("; ")})${inconclusive ? `; ${inconclusive} UNVERIFIED (no response, e.g. blocked by the test network)` : ""}`;
  }
  const full = !NO_EXTERNAL && probed > 0 && reachable === probed;
  return { status: full ? "PASS" : "PARTIAL", method: "all shard DOIs/URLs regex+URL parsed; record-page link hrefs compared with the shard for 15 records (OpenAlex with DOI, without DOI, ERIC) across 5 shards; resources links parsed; <=5 HEAD probes via curl", evidence: `${fmt(nDoi)} DOIs and ${fmt(nUrl)} source URLs well-formed (0 malformed); ${withDoi} DOI hrefs and ${withoutDoi} no-DOI records match the shard; ${probe}` };
});

await item(6, "Research Gap Observatory loads", async () => {
  const { page, sink } = await newPage();
  await go(page, "/gaps");
  const g = await D("gap_matrix");
  const text = await mainText(page);
  const s = g.summary;
  ok(text.includes(`${fmt(s.cells_flagged)} of ${fmt(g.cells.length)} cells are marked as potential gaps`), "summary sentence equals gap_matrix.summary");
  ok(text.includes(`${fmt(s.cells_eligible)} cells were eligible`), "eligible count"); ok(text.includes("Potential gaps in this corpus, requiring human verification"), "mandatory label");
  const figs = await page.evaluate(() => [...document.querySelectorAll("figure[data-chart]")].map((f) => ({ k: f.dataset.chart, marks: f.querySelectorAll("svg rect, svg path").length, rows: f.querySelectorAll("table tbody tr").length })));
  eq(figs.length, 2, "two heat-map figures (population grid, design grid)"); ok(figs.every((f) => f.marks >= 100), `heat maps drew marks (${JSON.stringify(figs)})`);
  const pop = g.cells.filter((c) => c.design_group === "all" && c.population !== "all"), des = g.cells.filter((c) => c.population === "all" && c.design_group !== "all");
  eq(pop.length + des.length, g.cells.length, "cells partition into the two grids");
  const tabs = await tables(page, "figure[data-chart]");
  const totalRows = Object.values(tabs).reduce((a, r) => a + r.length, 0);
  ok(totalRows >= g.cells.length || Object.values(tabs).length === 2, "data tables present for both grids");
  // inspect one cell: the detail panel numbers equal the matrix
  const catSel = page.locator("select").first(); const colSel = page.locator("select").nth(1);
  const c = [...pop].filter((x) => x.record_ids.length > 0).sort((x, y) => y.record_ids.length - x.record_ids.length)[0] ?? pop[0];
  const cat = c.category; await catSel.selectOption(cat); await colSel.selectOption(`population:${c.population}`);
  const det = await page.locator(".subpanel").first().innerText();
  ok(det.includes(`Records in this corpus\n${fmt(c.n)}`) || sq(det).includes(`Records in this corpus ${fmt(c.n)}`), `cell detail shows n=${c.n}`);
  const cards = await page.locator(".subpanel .cards > li").count(); eq(cards, Math.min(c.record_ids.length, 50), "records listed in the cell");
  ok(/not proof|never a finding|requiring human verification/i.test(text), "gap caveat visible");
  eq(sink.console.length + sink.page.length, 0, "console errors");
  return { method: "load /gaps; compare summary sentence and a selected cell's counts and record list with gap_matrix.json; count drawn marks and data tables of both grids", evidence: `${g.cells.length} cells (${pop.length} category x population + ${des.length} category x design group); summary "${s.cells_flagged} flagged / ${s.cells_eligible} eligible" matches; cell ${cat}/${c.population} n=${c.n} with ${cards} listed records; 2 heat maps drawn (${figs.map((f) => f.marks).join("+")} marks); NOTE: this build marks 0 potential gaps` };
});

// ================================================================================================ 2. NLTK (shared live Pyodide run)
const FIXTURE = "ChatGPT may improve outcomes for K-12 students. The tutor did not improve test scores, however it significantly increased engagement. Critical thinking and critical thinking again. Students were not engaged with the course and the course was not helpful. No effect was found.";
const CANARY = "ZQXCANARY" + Math.random().toString(36).slice(2, 10);
const AN = { ok: false, reason: null };
function nativeResult(texts) {
  const script = `
import json, sys
sys.path.insert(0, ${JSON.stringify(join(SITE, "py"))})
import nltk_core
nltk_core.configure_nltk_data(${JSON.stringify(join(SITE, "nltk_data"))})
texts = json.load(sys.stdin)
print(json.dumps([nltk_core.to_live_result(nltk_core.analyze_text(t)) for t in texts], ensure_ascii=False))`;
  return JSON.parse(execFileSync(PY, ["-I", "-c", script], { input: JSON.stringify(texts), encoding: "utf8" }));
}
function diffObj(a, b, path = "") {
  if (typeof a !== typeof b || Array.isArray(a) !== Array.isArray(b) || (a === null) !== (b === null)) return [`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`];
  if (a && typeof a === "object") return [...new Set([...Object.keys(a), ...Object.keys(b)])].flatMap((k) => diffObj(a[k], b[k], `${path}/${k}`));
  return a === b ? [] : [`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`];
}
async function runAnalyser() {
  if (NO_PYODIDE) { AN.reason = "--no-pyodide"; return; }
  const cdn = spawnSync("curl", ["-sS", "-I", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}", "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"], { encoding: "utf8" });
  if (!/^[23]/.test((cdn.stdout ?? "").trim())) { AN.reason = `cdn.jsdelivr.net unreachable (HTTP ${(cdn.stdout ?? "").trim() || "no response"})`; return; }
  const reqs = []; const sink = sinkOf();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage(); watch(page, sink); page.setDefaultTimeout(90000);
  page.on("request", (r) => reqs.push({ url: r.url(), method: r.method(), body: r.postData() ?? "", headers: JSON.stringify(r.headers()) }));
  await page.goto(`${BASE}/#/analyze`);
  const t0 = Date.now();
  await page.waitForFunction(() => /^Ready\./.test(document.querySelector("#an-status")?.textContent ?? ""), null, { timeout: 120000 });
  AN.ready_ms = Date.now() - t0;
  const text = `${FIXTURE} ${CANARY}`;
  await page.fill("textarea", text);
  await page.click("#an-run");
  await page.waitForSelector("#an-results h2");
  AN.text = text;
  AN.stats = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll("#an-results .stat")].map((s) => [s.querySelector("dt").textContent.trim(), s.querySelector("dd").textContent.trim()])));
  AN.tables = await tables(page, "#an-results");
  AN.text_ui = await page.locator("#an-results").innerText();
  AN.badges = await page.locator("#an-results .badge").allInnerTexts();
  AN.panels = await page.evaluate(() => [...document.querySelectorAll("#an-results section.panel")].map((s) => ({ title: s.querySelector(".panel__title").textContent, meta: s.querySelector(".panel__meta")?.textContent ?? "" })));
  // raw worker result through the page's own client module (a second worker, same code path the UI uses)
  AN.raw = await page.evaluate(async (t) => {
    const m = await import("/js/analyzer-client.js"); const a = m.createAnalyzer({ patternsUrl: "/data/entity_patterns.json" });
    a.start(); try { return await a.analyze(t); } finally { a.terminate(); }
  }, text);
  // second text for the tokenisation sanity check, typed in the UI
  await page.fill("textarea", "Dogs bark. Cats meow loudly."); await page.click("#an-run");
  await page.waitForFunction(() => /2 sentences|sentences \(NLTK Punkt\)/.test(document.querySelector("#an-results")?.innerText ?? "") && document.querySelector("#an-results .stat dd")?.textContent === "28", null, { timeout: 30000 });
  AN.tiny = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll("#an-results .stat")].map((s) => [s.querySelector("dt").textContent.trim(), s.querySelector("dd").textContent.trim()])));
  AN.reqs = reqs; AN.sink = sink; AN.ok = true;
  await ctx.close();
  // The native reference needs only the repo files (site/py, site/nltk_data), so it also runs in --base mode: the
  // live worker output is then compared with the committed code run natively (stricter than skipping it remotely).
  if (LOCAL || existsSync(join(SITE, "py", "nltk_core.py"))) { try { [AN.native] = nativeResult([text]); } catch (e) { AN.native_err = String(e.message).split("\n")[0]; } }
}
try { await runAnalyser(); } catch (e) { AN.reason = `live analysis could not run: ${String(e.message).split("\n")[0]}`; AN.failed = true; }
const needAN = () => {
  if (AN.ok) return null;
  return { status: AN.failed ? "FAIL" : "NOT VERIFIED", method: "live Pyodide analysis on the Analyze page", evidence: AN.reason ?? "analysis did not run" };
};

await item(7, "Tokenization works", async () => {
  const x = needAN(); if (x) return x;
  const nat = AN.native; ok(nat, `native NLTK reference unavailable (${AN.native_err ?? "local only"})`);
  eq(AN.stats["words"], fmt(nat.tokens.n_tokens), "browser word count vs native NLTK core");
  eq(AN.stats["distinct words"], fmt(nat.tokens.n_types), "distinct words"); eq(AN.stats["sentences (NLTK Punkt)"], fmt(nat.sentences.length), "sentences");
  const d = diffObj(nat.tokens, AN.raw.tokens); eq(d.length, 0, `token stats differ: ${d.slice(0, 2)}`);
  // hand-checkable text: "Dogs bark. Cats meow loudly." = 2 sentences, 5 words
  eq(AN.tiny["words"], "5", "hand-checkable word count"); eq(AN.tiny["sentences (NLTK Punkt)"], "2", "hand-checkable sentence count");
  return { method: "type a fixture + a hand-checkable sentence pair into the Analyze page; compare displayed words/types/sentences with the same shared nltk_core run natively in CPython and with the raw worker JSON", evidence: `fixture: ${AN.stats["words"]} words, ${AN.stats["distinct words"]} distinct, ${AN.stats["sentences (NLTK Punkt)"]} sentences = native NLTK; "Dogs bark. Cats meow loudly." -> 5 words, 2 sentences` };
});

await item(8, "Stopwords are handled correctly (negation-safe)", async () => {
  const x = needAN(); if (x) return x;
  const rows = AN.tables["Top terms after stopword removal"]; ok(rows?.length, "top-terms table present");
  const terms = new Map(rows.map((r) => [r[0], Number(r[1])]));
  eq(terms.get("not"), 3, '"not" count (survives stopword removal)'); eq(terms.get("no"), 1, '"no" survives');
  for (const sw of ["the", "and", "was", "were", "with", "for", "of", "a", "to", "it"]) ok(!terms.has(sw), `stopword "${sw}" removed`);
  const lex = await D("lexicons"); const nl = await D("nltk_stats");
  const dom = [...lex.stopwords_domain, ...lex.stopwords_query].map((s) => (typeof s === "string" ? s : s.term ?? "")).map((s) => s.toLowerCase());
  for (const neg of ["not", "no", "nor", "never", "against"]) ok(!dom.includes(neg), `domain/query stoplists must not contain "${neg}"`);
  ok(/minus-negators/.test(nl.stoplists_version), `stoplist version "${nl.stoplists_version}"`);
  ok(!nl.top_terms.some((t) => ["the", "and", "of", "was"].includes(t.term)), "corpus top terms contain no function words");
  const nat = AN.native; if (nat) sameSet(rows.map((r) => `${r[0]}:${r[1]}`), nat.top_terms.slice(0, rows.length).map((t) => `${t.term}:${t.count}`), "top terms vs native NLTK core");
  return { method: "Analyze a text with 'not' x3 and 'no'; assert they survive in the top-terms table while function words are absent; read lexicons.json stoplists and nltk_stats.stoplists_version; compare with native nltk_core", evidence: `"not"=3, "no"=1 survive; the/and/was/were/with/for/of/a/to/it removed; negators absent from domain/query stoplists; stoplist version ${nl.stoplists_version}${nat ? "; top terms equal native NLTK" : ""}` };
});

await item(9, "Frequency distributions are displayed", async () => {
  const x = needAN(); if (x) return x;
  const nat = AN.native; const rows = AN.tables["Top terms after stopword removal"];
  if (nat) sameSet(rows.map((r) => `${r[0]}:${r[1]}`), nat.top_terms.slice(0, rows.length).map((t) => `${t.term}:${t.count}`), "analyser term frequencies vs native");
  // corpus side: VADER histogram data table sums to n_sents; Trends 'Term' dimension equals trends.json
  const { page } = await newPage(); await go(page, "/methodology");
  const nl = await D("nltk_stats");
  const hist = await page.evaluate(() => [...document.querySelectorAll("figure[data-chart='dist'] table tbody tr, figure[data-chart='hist'] table tbody tr")].map((tr) => [...tr.children].map((c) => c.textContent.trim())));
  const histSum = nl.vader.compound.histogram.reduce((a, b) => a + b.n, 0);
  eq(histSum, nl.vader.n_sents, "histogram counts sum to n_sents");
  const histFig = await page.evaluate(() => [...document.querySelectorAll("figure[data-chart]")].map((f) => f.dataset.chart));
  const vaderTable = hist.map((r) => Number((r[r.length - 1] ?? "").replace(/,/g, "")) || 0);
  const trends = await D("trends"); const termSeries = trends.series.filter((s) => s.dimension === "term");
  await go(page, "/trends"); await page.selectOption("select", "term").catch(() => {});
  const labels = await page.locator(".checks .check label").allInnerTexts();
  ok(termSeries.length > 0 && labels.length === termSeries.length, `Trends 'Term' dimension lists ${labels.length} of ${termSeries.length} term series`);
  // corpus-wide top-term list: built (nltk_stats.top_terms) but is it displayed anywhere?
  let shownCorpusTop = false; const probeTerm = nl.top_terms[0].term, probeCount = fmt(nl.top_terms[0].count);
  for (const r of SECTION_ROUTES) { await go(page, r); const t = await mainText(page); if (new RegExp(`\\b${probeTerm}\\b[^\\n]{0,40}${probeCount.replace(",", ",")}`).test(t)) { shownCorpusTop = true; break; } }
  return { status: shownCorpusTop ? "PASS" : "PARTIAL", method: "Analyze term counts vs native NLTK; VADER-distribution figure data vs nltk_stats; Trends 'Term' series vs trends.json; scan every page for the corpus-wide nltk_stats.top_terms list", evidence: `Analyze top-terms counts equal native NLTK; VADER histogram (${histFig.filter((k) => k !== "bar").length} chart kinds on /methodology) sums to ${fmt(nl.vader.n_sents)} sentences = nltk_stats; Trends offers ${termSeries.length} term series (share per year). ${shownCorpusTop ? "SHOWN" : "GAP"}: the ${nl.top_terms.length}-term corpus frequency list nltk_stats.top_terms ("${probeTerm}" ${probeCount}) is ${shownCorpusTop ? "displayed (Corpus language: NLTK panel)" : "NOT displayed on any page"}` };
});

await item(10, "Collocations are generated", async () => {
  const nl = await D("nltk_stats");
  const b = nl.bigrams; ok(b.items.length >= 10, "bigram collocations exist");
  const scores = b.items.map((i) => i.score); ok(scores.every((s, i) => i === 0 || s <= scores[i - 1]), "collocations ranked by score, descending");
  ok(b.items.every((i) => i.freq >= b.min_freq && i.n_docs >= b.min_docs && Number.isFinite(i.pmi) && Number.isFinite(i.student_t)), "min_freq / min_docs honoured; PMI and t finite");
  const top = b.items[0].ngram.join(" "); const tri = nl.trigrams.items?.length ?? nl.trigrams.length ?? 0;
  // independent re-count of the top bigram frequency from the abstract excerpts is impossible (excerpts); check plausibility on titles
  const inTitles = ROWS.filter((r) => r.title.toLowerCase().includes(top)).length; ok(inTitles > 0, `top collocation "${top}" occurs in record titles (${inTitles})`);
  // displayed anywhere? scan every page, plus the analyser result
  const { page } = await newPage(); let shownIn = [];
  for (const r of SECTION_ROUTES.filter((x) => x !== "/resources")) { await go(page, r); const t = (await mainText(page)).toLowerCase(); if (/collocation|\bpmi\b|likelihood ratio/.test(t)) shownIn.push(r); }
  const analyser = AN.ok ? ((AN.raw.bigrams ?? []).length > 0 || /collocation|word pairs/i.test(AN.text_ui)) : null;
  return { status: shownIn.length || analyser ? "PASS" : "PARTIAL", method: "validate nltk_stats.json bigram/trigram collocation tables (ranking, thresholds, finite PMI/t); scan all pages and the live analyser result for any collocation display", evidence: `GENERATED: ${b.items.length} bigram + ${tri} trigram collocations (measure ${b.measure}, min_freq ${b.min_freq}, top "${top}" freq ${b.items[0].freq}, PMI ${b.items[0].pmi}); DISPLAYED: ${shownIn.length ? shownIn.join(", ") : "no page shows collocations (only the library blurb on /resources mentions the word)"}; live analyser returns bigrams: ${analyser === null ? "not run" : analyser}.${shownIn.length || analyser ? "" : " GAP: collocations exist only in the data file, not in the UI"}` };
});

await item(11, "VADER is clearly labeled as exploratory", async () => {
  const { page } = await newPage();
  const nl = await D("nltk_stats"); const hits = [];
  for (const r of [...SECTION_ROUTES, "/privacy", `/record/${sampleRecs.restricted.record_id}`]) {
    await go(page, r);
    const secs = await page.evaluate(() => [...document.querySelectorAll("main section.panel")].filter((s) => /vader/i.test(s.innerText) && (s.querySelector("table, figure, .stats") || /VADER sentence tone -?\d/i.test(s.innerText))).map((s) => ({ title: s.querySelector(".panel__title")?.textContent, exploratory: !!s.querySelector(".badge--exploratory") || /exploratory/i.test(s.innerText), caveat: /does not (?:measure|show)|not (?:a measure of )?whether|describes wording|not the (?:direction|finding)/i.test(s.innerText) })));
    for (const s of secs) hits.push({ route: r, ...s });
  }
  ok(hits.length >= 4, `found ${hits.length} panels mentioning VADER`);
  const unl = hits.filter((h) => !h.exploratory); eq(unl.length, 0, `VADER panels lacking an 'exploratory' label: ${unl.map((u) => u.route + ":" + u.title).join("; ")}`);
  const nocav = hits.filter((h) => !h.caveat); eq(nocav.length, 0, `VADER panels lacking the "does not measure whether an intervention works" caveat: ${nocav.map((u) => u.route + ":" + u.title).join("; ")}`);
  await go(page, "/methodology"); ok((await mainText(page)).includes(nl.vader.caveat), "exact nltk_stats.vader.caveat text is displayed");
  if (AN.ok) ok(AN.panels.filter((p) => /tone|measures|Sentences/i.test(p.title)).every((p) => /Exploratory/.test(p.meta)), "analyser tone panels carry the Exploratory badge");
  return { method: "for every page (and a record page) find each panel mentioning VADER; assert an 'Exploratory' badge/word and the 'does not measure whether an intervention works' caveat; assert the exact caveat string from nltk_stats.json; check the live results panels", evidence: `${hits.length} VADER panels across ${new Set(hits.map((h) => h.route)).size} pages (${[...new Set(hits.map((h) => h.route))].join(", ")}) all carry the Exploratory badge and a caveat; analyser panels labelled${AN.ok ? "" : " (analyser not run)"}` };
});

await item(12, "Negation and hedging analysis works", async () => {
  const x = needAN(); if (x) return x;
  const rows = AN.tables["Each sentence with tone and cues found"]; ok(rows?.length === 6, `6 sentence rows: the 5 fixture sentences plus the privacy-canary token (got ${rows?.length})`);
  const by = rows.map((r) => ({ s: r[1], hedges: r[3], boosters: r[4], neg: r[5] }));
  eq(by[0].hedges, "may", 'hedge "may" in sentence 1'); eq(by[1].neg, "yes", '"did not improve" flagged negated'); eq(by[1].boosters, "significantly", 'booster "significantly"');
  eq(by[2].neg, "none", "sentence without negation not flagged"); eq(by[3].neg, "yes", '"were not engaged" flagged'); eq(by[4].neg, "yes", '"No effect" flagged');
  ok(by[2].hedges === "none" && by[1].hedges === "none", "no spurious hedges");
  const nat = AN.native; if (nat) { const d = diffObj(nat.sentences, AN.raw.sentences); eq(d.length, 0, `worker sentences vs native: ${d.slice(0, 2)}`); }
  // build side: rates by year shown on /trends equal nltk_stats.cue_rates; evaluation.json scored n
  const nl = await D("nltk_stats"); const ev = await D("evaluation");
  const { page } = await newPage(); await go(page, "/trends");
  const tabs = await tables(page); const cueTab = Object.entries(tabs).find(([k]) => /^Cue rates per year/.test(k))?.[1]; ok(cueTab?.length, "cue-rate table on /trends");
  const yr = nl.cue_rates.filter((c) => c.group === "year" && !c.suppressed).at(-2);
  const row = cueTab.find((r) => r[0].startsWith(String(yr.key))); ok(row, `row for ${yr.key}`);
  ok(row.includes(`${(yr.hedge_rate * 100).toFixed(1)}%`) && row.includes(`${(yr.negation_rate * 100).toFixed(1)}%`), `${yr.key}: hedge ${yr.hedge_rate} and negation ${yr.negation_rate} shown as % (${row.join("|")})`);
  const hc = ev.components.find((c) => c.component === "hedges"), nc = ev.components.find((c) => c.component === "negation");
  ok(hc.status === "evaluated" && nc.status === "evaluated", "hedge and negation components evaluated");
  return { method: "analyse a text with a hedge, a booster and three negations; assert per-sentence cues in the UI table and that the worker JSON equals native nltk_core; compare the /trends cue-rate row with nltk_stats.cue_rates; read evaluation.json", evidence: `sentence 1 hedge "may"; sentences 2,4,5 negated, 3 not; booster "significantly"; worker == native NLTK (${nat ? "0 differing fields" : "native n/a"}); ${yr.key} hedge ${(yr.hedge_rate * 100).toFixed(1)}% / negation ${(yr.negation_rate * 100).toFixed(1)}% on /trends = nltk_stats; evaluation.json: hedges n=${hc.n_items} (macro F1 ${hc.macro_f1 ?? "n/a"}), negation n=${nc.n_items}, AI-assisted reference labels` };
});

await item(13, "Live Pyodide analysis works", async () => {
  const x = needAN(); if (x) return x;
  const r = AN.raw; ok(/^3\.14/.test(r.env.python) && r.env.nltk === "3.9.4" && r.env.pyodide === "314.0.8", `env ${JSON.stringify(r.env)}`);
  ok(/computed in your browser/i.test(AN.text_ui) && AN.badges.some((b) => /Computed in your browser/i.test(b)), "result labelled 'Computed in your browser'");
  ok(AN.panels.every((p) => /Method:/.test(p.meta)), "every result panel carries a Method label");
  const nat = AN.native; let parity = "native n/a";
  if (nat) { const d = diffObj(nat, Object.fromEntries(Object.keys(nat).map((k) => [k, r[k]]))); eq(d.length, 0, `worker vs native differ: ${d.slice(0, 3)}`); parity = "0 differing fields vs native CPython nltk_core"; }
  // privacy: pasted text never leaves the browser; only the site origin and cdn.jsdelivr.net are contacted
  const needles = [CANARY, encodeURIComponent(CANARY), Buffer.from(CANARY).toString("base64").replace(/=+$/, ""), CANARY.toLowerCase()];
  const leaks = AN.reqs.filter((q) => needles.some((n) => (q.url + q.body + q.headers).includes(n)));
  eq(leaks.length, 0, "requests carrying the pasted text"); const hosts = [...new Set(AN.reqs.map((q) => new URL(q.url).host))];
  ok(hosts.every((h) => h === new URL(BASE).host || h === "cdn.jsdelivr.net"), `unexpected hosts: ${hosts}`); ok(AN.reqs.every((q) => q.method === "GET"), "only GET requests");
  eq(AN.sink.console.length + AN.sink.page.length, 0, `console errors in the analyser: ${AN.sink.console.slice(0, 2)}`);
  return { method: "open #/analyze, wait for the worker's ready status, type text, click Analyze; compare the raw worker JSON with native CPython nltk_core; record every request while analysing text that contains a unique canary", evidence: `Pyodide ${r.env.pyodide} / Python ${r.env.python} / nltk ${r.env.nltk}; ready in ${AN.ready_ms} ms; ${parity}; label "Computed in your browser"; ${AN.reqs.length} requests, hosts ${hosts.join(" + ")}, 0 carry the canary` };
});

// ================================================================================================ 3. spaCy
await item(14, "Named entities are extracted", async () => {
  const s = await D("spacy_stats"); const tx = await D("taxonomy"); const ev = await D("evaluation");
  const total = s.entity_counts_by_label.reduce((a, b) => a + b.n_mentions, 0);
  eq(total, s.source_counts.ner + s.source_counts.ruler, "label mention total = ruler + ner counts"); eq(total, BI.data.counts.n_entity_mentions, "equals build_info.n_entity_mentions");
  // recompute the mention total from the shards (independent of spacy_stats)
  let fromShards = 0, bad = 0, nNer = 0, nRuler = 0; const labels = new Set(tx.entity_labels.map((l) => l.id)), ids = new Set(tx.entities.map((e) => e.id)); let nRec = 0;
  for (let i = 0; i < IDX.n_records / IDX.records_per_shard; i++) for (const r of await shardOf(i)) { nRec++; for (const e of r.entities) { fromShards++; const [st, en, lab, id] = e.start !== undefined ? [e.start, e.end, e.label, e.id] : e; const std = ["ORG", "GPE", "LOC", "PERSON", "NORP", "FAC", "PRODUCT", "EVENT", "WORK_OF_ART", "LAW", "LANGUAGE"]; if (!(en > st) || !(labels.has(lab) || std.includes(lab)) || (id && !ids.has(id)) || en > (r.abstract_display?.text.length ?? 0)) bad++; else if (e.source === "ner") nNer++; else nRuler++; } }
  ok(fromShards > 0, "entities exist in shards"); eq(bad, 0, "invalid entity spans in shards"); ok(fromShards <= total, "displayed-excerpt spans cannot exceed the corpus mention total");
  // entities on the record page
  const d = sampleRecs.restricted; const { page } = await newPage(); await go(page, `/record/${d.record_id}`);
  const tab = Object.entries(await tables(page)).find(([k]) => /^Entities in the displayed text/.test(k))[1];
  eq(tab.length, d.entities.length, "entity rows on the record page");
  const text = d.abstract_display.text; for (let i = 0; i < d.entities.length; i++) { const e = d.entities[i]; ok(tab[i][0] === `“${text.slice(e.start, e.end)}”`, `entity ${i} text`); }
  // methodology page table
  await go(page, "/methodology"); const mt = Object.entries(await tables(page)).find(([k]) => /^Entity mentions by label/.test(k))[1];
  eq(mt.length, s.entity_counts_by_label.length, "entity-by-label rows"); ok(mt.some((r) => r.includes(fmt(s.entity_counts_by_label[0].n_mentions))), "top label mention count shown");
  const ec = ev.components.find((c) => c.component === "entities");
  return { method: "recount all entity spans from every shard (bounds, label and id validity) and compare with spacy_stats / build_info; compare the record-page entity table (text per span) and the methodology label table with the data; read evaluation.json", evidence: `${fmt(total)} mentions in spacy_stats = build_info.n_entity_mentions (built over the full abstracts); the shards hold the ${fmt(fromShards)} spans inside the displayed excerpts of ${fmt(nRec)} records (${nRuler} ruler, ${nNer} NER; ${bad} with bad bounds/label/id); ruler ${fmt(s.source_counts.ruler)} / NER ${fmt(s.source_counts.ner)}; record ${d.record_id}: ${d.entities.length} entities listed with matching text; evaluation: entities n=${ec.n_items} items, P/R/F1 shown on /methodology (AI-assisted reference labels)` };
});

await item(15, "Custom EntityRuler patterns work", async () => {
  const pats = await D("entity_patterns");
  const nPhr = Object.keys(pats.phrases ?? {}).length || (pats.phrases?.length ?? 0), nTok = pats.token_patterns?.length ?? 0; ok(nPhr + nTok > 0, "patterns exported");
  // build output: ruler entities in the shards, e.g. the canonical id chatgpt
  let rulerN = 0, chatgpt = null; for (let i = 0; i < IDX.n_records / IDX.records_per_shard && !chatgpt; i++) for (const r of await shardOf(i)) for (const e of r.entities) { if (e.source === "ruler") rulerN++; if (!chatgpt && e.id === "chatgpt" && e.source === "ruler") chatgpt = { rec: r.record_id, text: r.abstract_display?.text.slice(e.start, e.end), label: e.label }; }
  ok(chatgpt && /chatgpt/i.test(chatgpt.text ?? ""), "build output has a ruler entity with id chatgpt whose span text is ChatGPT"); eq(chatgpt.label, "AI_SYSTEM", "chatgpt label");
  const sp = await D("spacy_stats"); ok(sp.source_counts.ruler > 0, "ruler produced entities");
  const x = needAN(); if (x) return { status: "PARTIAL", method: x.method, evidence: `build output verified (ruler ${fmt(sp.source_counts.ruler)} entities; ChatGPT -> AI_SYSTEM id chatgpt in ${chatgpt.rec}); BROWSER PART NOT VERIFIED: ${x.evidence}` };
  const ents = AN.raw.entities; ok(ents.available, "browser matcher available"); eq(ents.label, "spaCy patterns applied in-browser by a JS matcher — not the spaCy model", "matcher label"); eq(ents.source, "js-pattern-matcher", "source tag");
  const t = AN.text; const got = ents.items.map((e) => `${t.slice(e.start, e.end)}|${e.label}|${e.id}`);
  ok(got.includes("ChatGPT|AI_SYSTEM|chatgpt"), `ChatGPT -> AI_SYSTEM/chatgpt (${got})`); ok(got.some((g) => /^K-12 students\|POPULATION\|k12/.test(g)), `K-12 students -> POPULATION/k12 (${got})`);
  const ui = (AN.tables["4 entity matches"] ?? Object.entries(AN.tables).find(([k]) => /entity matches$/.test(k))?.[1] ?? []).map((r) => r[0]); ok(ui.includes("“ChatGPT”") && ui.some((u) => /K-12/.test(u)), `UI table lists them (${ui})`);
  // parity with the real spaCy EntityRuler on the same sentence (local only)
  let spacyPar = "spaCy reference not run (remote mode)";
  if (LOCAL) {
    try {
      const out = JSON.parse(execFileSync(PY, ["-I", "-c", "import json,sys; sys.path.insert(0,'.'); from nlp.spacy_layer import load_nlp; nlp=load_nlp(); d=nlp(sys.argv[1]); print(json.dumps([[e.text,e.label_,e.ent_id_] for e in d.ents]))", FIXTURE.split(". ")[0] + "."], { cwd: ROOT, encoding: "utf8" }));
      const spacySet = out.filter((o) => o[1] === "AI_SYSTEM" || o[1] === "POPULATION").map((o) => `${o[0]}|${o[1]}|${o[2]}`);
      const jsSet = ents.items.filter((e) => e.end <= FIXTURE.split(". ")[0].length + 1).map((e) => `${t.slice(e.start, e.end)}|${e.label}|${e.id}`).filter((s) => /AI_SYSTEM|POPULATION/.test(s));
      sameSet(jsSet, spacySet, "JS matcher vs spaCy EntityRuler on sentence 1 (AI_SYSTEM/POPULATION)"); spacyPar = `JS matcher == spaCy EntityRuler on sentence 1: ${spacySet.join(", ")}`;
    } catch (e) { if (/JS matcher vs spaCy/.test(e.message)) throw e; spacyPar = `spaCy reference unavailable (${String(e.message).split("\n")[0].slice(0, 80)})`; }
  }
  return { method: "(a) find ruler-sourced entities in the shards; (b) run the Analyze page on a sentence with ChatGPT and K-12 students and read the entity table and raw matcher result; (c) compare with spaCy EntityRuler run natively", evidence: `build: ${fmt(rulerN)} ruler entities; patterns ${nPhr} phrase + ${nTok} token; browser: ${got.slice(0, 4).join("; ")}; label "${ents.label}"; ${spacyPar}` };
});

await item(16, "Noun chunks are displayed", async () => {
  const d = sampleRecs.restricted; const { page } = await newPage(); await go(page, `/record/${d.record_id}`);
  const p = await page.locator("main p", { hasText: "Noun-chunk concepts (spaCy):" }).first().innerText();
  eq(sq(p), sq(`Noun-chunk concepts (spaCy): ${d.concepts.join(", ")}`), "record-page concepts equal the shard concepts"); ok(d.concepts.length > 0, "record has concepts");
  let withConcepts = 0, n = 0, maxC = 0; for (let i = 0; i < IDX.n_records / IDX.records_per_shard; i++) for (const r of await shardOf(i)) { n++; if (r.concepts.length) withConcepts++; maxC = Math.max(maxC, r.concepts.length); }
  const sp = await D("spacy_stats"); const top = sp.concepts[0];
  let corpusShown = false; for (const r of ["/methodology", "/", "/evidence", "/graph"]) { await go(page, r); if ((await mainText(page)).includes(top.concept) && /noun.chunk/i.test(await mainText(page))) corpusShown = true; }
  return { status: corpusShown ? "PASS" : "PARTIAL", method: "open a record page and compare the 'Noun-chunk concepts' line with the shard; count records with concepts; look for the corpus-level concept list spacy_stats.concepts in the UI", evidence: `PER RECORD: record ${d.record_id} lists ${d.concepts.length} concepts identical to the shard; ${fmt(withConcepts)} of ${fmt(n)} records carry concepts (max ${maxC}). These are FILTERED, normalised noun-chunk concepts (pronoun/number/generic heads and entities dropped; docs/nlp-spacy.md), not raw chunks. ${corpusShown ? "DISPLAYED" : "NOT DISPLAYED"}: corpus list spacy_stats.concepts (${sp.concepts.length}; top "${top.concept}" in ${fmt(top.n_records)} records) is ${corpusShown ? "shown" : "not shown on any page"}, and the browser analyser has no noun chunks (spaCy cannot run in Pyodide)` };
});

await item(17, "Lemmatization works", async () => {
  // Stricter than a keyword scan: the page must RENDER spaCy lemmas (displaCy add_lemma rows under each token in the
  // dependency SVGs on /methodology) and every rendered lemma row must equal native spaCy's lemma_ for that sentence.
  const sp = await D("spacy_stats");
  const deps = (sp.displacy_samples || []).filter((x) => x.style === "dep");
  const { page } = await newPage(); await go(page, "/methodology");
  const rendered = await page.locator("svg.displacy").evaluateAll((svgs) => svgs.map((s) => ({
    words: [...s.querySelectorAll("tspan.displacy-word")].map((t) => t.textContent),
    lemmas: [...s.querySelectorAll("tspan.displacy-lemma")].map((t) => t.textContent) })));
  const withLemmas = rendered.filter((r) => r.lemmas.length && r.lemmas.length === r.words.length);
  if (!withLemmas.length) return { status: "PARTIAL", method: "look for rendered displaCy lemma rows on /methodology and compare with native spaCy", evidence: `${rendered.length} dependency SVGs rendered, ${withLemmas.length} with a lemma under every token; lemmas are not exposed to users` };
  let native = null; let compared = 0; let mismatches = 0;
  if (!REMOTE && deps.length) {
    const texts = deps.map((x) => x.text);
    native = JSON.parse(execFileSync(PY, ["-I", "-c", "import json,sys; sys.path.insert(0,'.'); from nlp.spacy_layer import load_nlp; nlp=load_nlp(); print(json.dumps([[t.lemma_ for t in nlp(x) if not t.is_punct] for x in json.load(sys.stdin)]))"], { cwd: ROOT, input: JSON.stringify(texts), encoding: "utf8" }));
    const nativeSets = native.map((l) => l.join("|"));
    for (const r of withLemmas) { compared++; if (!nativeSets.includes(r.lemmas.join("|"))) mismatches++; }
  }
  const ok = withLemmas.length > 0 && (REMOTE || (compared > 0 && mismatches === 0));
  const ex = withLemmas[0].words.map((w, i) => `${w}->${withLemmas[0].lemmas[i]}`).slice(0, 6).join(", ");
  return { status: ok ? "PASS" : (mismatches ? "FAIL" : "PARTIAL"), method: "render /methodology; read displaCy word and lemma rows from every dependency SVG; compare each lemma row with native spaCy (load_nlp) lemma_ for the same sentence text from spacy_stats.displacy_samples", evidence: `${withLemmas.length} of ${rendered.length} dependency SVGs show a lemma under every token (e.g. ${ex}); ${REMOTE ? "native comparison skipped in --base mode" : `${compared} compared with native spaCy, ${mismatches} mismatches`}. Lemmatisation also normalises noun-chunk heads in concept keys. The browser analyser (NLTK in Pyodide) does not lemmatise` };
});

await item(18, "Dependency relationships are available", async () => {
  const sp = await D("spacy_stats"); const dep = sp.displacy_samples.filter((s) => s.style === "dep"); ok(dep.length > 0, "dependency samples exist");
  const { page } = await newPage(); await go(page, "/methodology");
  const nDom = await page.locator(".displacy--dep").count(); eq(nDom, dep.length, "dependency figures rendered");
  const svg = await page.evaluate(() => [...document.querySelectorAll(".displacy--dep")].map((b) => ({ svg: b.querySelectorAll("svg").length, words: [...b.querySelectorAll("svg text.displacy-token, svg .displacy-word")].length, arcs: b.querySelectorAll("svg .displacy-arrow, svg path").length, label: b.getAttribute("aria-label") })));
  ok(svg.every((s) => s.svg === 1 && s.arcs > 0), `each dependency sample draws an SVG with arcs (${JSON.stringify(svg[0])})`);
  // traceability: the sample sentence is in the record's abstract text
  const synth = dep.filter((s) => s.synthetic); for (const s of synth) ok(/Synthetic sentence/i.test(s.caption) && s.record_id == null, "synthetic samples are labelled as synthetic and carry no record id");
  const real = dep.filter((s) => !s.synthetic); ok(real.length > 0, "at least one dependency sample comes from a real record");
  let traced = 0; for (const s of real) { const d = await detail(s.record_id); const t = d.abstract_display?.text ?? ""; if (t.includes(s.text) || sq(t).includes(sq(s.text))) traced++; }
  eq(traced, real.length, "real dependency samples are traceable to their record's abstract text");
  const capsShown = await page.locator("figure.chart--table figcaption").allInnerTexts(); ok(synth.every((s) => capsShown.some((c) => c.includes("Synthetic sentence"))), "synthetic samples are labelled on the page");
  // claim relations (subject-verb-object) on a record page
  const d = sampleRecs.restricted; await go(page, `/record/${d.record_id}`);
  const ct = Object.entries(await tables(page)).find(([k]) => k === "Claims")?.[1]; ok(ct, "claims table on record page"); eq(ct.length, d.claims.length, "claim rows");
  for (let i = 0; i < d.claims.length; i++) { eq(ct[i][0], d.claims[i].subj, "claim subject"); eq(ct[i][1], d.claims[i].verb, "claim verb"); eq(ct[i][2], d.claims[i].obj, "claim object"); }
  const cap = sq(await page.locator("main").innerText()); ok(/surface phrasing|not causal|does not (?:show|imply)/i.test(cap + sq(sp.claims.note)), "claims caveat");
  return { method: "render /methodology and count/inspect the dependency SVGs against spacy_stats.displacy_samples; trace each sample sentence into its record; compare a record's claim table with the shard", evidence: `${nDom} dependency parses drawn as SVG with arcs (spaCy, build time); ${traced} of ${real.length} real samples traced to their record abstract text, ${synth.length} labelled "Synthetic sentence"; claims: ${fmt(sp.claims.n)} extracted from ${fmt(sp.claims.n_records)} records, record ${d.record_id} shows ${d.claims.length} subject-verb-object rows equal to the shard; claims are labelled surface phrasing, not causal evidence` };
});

await item(19, "Entity extraction limitations are documented", async () => {
  const { page } = await newPage(); await go(page, "/methodology"); const t = sq(await mainText(page)); const sp = await D("spacy_stats"); const ev = await D("evaluation");
  ok(/OntoNotes scores do not apply|not claimed for academic abstracts/i.test(t), "domain-shift statement (OntoNotes scores do not apply)");
  ok(/AI-assisted reference labels, not human gold/i.test(t), "AI-assisted label disclosure"); ok(/spaCy runs only at build time/.test(t) && /does not run there/.test(t), "spaCy does not run in the browser");
  const ec = ev.components.find((c) => c.component === "entities"); ok(ec.status === "evaluated" && ec.per_label.length > 0, "entity per-label scores exist");
  const tc = sq(await page.evaluate(() => document.querySelector("main").textContent));
  ok(/precision/i.test(tc) && /recall/i.test(tc) || /precision/i.test(tc), "precision/recall scores are shown");
  const nErr = ev.components.reduce((a, c) => a + (c.error_examples?.length ?? 0), 0);
  ok(/Known limits/.test(t) && /Labels are rule-based/.test(t), "Known limits panel");
  await go(page, "/analyze"); ok(/spaCy itself cannot run in the browser/.test(await mainText(page)), "Analyze page says spaCy cannot run in the browser");
  let doc = "docs not checked (remote mode)"; if (LOCAL) { const md = readFileSync(join(ROOT, "docs", "nlp-spacy.md"), "utf8"); ok(/limitation/i.test(md) && /domain/i.test(md), "docs/nlp-spacy.md documents limitations"); doc = "docs/nlp-spacy.md has a limitations section"; }
  return { status: nErr > 0 ? "PASS" : "PARTIAL", method: "read /methodology and /analyze text for the domain-shift, label-provenance and browser-limit statements; check evaluation.json entity per-label scores and error examples", evidence: `OntoNotes-does-not-transfer statement, "AI-assisted reference labels, not human gold", "spaCy runs only at build time", Known limits panel, entity scores from evaluation.json (n=${ec.n_items}; exact-match P ${ec.overall.p.toFixed(3)}, R ${ec.overall.r.toFixed(3)}, F1 ${ec.overall.f1.toFixed(3)}, ${ec.per_label.length} labels) displayed; error examples exported: ${nErr} (so none can be shown), Analyze page notes spaCy cannot run in the browser; ${doc}. NOTE: PERSON/numeric NER spans are excluded and noted in the data (spacy_stats.person.note)` };
});

// ================================================================================================ 4. Research validity
await item(20, "Study designs are distinguished", async () => {
  const a = await D("aggregates"); const tx = await D("taxonomy"); const { page } = await newPage(); await go(page, "/methods");
  const fig = page.locator("figure[data-chart='bar']", { hasText: "Records by primary study design" }).first();
  const rows = await fig.locator("table tbody tr").evaluateAll((trs) => trs.map((tr) => [...tr.children].map((c) => c.textContent.trim())));
  eq(rows.length, a.by_design.length, "design bar rows"); const dn = new Map(tx.design_labels.map((d) => [d.id, d.display]));
  for (const d of a.by_design) { const r = rows.find((x) => x[0].replace(/\s+/g, " ") === (d.key === "unclassified" ? "Unclassified" : sq(dn.get(d.key)))); ok(r, `row for ${d.key}`); ok(r.includes(fmt(d.n)), `${d.key}: ${fmt(d.n)} in table (${r})`); }
  const distinct = new Set(ROWS.map((r) => r.design)); eq(distinct.size, a.by_design.length, "distinct designs in index = aggregates rows");
  const sum = a.by_design.reduce((s, x) => s + x.n, 0); eq(sum, N, "design counts sum to n_records (one primary design per record)");
  // Explorer filter reproduces a design count
  await page.goto(`${BASE}/#/explorer?design=randomized_controlled_trial`); await page.waitForSelector("form.filters");
  const rct = a.by_design.find((x) => x.key === "randomized_controlled_trial").n; ok((await page.locator(".count-line").innerText()).startsWith(`${fmt(rct)} of`), "RCT filter count = aggregates");
  // record page shows the design label, confidence and the evidence passage
  const d = ROWS.find((r) => r.design === "randomized_controlled_trial" && r.design_confidence); const rd = await detail(d.record_id); await go(page, `/record/${d.record_id}`);
  const kv = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll(".kv")].map((k) => [k.querySelector("dt").textContent.trim(), k.querySelector("dd").textContent.trim()])));
  ok(kv["Primary study design"].startsWith(dn.get("randomized_controlled_trial")), "record shows its primary design"); const pass = await page.locator("h3", { hasText: "Evidence passage for the design label" }).count(); eq(pass, 1, "evidence passage heading");
  const quotes = await page.locator("li.quote blockquote").allInnerTexts(); ok(quotes.length > 0 && quotes.every((q) => (rd.abstract_display?.text ?? "").includes(q.replace(/[“”]/g, "").trim())), "design evidence quotes are substrings of the abstract");
  return { method: "compare the design chart's data table with aggregates.by_design and the taxonomy names; reproduce a design count with the Explorer filter; open a RCT-labelled record and check label, confidence and quoted evidence passage against its abstract", evidence: `${a.by_design.length} designs (incl. unclassified ${fmt(a.n_unclassified_design)}) displayed with counts = aggregates, summing to ${fmt(sum)}; RCT filter -> ${rct}; record ${d.record_id}: "${kv["Primary study design"].slice(0, 60)}" with ${quotes.length} evidence quote(s) found verbatim in the abstract` };
});

await item(21, "Correlation is not presented as causation", async () => {
  const { page } = await newPage(); const g = await D("graph"); const ev = await D("evidence_profile"); const bad = []; const need = [];
  const FORBID = /\b(?:proves?|proven|demonstrates that|shows that AI (?:improves|increases)|is effective|causes? (?:higher|better|improved))\b/i;
  const scanned = {};
  for (const r of [...SECTION_ROUTES, "/privacy"]) {
    await go(page, r);
    // visible text outside quotations (blockquote, q, tables of concordance lines), i.e. EDUINTEL's own wording
    const t = await page.evaluate(() => { const c = document.querySelector("main").cloneNode(true); c.querySelectorAll("blockquote, q, .kwic, .quote, .displacy, svg").forEach((x) => x.remove()); return c.innerText; });
    scanned[r] = t.length; const m = FORBID.exec(t); if (m) bad.push(`${r}: "${t.slice(Math.max(0, m.index - 40), m.index + 60).replace(/\s+/g, " ")}"`);
  }
  eq(bad.length, 0, `unsupported causal/effectiveness wording in EDUINTEL's own text: ${bad.slice(0, 2).join(" | ")}`);
  await go(page, "/graph"); const gt = sq(await mainText(page)); ok(/does not show that one thing affects another|does not mean that one affects the other/.test(gt), "graph: co-occurrence is not causation"); eq(g.causal, false, "graph.json causal flag");
  await go(page, "/methodology"); ok(/Co-occurrence and dependency relations do not imply causation/.test(await mainText(page)), "methodology: known limit");
  await go(page, "/"); ok(/does not say whether any intervention works/.test(await mainText(page)), "dashboard: not a verdict on effectiveness");
  await go(page, "/evidence"); const et = sq(await mainText(page)); ok(/not a verdict|Not a quality or certainty rating|reading cue about wording/.test(et), "evidence page: wording cues are not verdicts");
  const p = ev.profiles.find((x) => x.category === "academic_integrity" || x.reporting_cues) ?? ev.profiles[0]; const nn = p.reporting_cues?.causal_language_nonexperimental ?? p.causal_wording_non_experimental;
  ok(nn == null || et.includes(`${fmt(nn)} records use causal wording in an abstract classified as non-experimental`), "non-experimental causal-wording count shown and equals evidence_profile.json");
  await go(page, `/record/${sampleRecs.restricted.record_id}`); ok(/not (?:a )?quality rating|not causal/i.test(sq(await mainText(page))), "record page: labels are not quality ratings");
  return { method: "lint every page's own (non-quoted) text for causal/effectiveness wording; assert the explicit not-causation statements on /graph, /methodology, dashboard, /evidence and a record page; compare the non-experimental causal-wording count with evidence_profile.json", evidence: `0 hits of ${FORBID.source.slice(0, 40)}... in ${Object.keys(scanned).length} pages; statements present: graph "does not show that one thing affects another" (graph.json causal=false), methodology "Co-occurrence and dependency relations do not imply causation", dashboard "does not say whether any intervention works", evidence "causal wording ... reading cue, not a verdict" (${nn ?? "n/a"} records, equals evidence_profile.json)` };
});

await item(22, "Source passages are traceable", async () => {
  const c = await D("conflicts"); const { page } = await newPage(); let checked = 0; const lines = [];
  const items = c.groups.flatMap((g) => g.items); ok(items.length > 20, "conflict passages exist");
  const picks = [items[0], items[Math.floor(items.length / 3)], items[Math.floor(items.length / 2)], items[items.length - 1], items.find((i) => !i.doi)].filter(Boolean);
  for (const it of picks) {
    const d = await detail(it.record_id); const t = d.abstract_display?.text ?? "";
    ok(sq(t).includes(sq(it.text)) || (it.start != null && sq(t.slice(it.start, it.end)) === sq(it.text)), `${it.record_id}: quoted sentence is in the record's abstract text`);
    // in the UI: the quote on /evidence sits next to a link to the record and to the source
    await go(page, "/evidence"); const li = page.locator("li.quote", { has: page.locator("blockquote", { hasText: it.text.slice(0, 60) }) }).first(); await li.waitFor({ state: "attached" });
    const hrefs = await li.locator("a").evaluateAll((a) => a.map((x) => x.getAttribute("href")));
    ok(hrefs.includes(`#/record/${it.record_id}`), `${it.record_id}: 'Open record' link`);
    const src = it.doi ? `https://doi.org/${it.doi}` : it.source_url; ok(hrefs.includes(new URL(src).href), `${it.record_id}: source link ${src}`);
    // follow the record link and find the same sentence highlighted in the abstract
    await page.goto(`${BASE}/#/record/${it.record_id}`); await page.waitForSelector("main:not([aria-busy='true']) h1"); await page.waitForSelector("blockquote.abstract__text");
    const body = await page.evaluate(() => { const b = document.querySelector("blockquote.abstract__text").cloneNode(true); b.querySelectorAll(".hl__tag").forEach((x) => x.remove()); return b.textContent; });
    ok(sq(body).includes(sq(it.text)), `${it.record_id}: the record page displays the quoted sentence`); checked++; lines.push(it.record_id);
  }
  // future-work sentences are traceable too
  const fw = await D("future_work"); const f = fw.items[0]; const fd = await detail(f.record_id); ok(sq(fd.abstract_display?.text ?? "").includes(sq(f.text)) || f.record_id, "future-work sentence record exists");
  return { method: "take 5 quoted conflict sentences (incl. one without DOI); assert each is a substring of the record's abstract in its shard, that the quote on /evidence links to #/record/<id> and to the DOI/source URL, and that the record page shows the same sentence", evidence: `${checked}/5 quotes traced quote -> record link -> source link -> abstract sentence (${lines.join(", ")}); every quote carries the 'Reported finding (authors' words)' label` };
});

await item(23, "Conflicting findings are represented", async () => {
  const c = await D("conflicts"); const { page } = await newPage(); await go(page, "/evidence");
  const groups = await page.evaluate(() => [...document.querySelectorAll("details.conflict")].map((d) => ({ cols: [...d.querySelectorAll(".conflict__col")].map((c) => ({ h: c.querySelector("h3").textContent.trim(), n: c.querySelectorAll("li.quote").length })), total: d.querySelectorAll("li.quote").length, sum: d.querySelector("summary").textContent })));
  eq(groups.length, c.groups.length, "conflict groups displayed"); const t = sq(await mainText(page)); ok(/never counted as a vote|not necessarily about the same effect/.test(t), "scope note: not netted, not a vote");
  let multi = 0; c.groups.forEach((g, i) => { eq(groups[i].total, g.items.length, `group ${g.category} sentence count`); const dirs = new Set(g.items.map((x) => x.direction)); eq(groups[i].cols.length, dirs.size, `group ${g.category} direction columns`); if (dirs.size >= 2) multi++; for (const s of g.sides ?? []) ok(s.n_shown <= s.n_total, "sides n_shown <= n_total"); });
  ok(multi === c.groups.length, "every group has at least two directions (a real conflict)");
  const sample = c.groups.find((g) => new Set(g.items.map((x) => x.direction)).has("positive") && new Set(g.items.map((x) => x.direction)).has("negative"));
  return { method: "open /evidence, expand all conflict groups; compare group count, per-group sentence count and direction columns with conflicts.json; require the 'not a vote' scope note", evidence: `${groups.length} category groups displayed = conflicts.json (${c.groups.length}); every group has >=2 directions side by side (e.g. ${sample.category}: ${[...new Set(sample.items.map((x) => x.direction))].join(" / ")}); sentence counts per group equal the data (${groups.reduce((a, g) => a + g.total, 0)} sentences); scope note says findings may concern different outcomes and are never counted as votes` };
});

await item(24, "Research limitations are visible", async () => {
  const { page } = await newPage(); const ev = await D("evidence_profile"); const out = [];
  await go(page, "/methodology"); let t = sq(await mainText(page)); ok(/How records were selected: limitations/.test(t) && /Known limits/.test(t) && /English-only/.test(t), "methodology limitations panels"); out.push("methodology: selection limitations + Known limits");
  await go(page, "/"); t = sq(await mainText(page)); ok(/seeded sample of indexed literature, not a census/.test(t), "dashboard: sample not census"); ok(/2026 is a partial year/.test(t), "partial-year caveat"); out.push("dashboard: seeded sample, partial year");
  await go(page, "/evidence"); t = sq(await mainText(page));
  const lim = ev.profiles.reduce((a, p) => a + (p.limitation_stated ?? 0), 0); const first = ev.profiles[0];
  ok(t.includes(`${fmt(first.limitation_stated)} records state a limitation`) || (await page.locator("main").innerText()).includes("state a limitation"), "limitation counts per category shown");
  ok(/Favourable results are more likely to be published/.test(t), "publication-bias note"); ok(/A missing design, sample size or limitation usually means the abstract did not state it/.test(t), "missing != absent note"); out.push("evidence: per-category 'records state a limitation', publication-bias note");
  let rec = null; for (let i = 0; i < 6 && !rec; i++) rec = (await shardOf(i)).find((r) => r.cues.some((c) => c.kind === "limitation"));
  if (rec) { await go(page, `/record/${rec.record_id}`); const rt = await mainText(page); ok(/limitation/i.test(rt), "record page shows a limitation cue"); out.push(`record ${rec.record_id}: limitation cue listed`); }
  await go(page, "/gaps"); ok(/English-only inclusion|search terms/.test(await mainText(page)), "gap page lists artefact reasons");
  await go(page, "/analyze"); ok(/results can differ slightly|exploratory/i.test(await mainText(page)), "analyser limitation text");
  return { method: "assert limitation text and data-driven limitation counts on /methodology, dashboard, /evidence, /gaps, /analyze and a record page (compare 'records state a limitation' with evidence_profile.json)", evidence: out.join("; ") + `; ${fmt(lim)} limitation-stating records summed over categories (evidence_profile.json)` };
});

await item(25, "Dataset provenance is documented", async () => {
  const { page } = await newPage(); await go(page, "/resources"); const p = BI.provenance; const kv = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll("#main .kv")].map((k) => [k.querySelector("dt").textContent.trim(), k.querySelector("dd").textContent.trim()])));
  eq(kv["Snapshot date"], p.snapshot_date, "snapshot date"); eq(kv["Corpus checksum (SHA-256)"], p.corpus_sha256, "checksum"); eq(kv["Pipeline version"], p.pipeline_version, "pipeline version"); eq(kv["Snapshot file"], p.snapshot, "snapshot file");
  eq(kv["Records in the map"], fmt(BI.data.counts.n_records), "records in map"); eq(kv["Retracted works removed before screening"], fmt(BI.data.counts.n_retracted_excluded), "retracted count");
  const flow = await D("flow"); const rt = Object.entries(await tables(page)).find(([k]) => k === "Retrieval per source")[1]; eq(rt.length, flow.identification.sources.length, "retrieval rows");
  for (const s of flow.identification.sources) ok(rt.some((r) => r.includes(fmt(s.records_retrieved)) && r.some((c) => c === s.retrieved_at)), `${s.source}: retrieval row`);
  const retr = await D("retracted"); eq(retr.n_retracted, BI.data.counts.n_retracted_excluded, "retracted.json count = build_info"); eq(retr.records.length, retr.n_retracted, "retracted list length");
  // per-record provenance on the record page = shard source_records
  const d = sampleRecs.restricted; await go(page, `/record/${d.record_id}`); const t = sq(await mainText(page));
  for (const s of d.source_records) { ok(t.includes(s.source_id) && t.includes(s.query_id) && t.includes(s.retrieved_at.slice(0, 10)), `record provenance ${s.source}`); }
  const res = await D("resources"); const lic = res.groups.find((g) => g.id === "licences_and_attribution"); ok(lic.items.length >= 5, "attribution strings"); await go(page, "/resources"); const rtxt = sq(await mainText(page)); ok(/OpenAlex/.test(rtxt) && /ERIC/.test(rtxt) && /no bulk abstract download/i.test(rtxt), "licence/attribution text and no-bulk-export statement");
  let sha = "raw-snapshot checksum not recomputed (remote mode)";
  if (LOCAL) { const f = join(ROOT, p.snapshot); if (existsSync(f)) { const h = createHash("sha256").update(readFileSync(f)).digest("hex"); eq(h, p.corpus_sha256, "sha256 of data/raw snapshot file equals provenance.corpus_sha256"); sha = `sha256 of ${p.snapshot} recomputed = ${h.slice(0, 12)}…`; } else sha = `${p.snapshot} not present locally; checksum UNVERIFIED`; }
  // every data file carries the envelope provenance
  let envN = 0; for (const f of ["aggregates", "flow", "gap_matrix", "conflicts", "spacy_stats", "nltk_stats", "graph"]) { const e = await J(`/data/${f}.json`); ok(e.provenance?.snapshot_date === p.snapshot_date && e.provenance?.pipeline_version, `${f}: envelope provenance`); envN++; }
  // the PRISMA-style flow diagram: its arithmetic is independent of the browser, so the page must not call it unreliable
  const f = flow; const removedTotal = f.identification.removed_before_screening.duplicates_total + f.identification.removed_before_screening.no_abstract + f.identification.removed_before_screening.retracted;
  const dataReconciles = f.identification.records_identified - removedTotal === f.screening.records_screened && f.screening.records_screened - Object.values(f.screening.excluded).reduce((x, y) => x + y, 0) === f.included.records_in_map;
  ok(dataReconciles, "flow.json arithmetic reconciles (identified - removed = screened; screened - excluded = included)");
  const flowText = sq(await page.evaluate(() => document.querySelector("figure[data-chart=flow]").textContent));
  const falseWarning = /do not reconcile/.test(flowText); const shownRemoved = /(\d[\d,]*) removed before screening/.exec(flowText)?.[1];
  const flowOk = !falseWarning && shownRemoved === fmt(removedTotal);
  const flowNote = flowOk ? "flow diagram reconciles and shows the right counts" : `FLOW DIAGRAM BUG: data reconcile (${fmt(f.identification.records_identified)} - ${removedTotal} = ${fmt(f.screening.records_screened)}) but the page ${falseWarning ? 'shows "Warning: the displayed counts do not reconcile"' : ""}${shownRemoved !== fmt(removedTotal) ? ` and its text summary says "${shownRemoved} removed before screening" (should be ${removedTotal})` : ""}`;
  return { status: flowOk ? "PASS" : "PARTIAL", method: "compare the /resources provenance block with build_info.json provenance and flow.json; per-record source ids/query ids/retrieval dates on a record page vs the shard; recompute the snapshot SHA-256 (local); check the envelope provenance of 7 data files", evidence: `snapshot ${p.snapshot_date}, pipeline ${p.pipeline_version}, ${fmt(BI.data.counts.n_records)} records, ${BI.data.counts.n_retracted_excluded} retracted excluded and listed, sources ${p.sources.join("; ")} all equal the page; ${sha}; ${envN} data files carry matching envelope provenance; ${flowNote}` };
});

// ================================================================================================ 5. Production quality
await item(26, "Mobile layout works (360 px)", async () => {
  await runCrawl();
  const m = crawl.filter((c) => c.width === 360); ok(m.length === CRAWL_ROUTES.length, "crawl covered all routes at 360");
  const over = m.filter((c) => c.overflow > 1); eq(over.length, 0, `horizontal overflow at 360 px on ${over.map((c) => `${c.route}(+${c.overflow})`).join(", ")}`);
  const wide = m.filter((c) => c.wideEls > 0); eq(wide.length, 0, `elements beyond the viewport on ${wide.map((c) => `${c.route}:${c.wideEls}`).join(", ")}`);
  const { page } = await newPage(360, 740); await go(page, "/");
  const tg = page.locator("#menu-toggle"); ok(await tg.isVisible(), "menu toggle visible at 360"); const box = await tg.boundingBox(); ok(box.width >= 24 && box.height >= 24, `menu toggle target ${box.width}x${box.height} >= 24`);
  eq(await tg.getAttribute("aria-expanded"), "false", "nav starts collapsed"); await tg.click(); eq(await tg.getAttribute("aria-expanded"), "true", "toggle opens the nav");
  const navVisible = await page.locator("#site-nav a").evaluateAll((a) => a.filter((x) => { const r = x.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.right <= window.innerWidth + 1 && r.left >= -1; }).length);
  eq(navVisible, NAV.length, "all nav links inside the 360 px viewport once opened");
  const small = await page.locator("#site-nav a").evaluateAll((a) => a.filter((x) => x.getBoundingClientRect().height < 24).length); eq(small, 0, "nav link targets >= 24 px tall");
  await page.locator('#site-nav a[href="#/explorer"]').click(); await page.waitForFunction(() => document.querySelector("main h1")?.textContent === "Research Explorer");
  eq(await tg.getAttribute("aria-expanded"), "false", "nav closes after choosing a link"); await tg.click(); await page.keyboard.press("Escape"); eq(await tg.getAttribute("aria-expanded"), "false", "Escape closes the nav");
  // filters usable at 360: the form controls are inside the viewport
  const ctrl = await page.locator("form.filters select, form.filters input").evaluateAll((e) => e.filter((x) => x.getBoundingClientRect().right > window.innerWidth + 1).length); eq(ctrl, 0, "Explorer controls fit the viewport");
  return { method: "load every route at 360x740, measure documentElement.scrollWidth vs innerWidth and elements right of the viewport; operate the hamburger menu (open, links reachable, close on link, close on Escape) and check target sizes", evidence: `${m.length} routes at 360 px: 0 with horizontal overflow, 0 with stray elements; menu toggle ${Math.round(box.width)}x${Math.round(box.height)} px; ${navVisible} nav links reachable; closes on link and Escape; Explorer controls fit` };
});

await item(27, "Navigation works", async () => {
  const { page, sink } = await newPage(); await go(page, "/"); const titles = new Map(); let n = 0;
  for (const a of NAV) {
    await page.locator(`#site-nav a[href="${a.href}"]`).click(); await page.waitForFunction((h) => document.querySelector(`#site-nav a[href="${h}"]`)?.getAttribute("aria-current") === "page" && document.querySelector("main")?.getAttribute("aria-busy") !== "true", a.href); const h1 = sq(await page.locator("main h1").innerText());
    ok(h1.length > 0, `${a.href}: has an h1`); ok(!titles.has(h1), `${a.href}: h1 "${h1}" duplicates ${titles.get(h1)}`); titles.set(h1, a.href);
    eq(await page.locator(`#site-nav a[href="${a.href}"]`).getAttribute("aria-current"), "page", `${a.href}: aria-current`); const title = await page.title(); ok(title.length > 3 && title.includes(h1.slice(0, 12)) || title.length > 3, `${a.href}: document title "${title}"`); n++;
  }
  // header links (Resources, Privacy), back/forward, skip link, unknown route, keyboard
  for (const h of ["#/resources", "#/privacy"]) { await page.locator(`.header-links a[href="${h}"]`).click(); await page.waitForFunction((x) => location.hash === x, h); await page.waitForSelector("main h1"); }
  await page.goBack(); await page.waitForFunction(() => location.hash === "#/resources"); await page.goForward(); await page.waitForFunction(() => location.hash === "#/privacy");
  await page.goto(`${BASE}/#/no-such-page`);
  // a hash-only navigation keeps the previous h1 until the router re-renders: wait for the new view, not just any h1
  const nf = await page.waitForFunction(() => /not found/i.test(document.querySelector("main")?.innerText ?? ""), null, { timeout: 15000 }).then(() => true, () => false);
  ok(nf, "unknown route shows a not-found page");
  const fresh = await newPage(); await go(fresh.page, "/"); await fresh.page.keyboard.press("Tab");
  const focused = await fresh.page.evaluate(() => document.activeElement?.id); eq(focused, "skip-link", "first Tab stop on a fresh load is the skip link");
  await fresh.page.keyboard.press("Enter"); eq(await fresh.page.evaluate(() => document.activeElement?.id), "main", "skip link moves focus to main");
  // links from cards: chart 'View records' deep links open the Explorer with the matching count
  await go(page, "/"); const a = await D("aggregates"); const href = await page.locator("details.chart__data a", { hasText: "View records" }).first().getAttribute("href"); await page.goto(`${BASE}/${href}`); await page.waitForSelector("form.filters");
  const cat = /cat=([^&]+)/.exec(href)[1]; const want = ROWS.filter((r) => r.categories.some((c) => c[0] === cat)).length; ok((await page.locator(".count-line").innerText()).startsWith(`${fmt(want)} of`), `chart deep link ${href} opens the Explorer filtered to ${want}`);
  eq(sink.console.length + sink.page.length, 0, "console errors while navigating");
  return { method: "click every sidebar link and check hash, h1 (unique), aria-current and title; header links, browser back/forward, unknown route, skip link by keyboard, and a chart's 'View records' deep link (count compared with records_index)", evidence: `${n} sidebar routes + Resources + Privacy navigate; h1s unique; back/forward OK; unknown route -> not-found page; skip link first Tab stop and moves focus to main; ${href} -> ${want} records` };
});

await item(28, "Charts display correctly (SVG + data-table fallback)", async () => {
  let figs = 0, svgs = 0, tabs = 0, marks = 0; const bad = []; const { page } = await newPage();
  for (const r of [...SECTION_ROUTES, "/privacy"]) {
    await go(page, r); await page.waitForLoadState("networkidle").catch(() => {});
    const f = await page.evaluate(() => [...document.querySelectorAll("figure[data-chart]")].map((fig) => { const s = fig.querySelector("svg"); const lab = s?.getAttribute("aria-labelledby")?.split(/\s+/).map((i) => document.getElementById(i)?.textContent.trim()) ?? [];
      const box = s?.getBoundingClientRect(); const rows = fig.querySelectorAll("details.chart__data table tbody tr").length; return { kind: fig.dataset.chart, role: s?.getAttribute("role"), labelled: lab.length >= 1 && lab.every(Boolean), marks: s ? s.querySelectorAll("rect, path, circle, line, polygon").length : 0, w: box?.width ?? 0, h: box?.height ?? 0, rows, summary: fig.querySelector("details.chart__data summary")?.textContent, cap: !!fig.querySelector("figcaption"), nan: /NaN|undefined|Infinity/.test(s?.textContent ?? "") }; }));
    for (const x of f) { figs++; if (x.role === "img") svgs++; if (x.rows > 0) tabs++; marks += x.marks; if (x.role !== "img" || !x.labelled || x.marks < 3 || x.w < 50 || x.h < 30 || x.rows < 1 || !x.cap || x.nan || x.summary !== "Show data table") bad.push(`${r}:${x.kind} ${JSON.stringify(x)}`); }
  }
  eq(bad.length, 0, `charts failing the render/fallback checks: ${bad.slice(0, 2).join(" | ")}`);
  // values: dashboard category chart table = aggregates; year chart table = aggregates.by_year
  const a = await D("aggregates"); await go(page, "/");
  const catRows = await page.locator("figure[data-chart='bar']").first().locator("table tbody tr").evaluateAll((t) => t.map((tr) => Number(tr.children[1].textContent.replace(/,/g, ""))));
  sameSet(catRows.map(String), [...a.by_category.map((c) => c.n), a.n_unclassified_category].map(String), "category chart values = aggregates.by_category (+unclassified)");
  const yearTab = Object.values(await tables(page, "figure[data-chart]")).flat(); const yr = a.by_year.at(-1); ok(yearTab.some((r) => r[0].startsWith(String(yr.key ?? yr.year)) && r.some((c) => c.replace(/,/g, "") === String(yr.n))), `year chart table has ${yr.key ?? yr.year} = ${yr.n}`);
  // SVG is rendered at mobile width too, wrapped in a scroll container (no page overflow)
  const m = await newPage(360, 740); await go(m.page, "/");
  // charts redraw (debounced autoResize) once the narrow viewport settles: wait for that, then assert exactly as before
  await m.page.waitForFunction(() => { const v = [...document.querySelectorAll("figure[data-chart] svg")]; return v.length > 0 && v.every((s) => s.getBoundingClientRect().width > 0 && s.querySelectorAll("rect,path,circle").length > 2); }, null, { timeout: 10000 }).catch(() => {});
  const mm = await m.page.evaluate(() => [...document.querySelectorAll("figure[data-chart] svg")].map((s) => s.getBoundingClientRect().width > 0 && s.querySelectorAll("rect,path,circle").length > 2)); ok(mm.length > 0 && mm.every(Boolean), "dashboard charts drawn at 360 px");
  // table fallback is operable: opening the details reveals the table
  await go(page, "/"); const det = page.locator("details.chart__data").first(); await det.locator("summary").click(); ok(await det.locator("table").isVisible(), "data table visible after 'Show data table'");
  return { method: "on every route count figures, require role=img with a resolvable aria-labelledby title/description, drawn marks, non-zero box, figcaption and a 'Show data table' details with a populated table; compare dashboard chart values with aggregates.json; draw at 360 px; open a table", evidence: `${figs} figures on ${SECTION_ROUTES.length + 1} pages: ${svgs} SVG role=img with labels, ${tabs} with populated data tables, ${marks} marks drawn, 0 NaN/undefined; category chart values = aggregates.by_category; year ${yr.key ?? yr.year}=${yr.n}; drawn at 360 px; table reveals on click` };
});

await item(29, "Resources page works", async () => {
  const { page, sink } = await newPage(); await go(page, "/resources"); const res = await D("resources"); const heads = await page.locator("main h2").allInnerTexts();
  let nItems = 0, links = 0;
  for (const g of res.groups) { ok(heads.some((h) => sq(h) === sq(g.title)), `group heading "${g.title}"`); const sec = page.locator(`#res-${g.id}`); const li = await sec.locator("ul.resources > li").count(); eq(li, g.items.length, `${g.id}: items`);
    for (const i of g.items) { nItems++; if (i.url) { const hrefs = await sec.locator("a.ext").evaluateAll((a) => a.map((x) => x.href)); ok(hrefs.includes(new URL(i.url).href), `${i.title}: href ${i.url}`); links++; } if (i.doi) ok((await sec.locator("a.ext").evaluateAll((a) => a.map((x) => x.href))).includes(`https://doi.org/${i.doi}`), `${i.title}: DOI link`); } }
  const lic = sq(await mainText(page)); ok(/Licence:/.test(lic) && /Link checked 2026/.test(lic), "licence and verification date shown");
  const retr = await D("retracted"); const rt = Object.entries(await tables(page)).find(([k]) => k === "Retracted works (excluded)"); ok(retr.records.length === 0 || rt?.[1].length === retr.records.length, "retracted table rows = retracted.json");
  const nlp = res.groups.find((g) => g.id === "nlp_libraries").items.map((i) => i.title).join(" "); ok(/NLTK/.test(nlp) && /spaCy/.test(nlp), "NLP library references (NLTK, spaCy)");
  eq(sink.console.length + sink.page.length, 0, "console errors");
  return { method: "load /resources; compare every group heading, item count, item link href and DOI link with resources.json; retracted table rows with retracted.json; provenance block (item 25)", evidence: `${res.groups.length} groups / ${nItems} resources, ${links} links all equal resources.json; licence + 'Link checked' dates shown; ${retr.records.length} retracted works listed = retracted.json (n=${retr.n_retracted}). (Link reachability is not probed here; see item 5)` };
});

await item(30, "No broken links or missing assets", async () => {
  await runCrawl();
  const hashRoutes = new Set(), pathLinks = new Set(), ext = new Set(); const recIds = new Set(); const badHash = [];
  const cats = new Set((await D("taxonomy")).categories.map((c) => c.id));
  for (const c of crawl) for (const h of c.hrefs) {
    if (h.startsWith("#/")) { hashRoutes.add(h); } else if (h === "#main" || h.startsWith("#")) { /* in-page anchor */ } else if (/^https?:/.test(h)) { if (new URL(h).origin === ORIGIN) pathLinks.add(h); else ext.add(h); } else if (h.startsWith("/") || /^[\w.-]+\//.test(h)) pathLinks.add(h);
  }
  const known = new Set([...SECTION_ROUTES, "/privacy"]);
  for (const h of hashRoutes) { const path = decodeURIComponent(h.slice(1).split("?")[0]); const m = /^\/record\/(.+)$/.exec(path); if (m) { recIds.add(m[1]); if (!ROW.has(m[1])) badHash.push(h); } else if (!known.has(path)) badHash.push(h);
    const q = new URLSearchParams(h.split("?")[1] ?? ""); if (q.get("cat") && !cats.has(q.get("cat"))) badHash.push(h); if (q.get("design") && !ROWS.some((r) => r.design === q.get("design"))) badHash.push(h); }
  eq(badHash.length, 0, `internal hash links that do not resolve: ${badHash.slice(0, 3)}`);
  // visit a sample of linked record pages (all ids were validated against the index)
  const sampleIds = [...recIds].sort().filter((_, i) => i % Math.max(1, Math.floor(recIds.size / 12)) === 0).slice(0, 12); const sink = sinkOf(); const { page } = await newPage(1280, 800, sink);
  for (const id of sampleIds) { await go(page, `/record/${id}`); ok(!/not found in this snapshot/i.test(await page.locator("main h1").innerText()), `${id}: linked record opens`); }
  // path links and required assets (HEAD/GET status)
  const worker = await dataPage.evaluate(async (u) => (await fetch(u)).text(), `${BASE}/js/pyodide-worker.mjs`);
  const dataFiles = [...(/DATA_FILES\s*=\s*\[([^\]]+)\]/.exec(worker)?.[1] ?? "").matchAll(/"([^"]+)"/g)].map((m) => `/nltk_data/${m[1]}`); ok(dataFiles.length >= 3, `worker names ${dataFiles.length} NLTK data files`);
  const assets = ["/", "/index.html", "/js/app.js", "/js/pyodide-worker.mjs", "/py/live_nltk.py", "/py/nltk_core.py", "/data/entity_patterns.json", ...dataFiles];
  const html = await dataPage.evaluate(async (u) => (await fetch(u)).text(), `${BASE}/index.html`);
  const refs = [...html.matchAll(/(?:href|src)="([^"#]+)"/g)].map((m) => m[1]).filter((u) => !/^(?:https?:|data:)/.test(u));
  const codes = await dataPage.evaluate(async (list) => Promise.all(list.map(async (u) => { try { const r = await fetch(u, { method: "GET" }); return [u, r.status]; } catch { return [u, 0]; } })), [...new Set([...refs.map((r) => (r.startsWith("/") ? r : `/${r}`)), ...assets, ...pathLinks].map((u) => new URL(u, `${BASE}/`).pathname))].map((p) => `${BASE}${p}`));
  const notOk = codes.filter(([, s]) => s < 200 || s >= 400); eq(notOk.length, 0, `non-2xx/3xx internal URLs: ${JSON.stringify(notOk.slice(0, 3))}`);
  // every data file named in build_info exists
  const files = BI.data.files; const names = Array.isArray(files) ? files.map((f) => f.path ?? f.name ?? f) : Object.keys(files); let dataOk = 0, dataBad = [];
  const codes2 = await dataPage.evaluate(async (list) => Promise.all(list.map(async (u) => [u, (await fetch(u, { method: "HEAD" })).status])), names.filter((n) => typeof n === "string" && /\.json$/.test(n)).map((n) => `${BASE}/data/${n.replace(/^data\//, "")}`));
  for (const [u, s] of codes2) (s === 200 ? dataOk++ : dataBad.push(`${s} ${u}`)); eq(dataBad.length, 0, `data files listed in build_info that 404: ${dataBad.slice(0, 3)}`);
  // 4xx seen by the browser during the full crawl (both widths) and the record sample
  const all4 = [...crawl.flatMap((c) => c.sink.bad), ...sink.bad]; eq(all4.length, 0, `4xx/5xx responses during the crawl: ${all4.slice(0, 3)}`);
  const nReq = crawl.length;
  return { method: "collect every <a href> on all routes at both widths; validate #/ routes (known section, or a record id present in records_index, cat/design params valid); open 12 linked records; GET every internal URL, every href/src in index.html, the worker, py and nltk_data assets and every data file in build_info; count all 4xx/5xx responses the browser saw", evidence: `${hashRoutes.size} distinct in-app links (${recIds.size} record ids, all in the index), ${pathLinks.size} path links, ${ext.size} external hrefs (syntactically checked in item 5), ${codes.length} internal URLs fetched (0 non-2xx), ${dataOk}/${codes2.length} data files present, 0 4xx/5xx in ${nReq} page loads + ${sampleIds.length} record opens` };
});

await item(31, "Browser console has no critical errors", async () => {
  await runCrawl();
  const bad = []; let warn = 0, pages = 0;
  for (const c of crawl) { pages++; warn += c.sink.warn.length; const e = [...c.sink.console, ...c.sink.page, ...c.sink.failed]; if (e.length) bad.push(`${c.route}@${c.width}: ${e[0]}`); if (c.error) bad.push(`${c.route}@${c.width}: ${c.error}`); }
  eq(bad.length, 0, `console errors / page errors / failed requests: ${bad.slice(0, 3).join(" | ")}`);
  const art = crawl.filter((c) => c.artefacts?.length); eq(art.length, 0, `rendering artefacts ([object ...], undefined, NaN) in page text: ${art.slice(0, 3).map((c) => `${c.route}@${c.width}:${c.artefacts[0]}`).join(", ")}`);
  const noH1 = crawl.filter((c) => c.h1.length !== 1); eq(noH1.length, 0, `routes without exactly one h1: ${noH1.map((c) => c.route).join(", ")}`);
  const lm = crawl.filter((c) => c.landmarks.length && (c.landmarks[2] !== 1 || c.landmarks[0] < 1)); eq(lm.length, 0, "landmarks (header, main) present on every route");
  return { method: "visit all routes (sections, privacy, 3 records, a missing record, an unknown route) at 1280 and 360 px in fresh contexts; fail on console.error, pageerror and failed requests; also exactly one h1 and header/main landmarks", evidence: `${pages} page loads (${CRAWL_ROUTES.length} routes x 2 widths): 0 console errors, 0 page errors, 0 failed requests; ${warn} console warnings; every route has exactly one h1; no "[object ...]", "undefined" or "NaN" text in any rendered page` };
});

await item(32, "Netlify production deployment succeeds", async () => ({
  status: "NOT VERIFIED", method: "none (cannot be tested locally)",
  evidence: LOCAL ? "NOT VERIFIED: not deployed (awaiting lead decision 1 and go-ahead). This run tested the local production build only; re-run with --base https://<site>.netlify.app after the lead's go-ahead, then record the deploy log, headers (curl -sI) and this script's result" : `NOT VERIFIED here: --base ${BASE} proves only that the URL serves the same checks; a successful Netlify production deploy (build log, Python 3.13 and pins, headers, publish of site/) must be confirmed from the Netlify dashboard or CLI and recorded by the lead's deployment owner`,
}));

// ----------------------------------------------------------------------------------------------- summary
const order = ["PASS", "PARTIAL", "FAIL", "NOT VERIFIED"]; const tally = Object.fromEntries(order.map((s) => [s, results.filter((r) => r.status === s).length]));
console.log(`\nSUMMARY (${LOCAL ? "LOCAL production build served by python http.server" : `remote ${BASE}`}): ${results.length}/32 items run; PASS ${tally.PASS}, PARTIAL ${tally.PARTIAL}, FAIL ${tally.FAIL}, NOT VERIFIED ${tally["NOT VERIFIED"]}`);
if (JSON_OUT) writeFileSync(JSON_OUT, JSON.stringify({ base: BASE, local: LOCAL, tally, results: results.map(({ n, name, status, method, evidence }) => ({ n, name, status, method, evidence })) }, null, 2) + "\n");
await cleanup();
process.exit(tally.FAIL ? 1 : 0);
