# Named entities: `Doc.ents`, `Span.label_` and the OntoNotes label set

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (spaCy 3.8.18, en_core_web_sm 3.8.0)

## The API

* `doc.ents` is a tuple of `Span` objects. It is written by `ner` and by any `entity_ruler`. Entities never overlap.
* Each span has `ent.text`, `ent.label_` (a string; `ent.label` is the hash), `ent.start`/`ent.end` (token indices), `ent.start_char`/`ent.end_char` (character offsets) and `ent.ent_id_`. `ent_id_` is set only by EntityRuler patterns that carry an `"id"`.
* Token-level view: `token.ent_iob_` (`B`/`I`/`O`) and `token.ent_type_`.
* `spacy.explain(label)` returns a short gloss, or `None` if the term is not in spaCy's glossary. The docs describe it as a way to "get a description for a given POS tag, dependency label or entity type".

```python
import spacy
nlp = spacy.load("en_core_web_sm")
doc = nlp("In 2023, 214 undergraduates at Arizona State University used GPT-4.")
for ent in doc.ents:
    print(ent.text, ent.label_, ent.start_char, ent.end_char, spacy.explain(ent.label_))
```

## The 18 labels of en_core_web_sm 3.8.0, with `spacy.explain` output

Printed from `nlp.get_pipe("ner").labels` and `spacy.explain` in the venv:

| Label | `spacy.explain` | sm F (meta) |
|---|---|---|
| CARDINAL | Numerals that do not fall under another type | 0.841 |
| DATE | Absolute or relative dates or periods | 0.867 |
| EVENT | Named hurricanes, battles, wars, sports events, etc. | 0.406 |
| FAC | Buildings, airports, highways, bridges, etc. | 0.349 |
| GPE | Countries, cities, states | 0.904 |
| LANGUAGE | Any named language | 0.690 |
| LAW | Named documents made into laws. | 0.417 |
| LOC | Non-GPE locations, mountain ranges, bodies of water | 0.668 |
| MONEY | Monetary values, including unit | 0.910 |
| NORP | Nationalities or religious or political groups | 0.903 |
| ORDINAL | "first", "second", etc. | 0.820 |
| ORG | Companies, agencies, institutions, etc. | 0.805 |
| PERCENT | Percentage, including "%" | 0.896 |
| PERSON | People, including fictional | 0.880 |
| PRODUCT | Objects, vehicles, foods, etc. (not services) | 0.309 |
| QUANTITY | Measurements, as of weight or distance | 0.679 |
| TIME | Times smaller than a day | 0.732 |
| WORK_OF_ART | Titles of books, songs, etc. | 0.393 |

## What the label set cannot express

None of these labels means AI system, educational technology, research method, learning outcome, population, policy framework or dataset. Most of those concepts are **common-noun phrases** ("randomized controlled trial", "self-efficacy", "undergraduates"), and OntoNotes NER does not annotate common-noun phrases at all. Named AI products are covered only through confusions. PRODUCT is explained as objects "(not services)", which is a poor fit for software services such as chatbots.

Measured on synthetic sentences (`docs/spacy-research.md` §2.3):

* `ChatGPT` received **no entity**. `GPT-4` was labelled **PERSON**.
* `AI` was labelled ORG in one sentence and **GPE** in another. `K-12` was labelled **PRODUCT**.
* `Gemini` was labelled **PERSON**, `Duolingo` **LOC**, and `Claude`, `Khanmigo`, `Copilot` **ORG**.
* "EU AI Act" was missed. "UNESCO's Guidance for Generative AI in Education and Research" was split into `Guidance for Generative AI/ORG` + `Education/ORG`.
* "Khan Academy's" was tagged ORG **including** the possessive `'s`.

These are confident, wrong labels. They are not low-confidence abstentions, and the sm NER exposes no per-entity score to filter on.

## Safe usage rules

1. Keep the general labels that are reliable on this text (ORG for universities and companies, GPE, DATE, CARDINAL), but treat them as metadata, not as findings.
2. Take every EDUINTEL concept from the EntityRuler (see `entity-ruler.md`). Record `source: "ruler"` when `ent.ent_id_` is non-empty, and `source: "ner"` otherwise.
3. Never aggregate raw PERSON/ORG/PRODUCT counts into "AI systems mentioned".
4. Export character offsets (`start_char`, `end_char`) so the UI can highlight entities without re-tokenizing.

```python
CUSTOM = {"AI_SYSTEM","EDU_TECH","RESEARCH_METHOD","LEARNING_OUTCOME",
          "POPULATION","POLICY_FRAMEWORK","DATASET"}
def ents_to_json(doc):
    return [{"start": e.start_char, "end": e.end_char, "text": e.text,
             "label": e.label_, "id": e.ent_id_ or None,
             "source": "ruler" if (e.ent_id_ or e.label_ in CUSTOM) else "ner"}
            for e in doc.ents]
```

## How this applies to EDUINTEL

* `nlp/spacy_layer.py` writes `ents` in the shape above. The `source` field lets the UI and the evaluator separate statistical labels from gazetteer labels.
* The entity explorer must show the custom labels (AI_SYSTEM … DATASET). OntoNotes labels may appear only as secondary context, never relabelled as EDUINTEL categories.
* Evaluation: score custom labels and ORG/GPE/PERSON separately on the held-out benchmark. Report the GPT-4→PERSON-type confusions in a confusion table (`reports/nlp-evaluation.md`).

## Sources

* spaCy usage: Linguistic features, named entities and `spacy.explain`: https://spacy.io/usage/linguistic-features (Verified: 2026-12-03)
* spaCy API: top-level functions (`spacy.explain`): https://spacy.io/api/top-level (Verified: 2026-12-03)
* spaCy API: `Doc` (`ents`): https://spacy.io/api/doc (Verified: 2026-12-03)
* en_core_web_sm 3.8.0 meta (per-label F): https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json (Verified: 2026-12-03)
* Label list and explanations printed in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
* Measured errors: `docs/spacy-research.md` §2.2–2.3
