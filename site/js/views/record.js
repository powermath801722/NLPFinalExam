// Record detail (#/record/<id>): metadata, attribution (docs/data-licensing.md section 2.5), abstract display,
// highlighted entities and cues, "why this label?" cues, sentence roles, design, categories, similar records.
import { h, fmt, num, pct, panel, note, table, link, external, safeUrl, confBadge, badge, humanize, uid } from "../dom.js";
import { loadRecord, loadIndex, methodLabel, loadJSON } from "../data.js";
import { recordHref } from "../router.js";
import { catName, designName, popName, roleName, dirName, entName, entLabelName, reportProblemUrl, attribution, fillTemplate, ATTRIBUTION } from "../labels.js";
import { sourceName } from "./shared.js";

const CUE_NAME = { role: "sentence role", hedge: "hedge (uncertainty wording)", booster: "booster (strong wording)", negation: "negation", verb_class: "claim verb class",
  design: "study design", category: "topic category", population: "population", sample_size: "sample size", limitation: "limitation" };

export async function render(route, ctx) {
  const loaded = await loadRecord(route.id);
  if (!loaded) {
    return h("div", { class: "view" }, h("h1", {}, "Record not found in this snapshot"),
      note(`No record with id ${route.id} exists in the data snapshot of ${ctx.buildInfo.provenance.snapshot_date}. It may have been removed, or the link may be from an older snapshot.`),
      h("p", {}, link("#/explorer", "Back to the Research Explorer")));
  }
  const { row, detail: d, captions } = loaded;
  const index = await loadIndex();
  const shardEnv = await loadJSON(`records/shard-${String(row.shard).padStart(3, "0")}`);
  const m = methodLabel(shardEnv);
  const ad = d.abstract_display;
  const text = ad?.text ?? "";
  const srcUrl = safeUrl(ad?.source_url) ?? (d.doi ? `https://doi.org/${d.doi}` : safeUrl(d.source_records[0]?.url));
  const doiUrl = d.doi ? `https://doi.org/${d.doi}` : null;
  const authors = d.authors.slice(0, 3).join(", ") + (d.authors.length > 3 || d.authors_truncated ? " et al." : "");
  const cite = h("p", { class: "citation" }, `${authors}. (${row.year}). ${row.title}. ${row.venue ?? "venue not reported"}. `,
    srcUrl ? external(srcUrl, srcUrl) : "no link available");

  // ---- abstract with highlights
  const ents = d.entities.map((e) => ({ start: e.start, end: e.end, cls: "hl hl--ent", tag: e.label, title: `${entLabelName(e.label)}: ${e.id ? entName(e.id) : "not canonicalised"} (${e.source === "ruler" ? "spaCy EntityRuler" : "spaCy NER"})` }));
  const cues = d.cues.filter((c) => c.kind !== "role").map((c) => ({ start: c.start, end: c.end, cls: `hl hl--cue hl--${c.kind}`, tag: c.kind.replace("_", " "), title: `${CUE_NAME[c.kind] ?? c.kind}: ${humanize(c.label)} (rule ${c.rule})` }));
  const abstractBody = h("div", { class: "abstract hl-on", id: "abstract-text" });
  const quote = h("blockquote", { class: "abstract__text", cite: srcUrl ?? undefined }, h("p", {}, highlight(text, nonOverlapping([...ents, ...cues]))));
  const toggle = h("input", { type: "checkbox", checked: true, id: "hl-toggle" });
  toggle.addEventListener("change", () => abstractBody.classList.toggle("hl-on", toggle.checked));
  abstractBody.append(
    h("p", { class: "abstract__label" }, ad ? blockLabel(ad.is_excerpt) : null),
    ad ? quote : note("No abstract text is displayed for this record."),
    ad ? h("p", { class: "attribution" }, ad.attribution) : null,
    srcUrl ? h("p", { class: "attribution" }, ad?.is_excerpt ? "Read the full abstract at the source: " : "Source: ", external(srcUrl, srcUrl)) : null);

  // ---- tables
  const sentText = (s) => text.slice(s.start, s.end);
  const cueRows = d.cues.map((c) => ({ ...c, quote: text.slice(c.start, c.end), sentence: d.sentences.find((s) => s.sent === c.sent) }));
  const designCues = cueRows.filter((c) => c.kind === "design");

  return h("div", { class: "view record" },
    h("p", { class: "breadcrumb" }, link("#/explorer", "← Research Explorer")),
    h("h1", {}, row.title),
    cite,
    panel({ title: "Record metadata", method: "source metadata" },
      h("dl", { class: "meta-list" },
        kv("Record id", row.record_id), kv("Year", String(row.year)), kv("Publication type", humanize(row.type)), kv("Venue", row.venue ?? "not reported"),
        kv("DOI", doiUrl ? external(doiUrl, doiUrl) : "none recorded"),
        kv("Open access (as reported)", row.is_open_access == null ? "not reported" : row.is_open_access ? "reported open access" : "not open access"),
        kv("Cited by (as reported by the source at the snapshot date)", row.cited_by_count == null ? "not reported" : `${fmt(row.cited_by_count)} works`),
        kv("Cited by other records in this corpus", d.n_in_corpus_citations == null ? "not available" : `${fmt(d.n_in_corpus_citations)} records`),
        ...d.source_records.map((s) => kv(`Source: ${sourceName(s.source)}`, h("span", {}, `record ${s.source_id}, query ${s.query_id}, retrieved ${s.retrieved_at.slice(0, 10)} · `, external(s.url, "source record page")))))),
    panel({ title: "Abstract", method: `${m} (entities by spaCy, cues by NLTK and rules; computed at build time)`, id: "abstract" },
      h("div", { class: "toolbar" }, h("label", { class: "check", for: "hl-toggle" }, toggle, " Show highlighted entities and cues")),
      abstractBody,
      h("p", { class: "caption" }, "Highlights are EDUINTEL's labels, not the authors'. Each highlight carries its type as visible text. Entities: spaCy EntityRuler/NER at build time. Cues: hedges, boosters and negation from NLTK-based lexicon rules; design, category and population cues from the rule-based classifier."),
      ents.length || cues.length ? null : note("No entities or cues are highlighted in the displayed text.")),
    panel({ title: "Study design, topics and populations", method: "rule-based classifier (built with spaCy and NLTK features, computed at build time)", caption: captions.design },
      h("dl", { class: "meta-list" },
        kv("Primary study design", h("span", {}, row.design === "unclassified" ? "Unclassified" : designName(row.design), " ", confBadge(row.design_confidence), row.design_confidence ? "" : " (no confidence: not classified)")),
        kv("All design labels", d.design_labels.length ? d.design_labels.map(designName).join(", ") : "none"),
        kv("Paradigm", d.design_paradigm ? humanize(d.design_paradigm) : "not stated"),
        kv("Sample size as stated", d.sample_size ? `${fmt(d.sample_size.n)} ${d.sample_size.unit} (“${text.slice(d.sample_size.start, d.sample_size.end)}”)` : "not stated in the displayed text"),
        kv("Topics (categories) with confidence", row.categories.length ? h("span", {}, row.categories.map((c) => [badge(`${catName(c.id)}: ${c.confidence} confidence`, c.confidence === "high" ? "filled" : c.confidence === "medium" ? "outline" : "dashed"), " "])) : "none assigned (unclassified)"),
        kv("Populations", row.populations.length ? row.populations.map(popName).join(", ") : "not stated")),
      h("h3", {}, "Evidence passage for the design label"),
      designCues.length ? h("ul", { class: "plain" }, designCues.map((c) => h("li", { class: "quote" }, h("blockquote", {}, h("p", {}, `“${c.sentence ? sentText(c.sentence) : c.quote}”`)),
        h("p", { class: "quote__meta" }, `Cue “${c.quote}” → ${designName(c.label)} (rule ${c.rule})`)))) : note("No design cue passage was found in the displayed text, so no passage can be shown."),
      note("A rule-based label from wording in the abstract. It is not a quality rating and can be wrong; see NLP Methodology & Validation for accuracy.")),
    panel({ title: "Why this label? Cues found", method: `${m} (computed at build time)`, caption: "Every highlight and label above comes from a row here. Text in quotation marks is the author's wording from the displayed text." },
      cueRows.length ? h("p", { class: "caption", id: "cue-caption" }, "Highlighted cues are lexical matches (NLTK); the hedged/negated flags apply only where the cue scopes over the claim (rule-based classifier).") : null,
      cueRows.length ? table({ caption: `Cues for ${row.record_id} (${cueRows.length})`,
        columns: [{ key: "kind", label: "Kind", render: (c) => CUE_NAME[c.kind] ?? c.kind }, { key: "label", label: "Label", render: (c) => humanize(c.label) },
          { key: "quote", label: "Matched text", render: (c) => `“${c.quote}”` }, { key: "sent", label: "Sentence", numeric: true, render: (c) => String(c.sent + 1) }, { key: "rule", label: "Rule", render: (c) => h("code", {}, c.rule) }],
        rows: cueRows }) : note("No cues were recorded for the displayed text.")),
    panel({ title: "Sentence roles", method: "spaCy sentence boundaries + rule-based classifier roles + NLTK VADER tone (exploratory)", exploratory: true, caption: `${captions.tone} Sentences shown: ${d.sentences.length} of ${d.n_sentences_total}.` },
      table({ caption: "Sentences with role, reported direction and flags",
        columns: [{ key: "sent", label: "#", numeric: true, render: (s) => String(s.sent + 1) }, { key: "t", label: "Sentence", render: (s) => sentText(s) },
          { key: "role", label: "Role", render: (s) => roleName(s.role) }, { key: "direction", label: "Direction reported", render: (s) => (s.direction ? dirName(s.direction) : "not applicable") },
          { key: "flags", label: "Wording flags", render: (s) => [s.hedged ? "hedged" : null, s.boosted ? "boosted" : null, s.negated ? "negated" : null].filter(Boolean).join(", ") || "none" },
          { key: "tone", label: "Tone (VADER, exploratory)", numeric: true, render: (s) => (s.tone == null ? "n/a" : num(s.tone)) }],
        rows: d.sentences })),
    panel({ title: "Entities", method: "spaCy (EntityRuler + NER, computed at build time)" },
      d.entities.length ? table({ caption: `Entities in the displayed text (${d.entities.length})`,
        columns: [{ key: "t", label: "Text", render: (e) => `“${text.slice(e.start, e.end)}”` }, { key: "label", label: "Type", render: (e) => entLabelName(e.label) },
          { key: "id", label: "Canonical entity", render: (e) => (e.id ? entName(e.id) : "none") }, { key: "source", label: "Found by", render: (e) => (e.source === "ruler" ? "EntityRuler patterns" : "statistical NER") }],
        rows: d.entities }) : note("No entities were found in the displayed text."),
      d.concepts.length ? h("p", {}, h("strong", {}, "Noun-chunk concepts (spaCy): "), d.concepts.join(", ")) : null),
    d.claims.length ? panel({ title: "Extracted claim phrasing", method: "spaCy DependencyMatcher (computed at build time)", caption: captions.claims },
      table({ caption: "Claims", columns: [{ key: "subj", label: "Subject" }, { key: "verb", label: "Verb" }, { key: "obj", label: "Object" },
        { key: "f", label: "Flags", render: (c) => [c.negated ? "negated" : null, c.hedged ? "hedged" : null, c.attributed ? "attributed" : null].filter(Boolean).join(", ") || "none" }], rows: d.claims })) : null,
    panel({ title: "Lexical profile", method: "NLTK (computed at build time)" },
      h("p", {}, `Tokens ${fmt(d.nltk.n_tokens)}, distinct words ${fmt(d.nltk.n_types)}, type-token ratio ${num(d.nltk.ttr)}. Mean VADER sentence tone ${d.nltk.tone.mean == null ? "n/a" : num(d.nltk.tone.mean)} over ${d.nltk.tone.n_sents} sentences${d.nltk.tone.share_pos == null ? "" : ` (${pct(d.nltk.tone.share_pos)} of sentences positive in tone, ${pct(d.nltk.tone.share_neg)} negative in tone)`} (exploratory; not a measure of whether anything works).`)),
    panel({ title: "Similar records", method: "scikit-learn (TF-IDF cosine, computed at build time)", caption: "Records with similar vocabulary. Not a recommendation and not a ranking of quality." },
      d.similar.length ? h("ul", { class: "plain" }, d.similar.map((s) => { const r = index.byId.get(s.record_id); return h("li", {}, link(recordHref(s.record_id), r?.title ?? s.record_id), ` (similarity ${num(s.score)})`); })) : note("No similar records were listed for this record.")),
    panel({ title: "Source and attribution" },
      h("p", {}, fillTemplate(attribution("source_line"), {
        source_names: [...new Set(d.source_records.map((s) => sourceName(s.source)))].join(" and "), source_ids: d.source_records.map((s) => s.source_id).join("; "),
        retrieved_at_date: d.source_records.map((s) => s.retrieved_at.slice(0, 10)).filter((x, i, a) => a.indexOf(x) === i).join(", ") })),
      h("p", {}, external(reportProblemUrl(row.record_id), "Report a problem with this record")),
      d.source_records.some((s) => s.source === "eric") ? h("p", { class: "caption" }, attribution("eric_acknowledgement")) : null,
      d.source_records.some((s) => s.source === "openalex") ? h("p", { class: "caption" }, attribution("openalex_acknowledgement")) : null));
}

/** Heading of the abstract block, taken from the exported attribution templates (text before the quoted abstract). */
function blockLabel(isExcerpt) {
  const tpl = ATTRIBUTION[isExcerpt ? "abstract_block_restricted" : "abstract_block_open"];
  return (tpl ? tpl.split(/["\u201c{]/)[0].trim() : "") || (isExcerpt ? "Excerpt from the abstract:" : "Abstract:");
}

function kv(k, v) { return h("div", { class: "kv" }, h("dt", {}, k), h("dd", {}, v)); }

/** Keep the earliest, then longest, span; drop any that overlap an already kept span. */
function nonOverlapping(spans) {
  const sorted = [...spans].filter((s) => s.end > s.start).sort((a, b) => a.start - b.start || b.end - a.end);
  const kept = []; let end = -1;
  for (const s of sorted) if (s.start >= end) { kept.push(s); end = s.end; }
  return kept;
}

function highlight(text, spans) {
  const out = []; let pos = 0;
  for (const s of spans) {
    if (s.start > text.length) break;
    if (s.start > pos) out.push(text.slice(pos, s.start));
    out.push(h("mark", { class: s.cls, title: s.title }, text.slice(s.start, Math.min(s.end, text.length)), h("sup", { class: "hl__tag" }, s.tag)));
    pos = Math.min(s.end, text.length);
  }
  if (pos < text.length) out.push(text.slice(pos));
  return out;
}
