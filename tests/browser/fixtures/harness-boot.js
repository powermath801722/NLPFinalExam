// Test fixture: wires the analyzer client to the harness page and records timings.
import { createAnalyzer, readLocalFile } from "/js/analyzer-client.js";

const t0 = performance.now();
const params = new URLSearchParams(location.search);
const log = [];
window.__harness = { log, t0, ready: null, readLocalFile };

const analyzer = createAnalyzer({
  timeoutMs: Number(params.get("timeout") || 60000),
  onStatus: (stage) => {
    const at = Math.round(performance.now() - t0);
    log.push({ stage, at });
    document.getElementById("status").textContent = stage;
    if (stage === "ready" && !window.__harness.ready) window.__harness.ready = at;
  },
});
window.__harness.analyzer = analyzer;
window.__harness.run = async (text) => {
  const started = performance.now();
  try {
    const r = await analyzer.analyze(text);
    document.getElementById("out").textContent = JSON.stringify(r).slice(0, 200);
    return { ok: true, result: r, ms: Math.round(performance.now() - started) };
  } catch (e) {
    document.getElementById("out").textContent = String(e.message);
    return { ok: false, error: String(e.message), ms: Math.round(performance.now() - started) };
  }
};
document.getElementById("go").addEventListener("click", () =>
  window.__harness.run(document.getElementById("t").value));
if (params.get("start") !== "0") analyzer.start();
window.__harness.booted = true;
