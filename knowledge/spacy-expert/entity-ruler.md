# EntityRuler: EDUINTEL's domain gazetteer

**Owner:** Syntax (`spacy-expert`) · **Skill:** `entity-ruler-patterns` · **Verified:** 2026-12-03 (spacy.io/api/entityruler + runs in `.venv`)

## Placement: before `ner`

The rule-based matching guide describes both placements:

* **Before `"ner"`**: "the entity recognizer will respect the existing entity spans and adjust its predictions around it."
* **After `"ner"`**: the ruler "will only add spans to the doc.ents if they don't overlap with existing entities predicted by the model". To replace overlapping model entities you set `overwrite_ents=True`.

EDUINTEL uses **before `ner`**. In our test, an after-ner ruler without overwrite left GPT-4 as PERSON, Gemini as PERSON and Duolingo as LOC. Before-ner fixed all of them. As a side effect it also changed NER's neighbouring prediction: "Khan Academy" lost the trailing `'s` (`docs/spacy-research.md` §2.4).

```python
nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe("entity_ruler", before="ner",
                     config={"phrase_matcher_attr": "LOWER", "validate": True})
nlp.pipe_names
# ['tok2vec','tagger','parser','attribute_ruler','lemmatizer','entity_ruler','ner']
```

## Config options (from the API page)

| Option | Meaning | Default |
|---|---|---|
| `phrase_matcher_attr` | Attribute the internal PhraseMatcher matches on, for example `"LOWER"` | `None` (ORTH, i.e. case-sensitive) |
| `validate` | Validate patterns (passed to Matcher/PhraseMatcher) | `False` |
| `overwrite_ents` | Replace overlapping existing entities | `False` |
| `ent_id_sep` | Internal separator for entity ids | `"||"` |

**Overlaps between ruler matches:** the ruler "prioritizes longer patterns over shorter, and if equal the match occurring first in the Doc is chosen."

## Phrase patterns vs token patterns

* **Phrase pattern** (a string). Matched by the PhraseMatcher, which is fast for large term lists. With `phrase_matcher_attr="LOWER"` it is case-insensitive. The string is tokenized by the pipeline tokenizer, so the pattern must tokenize the same way as the text.
* **Token pattern** (a list of dicts). Matched by the Matcher. Use it for hyphen splits, inflection (`LEMMA`), POS gating, `IN` sets and the `OP` quantifiers.

Hyphenation is the classic trap. "meta-analysis" is three tokens in sm, while "GPT-4" and "K-12" are one token each. A working token pattern is `[{"LOWER":"meta"},{"ORTH":"-"},{"LOWER":"analysis"}]`.

## Canonical ids

A pattern's `"id"` sets `span.ent_id_`. Many surface forms can share one id:

```jsonl
{"label":"AI_SYSTEM","pattern":"chatgpt","id":"chatgpt"}
{"label":"AI_SYSTEM","pattern":"gpt-4","id":"gpt_4"}
{"label":"AI_SYSTEM","pattern":"gpt4","id":"gpt_4"}
{"label":"RESEARCH_METHOD","pattern":[{"LOWER":"meta"},{"ORTH":"-"},{"LOWER":"analysis"}],"id":"meta_analysis"}
{"label":"POLICY_FRAMEWORK","pattern":"eu ai act","id":"eu_ai_act"}
```

Verified output for "A Meta-analysis found that CHATGPT and GPT-4 did not improve essays under the EU AI Act in 2024.":
`Meta-analysis/RESEARCH_METHOD/meta_analysis`, `CHATGPT/AI_SYSTEM/chatgpt`, `GPT-4/AI_SYSTEM/gpt_4`, `EU AI Act/POLICY_FRAMEWORK/eu_ai_act`, `2024/DATE/''`. The uppercase "CHATGPT" matched because of LOWER.

Introspection (verified): `ruler.labels`, `ruler.ent_ids`, `len(ruler)` and `ruler.patterns`. **There is no `ruler.ids` attribute.**

## Saving and loading (JSONL)

From the API page: `to_disk` saves the patterns as newline-delimited JSON. With a `.jsonl` path "only the patterns are saved". With a directory path, `patterns.jsonl` plus a `cfg` file are written. `from_disk` accepts either form.

```python
ruler.to_disk("nlp/patterns/entity_patterns.jsonl")   # one {"label","pattern","id"} per line
ruler.from_disk("nlp/patterns/entity_patterns.jsonl")
```

**Gotcha (observed):** `ruler.add_patterns(...)` on a ruler inside a full pipeline emitted warning **W012**. The pattern docs were tagged and parsed, which is unnecessary when matching on LOWER. Wrap the call in `with nlp.select_pipes(enable=[]):`, or load patterns with `from_disk`. Neither produced the warning in our test.

## Known limits (measured)

* A multi-token LEARNING_OUTCOME pattern matched only `outcomes` in "K-12 learning outcomes", because the tagging and parse of `learning` broke it.
* Generic single words (`survey`, `teachers`) over-match. Ambiguous names (`Claude`, `Gemini`, `Copilot`) can be people or other things, so gate them by context.
* The demo F 0.86 (vs 0.16 baseline) was **circular**, because the patterns were written while looking at the test sentences.

## How this applies to EDUINTEL

* Source of truth: `nlp/patterns/entity_patterns.jsonl` with the seven labels AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK, DATASET and a snake_case `id` on every line. A side table maps `id → display name`. Extra keys must not go into the JSONL.
* `pipeline/export` writes `site/data/entity_patterns.json` for the in-browser JS matcher. That matcher must lowercase and tokenize compatibly, and the UI labels it "spaCy patterns applied in-browser by a JS matcher — not the spaCy model". Phrase patterns export easily. Token patterns that use POS or LEMMA cannot run in JS without a tagger, so export them as surface variants or mark them build-only.
* Unit tests: load with `validate=True`, assert that every line has an `id`, assert there are no duplicate (label, pattern) pairs, and run regression sentences (GPT-4 must not be PERSON).
* Write new patterns only from the development split. Score on the held-out split.

## Sources

* spaCy API: EntityRuler (config table, overlap rule, `to_disk`/`from_disk`, JSONL): https://spacy.io/api/entityruler (Verified: 2026-12-03)
* spaCy usage: Rule-based matching, entity ruler placement and pattern ids: https://spacy.io/usage/rule-based-matching (Verified: 2026-12-03)
* Runs in `/home/user/NLPFinalExam/.venv` (placement, LOWER, ids, JSONL round-trip, W012 warning) (Verified: 2026-12-03)
* Project research: `docs/spacy-research.md` §2.4–2.5, §4.2
