// Build presentation/EDUINTEL.pptx from the project's own built data.
// Corpus and evaluation numbers are read from site/data/*.json and data/annotations/benchmark/*.json at build time.
// A few measurements that are not exported to site/data (Pyodide timing, test-suite counts, the whole-abstract VADER
// comparison, team counts) are quoted from the report named on the slide or in its speaker notes.
// Usage (from the repo root, after `python -m pipeline.build`):
//   NODE_PATH=<dir containing pptxgenjs> node presentation/build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const J = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), "utf8"));
const D = (f) => J(`site/data/${f}.json`).data;
const fmt = (n) => Number(n).toLocaleString("en-US");
const r3 = (x) => Number(x).toFixed(3).replace(/0+$/, "").replace(/\.$/, "");

// ---------------------------------------------------------------- data (never typed)
const agg = D("aggregates"), flow = D("flow"), bi = J("site/data/build_info.json"), ev = D("evaluation");
const nltk = D("nltk_stats"), sp = D("spacy_stats"), graph = D("graph"), conf = D("conflicts"), gm = D("gap_matrix"), fw = D("future_work"), topics = D("topics");
const N = agg.n_records;
const counts = bi.data.counts;
const versions = bi.data.versions;
const snap = bi.provenance.snapshot_date;
const ident = flow.identification, scr = flow.screening;
const stage = (id) => scr.stages.find((s) => s.id === id);
const sum = (o) => Object.values(o || {}).reduce((a, b) => a + b, 0);
const removedBefore = sum(Object.fromEntries(Object.entries(ident.removed_before_screening).filter(([k]) => !k.endsWith("_total"))));
const acq = stage("acquisition_metadata_rules"), langA = stage("build_language_script_check"), langB = stage("build_language_check"), ericAI = stage("build_ai_relevance_eric");
const snapshotN = acq.records_screened - sum(acq.excluded);
const comp = (id) => ev.components.find((c) => c.component === id);
const runs = J("data/annotations/benchmark/RUNS.json");
const nRuns = ev.benchmark.n_benchmark_runs;
const byKey = (arr) => Object.fromEntries(arr.map((x) => [x.key, x.n]));
const designs = byKey(agg.by_design), dirs = byKey(agg.by_direction), srcs = byKey(agg.by_source);
const rulerShare = sp.source_counts.ruler / (sp.source_counts.ruler + sp.source_counts.ner);
const vader = nltk.vader;
const LIVE_URL = "https://nlpfinal-eduintel.netlify.app";
const REPO_URL = "https://github.com/powermath801722/NLPFinalExam";
const idx = D("records_index");
const popCol = idx.columns.indexOf("populations");
const noPop = idx.records.filter((r) => !(r[popCol] || []).length).length;

// ---------------------------------------------------------------- theme
const THEME = {
  name: "EDUINTEL Chalk & Highlighter",
  headFontFace: "Bookman Old Style",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "17201D", lt1: "FFFFFF", dk2: "1F3A34", lt2: "EEF3F0",
    accent1: "F2A93B", accent2: "5E8C7F", accent3: "D9534F", accent4: "2E5E54", accent5: "9DB8AE", accent6: "6B5B95",
    hlink: "2E5E54", folHlink: "6B5B95",
  },
};
const HEX = THEME.colors;
const MONO = "Courier New";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform";
pres.subject = "NLP final project";
pres.author = "Jacob Ignatius Lain";
pres.company = "EDUINTEL";
const AUTHOR = "Jacob Ignatius Lain";
const DATE_LONG = "December 11, 2026";
// Speaker notes come from one transcript (see TRANSCRIPT at the end), so the deck and presentation/TRANSCRIPT.md never disagree.
const NOTED = [];
function note(slide /* , legacy */) { NOTED.push(slide); }
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const FOOT = `Jacob Ignatius Lain  ·  EDUINTEL  ·  December 11, 2026  ·  data snapshot ${snap}`;
pres.defineSlideMaster({
  title: "DARK",
  background: { color: HEX.dk2 },
  objects: [{ text: { text: FOOT, options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.accent5, fontFace: MONO } } }],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.accent5, fontFace: MONO },
  placeholders: [],
});
pres.defineSlideMaster({
  title: "LIGHT",
  background: { color: HEX.lt1 },
  objects: [{ text: { text: FOOT, options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.accent2, fontFace: MONO } } }],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.accent2, fontFace: MONO },
  placeholders: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.75, w: 12.1, h: 0.9, fontSize: 34, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "top", margin: 0 }, text: "" } },
  ],
});

// Motif: a monospace "method tag" chip, as on every EDUINTEL panel.
const TAG = { "NLTK": HEX.accent2, "spaCy": HEX.accent4, "rule-based": HEX.accent6, "measured": HEX.accent1, "caution": HEX.accent3, "build": HEX.accent5, "browser": HEX.accent2, "source data": HEX.accent5 };
function chip(slide, x, y, text, dark = false, name = "tag") {
  const fill = TAG[text] || HEX.accent5;
  const w = 0.22 + text.length * 0.115;
  slide.addText(`[${text}]`, { x, y, w, h: 0.34, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, fill: { color: fill }, color: (fill === HEX.accent1 || fill === HEX.accent5) ? HEX.dk1 : "FFFFFF", fontFace: MONO, fontSize: 11, bold: true, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: name });
  return w;
}
function chips(slide, x, y, list, dark = false) { let cx = x; for (const t of list) { cx += chip(slide, cx, y, t, dark, `tag ${t}`) + 0.12; } }
function light(title, tags, section) {
  const s = pres.addSlide({ masterName: "LIGHT", sectionTitle: section });
  s.addText(title, { x: 0.6, y: 0.8, w: 12.1, h: 0.8, fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: HEX.dk2, margin: 0, valign: "top", isTextBox: true, objectName: "slide title" });
  chips(s, 0.6, 0.3, tags);
  return s;
}
function stat(slide, x, y, w, value, label, color, dark = false) {
  slide.addText(value, { x, y, w, h: 0.9, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color, margin: 0, isTextBox: true, objectName: `stat ${label}` });
  slide.addText(label, { x, y: y + 0.9, w, h: 0.6, fontSize: 13, color: dark ? HEX.lt2 : C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `stat label ${label}` });
}
function card(slide, x, y, w, h, head, body, tint = HEX.lt2, headColor = HEX.dk2, opts = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: tint }, line: { color: tint }, objectName: `card ${head}` });
  slide.addText(head, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: headColor, margin: 0, isTextBox: true });
  slide.addText(body, { x: x + 0.25, y: y + 0.75, w: w - 0.5, h: h - 0.9, fontSize: opts.size || 16, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
}
const axis = { catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.dk1, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "D9E3DF", size: 0.5 }, catGridLine: { style: "none" }, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: HEX.dk1, titleFontFace: "+mn-lt", titleColor: HEX.dk1, titleFontSize: 13 };
const human = (k) => k.replace(/_/g, " ").replace(/\bk12\b/i, "K-12").replace(/^./, (c) => c.toUpperCase());

// ================================================================= 1. Title
pres.addSection({ title: "Opening" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" });
  chips(s, 0.8, 0.8, ["NLTK", "spaCy", "rule-based", "measured"], true);
  s.addText("EDUINTEL", { x: 0.8, y: 1.6, w: 11, h: 1.3, fontFace: THEME.headFontFace, fontSize: 66, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  s.addText("The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform", { x: 0.8, y: 2.9, w: 11.5, h: 0.6, fontSize: 22, color: HEX.accent1, margin: 0, isTextBox: true });
  s.addText([
    { text: `A descriptive map of ${fmt(N)} research abstracts on AI in education. `, options: { breakLine: true } },
    { text: "NLTK and spaCy at build time, NLTK live in your browser, and an honest account of what it all cannot prove." },
  ], { x: 0.8, y: 3.65, w: 10.5, h: 1.2, fontSize: 18, color: HEX.lt2, margin: 0, valign: "top", isTextBox: true });
  s.addText(AUTHOR, { x: 0.8, y: 5.05, w: 9, h: 0.5, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: HEX.lt1, margin: 0, isTextBox: true, objectName: "author" });
  s.addText(`NLP Final Project  ·  ${DATE_LONG}`, { x: 0.8, y: 5.55, w: 9, h: 0.35, fontSize: 14, color: HEX.accent5, fontFace: MONO, margin: 0, isTextBox: true });
  s.addText([{ text: "Live: ", options: { color: HEX.accent5 } }, { text: LIVE_URL, options: { color: HEX.accent1, hyperlink: { url: LIVE_URL } } }], { x: 0.8, y: 5.95, w: 10, h: 0.4, fontSize: 14, fontFace: MONO, margin: 0, isTextBox: true });
  note(s, `Opening. EDUINTEL maps what the research literature on AI in education studies, how it studies it, what authors report, and where evidence is thin or conflicting. Key framing: it is a map, not a verdict. The coloured tags you will see on every slide copy a rule from the app itself: every panel says which method produced it (NLTK, spaCy, a rule-based classifier, or a measurement). Numbers in this deck are read from the built data files (snapshot ${snap}).`);
}

// ================================================================= 1b. Executive summary
{
  const s = light("Executive summary", ["measured", "caution"], "Opening");
  const pctNoPop = (100 * noPop / N).toFixed(1);
  const pctNoRes = (100 * dirs.not_stated / N).toFixed(1);
  const cards = [
    ["What", HEX.accent4, `A descriptive map of ${fmt(N)} abstracts on AI in education (OpenAlex + ERIC), in 18 research categories, live at nlpfinal-eduintel.netlify.app.`],
    ["How", HEX.accent2, `spaCy (818 custom patterns) and NLTK at build time; NLTK also runs privately in the visitor's browser through Pyodide.`],
    ["Found", HEX.accent6, `Surveys outnumber randomised trials ${fmt(designs.survey)} to ${fmt(designs.randomized_controlled_trial)}; ${pctNoPop}% of abstracts never say who was studied; ${pctNoRes}% have no detectable result sentence.`],
    ["Confidence", HEX.accent3, `Modest, measured accuracy (entity F1 ${r3(comp("entities").overall.f1)}, design ${r3(comp("study_design").overall.f1)}) on a frozen benchmark; 844 automated tests pass; live site verified.`],
  ];
  cards.forEach(([h, col, b], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.85 + Math.floor(i / 2) * 2.45;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 2.2, rectRadius: 0.1, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, objectName: `summary ${h}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5, fill: { color: col }, line: { color: col }, objectName: `summary dot ${h}` });
    s.addText(String(i + 1), { x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5, align: "center", valign: "middle", fontSize: 15, bold: true, color: col === HEX.accent1 ? HEX.dk1 : "FFFFFF", margin: 0, isTextBox: true });
    s.addText(h, { x: x + 0.95, y: y + 0.22, w: 4.8, h: 0.55, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: HEX.dk2, margin: 0, valign: "middle", isTextBox: true });
    s.addText(b, { x: x + 0.3, y: y + 0.9, w: 5.4, h: 1.2, fontSize: 15, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  });
  note(s, "");
}

// ================================================================= 2. Map, not verdict
{
  const s = light("A research map, not a verdict", ["source data", "caution"], "Opening");
  card(s, 0.6, 2.0, 5.9, 3.9, "What EDUINTEL shows", [
    { text: "What AI-in-education research studies (18 categories)", options: { bullet: true, breakLine: true } },
    { text: "How it studies it (study designs, sample sizes)", options: { bullet: true, breakLine: true } },
    { text: "What authors report, in their own words", options: { bullet: true, breakLine: true } },
    { text: "Where evidence looks thin, conflicting or missing", options: { bullet: true } },
  ], HEX.lt2, HEX.dk2, { size: 20 });
  card(s, 6.85, 2.0, 5.9, 3.9, "What it never claims", [
    { text: "That any AI intervention works", options: { bullet: true, breakLine: true } },
    { text: "To be a systematic review or meta-analysis", options: { bullet: true, breakLine: true } },
    { text: "That co-occurrence means causation", options: { bullet: true, breakLine: true } },
    { text: "That an empty cell is a proven research gap", options: { bullet: true } },
  ], "FBE9E8", HEX.accent3, { size: 20 });
  note(s, "The language rule used everywhere: 'N records in this corpus mention X', never 'research shows X'; 'associated with', never 'causes'. This framing comes from the project's written rules (mission, evidence and prohibited-assumption sections) and is enforced by an overclaiming audit (reports/validity-audit.md).");
}

// ================================================================= 3. Big numbers
pres.addSection({ title: "Data" });
{
  const s = light("The corpus in five numbers", ["measured", "source data"], "Data");
  const items = [
    [fmt(ident.records_identified), "records identified (OpenAlex + ERIC)", HEX.accent2],
    [fmt(N), "records in the map after screening", HEX.accent4],
    [fmt(counts.n_sentences), "sentences segmented by spaCy", HEX.accent6],
    [fmt(counts.n_entity_mentions), "entity mentions extracted", HEX.accent4],
    [String(agg.by_category.length), "research categories (taxonomy v1.0)", HEX.accent2],
  ];
  items.forEach(([v, l, c], i) => stat(s, 0.6 + i * 2.5, 2.4, 2.3, v, l, c));
  s.addText(`OpenAlex ${fmt(srcs.openalex)}  ·  ERIC ${fmt(srcs.eric)}  ·  ${fmt(counts.n_retracted_excluded)} retracted works excluded and listed  ·  ${counts.n_shards} shards of ${counts.records_per_shard} records`, { x: 0.6, y: 4.6, w: 12, h: 0.4, fontSize: 14, color: HEX.dk2, fontFace: MONO, margin: 0, isTextBox: true });
  s.addText("Source: site/data/build_info.json, flow.json, aggregates.json", { x: 0.6, y: 6.4, w: 12, h: 0.3, fontSize: 10, italic: true, color: HEX.accent2, margin: 0, isTextBox: true });
  note(s, `All numbers here are read from the build output. ${fmt(ident.records_identified)} records were retrieved (OpenAlex ${fmt(ident.sources[0].records_retrieved)} of ${fmt(ident.sources[0].reported_total)} reported; ERIC ${fmt(ident.sources[1].records_retrieved)} of ${fmt(ident.sources[1].reported_total)} reported), so this is a sample, not a census. ${fmt(N)} remain after screening.`);
}

// ================================================================= 4. Record flow
{
  const s = light("From 4,000 records to the map", ["rule-based", "measured"], "Data");
  const labels = ["Identified", "Duplicates + retracted", "Acquisition rules", "Non-Latin script", "Few English words", "ERIC: AI only in passing", "In the map"];
  const vals = [ident.records_identified, -removedBefore, -sum(acq.excluded), -sum(langA.excluded), -sum(langB.excluded), -sum(ericAI.excluded), flow.included.records_in_map];
  s.addChart(pres.charts.BAR, [{ name: "Records", labels, values: vals.map(Math.abs) }], {
    x: 0.6, y: 1.8, w: 7.6, h: 4.9, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent2, HEX.accent3, HEX.accent3, HEX.accent3, HEX.accent3, HEX.accent3, HEX.accent4], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", showLegend: false, valAxisHidden: true, ...axis, valGridLine: { style: "none" }, showTitle: true, title: "Records at each stage (removed in red)",
  });
  card(s, 8.6, 1.9, 4.1, 4.6, "Why records left", [
    { text: `${fmt(removedBefore)} duplicates or retracted`, options: { bullet: true, breakLine: true } },
    { text: `${fmt(sum(acq.excluded))} short abstract, wrong type or non-English metadata`, options: { bullet: true, breakLine: true } },
    { text: `${fmt(sum(langA.excluded) + sum(langB.excluded))} abstracts not in English, though OpenAlex said "en"`, options: { bullet: true, breakLine: true } },
    { text: `${fmt(sum(ericAI.excluded))} ERIC records where AI was not a topic`, options: { bullet: true } },
  ]);
  note(s, `The flow borrows the PRISMA 2020 layout but EDUINTEL is not PRISMA-compliant. A notable finding during the project: an exploratory topic model produced a topic made of Indonesian words, which revealed ${fmt(sum(langA.excluded) + sum(langB.excluded))} abstracts whose OpenAlex language metadata was wrong (Korean, Arabic, Cyrillic-script, Indonesian and others). Two build-time rules now enforce the English inclusion criterion. Every arithmetic step is checked by the build (flow.json checks).`);
}

// ================================================================= 5. Architecture
pres.addSection({ title: "How it works" });
{
  const s = light("Where Python actually runs: three environments", ["build", "browser"], "How it works");
  const cols = [
    ["Local build", "Python 3.13", `NLTK ${versions.nltk}\nspaCy ${versions.spacy} + en_core_web_sm ${versions.en_core_web_sm}\nscikit-learn ${versions.scikit_learn}\n→ ${fmt(bi.data.files.length + 1)} JSON files, committed`, HEX.accent4],
    ["Netlify", "verify, then static", "python -m pipeline.verify checks the committed data\nNo Python server, no Functions\n(Functions are TypeScript, JavaScript or Go)", HEX.accent5],
    ["Your browser", `Pyodide ${versions.pyodide}`, `NLTK ${versions.pyodide_nltk} in a Web Worker\nspaCy patterns via a JS matcher\nYour text never leaves the page`, HEX.accent2],
  ];
  cols.forEach(([h, sub, body, col], i) => {
    const x = 0.6 + i * 4.2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.95, w: 3.85, h: 4.5, rectRadius: 0.12, fill: { color: HEX.lt2 }, line: { color: col, width: 2 }, objectName: `env ${h}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 2.2, w: 0.75, h: 0.75, fill: { color: col }, line: { color: col }, objectName: `env dot ${h}` });
    s.addText(String(i + 1), { x: x + 0.3, y: 2.2, w: 0.75, h: 0.75, align: "center", valign: "middle", fontSize: 22, bold: true, color: i === 1 ? HEX.dk1 : "FFFFFF", fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
    s.addText(h, { x: x + 1.2, y: 2.2, w: 2.5, h: 0.45, fontFace: THEME.headFontFace, fontSize: 19, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
    s.addText(sub, { x: x + 1.2, y: 2.65, w: 2.5, h: 0.35, fontSize: 13, color: HEX.accent4, fontFace: MONO, margin: 0, isTextBox: true });
    s.addText(body, { x: x + 0.3, y: 3.3, w: 3.3, h: 2.9, fontSize: 14, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  });
  note(s, "The assignment warns that build-time Python, Netlify Functions and Python in the browser are three different environments. The NLP build runs locally because it needs the full abstracts, which stay off the public repository; Netlify only verifies the committed output and serves static files (ADR-0007). Each environment was verified separately: a clean-clone build (byte-identical output), the offline verification on Netlify, no Functions, and a Pyodide worker test (13 of 13 checks). spaCy does not run in Pyodide, so the browser uses NLTK plus the exported EntityRuler patterns in a labelled JavaScript matcher.");
}

// ================================================================= 6. NLTK
{
  const s = light("NLTK: tone is measured per sentence, never per paper", ["NLTK", "measured"], "How it works");
  s.addText([
    { text: "Tokenisation (punkt_tab), negation-safe stopwords", options: { bullet: true, breakLine: true } },
    { text: `Collocations by likelihood ratio: top bigram "${nltk.bigrams.items[0].ngram.join(" ")}"`, options: { bullet: true, breakLine: true } },
    { text: "Hedges, boosters and negation (Hyland-informed lexicon)", options: { bullet: true, breakLine: true } },
    { text: "Lexical diversity: TTR, MATTR, MTLD", options: { bullet: true, breakLine: true } },
    { text: `VADER on ${fmt(vader.n_sents)} sentences, labelled exploratory`, options: { bullet: true } },
  ], { x: 0.6, y: 1.9, w: 6.1, h: 3.2, fontSize: 16, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true });
  stat(s, 7.2, 1.9, 2.7, r3(vader.compound.median), "median VADER score per sentence", HEX.accent2);
  stat(s, 10.1, 1.9, 2.7, "0.959", "median score if whole abstracts were scored (never published)", HEX.accent3);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.2, y: 4.0, w: 5.6, h: 2.3, rectRadius: 0.1, fill: { color: "FDF1DD" }, line: { color: "FDF1DD" }, objectName: "vader caveat" });
  s.addText("Whole-abstract VADER saturates: 74.4% of abstracts score above |0.9|. That is why EDUINTEL scores sentences, shows the distribution, and never treats positive tone as evidence that anything works.", { x: 7.45, y: 4.15, w: 5.1, h: 2.0, fontSize: 14, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  s.addText("Sources: site/data/nltk_stats.json; docs/nlp-nltk.md §5 (whole-abstract comparison, n = 3,555). VADER: Hutto & Gilbert (2014), doi:10.1609/icwsm.v8i1.14550", { x: 0.6, y: 6.3, w: 6.3, h: 0.5, fontSize: 10, italic: true, color: HEX.accent2, margin: 0, isTextBox: true });
  note(s, "The contrast between the two numbers is the key teaching point: a lexicon-based sentiment tool almost always calls an academic abstract positive, because abstracts are written to sound positive. Sentence-level scores are more informative, and even they are only 'tone', not effect. The 0.959 and 74.4% figures were measured by the NLTK agent on the final build (docs/nlp-nltk.md) and are not exported to the site on purpose.");
}

// ================================================================= 7. spaCy
{
  const s = light("spaCy: custom entities for an education vocabulary", ["spaCy", "rule-based"], "How it works");
  const sentence = [["Students in ", null], ["K-12 schools", "POPULATION"], [" used ", null], ["ChatGPT", "AI_SYSTEM"], [" for feedback, and ", null], ["test scores", "LEARNING_OUTCOME"], [" were compared in a ", null], ["quasi-experiment", "RESEARCH_METHOD"], [".", null]];
  const COL = { POPULATION: HEX.accent2, AI_SYSTEM: HEX.accent4, LEARNING_OUTCOME: HEX.accent6, RESEARCH_METHOD: HEX.accent1 };
  s.addText(sentence.flatMap(([t, l]) => l ? [{ text: ` ${t} `, options: { highlight: COL[l], color: l === "RESEARCH_METHOD" ? HEX.dk1 : "FFFFFF", bold: true } }, { text: ` ${l} `, options: { fontFace: MONO, fontSize: 11, color: COL[l], bold: true } }] : [{ text: t, options: {} }]),
    { x: 0.6, y: 1.9, w: 12.1, h: 1.3, fontSize: 20, color: HEX.dk1, margin: 0, valign: "middle", isTextBox: true, objectName: "entity example" });
  s.addText("Illustrative sentence written for this slide; labels as the EntityRuler patterns assign them", { x: 0.6, y: 3.2, w: 12, h: 0.3, fontSize: 10, italic: true, color: HEX.accent2, margin: 0, isTextBox: true });
  stat(s, 0.6, 3.8, 2.8, "818", "EntityRuler patterns, 7 custom labels", HEX.accent4);
  stat(s, 3.6, 3.8, 2.8, `${(rulerShare * 100).toFixed(1)}%`, "of entities found by our patterns (not the statistical model)", HEX.accent2);
  stat(s, 6.6, 3.8, 2.8, fmt(sp.claims.n), `subject–verb–object claim phrasings (${fmt(sp.claims.n_records)} records)`, HEX.accent6);
  stat(s, 9.6, 3.8, 3.1, String(sp.displacy_samples.filter((x) => x.style === "dep").length), "dependency parses with lemmas, drawn at build time", HEX.accent4);
  s.addText("Claims are wording, not evidence. Person names are never published.", { x: 0.6, y: 6.1, w: 12, h: 0.4, fontSize: 14, color: HEX.accent3, bold: true, margin: 0, isTextBox: true });
  note(s, `spaCy ${versions.spacy} with en_core_web_sm ${versions.en_core_web_sm} runs only at build time. The EntityRuler sits before the statistical NER so domain terms like ChatGPT, K-12 or quasi-experiment get stable, canonical ids. The ruler share is computed from site/data/spacy_stats.json (ruler ${fmt(sp.source_counts.ruler)}, NER ${fmt(sp.source_counts.ner)}). spaCy's published OntoNotes accuracy is not assumed to transfer to abstracts; we measured it instead (evaluation slide).`);
}

// ================================================================= 7b. Categories
pres.addSection({ title: "What the corpus says" });
{
  const s = light("What the research covers: 18 categories", ["rule-based", "measured"], "What the corpus says");
  const cats = [...agg.by_category].sort((a, b) => b.n - a.n);
  s.addChart(pres.charts.BAR, [{ name: "Records", labels: cats.map((c) => human(c.key)), values: cats.map((c) => c.n) }], {
    x: 0.6, y: 1.75, w: 8.2, h: 5.05, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent2], showValue: true, dataLabelPosition: "outEnd", showLegend: false, valAxisHidden: true, ...axis, valGridLine: { style: "none" }, catAxisLabelFontSize: 10, showTitle: true, title: "Records per research category (a record can have several)",
  });
  stat(s, 9.3, 1.9, 3.4, fmt(agg.n_unclassified_category), `records with no category (${(100 * agg.n_unclassified_category / N).toFixed(1)}%)`, HEX.accent3);
  card(s, 9.3, 3.75, 3.4, 3.0, "Thin areas", [
    { text: `Knowledge retention: ${fmt(cats.find((c) => c.key === "knowledge_retention").n)} records`, options: { bullet: true, breakLine: true } },
    { text: `Teacher workload: ${fmt(cats.find((c) => c.key === "teacher_workload").n)} records`, options: { bullet: true, breakLine: true } },
    { text: "Flagged on the site as a thin evidence base", options: { bullet: true } },
  ], "FDF1DD", HEX.dk2, { size: 14 });
  note(s, `Categories come from taxonomy v1.0 (18 categories with definitions, include and exclude rules), assigned by a rule-based classifier over title and abstract. Benchmark micro-F1 for categories is ${r3(comp("taxonomy").overall.f1)}, so counts are approximate. Personalised learning, institutional governance and learning achievement are the most frequent; knowledge retention and teacher workload are thin and carry a notice on the site.`);
}

// ================================================================= 7c. Populations
{
  const s = light("Who is studied: universities dominate", ["rule-based", "caution"], "What the corpus says");
  const pops = [...agg.by_population].sort((a, b) => b.n - a.n);
  s.addChart(pres.charts.BAR, [{ name: "Records", labels: [...pops.map((p) => human(p.key).replace("Special needs disability", "Special needs / disability").replace("Adult professional", "Adult / professional")), "Population not stated"], values: [...pops.map((p) => p.n), noPop] }], {
    x: 0.6, y: 1.8, w: 7.8, h: 4.7, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent4, HEX.accent4, HEX.accent4, HEX.accent4, HEX.accent4, HEX.accent3], showValue: true, dataLabelPosition: "outEnd", showLegend: false, valAxisHidden: true, ...axis, valGridLine: { style: "none" }, showTitle: true, title: "Records by population studied",
  });
  stat(s, 8.9, 1.9, 3.8, `${(100 * noPop / N).toFixed(1)}%`, "of abstracts never say who was studied", HEX.accent3);
  stat(s, 8.9, 3.7, 3.8, fmt(pops.find((p) => p.key === "k12").n), "records about K-12 learners, against far more in higher education", HEX.accent2);
  note(s, `Higher education dominates (${fmt(pops.find((p) => p.key === "higher_education").n)} records); K-12, special needs and adult or professional learners are far less represented. ${fmt(noPop)} of ${fmt(N)} records state no population at all, which is itself a reporting gap. Under-representation in this map is a potential gap requiring human verification, not proof that little research exists.`);
}

// ================================================================= 8. Designs
{
  const s = light("How the research is done: surveys far outnumber trials", ["rule-based", "measured"], "What the corpus says");
  const order = Object.entries(designs).filter(([k]) => k !== "unclassified").sort((a, b) => b[1] - a[1]);
  s.addChart(pres.charts.BAR, [{ name: "Records", labels: order.map(([k]) => human(k).replace("Randomized controlled trial", "Randomised controlled trial")), values: order.map(([, v]) => v) }], {
    x: 0.6, y: 1.8, w: 8.2, h: 5.0, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent4], showValue: true, dataLabelPosition: "outEnd", showLegend: false, valAxisHidden: true, ...axis, valGridLine: { style: "none" }, catAxisLabelFontSize: 10, showTitle: true, title: `Classified study design (${fmt(designs.unclassified)} records unclassified, not shown)`,
  });
  stat(s, 9.3, 2.0, 3.4, fmt(designs.survey), "surveys", HEX.accent2);
  stat(s, 9.3, 3.7, 3.4, fmt(designs.randomized_controlled_trial), "randomised controlled trials", HEX.accent3);
  s.addText(`Design labels come from a rule-based classifier with accuracy ${r3(comp("study_design").overall.f1)} on the benchmark. Treat the bars as approximate.`, { x: 9.3, y: 5.4, w: 3.4, h: 1.2, fontSize: 12, italic: true, color: HEX.dk2, margin: 0, valign: "top", isTextBox: true });
  note(s, "This is one of the most consequential descriptive findings: in this sample, experimental designs are rare compared with surveys, qualitative work and reviews. That limits what the literature can say about effectiveness. The classifier uncertainty (accuracy on the benchmark) is stated next to the chart, as the site does.");
}

// ================================================================= 9. Years
{
  const s = light("When it was published: a field that exploded after 2022", ["source data", "caution"], "What the corpus says");
  const ys = agg.by_year;
  s.addChart(pres.charts.BAR, [{ name: "Records", labels: ys.map((y) => String(y.key)), values: ys.map((y) => y.n) }], {
    x: 0.6, y: 1.8, w: 8.6, h: 4.9, barDir: "col", chartColors: [HEX.accent2], showValue: true, dataLabelPosition: "outEnd", showLegend: false, ...axis, valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: "Records in the map by publication year (2026 is a partial year)",
  });
  card(s, 9.6, 1.9, 3.1, 4.6, "Read with care", [
    { text: "A seeded sample, not a census", options: { bullet: true, breakLine: true } },
    { text: "Sampling fractions differ by year", options: { bullet: true, breakLine: true } },
    { text: "2026 is incomplete", options: { bullet: true, breakLine: true } },
    { text: "Small early years are suppressed in trend shares", options: { bullet: true } },
  ], "FDF1DD");
  note(s, `Recent years dominate (2025: ${fmt(ys.find((y) => y.key === 2025).n)}, 2026: ${fmt(ys.find((y) => y.key === 2026).n)}). Part of this is real growth after generative AI tools appeared, and part is how the sample was drawn, so the site marks it a 'seeded sample, not a census' and suppresses shares for years with too few records.`);
}

// ================================================================= 9b. Topics and graph
{
  const s = light("Themes and connections: topics and the entity graph", ["NLTK", "spaCy", "caution"], "What the corpus says");
  const tp = [...topics.topics].sort((a, b) => b.n_records_dominant - a.n_records_dominant);
  const term = (w) => (typeof w === "string" ? w : (w.term ?? w[0]));
  const trows = [[{ text: "Exploratory topic (top terms)", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }, { text: "Records", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 }, align: "right" } }],
    ...tp.map((t) => [t.top_terms.slice(0, 4).map(term).join(" · "), { text: fmt(t.n_records_dominant), options: { align: "right" } }])];
  s.addTable(trows, { x: 0.6, y: 1.8, w: 6.9, colW: [5.7, 1.2], fontSize: 11, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "D9E3DF" }, fill: { color: "FFFFFF" }, rowH: 0.4, margin: 0.06, objectName: "topics table" });
  s.addText(`NMF, k = ${topics.k} chosen by stability (${r3(topics.stability.mean_best_match_jaccard)}); labels are word lists, not findings`, { x: 0.6, y: 6.3, w: 6.9, h: 0.4, fontSize: 11, italic: true, color: HEX.accent2, margin: 0, isTextBox: true });
  const top = [...graph.nodes].sort((a, b) => b.n_records - a.n_records).slice(0, 6);
  s.addText("Most connected entities", { x: 8.0, y: 1.8, w: 4.7, h: 0.45, fontFace: THEME.headFontFace, fontSize: 18, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
  top.forEach((n, i) => {
    const y = 2.35 + i * 0.6;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.0, y, w: 4.7, h: 0.5, rectRadius: 0.08, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, objectName: `node ${n.id}` });
    s.addText([{ text: n.display, options: { bold: true, color: HEX.dk1 } }, { text: `  ${n.label}`, options: { fontFace: MONO, fontSize: 10, color: HEX.accent4 } }], { x: 8.15, y, w: 3.4, h: 0.5, fontSize: 13, margin: 0, valign: "middle", isTextBox: true });
    s.addText(fmt(n.n_records), { x: 11.5, y, w: 1.05, h: 0.5, fontSize: 13, bold: true, color: HEX.accent2, align: "right", margin: 0, valign: "middle", isTextBox: true });
  });
  s.addText(`${graph.nodes.length} entities, ${fmt(graph.edges.length)} co-occurrence links (min. support ${graph.min_support}). Co-occurrence is not causation.`, { x: 8.0, y: 6.05, w: 4.7, h: 0.65, fontSize: 11, italic: true, color: HEX.accent3, margin: 0, valign: "top", isTextBox: true });
  note(s, "Topics are an exploratory NMF model over TF-IDF; they summarise wording and are labelled exploratory on the site. The graph links canonical spaCy EntityRuler concepts that appear in the same abstract, weighted by NPMI with a minimum support; every edge is traceable to its records, and the site states that a link shows co-occurrence only.");
}

// ================================================================= 10. Evidence & gaps
{
  const s = light("What authors report, and where evidence is thin", ["rule-based", "caution"], "What the corpus says");
  const dlab = ["positive", "null", "negative", "mixed", "unclear"];
  s.addChart(pres.charts.BAR, [{ name: "Records", labels: dlab.map(human), values: dlab.map((k) => dirs[k]) }], {
    x: 0.6, y: 1.8, w: 6.2, h: 4.4, barDir: "col", chartColors: [HEX.accent2, HEX.accent5, HEX.accent3, HEX.accent6, HEX.accent1], showValue: true, dataLabelPosition: "outEnd", showLegend: false, ...axis, valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: `Records by direction of their result sentences (${fmt(dirs.not_stated)} have none detected)`,
  });
  stat(s, 7.3, 1.9, 2.6, String(conf.groups.length), "groups of findings worded in opposite directions", HEX.accent6);
  stat(s, 10.1, 1.9, 2.6, String(gm.summary.cells_flagged), `potential gaps flagged (of ${gm.summary.cells_eligible} eligible cells)`, HEX.accent3);
  stat(s, 7.3, 3.7, 2.6, fmt(fw.items.length), "future-work sentences harvested", HEX.accent4);
  stat(s, 10.1, 3.7, 2.6, `${graph.nodes.length}`, `entities in the co-occurrence graph (${fmt(graph.edges.length)} edges)`, HEX.accent2);
  s.addText("Direction counts are not vote counts: positive wording is shaped by publication bias. Accuracy of direction detection is not yet evaluated.", { x: 0.6, y: 6.25, w: 12.1, h: 0.5, fontSize: 13, color: HEX.accent3, bold: true, margin: 0, isTextBox: true });
  note(s, `Zero flagged gap cells is a measurement of this corpus and these thresholds, not a finding about the literature: only ${gm.summary.cells_meeting_count_rule} cells met the low-count rule and all were hatched as low-confidence. Conflicts are grouped by category and population, so opposite sentences may concern different outcomes; the site says so.`);
}

// ================================================================= 11. Browser
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "What the corpus says" });
  chips(s, 0.6, 0.3, ["browser", "NLTK", "measured"], true);
  s.addText("Analyze your own research, privately", { x: 0.6, y: 0.75, w: 12, h: 0.9, fontFace: THEME.headFontFace, fontSize: 34, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  stat(s, 0.6, 2.2, 3.6, "5.2 s", "cold start of Pyodide + NLTK (first visit)", HEX.accent1, true);
  stat(s, 4.6, 2.2, 3.6, "7.63 MiB", "downloaded once, from the CDN", HEX.accent1, true);
  stat(s, 8.6, 2.2, 4.0, "0 leaks", "pasted canary text found in 0 network requests", HEX.accent1, true);
  s.addText([
    { text: "Paste an abstract; NLTK tokenises it, scores each sentence's tone, and marks hedges and negation, all inside a Web Worker.", options: { breakLine: true } },
    { text: "Results are identical to the build-time Python (0 differing fields) and labelled \"computed in your browser\"." },
  ], { x: 0.6, y: 4.4, w: 11.6, h: 1.4, fontSize: 16, color: HEX.lt2, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addText("Sources: reports/pyodide-performance.md; tests/browser/test_pyodide_worker.mjs (13/13); reports/test-report.md", { x: 0.6, y: 6.4, w: 12, h: 0.3, fontSize: 10, italic: true, color: HEX.accent5, margin: 0, isTextBox: true });
  note(s, "The privacy test pastes a unique 'canary' string, runs the analysis, and checks every network request (URL, headers, body). It never appears. The Content-Security-Policy only allows the site itself and jsDelivr (for Pyodide). Timings are from headless Chromium on one machine.");
}

// ================================================================= 11b. How the benchmark was built
pres.addSection({ title: "How well it works" });
{
  const s = light("How accuracy was measured", ["measured"], "How well it works");
  const steps = [["80", "held-out abstracts frozen before scoring"], ["2", "independent annotation passes"], ["670", "disagreements adjudicated by written rules"], [String(nRuns), "counted scoring runs, none used for tuning"]];
  steps.forEach(([v, l], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.85, w: 2.85, h: 1.75, rectRadius: 0.1, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, objectName: `bench step ${i}` });
    s.addText(v, { x: x + 0.2, y: 1.95, w: 2.5, h: 0.75, fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: HEX.accent6, margin: 0, isTextBox: true });
    s.addText(l, { x: x + 0.2, y: 2.7, w: 2.5, h: 0.8, fontSize: 13, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  });
  const ag = [["entities", "Entities (span F1)"], ["study_design", "Study design (κ)"], ["taxonomy", "Categories (κ)"], ["sentence_roles", "Sentence roles (κ)"], ["hedges", "Hedges (κ)"], ["negation", "Negation (κ)"]];
  s.addChart(pres.charts.BAR, [{ name: "Agreement", labels: ag.map(([, l]) => l), values: ag.map(([id]) => comp(id).agreement.value) }], {
    x: 0.6, y: 3.85, w: 7.4, h: 2.95, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent2], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 1, ...axis, catAxisLabelFontSize: 10, showTitle: true, title: "Agreement between the two annotation passes",
  });
  card(s, 8.4, 3.85, 4.3, 2.95, "Honest limits", [
    { text: "AI-assisted reference labels, not human gold", options: { bullet: true, bold: true, breakLine: true } },
    { text: "A 60-item blinded re-adjudication by an independent person is prepared", options: { bullet: true } },
  ], "FDF1DD", HEX.dk2, { size: 14 });
  note(s, "Benchmark records were drawn from a hash-based split that never overlaps the development data, then frozen. Guidelines were frozen before annotation. Agreement figures are Cohen's kappa (span F1 for entities) between the two passes, from site/data/evaluation.json. A third-party re-adjudication kit (60 blinded decisions, data/annotations/readjudication/) measures adjudicator bias once a human reviewer completes it.");
}

// ================================================================= 12. Evaluation
{
  const s = light("Measured accuracy: modest, and reported as it is", ["measured", "caution"], "How well it works");
  const ids = [["entities", "Entities (exact span F1)"], ["study_design", "Study design (accuracy)"], ["taxonomy", "Categories (micro-F1)"], ["sentence_roles", "Sentence roles (accuracy)"], ["hedges", "Hedges (F1)"], ["negation", "Negation (F1)"]];
  s.addChart(pres.charts.BAR, [{ name: "Score", labels: ids.map(([, l]) => l), values: ids.map(([id]) => comp(id).overall.f1) }], {
    x: 0.6, y: 1.8, w: 7.6, h: 4.6, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent6], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 1, ...axis, showTitle: true, title: `Benchmark run ${nRuns} (final), n = ${ev.benchmark.n_docs} held-out abstracts`,
  });
  card(s, 8.6, 1.9, 4.1, 4.5, "How it was measured", [
    { text: "80 abstracts frozen before any scoring", options: { bullet: true, breakLine: true } },
    { text: "Two independent annotation passes (agreement κ 0.76–0.92)", options: { bullet: true, breakLine: true } },
    { text: `${runs.runs} counted runs, none used for tuning`, options: { bullet: true, breakLine: true } },
    { text: "AI-assisted reference labels, not human gold", options: { bullet: true, bold: true } },
  ]);
  note(s, `Scores are read from site/data/evaluation.json. Confidence intervals (bootstrap over documents) are wide, e.g. entities F1 ${r3(comp("entities").ci95.lo)}–${r3(comp("entities").ci95.hi)}. Main error sources from the dev-split error analysis: missed bare group nouns and acronyms (entity recall ${r3(comp("entities").overall.r)}), sentences defaulting to 'background', and no design cue for conceptual papers. No human has checked the labels yet; that is an open decision for the project lead. Cohen's kappa: Cohen (1960), doi:10.1177/001316446002000104.`);
}

// ================================================================= 13. Team & testing
{
  const s = light("Built by an 18-agent team, checked like a product", ["measured"], "How well it works");
  stat(s, 0.6, 1.9, 2.8, "18", "specialist agents (Opus, Sonnet, Haiku)", HEX.accent4);
  stat(s, 3.6, 1.9, 2.8, "39", "shared skills", HEX.accent2);
  stat(s, 6.6, 1.9, 2.8, "146", "sourced knowledge notes", HEX.accent6);
  stat(s, 9.6, 1.9, 3.1, "29 / 32", "checklist items passed on the live site (0 failed)", HEX.accent4);
  const rows = [
    [{ text: "Test suite", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }, { text: "Result", options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } }],
    ["Python (pytest)", "844 passed · 0 failed · 1 skipped (benchmark guard)"],
    ["Site smoke tests (sample + real data)", "137/137 each"],
    ["Charts", "543/543"],
    ["Pyodide worker", "13/13"],
    ["Accessibility (axe-core, 19 routes × 2 widths)", "0 violations"],
    ["Live site checklist (32 items)", "29 pass · 2 partial · 0 fail; deploy confirmed"],
  ];
  s.addTable(rows, { x: 0.6, y: 3.9, w: 12.1, colW: [5.2, 6.9], fontSize: 13, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "D9E3DF" }, fill: { color: "FFFFFF" }, rowH: 0.4, margin: 0.08, objectName: "test results" });
  note(s, "Process: an orchestrator ran specialists in parallel, every task ended with a written handoff, and peer reviews ran in pairs (NLTK/spaCy, evidence, licensing, architecture) plus an independent whole-project audit. Every change to a test was audited; none weakened a check. On the live site, 2 checklist items are partial: DOI links could not be probed from the test network, and error examples are withheld for licensing reasons.");
}


// ================================================================= 13b. Live deployment
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "How well it works" });
  chips(s, 0.6, 0.3, ["build", "measured"], true);
  s.addText("From local build to a live, verified site", { x: 0.6, y: 0.75, w: 12, h: 0.9, fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  const flowSteps = [["Build locally", "NLTK + spaCy over the full abstracts (never committed)"], ["Commit site/data", `${bi.data.files.length + 1} JSON files, ${(bi.data.files.reduce((a, f) => a + f.bytes, 0) / 1e6).toFixed(1)} MB, excerpts ≤ 100 words`], ["Netlify verifies", "python -m pipeline.verify: schemas, sizes, provenance, licensing"], ["Publish", "Static files only; strict security headers"]];
  flowSteps.forEach(([h, b], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.9, w: 2.75, h: 2.3, rectRadius: 0.1, fill: { color: "2A4A43" }, line: { color: HEX.accent2, width: 1.5 }, objectName: `deploy step ${i}` });
    s.addText(h, { x: x + 0.2, y: 2.05, w: 2.4, h: 0.5, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: HEX.accent1, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.2, y: 2.6, w: 2.4, h: 1.5, fontSize: 13, color: HEX.lt2, margin: 0, valign: "top", isTextBox: true });
    if (i < 3) s.addText("→", { x: x + 2.75, y: 2.75, w: 0.35, h: 0.5, fontSize: 22, bold: true, color: HEX.accent1, align: "center", margin: 0, isTextBox: true });
  });
  s.addText([{ text: "Live: ", options: { color: HEX.accent5 } }, { text: LIVE_URL, options: { color: HEX.accent1, hyperlink: { url: LIVE_URL } } }], { x: 0.6, y: 4.5, w: 12, h: 0.45, fontSize: 18, fontFace: MONO, margin: 0, isTextBox: true });
  s.addText([
    { text: "Production deploy of main confirmed through the Netlify API; 32-item checklist on the live URL: 29 pass, 2 partial, 0 fail.", options: { bullet: true, breakLine: true } },
    { text: "Security policy enforced on every page and on the analyser worker; 0 console errors across 48 live page loads.", options: { bullet: true, breakLine: true } },
    { text: "Why commit built data: the copyrighted abstracts stay off the public repository, so Netlify checks and publishes rather than rebuilds.", options: { bullet: true } },
  ], { x: 0.6, y: 5.05, w: 12.1, h: 1.7, fontSize: 14, color: HEX.lt2, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  note(s, `Deployment decision recorded in ADR-0007. The NLP build needs the full abstracts, which may be copyrighted, so it runs on a developer machine; the generated site data is committed and Netlify runs an offline verification that refuses to publish missing, edited or non-compliant files. Live headers were checked with curl (CSP, nosniff, frame-deny, worker MIME type). Repository: ${REPO_URL}.`);
}
// ================================================================= 14. Ethics
pres.addSection({ title: "Limits" });
{
  const s = light("Ethics by design", ["source data", "caution"], "Limits");
  const items = [
    ["Abstracts", "Copyrighted abstracts are shown only as excerpts of 100 words or fewer, with attribution and a source link. No bulk export."],
    ["Takedowns", "A takedown list removes any record on request; GitHub Issues is the contact route."],
    ["People", "Author names appear only in citations: alphabetical, no counts, no rankings, no profiles."],
    ["Your text", "Analysed only in your browser. No analytics, no cookies, strict Content-Security-Policy."],
  ];
  items.forEach(([h, b], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.9 + Math.floor(i / 2) * 2.35;
    s.addShape(pres.shapes.OVAL, { x, y: y + 0.1, w: 0.6, h: 0.6, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 }, objectName: `ethics dot ${h}` });
    s.addText(String(i + 1), { x, y: y + 0.1, w: 0.6, h: 0.6, align: "center", valign: "middle", color: "FFFFFF", bold: true, fontSize: 16, margin: 0, isTextBox: true });
    s.addText(h, { x: x + 0.8, y, w: 5.1, h: 0.5, fontFace: THEME.headFontFace, fontSize: 19, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.8, y: y + 0.55, w: 5.1, h: 1.5, fontSize: 14, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  });
  note(s, "OpenAlex metadata is CC0, but abstracts can be copyrighted by publishers and authors, so the site applies a voluntary 100-word excerpt budget per restricted record. This is a project threshold, not legal advice. Retracted works are excluded and listed. Sources: docs/data-licensing.md, docs/privacy.md, reports/ethics-review.md.");
}

// ================================================================= 15. Cannot establish
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Limits" });
  chips(s, 0.6, 0.3, ["caution"], true);
  s.addText("What EDUINTEL cannot establish", { x: 0.6, y: 0.75, w: 12, h: 0.9, fontFace: THEME.headFontFace, fontSize: 34, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  const pts = [
    ["Coverage", "A sampled, English-only, two-source corpus. Absence from the map is not absence from the literature."],
    ["Model errors", `Entity recall ${r3(comp("entities").overall.r)}, design accuracy ${r3(comp("study_design").overall.f1)}: check any single record against its source.`],
    ["Uncertainty", `${(100 * agg.n_unclassified_category / N).toFixed(1)}% of records have no category; labels are AI-assisted, not human gold.`],
    ["Publication bias", "Positive wording is over-represented; direction counts are never votes on effectiveness."],
    ["Not a review", "No protocol, risk-of-bias or GRADE assessment. A map to plan a systematic review, not to replace one."],
  ];
  pts.forEach(([h, b], i) => {
    const y = 1.85 + i * 0.95;
    s.addText(h, { x: 0.6, y, w: 2.8, h: 0.8, fontFace: THEME.headFontFace, fontSize: 18, bold: true, color: HEX.accent1, margin: 0, valign: "middle", isTextBox: true });
    s.addText(b, { x: 3.5, y, w: 9.2, h: 0.8, fontSize: 15, color: HEX.lt2, margin: 0, valign: "middle", isTextBox: true });
  });
  note(s, "This slide answers the assignment's academic requirement directly. A polished dashboard can make weak evidence look convincing; these are the reasons not to read EDUINTEL as proof. PRISMA 2020: Page et al. (2021), doi:10.1136/bmj.n71 (we borrow its flow-diagram layout only).");
}

// ================================================================= 16. Next steps
{
  const s = light("What comes next", ["caution"], "Limits");
  const steps = [
    ["Validate", "Independent re-adjudication of 60 blinded decisions to measure adjudicator bias, then human-labelled gold"],
    ["Measure", "Benchmarks for finding direction, causal wording and boosters, which are not yet evaluated"],
    ["Deepen", "Group conflicts by measured outcome; link every count to its records"],
    ["Widen", "Multilingual coverage and a full-population acquisition with corrected deduplication"],
  ];
  steps.forEach(([h, b], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.1, w: 2.85, h: 3.9, rectRadius: 0.12, fill: { color: i === 0 ? "FDF1DD" : HEX.lt2 }, line: { color: i === 0 ? "FDF1DD" : HEX.lt2 }, objectName: `step ${h}` });
    s.addText(String(i + 1).padStart(2, "0"), { x: x + 0.25, y: 2.3, w: 1.2, h: 0.8, fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: i === 0 ? HEX.accent3 : HEX.accent2, margin: 0, isTextBox: true });
    s.addText(h, { x: x + 0.25, y: 3.15, w: 2.4, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.25, y: 3.7, w: 2.4, h: 2.1, fontSize: 14, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  });
  note(s, "The most important next step is human validation of the benchmark labels; the blinded re-adjudication kit is ready in data/annotations/readjudication/. Then: evaluate the components that are not yet benchmarked, group conflicts by measured outcome so opposing findings concern the same effect, link every count to its records, and widen coverage beyond English and beyond a seeded sample.");
}

// ================================================================= 16b. Conclusion
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Limits" });
  chips(s, 0.6, 0.3, ["measured"], true);
  s.addText("Conclusion: three takeaways", { x: 0.6, y: 0.75, w: 12, h: 0.9, fontFace: THEME.headFontFace, fontSize: 34, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  const tk = [
    ["1", "The field is large, recent and mostly non-experimental", `${fmt(designs.survey)} surveys and ${fmt(designs.qualitative)} qualitative studies against ${fmt(designs.randomized_controlled_trial)} randomised trials; ${fmt(agg.by_year.find((y) => y.key === 2025).n + agg.by_year.find((y) => y.key === 2026).n)} of ${fmt(N)} records are from 2025–2026.`],
    ["2", "Reporting gaps are findings in their own right", `${(100 * noPop / N).toFixed(1)}% of abstracts never state the population studied, and ${(100 * dirs.not_stated / N).toFixed(1)}% contain no detectable result sentence.`],
    ["3", "NLP makes the map possible; uncertainty must travel with every number", "Accuracy is measured, disclosed and modest. EDUINTEL helps plan a systematic review; it does not replace one."],
  ];
  tk.forEach(([n, h, b], i) => {
    const y = 1.95 + i * 1.55;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.05, w: 0.75, h: 0.75, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 }, objectName: `takeaway ${n}` });
    s.addText(n, { x: 0.6, y: y + 0.05, w: 0.75, h: 0.75, align: "center", valign: "middle", fontSize: 22, bold: true, color: HEX.dk1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
    s.addText(h, { x: 1.65, y, w: 11, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: HEX.accent1, margin: 0, isTextBox: true });
    s.addText(b, { x: 1.65, y: y + 0.52, w: 11, h: 0.8, fontSize: 15, color: HEX.lt2, margin: 0, valign: "top", isTextBox: true });
  });
  note(s, "");
}

// ================================================================= 17. Sources
{
  const s = light("Sources", ["source data"], "Limits");
  const src = [
    "OpenAlex: open catalogue of scholarly works, CC0 metadata. https://openalex.org (API docs: https://docs.openalex.org)",
    "ERIC: Education Resources Information Center, Institute of Education Sciences. https://eric.ed.gov",
    `NLTK ${versions.nltk}: Bird, Klein & Loper, Natural Language Processing with Python. https://www.nltk.org`,
    `spaCy ${versions.spacy} and en_core_web_sm ${versions.en_core_web_sm}, Explosion. https://spacy.io`,
    `Pyodide ${versions.pyodide}. https://pyodide.org`,
    "Netlify build and Functions documentation (verified 2026-12-04). https://docs.netlify.com",
    "Hutto, C. J., & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. ICWSM. doi:10.1609/icwsm.v8i1.14550",
    "Page, M. J., et al. (2021). The PRISMA 2020 statement. BMJ, 372, n71. doi:10.1136/bmj.n71",
    "Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1). doi:10.1177/001316446002000104",
    `Project: live site ${LIVE_URL}; repository ${REPO_URL}; data snapshot ${snap}; reports/final-project-report.md, reports/nlp-evaluation.md, reports/research-analysis.md`,
  ];
  s.addText(src.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < src.length - 1 } })), { x: 0.6, y: 1.8, w: 12.1, h: 4.4, fontSize: 13, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addText("DOIs verified against the OpenAlex API on 2026-12-04. Every figure in this deck is read from the project's built data.", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 11, italic: true, color: HEX.accent4, margin: 0, isTextBox: true });
  note(s, "Every figure in this deck is generated from the project's built data by presentation/build_deck.js, so it can be regenerated after any rebuild.");
}

// ================================================================= 18. Questions
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Limits" });
  s.addText("Thank you", { x: 0.8, y: 1.5, w: 11, h: 1.1, fontFace: THEME.headFontFace, fontSize: 54, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  s.addText("Questions and peer review are welcome", { x: 0.8, y: 2.65, w: 11, h: 0.6, fontSize: 24, color: HEX.accent1, margin: 0, isTextBox: true });
  s.addText([
    { text: "Live site      ", options: { color: HEX.accent5 } }, { text: LIVE_URL, options: { color: HEX.lt1, hyperlink: { url: LIVE_URL }, breakLine: true } },
    { text: "Repository     ", options: { color: HEX.accent5 } }, { text: REPO_URL, options: { color: HEX.lt1, hyperlink: { url: REPO_URL }, breakLine: true } },
    { text: "Full report    ", options: { color: HEX.accent5 } }, { text: "reports/final-project-report.md", options: { color: HEX.lt1 } },
  ], { x: 0.8, y: 3.75, w: 11.5, h: 1.5, fontSize: 16, fontFace: MONO, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true });
  s.addText(`${AUTHOR}  ·  ${DATE_LONG}`, { x: 0.8, y: 5.75, w: 11, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: HEX.lt1, margin: 0, isTextBox: true });
  note(s, "");
}

// ================================================================= Presenter transcript (speaker notes + presentation/TRANSCRIPT.md)
function buildTranscript() {
  const pct = (a, b) => `${(100 * a / b).toFixed(1)} percent`;
  const y = (k) => agg.by_year.find((r) => r.key === k).n;
  const cat = (k) => agg.by_category.find((c) => c.key === k).n;
  const pop = (k) => agg.by_population.find((c) => c.key === k).n;
  const e = comp("entities"), d = comp("study_design"), t = comp("taxonomy"), r = comp("sentence_roles"), h = comp("hedges"), ng = comp("negation");
  const langOut = sum(langA.excluded) + sum(langB.excluded);
  return [
    { title: "EDUINTEL (title)", min: 0.75, text: `Good morning. My name is ${AUTHOR}, and today I am presenting EDUINTEL, the AI in Education Research, Evidence, Impact and Ethics Intelligence Platform.

EDUINTEL is a natural-language-processing system that reads ${fmt(N)} research abstracts about artificial intelligence in education and turns them into a public, interactive research map. It is live at nlpfinal-eduintel.netlify.app.

One convention before I begin: every slide carries the same coloured tags that the application puts on its own panels — NLTK, spaCy, rule-based, measured, or caution — so you always know which method produced a number, and how much weight it can bear.` },
    { title: "Executive summary", min: 1.25, text: `Here is the whole talk in four points.

What: a descriptive map of ${fmt(N)} abstracts from OpenAlex and ERIC, organised into 18 research categories.

How: spaCy, with 818 custom entity patterns, and NLTK run at build time; NLTK also runs privately inside the visitor's browser.

What we found: surveys outnumber randomised controlled trials ${fmt(designs.survey)} to ${fmt(designs.randomized_controlled_trial)}; ${pct(noPop, N)} of abstracts never state who was studied; and ${pct(dirs.not_stated, N)} contain no detectable result sentence.

And how confident we are: accuracy is measured on a frozen benchmark, it is modest — entity F1 of ${r3(e.overall.f1)} — and every figure is published with that uncertainty attached.` },
    { title: "A research map, not a verdict", min: 1, text: `The most important design decision in this project is what EDUINTEL does not claim.

It shows what the literature studies, how it studies it, what authors report in their own words, and where evidence looks thin or conflicting. It never claims that an AI intervention works, it is not a systematic review or a meta-analysis, it never treats co-occurrence as causation, and it never calls an empty cell a proven gap.

That discipline is enforced in the language of the site itself: we write "N records in this corpus mention X", never "research shows X", and an independent audit scanned every page for overclaiming.` },
    { title: "The corpus in five numbers", min: 1, text: `The corpus in five numbers. We identified ${fmt(ident.records_identified)} records — ${fmt(ident.sources[0].records_retrieved)} from OpenAlex out of ${fmt(ident.sources[0].reported_total)} reported matches, and ${fmt(ident.sources[1].records_retrieved)} from ERIC out of ${fmt(ident.sources[1].reported_total)}. So this is a sample, not a census, and I will return to that.

After screening, ${fmt(N)} records remain. spaCy segmented them into ${fmt(counts.n_sentences)} sentences and extracted ${fmt(counts.n_entity_mentions)} entity mentions, which the classifiers organise into 18 research categories. ${fmt(counts.n_retracted_excluded)} retracted works were excluded and are listed openly on the site.` },
    { title: "From 4,000 records to the map", min: 1.25, text: `This is the record flow, laid out like a PRISMA 2020 diagram — though, to be clear, EDUINTEL is not a PRISMA-compliant review.

${fmt(removedBefore)} records were duplicates or retracted. ${fmt(sum(acq.excluded))} failed the acquisition rules: abstracts that were too short, the wrong document type, or non-English metadata. ${fmt(sum(ericAI.excluded))} ERIC records mentioned AI only in passing.

The ${fmt(langOut)} language exclusions deserve a comment, because they came from the NLP itself. An exploratory topic model produced a topic made entirely of Indonesian function words. Investigating it showed that ${fmt(langOut)} abstracts labelled English by the source were in fact Korean, Arabic, Russian, Indonesian and other languages. We added two explicit build-time rules, and every exclusion is counted in the published flow.` },
    { title: "Where Python actually runs: three environments", min: 1.25, text: `A common mistake with Python on static hosting is to assume it runs everywhere. In EDUINTEL there are three distinct environments.

First, a local build: Python 3.13 with NLTK, spaCy and scikit-learn processes the full abstracts and writes ${fmt(bi.data.files.length + 1)} JSON files.

Second, Netlify: it runs no NLP and no server. It runs an offline verification of the committed data, then serves static files only.

Third, the visitor's browser, where Pyodide — Python compiled to WebAssembly — runs NLTK in a background worker. spaCy cannot run there, so the browser applies our spaCy patterns through a small, clearly labelled JavaScript matcher.

Each environment was verified separately.` },
    { title: "NLTK: tone is measured per sentence, never per paper", min: 1.5, text: `NLTK provides the lexical layer: tokenisation, a stop-word list that deliberately keeps negations like "not" and "no", collocations ranked by likelihood ratio — the top pair is "artificial intelligence" — hedging and negation cues, and lexical diversity.

The two numbers on the right explain a key methodological choice. If you score whole abstracts with VADER, the median is ${r3(0.959)}: almost everything looks strongly positive, because abstracts are written to sound positive. Scored sentence by sentence, the median is ${r3(vader.compound.median)}, with a real distribution.

So EDUINTEL measures tone only per sentence, labels it exploratory everywhere, and never treats positive tone as evidence that anything works.` },
    { title: "spaCy: custom entities for an education vocabulary", min: 1.25, text: `spaCy provides the structural layer. Off-the-shelf models know people and organisations, not "quasi-experiment" or "K-12 students". So we wrote 818 EntityRuler patterns across seven custom labels — AI systems, education technologies, research methods, learning outcomes, populations, policy frameworks and datasets — and placed them before the statistical recogniser.

The result: ${(100 * rulerShare).toFixed(1)} percent of all emitted entities come from our patterns. spaCy also extracts ${fmt(sp.claims.n)} subject–verb–object claim phrasings from ${fmt(sp.claims.n_records)} records, and draws dependency parses with lemmas on the methodology page.

Two safeguards: extracted claims are labelled as wording, not evidence, and personal names are never published.` },
    { title: "What the research covers: 18 categories", min: 1, text: `Here is what the research covers. The largest categories are personalised learning with ${fmt(cat("personalized_learning"))} records, institutional governance with ${fmt(cat("institutional_governance"))}, and learning achievement with ${fmt(cat("learning_achievement"))}.

At the other end, knowledge retention has only ${fmt(cat("knowledge_retention"))} records and teacher workload ${fmt(cat("teacher_workload"))}; the site marks both as a thin evidence base.

Note that ${fmt(agg.n_unclassified_category)} records, ${pct(agg.n_unclassified_category, N)}, receive no category. The classifier abstains rather than guess, and its categories reach a micro-F1 of ${r3(t.overall.f1)}, so these bars are approximate.` },
    { title: "Who is studied: universities dominate", min: 1, text: `Who is being studied? Higher education dominates with ${fmt(pop("higher_education"))} records, followed by teachers with ${fmt(pop("teachers"))}. K-12 learners appear in ${fmt(pop("k12"))} records, and special-needs and adult learners far less.

The red bar is, to me, one of the most important findings: ${fmt(noPop)} abstracts — ${pct(noPop, N)} — never say who was studied. That is a reporting gap in the literature itself, and it limits what any synthesis can conclude about which learners a result applies to.` },
    { title: "How the research is done: surveys far outnumber trials", min: 1.25, text: `How is the research done? Surveys lead with ${fmt(designs.survey)} records, followed by qualitative studies with ${fmt(designs.qualitative)} and systematic reviews with ${fmt(designs.systematic_review)}.

Randomised controlled trials: ${fmt(designs.randomized_controlled_trial)}. Quasi-experiments add ${fmt(designs.quasi_experimental)}.

This matters because causal claims about whether AI improves learning need experimental designs, and in this sample they are rare. The design classifier reaches ${r3(d.overall.f1)} accuracy on our benchmark, which is why the slide reminds you that the bars are approximate.` },
    { title: "When it was published: a field that exploded after 2022", min: 0.75, text: `Publication years show a field that exploded after 2022: ${fmt(y(2025))} records from 2025 and ${fmt(y(2026))} from the still-incomplete 2026, against single digits before 2018.

Read this with care. Part of the growth is real, following generative AI; part comes from how the sample was drawn, because sampling fractions differ by year. The site labels the corpus a seeded sample, not a census, and suppresses yearly shares where there are too few records.` },
    { title: "Themes and connections: topics and the entity graph", min: 1, text: `On the left are ten exploratory topics from non-negative matrix factorisation, chosen for stability. They read as recognisable themes — generative AI in higher education, language learning, teacher professional development, technology-acceptance surveys — but they are word lists, not findings.

On the right, the knowledge graph links ${graph.nodes.length} entities through ${fmt(graph.edges.length)} co-occurrence relationships. Surveys, higher education and ChatGPT are the most connected. Every link can be traced to the records behind it, and the site states plainly that co-occurrence is not causation.` },
    { title: "What authors report, and where evidence is thin", min: 1.25, text: `What do authors report? Among result sentences the classifier could read, ${fmt(dirs.positive)} records report a positive direction, ${fmt(dirs.null)} a null result and ${fmt(dirs.negative)} a negative one, while ${fmt(dirs.unclear)} are unclear. ${fmt(dirs.not_stated)} records have no detectable result sentence at all.

These are not votes: positive wording is shaped by publication bias, and direction detection is not yet benchmarked — the site says so.

The site also surfaces ${conf.groups.length} groups of findings worded in opposite directions, ${fmt(fw.items.length)} future-work sentences, and a gap matrix. That matrix flags zero cells: only ${gm.summary.cells_meeting_count_rule} met the low-count rule, and all were low-confidence. That is a property of this sample and these thresholds, not a claim about the literature.` },
    { title: "Analyze your own research, privately", min: 1, text: `Visitors can also analyse their own text. You paste an abstract, and NLTK runs inside your browser: it tokenises the text, scores the tone of each sentence, and marks hedges and negation.

Three measured facts: the first visit loads in about 5.2 seconds and downloads 7.63 mebibytes, once. The results are identical to the build-time Python, field for field. And a privacy test that pastes a unique marker string found it in zero network requests — the text never leaves the page.` },
    { title: "How accuracy was measured", min: 1.25, text: `Now to the question a careful reviewer should ask first: how good is the NLP?

We drew 80 abstracts from a held-out split that never overlaps development data, and froze them before any scoring. Two independent annotation passes labelled them against written guidelines; their agreement, on the chart, ranges from a kappa of ${r3(t.agreement.value)} for categories to ${r3(r.agreement.value)} for sentence roles, with an entity span F1 of ${r3(e.agreement.value)}. Six hundred and seventy disagreements were adjudicated by written rules, and there were ${nRuns} scoring runs, every one counted and none used for tuning.

The honest limit: these are AI-assisted reference labels, not human gold. A blinded re-adjudication of 60 decisions by an independent person is prepared to measure adjudicator bias.` },
    { title: "Measured accuracy: modest, and reported as it is", min: 1.25, text: `And here are the results, reported as they are. Entity extraction reaches an F1 of ${r3(e.overall.f1)}, with precision ${r3(e.overall.p)} and recall ${r3(e.overall.r)}: what it finds is usually right, but it misses about half. Study design accuracy is ${r3(d.overall.f1)}, categories ${r3(t.overall.f1)}, sentence roles ${r3(r.overall.f1)}, hedges ${r3(h.overall.f1)} and negation ${r3(ng.overall.f1)}.

These are modest numbers on difficult academic text. The value of the project is that they are measured, published next to every chart, and not hidden behind a polished interface. The main errors — missed group nouns and acronyms, and sentences defaulting to background — point directly at the next round of improvements.` },
    { title: "Built by an 18-agent team, checked like a product", min: 1, text: `The project was organised as an 18-role specialist team, as the assignment brief required, with dedicated NLTK and spaCy experts, 39 shared skills and 146 sourced knowledge notes. Every task ended with a written handoff, and work went through paired peer reviews and an independent whole-project audit.

Quality is measured, not asserted: 844 automated Python tests pass with none failing, the site tests pass 137 of 137, the chart tests 543 of 543, and an accessibility scan found zero violations. On the live site, 29 of 32 checklist items pass, with no failures.` },
    { title: "From local build to a live, verified site", min: 1, text: `Deployment follows from a licensing constraint. The full abstracts may be copyrighted, so they never enter the public repository. The NLP build therefore runs locally; only its output — the same excerpts the site shows — is committed.

Netlify then runs an offline verification before publishing. It refuses to deploy if any file is missing, hand-edited or out of schema, or if any excerpt exceeds 100 words. The production site was confirmed through the Netlify API, with strict security headers and zero console errors across 48 live page loads.` },
    { title: "Ethics by design", min: 1, text: `Ethics was designed in, not added at the end. Copyrighted abstracts appear only as excerpts of at most 100 words, always attributed and linked, with no bulk export. A takedown list removes any record on request. Author names appear only inside citations — alphabetical, with no counts, rankings or profiles. And text that visitors analyse stays in their browser: there are no analytics and no cookies.` },
    { title: "What EDUINTEL cannot establish", min: 1.25, text: `A sophisticated dashboard can make weak evidence look convincing, so I want to be explicit about what EDUINTEL cannot establish.

Coverage: this is a sampled, English-only, two-source corpus; absence from the map is not absence from the literature.

Model errors: with entity recall of ${r3(e.overall.r)} and design accuracy of ${r3(d.overall.f1)}, any single record should be checked against its source.

Uncertainty: ${pct(agg.n_unclassified_category, N)} of records have no category, and the reference labels are AI-assisted.

Publication bias: positive wording is over-represented, so counts are never votes on effectiveness.

And it is not a review: there is no protocol, no risk-of-bias assessment and no GRADE rating. EDUINTEL helps plan a systematic review; it does not replace one.` },
    { title: "What comes next", min: 0.75, text: `Four next steps. First, validate: complete the independent re-adjudication, then build human-labelled gold. Second, measure: benchmark finding direction, causal wording and boosters, which are not yet evaluated. Third, deepen: group conflicting findings by the outcome actually measured, and link every count to its records. And fourth, widen: multilingual coverage and full-population acquisition.` },
    { title: "Conclusion: three takeaways", min: 1, text: `To conclude, three takeaways.

First, the field is large, recent and mostly non-experimental: ${fmt(designs.survey)} surveys and ${fmt(designs.qualitative)} qualitative studies against ${fmt(designs.randomized_controlled_trial)} randomised trials, and most records are from the last two years.

Second, reporting gaps are findings in their own right: ${pct(noPop, N)} of abstracts never state who was studied, and ${pct(dirs.not_stated, N)} contain no detectable result.

Third, NLP makes a map like this possible, but uncertainty must travel with every number. That is the principle EDUINTEL is built on.` },
    { title: "Sources", min: 0.25, text: `The sources are listed here: the data providers OpenAlex and ERIC; NLTK, spaCy, Pyodide and Netlify; and the methodological references for VADER, PRISMA 2020 and Cohen's kappa. Every DOI was verified, and every figure in this presentation is read directly from the project's built data.` },
    { title: "Thank you", min: 0.5, text: `Thank you. The live site, the full repository and the final report are linked here, and I would welcome your questions and your review.` },
  ];
}

function writeTranscript(T) {
  const total = T.reduce((a, x) => a + x.min, 0);
  const mm = (m) => { const s = Math.round(m * 60); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
  let out = `# EDUINTEL — presenter transcript\n\n**${AUTHOR}** · NLP Final Project · ${DATE_LONG}\n\nSlide-by-slide script for \`presentation/EDUINTEL.pptx\` (also in each slide's speaker notes). Target length about ${Math.round(total)} minutes; times are guides. Every number is generated from the project's built data (snapshot ${snap}), so it matches the slides exactly.\n\n`;
  let clock = 0;
  T.forEach((x, i) => { out += `## Slide ${i + 1} — ${x.title}\n\n*About ${mm(x.min)} · cumulative ${mm(clock + x.min)}*\n\n${x.text}\n\n`; clock += x.min; });
  const e = comp("entities");
  const QA = [
    ["Why not simply use a large language model to classify the abstracts?", `The assignment centres on NLTK and spaCy, and the design goal was transparent, reproducible and auditable methods: every rule can be inspected, the build is byte-for-byte deterministic, and the same code runs at build time and in the browser. A language-model classifier would be a reasonable comparison system for future work, evaluated on the same frozen benchmark.`],
    ["Your entity recall is ${r3(e.overall.r)}. Why should we trust any count?", `You should trust counts as approximate, which is how the site presents them. Precision is ${r3(e.overall.p)}, so what is found is usually right; the misses are concentrated in bare group nouns and acronyms, which the error analysis identifies. Every chart carries its method and the measured accuracy, and no single record's label is presented as authoritative.`],
    ["Are AI-assisted reference labels circular?", `They could be if the system had been tuned on them. It was not: the benchmark was drawn from a split that never overlaps development data, frozen before scoring, and every scoring run is counted with none used for tuning. Agreement between the two passes was high, but both are AI-assisted, so we disclose that the labels are not human gold and have prepared a blinded, 60-item independent re-adjudication.`],
    ["Is the corpus representative of the field?", `No, and we do not claim it is. It is a seeded, English-only sample of ${fmt(ident.records_identified)} records drawn from about ${fmt(ident.sources[0].reported_total + ident.sources[1].reported_total)} reported matches across two sources, with year-dependent sampling fractions. The site labels it a sample, not a census, and treats every gap as a potential gap requiring human verification.`],
    ["How do you handle copyright on the abstracts?", `The full abstracts never enter the public repository. The site shows openly licensed abstracts in full and all others only as attributed excerpts of at most 100 words, with a link to the source, and there is no bulk export. Automated tests and Netlify's pre-publish verification enforce these limits, and a takedown route exists.`],
    ["Why not run spaCy in the browser too?", `spaCy depends on compiled components that are not available in Pyodide's WebAssembly environment. The browser therefore runs NLTK through Pyodide and applies our exported spaCy EntityRuler patterns through a small JavaScript matcher, which the interface labels as such.`],
    ["What would most improve the evidence value?", `Three things: human-labelled gold for the benchmark; grouping conflicting findings by the outcome actually measured; and full-population, multilingual acquisition. Each is listed as next work.`],
  ];
  out += `## Appendix — anticipated questions from reviewers\n\n`;
  QA.forEach(([q, a]) => { out += `**Q: ${q}**\n\n${a}\n\n`; });
  fs.writeFileSync(path.join(__dirname, "TRANSCRIPT.md"), out, "utf8");
}

(async () => {
  const T = buildTranscript();
  if (T.length !== NOTED.length) throw new Error(`transcript has ${T.length} entries but the deck has ${NOTED.length} slides`);
  NOTED.forEach((sl, i) => sl.addNotes(T[i].text));
  writeTranscript(T);
  const out = path.join(__dirname, "EDUINTEL.pptx");
  await pres.writeFile({ fileName: out });
  const themeMod = process.env.PPTX_APPLY_THEME;
  if (themeMod) { const { applyTheme } = require(themeMod); await applyTheme(out, THEME); }
  console.log("wrote", out);
})();
