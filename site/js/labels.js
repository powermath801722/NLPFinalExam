// Section table, fixed wording, and taxonomy lookups.
import { humanize } from "./dom.js";

/** The 18 sections. `module` is lazily imported. `view` matches taxonomy.json categories[].view (app_sections key). */
export const SECTIONS = [
  { n: 1, path: "/", slug: "dashboard", title: "Executive Research Dashboard", module: "dashboard", group: "Overview" },
  { n: 2, path: "/explorer", slug: "explorer", title: "Research Explorer", module: "explorer", group: "Overview" },
  { n: 3, path: "/evidence", slug: "evidence", title: "Evidence Landscape", module: "evidence", group: "Overview" },
  { n: 4, path: "/outcomes", slug: "outcomes", title: "Learning Outcomes Observatory", module: "category", group: "Topic sections", view: "learning_outcomes_observatory",
    primary: ["learning_achievement", "knowledge_retention", "student_engagement", "motivation", "creativity"] },
  { n: 5, path: "/tutoring", slug: "tutoring", title: "AI Tutoring & Personalized Learning", module: "category", group: "Topic sections", view: "ai_tutoring_personalized_learning",
    primary: ["ai_tutoring", "personalized_learning"] },
  { n: 6, path: "/critical-thinking", slug: "critical-thinking", title: "Critical Thinking & Cognitive Outcomes", module: "category", group: "Topic sections", view: "critical_thinking_cognitive_outcomes",
    primary: ["critical_thinking", "creativity", "long_term_consequences"] },
  { n: 7, path: "/teachers", slug: "teachers", title: "Teachers & Institutional Impact", module: "category", group: "Topic sections", view: "teachers_institutional_impact",
    primary: ["teacher_productivity", "teacher_workload", "institutional_governance"] },
  { n: 8, path: "/equity", slug: "equity", title: "Educational Equity & Accessibility", module: "category", group: "Topic sections", view: "educational_equity_accessibility",
    primary: ["educational_equity", "accessibility"] },
  { n: 9, path: "/ethics", slug: "ethics", title: "Ethics, Privacy & Algorithmic Bias", module: "category", group: "Topic sections", view: "ethics_privacy_algorithmic_bias",
    primary: ["privacy", "algorithmic_bias"] },
  { n: 10, path: "/integrity", slug: "integrity", title: "Academic Integrity", module: "category", group: "Topic sections", view: "academic_integrity",
    primary: ["academic_integrity"] },
  { n: 11, path: "/methods", slug: "methods", title: "Research Methodology Explorer", module: "methods", group: "Methods and data" },
  { n: 12, path: "/trends", slug: "trends", title: "Temporal Research Trends", module: "trends", group: "Methods and data" },
  { n: 13, path: "/researchers", slug: "researchers", title: "Researcher & Institution Explorer", module: "researchers", group: "Methods and data" },
  { n: 14, path: "/graph", slug: "graph", title: "Entity & Relationship Knowledge Graph", module: "graph", group: "Methods and data" },
  { n: 15, path: "/gaps", slug: "gaps", title: "Research Gap Observatory", module: "gaps", group: "Methods and data" },
  { n: 16, path: "/analyze", slug: "analyze", title: "Analyze Your Own Research", module: "analyze", group: "Tools and reference" },
  { n: 17, path: "/methodology", slug: "methodology", title: "NLP Methodology & Validation", module: "methodology", group: "Tools and reference" },
  { n: 18, path: "/resources", slug: "resources", title: "Research Sources & Resources", module: "resources", group: "Tools and reference" },
];

export const NOT_A_REVIEW = "EDUINTEL is a descriptive research map of the literature on AI in education. It is not a systematic review, meta-analysis or PRISMA-compliant review, and it does not say whether any intervention works.";
export const ENTITY_MATCHER_LABEL = "spaCy patterns applied in-browser by a JS matcher — not the spaCy model";
export const AI_LABEL_DISCLOSURE = "AI-assisted reference labels, not human gold";
export const EVIDENCE_CAPTION = "Descriptive counts from abstracts. Not a quality or certainty rating.";
export const GAP_LABEL = "Potential gaps in this corpus, requiring human verification";
export const COOCCURRENCE_CAPTION = "co-occurrence in abstracts, not causation";
export const ISSUES_URL = "https://github.com/powermath801722/NLPFinalExam/issues";
// Verbatim from data/metadata/licences.json attribution.* (docs/data-licensing.md section 2.5). Not yet exported to site/data.
export const ATTRIBUTION = {
  footer_short: "Data from OpenAlex (openalex.org), CC0, and ERIC (eric.ed.gov). Abstracts belong to their authors or publishers; see each record's source link. Labels are EDUINTEL's own.",
  openalex: "Data from OpenAlex (openalex.org), CC0. Abstracts are reconstructed from OpenAlex's inverted index and remain the property of their authors or publishers.",
  eric: "Includes records from ERIC (Education Resources Information Center), Institute of Education Sciences, U.S. Department of Education, https://eric.ed.gov/. Abstracts are the property of their authors or publishers.",
  software: "Built with NLTK 3.9.4 and spaCy 3.8.x (pins from CLAUDE.md §2), VADER (Hutto & Gilbert 2014) and scikit-learn. Versions shown in site/data/build_info.json.",
  source_line: "Metadata CC0 (OpenAlex) / freely available (ERIC). Labels are EDUINTEL's own (NLTK, spaCy, rule-based), not the authors'.",
};
export const reportProblemUrl = (recordId) =>
  `${ISSUES_URL}/new?labels=correction&title=${encodeURIComponent(`Record ${recordId}`)}`;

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
export const dirName = (id) => T.dir.get(id) ?? humanize(id);
export const groupName = (id) => T.group.get(id) ?? humanize(id);
export const entName = (id) => T.ent.get(id)?.display ?? humanize(id);
export const entLabelOf = (id) => T.ent.get(id)?.label ?? null;
export const entLabelName = (label) => T.entLabel.get(label) ?? humanize(label);
export const N_BAND = { lt30: "fewer than 30", "30_99": "30 to 99", "100_499": "100 to 499", ge500: "500 or more", not_stated: "not stated" };

/** Categories of a topic section: taxonomy `view` match first, else the specified primary list. */
export function sectionCategories(section) {
  const cats = T.raw?.categories ?? [];
  const byView = cats.filter((c) => c.view === section.view || c.view === section.slug).map((c) => c.id);
  if (byView.length) return byView;
  const have = new Set(cats.map((c) => c.id));
  return section.primary.filter((id) => have.has(id));
}
export function sectionOf(path) { return SECTIONS.find((s) => s.path === path); }
