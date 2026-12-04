---
name: hedging-negation-analysis
description: Detect hedges, boosters and negation (with scope) in EDUINTEL abstract sentences using a documented Hyland-informed lexicon, spaCy POS and dependency filters at build time, and token-only matching in the browser. Use when building or reviewing the hedging/negation features in nlp/nltk_layer.py, nlp/lexicons/, nlp/classification/claims.py or the relation extractor, when tagging findings vs author interpretation, or when a sentence like no significant difference, may improve or not only is being mis-tagged.
---

# Hedging and Negation Analysis

## Purpose
Mark how strongly authors commit to a statement (hedges like *may*, *suggest*; boosters like *clearly*, *demonstrate*) and whether it is negated, so EDUINTEL can separate reported findings from author interpretation. NLTK ships **no hedging lexicon**, so the lexicon is ours and must be evaluated.

## When to use / when not to
- Use: sentence tags in `record_nlp.hedging` and `record_nlp.negation`; `negated`/`hedged` flags on extracted relations; finding/interpretation/limitation tagging; the browser box (approximate mode).
- Do not use the tags to judge study quality or to score evidence; a hedge is a rhetorical choice, not a weakness of the study.

## Procedure
1. **Load the lexicon** (`nlp/lexicons/eduintel-hedge-v1.json`, seeded from `lexicon-seed.json` in this skill directory). Every entry has `cue`, `match` (`lower`, `lemma`, `phrase`), `category`, `pos_required`, `notes`.
2. **Run on unfiltered, original-case sentences** (spaCy at build time). Match multiword phrases first, then single tokens by lemma or lowercase text.
3. **POS gate at build time**: e.g. `potential` only as ADJ, `may` only as AUX (excludes the month), `show` counted only with a finding complement. In the browser (no spaCy) match surface tokens and label results "approximate".
4. **Negation scope**: lowercase first; a negator opens scope; scope ends at `. : ; ! ? ,` and at `but`, `however`, `although`, `whereas`, `while`; skip "not only". At build time also use the spaCy `neg` dependency on verbs and matrix-clause negators ("no evidence that", "failed to").
5. **Output cues with offsets** (start/end characters) so the UI can highlight them and the evaluator can score them.
6. **Evaluate**: ~300 stratified sentences, two independent passes with Hyland-based guidelines, Cohen's kappa, precision per cue (prune low-precision cues) and recall on the sample, with and without POS gating.

## EDUINTEL conventions
- Functions in `nlp/nltk_layer.py`: `hedge_boost(sents, lexicon)` and `negation_spans(tokens)`; spaCy-dependent POS gating in `nlp/spacy_layer.py`.
- Record JSON: `"hedging": {"hedges": [{"sent": 2, "cue": "suggest", "pos": "VERB", "start": 8, "end": 15}], "boosters": [], "hedge_rate_per_sent": 0.14, "lexicon": "eduintel-hedge-v1"}`, `"negation": {"negated_evaluatives": [{"sent": 1, "cue": "not", "scope": ["significantly", "improve", "outcomes"]}]}`.
- Supporting file: [lexicon-seed.json](lexicon-seed.json), seed hedges, boosters, negators and scope terminators with a source note. It is a seed, not an evaluated resource.

## Tested code (spaCy 3.8.18 + en_core_web_sm 3.8.0, nltk 3.9.2)
```python
import json, re, spacy
from pathlib import Path
from nltk.tokenize import word_tokenize

LEX = json.loads(Path(".claude/skills/hedging-negation-analysis/lexicon-seed.json").read_text())
nlp = spacy.load("en_core_web_sm", disable=["ner"])

def find_cues(doc, entries, kind):
    by_lemma = {e["cue"]: e for e in entries if e["match"] == "lemma"}
    by_lower = {e["cue"]: e for e in entries if e["match"] == "lower"}
    phrases = [(e["cue"].split(), e) for e in entries if e["match"] == "phrase"]
    low, out = [t.lower_ for t in doc], []
    for words, e in phrases:
        for i in range(len(low) - len(words) + 1):
            if low[i:i + len(words)] == words:
                last = doc[i + len(words) - 1]
                out.append({"cue": e["cue"], "type": kind, "start": doc[i].idx,
                            "end": last.idx + len(last), "pos": None})
    for t in doc:
        e = by_lemma.get(t.lemma_.lower()) or by_lower.get(t.lower_)
        if e and (not e["pos_required"] or t.pos_ in e["pos_required"]):
            out.append({"cue": e["cue"], "type": kind, "start": t.idx,
                        "end": t.idx + len(t), "pos": t.pos_})
    return sorted(out, key=lambda c: c["start"])

for s in ["Results suggest that AI tutors may improve writing to some extent.",
          "We explore the potential of AI in May 2023.",            # noun 'potential', month 'May'
          "These findings clearly demonstrate potential benefits."]:
    doc = nlp(s)
    print([c["cue"] for c in find_cues(doc, LEX["hedges"], "hedge") + find_cues(doc, LEX["boosters"], "booster")])

NEGATORS = {e["cue"] for e in LEX["negators"]}
SCOPE_END = re.compile(r"^(?:[.:;!?,]|but|however|although|whereas|while)$")

def negation_spans(tokens):
    low, spans, i = [t.lower() for t in tokens], [], 0
    while i < len(low):
        if low[i] in NEGATORS and not (low[i] == "not" and i + 1 < len(low) and low[i + 1] == "only"):
            j = i + 1
            while j < len(low) and not SCOPE_END.match(low[j]):
                j += 1
            spans.append({"cue": low[i], "cue_index": i, "scope": tokens[i + 1:j]})
            i = j
        else:
            i += 1
    return spans

print(negation_spans(word_tokenize("No significant differences were found, but engagement increased.")))
print(negation_spans(word_tokenize("Not only did the tool help, it didn't harm learning.")))
```
Outputs: `['suggest', 'may', 'to some extent']`, `[]`, `['potential', 'clearly', 'demonstrate']` (hedges listed before boosters); scope `['significant', 'differences', 'were', 'found']`; only the `n't` span in the last sentence. Run from the repository root (the lexicon path is relative).

## Quality checklist
- [ ] Every cue in the lexicon has a category, POS rule and a note on known false positives.
- [ ] Negators and hedges are never removed by preprocessing before this step.
- [ ] Browser output is labelled approximate (no POS gating).
- [ ] Per-cue precision measured on held-out sentences; cues below the agreed precision are pruned or demoted, and the before/after numbers are reported.
- [ ] Hedge tags are displayed as wording features, never as quality judgements.

## Common pitfalls
- **`potential`** was the most frequent hedge candidate (62 hits in 2,311 sentences) but mostly the noun "the potential of AI": gate to ADJ or drop. **`show`** is often neutral reporting ("we show how").
- NLTK `mark_negation` is **case-sensitive** (sentence-initial "No" not marked) and **does not end scope at commas**, so "..., but engagement increased" gets `_NEG` tags; lowercase and use the scope rules above.
- "Not only" is additive, not negation.
- VADER's own negation (3-token look-back, scalar -0.74) is a different mechanism; do not reuse it as the negation feature.
- spaCy's verb `neg` child misses matrix-clause negation: "We found no evidence that ChatGPT improved learning" needs an ancestor check.
- `may` in a methods sentence ("participants may withdraw") is not a hedge on a claim.
- The seed lists are inspired by Hyland's categories; they are not Hyland's published inventory.

## Who holds this skill
- Expert: Lex (`nltk-expert`).
- Working: Syntax (`spacy-expert`), Evidence (`evidence-expert`), Validation (`nlp-evaluator`).

## References
- `docs/nltk-research.md` §2.10, §2.11, §4.6, Evaluation plan item 1; `docs/spacy-research.md` §2.8; `docs/advanced-nlp-methods.md` §2.10; `docs/research-methodology.md` (claim-layer tags).
- `knowledge/nltk-expert/`, `knowledge/evidence-expert/` (when present).
- Hyland 1996: https://doi.org/10.1093/applin/17.4.433 · Hyland 1998 (book): https://doi.org/10.1075/pbns.54 · Hyland 1998 (Text): https://doi.org/10.1515/text.1.1998.18.3.349 · NLTK `mark_negation`: https://github.com/nltk/nltk/blob/develop/nltk/sentiment/util.py · spaCy dependency labels: https://spacy.io/usage/linguistic-features#dependency-parse (verified 2026-12-03 per the docs above).
