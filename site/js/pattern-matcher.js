// EDUINTEL in-browser entity pattern matcher (ES module, no dependencies).
//
// Applies the EntityRuler patterns exported at build time by nlp/spacy_layer.py
// (export_patterns_for_browser -> site/data/entity_patterns.json) to pasted text.
// This is NOT the spaCy model: spaCy does not run in the browser or in Pyodide.
// Every hit carries source: "js-pattern-matcher", and the UI must label results
// "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
//
// Policy mirrors the build-time EntityRuler (phrase_matcher_attr = LOWER):
//   * case-insensitive (lower case), whole tokens only (word boundaries);
//   * longest match first (in tokens), then earliest; no overlapping hits;
//   * ambiguous bare names (optional `gates`, e.g. "claude", "canvas") are kept only when
//     the text also matches the gate's context regex (`gate_contexts`), as in the
//     eduintel_ambiguity_gate spaCy component. entity_patterns schema 1.0.0 has no gate
//     fields yet, so without them every pattern is applied ungated.
// Known differences from spaCy: this tokenizer is not spaCy's tokenizer (it splits every
// hyphen, e.g. "GPT-4-based" still yields "GPT-4"), and patterns that need LEMMA/POS are
// skipped at export time (listed in `skipped`).
// Derived from .claude/skills/entity-ruler-patterns/js-matcher-reference.mjs.

export const SOURCE = "js-pattern-matcher";
export const NOTE = "spaCy patterns applied in-browser by a JS matcher — not the spaCy model";

const TOKEN_RE = /[\p{L}\p{N}]+|['’][sS](?![\p{L}\p{N}])|[^\s\p{L}\p{N}]/gu;

/** Normalise one token for comparison: lower case, curly apostrophe and Unicode dashes to ASCII. */
export function norm(s) {
  return s.toLowerCase().replace(/’/g, "'").replace(/[‐-―−]/g, "-");
}

/**
 * Tokenize text into {text, lower, start, end} (end exclusive, UTF-16 offsets).
 * The same tokenizer is applied to pattern text and input text.
 */
export function tokenize(text) {
  const out = [];
  for (const m of String(text).matchAll(TOKEN_RE)) {
    out.push({ text: m[0], lower: norm(m[0]), start: m.index, end: m.index + m[0].length });
  }
  return out;
}

function specTest(spec) {
  const checks = Object.entries(spec).map(([attr, value]) => {
    const pick = attr === "LOWER" ? (t) => t.lower : (t) => t.text; // ORTH / TEXT: case-sensitive
    if (typeof value === "string") {
      const want = attr === "LOWER" ? norm(value) : value;
      return (t) => pick(t) === want;
    }
    if (value && Array.isArray(value.IN)) {
      const set = new Set(attr === "LOWER" ? value.IN.map(norm) : value.IN);
      return (t) => set.has(pick(t));
    }
    return () => false; // unsupported operator: never matches
  });
  return (t) => checks.every((f) => f(t));
}

const compiledCache = new WeakMap();

/** Accept either the exported `data` payload or the full ADR-0001 envelope. */
function payload(patterns) {
  if (patterns && patterns.data && patterns.data.phrases) return patterns.data;
  return patterns;
}

/**
 * Compile exported patterns once (cached per patterns object).
 * Phrases are indexed by their first normalised token for speed.
 */
export function compilePatterns(patterns) {
  const P = payload(patterns);
  if (!P || !Array.isArray(P.phrases)) throw new TypeError("entity patterns: missing 'phrases'");
  const cached = compiledCache.get(P);
  if (cached) return cached;
  const byFirst = new Map();
  const seen = new Set();
  for (const p of P.phrases) {
    const toks = tokenize(p.text).map((t) => t.lower);
    if (toks.length === 0) continue;
    const key = `${p.label}\u0000${p.id}\u0000${toks.join(" ")}`;
    if (seen.has(key)) continue;
    seen.add(key);
    if (!byFirst.has(toks[0])) byFirst.set(toks[0], []);
    byFirst.get(toks[0]).push({ label: p.label, id: p.id, toks });
  }
  const tokenPatterns = (P.token_patterns || []).map((p) => ({
    label: p.label, id: p.id, tests: p.pattern.map(specTest),
  }));
  const gates = new Map(Object.entries(P.gates || {}));
  const contexts = new Map(
    Object.entries(P.gate_contexts || {}).map(([k, src]) => [k, new RegExp(src, "iu")]),
  );
  const compiled = { byFirst, tokenPatterns, gates, contexts, kinds: P.kinds || {} };
  compiledCache.set(P, compiled);
  return compiled;
}

/**
 * Find entity mentions in `text` with the exported EntityRuler patterns.
 * @param {string} text  pasted text
 * @param {object} patterns  `data` payload (or full envelope) of /data/entity_patterns.json;
 *   optional `kinds` ({id: {kind, display}}, e.g. from taxonomy.json) adds kind/display
 * @returns {Array<{start:number,end:number,text:string,label:string,id:string,
 *                  kind:(string|null),display:(string|null),source:string}>} sorted by start
 */
export function matchEntities(text, patterns) {
  const C = compilePatterns(patterns);
  const src = String(text ?? "");
  const toks = tokenize(src);
  const hits = [];
  for (let i = 0; i < toks.length; i++) {
    for (const p of C.byFirst.get(toks[i].lower) || []) {
      const n = p.toks.length;
      if (i + n > toks.length) continue;
      let ok = true;
      for (let k = 1; k < n && ok; k++) ok = toks[i + k].lower === p.toks[k];
      if (ok) hits.push({ i, n, label: p.label, id: p.id });
    }
    for (const p of C.tokenPatterns) {
      const n = p.tests.length;
      if (i + n <= toks.length && p.tests.every((f, k) => f(toks[i + k]))) {
        hits.push({ i, n, label: p.label, id: p.id });
      }
    }
  }
  // Longest (in tokens) first, then earliest, then label/id for a stable order.
  hits.sort((a, b) => b.n - a.n || a.i - b.i || (a.label + a.id).localeCompare(b.label + b.id));
  const taken = new Uint8Array(toks.length);
  const chosen = [];
  for (const h of hits) {
    let free = true;
    for (let k = h.i; k < h.i + h.n && free; k++) free = taken[k] === 0;
    if (!free) continue;
    for (let k = h.i; k < h.i + h.n; k++) taken[k] = 1;
    chosen.push(h);
  }
  const out = [];
  for (const h of chosen) {
    const start = toks[h.i].start;
    const end = toks[h.i + h.n - 1].end;
    const surface = src.slice(start, end);
    const gate = C.gates.get(norm(surface));
    if (gate !== undefined) {
      const ctx = C.contexts.get(gate);
      if (!ctx || !ctx.test(src)) continue;
    }
    const k = C.kinds[h.id] || {};
    out.push({
      start, end, text: surface, label: h.label, id: h.id,
      kind: k.kind ?? null, display: k.display ?? null, source: SOURCE,
    });
  }
  return out.sort((a, b) => a.start - b.start);
}
