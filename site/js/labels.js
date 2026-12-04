// Section table, fixed wording, and taxonomy lookups.
import { humanize } from "./dom.js";

/** The 18 sections. `module` is lazily imported. `view` matches taxonomy.json categories[].view (app_sections key). */
export const SECTIONS = [
  { n: 1, path: "/", slug: "dashboard", title: "Executive Research Dashboard", module: "dashboard", group: "Overview" },
  { n: 2, path: "/explorer", slug: "explorer", title: "Research Explorer", module: "explorer", group: "Overview" },
  { n: 3, path: "/evidence", slug: "evidence", title: "Evidence Landscape", module: "evidence", group: "Overview" },
  { n: 4, path: "/outcomes", slug: "outcomes", title: "Learning Outcomes Observatory", module: "category", group: "Topic sections", view: "learning_outcomes_observatory" },
  { n: 5, path: "/tutoring", slug: "tutoring", title: "AI Tutoring & Personalized Learning", module: "category", group: "Topic sections", view: "ai_tutoring_personalized_learning" },
  { n: 6, path: "/critical-thinking", slug: "critical-thinking", title: "Critical Thinking & Cognitive Outcomes", module: "category", group: "Topic sections", view: "critical_thinking_cognitive_outcomes" },
  { n: 7, path: "/teachers", slug: "teachers", title: "Teachers & Institutional Impact", module: "category", group: "Topic sections", view: "teachers_institutional_impact" },
  { n: 8, path: "/equity", slug: "equity", title: "Educational Equity & Accessibility", module: "category", group: "Topic sections", view: "educational_equity_accessibility" },
  { n: 9, path: "/ethics", slug: "ethics", title: "Ethics, Privacy & Algorithmic Bias", module: "category", group: "Topic sections", view: "ethics_privacy_algorithmic_bias" },
  { n: 10, path: "/integrity", slug: "integrity", title: "Academic Integrity", module: "category", group: "Topic sections", view: "academic_integrity" },
  { n: 11, path: "/methods", slug: "methods", title: "Research Methodology Explorer", module: "methods", group: "Methods and data" },
  { n: 12, path: "/trends", slug: "trends", title: "Temporal Research Trends", module: "trends", group: "Methods and data" },
  { n: 13, path: "/researchers", slug: "researchers", title: "Researcher & Institution Explorer", module: "researchers", group: "Methods and data" },
  { n: 14, path: "/graph", slug: "graph", title: "Entity & Relationship Knowledge Graph", module: "graph", group: "Methods and data" },
  { n: 15, path: "/gaps", slug: "gaps", title: "Research Gap Observatory", module: "gaps", group: "Methods and data" },
  { n: 16, path: "/analyze", slug: "analyze", title: "Analyze Your Own Research", module: "analyze", group: "Tools and reference" },
  { n: 17, path: "/methodology", slug: "methodology", title: "NLP Methodology & Validation", module: "methodology", group: "Tools and reference" },
  { n: 18, path: "/resources", slug: "resources", title: "Research Sources & Resources", module: "resources", group: "Tools and reference" },
];

export const NOT_A_REVIEW = "EDUINTEL is a descriptive research map of the literature on AI in education. It is not a systematic review, meta-analysis or PRISMA-compliant review, and it does not say whether any intervention works. The corpus is a seeded sample of indexed literature, not a census.";
export const ENTITY_MATCHER_LABEL = "spaCy patterns applied in-browser by a JS matcher — not the spaCy model";
export const AI_LABEL_DISCLOSURE = "AI-assisted reference labels, not human gold";
export const EVIDENCE_CAPTION = "Descriptive counts from abstracts. Not a quality or certainty rating.";
export const GAP_LABEL = "Potential gaps in this corpus, requiring human verification";
export const COOCCURRENCE_CAPTION = "co-occurrence in abstracts, not causation";
export const ISSUES_URL = "https://github.com/powermath801722/NLPFinalExam/issues";
/**
 * Attribution strings come from site/data/resources.json, group "licences_and_attribution" (items titled
 * "Attribution text: <key>", exported from data/metadata/licences.json), never typed here. Keys in use:
 * footer_short, openalex_acknowledgement, eric_acknowledgement, software_acknowledgement, source_line,
 * report_problem_link_template. `attribution(key)` returns a visible fallback if the file did not load.
 */
export const ATTRIBUTION = {};
export function setAttribution(resources) {
  const group = (resources?.groups ?? []).find((g) => g.id === "licences_and_attribution");
  for (const item of group?.items ?? []) {
    const m = /^Attribution text: (\w+)$/.exec(item.title);
    if (m) ATTRIBUTION[m[1]] = item.description;
  }
  return Object.keys(ATTRIBUTION).length;
}
export const attribution = (key) => ATTRIBUTION[key] ?? "(attribution text not available in this build; see the Resources page)";
/** Fill {placeholders} of an attribution template. Unknown placeholders are left visible. */
export const fillTemplate = (tpl, vars) => tpl.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
export const reportProblemUrl = (recordId) =>
  ATTRIBUTION.report_problem_link_template
    ? fillTemplate(ATTRIBUTION.report_problem_link_template, { record_id: encodeURIComponent(recordId) })
    : `${ISSUES_URL}/new?labels=correction&title=${encodeURIComponent(`Record ${recordId}`)}`;

/** Taxonomy lookups, set once at boot (taxonomy.json). All fall back to a humanised id. */
let T = { cat: new Map(), design: new Map(), pop: new Map(), role: new Map(), dir: new Map(), ent: new Map(), entLabel: new Map(), group: new Map(), raw: null };
export function setTaxonomy(data) {
  const m = (arr, f) => new Map((arr ?? []).map((x) => [x.id, f(x)]));
  T = {
    raw: data,
    cat: m(data.categories, (c) => c.name), design: m(data.design_labels, (d) => d.display), pop: m(data.populations, (p) => p.display),
    role: m(data.sentence_roles, (r) => r.display), dir: m(data.directions, (d) => d.display),
    ent: m(data.entities, (e) => e), entLabel: m(data.entity_labels, (e) => e.display), group: m(data.design_groups, (g) => g.display),
  };
}
export const taxonomy = () => T.raw;
export const catName = (id) => T.cat.get(id) ?? humanize(id);
export const designName = (id) => T.design.get(id) ?? humanize(id);
export const popName = (id) => T.pop.get(id) ?? humanize(id);
export const roleName = (id) => T.role.get(id) ?? humanize(id);
const DIR_FALLBACK = { unclear: "Result sentence(s) found; direction unclear" };   // used until taxonomy.json exports a display for it
const NO_UNCLEAR_YET = "No direction detected (no result sentence found, or direction unclear)";
/** Without an `unclear` direction in taxonomy.json, "not_stated" also covers sentences whose direction was unclear, so it must not say "no result sentence". */
export const dirName = (id) => (id === "not_stated" && T.raw && !T.dir.has("unclear") ? NO_UNCLEAR_YET : T.dir.get(id) ?? DIR_FALLBACK[id] ?? humanize(id));
export const groupName = (id) => T.group.get(id) ?? humanize(id);
export const entName = (id) => T.ent.get(id)?.display ?? humanize(id);
export const entLabelOf = (id) => T.ent.get(id)?.label ?? null;
export const entLabelName = (label) => T.entLabel.get(label) ?? humanize(label);
export const N_BAND = { lt30: "fewer than 30", "30_99": "30 to 99", "100_499": "100 to 499", ge500: "500 or more", not_stated: "not stated", not_reported: "not reported in the abstract", not_applicable: "not applicable (no participant sample)" };

/** Categories of a topic section: exactly those whose taxonomy.json categories[].view equals the section's view key. */
export function sectionCategories(section) {
  return (T.raw?.categories ?? []).filter((c) => c.view === section.view).map((c) => c.id);
}
export function sectionOf(path) { return SECTIONS.find((s) => s.path === path); }
