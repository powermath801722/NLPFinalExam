// Tests for site/js/pattern-matcher.js (run with Node >= 18, no dependencies).
//   node tests/js/test_pattern_matcher.mjs                      # inline mini pattern set
//   node tests/js/test_pattern_matcher.mjs <export.json>        # also run against a real export
// The Python test tests/unit/test_spacy_layer.py writes a fresh export and calls this script.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { matchEntities, tokenize, SOURCE } from "../../site/js/pattern-matcher.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log(`ok - ${name}`);
}
const pick = (hits) => hits.map((h) => [h.text, h.label, h.id]);

const MINI = {
  patterns_version: "test", spacy: "3.8.18", case: "lower", note: "test", skipped: [],
  gates: { claude: "ai", canvas: "lms" },
  gate_contexts: { ai: "\\b(?:ai|chatbots?|large language models?)\\b", lms: "\\b(?:lms|online|course)\\b" },
  phrases: [
    { label: "AI_SYSTEM", id: "chatgpt", text: "chatgpt" },
    { label: "AI_SYSTEM", id: "gpt_4", text: "gpt-4" },
    { label: "AI_SYSTEM", id: "claude", text: "claude" },
    { label: "AI_SYSTEM", id: "artificial_intelligence", text: "ai" },
    { label: "AI_SYSTEM", id: "generative_ai", text: "generative ai tools" },
    { label: "POPULATION", id: "k12", text: "k-12" },
    { label: "LEARNING_OUTCOME", id: "learning_outcomes", text: "learning outcomes" },
    { label: "LEARNING_OUTCOME", id: "self_efficacy", text: "self-efficacy" },
    { label: "POLICY_FRAMEWORK", id: "unesco_genai_guidance", text: "unesco's guidance" },
    { label: "EDU_TECH", id: "canvas_lms", text: "canvas" },
  ],
  token_patterns: [
    { label: "RESEARCH_METHOD", id: "meta_analysis", pattern: [{ LOWER: "meta" }, { ORTH: "-" }, { LOWER: "analysis" }] },
    { label: "AI_SYSTEM", id: "intelligent_tutoring_system", pattern: [{ ORTH: "ITS" }] },
  ],
  kinds: { chatgpt: { kind: "generative_ai_model", display: "ChatGPT" } },
};

test("tokenizer splits hyphens and possessives like the pattern side", () => {
  assert.deepEqual(tokenize("GPT-4's K–12").map((t) => t.lower), ["gpt", "-", "4", "'s", "k", "-", "12"]);
});

test("case-insensitive phrases with canonical ids and source label", () => {
  const hits = matchEntities("CHATGPT and GPT-4 helped K-12 learners improve learning outcomes.", MINI);
  assert.deepEqual(pick(hits), [
    ["CHATGPT", "AI_SYSTEM", "chatgpt"],
    ["GPT-4", "AI_SYSTEM", "gpt_4"],
    ["K-12", "POPULATION", "k12"],
    ["learning outcomes", "LEARNING_OUTCOME", "learning_outcomes"],
  ]);
  assert.ok(hits.every((h) => h.source === SOURCE && SOURCE === "js-pattern-matcher"));
  assert.equal(hits[0].kind, "generative_ai_model");
  assert.equal(hits[0].start, 0);
  assert.equal(hits[0].end, 7);
});

test("word boundaries: no match inside longer words", () => {
  assert.deepEqual(matchEntities("The aim was chatgptx and gpt-40 and said", MINI), []);
});

test("longest match wins over a shorter overlapping pattern", () => {
  assert.deepEqual(pick(matchEntities("Generative AI tools spread.", MINI)),
    [["Generative AI tools", "AI_SYSTEM", "generative_ai"]]);
});

test("token patterns: hyphen split and case-sensitive ORTH", () => {
  assert.deepEqual(pick(matchEntities("A meta-analysis of ITS; its effect.", MINI)), [
    ["meta-analysis", "RESEARCH_METHOD", "meta_analysis"],
    ["ITS", "AI_SYSTEM", "intelligent_tutoring_system"],
  ]);
});

test("possessive and curly apostrophe / en dash normalisation", () => {
  assert.deepEqual(pick(matchEntities("ChatGPT's use under UNESCO’s Guidance in K–12 and self‐efficacy", MINI)), [
    ["ChatGPT", "AI_SYSTEM", "chatgpt"],
    ["UNESCO’s Guidance", "POLICY_FRAMEWORK", "unesco_genai_guidance"],
    ["K–12", "POPULATION", "k12"],
    ["self‐efficacy", "LEARNING_OUTCOME", "self_efficacy"],
  ]);
});

test("ambiguity gates need context", () => {
  assert.deepEqual(matchEntities("Claude Monet painted on canvas.", MINI), []);
  assert.deepEqual(pick(matchEntities("Claude is a large language model; the course used Canvas.", MINI)), [
    ["Claude", "AI_SYSTEM", "claude"],
    ["Canvas", "EDU_TECH", "canvas_lms"],
  ]);
});

test("without gate fields (schema 1.0.0 export) ambiguous names are not gated", () => {
  const { gates, gate_contexts, ...ungated } = MINI;
  assert.deepEqual(pick(matchEntities("Claude Monet", ungated)), [["Claude", "AI_SYSTEM", "claude"]]);
});

test("empty and non-string input", () => {
  assert.deepEqual(matchEntities("", MINI), []);
  assert.deepEqual(matchEntities(undefined, MINI), []);
});

test("accepts the full envelope as well as the data payload", () => {
  assert.equal(matchEntities("ChatGPT", { schema: "eduintel/entity-patterns", data: MINI }).length, 1);
});

const exportPath = process.argv[2];
if (exportPath) {
  const P = JSON.parse(readFileSync(exportPath, "utf8"));
  test("real export: required surface forms", () => {
    const text = "In a quasi-experimental study, 120 K-12 students and EFL learners used ChatGPT, GPT-4o, " +
      "GPT-3.5, Claude, Gemini, Bard, Copilot, LLaMA and BERT, an intelligent tutoring system, Khanmigo, " +
      "Duolingo, a MOOC on Moodle, learning analytics, automated essay scoring and Turnitin. " +
      "A meta-analysis and a systematic review of RCTs, surveys, interviews and thematic analysis drew on " +
      "PISA, NAEP and TIMSS data under the EU AI Act, GDPR, FERPA and an academic integrity policy; " +
      "outcomes were critical thinking, creativity, engagement, motivation, self-efficacy and writing performance " +
      "of pre-service teachers, undergraduates, medical students and students with disabilities in higher education. " +
      "Large language models and generative AI chatbots are discussed.";
    const ids = new Set(matchEntities(text, P).map((h) => h.id));
    for (const id of ["quasi_experimental", "k12", "efl_learners", "chatgpt", "gpt_4o", "gpt_3_5", "claude",
      "gemini", "bard", "copilot", "llama", "bert", "intelligent_tutoring_system", "khanmigo", "duolingo", "mooc",
      "moodle", "learning_analytics", "automated_essay_scoring", "turnitin", "meta_analysis", "systematic_review",
      "randomized_controlled_trial", "survey", "interview", "thematic_analysis", "pisa", "naep", "timss",
      "eu_ai_act", "gdpr", "ferpa", "academic_integrity_policy", "critical_thinking", "creativity", "engagement",
      "motivation", "self_efficacy", "writing_performance", "preservice_teachers", "undergraduate_students",
      "medical_students", "students_with_disabilities", "higher_education", "large_language_model",
      "generative_ai"]) {
      assert.ok(ids.has(id), `missing ${id}`);
    }
  });
  test("real export: GPT-4 is gpt_4 and every hit is labelled", () => {
    const hits = matchEntities("GPT-4 tutored primary school pupils.", P);
    assert.deepEqual(pick(hits), [["GPT-4", "AI_SYSTEM", "gpt_4"], ["primary school pupils", "POPULATION", "primary_school"]]);
    assert.ok(hits.every((h) => h.source === "js-pattern-matcher"));
  });
}

console.log(`# ${passed} passed`);
