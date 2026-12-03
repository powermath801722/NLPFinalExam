# Automated classification errors, how to communicate them, and explainability

Verified: 2026-12-03 (ACM Code 1.3, 1.4 and 2.5; UNESCO 2021 principles; OpenAlex `study_designs` documentation)

## Errors are certain; their size is unknown until measured

EDUINTEL tags records and sentences automatically: dimension, study design, claim role, hedging, causal wording, population, and entities from the EntityRuler and NER. Every one of these taggers **will** be wrong on some share of the records.

Even curated providers state their limits. OpenAlex's own `study_designs` tagger is documented as held to at least 99% precision for RCTs and 95% for the other designs. It is tagged automatically, and an empty list "never" means "not a study". EDUINTEL's rule-based labels have no such guarantee until the held-out benchmark (60–100 abstracts; P/R/F1, kappa) has been run.

**Errors are not neutral:**

- A false "causal wording" flag publicly implies that named authors over-claimed.
- A false "RCT" label inflates the apparent rigour of a field.
- ACM 2.5: "Extraordinary care should be taken to identify and mitigate potential risks in machine learning systems."
- ACM 1.4: "Fairness requires that even careful decision processes provide some avenue for redress of grievances."

## Communicating errors

1. **Publish the measured quality** per class: precision, recall, F1, the confusion matrix, inter-annotator kappa and the benchmark size. Show it next to the labels, not only in a report.
2. **Say who labelled the gold set.** AI-assisted labels are disclosed and never called human gold.
3. **Abstain rather than guess.** "Unclassified" is a valid output. Report its rate.
4. **Phrase flags about text, not people.** Say "causal verb detected in sentence 3; design cues suggest non-experimental". Do not say "authors over-claim".
5. **Give a redress route:** a "Report a misclassification" link (mailto or issue tracker, so the site collects no text). Corrections go into the next snapshot's label overrides with a changelog.
6. **Never rank papers or authors** by labels.
7. **Propagate uncertainty into aggregates.** A count of "RCT-tagged records" carries the classifier's precision and a note that recall is below 1.

## Explainability: every output must be inspectable down to text

The UNESCO Recommendation (2021) names "Transparency and explainability" among its ten principles, and says the appropriate level "should be appropriate to the context". For EDUINTEL, the context is research interpretation by non-specialists, so the bar is high:

| Output | Explanation shown |
|---|---|
| Rule-based label | The rule ID that fired and the highlighted cue span (e.g. `DESIGN_RCT_EXPLICIT: "randomly assigned"`), with character offsets. |
| EntityRuler match | The pattern's canonical `id` and label. In-browser results carry the note "spaCy patterns applied in-browser by a JS matcher — not the spaCy model". |
| NER entity (`en_core_web_sm`) | The model name and version, with a caveat that statistical NER makes errors. |
| Topic (NMF) | Top terms plus representative abstracts. "Topics are statistical word groupings named by the team." |
| Distinctive term (TF-IDF) | Term frequency in the group vs the corpus. |
| Tone (VADER) | The compound score and the words that drove it. Exploratory, sentence-level only. |
| Aggregate count | Clickable list of the underlying records. |

**Explainability supports honesty (ACM 1.3).** If a label cannot be explained by a visible cue, it should not be shown as a fact.

## How this applies to EDUINTEL

- **`nlp/classification/`:** every classifier returns `label`, `rule_id`/`pattern_id`, `spans` (offsets) and `confidence` or `abstained`.
- **`nlp/evaluation/`:** writes per-class metrics to `site/data/evaluation.json`, which the UI shows next to the corresponding labels.
- **Front end:** label badges open an "Why this label?" panel with the evidence spans. The report link is on every record card.
- **Ethics review:** reject any UI element that shows a label without a reachable explanation or without its measured quality.

## Sources

- ACM Code of Ethics and Professional Conduct (2018): https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
- UNESCO, Recommendation on the Ethics of AI (overview page): https://www.unesco.org/en/artificial-intelligence/recommendation-ethics (Verified: 2026-12-03)
- OpenAlex, Works attributes (`study_designs`): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
