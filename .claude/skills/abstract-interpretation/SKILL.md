---
name: abstract-interpretation
description: Read AI-in-education abstracts critically and decompose them into objective, design, sample and setting, reported results, author interpretation, limitations and recommendations or future work - separating what was found from what authors claim it means. Use when writing or validating EDUINTEL's sentence-level claim tagging (finding / interpretation / limitation / future work / background), annotating gold abstracts, writing record-card summaries, or explaining why a quoted sentence is labelled interpretation rather than finding.
---

# Abstract Interpretation

## Purpose

Abstracts are compressed and promotional. A sentence like "This suggests AI tutors can transform learning" is the authors' interpretation, not a result. EDUINTEL's core principle is to keep reported findings, interpretations and limitations apart, attribute each to its source, and never upgrade an interpretation into "a finding".

## When to use / when not to

Use it when:
- designing or reviewing claim/limitation/future-work rules in `nlp/classification/claims.py` and the cue lexicons;
- labelling sentence roles in `data/annotations/dev/`, or as a second independent pass on the benchmark (spec authors are never the sole benchmark annotator, ADR-0004);
- writing or reviewing record cards, conflict views and quote selections;
- a reviewer asks why a sentence is tagged as it is.

Do not use it for:
- the design label (see `study-design-classification`);
- deciding what the evidence adds up to (see `evidence-appraisal`).

## Procedure

1. **Split into sentences** (NLTK punkt_tab / spaCy sentencizer) and keep character offsets. OpenAlex abstracts are reconstructed from inverted indexes and may lose punctuation spacing; check sentence boundaries.
2. **Use structure when present.** Structured abstracts (BACKGROUND, METHODS, RESULTS, CONCLUSIONS) give strong role cues; record whether the abstract is structured, since this changes cue detectability.
3. **Assign one rhetorical role per sentence:**
   - `background`: context, prior work ("AI is increasingly used…");
   - `objective`: aim or question ("This study examines…");
   - `method`: design, sample, setting, instruments ("A quasi-experiment with 120 undergraduates…");
   - `finding`: reported results ("results showed", "we found", "was significantly higher", "outperformed", numbers and test statistics);
   - `interpretation`: meaning the authors draw ("suggests", "implies", "may", "could", "indicates that … can", "has the potential to");
   - `limitation`: ("limitation", "small sample", "generalizab*", "caution");
   - `future_work`: ("future research", "further studies", "should examine");
   - `recommendation`: practice or policy advice ("teachers should", "institutions need to").
4. **Tag orthogonal features** on each sentence: verb class (`causal` "improved, increased, led to, effect of … on" / `associational` "associated with, correlated, predicted" / `descriptive`), hedges (may, might, could, suggest, appear, possibly, likely), boosters (clearly, demonstrate, prove, significantly), negation (spaCy `neg` + NLTK list) and its scope.
5. **Extract the sample** with its unit: "N = 120", "35 teachers", "12 schools", "1,200 essays". Never sum across studies; record `not stated` when absent.
6. **Separate result from claim.** If one sentence holds both ("Scores rose, suggesting AI improves learning"), tag the role by the main clause and store both cue sets; the UI shows the quote with both badges.
7. **Cross-check with design.** A `causal` verb in a finding or interpretation sentence of a non-experimental record raises "causal wording in a non-experimental design" — a cue for the reader about the text, not a verdict on the authors.
8. **Note absences** carefully: "no limitation sentence detected" is a reporting cue, not evidence of a sound study.
9. **Evaluate** on a labelled sentence sample (about 300 sentences): per-role precision/recall, with AI-assisted labels disclosed.

## EDUINTEL conventions

Sentence annotation shape:

```json
{"record_id": "edu:3f2a9c", "sent": 4, "start": 512, "end": 640,
 "text_ref": "offsets only; text is read from the record",
 "role": "interpretation", "role_cues": ["suggests"],
 "verb_class": "causal", "verb_cues": ["improves"],
 "hedges": ["suggests", "may"], "boosters": [], "negated": false,
 "flags": ["causal_wording_non_experimental"], "rules_version": "claims v1.0"}
```

- UI wording: "reported finding (authors' words)", "authors' interpretation", "limitation stated by the authors". Never "finding" alone for an interpretation; never "EDUINTEL found".
- Quotes are verbatim, in quotation styling, with citation and link; EDUINTEL labels are badges, visually separate.
- Directions for the evidence profile come only from `finding` sentences: positive / mixed / null / negative / not stated.

## Quality checklist

- [ ] Every sentence has exactly one role; features are independent of role.
- [ ] Hedges and negations are preserved before tagging (no stopword stripping of "not", "may").
- [ ] Sample sizes carry units and are never aggregated.
- [ ] Interpretations never appear under a "Findings" heading.
- [ ] Causal-wording flags are phrased about text features.
- [ ] Gold-sample metrics published or "not yet evaluated" shown.

## Common pitfalls

- "may" in a methods sentence ("students may choose…") treated as a hedge on a claim.
- "significant" read as practical importance.
- Promotional conclusion sentences treated as results.
- Negative words describing good outcomes ("reduced anxiety") read as negative findings.
- Selecting the most striking sentence as "the" finding of the paper.

## Who holds this skill

- ★ Expert: **Scholar** (`academic-research`).
- ○ Working: **Evidence** (`evidence-expert`), **Method** (`methodology-expert`).

## References

- `docs/project-overview.md` §2 (finding vs interpretation vs limitation table)
- `docs/advanced-nlp-methods.md` §2.10 (claim and evidence extraction cues)
- `docs/research-methodology.md` §2.9 (correlation vs causation), §2.10 (sample size), §3.3, §4.2
- `docs/nltk-research.md` (hedging, negation, VADER limits)
- `knowledge/academic-research/`, `knowledge/evidence-expert/`, `knowledge/nltk-expert/`
- Hyland K (1998) *Hedging in Scientific Research Articles*: https://doi.org/10.1075/pbns.54
- spaCy dependency parsing (neg relation): https://spacy.io/usage/linguistic-features#dependency-parse
