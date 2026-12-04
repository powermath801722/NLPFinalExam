// EDUINTEL "Analyze Your Own Research": page-side client (ES module, no dependencies).
//
// Wraps the module worker (site/js/pyodide-worker.mjs, ADR-0002 protocol) and adds:
//   * request ids, a page-side timeout (default 60 s) and restart-on-timeout;
//   * the JS entity matcher (site/js/pattern-matcher.js) over /data/entity_patterns.json;
//   * readLocalFile(): reads a local .txt/.md file in the browser (FileReader). Nothing is
//     uploaded. PDF (and any other format) is out of scope.
//
// Privacy: pasted text goes to the worker via postMessage and to matchEntities() on the
// main thread. This module never sends it over the network. The only fetches it makes are
// GETs of the static pattern file.
//
// Usage:
//   import { createAnalyzer, readLocalFile } from "/js/analyzer-client.js";
//   const analyzer = createAnalyzer({ onStatus: (stage) => ... });
//   const r = await analyzer.analyze(text);   // r = live result + {computed, env, entities}
//   analyzer.terminate();

import { matchEntities, NOTE as ENTITY_NOTE, SOURCE as ENTITY_SOURCE } from "./pattern-matcher.js";

export const MAX_CHARS = 20_000;
export const PAGE_TIMEOUT_MS = 60_000;
export const ENTITY_LABEL = ENTITY_NOTE; // "spaCy patterns applied in-browser by a JS matcher — not the spaCy model"
export const LOCAL_FILE_EXTENSIONS = [".txt", ".md"];
export const MAX_FILE_BYTES = 1_000_000;

/**
 * @param {{onStatus?: (stage: string) => void,
 *          workerUrl?: string | URL, patternsUrl?: string, timeoutMs?: number}} [options]
 * @returns {{start(): void, analyze(text: string): Promise<object>, terminate(): void}}
 */
export function createAnalyzer({
  onStatus = () => {},
  workerUrl = new URL("./pyodide-worker.mjs", import.meta.url),
  patternsUrl = "/data/entity_patterns.json",
  timeoutMs = PAGE_TIMEOUT_MS,
} = {}) {
  let worker = null;
  let nextId = 1;
  const pending = new Map(); // id -> {resolve, reject, timer}
  let patternsPromise = null;

  function failAll(message) {
    for (const [id, p] of pending) {
      clearTimeout(p.timer);
      p.reject(new Error(message));
      pending.delete(id);
    }
  }

  function start() {
    if (worker) return;
    worker = new Worker(workerUrl, { type: "module" });
    worker.onmessage = ({ data }) => {
      if (data.type === "status") onStatus(data.stage);
      else if (data.type === "result") {
        const p = pending.get(data.id);
        if (!p) return;
        clearTimeout(p.timer);
        pending.delete(data.id);
        p.resolve({ result: data.result, computed: data.computed, env: data.env });
      } else if (data.type === "error") {
        if (data.id == null) failAll(data.message); // init failure: nothing can succeed
        else {
          const p = pending.get(data.id);
          if (!p) return;
          clearTimeout(p.timer);
          pending.delete(data.id);
          p.reject(new Error(data.message));
        }
      }
    };
    worker.onerror = (ev) => failAll(`Worker error: ${ev.message || "failed to start"}`);
  }

  function restart() {
    if (worker) worker.terminate();
    worker = null;
  }

  /** Load the exported EntityRuler patterns once; degrade gracefully if missing. */
  function loadPatterns() {
    patternsPromise ??= fetch(patternsUrl)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((env) => ({ patterns: env.data ?? env, error: null }))
      .catch((e) => ({ patterns: null, error: String(e?.message ?? e) }));
    return patternsPromise;
  }

  async function entities(text) {
    const { patterns, error } = await loadPatterns();
    if (!patterns) {
      return { available: false, label: ENTITY_LABEL, source: ENTITY_SOURCE, items: [],
               reason: `Entity patterns are not available (${error}).` };
    }
    try {
      return { available: true, label: ENTITY_LABEL, source: ENTITY_SOURCE, reason: null,
               items: matchEntities(text, patterns) };
    } catch (e) {
      return { available: false, label: ENTITY_LABEL, source: ENTITY_SOURCE, items: [],
               reason: `Entity matcher failed: ${e?.message ?? e}` };
    }
  }

  function analyzeInWorker(text) {
    start();
    const id = nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(id);
        restart(); // a synchronous Python call cannot be interrupted; start fresh next time
        reject(new Error(`The analysis did not finish within ${timeoutMs / 1000} s. The analyser was restarted; please try again.`));
      }, timeoutMs);
      pending.set(id, { resolve, reject, timer });
      worker.postMessage({ type: "analyze", id, text });
    });
  }

  return {
    start,
    async analyze(text) {
      if (typeof text !== "string" || !text.trim()) throw new Error("Please enter some text to analyse.");
      if (text.length > MAX_CHARS) {
        throw new Error(`Text is ${text.length.toLocaleString("en-US")} characters; the limit is ${MAX_CHARS.toLocaleString("en-US")}. Please paste a shorter excerpt.`);
      }
      const [{ result, computed, env }, ents] = await Promise.all([analyzeInWorker(text), entities(text)]);
      return { ...result, computed, env, entities: ents };
    },
    terminate() {
      failAll("The analyser was stopped.");
      restart();
    },
  };
}

/**
 * Read a local .txt or .md file as text, in the browser only (FileReader, no upload).
 * PDF and other formats are out of scope and rejected with a clear message.
 * @param {File} file
 * @returns {Promise<string>}
 */
export function readLocalFile(file) {
  return new Promise((resolve, reject) => {
    const name = (file?.name ?? "").toLowerCase();
    if (!LOCAL_FILE_EXTENSIONS.some((ext) => name.endsWith(ext))) {
      reject(new Error("Only .txt and .md files are supported. PDF is not supported; please copy and paste the text instead."));
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      reject(new Error(`File is ${(file.size / 1e6).toFixed(1)} MB; the limit is ${MAX_FILE_BYTES / 1e6} MB.`));
      return;
    }
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error("The file could not be read."));
    reader.readAsText(file);
  });
}
