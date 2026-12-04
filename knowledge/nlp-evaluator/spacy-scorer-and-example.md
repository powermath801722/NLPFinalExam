# spaCy `Example` and `Scorer`: span-level P/R/F1 for entities

Owner: `nlp-evaluator` (Validation). Verified: 2026-12-03. spaCy 3.8.18 in `.venv`. Signatures checked with `inspect`; the snippet was run on SYNTHETIC sentences.

## `Example`

- An `Example` pairs a **predicted** `Doc` (`example.predicted`, alias `x`) with a **reference** `Doc` (`example.reference`, alias `y`).
- It holds an `Alignment` between their tokenisations (spacy.io/api/example).
- `Example.from_dict(predicted, example_dict)` builds the reference from a dict in the training format. For entities: `{"entities": [(start_char, end_char, label), ...]}`.
- Gold spans are **character offsets**, and they **must fall on token boundaries** of the reference doc built from the text.
- Measured (2026-12-04): gold `(0, 7, "AI_SYSTEM")` on "ChatGPT-4o helped." raised `UserWarning [W030] Some entities could not be aligned`. The reference doc then had **no** entity; the token was marked missing (`ent_iob_ == ''`). A misaligned gold span therefore silently drops out of recall.
- Turn W030 into an error in the evaluation script (`warnings.simplefilter("error")` around `from_dict`), and fix the gold offsets with `spacy.training.offsets_to_biluo_tags`.

## `Scorer.score_spans`

Signature (3.8.18):

```python
Scorer.score_spans(examples, attr, *, getter=getattr, has_annotation=None,
                   labeled=True, allow_overlap=False, **cfg) -> Dict[str, Any]
```

From the docs:
- It "Returns PRF scores for labeled or unlabeled spans".
- Keys are `{attr}_p`, `{attr}_r`, `{attr}_f`, and per-type scores under `{attr}_per_type`.
- `labeled=False` treats spans as equal "if their start and end match, irrespective of their label".
- `has_annotation(doc)` lets docs without annotation be "skipped for scoring purposes".
- `allow_overlap=False` lets the alignment resolve conflicts.

Matching is **exact span match**. A prediction of "tutoring system" against gold "intelligent tutoring system" is one FP plus one FN.

`get_ner_prf(examples)` computes "micro-PRF and per-entity PRF scores". `Scorer.score_cats` gives micro and macro P/R/F and AUC for `Doc.cats`.

## Measured example

```python
import spacy
from spacy.training import Example
from spacy.scorer import Scorer
nlp = spacy.blank("en")
ruler = nlp.add_pipe("entity_ruler", config={"phrase_matcher_attr": "LOWER"})
ruler.add_patterns([
  {"label": "AI_SYSTEM", "pattern": "chatgpt", "id": "chatgpt"},
  {"label": "AI_SYSTEM", "pattern": [{"LOWER": "intelligent"}, {"LOWER": "tutoring"}, {"LOWER": "system"}]},
  {"label": "POPULATION", "pattern": "undergraduate students"}])
gold = [("ChatGPT feedback helped undergraduate students.", [(0, 7, "AI_SYSTEM"), (24, 46, "POPULATION")]),
        ("An intelligent tutoring system was tested with K-12 learners.", [(3, 30, "AI_SYSTEM"), (47, 60, "POPULATION")])]
examples = [Example.from_dict(nlp(t), {"entities": e}) for t, e in gold]
s = Scorer.score_spans(examples, "ents")
# ents_p 1.0, ents_r 0.75, ents_f 0.857
# ents_per_type: POPULATION p 1.0 r 0.5 f 0.667 ; AI_SYSTEM p 1.0 r 1.0 f 1.0
Scorer.score_spans(examples, "ents", labeled=False)["ents_f"]   # 0.857
```

"K-12 learners" had no pattern, so POPULATION recall is 0.5.

**These numbers are circular by construction.** The patterns were written for these sentences. They prove that the code path works, not that the system performs well. The same warning applies to `docs/spacy-research.md` §2.13.

## Things the scorer does not give you

1. **n per label.** Compute support (gold count) and predicted count yourself and report them next to every P/R/F. Per-type dicts contain only `p`, `r`, `f`.
2. **Lenient (overlap) matching.** Compute it separately (any character overlap with the same label) and report it next to the exact match. Never replace exact match with it.
3. **Label-confusion tables** (for example GPT-4 → PERSON). Build them by pairing predicted and gold spans with identical offsets but different labels.
4. **Confidence intervals.** Use a document-level bootstrap (see `bootstrap-confidence-intervals.md`).
5. Labels absent from both gold and prediction do not appear in `ents_per_type`. A missing key is not 0.

## How this applies to EDUINTEL

- `nlp/evaluation/score_entities.py` loads gold JSONL (character offsets) from `data/annotations/`, runs the **production** pipeline (`en_core_web_sm` + EntityRuler before `ner`) on the text, builds `Example.from_dict` objects, and calls `Scorer.score_spans(examples, "ents")`.
- It writes overall and per-label P/R/F with support, exact and lenient match, the label-confusion table, and up to 20 FP/FN examples per label to `site/data/evaluation.json`.
- Custom labels (AI_SYSTEM, EDU_TECH, RESEARCH_METHOD, LEARNING_OUTCOME, POPULATION, POLICY_FRAMEWORK, DATASET) and standard OntoNotes labels are reported separately.
- Published OntoNotes accuracy for `en_core_web_sm` is never quoted as our accuracy.
- The browser JS matcher is scored separately on the same benchmark, because it is a different system.

## Sources (Verified: 2026-12-03)

- spaCy `Scorer` API: https://spacy.io/api/scorer
- spaCy `Example` API: https://spacy.io/api/example
- spaCy training data format (entities as character offsets): https://spacy.io/usage/training
- Measurement: `kb/exp/ev.py` (venv, spaCy 3.8.18); see also `docs/spacy-research.md` §2.13 and `docs/evaluation-and-benchmarks.md`.
