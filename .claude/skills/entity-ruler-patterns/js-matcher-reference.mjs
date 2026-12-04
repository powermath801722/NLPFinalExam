// Reference JS matcher for site/data/entity_patterns.json (EDUINTEL).
// Applies exported spaCy EntityRuler patterns in the browser. It is NOT the spaCy
// model: label every hit "spaCy patterns applied in-browser by a JS matcher".
// Policy mirrors the EntityRuler: case-insensitive, longest match wins, then earliest.
// Tested with Node 22: node js-matcher-reference.mjs <entity_patterns.json> "text"

// One tokenizer for both patterns and input, so hyphenated forms split identically.
export const tokenize = (s) =>
  [...s.matchAll(/[A-Za-z0-9]+(?:'[a-z]+)?|[^\sA-Za-z0-9]/g)].map((m) => ({
    text: m[0], lower: m[0].toLowerCase(), start: m.index, end: m.index + m[0].length,
  }));

function tokOk(tok, spec) {
  return Object.entries(spec).every(([attr, v]) => {
    const val = attr === "LOWER" ? tok.lower : tok.text; // ORTH / TEXT are case-sensitive
    if (typeof v === "string") return val === v;
    return Array.isArray(v?.IN) ? v.IN.includes(val) : false;
  });
}

export function compile(P) {
  return [
    ...P.phrases.map((p) => ({ label: p.label, id: p.id,
      test: tokenize(p.text).map((t) => (tk) => tk.lower === t.lower) })),
    ...P.token_patterns.map((p) => ({ label: p.label, id: p.id,
      test: p.pattern.map((spec) => (tk) => tokOk(tk, spec)) })),
  ];
}

export function match(text, compiled) {
  const toks = tokenize(text), hits = [];
  for (let i = 0; i < toks.length; i++)
    for (const s of compiled)
      if (i + s.test.length <= toks.length && s.test.every((f, k) => f(toks[i + k])))
        hits.push({ start: toks[i].start, end: toks[i + s.test.length - 1].end,
                    label: s.label, id: s.id, len: s.test.length });
  hits.sort((a, b) => b.len - a.len || a.start - b.start);
  const out = [];
  for (const h of hits) if (!out.some((o) => h.start < o.end && o.start < h.end)) out.push(h);
  return out.sort((a, b) => a.start - b.start)
    .map(({ len, ...h }) => ({ ...h, text: text.slice(h.start, h.end), source: "js-pattern-matcher" }));
}

if (typeof process !== "undefined" && process.argv[1]?.endsWith("js-matcher-reference.mjs")) {
  const fs = await import("node:fs");
  const P = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  console.log(JSON.stringify(match(process.argv[3] ?? "", compile(P)), null, 1));
}
