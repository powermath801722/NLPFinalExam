# Lexical diversity: TTR, MATTR, MTLD

Owner: `nltk-expert`. Verified: 2026-12-03. NLTK 3.9.2 has **no** MATTR or MTLD function in the APIs we used (`docs/nltk-research.md` §2.7). The code below is ours and runs in `.venv`.

## Definitions and citations (verified via Crossref / OpenAlex)

**TTR**
- Types ÷ tokens. The NLTK Book (ch. 1) defines `lexical_diversity(text)` as `len(set(text)) / len(text)`.
- The Covington & McFall abstract calls TTR "time-honoured but unsatisfactory", because "the TTR of a text sample is affected by its length".

**MATTR** (Covington, M. A. & McFall, J. D. (2010). Cutting the Gordian Knot: The Moving-Average Type–Token Ratio (MATTR). *Journal of Quantitative Linguistics* 17(2), 94–100. DOI 10.1080/09296171003643098)
- The abstract describes computing TTR "through a moving window that is independent of text length".
- Concretely: the mean TTR of every window of W consecutive tokens.

**MTLD** (McCarthy, P. M. & Jarvis, S. (2010). MTLD, vocd-D, and HD-D: A validation study of sophisticated approaches to lexical diversity assessment. *Behavior Research Methods* 42(2), 381–392. DOI 10.3758/BRM.42.2.381)
- Read tokens sequentially and track the running TTR.
- When it falls to a threshold (commonly 0.72), count one "factor" and reset.
- A remaining partial segment adds a partial factor.
- MTLD = tokens ÷ factors, averaged over a forward and a backward pass.
- **Not verified against the paper text**: the publisher PDF was blocked (HTTP 406) and no abstract is exposed via Crossref, OpenAlex or Semantic Scholar. The 0.72 threshold and the partial-factor rule follow the commonly cited description. Our implementation has not been validated against a reference tool, so call it "MTLD (EDUINTEL implementation)".

## Implementation (run in `.venv`)

```python
from collections import Counter

def ttr(t):
    return len(set(t)) / len(t) if t else 0.0

def mattr(t, w=50):
    if len(t) < w:
        return ttr(t)                       # fallback: document it
    c = Counter(t[:w]); vals = [len(c) / w]
    for i in range(w, len(t)):
        c[t[i]] += 1; old = t[i - w]; c[old] -= 1
        if c[old] == 0: del c[old]
        vals.append(len(c) / w)
    return sum(vals) / len(vals)

def _mtld_pass(t, thr=0.72):
    factors, types, n = 0.0, set(), 0
    for tok in t:
        n += 1; types.add(tok)
        if len(types) / n <= thr:
            factors += 1; types, n = set(), 0
    if n:
        factors += (1 - len(types) / n) / (1 - thr)   # partial factor
    return len(t) / factors if factors else float("nan")

def mtld(t, thr=0.72):
    return (_mtld_pass(t, thr) + _mtld_pass(t[::-1], thr)) / 2
```

## Measured behaviour

A SYNTHETIC 38-token paragraph was repeated 8 times. Lower-cased `word_tokenize` output:

| prefix tokens | 25 | 50 | 100 | 200 | 304 |
|---|---|---|---|---|---|
| TTR | 1.0 | 0.72 | 0.36 | 0.18 | 0.118 |
| MATTR (W=50) | 1.0 | 0.72 | 0.72 | 0.72 | 0.72 |
| MTLD | **nan** | 50.0 | 50.0 | 50.0 | 50.7 |

- TTR keeps falling just because the text gets longer. MATTR and MTLD stay stable.
- With 25 all-unique tokens, MTLD is **undefined**: no factor completes and the partial factor is 0, so the code divides by 0 and returns nan. Short texts need a minimum length rule.

On 249 real abstracts with ≥ 100 tokens (`docs/nltk-research.md` §2.7):

| measure | Pearson r with length | median |
|---|---|---|
| TTR | −0.399 | 0.598 |
| MATTR (50) | 0.083 | 0.781 |
| MTLD | 0.087 | 68.9 |

## Pitfalls

1. Never compare raw TTR across abstracts of different lengths, or across years whose mean abstract length changed.
2. Tokenisation and case folding change every value. Fix them (lower-case, alphabetic tokens only) and record them in `meta`.
3. MATTR with W > length silently becomes TTR. Report `n_tokens` and set a floor (for example ≥ 100 tokens) below which values are `null`.
4. Lexical diversity of an abstract is a style descriptor. It is not a quality or rigour score.

## How this applies to EDUINTEL

- `nlp/nltk_layer.py::lexical_diversity(tokens)` returns `{"ttr", "mattr50", "mtld", "n_tokens"}`. The value is `null` when `n_tokens < 100`.
- The same pure-Python code runs in Pyodide, so the browser box and the build agree.
- Charts show MATTR/MTLD distributions with n. TTR appears only with a length caveat.
- Tests in `tests/unit/` pin the table above (all-unique → nan; repeated text → stable MATTR) as regression fixtures.
- Before publishing MTLD numbers, validate the implementation against a reference tool, or label it as our implementation.

## Sources (Verified: 2026-12-03)

- Covington & McFall (2010): https://doi.org/10.1080/09296171003643098 (Crossref metadata + OpenAlex abstract read)
- McCarthy & Jarvis (2010): https://doi.org/10.3758/BRM.42.2.381 (Crossref metadata only; full text not reachable, see above)
- NLTK Book ch. 1 (`lexical_diversity`): https://www.nltk.org/book/ch01.html
- Measurements: `exp/lexdiv.py`; corpus figures from `docs/nltk-research.md` §2.7.
