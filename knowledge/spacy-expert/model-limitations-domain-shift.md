# Model limitations: domain shift and measured errors on AI-in-education text

**Owner:** Syntax (`spacy-expert`) · **Verified:** 2026-12-03 (measurements from `docs/spacy-research.md`, re-checked in `.venv`)

## The core problem

en_core_web_sm 3.8.0 was trained and evaluated on **OntoNotes 5**. The meta lists it as a source, along with the ClearNLP dependency conversion and WordNet 3.0. OntoNotes covers news, broadcast, conversation and web text. EDUINTEL processes **academic abstracts about AI in education**, which differ in four ways:

* **Vocabulary:** product names (ChatGPT, Khanmigo, Copilot), acronyms (ITS, LLM, NAEP, K-12) and hyphenated terms (quasi-experimental, meta-analysis, self-efficacy).
* **Syntax:** long nominalized sentences, parenthetical statistics ("(d = 0.45, p < .05)"), abbreviations ("et al.", "i.e.", "e.g.").
* **Discourse:** hedging, attribution ("prior work claimed"), negated findings, comparisons.
* **Target categories:** EDUINTEL's labels mostly do not exist in OntoNotes (see `named-entities-ontonotes.md`).

The published figures (ents_F 0.8433, LAS 0.8992, tag_acc 0.9729) are **in-domain** numbers. No measured accuracy on academic abstracts exists yet. EDUINTEL must produce its own with the held-out benchmark.

## Measured failure catalogue (synthetic sentences, sm 3.8.0)

All sentences were written for testing and are not quotes from real abstracts (`docs/spacy-research.md` §2.3, §2.6–2.9). Several were re-run in this pass and gave the same output.

| Layer | Input | Output | Kind of error |
|---|---|---|---|
| NER | "…used ChatGPT and GPT-4 as writing tutors…" | ChatGPT: **no entity**; GPT-4: **PERSON** | missed / wrong type |
| NER | "…AI chatbots did not … increase K-12 learning outcomes…" | AI: **ORG**; K-12: **PRODUCT** | wrong type |
| NER | "…concerns about … the EU AI Act." | AI: **GPE**; EU AI Act missed | wrong type / missed |
| NER | "Claude, Gemini and Copilot were compared with Duolingo…" | Claude/ORG, **Gemini/PERSON**, Copilot/ORG, **Duolingo/LOC** | wrong type |
| NER | "…UNESCO's Guidance for Generative AI in Education and Research." | title split into `Guidance for Generative AI/ORG` + `Education/ORG` | boundary |
| NER | "Khan Academy's Khanmigo" | `Khan Academy's/ORG` (includes `'s`) | boundary |
| Tagging | "Survey and interview data…" | Survey → **VERB**/nsubj | POS |
| Tagging | "K-12 learning outcomes" | K-12 → X/`ADD`, learning → VERB/acl; noun chunk only `outcomes` | POS → parse → chunk cascade |
| Parse | "214 undergraduates" | 214 → `nsubj` (should be `nummod`) | dependency label |
| Lemma | "data", "higher education" | `datum`, `high education` | lemma damages concept keys |
| Tokens | "meta-analysis", "quasi-experimental" | 3 tokens each (while GPT-4, K-12 stay 1) | tokenization inconsistency |
| Sentences | abstract with "6 mo.", "e.g." | parser correct; **senter** split wrongly twice; NLTK Punkt wrongly 3× | segmentation |
| Relations | "We found no evidence that ChatGPT improved learning." | neg=False | polarity flip |
| Relations | "Teachers feared that chatbots could reduce…" | extracted as a finding | attribution lost |

The pattern behind the table:

1. The model is **confidently wrong**. It never abstains, and sm exposes no per-entity probability, so you cannot threshold the errors away.
2. The errors **cascade**: tokenization → POS → lemma/parse → noun chunks/relations.
3. The weakest published labels (PRODUCT 0.309, LAW 0.417, WORK_OF_ART 0.393) are exactly the ones a naive design would reuse for AI tools and policies.
4. New AI product names appear every year. A gazetteer needs maintenance, and so would any retrained model.

## Mitigations, in order of cost

1. **EntityRuler before `ner`** with LOWER phrase patterns and canonical ids. Measured on the 4 demo sentences: F 0.16 → 0.86. That figure is circular and only proves the code path works.
2. **Post-filters:** reject pronoun chunks and generic heads, lemmatize only the head, and keep the surface text.
3. **Provenance:** `source: "ner" | "ruler"` on every entity, and `confidence: "low"` on every relation.
4. **Context gating** for ambiguous names (Claude, Gemini, Copilot). Accept them only when the same abstract also matches an AI-context term, or gate them by POS.
5. **Stretch goal:** fine-tune NER with `spacy train` on a few hundred annotated sentences. This needs annotation effort and is out of scope for V1.
6. **Not a fix:** switching to lg or trf. They improve OntoNotes scores, but the label set and training domain stay the same.

## Evaluation obligations

* Use a held-out benchmark of 60–100 real abstracts, stratified by year and source, that was never used to write patterns.
* Use span-level P/R/F1 (`Scorer.score_spans(examples, "ents")`), reported overall and per label, with exact match plus a separately computed lenient overlap.
* Report agreement (kappa or inter-annotator span F1) on at least 20 double-annotated abstracts.
* Any AI-assisted pre-annotation must be disclosed and never called human gold.

## How this applies to EDUINTEL

* The UI never shows raw `doc.ents` as "AI systems mentioned". Entity views use ruler ids, and OntoNotes labels appear as secondary context only.
* `reports/nlp-evaluation.md` carries the failure catalogue above, updated with real benchmark errors, and a confusion table.
* The methodology page states plainly that spaCy outputs are automatic and noisy, and that relations are surface phrasing, not evidence. This is consistent with the "research map, not systematic review" stance.

## Sources

* en_core_web_sm 3.8.0 meta (training sources, per-label F): https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json (Verified: 2026-12-03)
* spaCy usage: Training (for the `spacy train` stretch option): https://spacy.io/usage/training (not re-read in this pass; cited as the documentation entry point only)
* spaCy API: Scorer: https://spacy.io/api/scorer (cited in `docs/spacy-research.md`, verified there on 2026-12-03)
* OntoNotes 5 catalogue entry: https://catalog.ldc.upenn.edu/LDC2013T19 (URL from the model meta; not fetched in this pass)
* Project measurements: `docs/spacy-research.md` §2.3–2.9, §2.13; re-checked spot cases in `/home/user/NLPFinalExam/.venv` (Verified: 2026-12-03)
