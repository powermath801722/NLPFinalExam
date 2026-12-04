// 16. Analyze Your Own Research: NLTK in Pyodide (module worker) + JS entity matcher. Text never leaves the browser.
// No storage of the text, no URL state, no fetch that carries it (the analyzer client makes the only requests).
import { h, fmt, num, pct, panel, note, table, uid, link, humanize } from "../dom.js";
import { loadData, DATA_BASE } from "../data.js";
import { entName, entLabelName, ENTITY_MATCHER_LABEL } from "../labels.js";

const STAGES = {
  "loading-pyodide": "Loading Python (about 8 MB (7.6 MiB measured), first visit only)…",
  "loading-nltk": "Loading NLTK…",
  "loading-data": "Loading language data (tokenizer, stopwords, VADER lexicon)…",
  ready: "Ready. Paste text and press Analyze.",
  analyzing: "Analyzing in your browser…",
};

let client = null;      // { analyzer, mod }
let lastStage = null;   // survives navigation so a revisit shows the current state
let onStage = () => {};

async function getClient() {
  if (client) return client;
  const mod = await import("../analyzer-client.js");
  const analyzer = mod.createAnalyzer({ patternsUrl: `${DATA_BASE}entity_patterns.json`, onStatus: (s) => { lastStage = s; onStage(s); } });
  client = { analyzer, mod };
  return client;
}

export async function render(route, ctx) {
  const { analyzer, mod } = await getClient();
  const ids = { text: uid("text"), file: uid("file"), notice: "privacy-short", hint: uid("hint"), why: uid("why") };

  const status = h("p", { class: "status", role: "status", id: "an-status" }, lastStage ? STAGES[lastStage] ?? lastStage : "The analyser has not started yet.");
  const progress = h("progress", { class: "progress", "aria-label": "Loading the analyser" });
  progress.hidden = lastStage === "ready" || lastStage === "analyzing";
  onStage = (s) => { status.textContent = STAGES[s] ?? s; progress.hidden = s === "ready" || s === "analyzing"; };

  const ta = h("textarea", { id: ids.text, name: "text", rows: 10, autocomplete: "off", spellcheck: "true", "aria-describedby": `${ids.notice} ${ids.hint}` });
  const counter = h("span", { id: ids.hint, class: "hint" }, `0 of ${fmt(mod.MAX_CHARS)} characters. Paste an abstract or a few paragraphs.`);
  ta.addEventListener("input", () => { counter.textContent = `${fmt(ta.value.length)} of ${fmt(mod.MAX_CHARS)} characters.${ta.value.length > mod.MAX_CHARS ? " This is over the limit; please shorten it." : ""}`; });
  const file = h("input", { type: "file", id: ids.file, accept: ".txt,.md,text/plain,text/markdown" });
  const out = h("div", { id: "an-results", tabindex: "-1" });
  const btn = h("button", { type: "button", class: "btn", id: "an-run", "aria-describedby": ids.why }, "Analyze");
  const why = h("span", { id: ids.why, class: "hint" }, "Analysis starts when the analyser is ready; first use downloads about 8 MB (7.6 MiB measured).");
  const clear = h("button", { type: "button", class: "btn btn--secondary" }, "Clear text and results");

  file.addEventListener("change", async () => {
    const f = file.files?.[0]; if (!f) return;
    try { ta.value = await mod.readLocalFile(f); ta.dispatchEvent(new Event("input")); out.replaceChildren(); }
    catch (e) { out.replaceChildren(note(e.message, "error")); }
    file.value = "";
  });
  clear.addEventListener("click", () => { ta.value = ""; ta.dispatchEvent(new Event("input")); out.replaceChildren(); status.focus?.(); ta.focus(); });

  let busy = false;
  btn.addEventListener("click", async () => {
    if (busy) return;
    const text = ta.value;
    busy = true; btn.setAttribute("aria-disabled", "true"); why.textContent = "Analysis in progress; the button is unavailable until it finishes.";
    out.replaceChildren(h("p", { class: "loading", role: "status" }, lastStage === "ready" ? "Analyzing…" : "Waiting for the analyser to finish loading…"));
    try {
      const result = await analyzer.analyze(text);
      const corpus = await loadData("nltk_stats").catch(() => null);
      out.replaceChildren(results(result, text, corpus));
      out.focus();
    } catch (e) {
      out.replaceChildren(note(`${e.message} ${/limit|enter some text/i.test(e.message) ? "" : "If this keeps happening, check your connection (the analyser downloads Python from jsDelivr the first time) and press Analyze again."}`, "error"));
    } finally { busy = false; btn.removeAttribute("aria-disabled"); why.textContent = "Your text is analysed on this device."; }
  });

  analyzer.start(); // opening this view is the trigger for the (lazy) Pyodide download

  return h("div", { class: "view" },
    h("h1", {}, "Analyze Your Own Research"),
    h("p", { class: "lede" }, "Paste an abstract or paragraph, or load a .txt or .md file, to see sentence tone, hedging, negation, vocabulary and entity matches. Everything is computed in your browser."),
    panel({ title: "Your text", method: "computed in your browser" },
      h("p", { id: ids.notice, class: "privacy-short" }, h("strong", {}, "Your text stays on your device."), " It is analysed in your browser and is never uploaded or stored by EDUINTEL. No cookies, no analytics. ", link("#/privacy", "Privacy notice"), "."),
      h("div", { class: "field" }, h("label", { for: ids.text }, "Text to analyse"), ta, counter),
      h("div", { class: "field" }, h("label", { for: ids.file }, "Or load a .txt or .md file from your device (read in your browser; PDF is not supported)"), file),
      h("p", { class: "actions" }, btn, clear), why,
      h("div", { class: "analyser-status" }, status, progress)),
    out,
    panel({ title: "What runs where" },
      h("ul", {}, [
        "Sentence splitting, VADER tone, hedge and negation cues and vocabulary counts: NLTK 3.9.4 running in Pyodide (WebAssembly) in a background worker in your browser.",
        `Entity matches: ${ENTITY_MATCHER_LABEL}. spaCy itself cannot run in the browser.`,
        "Sentences are split by NLTK Punkt here, while the corpus uses spaCy sentence boundaries, so results can differ slightly from the corpus view.",
        "VADER tone is an exploratory, sentence-level lexicon score. It does not measure whether an intervention works.",
      ].map((t) => h("li", {}, t)))));
}

function results(r, text, corpus) {
  const slice = (s) => text.slice(s.start, s.end);
  // The worker result (schemas/live_result.schema.json) carries per-sentence values and the tone summary; it has no
  // `measures` block and no tone label. Counts below are taken from the per-sentence arrays that exist.
  const nS = r.sentences.length;
  const countOf = (f) => r.sentences.filter(f).length;
  const measures = [
    { label: "positive tone (VADER)", n: r.tone?.share_pos == null ? null : Math.round(r.tone.share_pos * nS), share: r.tone?.share_pos, definition: "Sentence tone score at or above the positive threshold; exploratory." },
    { label: "negative tone (VADER)", n: r.tone?.share_neg == null ? null : Math.round(r.tone.share_neg * nS), share: r.tone?.share_neg, definition: "Sentence tone score at or below the negative threshold; exploratory." },
    { label: "hedging cue present", n: countOf((s) => (s.hedges ?? []).length > 0), definition: "Sentence contains a hedge cue from the lexicon." },
    { label: "booster cue present", n: countOf((s) => (s.boosters ?? []).length > 0), definition: "Sentence contains a booster cue from the lexicon." },
    { label: "negated", n: countOf((s) => s.negated === true), definition: "Sentence contains a negation cue." },
  ].map((m) => ({ ...m, share: m.share ?? (nS ? m.n / nS : null) }));
  const env = r.env && typeof r.env === "object" ? Object.entries(r.env).map(([k, v]) => `${k} ${v}`).join(", ") : "";
  const ents = r.entities;
  const cd = corpus?.lexical_diversity, vd = corpus?.vader;
  return h("div", { class: "results" },
    h("h2", {}, "Results ", h("span", { class: "badge badge--filled" }, "Computed in your browser")),
    h("p", {}, "Computed in your browser: NLTK (in Pyodide) and a JavaScript matcher using spaCy-style patterns. This is not the spaCy model."),
    r.parity_note ? note(r.parity_note) : null,
    env ? h("p", { class: "caption" }, `Environment: ${env}. ${r.computed ?? ""}`) : null,
    panel({ title: "Summary", level: 3, method: "NLTK (in your browser)" },
      h("dl", { class: "stats" }, stat(fmt(r.n_chars), "characters"), stat(fmt(r.sentences.length), "sentences (NLTK Punkt)"), stat(fmt(r.tokens.n_tokens), "words"),
        stat(fmt(r.tokens.n_types), "distinct words"), stat(num(r.tokens.ttr), "type-token ratio"))),
    panel({ title: "Sentence-level measures", level: 3, method: "NLTK (in your browser)", exploratory: true, caption: r.tone?.caveat ?? "Evaluative tone (VADER) is exploratory; it does not measure whether anything works." },
      h("p", {}, `Mean sentence tone ${r.tone?.mean == null ? "n/a" : num(r.tone.mean)} (VADER, n = ${fmt(nS)} sentences).`),
      table({ caption: `Number and share of the ${fmt(nS)} sentences with each property`, columns: [{ key: "label", label: "Measure", th: true, render: (m) => humanize(m.label) }, { key: "n", label: "Sentences", numeric: true, render: (m) => (m.n == null ? "n/a" : fmt(m.n)) },
        { key: "s", label: "Share", numeric: true, render: (m) => (m.share == null ? "n/a" : pct(m.share, 0)) }, { key: "d", label: "Definition", render: (m) => m.definition }], rows: measures }),
      (r.caveats ?? []).length ? h("ul", { class: "plain caption" }, r.caveats.map((c) => h("li", {}, c))) : null),
    panel({ title: "Sentences", level: 3, method: "NLTK (in your browser)", exploratory: true },
      table({ caption: "Each sentence with tone and cues found", columns: [{ key: "i", label: "#", numeric: true, render: (s) => String(r.sentences.indexOf(s) + 1) }, { key: "t", label: "Sentence", render: slice },
        { key: "tone", label: "Tone (VADER)", numeric: true, render: (s) => num(s.tone) }, { key: "h", label: "Hedges", render: (s) => (s.hedges ?? []).map((x) => x.text ?? x.cue).join(", ") || "none" }, { key: "b", label: "Boosters", render: (s) => (s.boosters ?? []).map((x) => x.text ?? x.cue).join(", ") || "none" },
        { key: "n", label: "Negation", render: (s) => (s.negations ?? []).map((x) => x.text ?? x.cue).join(", ") || (s.negated ? "yes" : "none") }], rows: r.sentences })),
    panel({ title: "Most frequent content words", level: 3, method: "NLTK (in your browser)" },
      table({ caption: "Top terms after stopword removal", columns: [{ key: "term", label: "Term", th: true }, { key: "count", label: "Count", numeric: true, render: (t) => fmt(t.count) }], rows: r.top_terms }),
      (r.bigrams ?? []).length ? table({ caption: "Frequent word pairs", columns: [{ key: "g", label: "Pair", th: true, render: (b) => b.ngram.join(" ") }, { key: "c", label: "Count", numeric: true, render: (b) => fmt(b.count) }], rows: r.bigrams }) : null),
    panel({ title: "Entity matches", level: 3, method: "spaCy patterns applied by a JavaScript matcher in your browser", caption: ENTITY_MATCHER_LABEL },
      !ents?.available ? note(ents?.reason ?? "Entity patterns are not available.") :
        ents.items.length ? table({ caption: `${fmt(ents.items.length)} entity matches`, columns: [{ key: "t", label: "Text", th: true, render: (e) => `“${text.slice(e.start, e.end)}”` }, { key: "l", label: "Type", render: (e) => entLabelName(e.label) }, { key: "i", label: "Canonical entity", render: (e) => entName(e.id) }], rows: ents.items }) : note("No entity patterns matched this text.")),
    cd?.ttr?.median != null || vd?.share_pos != null ? panel({ title: "For comparison: the corpus", level: 3, method: "NLTK (corpus values computed at build time)", caption: "Corpus values use spaCy sentence boundaries and abstract-length texts, so comparisons are rough. Type-token ratio depends strongly on text length." },
      table({ caption: "Your text and the corpus", columns: [{ key: "m", label: "Measure", th: true }, { key: "y", label: "Your text", numeric: true }, { key: "c", label: "Corpus", numeric: true }],
        rows: [cd?.ttr?.median != null ? { m: "Type-token ratio (corpus median)", y: num(r.tokens.ttr), c: `${num(cd.ttr.median)} (n = ${fmt(cd.ttr.n)} records)` } : null,
               vd?.share_pos != null ? { m: "Share of sentences with positive VADER tone", y: pct(r.tone.share_pos, 1), c: `${pct(vd.share_pos, 1)} (n = ${fmt(vd.n_sents)} sentences)` } : null].filter(Boolean) })) : null);
}
function stat(value, label) { return h("div", { class: "stat" }, h("dt", {}, label), h("dd", {}, value)); }
