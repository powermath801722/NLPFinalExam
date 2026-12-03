---
name: nltk-lexical-analysis
description: Run EDUINTEL's NLTK lexical layer on academic abstracts - punkt_tab sentence and word tokenisation, NLTK stopwords with a negation-safe domain extension, FreqDist and ConditionalFreqDist by year, bigram and trigram collocation finders, KWIC concordances, and lexical diversity (TTR, MATTR, MTLD). Use when writing or reviewing nlp/nltk_layer.py, the browser copy in site/py/live_nltk.py, NLTK data setup (NLTK_DATA, punkt_tab), or when NLTK output looks wrong on abbreviations like et al. or e.g.
---

# NLTK Lexical Analysis

## Purpose
Provide the lexical and statistical NLTK functions that run identically at build time (`nltk==3.9.4`) and in the browser (Pyodide 314.0.8 ships nltk 3.9.4), returning JSON-serialisable data.

## When to use / when not to
- Use: tokenisation for negation/VADER/hedging, frequency tables, collocations, KWIC, lexical diversity, NLTK data provisioning.
- Do not use NLTK for: build-time sentence offsets, lemmas or POS (spaCy owns them; see `spacy-pipeline-engineering`), entity recognition, or anything needing a network download in the browser.

## Procedure
1. **Data**: set `NLTK_DATA` (build) or `nltk.data.path.insert(0, "/nltk_data")` (browser). Needed packages: `punkt_tab` (English only for the browser), `stopwords`, `vader_lexicon`. Never `nltk.download()` in Pyodide; at build time download into a project dir and verify SHA256 checksums, because NLTK data packages are not versioned with the library.
2. **Sentences**: at build time take spaCy parser sentence offsets from the spaCy layer. Where NLTK must split (browser box), use `PunktTokenizer("english")` with an abbreviation patch (below).
3. **Tokens**: `word_tokenize` for anything negation-sensitive; keep a lowercased copy separately.
4. **Stoplists**: load `nlp/lexicons/stoplists-v1.json` (`base` minus negators, `domain`, `query`); apply per task.
5. **Frequencies**: `FreqDist` / `ConditionalFreqDist`, always normalised by `N()`; report document frequency too.
6. **Collocations**: `BigramCollocationFinder.from_documents`, filters, LLR ranking (details in `statistical-text-analysis`).
7. **KWIC**: `nltk.Text(tokens).concordance_list(term, width=80, lines=20)` (returns objects); `concordance()` only prints.
8. **Lexical diversity**: report `n_tokens` with TTR, MATTR (window 50) and MTLD (threshold 0.72); TTR alone is length-biased. NLTK has no MATTR/MTLD functions; ours are hand-written and must be validated against a reference tool.

## EDUINTEL conventions
- Module `nlp/nltk_layer.py`: `setup_nltk_data(data_dir)`, `tokenize_record(text)`, `build_stoplists()`, `term_freqs(records, by="year")`, `collocations(records, n=2, measure="likelihood_ratio", min_freq=5, min_docs=3, top_k=50)`, `lexical_diversity(tokens)`, `kwic(term, tokens, width=80, lines=20)`.
- Per-record JSON (`record_nlp`): `{"id", "n_tokens", "n_sents", "lexdiv": {"ttr", "mattr50", "mtld"}, ...}`; meta records `nltk` version and data checksums.
- Pure functions, no network, no global state other than loaded resources.

## Tested code (nltk 3.9.2 venv; same API in 3.9.4)
```python
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.tokenize.punkt import PunktTokenizer
from nltk.probability import ConditionalFreqDist
from nltk.corpus import stopwords

text = ("Large language models (LLMs), e.g. ChatGPT-4o, were used in K-12 settings. "
        "Results et al. 2023 showed gains vs. baseline. AI-based tutors didn't help.")
print(len(sent_tokenize(text)))        # 5: false splits after "e.g." and "et al."

tok = PunktTokenizer("english")
tok._params.abbrev_types.update({"e.g", "i.e", "al", "vs", "cf"})   # private attribute: pin and test
print(len(tok.tokenize(text)))         # 3, all correct on this example

stop = set(stopwords.words("english"))
docs = [("2022", "intelligent tutoring systems support learning"),
        ("2023", "chatgpt and generative ai support writing"),
        ("2023", "generative ai raises integrity concerns")]
cfd = ConditionalFreqDist((y, w) for y, t in docs for w in word_tokenize(t.lower())
                          if w.isalpha() and w not in stop)
for y in sorted(cfd.conditions()):
    print(y, cfd[y].N(), round(1000 * cfd[y]["generative"] / cfd[y].N(), 1))   # per 1,000 tokens

t = nltk.Text(word_tokenize("Ethical concerns remain . Ethical use of AI matters ."))
print([(c.left_print, c.query, c.right_print) for c in t.concordance_list("ethical", width=40, lines=5)])

def mattr(tokens, window=50):
    """Moving-average TTR (Covington and McFall 2010); plain TTR if shorter than window."""
    if len(tokens) < window:
        return len(set(tokens)) / len(tokens) if tokens else None
    vals = [len(set(tokens[i:i + window])) / window for i in range(len(tokens) - window + 1)]
    return sum(vals) / len(vals)
print(round(mattr("a b c a b c d e f g".split(), window=5), 3))   # 0.833
```
The abbreviation patch uses the private `_params` attribute of `PunktTokenizer`; it worked on nltk 3.9.2 here, so pin `nltk==3.9.4`, keep a unit test for it, and re-check on upgrade.

## Quality checklist
- [ ] Same function produces the same JSON in the build and in Pyodide (parity test on fixed abstracts).
- [ ] `nltk.__version__` and data checksums stored in output `meta`.
- [ ] No stopword removal before negation/hedging/VADER; `not`, `no`, `nor`, `never`, `against` kept.
- [ ] Frequencies normalised; collocations filtered by token and document frequency.
- [ ] Lexical diversity always reported with `n_tokens`; records with 0 tokens handled (return `None`).

## Common pitfalls
- **punkt splits after "et al." and "e.g."** (measured); "vs." was fine. Without a patch, sentence counts and per-sentence scores include fragments. spaCy's parser split the same kind of paragraph correctly.
- The NLTK stopword list (198 words) **contains `not`, `no` and `against`**.
- `word_tokenize` keeps `ChatGPT-4o`, `K-12`, `1,245` whole and splits `didn't` into `did` + `n't`; `RegexpTokenizer` produces `didn`.
- TTR falls with length (0.84 at 50 tokens, 0.155 at 20,000; r = -0.399 with abstract length); MATTR (r = 0.083) and MTLD (r = 0.087) are far less length-dependent.
- `WordNetLemmatizer` defaults to nouns (`studying` stays `studying`); Porter produces non-words (`studi`, `gener`). Use spaCy lemmas at build time.
- NLTK 3.10.x adds data-root and proxy restrictions (`/tmp` is not a data root; proxied downloads refused unless `NLTK_ALLOW_PROXIED_URLOPEN=1`); re-test before upgrading from 3.9.4.
- Pyodide's nltk lacks `joblib`, `click`, `tqdm`; tokenizers, stopwords, VADER and collocations still worked, other modules may not.

## Who holds this skill
- Expert: Lex (`nltk-expert`).
- Working: Pyodide (`pyodide-engineer`), Validation (`nlp-evaluator`).

## References
- `docs/nltk-research.md` §2.1–2.8, §2.12–2.13, §4.1–4.3, §4.7; `docs/spacy-research.md` §2.9 (sentence segmentation comparison).
- `knowledge/nltk-expert/` (when present).
- NLTK data: https://www.nltk.org/data.html · Punkt API: https://www.nltk.org/api/nltk.tokenize.punkt.html · collocations HOWTO: https://www.nltk.org/howto/collocations.html · ChangeLog: https://github.com/nltk/nltk/blob/develop/ChangeLog · Covington and McFall 2010: https://doi.org/10.1080/09296171003643098 · McCarthy and Jarvis 2010: https://doi.org/10.3758/BRM.42.2.381 (verified 2026-12-03 per the docs above).
