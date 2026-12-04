// Real-browser verification of the "Analyze Your Own Research" worker (Phase 8, Pyodide).
//
//   node tests/browser/test_pyodide_worker.mjs [--only name1,name2] [--no-report]
//
// Needs: `playwright` (Node) with Chromium, the repo .venv (nltk 3.9.4) for the parity test,
// network access to https://cdn.jsdelivr.net (Pyodide 314.0.8), and staged assets:
//   python scripts/dev/stage_browser_assets.py
// Serves site/ on an ephemeral localhost port (python -m http.server is equivalent, but this
// server also injects a <meta http-equiv> CSP into the harness page and logs requests).
// Writes reports/pyodide-performance.{json,md}. Exit code 1 if any check fails.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import http from "node:http";
import { dirname, extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const SITE = join(ROOT, "site");
const FIXTURES = join(ROOT, "tests", "browser", "fixtures");
const REPORTS = join(ROOT, "reports");
const PY = join(ROOT, ".venv", "bin", "python");
const args = process.argv.slice(2);
const only = args.includes("--only") ? args[args.indexOf("--only") + 1].split(",") : null;

// CSP from docs/privacy.md section 4 / privacy-by-design skill (header form; meta form omits
// frame-ancestors, which browsers ignore in <meta>).
const CSP_HEADER = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; style-src 'self'; font-src 'self'; form-action 'none'; base-uri 'self'; frame-ancestors 'none'";
const CSP_META = CSP_HEADER.replace("; frame-ancestors 'none'", "");
const without = (csp, token) => csp.replace(` ${token}`, "");
const CSP_NO_WASM_HEADER = without(CSP_HEADER, "'wasm-unsafe-eval'");
const CSP_NO_WASM_META = without(CSP_META, "'wasm-unsafe-eval'");

const ABSTRACTS = [
  // 1: hedges, "et al.", "e.g.", curly quotes, entities
  "This study examines how undergraduates used ChatGPT and GPT-4 as writing tutors in a randomized controlled trial (n = 214). Prior work (Smith et al. 2023) suggests that chatbots may improve feedback quality, e.g. for revision tasks, but results were mixed. Students didn’t always trust the generated feedback. We found no significant differences in final grades between groups. Limitations include a short intervention period and self-reported measures.",
  // 2: negation, boosters, abbreviations, K-12
  "Intelligent tutoring systems clearly improved engagement among K-12 learners in this quasi-experimental study. However, the effect on learning outcomes was not consistent across schools, vs. the baseline condition. Teachers reported that automated feedback could reduce workload; it never replaced their judgement. Ethical concerns about data privacy remain, and the authors caution against over-interpreting these results.",
  // 3: short, policy-like, mixed punctuation and a decimal number
  "Generative AI raises academic integrity concerns. Policies differ widely (e.g. bans vs. guidelines) across 12 universities. Survey respondents (n = 1,245) reported mean confidence of 3.8 on a 5-point scale! Is this evidence of benefit? Probably not, and certainly not causal.",
];
const CANARY = "ZQXJ-CANARY-7731-unpublished-manuscript-secret";

// ----------------------------------------------------------------------------- server
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript",
  ".json": "application/json", ".py": "text/plain; charset=utf-8", ".zip": "application/zip" };
const serverLog = [];
let serverCsp = { mode: null, csp: null }; // "header" | "meta", "full" | "nowasm"
let patternsEnvelope = null; // served at /data/entity_patterns.json when set
let patternsMissing = false; // when true, /data/entity_patterns.json returns 404 (simulates an absent file even if site/data has one)

function startServer() {
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      serverLog.push({ method: req.method, path: req.url, bodyBytes: Buffer.concat(chunks).length,
        body: Buffer.concat(chunks).toString("utf8") });
      const headers = {};
      const { mode, csp } = serverCsp; // global: the worker's own requests carry no query string
      if (mode === "header" && csp) headers["Content-Security-Policy"] = csp === "nowasm" ? CSP_NO_WASM_HEADER : CSP_HEADER;
      let file;
      if (url.pathname === "/analyze-harness.html") {
        let html = readFileSync(join(FIXTURES, "analyze-harness.html"), "utf8");
        const meta = mode === "meta" && csp
          ? `<meta http-equiv="Content-Security-Policy" content="${(csp === "nowasm" ? CSP_NO_WASM_META : CSP_META).replace(/"/g, "&quot;")}">` : "";
        res.writeHead(200, { ...headers, "Content-Type": MIME[".html"] });
        res.end(html.replace("<!--CSP-->", meta));
        return;
      }
      if (url.pathname === "/data/entity_patterns.json" && patternsMissing) {
        res.writeHead(404, headers); res.end("not found"); return;
      }
      if (url.pathname === "/data/entity_patterns.json" && patternsEnvelope) {
        res.writeHead(200, { ...headers, "Content-Type": MIME[".json"] });
        res.end(JSON.stringify(patternsEnvelope));
        return;
      }
      if (url.pathname.startsWith("/__fixtures__/")) file = join(FIXTURES, normalize(url.pathname.slice(14)));
      else file = join(SITE, normalize(url.pathname));
      if (!file.startsWith(SITE) && !file.startsWith(FIXTURES) || !existsSync(file) || file.endsWith("/")) {
        res.writeHead(404, headers); res.end("not found"); return;
      }
      res.writeHead(200, { ...headers, "Content-Type": MIME[extname(file)] || "application/octet-stream" });
      res.end(readFileSync(file));
    });
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve(server)));
}

// ----------------------------------------------------------------------------- helpers
const results = [];
const measurements = { generated: new Date().toISOString(), runs: {} };
function record(name, ok, detail) {
  results.push({ name, ok, detail });
  console.log(`${ok ? "ok  " : "FAIL"} - ${name}${detail ? `: ${detail}` : ""}`);
}
async function check(name, fn) {
  if (only && !only.includes(name)) return;
  const t = Date.now();
  try { const d = await fn(); record(name, true, d ? String(d) : `${((Date.now() - t) / 1000).toFixed(1)} s`); }
  catch (e) { record(name, false, e.message.split("\n")[0]); console.error(e.stack); }
}

function attachTracking(context, baseHost) {
  const t = { requests: [], responses: [], sizes: [], console: [], websockets: 0, pending: [] };
  context.on("request", (r) => t.requests.push({ url: r.url(), method: r.method(), post: r.postData() }));
  context.on("response", (r) => {
    t.responses.push({ url: r.url(), status: r.status() });
    t.pending.push(r.request().sizes().then((s) => t.sizes.push({ url: r.url(), ...s }), () => {}));
  });
  context.on("page", (p) => {
    p.on("console", (m) => t.console.push({ type: m.type(), text: m.text() }));
    p.on("pageerror", (e) => t.console.push({ type: "pageerror", text: String(e) }));
    p.on("websocket", () => { t.websockets += 1; });
  });
  t.bytes = async () => {
    await Promise.all(t.pending);
    const body = t.sizes.reduce((a, s) => a + (s.responseBodySize || 0), 0);
    const hdr = t.sizes.reduce((a, s) => a + (s.responseHeadersSize || 0), 0);
    const cdn = t.sizes.filter((s) => new URL(s.url).host === "cdn.jsdelivr.net");
    const own = t.sizes.filter((s) => new URL(s.url).host === baseHost);
    const sum = (a) => a.reduce((x, s) => x + (s.responseBodySize || 0) + (s.responseHeadersSize || 0), 0);
    return { total_bytes: body + hdr, body_bytes: body, header_bytes: hdr, n_responses: t.sizes.length,
      cdn_bytes: sum(cdn), cdn_n: cdn.length, own_bytes: sum(own), own_n: own.length };
  };
  return t;
}

function rssMiB() {
  try {
    const out = execFileSync("ps", ["-eo", "rss,args"], { encoding: "utf8" });
    const kb = out.split("\n").filter((l) => /pw-browsers|chrome|headless_shell/.test(l) && !/ps -eo/.test(l))
      .reduce((a, l) => a + (parseInt(l.trim().split(/\s+/)[0], 10) || 0), 0);
    return Math.round((kb / 1024) * 10) / 10;
  } catch { return null; }
}

async function openHarness(browser, base, { query = "", contextOptions = {}, csp = null } = {}) {
  serverCsp = csp ?? { mode: null, csp: null };
  const context = await browser.newContext(contextOptions);
  const tracking = attachTracking(context, new URL(base).host);
  const page = await context.newPage();
  const t0 = Date.now();
  await page.goto(`${base}/analyze-harness.html${query}`);
  return { context, page, tracking, t0 };
}
const waitReady = (page, ms = 90000) => page.waitForFunction(() => window.__harness?.ready, null, { timeout: ms });

async function heap(page) {
  const main = await page.evaluate(() => performance.memory ? { used: performance.memory.usedJSHeapSize, total: performance.memory.totalJSHeapSize } : null);
  const w = page.workers()[0];
  const worker = w ? await w.evaluate(() => performance.memory ? { used: performance.memory.usedJSHeapSize, total: performance.memory.totalJSHeapSize } : null).catch(() => null) : null;
  const mib = (o) => o && { used_mib: Math.round(o.used / 1048576 * 10) / 10, total_mib: Math.round(o.total / 1048576 * 10) / 10 };
  return { main_thread: mib(main), worker: mib(worker) };
}

function nativeParity(texts) {
  const script = `
import json, sys
sys.path.insert(0, ${JSON.stringify(join(SITE, "py"))})
import nltk_core
nltk_core.configure_nltk_data(${JSON.stringify(join(SITE, "nltk_data"))})
texts = json.load(sys.stdin)
print(json.dumps([nltk_core.to_live_result(nltk_core.analyze_text(t)) for t in texts], ensure_ascii=False))
`;
  return JSON.parse(execFileSync(PY, ["-I", "-c", script], { input: JSON.stringify(texts), encoding: "utf8" }));
}

function diff(a, b, path = "") {
  if (typeof a !== typeof b || Array.isArray(a) !== Array.isArray(b) || (a === null) !== (b === null)) return [`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`];
  if (a && typeof a === "object") {
    const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
    return [...keys].flatMap((k) => diff(a[k], b[k], `${path}/${k}`));
  }
  return a === b ? [] : [`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`];
}

// ----------------------------------------------------------------------------- main
const server = await startServer();
const base = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({ headless: true });
measurements.environment = { browser: `Chromium ${browser.version()}`, playwright: require("playwright/package.json").version,
  node: process.version, pyodide: "314.0.8", nltk_expected: "3.9.4", host: "datacenter link (not a consumer network)",
  rss_before_mib: rssMiB() };

// Entity patterns for the entity-matcher checks come from the real spaCy-layer export (built in a
// scratch file by the test; site/data is Pipeline's and is not touched).
try {
  const payload = JSON.parse(execFileSync(PY, ["-I", "-c",
    "import json,sys; sys.path.insert(0, '.'); from nlp.spacy_layer import export_patterns_for_browser as e; print(json.dumps(e()))"],
    { cwd: ROOT, encoding: "utf8" }));
  patternsEnvelope = { schema: "eduintel/entity-patterns", schema_version: "1.0.0", provenance: { note: "test fixture" }, data: payload };
} catch (e) { console.warn("entity pattern export unavailable:", e.message.split("\n")[0]); }

let coldRun; // shared between checks

await check("cold-desktop", async () => {
  const { context, page, tracking, t0 } = await openHarness(browser, base, { contextOptions: { viewport: { width: 1280, height: 800 } } });
  await waitReady(page);
  const wallReady = Date.now() - t0;
  const h = await page.evaluate(() => ({ ready: window.__harness.ready, log: window.__harness.log }));
  const stages = h.log.map((l) => l.stage);
  assert.deepEqual(stages.slice(0, 4), ["loading-pyodide", "loading-nltk", "loading-data", "ready"], "status order");
  const first = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[0]);
  assert.ok(first.ok, first.error);
  const second = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[1]);
  assert.ok(second.ok, second.error);
  const stagesAfter = (await page.evaluate(() => window.__harness.log.map((l) => l.stage)));
  assert.ok(stagesAfter.includes("analyzing"), "analyzing status posted");
  const r = first.result;
  assert.equal(r.nltk_version, "3.9.4");
  assert.equal(r.method_label, "computed in your browser");
  assert.equal(first.result.computed, "in your browser (Pyodide)");
  assert.equal(r.env.nltk, "3.9.4");
  assert.match(r.env.python, /^3\.14/);
  assert.equal(r.parity_note, "Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus uses spaCy sentence boundaries, so results can differ slightly.");
  assert.ok(r.sentences.length >= 4);
  if (patternsEnvelope) {
    assert.ok(r.entities.available);
    const ids = r.entities.items.map((e) => e.id);
    assert.ok(ids.includes("chatgpt"), `entities: ${ids}`);
    assert.equal(r.entities.label, "spaCy patterns applied in-browser by a JS matcher — not the spaCy model");
    assert.ok(r.entities.items.every((e) => e.source === "js-pattern-matcher"));
  }
  const bytes = await tracking.bytes();
  const mem = await heap(page);
  measurements.runs.cold_desktop = {
    viewport: "1280x800", time_to_ready_ms: h.ready, time_to_ready_wall_ms: wallReady,
    stage_timeline_ms: h.log, first_result_ms: first.ms, second_result_ms: second.ms,
    time_to_first_result_ms: h.ready + first.ms, ...bytes, js_heap: mem, rss_after_mib: rssMiB(),
    entity_matcher_used: Boolean(patternsEnvelope),
    n_sentences_first: r.sentences.length,
  };
  coldRun = { context, page };
  return `ready ${h.ready} ms, first result ${first.ms} ms, ${(bytes.total_bytes / 1048576).toFixed(2)} MiB`;
});

await check("warm-repeat-visit", async () => {
  // Same context, reload: HTTP cache warm (localhost has no cache headers, so revalidation
  // behaviour is Chromium heuristic; jsDelivr sends 1-year caching).
  const { context, page } = coldRun ?? {};
  assert.ok(page, "needs cold-desktop");
  const tracking = attachTracking(context, new URL(base).host);
  const t0 = Date.now();
  await page.reload();
  await waitReady(page);
  const ready = await page.evaluate(() => window.__harness.ready);
  const bytes = await tracking.bytes();
  measurements.runs.warm_reload = { time_to_ready_ms: ready, wall_ms: Date.now() - t0, ...bytes };
  return `ready ${ready} ms, ${(bytes.total_bytes / 1048576).toFixed(2)} MiB`;
});

await check("limits-and-errors", async () => {
  const { page } = coldRun ?? {};
  assert.ok(page, "needs cold-desktop");
  const empty = await page.evaluate(() => window.__harness.run("   "));
  assert.equal(empty.ok, false);
  const long = await page.evaluate(() => window.__harness.run("a".repeat(20001)));
  assert.equal(long.ok, false);
  assert.match(long.error, /20,001 characters; the limit is 20,000/);
  const atLimit = await page.evaluate(() => window.__harness.run("Learning analytics may help. ".repeat(689).slice(0, 20000)));
  assert.ok(atLimit.ok, atLimit.error);
  // Worker-side guard, bypassing the client (raw ADR-0002 messages).
  const raw = await page.evaluate(() => new Promise((resolve) => {
    const w = new Worker("/js/pyodide-worker.mjs", { type: "module" });
    const msgs = [];
    w.onmessage = ({ data }) => {
      msgs.push(data);
      if (data.type === "error" && data.id === 7) { w.terminate(); resolve(msgs); }
      if (data.type === "status" && data.stage === "ready" && !msgs.sent) { msgs.sent = true; w.postMessage({ type: "analyze", id: 7, text: "x".repeat(20001) }); }
    };
  }));
  const err = raw.find((m) => m.type === "error");
  assert.equal(err.id, 7);
  assert.match(err.message, /limit is 20,000/);
  assert.deepEqual(raw.filter((m) => m.type === "status").map((m) => m.stage).slice(0, 4), ["loading-pyodide", "loading-nltk", "loading-data", "ready"]);
  measurements.runs.at_limit_20000_chars_ms = atLimit.ms;
  return `20,000 chars analysed in ${atLimit.ms} ms; 20,001 rejected (client and worker)`;
});

await check("local-file-helper", async () => {
  const { page } = coldRun ?? {};
  assert.ok(page, "needs cold-desktop");
  const out = await page.evaluate(async () => {
    const h = window.__harness;
    const txt = await h.readLocalFile(new File(["Hello. Chatbots may help."], "a.md", { type: "text/markdown" }));
    let pdf = null;
    try { await h.readLocalFile(new File(["%PDF"], "paper.pdf", { type: "application/pdf" })); } catch (e) { pdf = e.message; }
    return { txt, pdf };
  });
  assert.equal(out.txt, "Hello. Chatbots may help.");
  assert.match(out.pdf, /PDF is not supported/);
  return "md read; pdf rejected";
});

await check("privacy-no-text-on-network", async () => {
  const { context, page, tracking } = await openHarness(browser, base, {});
  const post = [];
  context.on("request", (r) => { if (r.method() !== "GET") post.push(r.method() + " " + r.url()); });
  await waitReady(page);
  const text = `${CANARY}. ${ABSTRACTS[0]} ${CANARY}.`;
  const res = await page.evaluate((t) => window.__harness.run(t), text);
  assert.ok(res.ok, res.error);
  await page.waitForTimeout(500);
  const hosts = [...new Set(tracking.requests.map((r) => new URL(r.url).host))].sort();
  const leaks = tracking.requests.filter((r) => (r.url + (r.post ?? "")).includes(CANARY) || decodeURIComponent(r.url).includes(CANARY));
  const serverLeaks = serverLog.filter((r) => r.path.includes(CANARY) || r.body.includes(CANARY));
  assert.equal(leaks.length, 0, "canary in a browser request");
  assert.equal(serverLeaks.length, 0, "canary reached the server");
  assert.deepEqual(post, [], `non-GET requests: ${post}`);
  assert.equal(tracking.websockets, 0);
  const allowed = new Set([new URL(base).host, "cdn.jsdelivr.net"]);
  assert.ok(hosts.every((h) => allowed.has(h)), `unexpected hosts: ${hosts}`);
  const storage = await page.evaluate(async () => ({ ls: localStorage.length, ss: sessionStorage.length, cookie: document.cookie,
    idb: indexedDB.databases ? (await indexedDB.databases()).map((d) => d.name) : [] }));
  const cookies = await context.cookies();
  assert.equal(storage.ls, 0); assert.equal(storage.ss, 0); assert.equal(storage.cookie, ""); assert.equal(cookies.length, 0);
  measurements.runs.privacy = { requests_total: tracking.requests.length, hosts, methods: [...new Set(tracking.requests.map((r) => r.method))],
    requests_containing_canary: leaks.length, server_requests_containing_canary: serverLeaks.length, non_get_requests: post.length,
    websockets: tracking.websockets, storage: { ...storage, cookies: cookies.length },
    note: "IndexedDB check lists databases; Pyodide/emscripten does not persist the FS (MEMFS)." };
  await context.close();
  return `${tracking.requests.length} requests, hosts ${hosts.join(", ")}, 0 carry the canary`;
});

await check("entities-degrade-when-patterns-missing", async () => {
  patternsMissing = true;
  try {
    const { context, page } = await openHarness(browser, base, {});
    await waitReady(page);
    const res = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[0]);
    assert.ok(res.ok, res.error);
    assert.equal(res.result.entities.available, false);
    assert.deepEqual(res.result.entities.items, []);
    assert.match(res.result.entities.reason, /not available/);
    assert.ok(res.result.sentences.length > 0, "NLTK part still works");
    await context.close();
    return res.result.entities.reason;
  } finally { patternsMissing = false; }
});

await check("restart-on-timeout", async () => {
  const { context, page } = await openHarness(browser, base, { query: "?timeout=800&start=0" });
  const first = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[0]);
  assert.equal(first.ok, false);
  assert.match(first.error, /did not finish within 0.8 s/);
  // After the restart a new worker is created; allow it enough time this time.
  await page.evaluate(() => { window.__harness.analyzer.terminate(); });
  const res = await page.evaluate(async (t) => {
    const mod = await import("/js/analyzer-client.js");
    const a = mod.createAnalyzer({ timeoutMs: 60000 });
    const r = await a.analyze(t); a.terminate(); return r.nltk_version;
  }, ABSTRACTS[2]);
  assert.equal(res, "3.9.4");
  await context.close();
  return "800 ms page timeout rejected with restart message; fresh analyzer then succeeded";
});

await check("parity-native-vs-worker", async () => {
  const native = nativeParity(ABSTRACTS);
  const { context, page } = await openHarness(browser, base, {});
  await waitReady(page);
  const report = [];
  for (let i = 0; i < ABSTRACTS.length; i++) {
    const res = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[i]);
    assert.ok(res.ok, res.error);
    const { entities, computed, env, ...live } = res.result; // all fields except env (and client-only additions)
    const d = diff(native[i], live);
    report.push({ abstract: i + 1, n_chars: ABSTRACTS[i].length, n_sentences: live.sentences.length, differences: d });
  }
  measurements.runs.parity = { native: "CPython (repo .venv) nltk_core from site/py + site/nltk_data", browser: "Pyodide 314.0.8 worker", abstracts: report };
  await context.close();
  const total = report.reduce((a, r) => a + r.differences.length, 0);
  assert.equal(total, 0, JSON.stringify(report.filter((r) => r.differences.length)));
  return `3 abstracts, ${report.map((r) => r.n_sentences).join("/")} sentences, 0 differing fields`;
});

await check("mobile-iphone", async () => {
  const { defaultBrowserType, ...iphone } = devices["iPhone 13"];
  const { context, page, tracking, t0 } = await openHarness(browser, base, { contextOptions: iphone });
  await waitReady(page);
  const ready = await page.evaluate(() => window.__harness.ready);
  const res = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[1]);
  assert.ok(res.ok, res.error);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const bytes = await tracking.bytes();
  measurements.runs.mobile_iphone13 = { descriptor: "iPhone 13 (viewport/UA/touch emulation on Chromium; no CPU or network throttling)",
    viewport: `${iphone.viewport.width}x${iphone.viewport.height}`, time_to_ready_ms: ready, first_result_ms: res.ms, horizontal_overflow_px: overflow, ...bytes };
  await context.close();
  return `ready ${ready} ms, first result ${res.ms} ms, overflow ${overflow}px`;
});

for (const [label, query, expectWorks] of [
  ["csp-meta-full", `?x=meta`, { mode: "meta", csp: "full" }],
  ["csp-header-full", `?x=header`, { mode: "header", csp: "full" }],
]) {
  await check(label, async () => {
    const { context, page, tracking, t0 } = await openHarness(browser, base, { query, csp: expectWorks });
    await waitReady(page);
    const ready = await page.evaluate(() => window.__harness.ready);
    const res = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[0]);
    assert.ok(res.ok, res.error);
    const bad = tracking.console.filter((c) => c.type === "error" || c.type === "pageerror" || /Content Security Policy|Refused/.test(c.text));
    assert.deepEqual(bad, [], `console problems: ${JSON.stringify(bad)}`);
    measurements.runs[label.replace(/-/g, "_")] = { policy: (serverCsp.mode === "meta") ? CSP_META : CSP_HEADER, delivered_as: (serverCsp.mode === "meta") ? "<meta http-equiv>" : "HTTP header on every response incl. the worker",
      works: true, time_to_ready_ms: ready, first_result_ms: res.ms, console_errors_or_csp_violations: bad.length };
    await context.close();
    return `works; ready ${ready} ms; 0 console errors / CSP violations`;
  });
}

for (const [label, query, cspSpec] of [
  ["csp-header-no-wasm-unsafe-eval", `?x=header&timeout=75000`, { mode: "header", csp: "nowasm" }],
  ["csp-meta-no-wasm-unsafe-eval", `?x=meta&timeout=75000`, { mode: "meta", csp: "nowasm" }],
]) {
  await check(label, async () => {
    const { context, page, tracking } = await openHarness(browser, base, { query, csp: cspSpec });
    const started = Date.now();
    // Race: either the worker becomes ready (meta CSP does not govern the worker script) or an error surfaces.
    const res = await page.evaluate((t) => window.__harness.run(t), ABSTRACTS[0]);
    const elapsed = Date.now() - started;
    const cspMsgs = tracking.console.filter((c) => /Content Security Policy|CompileError|wasm/i.test(c.text)).map((c) => c.text.slice(0, 160));
    measurements.runs[label.replace(/-/g, "_")] = { policy: (serverCsp.mode === "meta") ? CSP_NO_WASM_META : CSP_NO_WASM_HEADER,
      delivered_as: (serverCsp.mode === "meta") ? "<meta http-equiv> on the page only" : "HTTP header on every response incl. the worker",
      analysis_ok: res.ok, error: res.ok ? null : res.error, ms_until_outcome: elapsed, console_csp_messages: cspMsgs.slice(0, 3) };
    await context.close();
    if ((serverCsp.mode === "header")) {
      assert.equal(res.ok, false, "analysis should fail without 'wasm-unsafe-eval'");
      assert.match(res.error, /timed out after 60 s|Could not start/);
      assert.ok(elapsed < 70000, `outcome took ${elapsed} ms (hang?)`);
      return `error after ${(elapsed / 1000).toFixed(1)} s (no hang): ${res.error}`;
    }
    return res.ok ? `meta CSP does not govern the module worker: analysis still succeeded in ${elapsed} ms` : `error after ${(elapsed / 1000).toFixed(1)} s: ${res.error}`;
  });
}

// ----------------------------------------------------------------------------- report
measurements.environment.rss_end_mib = rssMiB();
await browser.close();
server.close();
const failed = results.filter((r) => !r.ok);
measurements.checks = results;
if (!args.includes("--no-report") && !only) {
  mkdirSync(REPORTS, { recursive: true });
  writeFileSync(join(REPORTS, "pyodide-performance.json"), JSON.stringify(measurements, null, 2) + "\n");
  const m = measurements.runs, mib = (b) => (b / 1048576).toFixed(2);
  const c = m.cold_desktop, w = m.warm_reload, mo = m.mobile_iphone13;
  const row = (r) => r ? `| ${r.time_to_ready_ms} | ${r.first_result_ms ?? "-"} | ${mib(r.total_bytes)} | ${r.n_responses} |` : "";
  const lines = [
    "# Pyodide worker performance (measured)", "",
    `Generated by \`node tests/browser/test_pyodide_worker.mjs\` on ${measurements.generated.slice(0, 10)}. ${measurements.environment.browser}, Playwright ${measurements.environment.playwright}, Node ${measurements.environment.node}.`,
    "", "**Network caveat:** all numbers come from a datacenter link, headless Chromium, no CPU or network throttling, one run per row (n = 1). Real visitors on mobile or slow links will be slower; treat these as lower bounds, not typical values. Localhost serves our own files uncompressed; Netlify compresses text files.", "",
    "| Run | time to ready (ms) | first result (ms) | transferred (MiB, bodies + headers) | responses |", "|---|---:|---:|---:|---:|",
    c ? `| Cold, desktop 1280x800 ${row(c)}` : "", w ? `| Warm reload (same context) | ${w.time_to_ready_ms} | - | ${mib(w.total_bytes)} | ${w.n_responses} |` : "",
    mo ? `| Cold, iPhone 13 emulation ${row(mo)}` : "", "",
  ];
  if (c) lines.push(`Cold desktop detail: ${mib(c.cdn_bytes)} MiB from cdn.jsdelivr.net (${c.cdn_n} responses), ${mib(c.own_bytes)} MiB from this site (${c.own_n} responses); time to first result (ready + first analysis) ${c.time_to_first_result_ms} ms; second analysis ${c.second_result_ms} ms; 20,000-character analysis ${m.at_limit_20000_chars_ms} ms.`,
    `JS heap (performance.memory): main thread ${JSON.stringify(c.js_heap.main_thread)}, worker ${c.js_heap.worker ? JSON.stringify(c.js_heap.worker) : "n/a (performance.memory is not exposed in Chromium workers; verified)"}. WebAssembly linear memory is not in the JS heap; coarse whole-browser RSS (ps) went from ${measurements.environment.rss_before_mib} MiB (browser launched, no page yet) to ${c.rss_after_mib} MiB after the cold run.`, "",
    "Stage timeline (ms since page script start): " + c.stage_timeline_ms.map((l) => `${l.stage} ${l.at}`).join(", "), "");
  lines.push("## CSP", "", "| Policy | Delivered as | Outcome |", "|---|---|---|");
  for (const k of ["csp_meta_full", "csp_header_full"]) if (m[k]) lines.push(`| \`${m[k].policy}\` | ${m[k].delivered_as.replace("<meta http-equiv>", "`<meta http-equiv>`")} | works; 0 console errors or CSP violations; ready ${m[k].time_to_ready_ms} ms |`);
  for (const k of ["csp_header_no_wasm_unsafe_eval", "csp_meta_no_wasm_unsafe_eval"]) if (m[k]) lines.push(`| same without \`'wasm-unsafe-eval'\` | ${m[k].delivered_as.replace("<meta http-equiv>", "`<meta http-equiv>`")} | ${m[k].analysis_ok ? "analysis still succeeded" : `error after ${(m[k].ms_until_outcome / 1000).toFixed(1)} s: ${m[k].error}`} |`);
  if (m.parity) lines.push("", "## Parity (native CPython vs worker)", "", ...m.parity.abstracts.map((a) => `- Abstract ${a.abstract}: ${a.n_chars} chars, ${a.n_sentences} sentences, ${a.differences.length} differing fields${a.differences.length ? ": " + a.differences.slice(0, 5).join("; ") : ""}`));
  if (m.privacy) lines.push("", "## Privacy check", "", `${m.privacy.requests_total} requests to ${m.privacy.hosts.join(", ")}; methods ${m.privacy.methods.join(", ")}; non-GET ${m.privacy.non_get_requests}; WebSockets ${m.privacy.websockets}; requests containing the canary text: ${m.privacy.requests_containing_canary} (browser side) and ${m.privacy.server_requests_containing_canary} (server side); localStorage ${m.privacy.storage.ls}, sessionStorage ${m.privacy.storage.ss}, cookies ${m.privacy.storage.cookies}.`);
  lines.push("", "## Check results", "", ...results.map((r) => `- ${r.ok ? "PASS" : "FAIL"} \`${r.name}\`: ${r.detail ?? ""}`), "");
  writeFileSync(join(REPORTS, "pyodide-performance.md"), lines.join("\n"));
}
console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
process.exit(failed.length ? 1 : 0);
