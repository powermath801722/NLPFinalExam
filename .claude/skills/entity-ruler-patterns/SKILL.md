---
name: entity-ruler-patterns
description: Design, load, test and export EDUINTEL's spaCy EntityRuler patterns for the seven custom labels AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK and DATASET - case-insensitive phrase and token patterns with canonical id values, ruler placed before ner, and export to site/data/entity_patterns.json for the in-browser JS matcher. Use when adding or changing patterns in nlp/patterns/, debugging a missed or mislabelled entity (ChatGPT, GPT-4, K-12, meta-analysis), normalising entity ids, or building the browser pattern matcher.
---

# EntityRuler Pattern Engineering

## Purpose
Give `en_core_web_sm` the domain vocabulary it lacks, with one canonical `id` per concept so counts, timelines and co-occurrence use stable keys, and export the same patterns for a labelled JS matcher in the browser.

## When to use / when not to
- Use: editing `nlp/patterns/entity_patterns.jsonl`, the concepts side table, the exporter, and the JS matcher contract.
- Not for: statistical NER retraining (Future), relation extraction (`dependency-relation-extraction`), scoring (`nlp-evaluation-metrics`).

## Procedure
1. **One line per surface form** in JSONL: `{"label", "pattern", "id"}`. Use a **string** pattern (PhraseMatcher, matched on `LOWER`) for names and fixed terms; use a **token** pattern only where hyphen splits, `IN` lists, LEMMA or POS matter.
2. **ids** are lowercase `snake_case` concept keys; several surface forms share one id (`gpt-4`, `gpt4` -> `gpt_4`). Display names, aliases and notes go in `nlp/patterns/concepts.json`, not the JSONL.
3. **Load before `ner`**: `nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER", "validate": True})`, then `ruler.from_disk(path)` inside `nlp.select_pipes(enable="entity_ruler")` so pattern strings are only tokenised (otherwise every pattern runs through the full pipeline and spaCy emits warning W012).
4. **Gate ambiguous single words** (`claude`, `gemini`, `copilot`, `survey`, `teachers`): POS/context rules or accept only when the abstract also matches an AI-context term; keep them low-confidence.
5. **Develop on the dev split only**; never look at the held-out benchmark while writing patterns.
6. **Export** to `site/data/entity_patterns.json` with `export_for_js()`; the browser matcher tokenises phrase text with its own tokenizer and skips LEMMA/POS patterns (listed in `meta.skipped`).
7. **Test**: `validate=True` load, label set equals the 7 custom labels, each id resolves, and a regression sentence list.

## EDUINTEL conventions
- Source: `nlp/patterns/entity_patterns.jsonl` (+ `concepts.json`); export: `site/data/entity_patterns.json`; UI label: "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
- Exported shape (the `data` payload of `site/data/entity_patterns.json`; ADR-0001 envelope added by `pipeline/export`): `{"meta": {"patterns_version", "spacy", "case": "lower", "note", "skipped": [...]}, "phrases": [{"label", "id", "text"}], "token_patterns": [{"label", "id", "pattern"}]}`; browser hits carry `"source": "js-pattern-matcher"`.
- Supporting files: [patterns-example.jsonl](patterns-example.jsonl), 32 valid example patterns covering all 7 labels (illustrative, not the production list); [js-matcher-reference.mjs](js-matcher-reference.mjs), a dependency-free reference matcher for the exported JSON (`node js-matcher-reference.mjs entity_patterns.json "text"`), for the Pyodide engineer to port into `site/js/`.

## Tested code (spaCy 3.8.18, en_core_web_sm 3.8.0; run from the repo root)
```python
import json, spacy
P = ".claude/skills/entity-ruler-patterns/patterns-example.jsonl"
CUSTOM = {"AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME",
          "POPULATION", "POLICY_FRAMEWORK", "DATASET"}

nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe("entity_ruler", before="ner",
                     config={"phrase_matcher_attr": "LOWER", "validate": True})
with nlp.select_pipes(enable="entity_ruler"):    # tokenizer-only pattern docs, no W012
    ruler.from_disk(P)
assert nlp.pipe_names.index("entity_ruler") < nlp.pipe_names.index("ner")
assert set(ruler.labels) == CUSTOM

doc = nlp("In this randomized controlled trial, 214 undergraduates used ChatGPT and GPT-4 as writing tutors.")
print([(e.text, e.label_, e.ent_id_ or None) for e in doc.ents])
# randomized controlled trial/RESEARCH_METHOD/rct, 214/CARDINAL, undergraduates/POPULATION/undergraduate_students,
# ChatGPT/AI_SYSTEM/chatgpt, GPT-4/AI_SYSTEM/gpt_4   (without the ruler: only 214/CARDINAL and GPT-4/PERSON)

BROWSER_ATTRS = {"LOWER", "ORTH", "TEXT"}
def export_for_js(jsonl_path, version):
    phrases, tokens, skipped = [], [], []
    for line in open(jsonl_path, encoding="utf-8"):
        p = json.loads(line)
        if isinstance(p["pattern"], str):
            phrases.append({"label": p["label"], "id": p["id"], "text": p["pattern"].lower()})
        elif all(set(tok) <= BROWSER_ATTRS for tok in p["pattern"]):
            tokens.append({"label": p["label"], "id": p["id"], "pattern": p["pattern"]})
        else:
            skipped.append({"label": p["label"], "id": p["id"], "reason": "needs spaCy LEMMA/POS"})
    return {"meta": {"patterns_version": version, "spacy": spacy.__version__, "case": "lower",
                     "note": "spaCy patterns applied in-browser by a JS matcher — not the spaCy model",
                     "skipped": skipped},
            "phrases": phrases, "token_patterns": tokens}

exported = export_for_js(P, "example-0.1.0")
print(len(exported["phrases"]), len(exported["token_patterns"]), exported["meta"]["skipped"])  # 27 4 [undergraduate_students]
```
`js-matcher-reference.mjs` (regex tokenizer, `LOWER`/`ORTH`/`IN` checks, longest-then-earliest overlap resolution, same policy as the ruler) was run under Node 22 against this export and found `meta-analysis`, `quasi-experimental`, `GPT-4`, `AI chatbots`, `K-12`, `learning outcomes` and `self-efficacy` in a test sentence. Its first version pre-tokenised phrases with spaCy and missed `GPT-4` and `K-12`, because spaCy keeps them as one token while the JS regex splits hyphens: always tokenise pattern and input with the same tokenizer.

## Quality checklist
- [ ] `validate=True` load passes; label set is exactly the 7 custom labels.
- [ ] Every pattern has an `id`; every id has a `concepts.json` entry.
- [ ] Regression sentences cover each label, hyphenated forms, plurals, and the known sm errors.
- [ ] Ambiguous names are gated and documented.
- [ ] Export regenerated in the build; `meta.skipped` reviewed; browser results labelled as the JS matcher.
- [ ] Pattern changes are evaluated on the held-out benchmark with before/after numbers.

## Common pitfalls
- **Placement**: with the ruler **after** `ner` (no `overwrite_ents`), GPT-4 stayed PERSON, Gemini PERSON, Duolingo LOC, K-12 PRODUCT. Before `ner`, all were fixed and the NER also dropped the `'s` from "Khan Academy's".
- **en_core_web_sm misses ChatGPT** with no ruler at all.
- Phrase patterns are tokenised by the pipeline tokenizer: "meta-analysis" needs `[{"LOWER": "meta"}, {"ORTH": "-"}, {"LOWER": "analysis"}]` as a token pattern.
- LEMMA/POS token patterns silently stop matching if `tagger`/`lemmatizer` are disabled, and cannot run in the browser.
- Overlaps: the ruler keeps the longer match, then the earlier one; mirror that in JS.
- Multi-token outcome patterns can break when the parser mis-tags inside them ("K-12 learning outcomes" once matched only "outcomes" with a different pattern set).
- New AI product names appear constantly; schedule pattern maintenance and re-evaluation.

## Who holds this skill
- Expert: Syntax (`spacy-expert`).
- Working: Graph (`knowledge-graph-expert`), Pyodide (`pyodide-engineer`), Validation (`nlp-evaluator`).

## References
- `docs/spacy-research.md` §2.2–2.5, §4.2, §4.3; `docs/netlify-architecture.md` §2.7 (browser options); `docs/technical-recommendations.md` §3.
- `knowledge/spacy-expert/`, `knowledge/pyodide-engineer/` (when present).
- https://spacy.io/api/entityruler · https://spacy.io/usage/rule-based-matching · https://spacy.io/api/phrasematcher (verified 2026-12-03 per `docs/spacy-research.md`).
