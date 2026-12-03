---
name: vader-evaluative-language
description: Apply NLTK VADER to EDUINTEL abstracts as an exploratory, sentence-level measure of evaluative tone, with its documented failure modes and UI wording. Use whenever code, charts, copy or reports touch sentiment, tone, polarity or VADER compound scores - in nlp/nltk_layer.py, the Pyodide browser box, evaluation, or the methodology page - and whenever someone proposes scoring whole abstracts, averaging tone into a corpus verdict, or reading positive tone as evidence that an AI intervention works. VADER is never evidence of effectiveness.
---

# VADER Evaluative-Language Analysis

## Purpose
Describe the *lexical evaluative tone* of sentences (how promotional or critical the wording is) as one exploratory facet, with caveats attached to every number. VADER measures word polarity from a microblog-tuned lexicon; it does not measure the direction, size or quality of a research finding.

## When to use / when not to
- Use: per-sentence tone distributions per record, tone comparisons between groups shown as distributions, the browser "Analyze Your Own Research" tone strip, evaluation of VADER against human tone labels (as a limitation).
- Never use for: whole-abstract scores, "does AI work" summaries, evidence profiles, ranking papers, gap detection, or any single evidence score.

## Procedure
1. **Segment first**: score spaCy parser sentences (build) or patched-punkt sentences (browser). The VADER authors' README advises decomposing longer texts into sentence-level analyses.
2. **Score** each sentence with `SentimentIntensityAnalyzer().polarity_scores(s)["compound"]` on original-case, unfiltered text (VADER uses capitals, punctuation, negators and "but").
3. **Label** with the README's typical thresholds: positive at or above 0.05, negative at or below -0.05, neutral between.
4. **Summarise as a distribution**: `n_sents`, share positive / negative, mean; never a single per-abstract verdict.
5. **Optional neutralised variant**: copy the lexicon, zero documented domain terms (`positive`, `negative`, `significant`, `integrity`), and report both variants with the edit list.
6. **Label in the UI** as "Evaluative tone (VADER, experimental)" with the caveat string; never "sentiment of the research".
7. **Evaluate as a limitation**: compare against human tone *and* finding-direction labels on ~200 sentences (confusion matrix, macro-F1, Spearman); expect poor agreement with finding direction.

## EDUINTEL conventions
- Function: `vader_tone(sents)` in `nlp/nltk_layer.py`; same function in `site/py/live_nltk.py`.
- Record JSON (`tone` block): `{"model": "vader-nltk", "unit": "sentence", "n_sents", "sent_compound": [...], "mean", "share_pos", "share_neg", "label_thresholds": [-0.05, 0.05], "caveat": "exploratory lexicon tone; not finding direction or effectiveness"}`.
- Build pins `nltk==3.9.4` so build and browser VADER are the same code (one sentence checked identical: -0.3412 in both).

## Tested code (nltk 3.9.2 venv)
```python
from nltk.sentiment.vader import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()
POS, NEG = 0.05, -0.05

def vader_tone(sentences, analyzer=sia):
    comp = [round(analyzer.polarity_scores(s)["compound"], 4) for s in sentences]
    n = len(comp)
    return {"model": "vader-nltk", "unit": "sentence", "n_sents": n, "sent_compound": comp,
            "mean": round(sum(comp) / n, 4) if n else None,
            "share_pos": round(sum(c >= POS for c in comp) / n, 3) if n else None,
            "share_neg": round(sum(c <= NEG for c in comp) / n, 3) if n else None,
            "label_thresholds": [NEG, POS],
            "caveat": "exploratory lexicon tone; not finding direction or effectiveness"}

sents = ["This study examines the use of large language models in higher education.",
         "The intervention significantly improved outcomes.",
         "No significant differences were found."]
print(vader_tone(sents))           # sent_compound [0.0, 0.4767, -0.1027]
print(round(sia.polarity_scores(" ".join(sents * 3))["compound"], 4))   # 0.7964: pooling inflates

neutral = SentimentIntensityAnalyzer()
neutral.lexicon = dict(neutral.lexicon)          # copy; never edit the shared lexicon
for w in ("positive", "negative", "significant", "integrity"):
    neutral.lexicon[w] = 0.0
s = "Results suggest a modest positive effect."
print(sia.polarity_scores(s)["compound"], neutral.polarity_scores(s)["compound"])   # 0.5574 0.0
```

## Quality checklist
- [ ] Unit is the sentence; no whole-abstract compound is computed or stored.
- [ ] Every displayed tone value carries the caveat and the thresholds.
- [ ] Tone never feeds the evidence profile, gap matrix, study-design labels or any score.
- [ ] Neutralised-lexicon edits (if used) are listed in `meta`.
- [ ] Evaluation reports n and agreement with human labels as a limitation, not as accuracy.

## Common pitfalls (measured on real or synthetic sentences, nltk 3.9.2)
- **Saturation on whole abstracts**: on 300 real OpenAlex abstracts the whole-text median compound was **0.9524**, 66% had |compound| above 0.9 and 272 of 300 were "positive". Sentence means dropped the median to 0.3114 but stayed ~89% positive.
- **Hedges ignored**: "Results suggest a modest positive effect." = 0.5574 (`suggest` and `modest` are not in the lexicon; `positive` = 2.6).
- **Null results read as negative**: "No significant differences were found." = -0.1027.
- **Statistical sign read as sentiment**: "significant negative correlation" -0.5574; "significant positive correlation between anxiety and dropout" +0.5719.
- **Good outcomes scored negative**: "The chatbot reduced cheating." -0.5574; "We found no evidence that the tool harmed learning." -0.6486.
- **Ethics warnings scored positive**: "ChatGPT may pose risks to academic integrity." +0.128 (`integrity` 1.6 outweighs `risks`).
- **"but" rule amplifies**: "No significant differences were found, but engagement increased." = 0.7543 (clause after "but" weighted 1.5x).
- Lexicon is microblog-attuned (7,502 entries); compound = score / sqrt(score^2 + 15) saturates fast.

## Who holds this skill
- Expert: Lex (`nltk-expert`).
- Working: Validation (`nlp-evaluator`), Evidence (`evidence-expert`), Pyodide (`pyodide-engineer`).

## References
- `docs/nltk-research.md` §2.9, §4.5, Evaluation plan item 2; `docs/evaluation-and-benchmarks.md` §2.1 (VADER not scored as accuracy); `docs/research-methodology.md` (no single evidence score).
- `knowledge/nltk-expert/` (when present).
- Hutto and Gilbert 2014, ICWSM: https://doi.org/10.1609/icwsm.v8i1.14550 · vaderSentiment README (thresholds, sentence-level guidance): https://github.com/cjhutto/vaderSentiment · NLTK VADER source: https://github.com/nltk/nltk/blob/develop/nltk/sentiment/vader.py · NLTK sentiment HOWTO: https://www.nltk.org/howto/sentiment.html (verified 2026-12-03 per `docs/nltk-research.md`).
