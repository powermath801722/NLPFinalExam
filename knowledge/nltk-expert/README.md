# Knowledge base: `nltk-expert` (Lex)

These are reference notes for the NLTK layer of EDUINTEL (`nlp/nltk_layer.py`, `nlp/lexicons/`, and the shared browser module). Every note:
- cites official documentation or verified papers, with "Verified: 2026-12-03"
- shows API signatures checked on the installed NLTK 3.9.2 (`.venv`) and, where stated, on NLTK 3.9.4 in Pyodide 314.0.8
- ends with "How this applies to EDUINTEL"

Longer measurements and the 300-abstract experiments are in `docs/nltk-research.md`.

| Note | One line |
|---|---|
| [tokenizers.md](tokenizers.md) | `word_tokenize`, `sent_tokenize`, `punkt_tab`/`PunktTokenizer`, `RegexpTokenizer`; measured "e.g."/"et al." errors and a tested abbreviation patch |
| [stopwords.md](stopwords.md) | English list (198 words) contains `not`, `no`, `nor`, `against`; three-layer base/domain/query stoplist design |
| [vader.md](vader.md) | `SentimentIntensityAnalyzer` API, compound normalisation (alpha = 15), ±0.05 thresholds, lexicon, Hutto & Gilbert 2014, measured failure modes on academic prose |
| [freqdist-and-text.md](freqdist-and-text.md) | `FreqDist`, `ConditionalFreqDist` (normalise by `N()`), `Text`, `concordance` vs `concordance_list` for KWIC JSON |
| [collocations.md](collocations.md) | Bigram/trigram finders, `apply_freq_filter`, association measures, why LLR ranks and PMI needs a floor, no significance claims |
| [lexical-diversity.md](lexical-diversity.md) | TTR length bias; MATTR (Covington & McFall 2010) and MTLD (McCarthy & Jarvis 2010) definitions and tested code |
| [nltk-data-and-security.md](nltk-data-and-security.md) | `nltk.download`, `NLTK_DATA`, `nltk.data.path`, the punkt to punkt_tab change, and the 3.9.2 to 3.10.4 security timeline |
| [corpus-management.md](corpus-management.md) | `LazyCorpusLoader`, `PlaintextCorpusReader` (WordPunct tokenizer trap), why we iterate over JSON records instead |
| [hedging.md](hedging.md) | Hyland 1996/1998 (verified), no NLTK hedge resource, token prototype and its precision problems, `mark_negation` quirks |
| [pyodide-compatibility.md](pyodide-compatibility.md) | NLTK 3.9.4 in Pyodide 314.0.8: lockfile entry, measured FS setup, what fails (`nltk.download`, threads, spaCy), parity rules |

## Not verified

- The full text of the McCarthy & Jarvis (2010) MTLD paper (publisher blocked). The MTLD details follow the common description.
- The full VADER paper PDF (only the abstract page was read).
- Hyland's own hedge inventory, and the page range of Hyland (1998) in *Text*.
