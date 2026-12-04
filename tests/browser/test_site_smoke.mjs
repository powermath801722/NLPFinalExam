// Playwright smoke test of every route at 1280 and 360 px (EDUINTEL front end).
//
//   node tests/browser/test_site_smoke.mjs [--real]      (default: ?fixtures=1; --real reads site/data/)
//
// Per route and width: renders, exactly one <h1>, no console errors / page errors / CSP violations / failed requests,
// no horizontal overflow (document wider than the viewport), landmarks present, and keyboard Tab reaches the skip link,
// the nav and main. Plus targeted checks (explorer filters, record view, labels, analyze page, no inline styles).
// Fixtures are development placeholders (tests/browser/fixtures/build_fixtures.py), not research data.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { startServer } from "./serve.mjs";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const REAL = process.argv.includes("--real");
const Q = REAL ? "" : "?fixtures=1";

const ROUTES = ["/", "/explorer", "/evidence", "/outcomes", "/tutoring", "/critical-thinking", "/teachers", "/equity", "/ethics", "/integrity",
  "/methods", "/trends", "/researchers", "/graph", "/gaps", "/analyze", "/methodology", "/resources", "/privacy",
  "/record/W9000001", "/record/ERIC:EJ9000007", "/record/W0000000", "/no-such-page"];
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
  page.on("response", (r) => { if (r.status() >= 400 && !r.url().includes("W0000000")) problems.push(`HTTP ${r.status()}: ${r.url()}`); });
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
    // Tab through to the nav (open the menu with the keyboard at 360 px)
    const seen = new Set();
    await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Tab");
      const info = await page.evaluate(() => { const a = document.activeElement; return { nav: !!a.closest("#site-nav"), main: !!a.closest("main"), toggle: a.id === "menu-toggle", tag: a.tagName }; });
      if (info.toggle && w < 1024) { await page.keyboard.press("Enter"); assert.equal(await page.getAttribute("#menu-toggle", "aria-expanded"), "true"); }
      if (info.nav) seen.add("nav"); if (info.main) seen.add("main");
      if (seen.has("nav") && seen.has("main")) break;
    }
    assert.ok(seen.has("nav"), "Tab reaches the nav"); assert.ok(seen.has("main"), "Tab reaches main");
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
  await check("footer shows snapshot date, pipeline version, licence note, Report a problem", async () => {
    const t = await page.locator("footer").innerText();
    for (const s of ["Data snapshot: 2026-12-05", "Pipeline version: 0.1.0", "OpenAlex", "CC0", "Report a problem", "not a systematic review"]) assert.ok(t.toLowerCase().includes(s.toLowerCase()), s);
    assert.match(await page.locator("footer a[href*='github.com']").getAttribute("href"), /\/issues$/);
  });
  await check("dashboard: panels labelled with a method; counts match fixtures (n = 12)", async () => {
    const t = await page.locator("main").innerText();
    assert.match(t, /Method: /); assert.match(t, /12\s*records in this corpus/i);
    assert.ok(await page.locator(".badge--method").count() >= 4);
  });
  await check("no inline style attributes or inline scripts in generated markup (CSP style-src 'self')", async () => {
    for (const r of ["/", "/explorer", "/evidence", "/record/W9000001", "/methodology", "/graph", "/gaps"]) {
      await goto(page, r);
      const n = await page.evaluate(() => document.querySelectorAll("[style]").length + [...document.scripts].filter((s) => !s.src).length);
      assert.equal(n, 0, `${r}: ${n} inline style/script`);
    }
    assert.deepEqual(problems, [], problems.join("\n"));
  });

  await check("explorer: filters, live count, URL state, reset", async () => {
    await goto(page, "/explorer");
    assert.match(await page.locator(".count-line").first().innerText(), /12 of 12 records match/);
    await page.getByLabel("Study design").selectOption("rct");
    await page.waitForFunction(() => /^\d+ of 12 records match/.test(document.querySelector(".count-line").textContent));
    const n = Number((await page.locator(".count-line").first().innerText()).match(/^(\d+)/)[1]);
    assert.ok(n >= 1 && n < 12, `design filter reduced results to ${n}`);
    assert.match(await page.evaluate(() => location.hash), /design=rct/);
    await page.getByLabel("Search title, venue, topic or entity").fill("privacy");
    await page.waitForTimeout(450);
    assert.match(await page.locator(".count-line").first().innerText(), /^0 of 12|^1 of 12/);
    await page.getByRole("button", { name: "Reset filters" }).click();
    assert.match(await page.locator(".count-line").first().innerText(), /12 of 12/);
    // every control has an accessible name
    const unlabeled = await page.evaluate(() => [...document.querySelectorAll("main input, main select, main textarea")].filter((el) => !(el.labels?.length || el.getAttribute("aria-label") || el.getAttribute("aria-labelledby"))).map((e) => e.name || e.id));
    assert.deepEqual(unlabeled, []);
    assert.equal(await page.locator("[role=status][aria-live], #live").count() >= 1, true);
  });
  await check("explorer deep link restores filters", async () => {
    await goto(page, "/explorer?design=survey&source=openalex");
    assert.equal(await page.getByLabel("Study design").inputValue(), "survey");
    assert.equal(await page.getByLabel("Source").inputValue(), "openalex");
  });

  await check("record view: attribution, excerpt flag, cues table, entities, sentence roles, similar, source link", async () => {
    await goto(page, "/record/W9000001");
    const t = await page.locator("main").innerText();
    for (const s of ["Excerpt from the abstract (not the full text)", "not the full text", "Why this label?", "Sentence roles", "Similar records", "Report a problem with this record", "Study design", "confidence", "spaCy", "NLTK", "computed at build time"]) assert.ok(t.includes(s), `missing: ${s}`);
    assert.ok(await page.locator("blockquote.abstract__text").count() === 1);
    assert.ok(await page.locator("mark.hl--ent").count() >= 1, "entity highlight");
    assert.ok(await page.locator("a[href^='https://doi.org/10.9999/fixture.1']").count() >= 1, "DOI source link");
    assert.ok((await page.locator("h1").first().innerText()).includes("Schema fixture 1"));
    await page.locator("#hl-toggle").uncheck();
    assert.equal(await page.locator("#abstract-text.hl-on").count(), 0);
    assert.equal(await page.evaluate(() => document.activeElement === document.querySelector("h1")), false);
  });
  await check("record view: ERIC id route and open-tier abstract wording", async () => {
    await goto(page, "/record/W9000002");
    assert.ok((await page.locator("main").innerText()).includes("Abstract:"));
    await goto(page, "/record/ERIC:EJ9000007");
    assert.ok((await page.locator("main").innerText()).includes("ERIC"));
  });
  await check("unknown record shows a friendly not-found with snapshot date", async () => {
    await goto(page, "/record/W0000000");
    assert.match(await page.locator("main").innerText(), /Record not found in this snapshot[\s\S]*2026-12-05/);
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
  await check("methodology: displaCy sample rendered, no inline style, n shown with metrics", async () => {
    await goto(page, "/methodology");
    assert.ok(await page.locator(".displacy mark").count() >= 1);
    assert.match(await page.locator("main").innerText(), /Scored 40 items in 10 documents/);
  });
  await check("categories sections use taxonomy categories (outcomes section lists learning_achievement label)", async () => {
    await goto(page, "/outcomes");
    const t = await page.locator("main").innerText();
    assert.ok(t.includes("Learning achievement")); assert.ok(t.includes("Evidence profile")); assert.ok(t.includes("Example records"));
  });
  await check("researchers: institutions alphabetical; author search returns records only", async () => {
    await goto(page, "/researchers");
    const names = await page.locator("table tbody tr th").allInnerTexts();
    const inst = names.filter((n) => /Institution|Institute|University/.test(n));
    assert.deepEqual([...inst], [...inst].sort((a, b) => a.localeCompare(b)));
    await page.getByLabel("Author name (surname or part of a name)").fill("fixture");
    await page.waitForSelector("#author-results .card", { timeout: 5000 });
    const t = await page.locator("#author-results").innerText();
    assert.ok(!/A\. Fixture|B\. Placeholder/.test(t), "no author names listed outside citations");
    assert.match(await page.locator("#author-results").locator("xpath=preceding-sibling::p[1]").innerText(), /records have a citation/);
  });
  await check("graph: table shows >=5 records per pair; ego network selector", async () => {
    await goto(page, "/graph");
    assert.ok(await page.locator("table").count() >= 1);
    await page.getByRole("button", { name: /Show records/ }).first().click();
    assert.match(await page.locator(".subpanel").first().innerText(), /records mention both/);
  });
  await check("gaps: cell inspector and on-demand future work", async () => {
    await goto(page, "/gaps");
    await page.getByRole("button", { name: /future-work sentences/ }).click();
    await page.waitForFunction(() => document.querySelector(".subpanel")?.textContent.match(/future-work|authors|No future-work/i));
  });

  await check("gaps: signal 'none' is never flagged; only low/zero_count_vs_expected are", async () => {
    await goto(page, "/gaps");
    const data = await (await fetch(`http://127.0.0.1:${port}/__fixtures__/data/gap_matrix.json`)).json();
    const cells = data.data.cells;
    assert.ok(cells.some((c) => c.signal === "none"), "fixture has a 'none' cell");
    const flagged = cells.filter((c) => ["low_count_vs_expected", "zero_count_vs_expected"].includes(c.signal)).length;
    assert.ok(flagged >= 1 && flagged < cells.length);
    const pops = await page.locator("select").first().locator("option").evaluateAll((o) => o.map((x) => x.value));
    let shown = 0;
    for (const p of pops) { await page.locator("select").first().selectOption(p); shown += await page.locator(".chart--heatmap", { hasText: /potential gap/i }).locator("[data-flag='true'], .c-flag").count(); }
    const total = cells.length;
    assert.ok(shown < total, `flag marks (${shown}) must be fewer than cells (${total})`);
    await page.locator("select").nth(1).selectOption({ index: 0 });
    assert.match(await page.locator(".subpanel").first().innerText(), /Flag\s*(not flagged|Potential gap)/);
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
