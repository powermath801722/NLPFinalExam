// 17. NLP Methodology & Validation: evaluation.json (never hand-typed), versions, spaCy and NLTK corpus statistics.
import { h, fmt, num, pct, panel, note, table, humanize, uid } from "../dom.js";
import { loadMany, methodLabel } from "../data.js";
import { AI_LABEL_DISCLOSURE, entLabelName, entName, NOT_A_REVIEW } from "../labels.js";
import * as chart from "../chartbridge.js";
import { recordHref } from "../router.js";

const COMPONENT = { entities: "Entities (spaCy EntityRuler + NER)", taxonomy: "Topic categories", study_design: "Study design", sentence_roles: "Sentence roles", hedges: "Hedges", negation: "Negation",
  boosters: "Boosters", causal_language: "Causal wording flag", finding_direction: "Finding direction" };
const metric = (x) => (x == null ? "n/a" : num(x, 3));

export async function render(route, ctx) {
  const d = await loadMany("evaluation", "nltk_stats", "spacy_stats", "topics", "flow", "retracted");
  const ev = d.evaluation, sp = d.spacy_stats, nl = d.nltk_stats, v = ctx.buildInfo.data.versions;
  const comps = ev.components;
  const anyAI = comps.some((c) => c.label_provenance.kind !== "human");
  const nEval = comps.filter((c) => c.status === "evaluated").length;

  const versions = table({ caption: "Library versions used for this build (from build_info.json)", columns: [{ key: "k", label: "Component", th: true }, { key: "v", label: "Version" }],
    rows: [["Python", v.python], ["NLTK (build)", v.nltk], ["spaCy", v.spacy], ["spaCy model en_core_web_sm", v.en_core_web_sm], ["scikit-learn", v.scikit_learn], ["Pyodide (browser)", v.pyodide], ["NLTK in Pyodide", v.pyodide_nltk]].map(([k, val]) => ({ k, v: val })) });

  const summary = table({ caption: `Validation status of ${comps.length} components`, columns: [
    { key: "c", label: "Component", th: true, render: (c) => COMPONENT[c.component] ?? humanize(c.component) }, { key: "s", label: "System", render: (c) => c.system },
    { key: "st", label: "Status", render: (c) => (c.status === "evaluated" ? "Evaluated on the held-out benchmark" : "Accuracy not yet evaluated") },
    { key: "n", label: "Items scored", numeric: true, render: (c) => (c.n_items == null ? "n/a" : fmt(c.n_items)) }, { key: "f", label: "Macro F1", numeric: true, render: (c) => metric(c.macro_f1) }], rows: comps });

  const detail = comps.map((c) => {
    if (c.status !== "evaluated") return h("article", { class: "profile" }, h("h3", {}, COMPONENT[c.component] ?? humanize(c.component)), note("Accuracy not yet evaluated."), h("p", { class: "caption" }, `System: ${c.system}. ${c.label_provenance.text}.`));
    const o = c.overall;
    return h("article", { class: "profile" }, h("h3", {}, COMPONENT[c.component] ?? humanize(c.component)),
      h("p", {}, `System: ${c.system}. Unit: ${c.unit}${c.match ? `, ${c.match} match` : ""}. Scored ${fmt(c.n_items)} items in ${fmt(c.n_docs)} documents.`),
      o ? h("dl", { class: "stats" }, stat(metric(o.p), "precision"), stat(metric(o.r), "recall"), stat(metric(o.f1), "F1"), stat(metric(c.macro_f1), "macro F1")) : null,
      c.ci95 ? h("p", {}, `95% confidence interval for ${c.ci95.metric === "macro_f1" ? "macro F1" : c.ci95.metric}: ${metric(c.ci95.lo)} to ${metric(c.ci95.hi)} (${c.ci95.method}, ${fmt(c.ci95.n_boot)} resamples).`) : null,
      c.agreement ? h("p", {}, `Agreement (${c.agreement.metric.replace("_", " ")}) ${c.agreement.value == null ? "n/a" : num(c.agreement.value, 3)} between ${c.agreement.between}, n = ${fmt(c.agreement.n)}.`) : null,
      c.confusion ? confusionSlot(c, ev, d.env.evaluation) : null,
      c.per_label.length ? table({ caption: "Per-label scores", columns: [{ key: "label", label: "Label", th: true, render: (l) => humanize(l.label) }, { key: "p", label: "P", numeric: true, render: (l) => metric(l.p) }, { key: "r", label: "R", numeric: true, render: (l) => metric(l.r) },
        { key: "f", label: "F1", numeric: true, render: (l) => metric(l.f1) }, { key: "s", label: "Support", numeric: true, render: (l) => fmt(l.support) }], rows: c.per_label }) : null,
      h("p", { class: "caption" }, `Reference labels: ${c.label_provenance.text}${c.label_provenance.human_spot_check_n != null ? ` (${fmt(c.label_provenance.human_spot_check_n)} items spot-checked by a person)` : ""}.${c.benchmark_used_for_tuning ? " The benchmark was used for tuning." : ""}`),
      c.error_examples.length ? h("details", {}, h("summary", {}, `Error examples (${c.error_examples.length})`), h("ul", { class: "plain" }, c.error_examples.map((e) => h("li", { class: "quote" }, h("blockquote", {}, h("p", {}, `“${e.text}”`)), h("p", { class: "quote__meta" }, `${e.kind}: gold ${e.gold ?? "none"}, predicted ${e.predicted ?? "none"}`))))) : null);
  });

  const dq = ev.dataset_quality;
  const lex = nl.lexical_diversity;
  const dsp = sp.displacy_samples;
  const vSlot = h("div", { class: "chart-slot" });
  const hist = nl.vader.compound.histogram;
  if (hist.length) chart.dist(vSlot, { title: "Distribution of sentence-level VADER compound scores", bins: hist, stats: nl.vader.compound, xLabel: "VADER compound score of a sentence (-1 to +1)", yLabel: "Number of sentences", unit: "sentences", method: methodLabel(d.env.nltk_stats), exploratory: true,
    caveat: nl.vader.caveat, markers: nl.vader.thresholds.map((x) => ({ x, label: `${x > 0 ? "+" : ""}${x}` })),
    caption: `Distribution of sentence-level VADER compound scores (n = ${fmt(nl.vader.n_sents)} sentences). Exploratory tone; not whether an intervention works.` });

  return h("div", { class: "view" },
    h("h1", {}, "NLP Methodology & Validation"),
    h("p", { class: "lede" }, "How the labels in this map were produced, what was measured on a held-out benchmark, and what has not been measured yet."),
    note(NOT_A_REVIEW),
    selectionLimits(d.flow),
    panel({ title: "Libraries and versions", method: "pipeline configuration (build_info.json)" }, versions,
      h("p", { class: "caption" }, "spaCy runs only at build time. In the browser, NLTK runs in Pyodide; spaCy does not run there.")),
    panel({ title: "Accuracy on the held-out benchmark", method: methodLabel(d.env.evaluation), caption: nEval ? `${nEval} of ${comps.length} components have been scored.` : "No component has been scored yet." },
      !nEval ? note("Accuracy not yet evaluated. No precision, recall or F1 is shown because none has been measured on this corpus.") : null,
      anyAI ? note(`${AI_LABEL_DISCLOSURE}. Scores below compare the system with reference labels that were produced with AI assistance, so they are not a measure against human gold standards.`) : null,
      h("p", {}, `Benchmark: ${fmt(ev.benchmark.n_docs)} documents; the development and benchmark sets are ${ev.benchmark.dev_benchmark_disjoint ? "disjoint" : "NOT disjoint"}; ${fmt(ev.benchmark.n_benchmark_runs)} scoring run(s).`),
      h("p", { class: "caption" }, "Published accuracy figures for spaCy models (for example on OntoNotes) are not claimed for academic abstracts; only the scores here, on this corpus's benchmark, count."),
      summary, detail,
      h("details", {}, h("summary", {}, "Metric definitions"), h("dl", { class: "meta-list" }, Object.entries(ev.definitions).map(([k, val]) => h("div", { class: "kv" }, h("dt", {}, k), h("dd", {}, val)))))),
    dq ? panel({ title: "Dataset quality", method: methodLabel(d.env.evaluation) },
      h("ul", {}, [`${fmt(dq.n_records)} records.`, dq.duplicate_rate == null ? null : `Duplicate rate ${pct(dq.duplicate_rate, 1)}.`, dq.n_duplicates_removed != null ? `${fmt(dq.n_duplicates_removed)} duplicates removed.` : null, `${fmt(dq.n_retracted)} retracted works excluded.`].filter(Boolean).map((t) => h("li", {}, t))),
      table({ caption: "Share of records with each field present", columns: [{ key: "k", label: "Field", th: true, render: (r) => humanize(r[0]) }, { key: "v", label: "Share present", numeric: true, render: (r) => pct(r[1], 1) }], rows: Object.entries(dq.completeness ?? {}) })) : null,
    panel({ title: "spaCy layer (computed at build time)", method: methodLabel(d.env.spacy_stats), caption: sp.caption },
      table({ caption: "Entity mentions by label", columns: [{ key: "l", label: "Label", th: true, render: (r) => entLabelName(r.label) }, { key: "m", label: "Mentions", numeric: true, render: (r) => fmt(r.n_mentions) }, { key: "r", label: "Records", numeric: true, render: (r) => fmt(r.n_records) }], rows: sp.entity_counts_by_label }),
      h("p", {}, `Entities found by EntityRuler patterns: ${fmt(sp.source_counts.ruler)}; by the statistical NER: ${fmt(sp.source_counts.ner)}.`),
      table({ caption: "Part-of-speech distribution", columns: [{ key: "p", label: "Tag", th: true, render: (r) => r.pos }, { key: "n", label: "Tokens", numeric: true, render: (r) => fmt(r.n) }, { key: "s", label: "Share", numeric: true, render: (r) => pct(r.share, 1) }], rows: sp.pos_distribution }),
      dsp.length ? [h("h3", {}, "displaCy samples"), dsp.map(displacySample)] : note("No displaCy samples are available in this build.")),
    panel({ title: "NLTK layer (computed at build time)", method: methodLabel(d.env.nltk_stats), exploratory: true, caption: nl.vader.caveat },
      h("ul", {}, [`${fmt(nl.n_docs)} abstracts, ${fmt(nl.n_tokens)} tokens.`, lex.ttr.median != null ? `Median type-token ratio ${num(lex.ttr.median, 3)} (n = ${fmt(lex.ttr.n)} records).` : "Lexical diversity: not available.", `Lexicon version ${nl.lexicon_version}; stoplists ${nl.stoplists_version}.`].map((t) => h("li", {}, t))), vSlot),
    kwicPanel(nl, d.env.nltk_stats),
    panel({ title: "Exploratory themes", method: methodLabel(d.env.topics), exploratory: true, caption: d.topics.caption }, h("p", {}, `Method ${d.topics.method}, k = ${d.topics.k}, ${fmt(d.topics.n_docs)} documents. Themes are word groups, not validated categories; see the dashboard for the list.`)),
    panel({ title: "Known limits" }, h("ul", {}, [
      "Labels are rule-based and read titles and abstracts only; full texts were not assessed.",
      "VADER is a general-purpose sentence-level lexicon. It can score a sentence about reduced cheating as negative. It is never used for direction, profiles or gaps.",
      "Co-occurrence and dependency relations do not imply causation.",
      "Pyodide results in the Analyze page use NLTK Punkt sentence splitting, not spaCy's.",
    ].map((t) => h("li", {}, t)))));
}
function confusionSlot(c, ev, env) {
  const slot = h("div", { class: "chart-slot" });
  chart.confusion(slot, { title: `Confusion matrix: ${COMPONENT[c.component] ?? c.component}`, labels: c.confusion.labels.map((l) => l.replace(/_/g, " ")), matrix: c.confusion.matrix, method: methodLabel(env),
    provenance: c.label_provenance.text, caption: `Confusion matrix for ${COMPONENT[c.component] ?? c.component} (n = ${fmt(c.n_items)} items).` });
  return slot;
}
function stat(value, label) { return h("div", { class: "stat" }, h("dt", {}, label), h("dd", {}, value)); }

/** Build-generated displaCy markup (inline styles already mapped to classes). Sanitised again here before insertion. */
function displacySample(s) {
  const doc = new DOMParser().parseFromString(s.markup, "text/html");
  doc.querySelectorAll("script,style,iframe,object,embed,link,meta,form,foreignObject").forEach((n) => n.remove());
  doc.body.querySelectorAll("*").forEach((el) => { for (const a of [...el.attributes]) if (/^on/i.test(a.name) || a.name === "style" || /^(xlink:)?href$|^src$/i.test(a.name)) el.removeAttribute(a.name); });
  const box = h("div", { class: `displacy displacy--${s.style}`, role: s.style === "dep" ? "img" : null, "aria-label": s.style === "dep" ? `Dependency parse of: ${s.text}` : null });
  for (const n of [...doc.body.childNodes]) box.append(document.importNode(n, true));
  return h("figure", { class: "chart chart--table" }, h("figcaption", {}, `${s.caption} (${s.style === "ent" ? "entities" : "dependencies"}; spaCy, build time).`), box,
    h("p", { class: "caption" }, `Source sentence ${s.record_id}#s${s.sent}: “${s.text}”`));
}

/** NLTK concordance (keyword in context). The withheld count is the build's licensing-filter count, shown only when exported. */
function kwicPanel(nl, env) {
  const k = nl.kwic;
  if (!k?.terms?.length) return null;
  const withheld = [k.n_dropped, k.dropped, k.n_withheld, k.lines_withheld].find((x) => Number.isInteger(x));
  return panel({ title: "Keyword in context (NLTK concordance)", method: methodLabel(env), exploratory: true, caption: k.display_note ?? "Lines of context around tracked terms, from abstract text that may be shown." },
    withheld != null ? note(`${fmt(withheld)} lines withheld to respect abstract licences.`) : null,
    k.terms.map((t) => h("details", { class: "kwic" },
      h("summary", {}, `${t.label}: ${fmt(t.n_matches)} matches in ${fmt(t.n_records)} records; ${fmt(t.lines.length)} lines shown`),
      t.lines.length ? table({ caption: `Concordance lines for ${t.label}`,
        columns: [{ key: "l", label: "Left context", render: (x) => x.left }, { key: "m", label: "Match", render: (x) => h("strong", {}, x.match) }, { key: "r", label: "Right context", render: (x) => x.right },
          { key: "id", label: "Record", render: (x) => h("a", { href: recordHref(x.record_id) }, x.record_id) }], rows: t.lines.slice(0, 10) }) : note("No line can be shown for this term."))));
}


// Method §15.6 limitation text; every number is read from flow.json (never typed).
function selectionLimits(flowEnv) {
  const f = flowEnv?.data ?? flowEnv;
  const stages = f?.screening?.stages ?? [];
  const eric = stages.find((st) => st.id === "build_ai_relevance_eric");
  const lang = stages.filter((st) => st.id === "build_language_script_check" || st.id === "build_language_check");
  const sum = (o) => Object.values(o || {}).reduce((a, b) => a + b, 0);
  const items = [];
  if (eric) {
    const n = sum(eric.excluded);
    items.push(h("li", {}, `The rules that check whether AI is a topic of the record (an AI term in the title or abstract, and more than a passing mention) were applied to ERIC records only, and excluded ${fmt(n)} of ${fmt(eric.records_screened)} (${pct(n / eric.records_screened, 1)}). OpenAlex records were not screened by these rules, because the OpenAlex search already requires an AI term; a check run once on this snapshot found that very few OpenAlex records would fail them (see the dataset and methodology reports), so the two sources were selected by slightly different rules.`));
  }
  if (lang.length) {
    items.push(h("li", {}, `The pipeline is English-only. ${fmt(lang.reduce((a, st) => a + sum(st.excluded), 0))} records whose source metadata said “English” but whose abstracts were in another language were excluded at build time by two simple rules (mostly non-Latin script; very few English function words). These are heuristics, not a language identifier, and research published in other languages is under-represented.`));
  }
  items.push(h("li", {}, "Some records have no DOI. For these, duplicates could only be found by comparing titles, and the link goes to the publisher's landing page or the source record instead of a DOI."));
  return panel({ title: "How records were selected: limitations", method: "screening rules (flow.json)" }, h("ul", {}, ...items));
}
