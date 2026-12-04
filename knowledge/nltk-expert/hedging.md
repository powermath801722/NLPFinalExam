# Hedging, boosting and negation: theory (Hyland) and an NLTK-based detector

Owner: `nltk-expert`. Verified: 2026-12-03. NLTK 3.9.2 in `.venv`.

## Theory (citations verified via Crossref and OpenAlex)

**Hyland, K. (1996). Writing without conviction? Hedging in science research articles.** *Applied Linguistics* 17(4), 433–454. DOI 10.1093/applin/17.4.433.
- Abstract (OpenAlex): hedges let writers express claims "with precision, caution, and diplomatic deference to the views of colleagues".
- The study is a contextual analysis of 26 molecular-biology articles.
- It argues hedging cannot be understood in isolation from social and institutional contexts, and proposes a pragmatic framework.

**Hyland, K. (1998). *Hedging in Scientific Research Articles*.** John Benjamins, Pragmatics & Beyond New Series 54. DOI 10.1075/pbns.54.
- Book-length treatment. Only the metadata was verified; the contents were not read.

**Hyland, K. (1998). Boosting, hedging and the negotiation of academic knowledge.** *Text* 18(3). DOI 10.1515/text.1.1998.18.3.349.
- Corpus of 56 research papers from eight disciplines, plus interviews.
- The abstract reports "the importance of hedges and boosters in academic writing and their wide disciplinary variability".
- Page range not verified (missing from Crossref and OpenAlex).

Working definitions for EDUINTEL (our paraphrase, not Hyland's inventory):
- **Hedge**: withholds full commitment to a proposition (*may, might, could, suggest, appear, likely, possibly, to some extent*).
- **Booster**: expresses certainty (*clearly, demonstrate, show, confirm, undoubtedly*).

We did **not** reproduce Hyland's published word lists. Our seed lists are "Hyland-informed".

## NLTK has no hedging resource

- Nothing in NLTK's data index or the APIs we used provides a hedge or uncertainty lexicon. This is an absence claim, limited to what we checked (`docs/nltk-research.md` §2.11).
- VADER has dampeners (`B_DECR` items such as "kind of", "sort of"), but they **scale sentiment** and do not flag epistemic stance.
- VADER ignores hedges in practice: "Results suggest a modest positive effect." scores 0.5574 (see `vader.md`).

## A token-level detector (prototype)

```python
from nltk.tokenize import word_tokenize
HEDGES = {"may", "might", "could", "suggest", "suggests", "appear", "appears",
          "likely", "possibly", "perhaps", "potentially", "indicate", "indicates"}
BOOSTERS = {"clearly", "demonstrate", "demonstrates", "show", "shows", "showed",
            "confirm", "confirms", "significantly", "undoubtedly"}
def hedge_boost(sentence):
    toks = [t.lower() for t in word_tokenize(sentence)]
    return ({"hedges": [t for t in toks if t in HEDGES],
             "boosters": [t for t in toks if t in BOOSTERS]})
hedge_boost("Results suggest that AI tutors may improve outcomes.")
# {'hedges': ['suggest', 'may'], 'boosters': []}
```

Measured precision problems on 2,311 real sentences (`docs/nltk-research.md` §2.11; 27 hedge and 20 booster seeds):
- 7.4% of sentences had ≥ 1 hedge; 5.0% had ≥ 1 booster.
- `potential` was the top hedge, but is mostly the noun ("the potential of AI").
- `show` is often neutral reporting ("we show how…").
- Sentence-initial "May" could be the month.
- **Conclusion: token matching over-counts. The build needs POS and dependency filters (spaCy). The browser version must be labelled approximate.**

## Negation (NLTK `mark_negation`)

`nltk.sentiment.util.mark_negation(document, double_neg_flip=False, shallow=False)` appends `_NEG` to tokens after a negator, up to clause punctuation `[.:;!?]`. Measured quirks (`docs/nltk-research.md` §2.10):
- case-sensitive: "No significant…" with a capital N is not marked
- commas and "but" do not end scope
- "Not only…" with a capital N is not marked (and "not only" is not a negation anyway)

Lower-case first, end scope at commas and contrastive connectives, and whitelist "not only".

## Design for `nlp/lexicons/eduintel-hedge-v1.json`

```json
{"version": "eduintel-hedge-v1",
 "entries": [
  {"cue": "may", "type": "hedge", "pos_required": ["AUX"], "notes": "exclude sentence-initial month"},
  {"cue": "potential", "type": "hedge", "pos_required": ["ADJ"], "notes": "noun use excluded"},
  {"cue": "show", "type": "booster", "pos_required": ["VERB"], "notes": "only with finding complement"},
  {"cue": "to some extent", "type": "hedge", "pattern": ["to", "some", "extent"]}]}
```

## How this applies to EDUINTEL

- **Build**: spaCy POS and dependencies filter cues. Output per sentence goes to `record_nlp/<id>.json` (`hedging.hedges[]` with `sent`, `cue`, `pos`; `hedge_rate_per_sent`).
- **Browser**: token-only matching with the same JSON lexicon, labelled "approximate (no POS filtering)".
- Hedging is reported as **author stance**, separate from findings. It is never folded into VADER tone or any evidence score.
- `nlp-evaluator`: on about 300 held-out sentences, two annotators label hedge/booster/none with a Hyland-based guideline. Report κ and per-cue precision, with and without POS filters. Prune cues with low precision.

## Sources (Verified: 2026-12-03)

- Hyland 1996: https://doi.org/10.1093/applin/17.4.433 (Crossref: vol 17(4), pp. 433–454; OpenAlex abstract read)
- Hyland 1998 book: https://doi.org/10.1075/pbns.54 (Crossref metadata only)
- Hyland 1998 *Text*: https://doi.org/10.1515/text.1.1998.18.3.349 (Crossref + OpenAlex abstract; pages unverified)
- NLTK sentiment HOWTO (`mark_negation`): https://www.nltk.org/howto/sentiment.html
- NLTK VADER source (`B_DECR`): https://github.com/nltk/nltk/blob/develop/nltk/sentiment/vader.py
- Measured prototype figures: `docs/nltk-research.md` §2.10–2.11.
