"""EDUINTEL NLTK core: pure functions shared by the build and the browser.

This single file runs unchanged in two places:

* the Netlify build (CPython 3.13, ``nltk==3.9.4``), imported by ``nlp/nltk_layer.py``;
* the browser (Pyodide 314.0.8: CPython 3.14, nltk 3.9.4), copied by Pipeline to
  ``site/py/nltk_core.py`` and imported by ``site/py/live_nltk.py``.

Rules that keep both runs identical (``knowledge/nltk-expert/pyodide-compatibility.md``):

* standard library + ``nltk`` only (no numpy, no scikit-learn, no spaCy);
* no network and no file I/O except NLTK data lookup through ``nltk.data``;
* lexicons are embedded below as Python constants (also exported to
  ``nlp/lexicons/*.json`` for documentation; a unit test checks they are equal);
* every public function returns JSON-serialisable data, floats rounded to 4 dp,
  lists in a stable order.

NLTK data (``punkt_tab`` English, ``stopwords``, ``vader_lexicon``) is located with
``nltk.data.find``. Call :func:`configure_nltk_data` with the data directory
(build: ``nlp/nltk_data``; browser: wherever the worker placed the zips). If a
directory named ``nltk_data`` sits next to this file it is used automatically.

Interpretation limits (non-negotiable, see ``CAVEATS``): VADER is an exploratory,
sentence-level, lexicon-based tone measure. It is not a measure of research
quality, of finding direction, or of whether an intervention works.
"""

from __future__ import annotations

import os
import re
import statistics
import unicodedata
from collections import Counter
from typing import Any

import nltk
from nltk.probability import FreqDist
from nltk.tokenize import word_tokenize
from nltk.tokenize.punkt import PunktSentenceTokenizer, load_punkt_params
from nltk.util import ngrams

CORE_VERSION = "1.0.0"

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------

#: VADER thresholds from the vaderSentiment README ("typical threshold values").
POS_THRESHOLD = 0.05
NEG_THRESHOLD = -0.05

#: Tone labels (deliberately not "sentiment").
LABEL_POSITIVE = "evaluative_positive"
LABEL_NEGATIVE = "evaluative_negative"
LABEL_NEUTRAL = "neutral_descriptive"

#: Abbreviation types added to Punkt's English parameters. Measured: the stock English
#: model splits after "e.g." and "et al." (docs/nltk-research.md §2.2). Types are
#: lower-case and without the final period ("et al." -> "al").
PUNKT_EXTRA_ABBREVIATIONS = ("al", "approx", "cf", "e.g", "eq", "etc", "fig", "i.e", "vs")

MATTR_WINDOW = 50
MTLD_THRESHOLD = 0.72
#: Below this many word tokens, lexical-diversity values are reported but flagged as
#: not comparable across texts (knowledge/nltk-expert/lexical-diversity.md).
LEXDIV_MIN_TOKENS = 100

TOP_TERMS_K = 20
TOP_BIGRAMS_K = 15

CAVEATS = [
    "Evaluative tone uses VADER (NLTK), a lexicon built for social-media text. It is an "
    "exploratory, sentence-level measure of wording, not of research quality, finding "
    "direction or effectiveness.",
    "A positive tone score is not evidence that an AI intervention works; a negative score "
    "is not evidence that it fails. Null results ('no significant difference') often score "
    "negative, and statistical words ('positive correlation') are read as sentiment.",
    "Hedging, booster and negation cues are matched on surface tokens with simple context "
    "rules and no part-of-speech filtering, so they are approximate. A hedge is a rhetorical "
    "choice, not a weakness of the study.",
    "Negation scope runs from the cue to the next punctuation mark or contrastive connective "
    "(but, however, although, whereas, while); 'not only' and 'not just' are ignored.",
    "Lexical diversity depends on text length; TTR in particular falls as texts get longer. "
    f"Values for texts under {LEXDIV_MIN_TOKENS} word tokens are flagged as not comparable.",
]

# --------------------------------------------------------------------------------------
# Embedded lexicons (exported verbatim to nlp/lexicons/*.json)
# --------------------------------------------------------------------------------------

_HYLAND_NOTE = (
    "Hyland-informed EDUINTEL seed. Organised by the categories in Hyland (1996), Applied "
    "Linguistics 17(4):433-454, https://doi.org/10.1093/applin/17.4.433, and Hyland (1998), "
    "Hedging in Scientific Research Articles, https://doi.org/10.1075/pbns.54, and "
    "Hyland (1998), Text 18(3), https://doi.org/10.1515/text.1.1998.18.3.349. It is NOT "
    "Hyland's published inventory, which was not reproduced. Seeded from "
    ".claude/skills/hedging-negation-analysis/lexicon-seed.json (v0.1.0). Precision per "
    "cue has not yet been measured; nlp-evaluator measures it on the dev split."
)

HEDGES: dict[str, Any] = {
    "name": "eduintel-hedges",
    "version": "1.0.0",
    "status": "seed; not yet evaluated (per-cue precision pending, nlp-evaluator)",
    "source_note": _HYLAND_NOTE,
    "matching": (
        "Lower-cased surface tokens from word_tokenize; multiword 'phrase' entries are "
        "matched first and their tokens are not re-used. Context rules: exclude_prev / "
        "exclude_next (lower-case neighbour tokens that block a match), "
        "exclude_next_numeric (block when the next token starts with a digit), "
        "exclude_titlecase_non_initial (block a Title-case token that is not "
        "sentence-initial). pos_required documents the intended spaCy POS gate; it is "
        "NOT applied by nltk_core (no POS tagger in the browser)."
    ),
    "entries": [
        {"cue": "may", "category": "modal", "forms": ["may"], "pos_required": ["AUX"],
         "exclude_titlecase_non_initial": True, "exclude_next_numeric": True,
         "notes": "Month 'May' excluded heuristically. Methods sentences ('participants "
                  "may withdraw') are not epistemic and still match."},
        {"cue": "might", "category": "modal", "forms": ["might"], "pos_required": ["AUX"],
         "notes": ""},
        {"cue": "could", "category": "modal", "forms": ["could"], "pos_required": ["AUX"],
         "notes": "Past ability ('students could log in') is not epistemic and still matches."},
        {"cue": "suggest", "category": "epistemic_verb",
         "forms": ["suggest", "suggests", "suggested", "suggesting"], "pos_required": ["VERB"],
         "exclude_prev": ["as"],
         "notes": "'as suggested by' (citation reporting) excluded."},
        {"cue": "indicate", "category": "epistemic_verb",
         "forms": ["indicate", "indicates", "indicated", "indicating"],
         "pos_required": ["VERB"], "notes": "Borderline between hedge and neutral reporting."},
        {"cue": "appear", "category": "epistemic_verb",
         "forms": ["appear", "appears", "appeared"], "pos_required": ["VERB"], "notes": ""},
        {"cue": "seem", "category": "epistemic_verb",
         "forms": ["seem", "seems", "seemed", "seemingly"], "pos_required": ["VERB", "ADV"],
         "notes": ""},
        {"cue": "tend", "category": "epistemic_verb", "forms": ["tend", "tends", "tended"],
         "pos_required": ["VERB"], "notes": ""},
        {"cue": "possibly", "category": "epistemic_adverb", "forms": ["possibly"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "perhaps", "category": "epistemic_adverb", "forms": ["perhaps"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "likely", "category": "epistemic_adverb_adjective",
         "forms": ["likely", "unlikely"], "pos_required": ["ADV", "ADJ"], "notes": ""},
        {"cue": "probably", "category": "epistemic_adverb", "forms": ["probably"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "potentially", "category": "epistemic_adverb", "forms": ["potentially"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "potential", "category": "epistemic_adjective", "forms": ["potential"],
         "pos_required": ["ADJ"],
         "exclude_prev": ["enormous", "full", "great", "huge", "immense", "significant",
                          "transformative", "untapped", "vast"],
         "exclude_next": ["!", ",", ".", ":", ";", "?", "and", "as", "for", "in", "of", "to",
                          "with"],
         "notes": "Most frequent hedge candidate in the 300-abstract sample (62) but mostly "
                  "the NOUN 'the potential of AI'. Noun contexts excluded heuristically by "
                  "the following token (of/for/to/punctuation...) or a preceding "
                  "noun-taking adjective ('great potential'); 'a potential benefit' still "
                  "matches."},
        {"cue": "possible", "category": "epistemic_adjective", "forms": ["possible"],
         "pos_required": ["ADJ"], "exclude_prev": ["as", "if", "where", "whenever"],
         "notes": "'as soon as possible', 'where possible' excluded."},
        {"cue": "somewhat", "category": "approximator", "forms": ["somewhat"],
         "pos_required": ["ADV"], "notes": "EDUINTEL addition (approximator of degree)."},
        {"cue": "partially", "category": "approximator", "forms": ["partially", "partly"],
         "pos_required": ["ADV"], "notes": "EDUINTEL addition (approximator of degree)."},
        {"cue": "to some extent", "category": "approximator",
         "phrase": ["to", "some", "extent"], "pos_required": [], "notes": "Multiword."},
        {"cue": "to a certain extent", "category": "approximator",
         "phrase": ["to", "a", "certain", "extent"], "pos_required": [], "notes": "Multiword."},
        {"cue": "it is possible that", "category": "epistemic_phrase",
         "phrase": ["it", "is", "possible", "that"], "pos_required": [], "notes": "Multiword."},
    ],
    "excluded_candidates": [
        {"cue": "would", "reason": "Low precision expected (seed note); not matched in v1."},
    ],
}

BOOSTERS: dict[str, Any] = {
    "name": "eduintel-boosters",
    "version": "1.0.0",
    "status": "seed; not yet evaluated (per-cue precision pending, nlp-evaluator)",
    "source_note": _HYLAND_NOTE,
    "matching": "Same rules as eduintel-hedges; require_context means the match counts only "
                "if the previous token is in require_context.prev or the next token is in "
                "require_context.next.",
    "entries": [
        {"cue": "clearly", "category": "booster_adverb", "forms": ["clearly"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "demonstrate", "category": "booster_verb",
         "forms": ["demonstrate", "demonstrates", "demonstrated"], "pos_required": ["VERB"],
         "notes": ""},
        {"cue": "show", "category": "booster_verb",
         "forms": ["show", "shows", "showed", "shown"], "pos_required": ["VERB"],
         "require_context": {"next": ["that"],
                             "prev": ["analyses", "analysis", "data", "evidence", "findings",
                                      "results"]},
         "notes": "Often neutral reporting ('we show how'); counted only with a finding "
                  "complement ('show that') or a findings subject ('results show')."},
        {"cue": "confirm", "category": "booster_verb",
         "forms": ["confirm", "confirms", "confirmed"], "pos_required": ["VERB"], "notes": ""},
        {"cue": "prove", "category": "booster_verb",
         "forms": ["prove", "proves", "proved", "proven"], "pos_required": ["VERB"],
         "notes": ""},
        {"cue": "significantly", "category": "booster_adverb", "forms": ["significantly"],
         "pos_required": ["ADV"],
         "notes": "Ambiguous between statistical significance and emphasis; tagged, not "
                  "interpreted."},
        {"cue": "substantially", "category": "booster_adverb", "forms": ["substantially"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "undoubtedly", "category": "booster_adverb", "forms": ["undoubtedly"],
         "pos_required": ["ADV"], "notes": ""},
        {"cue": "certainly", "category": "booster_adverb", "forms": ["certainly"],
         "pos_required": ["ADV"], "notes": ""},
    ],
}

NEGATORS: dict[str, Any] = {
    "name": "eduintel-negators",
    "version": "1.0.0",
    "status": "seed; scope rule not yet evaluated",
    "source_note": (
        "Negators follow the NLTK mark_negation negator set (nltk/sentiment/util.py, read "
        "in NLTK 3.9.2, docs/nltk-research.md §2.10) restricted to forms produced by "
        "word_tokenize, plus 'without' and 'cannot' (EDUINTEL additions, from "
        ".claude/skills/hedging-negation-analysis/lexicon-seed.json). Scope terminators "
        "follow the same seed: unlike mark_negation, scope also ends at commas and "
        "contrastive connectives, and matching is case-insensitive."
    ),
    "cues": ["cannot", "n't", "neither", "never", "no", "none", "nor", "not", "nothing",
             "nowhere", "without"],
    "pseudo_negations": [["not", "just"], ["not", "only"]],
    "scope_terminators": ["!", ",", ".", ":", ";", "?", "although", "but", "however",
                          "whereas", "while"],
}

DOMAIN_STOPWORDS: dict[str, Any] = {
    "name": "eduintel-domain-stopwords",
    "version": "1.0.0",
    "source_note": (
        "Genre words of academic abstracts that crowd out content words in frequency lists "
        "(docs/nltk-research.md §2.3 and §4.3; knowledge/nltk-expert/stopwords.md). Applied "
        "only to frequency, top-term and collocation views; never before hedging, negation "
        "or VADER. Hedge cues (may, might, could, suggest) are deliberately absent."
    ),
    "base": "NLTK English stopwords (198 words in the vendored package) minus negators_kept",
    "negators_kept": ["against", "no", "nor", "not"],
    "words": ["abstract", "al", "also", "among", "approach", "article", "based", "e.g", "et",
              "etc", "findings", "furthermore", "however", "i.e", "moreover", "paper",
              "propose", "proposed", "provide", "provides", "research", "result", "results",
              "studies", "study", "use", "used", "using", "within"],
    "query_terms": ["ai", "artificial", "education", "educational", "intelligence"],
    "query_terms_note": "Every record matched the acquisition query, so these terms are "
                        "hidden from top-term views only (kept in collocations).",
}

DOMAIN_TERMS: dict[str, Any] = {
    "name": "eduintel-domain-terms",
    "version": "1.0.0",
    "source_note": (
        "Tracking list for NLTK frequency, by-year and KWIC views. Patterns are matched on "
        "lower-cased word tokens with hyphenated tokens split ('self-regulated' -> 'self', "
        "'regulated'). This is a descriptive vocabulary list chosen by nltk-expert, not the "
        "research taxonomy (owned by academic-research) and not the spaCy EntityRuler "
        "patterns (owned by spacy-expert)."
    ),
    "categories": [
        {"category": "ai_systems", "label": "AI systems and techniques", "terms": [
            {"id": "chatgpt", "label": "ChatGPT", "patterns": ["chatgpt", "chat gpt"]},
            {"id": "generative_ai", "label": "Generative AI",
             "patterns": ["generative ai", "generative artificial intelligence", "genai"]},
            {"id": "large_language_models", "label": "Large language models",
             "patterns": ["large language model", "large language models", "llm", "llms"]},
            {"id": "chatbots", "label": "Chatbots / conversational agents",
             "patterns": ["chatbot", "chatbots", "conversational agent",
                          "conversational agents"]},
            {"id": "intelligent_tutoring_systems", "label": "Intelligent tutoring systems",
             "patterns": ["intelligent tutoring system", "intelligent tutoring systems",
                          "intelligent tutor", "intelligent tutors"]},
            {"id": "machine_learning", "label": "Machine learning",
             "patterns": ["machine learning", "deep learning"]},
            {"id": "learning_analytics", "label": "Learning analytics",
             "patterns": ["learning analytics"]},
            {"id": "adaptive_learning", "label": "Adaptive / personalised learning",
             "patterns": ["adaptive learning", "personalized learning",
                          "personalised learning"]},
        ]},
        {"category": "pedagogy", "label": "Pedagogy and learning processes", "terms": [
            {"id": "critical_thinking", "label": "Critical thinking",
             "patterns": ["critical thinking"]},
            {"id": "feedback", "label": "Feedback", "patterns": ["feedback"]},
            {"id": "self_regulated_learning", "label": "Self-regulated learning",
             "patterns": ["self regulated learning", "self regulation"]},
            {"id": "collaborative_learning", "label": "Collaborative learning",
             "patterns": ["collaborative learning"]},
            {"id": "teacher_professional_development",
             "label": "Teacher training / professional development",
             "patterns": ["professional development", "teacher training",
                          "teacher education"]},
            {"id": "academic_writing", "label": "Academic writing",
             "patterns": ["academic writing", "writing skills"]},
        ]},
        {"category": "assessment", "label": "Assessment", "terms": [
            {"id": "assessment", "label": "Assessment", "patterns": ["assessment", "assessments"]},
            {"id": "formative_assessment", "label": "Formative assessment",
             "patterns": ["formative assessment"]},
            {"id": "automated_scoring", "label": "Automated scoring / grading",
             "patterns": ["automated scoring", "automated essay scoring", "automated grading",
                          "automatic grading"]},
            {"id": "exams", "label": "Exams", "patterns": ["exam", "exams", "examination",
                                                          "examinations"]},
        ]},
        {"category": "outcomes", "label": "Learning outcomes and experience", "terms": [
            {"id": "academic_performance", "label": "Academic performance / achievement",
             "patterns": ["academic performance", "academic achievement",
                          "learning outcomes", "learning gains"]},
            {"id": "engagement", "label": "Engagement", "patterns": ["engagement"]},
            {"id": "motivation", "label": "Motivation", "patterns": ["motivation"]},
        ]},
        {"category": "ethics_integrity", "label": "Ethics and integrity", "terms": [
            {"id": "academic_integrity", "label": "Academic integrity",
             "patterns": ["academic integrity", "academic dishonesty"]},
            {"id": "plagiarism", "label": "Plagiarism / cheating",
             "patterns": ["plagiarism", "cheating"]},
            {"id": "privacy", "label": "Privacy", "patterns": ["privacy", "data protection"]},
            {"id": "bias", "label": "Bias / fairness",
             "patterns": ["bias", "biases", "algorithmic bias", "fairness"]},
            {"id": "ethics", "label": "Ethics", "patterns": ["ethics", "ethical"]},
        ]},
        {"category": "settings", "label": "Education settings", "terms": [
            {"id": "higher_education", "label": "Higher education",
             "patterns": ["higher education", "university", "universities"]},
            {"id": "k12", "label": "K-12 / school",
             "patterns": ["k 12", "k12", "primary school", "secondary school",
                          "elementary school", "high school"]},
        ]},
    ],
}

#: All embedded lexicons, keyed by their JSON file stem in nlp/lexicons/.
LEXICONS: dict[str, dict[str, Any]] = {
    "boosters": BOOSTERS,
    "domain_stopwords": DOMAIN_STOPWORDS,
    "domain_terms": DOMAIN_TERMS,
    "hedges": HEDGES,
    "negators": NEGATORS,
}

# --------------------------------------------------------------------------------------
# NLTK data location and cached resources
# --------------------------------------------------------------------------------------

_STATE: dict[str, Any] = {"data_dir": None, "punkt": None, "stopwords": None, "sia": None}


def configure_nltk_data(data_dir: str | None) -> None:
    """Use ``data_dir`` for all NLTK data lookups and clear cached resources.

    The directory must follow NLTK's layout (``tokenizers/punkt_tab.zip``,
    ``corpora/stopwords.zip``, ``sentiment/vader_lexicon.zip``, or the same packages
    unzipped). It is also inserted at the front of ``nltk.data.path`` so that NLTK's
    path-security check accepts it. Passing ``None`` restores NLTK's default search.

    Lookups are restricted to ``data_dir`` on purpose: NLTK's ``find`` prefers an
    *unzipped* copy anywhere on the path (e.g. ``~/nltk_data``) over a zip earlier on
    the path (measured 2026-12-04), which would silently break build/browser parity.
    """
    if data_dir is not None:
        data_dir = os.path.abspath(data_dir)
        if not os.path.isdir(data_dir):
            raise FileNotFoundError(f"NLTK data directory not found: {data_dir}")
        if data_dir not in nltk.data.path:
            nltk.data.path.insert(0, data_dir)
    _STATE.update({"data_dir": data_dir, "punkt": None, "stopwords": None, "sia": None})


def nltk_data_dir() -> str | None:
    """Return the configured NLTK data directory (``None`` = NLTK default search)."""
    return _STATE["data_dir"]


def _find(zip_form: str, plain_form: str) -> Any:
    """Locate a resource, preferring the explicit zip name, within the configured dir."""
    paths = [_STATE["data_dir"]] if _STATE["data_dir"] else None
    try:
        return nltk.data.find(zip_form, paths=paths)
    except LookupError:
        return nltk.data.find(plain_form, paths=paths)


def _punkt() -> PunktSentenceTokenizer:
    if _STATE["punkt"] is None:
        lang_dir = _find("tokenizers/punkt_tab.zip/punkt_tab/english/",
                         "tokenizers/punkt_tab/english/")
        tok = PunktSentenceTokenizer()
        # Same as PunktTokenizer("english").load_lang(), but from the located directory.
        tok._params = load_punkt_params(lang_dir)
        # Private attribute: pinned to nltk 3.9.4 and covered by a unit test.
        tok._params.abbrev_types.update(PUNKT_EXTRA_ABBREVIATIONS)
        _STATE["punkt"] = tok
    return _STATE["punkt"]


def nltk_stopwords() -> frozenset[str]:
    """Return NLTK's English stopword list (from the located ``stopwords`` package)."""
    if _STATE["stopwords"] is None:
        ptr = _find("corpora/stopwords.zip/stopwords/english", "corpora/stopwords/english")
        with ptr.open() as fh:
            raw = fh.read()
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        _STATE["stopwords"] = frozenset(w.strip() for w in text.splitlines() if w.strip())
    return _STATE["stopwords"]


def _sia() -> Any:
    """VADER analyzer built from the located lexicon (same code path as the default init)."""
    if _STATE["sia"] is None:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer, VaderConstants

        ptr = _find("sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt",
                    "sentiment/vader_lexicon/vader_lexicon.txt")
        with ptr.open() as fh:
            raw = fh.read()
        sia = SentimentIntensityAnalyzer.__new__(SentimentIntensityAnalyzer)
        # Mirrors SentimentIntensityAnalyzer.__init__ in nltk 3.9.4; a test checks equality
        # of lexicon and scores with the default constructor.
        sia.lexicon_file = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        sia.lexicon = sia.make_lex_dict()
        sia.constants = VaderConstants()
        _STATE["sia"] = sia
    return _STATE["sia"]


_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else None
if _HERE and os.path.isdir(os.path.join(_HERE, "nltk_data")):
    configure_nltk_data(os.path.join(_HERE, "nltk_data"))

# --------------------------------------------------------------------------------------
# Text normalisation, sentences, tokens
# --------------------------------------------------------------------------------------

_DASHES_RE = re.compile("[‐-―−]")
_SQUOTES_RE = re.compile("[‘’‚‛′]")
_DQUOTES_RE = re.compile("[“”„‟″]")
_WS_RE = re.compile(r"\s+")
# Trailing publisher boilerplate: a marker followed by a year or "the author(s)", to the
# end. Requiring the year keeps abstracts that start "Copyright law and AI tools ...".
_COPYRIGHT_RE = re.compile(
    r"\s*(?:©|\(c\)|copyright\s*©?)\s*(?:\d{4}|the authors?\b).*$",
    re.IGNORECASE | re.DOTALL,
)


def normalize_text(text: str) -> str:
    """Normalise Unicode and whitespace without removing any words.

    Steps: NFKC; drop soft hyphens; Unicode dashes and minus to ``-``; curly quotes to
    straight quotes (so ``didn’t`` tokenises as ``did`` + ``n't``); collapse whitespace;
    strip trailing copyright boilerplate that starts with ``©``/``(c)``/``copyright``
    followed by a year or "the author(s)". Negations and hedges are never removed.

    Args:
        text: raw text (``None`` is treated as empty).
    Returns:
        The normalised text (may be empty).
    """
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", text)
    s = s.replace("­", "")
    s = _DASHES_RE.sub("-", s)
    s = _SQUOTES_RE.sub("'", s)
    s = _DQUOTES_RE.sub('"', s)
    s = _WS_RE.sub(" ", s).strip()
    return _COPYRIGHT_RE.sub("", s).strip()


def split_sentences(text: str) -> list[tuple[int, int]]:
    """Split ``text`` into sentences with NLTK Punkt (English) plus an abbreviation patch.

    Used in the browser and as a build fallback only: at build time spaCy owns sentence
    boundaries (ADR-0002). The patch adds ``PUNKT_EXTRA_ABBREVIATIONS`` (e.g., i.e.,
    et al., etc., cf., vs., fig., eq., approx.) to Punkt's abbreviation types.

    Returns:
        ``[(start, end), ...]`` character offsets into ``text`` (end exclusive), sorted.
    """
    if not text or not text.strip():
        return []
    return [(int(s), int(e)) for s, e in _punkt().span_tokenize(text)]


def tokenize(text: str, sentences: list[tuple[int, int]] | None = None) -> list[str]:
    """Tokenise with ``word_tokenize`` one sentence at a time (case and punctuation kept).

    ``word_tokenize(..., preserve_line=True)`` is applied to each sentence so that NLTK's
    unpatched sentence splitter is never used and sentence-final periods are split off.
    ``didn't`` becomes ``did`` + ``n't`` (negation preserved).

    Args:
        text: the text.
        sentences: optional ``[(start, end), ...]`` offsets; default :func:`split_sentences`.
    Returns:
        Tokens in text order.
    """
    spans = split_sentences(text) if sentences is None else sentences
    out: list[str] = []
    for start, end in spans:
        out.extend(_sentence_tokens(text[start:end]))
    return out


#: One-to-one character fold applied before tokenising, VADER and cue matching. It is the
#: dash/quote part of :func:`normalize_text`, restricted to single-character replacements so
#: string length and therefore every character offset is unchanged. Corpus text arrives
#: un-normalised with spaCy offsets (ADR-0002), so without this ``didn’t`` would tokenise
#: as ``didn`` ``’`` ``t`` and lose its negation cue at build time while the browser (which
#: normalises first) kept it (Phase 10 cross-review, measured on the 2026-12-04 snapshot).
_FOLD_TABLE = str.maketrans(
    {**{chr(c): "-" for c in range(0x2010, 0x2016)}, "\u2212": "-",
     **{c: "'" for c in "\u2018\u2019\u201a\u201b\u2032"},
     **{c: '"' for c in "\u201c\u201d\u201e\u201f\u2033"}})


def fold_chars(text: str) -> str:
    """Map Unicode dashes and curly quotes to ASCII, one character for one (offsets kept).

    Args:
        text: any string.
    Returns:
        A string of exactly the same length as ``text``.
    """
    return text.translate(_FOLD_TABLE)


def _sentence_tokens(sentence: str) -> list[str]:
    return word_tokenize(fold_chars(sentence), preserve_line=True) if sentence.strip() else []


_WORD_RE = re.compile(r"[a-z0-9]")
_ALPHA_WORD_RE = re.compile(r"[a-z]+(?:-[a-z]+)*")


def word_tokens(tokens: list[str]) -> list[str]:
    """Lower-cased tokens that contain a letter or digit (drops pure punctuation).

    This is the stream used for counts, per-1,000 rates and lexical diversity.
    """
    out = []
    for t in tokens:
        low = t.lower()
        if _WORD_RE.search(low) and low not in ("``", "''"):
            out.append(low)
    return out


def content_stoplist() -> frozenset[str]:
    """NLTK English stopwords minus negators, plus the EDUINTEL domain stopwords."""
    keep = set(DOMAIN_STOPWORDS["negators_kept"]) | set(NEGATORS["cues"])
    return frozenset((nltk_stopwords() - keep) | set(DOMAIN_STOPWORDS["words"]))


def is_content_word(word: str, stoplist: frozenset[str] | None = None) -> bool:
    """True for a lower-case alphabetic (optionally hyphenated) word not on the stoplist."""
    stop = content_stoplist() if stoplist is None else stoplist
    return bool(_ALPHA_WORD_RE.fullmatch(word)) and len(word) >= 2 and word not in stop


def content_tokens(tokens: list[str], exclude_query_terms: bool = False) -> list[str]:
    """Lower-cased content words: alphabetic (hyphens allowed), length >= 2, not stopwords.

    Stoplist = NLTK English stopwords minus negators (``not``, ``no``, ``nor``,
    ``against`` are kept) plus ``DOMAIN_STOPWORDS["words"]``. With
    ``exclude_query_terms=True`` the acquisition query terms (ai, artificial,
    intelligence, education, educational) are also removed (top-term views only).
    Only for frequency views; never use the result for hedging, negation or VADER.
    """
    stop = content_stoplist()
    if exclude_query_terms:
        stop = stop | frozenset(DOMAIN_STOPWORDS["query_terms"])
    return [w for w in (t.lower() for t in tokens) if is_content_word(w, stop)]


# --------------------------------------------------------------------------------------
# VADER tone
# --------------------------------------------------------------------------------------


def tone_label(compound: float) -> str:
    """Map a VADER compound score to a tone label using the ±0.05 thresholds."""
    if compound >= POS_THRESHOLD:
        return LABEL_POSITIVE
    if compound <= NEG_THRESHOLD:
        return LABEL_NEGATIVE
    return LABEL_NEUTRAL


def sentence_tone(sentence: str) -> dict[str, Any]:
    """Exploratory VADER evaluative tone of ONE sentence (original case, unfiltered).

    Returns:
        ``{"compound", "pos", "neg", "neu", "label"}``; scores rounded to 4 dp; ``label``
        is ``evaluative_positive`` (compound >= 0.05), ``evaluative_negative``
        (<= -0.05) or ``neutral_descriptive``. Not evidence of effectiveness.
    """
    s = _sia().polarity_scores(fold_chars(sentence or ""))
    compound = round(float(s["compound"]), 4)
    return {"compound": compound, "pos": round(float(s["pos"]), 4),
            "neg": round(float(s["neg"]), 4), "neu": round(float(s["neu"]), 4),
            "label": tone_label(compound)}


# --------------------------------------------------------------------------------------
# Hedges, boosters, negation
# --------------------------------------------------------------------------------------


def _align(text: str, tokens: list[str]) -> list[tuple[int, int] | None]:
    """Character spans of ``word_tokenize`` tokens in ``text`` (None if not found)."""
    spans: list[tuple[int, int] | None] = []
    pos = 0
    for tok in tokens:
        cands = [tok]
        if tok in ("``", "''"):
            cands = ['"', "''", "``", "'"]
        best: tuple[int, int] | None = None
        for c in cands:
            i = text.find(c, pos)
            if i != -1 and (best is None or i < best[0]):
                best = (i, i + len(c))
        spans.append(best)
        if best is not None:
            pos = best[1]
    return spans


def _compile(lexicon: dict[str, Any]) -> tuple[list[tuple[list[str], dict]], dict[str, dict]]:
    phrases = sorted(((e["phrase"], e) for e in lexicon["entries"] if "phrase" in e),
                     key=lambda p: (-len(p[0]), p[1]["cue"]))
    singles = {f: e for e in lexicon["entries"] for f in e.get("forms", [])}
    return phrases, singles


_COMPILED: dict[str, Any] = {}


def _compiled(name: str, lexicon: dict[str, Any]) -> Any:
    key = (name, id(lexicon))
    if key not in _COMPILED:
        _COMPILED[key] = _compile(lexicon)
    return _COMPILED[key]


def _blocked(entry: dict, tokens: list[str], low: list[str], i: int) -> bool:
    prev = low[i - 1] if i > 0 else None
    nxt = low[i + 1] if i + 1 < len(low) else None
    if prev is not None and prev in entry.get("exclude_prev", ()):
        return True
    if nxt is not None and nxt in entry.get("exclude_next", ()):
        return True
    if entry.get("exclude_next_numeric") and nxt is not None and nxt[:1].isdigit():
        return True
    if entry.get("exclude_titlecase_non_initial") and i > 0 and tokens[i][:1].isupper():
        return True
    req = entry.get("require_context")
    if req and not ((prev in req.get("prev", ())) or (nxt in req.get("next", ()))):
        return True
    return False


def _match_cues(tokens: list[str], low: list[str], spans: list, lexicon: dict[str, Any],
                name: str) -> list[dict[str, Any]]:
    phrases, singles = _compiled(name, lexicon)
    used = [False] * len(low)
    found: list[dict[str, Any]] = []
    for words, entry in phrases:
        n = len(words)
        for i in range(len(low) - n + 1):
            if low[i:i + n] == words and not any(used[i:i + n]):
                for k in range(i, i + n):
                    used[k] = True
                s, e = spans[i], spans[i + n - 1]
                found.append({"cue": entry["cue"], "text": " ".join(tokens[i:i + n]),
                              "token_index": i,
                              "start": s[0] if s else None, "end": e[1] if e else None})
    for i, w in enumerate(low):
        entry = singles.get(w)
        if entry is None or used[i] or _blocked(entry, tokens, low, i):
            continue
        used[i] = True
        sp = spans[i]
        found.append({"cue": entry["cue"], "text": tokens[i], "token_index": i,
                      "start": sp[0] if sp else None, "end": sp[1] if sp else None})
    found.sort(key=lambda c: (c["token_index"], c["cue"]))
    return found


def _negations(tokens: list[str], low: list[str], spans: list) -> list[dict[str, Any]]:
    cues = set(NEGATORS["cues"])
    pseudo = {tuple(p) for p in NEGATORS["pseudo_negations"]}
    terms = set(NEGATORS["scope_terminators"])
    out: list[dict[str, Any]] = []
    i = 0
    while i < len(low):
        if low[i] in cues and not (i + 1 < len(low) and (low[i], low[i + 1]) in pseudo):
            j = i + 1
            while j < len(low) and low[j] not in terms and low[j] not in cues:
                j += 1
            sp, last = spans[i], (spans[j - 1] if j - 1 > i else None)
            out.append({
                "cue": low[i], "text": tokens[i], "token_index": i,
                "start": sp[0] if sp else None, "end": sp[1] if sp else None,
                "scope": tokens[i + 1:j],
                "scope_end": last[1] if last else (sp[1] if sp else None),
            })
            i = j
        else:
            i += 1
    return out


def hedge_negation(sentence: str) -> dict[str, Any]:
    """Hedge, booster and negation cues in ONE sentence (token-based, approximate).

    Matching is on lower-cased ``word_tokenize`` tokens of the unfiltered sentence, using
    the embedded HEDGES / BOOSTERS / NEGATORS lexicons (multiword phrases first, then
    single forms with simple context rules; no POS tagging). Negation scope runs from the
    cue to the next scope terminator (punctuation, but, however, although, whereas,
    while) or the next negator; "not only" / "not just" are skipped.

    Returns:
        ``{"hedges": [...], "boosters": [...], "negations": [...], "hedged": bool,
        "negated": bool}``. Each cue is ``{"cue", "text", "token_index", "start", "end"}``
        with character offsets relative to ``sentence`` (``None`` if alignment failed);
        negations add ``"scope"`` (tokens) and ``"scope_end"`` (char offset).
    """
    tokens = _sentence_tokens(sentence or "")
    low = [t.lower() for t in tokens]
    spans = _align(fold_chars(sentence or ""), tokens)
    hedges = _match_cues(tokens, low, spans, HEDGES, "hedges")
    boosters = _match_cues(tokens, low, spans, BOOSTERS, "boosters")
    negs = _negations(tokens, low, spans)
    return {"hedges": hedges, "boosters": boosters, "negations": negs,
            "hedged": bool(hedges), "negated": bool(negs)}


# --------------------------------------------------------------------------------------
# Lexical diversity
# --------------------------------------------------------------------------------------


def _mtld_pass(tokens: list[str], threshold: float) -> float | None:
    factors, types, n = 0.0, set(), 0
    for tok in tokens:
        n += 1
        types.add(tok)
        if len(types) / n <= threshold:
            factors += 1
            types, n = set(), 0
    if n:
        factors += (1 - len(types) / n) / (1 - threshold)
    return len(tokens) / factors if factors > 0 else None


def lexical_diversity(tokens: list[str], window: int = MATTR_WINDOW,
                      threshold: float = MTLD_THRESHOLD) -> dict[str, Any]:
    """TTR, MATTR and MTLD of a token list (EDUINTEL implementations; NLTK has none).

    * TTR = types / tokens (length-biased; shown only with ``n_tokens``).
    * MATTR (Covington and McFall 2010): mean TTR over every window of ``window`` tokens;
      falls back to TTR when there are fewer tokens than the window (``mattr_is_ttr``).
    * MTLD (McCarthy and Jarvis 2010, common description): mean of a forward and a
      backward pass; a factor closes when running TTR <= ``threshold`` (0.72), the
      remainder adds a partial factor. ``None`` when undefined (no factor at all).
      Not yet validated against a reference tool.

    Tokens are used as given (callers pass lower-cased word tokens).

    Returns:
        ``{"n_tokens", "n_types", "ttr", "mattr", "mattr_window", "mattr_is_ttr",
        "mtld", "mtld_threshold", "comparable"}``; ``comparable`` is False below
        ``LEXDIV_MIN_TOKENS`` tokens. Rates are ``None`` for an empty list.
    """
    n = len(tokens)
    base = {"n_tokens": n, "n_types": len(set(tokens)), "mattr_window": window,
            "mtld_threshold": threshold, "comparable": n >= LEXDIV_MIN_TOKENS}
    if n == 0:
        return {**base, "ttr": None, "mattr": None, "mattr_is_ttr": False, "mtld": None}
    ttr = len(set(tokens)) / n
    if n < window:
        mattr, is_ttr = ttr, True
    else:
        counts = Counter(tokens[:window])
        total = len(counts)
        for i in range(window, n):
            counts[tokens[i]] += 1
            old = tokens[i - window]
            counts[old] -= 1
            if counts[old] == 0:
                del counts[old]
            total += len(counts)
        mattr, is_ttr = total / window / (n - window + 1), False
    fwd = _mtld_pass(tokens, threshold)
    bwd = _mtld_pass(tokens[::-1], threshold)
    mtld = (fwd + bwd) / 2 if fwd is not None and bwd is not None else None
    return {**base, "ttr": round(ttr, 4), "mattr": round(mattr, 4), "mattr_is_ttr": is_ttr,
            "mtld": round(mtld, 4) if mtld is not None else None}


# --------------------------------------------------------------------------------------
# Single-document analysis (browser panel and build per-record features)
# --------------------------------------------------------------------------------------


def _share(k: int, n: int) -> float | None:
    return round(k / n, 4) if n else None


def _validate_spans(text: str, sentences: list) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    prev_end = 0
    for pair in sentences:
        if len(pair) != 2:
            raise ValueError(f"sentence span must be [start, end], got {pair!r}")
        s, e = int(pair[0]), int(pair[1])
        if not (0 <= s <= e <= len(text)) or s < prev_end:
            raise ValueError(f"invalid or overlapping sentence span [{s}, {e}] for text of "
                             f"length {len(text)}")
        out.append((s, e))
        prev_end = e
    return out


def analyze_sentences(text: str, sentences: list) -> dict[str, Any]:
    """Analyse ``text`` given sentence offsets; shared engine of analyze_text/record_nlp.

    Returns the analysis dict without ``text``/``record_id`` plus a private
    ``_tokens`` key (per-sentence token lists) that callers must drop before export.
    """
    spans = _validate_spans(text, sentences)
    rows: list[dict[str, Any]] = []
    sent_tokens: list[list[str]] = []
    n_empty = 0
    for start, end in spans:
        sent = text[start:end]
        if not sent.strip():
            n_empty += 1
            continue
        toks = _sentence_tokens(sent)
        hn = hedge_negation(sent)

        def shift(cues: list[dict[str, Any]], extra: tuple[str, ...] = ()) -> list[dict]:
            res = []
            for c in cues:
                d = {"cue": c["cue"], "text": c["text"],
                     "start": None if c["start"] is None else c["start"] + start,
                     "end": None if c["end"] is None else c["end"] + start}
                for k in extra:
                    d[k] = (c[k] + start) if (k == "scope_end" and c[k] is not None) else c[k]
                res.append(d)
            return res

        rows.append({
            "start": start, "end": end, "tone": sentence_tone(sent),
            "hedged": hn["hedged"], "negated": hn["negated"],
            "boosted": bool(hn["boosters"]),
            "hedges": shift(hn["hedges"]), "boosters": shift(hn["boosters"]),
            "negations": shift(hn["negations"], ("scope", "scope_end")),
        })
        sent_tokens.append(toks)

    all_tokens = [t for st in sent_tokens for t in st]
    words = word_tokens(all_tokens)
    content = content_tokens(all_tokens)
    n_words = len(words)
    n_sents = len(rows)

    fd = FreqDist(content)
    top_terms = [{"term": w, "count": c,
                  "per_1k": round(1000 * c / n_words, 4) if n_words else None}
                 for w, c in sorted(fd.items(), key=lambda x: (-x[1], x[0]))[:TOP_TERMS_K]]

    stop = content_stoplist()
    bfd: FreqDist = FreqDist()
    for st in sent_tokens:
        low = [t.lower() for t in st]
        for a, b in ngrams(low, 2):
            if is_content_word(a, stop) and is_content_word(b, stop):
                bfd[(a, b)] += 1
    bigrams = [{"ngram": [a, b], "count": c}
               for (a, b), c in sorted(bfd.items(), key=lambda x: (-x[1], x[0]))
               if c >= 2][:TOP_BIGRAMS_K]

    labels = Counter(r["tone"]["label"] for r in rows)
    compounds = [r["tone"]["compound"] for r in rows]
    n_hedged = sum(r["hedged"] for r in rows)
    n_negated = sum(r["negated"] for r in rows)
    n_boosted = sum(r["boosted"] for r in rows)

    def tone_measure(label: str, title: str, definition: str) -> dict[str, Any]:
        return {"label": title, "n_sentences": labels.get(label, 0),
                "share": _share(labels.get(label, 0), n_sents), "definition": definition}

    measures = {
        "positive_evaluative": tone_measure(
            LABEL_POSITIVE, "Positive evaluative language (VADER, exploratory)",
            "sentences with VADER compound >= 0.05"),
        "negative_evaluative": tone_measure(
            LABEL_NEGATIVE, "Negative evaluative language (VADER, exploratory)",
            "sentences with VADER compound <= -0.05"),
        "neutral_descriptive": tone_measure(
            LABEL_NEUTRAL, "Neutral / descriptive language (VADER, exploratory)",
            "sentences with -0.05 < VADER compound < 0.05"),
        "hedging": {"label": "Uncertainty / hedging (lexicon, approximate)",
                    "n_sentences": n_hedged, "share": _share(n_hedged, n_sents),
                    "n_cues": sum(len(r["hedges"]) for r in rows),
                    "definition": "sentences with >= 1 hedge cue (eduintel-hedges "
                                  f"v{HEDGES['version']})"},
        "negation": {"label": "Negation (lexicon + scope rule, approximate)",
                     "n_sentences": n_negated, "share": _share(n_negated, n_sents),
                     "n_cues": sum(len(r["negations"]) for r in rows),
                     "definition": "sentences with >= 1 negation cue (eduintel-negators "
                                   f"v{NEGATORS['version']})"},
    }

    return {
        "counts": {"n_chars": len(text), "n_sentences": n_sents, "n_tokens": len(all_tokens),
                   "n_word_tokens": n_words, "n_content_tokens": len(content),
                   "n_empty_spans_skipped": n_empty},
        "top_terms": top_terms,
        "bigrams": bigrams,
        "lexical_diversity": lexical_diversity(words),
        "sentences": rows,
        "measures": measures,
        "boosters": {"label": "Boosters / certainty markers (lexicon, approximate)",
                     "n_sentences": n_boosted, "share": _share(n_boosted, n_sents),
                     "n_cues": sum(len(r["boosters"]) for r in rows)},
        "tone": {"model": "VADER (nltk.sentiment.vader)", "unit": "sentence",
                 "label_thresholds": [NEG_THRESHOLD, POS_THRESHOLD],
                 "mean_compound": round(statistics.fmean(compounds), 4) if compounds else None,
                 "median_compound": round(statistics.median(compounds), 4)
                 if compounds else None,
                 "caveat": "exploratory lexicon tone; not finding direction or effectiveness"},
        "caveats": list(CAVEATS),
        "meta": _meta(),
        "_tokens": sent_tokens,
    }


def _meta() -> dict[str, Any]:
    return {
        "core_version": CORE_VERSION,
        "nltk_version": nltk.__version__,
        "tokenizer": "nltk.word_tokenize(preserve_line=True), per sentence",
        "lexicons": {k: v["version"] for k, v in sorted(LEXICONS.items())},
        "tone_thresholds": [NEG_THRESHOLD, POS_THRESHOLD],
        "per_1k_denominator": "word tokens (lower-cased tokens containing a letter or digit)",
        "cue_matching": "surface tokens + context rules; no POS filtering (approximate)",
    }


def analyze_text(text: str, sentences: list | None = None) -> dict[str, Any]:
    """Full single-document NLTK analysis (the "Analyze Your Own Research" panel).

    If ``sentences`` is ``None`` the text is first normalised with
    :func:`normalize_text` and split with patched Punkt; otherwise ``text`` is used
    as-is and ``sentences`` (``[[start, end], ...]``, e.g. spaCy offsets) must index
    into it. All offsets in the result refer to the returned ``text``.

    Returns a dict with keys: ``text``, ``sentence_source`` (``"nltk_punkt"`` or
    ``"provided"``), ``counts``, ``top_terms``, ``bigrams``, ``lexical_diversity``,
    ``sentences`` (rows ``{start, end, tone, hedged, negated, boosted, hedges,
    boosters, negations}``), ``measures`` (``positive_evaluative``,
    ``negative_evaluative``, ``neutral_descriptive``, ``hedging``, ``negation``; each
    with ``n_sentences`` and ``share``), ``boosters``, ``tone``, ``caveats``, ``meta``.
    """
    if sentences is None:
        used = normalize_text(text or "")
        spans: list = split_sentences(used)
        source = "nltk_punkt"
    else:
        used, spans, source = text or "", sentences, "provided"
    result = analyze_sentences(used, spans)
    result.pop("_tokens")
    result["meta"]["sentence_splitter"] = (
        "NLTK Punkt (English) + abbreviation patch" if source == "nltk_punkt"
        else "provided offsets")
    return {"text": used, "sentence_source": source, **result}


#: ADR-0002 §4 wording, required verbatim by schemas/live_result.schema.json.
PARITY_NOTE = ("Computed in your browser with NLTK. Sentences split by NLTK Punkt; the corpus "
               "uses spaCy sentence boundaries, so results can differ slightly.")


def to_live_result(result: dict[str, Any]) -> dict[str, Any]:
    """Map :func:`analyze_text` output to ``schemas/live_result.schema.json`` (v1.0.0).

    The text is not echoed back. Cues whose offsets could not be aligned (``None``) are
    dropped, because the schema requires integer offsets. ``mattr`` is ``None`` when the
    text is shorter than the MATTR window (it would only repeat TTR). Lossy by design of
    the schema: the five-measure block, negation cue positions, bigrams and the caveat
    list are not representable there (see the handoff to software-architect).
    """
    def cues(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"cue": c["cue"], "start": c["start"], "end": c["end"]} for c in items
                if c["start"] is not None and c["end"] is not None]

    rows = result["sentences"]
    ld = result["lexical_diversity"]
    n = len(rows)
    return {
        "method_label": "computed in your browser",
        "parity_note": PARITY_NOTE,
        "nltk_version": nltk.__version__,
        "hedge_lexicon_version": f"{HEDGES['name']}-{HEDGES['version']}",
        "n_chars": result["counts"]["n_chars"],
        "sentences": [{"start": r["start"], "end": r["end"], "tone": r["tone"]["compound"],
                       "hedges": cues(r["hedges"]), "boosters": cues(r["boosters"]),
                       "negated": r["negated"]} for r in rows],
        "tokens": {"n_tokens": ld["n_tokens"], "n_types": ld["n_types"], "ttr": ld["ttr"],
                   "mattr": None if ld["mattr_is_ttr"] else ld["mattr"], "mtld": ld["mtld"]},
        "top_terms": [{"term": t["term"], "count": t["count"]}
                      for t in result["top_terms"][:30]],
        "tone": {"n_sents": n, "mean": result["tone"]["mean_compound"],
                 "share_pos": result["measures"]["positive_evaluative"]["share"],
                 "share_neg": result["measures"]["negative_evaluative"]["share"],
                 "caveat": "Evaluative tone (VADER) is exploratory and sentence-level; it "
                           "does not measure whether an intervention works."},
    }


__all__ = [
    "BOOSTERS", "CAVEATS", "CORE_VERSION", "DOMAIN_STOPWORDS", "DOMAIN_TERMS", "HEDGES",
    "LABEL_NEGATIVE", "LABEL_NEUTRAL", "LABEL_POSITIVE", "LEXICONS", "LEXDIV_MIN_TOKENS",
    "MATTR_WINDOW", "MTLD_THRESHOLD", "NEGATORS", "NEG_THRESHOLD", "POS_THRESHOLD",
    "PARITY_NOTE", "PUNKT_EXTRA_ABBREVIATIONS", "analyze_sentences", "analyze_text",
    "configure_nltk_data", "content_stoplist", "content_tokens", "fold_chars",
    "hedge_negation", "is_content_word", "lexical_diversity", "nltk_data_dir", "nltk_stopwords", "normalize_text",
    "sentence_tone", "split_sentences", "to_live_result", "tokenize", "tone_label",
    "word_tokens",
]

