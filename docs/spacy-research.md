# spaCy in EDUINTEL — Verified Research Notes

*EDUINTEL: The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform*
Date verified: 2026-12-03. Environment: `/home/user/NLPFinalExam/.venv`, Python 3.13, **spaCy 3.8.18**, **en_core_web_sm 3.8.0**, NLTK 3.9.2 (in venv), 4-vCPU Intel Xeon @ 2.30 GHz container.

> Conventions: **[V-doc]** = checked against the current spacy.io / pyodide / PyPI / GitHub source on the verification date. **[V-run]** = reproduced by running code in the project venv (scripts kept in the session scratchpad, not in the repo). **[REC]** = recommendation / design choice (not a fact). **[UNVERIFIED]** = plausible but not checked.
> All example sentences below are **SYNTHETIC** (written for this test). They are not quotes from real abstracts.

---

## 1. Research question

What should spaCy do in EDUINTEL's Python build step (Netlify build time → static JSON), and how does it **complement rather than duplicate** NLTK, which runs both at build time and in the browser via Pyodide? In particular:

1. Which English pipeline (sm / md / lg / trf) fits a Netlify build of ~2,500 abstracts, and what accuracy can we expect on this domain?
2. What spaCy features add value NLTK does not offer, such as statistical NER, dependency parsing, noun chunks, `EntityRuler`, `DependencyMatcher`, displaCy and `Scorer`?
3. Can spaCy run in the browser through Pyodide?
4. How do we evaluate spaCy's output on AI-in-education abstracts?

**Short answer.** spaCy should be the **build-time structural-annotation layer**. It provides domain entities (statistical NER plus an `EntityRuler` with EDUINTEL labels), noun-chunk concepts, dependency-based claim triples (subject–verb–object) and pre-rendered displaCy markup. NLTK keeps the **lexical and statistical layer**: tokenizing, stopwords, frequency distributions, collocations, VADER-style lexicons and anything the browser must recompute live. spaCy is **not available in Pyodide** (verified below), so every spaCy output has to be precomputed into JSON.

---

## 2. Detailed findings

### 2.1 Pipelines and model selection

**Published figures [V-doc].** These come from `explosion/spacy-models` `meta/en_core_web_{sm,md,lg,trf}-3.8.0.json`, which is the data spacy.io/models/en loads client-side. The spacy.io page itself is rendered dynamically, so the static HTML shows "Unable to load model details from GitHub". Wheel sizes are the `Content-Length` of the GitHub release wheels. For `sm`, the installed `nlp.meta` gives the same performance numbers [V-run].

| Model | meta "size" | Wheel bytes (GitHub release) | Pipeline | Vectors | tag_acc (PTB fine-grained) | dep_UAS | dep_LAS | sents_F | ents_P | ents_R | **ents_F** | meta "speed" (words/s, Explosion's hardware) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| en_core_web_sm 3.8.0 | 12 MB | 12,806,118 | tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner (+ disabled senter) | none (0 keys) | 0.9729 | 0.9177 | 0.8992 | 0.9068 | 0.8430 | 0.8436 | **0.8433** | 9,426 |
| en_core_web_md 3.8.0 | 31 MB | 33,480,380 | same | 20,000 unique vectors × 300d, 684,830 keys | 0.9731 | 0.9184 | 0.8998 | 0.9063 | 0.8440 | 0.8507 | **0.8473** | 8,701 |
| en_core_web_lg 3.8.0 | 382 MB | 400,658,291 | same | 342,918 vectors × 300d, 684,830 keys | 0.9738 | 0.9204 | 0.9021 | 0.9062 | 0.8521 | 0.8587 | **0.8554** | 8,839 |
| en_core_web_trf 3.8.0 | 436 MB | 457,421,864 | transformer, tagger, parser, attribute_ruler, lemmatizer, ner | none | 0.9812 | 0.9519 | 0.9384 | 0.8856 | 0.8973 | 0.9013 | **0.8993** | 4,180 |

Notes:

- **No `pos_acc` (coarse UPOS) figure is published** in these 3.8.0 meta files. Only `tag_acc` (fine-grained Penn tags) is given. Do not quote a "POS accuracy" beyond `tag_acc`.
- **Domain caveat.** These scores are measured on **OntoNotes 5** (news, broadcast, web, etc.; meta "Genre: web written text (blogs, news, comments)"). The dependency labels use the ClearNLP conversion. Academic abstracts about AI in education are out of domain, and section 2.3 shows the scores do not transfer.
- **Per-label NER F (sm)** [V-doc]: ORG 0.805, PERSON 0.880, GPE 0.904, DATE 0.867, CARDINAL 0.841, PERCENT 0.896, **PRODUCT 0.309**, **LAW 0.417**, **WORK_OF_ART 0.393**, EVENT 0.406, FAC 0.349. The labels EDUINTEL would lean on most (PRODUCT for AI tools, LAW for policy) are the **weakest** in the model.
- **trf needs torch.** Its `requirements` field is `spacy-curated-transformers>=0.2.2,<1.0.0`. On PyPI, `spacy-curated-transformers` 2.1.2 requires `torch>=1.12.0` [V-doc]. That means torch plus a 457 MB model in the Netlify build image, and CPU transformer inference. **Not recommended** for Netlify.

**Recommendation [REC]: use `en_core_web_sm`. Make `md` an opt-in only if word vectors are used.**
- sm and md differ by only +0.004 ents_F and +0.0006 LAS on OntoNotes. Both models fail in the same way on domain terms (section 2.3), so md buys almost nothing for NER/parsing.
- md's only real addition is **static word vectors**: `Token.vector`, `Doc.similarity` and similarity between noun chunks. sm has 0 vectors, so `Doc.similarity` there falls back to context tensors with a warning [UNVERIFIED for 3.8 wording]. If EDUINTEL wants "similar concepts" clustering of noun chunks, md (33 MB) is the cheapest choice. The extra download is small and its speed is similar (8.7k vs 9.4k words/s published).
- lg (+~370 MB) and trf (torch) are not justified by the accuracy gains for a static build.

### 2.2 NER label set and why it lacks EDUINTEL concepts

The installed sm NER has exactly 18 OntoNotes labels [V-run]: CARDINAL, DATE, EVENT, FAC, GPE, LANGUAGE, LAW, LOC, MONEY, NORP, ORDINAL, ORG, PERCENT, PERSON, PRODUCT, QUANTITY, TIME, WORK_OF_ART. `spacy.explain` describes PRODUCT as "Objects, vehicles, foods, etc. (not services)".

None of these labels means "AI system", "educational technology", "research method", "learning outcome", "population" or "policy framework". Most of those concepts are **common-noun phrases** ("randomized controlled trial", "undergraduates", "self-efficacy") and not proper names, so OntoNotes-style NER does not cover them at all. Named AI products ("ChatGPT", "Gemini") are covered only noisily, through ORG/PRODUCT/PERSON confusions.

### 2.3 What en_core_web_sm actually outputs on synthetic AI-in-education sentences [V-run]

**S1**: "In this randomized controlled trial, 214 undergraduates at Arizona State University used ChatGPT and GPT-4 as writing tutors during the Spring 2023 semester."
- ENTS: `214/CARDINAL`, `Arizona State University/ORG`, **`GPT-4/PERSON`**, `Spring 2023 semester/DATE`. **"ChatGPT" gets no entity at all.** "randomized controlled trial" is not an entity (expected).
- Noun chunks: `this randomized controlled trial`, `214 undergraduates`, `Arizona State University`, `ChatGPT`, `GPT-4`, `tutors`, `the Spring 2023 semester`.
- Parse error: `214` is labelled `nsubj` of `undergraduates` instead of `nummod`. The lemmatizer gives `randomized→randomize` and `controlled→control` (tagged VERB/amod).

**S2**: "Students who practiced with Khan Academy's Khanmigo and an intelligent tutoring system improved their algebra scores, while teachers reported reduced workload."
- ENTS: **`Khan Academy's/ORG`** (the possessive `'s` is included in the span), **`Khanmigo/ORG`**. "intelligent tutoring system" is not an entity.
- Chunks: `Students`, `who`, `Khan Academy's Khanmigo`, `an intelligent tutoring system`, `their algebra scores`, `teachers`, `reduced workload`.
- Dependencies: `Students ←nsubj— improved —dobj→ scores` is correct, and the relative clause `practiced` is attached to `Students`.

**S3**: "A meta-analysis of 47 quasi-experimental studies found that AI chatbots did not significantly increase K-12 learning outcomes, contrary to claims by OpenAI and Google."
- ENTS: `47/CARDINAL`, **`AI/ORG`**, **`K-12/PRODUCT`**, `OpenAI/ORG`, `Google/ORG`.
- Tokenization: `meta - analysis` and `quasi - experimental` are each **3 tokens**, while `GPT-4` and `K-12` each stay one token.
- Parse error: `K-12` is tagged `X`/`dobj` and `learning` is tagged VERB/`acl`, so the noun chunk is only `outcomes` instead of "K-12 learning outcomes".

**S4**: "Survey and interview data from 1,203 teachers in Nigeria and Brazil suggest that generative AI raises concerns about academic integrity, data privacy, and the EU AI Act."
- ENTS: `1,203/CARDINAL`, `Nigeria/GPE`, `Brazil/GPE`, **`AI/GPE`**. **"EU AI Act" is missed** (it is neither LAW nor ORG).
- POS/lemma errors: `Survey` is tagged **VERB**/`nsubj`, and `data` is lemmatized to **`datum`**.

**S5**: "Claude, Gemini and Copilot were compared with Duolingo on the NAEP dataset under UNESCO's Guidance for Generative AI in Education and Research."
- ENTS: **`Claude/ORG`**, **`Gemini/PERSON`**, `Copilot/ORG`, **`Duolingo/LOC`**, `UNESCO/ORG`, **`Guidance for Generative AI/ORG`**, **`Education/ORG`** (the policy title is split and mislabelled). `NAEP` is not an entity and is tagged NOUN with lemma `naep`.

**Other lemmatizer observations** [V-run]:
- `higher education` lemmatizes to **`high education`**, which is harmful for concept keys.
- `LLMs` is tagged PROPN, so its lemma stays `LLMs`.
- These are correct: `analyses→analysis`, `criteria→criterion`, `studies→study`, `outperformed→outperform`.

**Conclusion.** Out of the box, sm gets general entities right (ORG for universities and companies, GPE, CARDINAL, DATE). For every EDUINTEL-specific category it is either silent or wrong, often with **confident wrong labels** (GPT-4→PERSON, AI→GPE, Duolingo→LOC). Raw `doc.ents` output must not be shown as "AI systems mentioned".

### 2.4 EntityRuler [V-doc + V-run]

From the spacy.io `api/entityruler` and `usage/rule-based-matching` pages:

- **Placement.** "If it's added **before** the "ner" component, the entity recognizer will respect the existing entity spans and adjust its predictions around it." "If it's added **after** the "ner" component, the entity ruler will only add spans to the doc.ents if they don't overlap with existing entities predicted by the model. To overwrite overlapping entities, you can set **`overwrite_ents=True`**."
- **`phrase_matcher_attr`.** This is the "Optional attribute name match on for the internal PhraseMatcher, e.g. `LOWER` to match on the lowercase token text. Defaults to None." With it set, string patterns become case-insensitive. Token patterns use `{"LOWER": ...}` per token.
- **Phrase vs token patterns.** A string `pattern` is matched with the PhraseMatcher, which is fast for large term lists. A list-of-dicts `pattern` is matched with the Matcher and can use LEMMA, POS, `IN`, `OP` and similar attributes.
- **Overlaps.** When matches overlap, the ruler "prioritizes longer patterns over shorter, and if equal the match occurring first".
- **IDs.** Including an `"id"` in a pattern sets `ent_id_` on the matched span. Several surface forms can share one id. Separately, `validate=True` checks patterns against a JSON schema.
- Since v3.3 spaCy also has a more general **`span_ruler`** (`SpanRuler`), which can write to `doc.spans` instead of `doc.ents`. It is listed in the API nav; its version tag is [UNVERIFIED in this pass].

**Experiment** [V-run]. 21 patterns with labels AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, POPULATION, LEARNING_OUTCOME, POLICY_FRAMEWORK and DATASET, run with `phrase_matcher_attr="LOWER"`:

| Config | Result on S1–S3, S5 |
|---|---|
| ruler `before="ner"` | Fixes all targeted errors: `ChatGPT/AI_SYSTEM/chatgpt`, `GPT-4/AI_SYSTEM/gpt_4`, `Khan Academy/EDU_TECH` (now **without** the `'s`), `Khanmigo/AI_SYSTEM`, `AI chatbots/AI_SYSTEM/ai_chatbot`, `K-12/POPULATION/k12`, `Claude`, `Gemini/AI_SYSTEM`, `Duolingo/EDU_TECH`, `NAEP/DATASET`, `EU AI Act/POLICY_FRAMEWORK`. The NER still adds ORG/CARDINAL/DATE around them. `Copilot` stays ORG because it had no pattern. |
| ruler `after="ner"`, `overwrite_ents=False` | Only adds spans that do not overlap NER output. **GPT-4 stays PERSON, Khanmigo stays ORG, AI stays ORG, K-12 stays PRODUCT, Claude stays ORG, Gemini stays PERSON, Duolingo stays LOC.** Unsuitable. |
| ruler `after="ner"`, `overwrite_ents=True` | Same entities as "before" on these sentences. |

Recommendation [REC]: put the ruler **before `ner`**. The NER then plans around the gazetteer spans, and its own neighbouring predictions can change; for example, the trailing `'s` was dropped from "Khan Academy". "after + overwrite_ents" is an acceptable alternative.

Limits:
- Pattern `LEARNING_OUTCOME` matched only `outcomes` in "K-12 learning outcomes", because the parse/POS of `learning` broke the multi-token pattern.
- Generic terms such as `survey` or `teachers` can be over-matched. Gate them by POS or keep them as low-confidence.
- Phrase patterns are tokenized by the pipeline's tokenizer, so "meta-analysis" has to match the 3-token split. A token pattern `[{"LOWER":"meta"},{"ORTH":"-"},{"LOWER":"analysis"}]` worked.

### 2.5 Entity normalization

Patterns of the form `{"label": "AI_SYSTEM", "pattern": "gpt4", "id": "gpt_4"}` give `span.ent_id_ == "gpt_4"` for every surface variant [V-run]. Use `ent_id_` as the canonical key for counts, co-occurrence and timelines, and keep `text` only for display.

### 2.6 POS and lemmatization

- The sm lemmatizer is in **`rule` mode** [V-run: `nlp.get_pipe("lemmatizer").mode == "rule"`]. It uses tables `lemma_rules`, `lemma_exc` and `lemma_index`, and **depends on the POS tags from tagger + attribute_ruler**. Wrong POS therefore gives a wrong lemma.
- The API docs describe `mode` as `"lookup"` or `"rule"`. The default data comes from the `spacy-lookups-data` package [V-doc].
- Compared with NLTK's WordNetLemmatizer, which needs a POS argument and is noun-only by default, spaCy lemmatizes in context automatically. That is the reason to take lemmas from spaCy at build time.
- Known failure modes [V-run]: `data→datum`, `higher→high` (inside "higher education"), `randomized→randomize`. Never lemmatize the modifiers inside multiword terms (section 4).

### 2.7 Noun chunks

The docs define `Doc.noun_chunks` as base noun phrases: "no NP-level coordination, no prepositional phrases, and no relative clauses". It requires the parser and raises `NotImplementedError` for languages without the syntax iterator [V-doc].

[V-run] On "This study examines how it affects them. The use of generative AI tools in higher education raises our concerns.", the raw chunks are `This study, it, them, The use, generative AI tools, higher education, our concerns`. After dropping DET/PRON tokens and stopwords, the cleaned chunks are `study, use, generative ai tool, high education, concern`. Two conclusions follow:
- A filter on pronoun-only chunks, determiners and generic heads ("use", "study", "paper", "result") is needed.
- Full-lemma keys distort terms ("high education"). Lemmatize only the head token.

### 2.8 Dependency parsing and relation extraction

A `DependencyMatcher` was built with the pattern verb (LEMMA ∈ improve/increase/reduce/predict/enhance/decrease/affect, POS=VERB) `>` nsubj|nsubjpass, `>` dobj. Results [V-run]:

| Synthetic sentence | Extracted | Correct? |
|---|---|---|
| "Students who practiced with … improved their algebra scores" | subj = whole subtree "Students who practiced with Khan Academy's Khanmigo and an intelligent tutoring system", obj = "their algebra scores" | Partly. The subject subtree is too long; use the head plus its compounds/amods instead of the full subtree. |
| "…found that AI chatbots did not significantly increase K-12 learning outcomes" | subj "AI chatbots", verb increase, **neg=True**, obj "K-12 learning outcomes" | Yes, because negation was read from the verb's `neg` child. |
| "The intervention did not improve engagement." | neg=True | Yes |
| "**We found no evidence that** ChatGPT improved learning." | Two matches (subj `that` and subj `ChatGPT`), **neg=False** | **No.** The negation sits on "evidence" in the matrix clause, outside the verb's children, so the claim flips polarity. |
| "Teachers **feared that** chatbots could reduce critical thinking." | chatbots → reduce → critical thinking | Extracted as if it were a finding, but it is a reported fear (modality/attribution is lost). |
| "Higher self-efficacy **was associated with** increased use of AI tools." | No match | Passive/prepositional constructions need extra patterns (`associate` + `prep` with + `pobj`). |
| S1 "used ChatGPT" | No match | Correct (no target verb). |

**Hard limits.**
- Dependency triples describe how a sentence is phrased, not whether the claim is true or causal.
- Negation scope beyond the verb's `neg` child ("no evidence that", "failed to", "contrary to"), hedging ("may", "suggest"), attribution ("teachers feared", "prior work claimed") and comparison ("than controls") are not handled.
- `dep_las` 0.899 on OntoNotes will be lower on long academic sentences [UNVERIFIED magnitude, but S1 and S3 above already contain parse errors].
- The UI must label these as **"extracted claim phrasing"** and never as "evidence that X improves Y".

### 2.9 Sentence segmentation

The sm model ships a `senter` component that is **disabled by default** (`nlp.disabled == ['senter']`) [V-run]. Sentence boundaries normally come from the parser. The docs say: "The recall for the senter is typically slightly lower than for the parser". To use senter alone, load with `exclude=["parser"]` and then call `nlp.enable_pipe("senter")` [V-doc].

On a synthetic abstract containing "et al.", "(d = 0.45, p < .05)", "i.e.", "6 mo." and "e.g." [V-run]:
- **parser**: 4 sentences, all correct.
- **senter**: 6 sentences. It wrongly splits after "6 mo." and after "e.g.".
- **NLTK `sent_tokenize`** (Punkt): 7 sentences. It wrongly splits after "i.e.", "6 mo." and "e.g.".

→ Use spaCy parser sentences as the canonical sentence offsets in JSON. The browser-side NLTK should consume those offsets instead of re-splitting.

### 2.10 displaCy

According to `api/top-level` [V-doc], `displacy.render(docs, style="dep"|"ent"|"span", page=False, minify=False, options=..., jupyter=None)` returns a **string**, and `page` defaults to **False** for `render`. (`displacy.serve` defaults to `page=True` and starts a server, so do not use it in a build.)

[V-run] `displacy.render(doc, style="ent", page=False, jupyter=False)` returns a 2,309-character `<div class="entities">…<mark>` HTML string with inline styles. `style="dep"` with `options={"compact": True}` returns a ~3 KB `<svg>`. Custom labels can be coloured with `options={"colors": {"AI_SYSTEM": "#f9c"}}`.

→ Pre-render at build time for a **sample** of sentences only. A dependency SVG for every sentence of 2,500 abstracts (~25k sentences × ~3–10 KB) would bloat the static site [estimate].

### 2.11 Throughput (Netlify build-time estimate) [V-run]

Setup:
- 200 synthetic abstracts, template-generated, mean 212 words.
- `nlp.pipe(texts, batch_size=50)`, best of 4 runs, on 4 vCPU Xeon 2.3 GHz.
- **Run-to-run variance was about ±15%**: the same full pipeline measured 63.3, 69.1, 74.9 and 77.2 docs/s across runs. Model load time is 0.2 s.

| Configuration | docs/s | words/s | Est. for 2,500 abstracts |
|---|---|---|---|
| sm full (tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner) | 63–77 | 13.4k–16.4k | **~32–40 s** |
| sm full + entity_ruler (before ner, LOWER, ~200 patterns) | 64–68 | 13.5k–14.5k | ~37–39 s |
| sm `disable=["ner"]` | 111–113 | ~23.5k | ~22 s |
| sm `disable=["parser"]` (no noun_chunks / deps / parser sents) | 75–80 | ~16–17k | ~31–33 s |
| sm NER only (`disable=[parser, lemmatizer, attribute_ruler, tagger]`) | 92–101 | ~20k | ~25–27 s |
| sm full, `n_process=2` | 102–108 | ~22k | ~23–25 s |

Our 13–16k words/s is faster than the meta "speed" of 9,426 words/s. The meta figure was measured on Explosion's hardware with an unknown setup and text, so the two numbers are not directly comparable. Either way, **spaCy sm costs well under one minute per build for 2,500 abstracts.** Netlify's build time limit is not a concern; its exact limit is [UNVERIFIED here]. Real abstracts with longer sentences may be slower; budget 1–2 min.

### 2.12 spaCy in Pyodide [V-doc]

- Current stable Pyodide is **314.0.8**. The project switched to Python-aligned versioning: the PyPI `pyodide-py` latest is 314.0.8, the npm `pyodide` package.json version is 314.0.8, and `pyodide-lock.json` `info` reads `python: 3.14.2, platform: emscripten_5_0_3, abi_version: 2026_0`.
- The lock file was fetched from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json`, which is byte-identical to `cdn.jsdelivr.net/npm/pyodide/pyodide-lock.json`. It lists **357 packages**.

| Package | In Pyodide 314.0.8 lock? |
|---|---|
| spacy | **ABSENT** |
| thinc | **ABSENT** |
| blis (Python pkg) | **ABSENT**. Only `libblis` 2.1 is present, as a `shared_library` (the C BLIS lib), which is not the `blis` Python binding |
| murmurhash | **ABSENT** |
| cymem | **ABSENT** |
| preshed | **ABSENT** |
| srsly | **ABSENT** |
| wasabi, catalogue, confection, weasel, typer, langcodes, spacy-legacy, spacy-loggers | **ABSENT** |
| pydantic / pydantic-core | present (2.12.5 / 2.41.5) |
| numpy | present (2.4.6) |
| **nltk** | **present (3.9.4)**, pure-Python wheel, depends on `regex` (present, 2026.3.32) |
| scikit-learn | present (1.8.0) |

- PyPI spaCy 3.8.18 publishes **no `emscripten`/`pyodide` wheel and no `py3-none-any` wheel** [V-doc]. That rules out `micropip.install("spacy")`, since its Cython dependencies (cymem, preshed, murmurhash, thinc, blis, srsly) have no wasm builds in the distribution.
- Pyodide issue #4095 "Can you add spacy?" (2023) is **closed**. Its comment thread could not be read because of the GitHub API rate limit, so the reason it was closed is [UNVERIFIED].
- Conclusion: **in-browser spaCy is not feasible with stock Pyodide.** Building all the Cython deps with `pyodide-build` might be possible in principle, but it is [UNVERIFIED] and out of scope. Even then, downloading thinc + model (≥12.8 MB wheel) would be heavy. In-browser NLP should stay NLTK (shipped by Pyodide) operating on spaCy's precomputed JSON (tokens, sentences, entities).

### 2.13 Evaluation with `Example` and `Scorer` [V-run]

`spacy.training.Example.from_dict(pred_doc, {"entities": [(start_char, end_char, label), ...]})` combined with `spacy.scorer.Scorer.score_spans(examples, "ents")` returns `ents_p`, `ents_r`, `ents_f` and `ents_per_type`.

On the 4 synthetic sentences with a 23-entity gold set written by this author:

| System | P | R | F |
|---|---|---|---|
| sm baseline | 0.20 | 0.13 | 0.16 |
| sm + EntityRuler (before ner) | 0.81 | 0.91 | 0.86 |

Per-label results with the ruler: AI_SYSTEM F 0.93 (Copilot missed), LEARNING_OUTCOME F 0.50, the others 1.00. CARDINAL/DATE were scored as false positives because the gold set did not annotate them.

**These numbers are circular.** The patterns were written while looking at the same sentences. They show that the code path works, not how well the system performs. Real evaluation needs held-out, double-annotated abstracts (see the Evaluation plan).

---

## 3. Technical implications

1. **Division of labour [REC].**
   - spaCy (build only): sentences, entities (statistical + ruler), `ent_id_` normalization, noun-chunk concepts, dependency claim triples, displaCy samples.
   - NLTK (build + browser): tokenization and frequency over spaCy-provided sentences, stopword lists, `FreqDist`/collocations (`BigramCollocationFinder` with PMI), concordance/KWIC, lexicon sentiment, and anything interactive.
   - Avoid computing the same thing twice. Do not run NLTK `sent_tokenize`, POS or lemmatization at build time if spaCy's are stored.
2. **Static JSON is the contract.** The browser cannot run spaCy, so the JSON schema has to carry character offsets (`start_char`/`end_char`) to support highlighting and KWIC without re-tokenizing.
3. **Domain adaptation is mostly the gazetteer.** Retraining NER on ~2,500 abstracts would need annotation effort. The `EntityRuler` + `ent_id_` approach is cheaper, explainable and evaluable. The stretch goal would be `spacy train` on a few hundred annotated sentences [REC].
4. **Build environment.** Pin `spacy==3.8.*` and the model wheel URL (`en_core_web_sm-3.8.0-py3-none-any.whl`, 12.8 MB) in `requirements.txt`. Model meta requires `spacy_version >=3.8.0,<3.9.0` [V-run]. No torch.
5. **Ethics/UX.** Statistical labels can be confidently wrong (GPT-4→PERSON), and dependency triples are not causal. The UI must show provenance (`source: "ner" | "ruler"`) and must not aggregate claims as evidence.

---

## 4. Implementation recommendations [REC]

### 4.1 Pipeline construction

```python
# build/nlp_spacy.py
import spacy, json, pathlib

def load_pipeline(patterns_path="data/patterns/eduintel_patterns.jsonl", with_vectors=False):
    nlp = spacy.load("en_core_web_md" if with_vectors else "en_core_web_sm")
    ruler = nlp.add_pipe("entity_ruler", before="ner",
                         config={"phrase_matcher_attr": "LOWER", "validate": True})
    ruler.from_disk(patterns_path)          # JSONL, one pattern per line
    return nlp

def process_corpus(records, nlp, batch_size=64, n_process=1):
    texts = ((r["abstract"], r) for r in records)
    for doc, rec in nlp.pipe(texts, as_tuples=True, batch_size=batch_size, n_process=n_process):
        yield doc_to_json(doc, rec["id"])
```

### 4.2 Pattern-file design (`data/patterns/eduintel_patterns.jsonl`)

- One line per surface form, using a string `pattern` (PhraseMatcher, LOWER) for names and terms. Use token patterns only where hyphen splits, LEMMA or POS matter.
- `id` holds the canonical concept key (`snake_case`).
- Keep a side table `data/patterns/concepts.json` mapping `{id: {label, display, aliases, wikidata?, notes}}` for UI labels. EntityRuler ignores extra keys, so they must not go in the JSONL.

```jsonl
{"label":"AI_SYSTEM","pattern":"chatgpt","id":"chatgpt"}
{"label":"AI_SYSTEM","pattern":"gpt_4","id":"gpt_4"}
{"label":"AI_SYSTEM","pattern":"gpt4","id":"gpt_4"}
{"label":"AI_SYSTEM","pattern":"intelligent tutoring system","id":"its"}
{"label":"AI_SYSTEM","pattern":[{"LOWER":"ai"},{"LOWER":{"IN":["chatbot","chatbots","tutor","tutors"]}}],"id":"ai_chatbot"}
{"label":"EDU_TECH","pattern":"khan academy","id":"khan_academy"}
{"label":"RESEARCH_METHOD","pattern":"randomized controlled trial","id":"rct"}
{"label":"RESEARCH_METHOD","pattern":[{"LOWER":"quasi"},{"ORTH":"-"},{"LOWER":"experimental"}],"id":"quasi_experimental"}
{"label":"RESEARCH_METHOD","pattern":[{"LOWER":"meta"},{"ORTH":"-"},{"LOWER":"analysis"}],"id":"meta_analysis"}
{"label":"POPULATION","pattern":"k-12","id":"k12"}
{"label":"POPULATION","pattern":[{"LEMMA":"undergraduate","POS":"NOUN"}],"id":"undergraduates"}
{"label":"LEARNING_OUTCOME","pattern":"self-efficacy","id":"self_efficacy"}
{"label":"POLICY_FRAMEWORK","pattern":"eu ai act","id":"eu_ai_act"}
{"label":"DATASET","pattern":"naep","id":"naep"}
```

Label inventory: AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK, DATASET.
- Ambiguous single words (`claude`, `gemini`, `copilot`, `survey`) should get POS/context gating, or should be accepted only when the abstract also matches an AI-context term [REC]. This matters because "Claude" can be a person.
- Unit-test the pattern file with `validate=True`.

### 4.3 Per-document JSON shape (`public/data/spacy/docs/{id}.json` or one `spacy_annotations.json`)

> **Superseded in part by ADR-0002 (2026-12-04):** the sentence contract is `{"record_id": "W123", "sentences": [[start, end], ...]}` and outputs go to `site/data/` (ADR-0001), not `"sents"` or `public/data/`.


```json
{
  "id": "W123456789",
  "model": "en_core_web_sm-3.8.0", "spacy": "3.8.18", "patterns_version": "2026-12-03",
  "sents": [[0, 142], [143, 301]],
  "ents": [
    {"start": 35, "end": 49, "text": "undergraduates", "label": "POPULATION", "id": "undergraduates", "source": "ruler"},
    {"start": 53, "end": 77, "text": "Arizona State University", "label": "ORG", "id": null, "source": "ner"}
  ],
  "concepts": [{"key": "generative_ai_tool", "text": "generative AI tools", "head_lemma": "tool", "start": 10, "end": 29}],
  "claims": [
    {"sent": 2, "subj": "AI chatbots", "subj_ent": "ai_chatbot", "verb": "increase", "negated": true,
     "hedged": false, "obj": "K-12 learning outcomes", "obj_ent": "k12", "confidence": "low",
     "note": "surface phrasing, not causal evidence"}
  ],
  "tokens": {"lemma": ["in", "this", "..."], "pos": ["ADP", "DET", "..."]}
}
```

- `source` comes from checking whether `ent.ent_id_` is non-empty or `ent.label_` is in the custom set.
- `tokens` is optional. Include it only if the browser needs spaCy lemmas for NLTK `FreqDist`, and consider storing only content-word lemmas to save space.

### 4.4 Functions to write

| Function | Purpose |
|---|---|
| `load_pipeline()` | As above |
| `doc_to_json(doc, rec_id)` | Serialize sentences, ents (`ent.start_char`, `ent.end_char`, `ent.label_`, `ent.ent_id_ or None`) |
| `extract_concepts(doc, generic_heads=GENERIC)` | Noun chunks without leading DET/PRON/stopwords. Reject pronoun-only chunks and generic heads (`study, paper, result, use, finding, approach`). Key = lowercased modifiers' **text** + head **lemma**, giving `"higher education"` and not `"high education"` |
| `extract_claims(doc, dep_matcher)` | DependencyMatcher patterns for active SVO (`improve, increase, enhance, reduce, decrease, predict, affect, outperform`), passive (`nsubjpass` + `agent`) and `associate … with` (`prep`/`pobj`). Negated if the verb has a `neg` child or a negating ancestor/determiner in the matrix clause ("no evidence that", "fail to"). Hedged if the verb has an `aux` in {may, might, could} or an ancestor verb lemma in {suggest, fear, claim, believe, hypothesize}. `confidence="low"` always |
| `aggregate_entities(docs_json)` | Corpus-level counts by `id`, entity × year, and entity co-occurrence (same abstract) → `entities_index.json` |
| `render_displacy_samples(docs, n=30)` | `displacy.render(..., style="ent"|"dep", page=False, jupyter=False, options={"colors": LABEL_COLORS, "compact": True})` → `displacy_samples.json` (HTML/SVG strings) |
| `evaluate_ner(gold_path, nlp)` | Build an `Example` per gold record, call `Scorer.score_spans(examples, "ents")`, write `ner_eval.json` with overall + per-label P/R/F |

### 4.5 Build integration

- Run `python build/run_spacy.py` in the Netlify build command before the static-site build.
- Cache the venv/model between builds if possible [UNVERIFIED Netlify cache specifics].
- Expected spaCy cost is under 1 min for 2,500 abstracts (section 2.11). `n_process=2` gave ~1.5× on 4 vCPUs.

---

## Evaluation plan

1. **Gold sample.** 60–100 real abstracts, stratified by year and source (OpenAlex/ERIC). Hold them out from pattern writing. Annotate the 7 custom labels plus ORG/GPE/PERSON with character offsets. Use two annotators on ≥20 abstracts and report agreement (span-level F1 between annotators, or Cohen's κ on token BIO tags).
2. **Systems compared.** (a) sm NER only, (b) ruler only (NER disabled), (c) ruler before NER, (d) ruler after NER + `overwrite_ents=True`, (e) optionally md.
3. **Metrics.** `Scorer.score_spans(examples, "ents")` gives P/R/F overall and per label. Exact span match is the default, so also report a lenient (overlap) match computed separately. Add a confusion table for label errors (GPT-4→PERSON etc.).
4. **Claims.** Hand-check 100 extracted claim triples for (i) correct subj/obj span, (ii) correct polarity, (iii) hedging/attribution. Report precision only; recall is hard to define.
5. **Concepts.** Check the top-100 concept keys for junk rate, i.e. pronouns, generic heads, lemma damage.
6. **Iterate.** Add patterns only from a development split, then re-score on the held-out test split.

---

## 5. Limitations and uncertainties

- Published accuracies are OntoNotes in-domain numbers. **No measured accuracy on academic abstracts exists here** beyond the 4-sentence circular demo.
- Throughput was measured on synthetic, template-generated abstracts in this container. Netlify build machines may differ, and run-to-run variance was about ±15%.
- md/lg/trf were **not installed or run**. Their numbers are from published meta only.
- The `Doc.similarity` behaviour without vectors in sm is from memory [UNVERIFIED wording].
- The Netlify build time limit and cache behaviour were not checked.
- Pyodide's reason for not packaging spaCy (issue #4095) was not read. The claim "not feasible" rests on the lock-file contents and the absence of wasm/pure wheels on PyPI.
- The EntityRuler patterns here are illustrative. Coverage of new AI product names (a fast-moving set) needs maintenance, and ambiguous names (Claude, Gemini, Copilot, Bard) cause false positives.
- Dependency claim extraction is brittle. It does not model causality, study quality, effect size, negation scope beyond simple cases, hedging or attribution.

---

## 6. Sources (verified 2026-12-03)

- spaCy English models page: https://spacy.io/models/en (details load dynamically from the meta files below)
- Model meta (performance, size, vectors, requirements):
  - https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_sm-3.8.0.json
  - https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_md-3.8.0.json
  - https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_lg-3.8.0.json
  - https://raw.githubusercontent.com/explosion/spacy-models/master/meta/en_core_web_trf-3.8.0.json
- Model wheels (sizes via HTTP Content-Length): https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl (and the `_md`, `_lg`, `_trf` equivalents)
- spaCy docs:
  - https://spacy.io/usage/processing-pipelines (n_process, disable/exclude)
  - https://spacy.io/api/entityruler (overwrite_ents, phrase_matcher_attr, validate, ent_id_sep)
  - https://spacy.io/usage/rule-based-matching (before/after "ner", pattern ids, DependencyMatcher)
  - https://spacy.io/usage/linguistic-features (senter vs parser, noun chunks)
  - https://spacy.io/usage/visualizers
  - https://spacy.io/api/top-level (displacy.render signature, `page` default False)
  - https://spacy.io/api/doc (Doc.noun_chunks)
  - https://spacy.io/api/language (Language.pipe, n_process, disable)
  - https://spacy.io/api/lemmatizer (mode rule/lookup, spacy-lookups-data)
  - https://spacy.io/api/scorer
  - https://spacy.io/api/dependencymatcher
  - https://spacy.io/api/phrasematcher
- spacy-curated-transformers on PyPI (torch requirement): https://pypi.org/pypi/spacy-curated-transformers/json
- spaCy on PyPI (wheel list, no wasm wheel): https://pypi.org/pypi/spacy/json
- Pyodide lock (stable 314.0.8): https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json, and https://cdn.jsdelivr.net/npm/pyodide/pyodide-lock.json (identical)
- Pyodide version: https://pypi.org/pypi/pyodide-py/json and https://cdn.jsdelivr.net/npm/pyodide/package.json
- Pyodide issue "Can you add spacy?": https://github.com/pyodide/pyodide/issues/4095 (closed; contents not read)
- OntoNotes 5 (LDC2013T19), cited in model meta: https://catalog.ldc.upenn.edu/LDC2013T19

---

## 7. Verified facts vs. recommendations

| Statement | Status | How verified |
|---|---|---|
| sm/md/lg/trf 3.8.0 sizes 12/31/382/436 MB; wheel bytes 12.8M/33.5M/400.7M/457.4M | Verified | meta JSON + HTTP Content-Length of GitHub release wheels |
| sm ents_F 0.8433, LAS 0.8992, UAS 0.9177, tag_acc 0.9729; trf ents_F 0.8993, LAS 0.9384 | Verified | meta JSON; sm also matches installed `nlp.meta` |
| No pos_acc published for these models | Verified | key list of `performance` in meta |
| Scores are on OntoNotes 5 (news/web), not academic text | Verified | meta `sources` |
| trf requires spacy-curated-transformers → torch | Verified | meta `requirements` + PyPI requires_dist |
| sm NER has the 18 OntoNotes labels | Verified | `nlp.get_pipe("ner").labels` |
| sm errors: ChatGPT missed, GPT-4→PERSON, AI→ORG/GPE, K-12→PRODUCT, Gemini→PERSON, Duolingo→LOC, EU AI Act missed | Verified (synthetic text) | ran en_core_web_sm 3.8.0 |
| `data→datum`, `higher education→high education`, Survey→VERB | Verified (synthetic text) | ran pipeline |
| EntityRuler before ner fixes targeted errors; after ner without overwrite does not | Verified | ran 3 configs |
| `id` in pattern → `ent_id_` | Verified | ran |
| Lemmatizer in rule mode; senter disabled by default | Verified | `lemmatizer.mode`, `nlp.disabled` |
| Parser sentence split beats senter and NLTK Punkt on abbreviation-heavy text | Verified on one synthetic paragraph | ran all three |
| `displacy.render(..., page=False, jupyter=False)` returns HTML/SVG string | Verified | docs + ran |
| sm full ≈ 63–77 docs/s (≈32–40 s per 2,500 abstracts) on 4 vCPU | Verified (this machine, synthetic data) | timed `nlp.pipe`, best of 4 |
| spacy, thinc, blis, murmurhash, cymem, preshed, srsly absent from Pyodide 314.0.8; nltk 3.9.4 present | Verified | parsed pyodide-lock.json |
| No wasm/pure-Python spaCy wheel on PyPI | Verified | PyPI JSON file list for 3.8.18 |
| Use sm; md only if vectors are needed | Recommendation | based on the table above |
| Ruler before ner, LOWER phrase patterns, `id` canonical keys | Recommendation | supported by experiment |
| JSON schema, function names, claim confidence="low" | Recommendation | design |
| Real-abstract NER performance of the ruler approach | **Unknown** | requires the Evaluation plan |
| Feasibility of a custom Pyodide build of spaCy | **Unverified** | not attempted |
