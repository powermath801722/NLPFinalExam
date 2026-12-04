"""EDUINTEL spaCy layer: entities, sentences, concepts, claim phrasing and corpus statistics.

Owner: Syntax (``spacy-expert``). Runs **only at build time** (``python -m pipeline.build``);
spaCy does not run in the browser or in Pyodide. The browser gets the exported EntityRuler
patterns (:func:`export_patterns_for_browser`) and applies them with a JS matcher
(``site/js/pattern-matcher.js``), which is labelled as such.

Text processed: **the abstract only** (``record["abstract"]``), unmodified, so every character
offset (sentences, entities) indexes into that exact string (ADR-0002). Titles are not processed.
Records with a missing or blank abstract yield an output with empty lists and
``text_source = None``.

Design notes (see ``docs/nlp-spacy.md``):

* Pipeline: ``en_core_web_sm`` 3.8.0 + ``entity_ruler`` (LOWER phrase matching, validated,
  canonical ``id`` per pattern) + ``eduintel_ambiguity_gate``, both **before** ``ner``.
* Researchers (model ``PERSON``) are **counted only**: no PERSON span or name is emitted
  (ADR-0005, CLAUDE.md section 7).
* Claims are surface phrasing with ``causal: False`` and ``confidence: "low"`` on every
  item. No code path sets ``causal`` to True.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import importlib.metadata
import json
import re
import sys
import time
import weakref
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

import spacy
from spacy import displacy
from spacy.language import Language
from spacy.matcher import DependencyMatcher
from spacy.tokens import Doc, Span, Token

# --------------------------------------------------------------------------------------
# Constants and resources
# --------------------------------------------------------------------------------------

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
PATTERNS_DIR: Path = REPO_ROOT / "nlp" / "patterns"
PATTERNS_PATH: Path = PATTERNS_DIR / "entity_patterns.jsonl"
KINDS_PATH: Path = PATTERNS_DIR / "entity_kinds.json"
MODEL_NAME: str = "en_core_web_sm"
PATTERNS_SEMVER: str = "1.0.0"

CUSTOM_LABELS: tuple[str, ...] = (
    "AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME",
    "POPULATION", "POLICY_FRAMEWORK", "DATASET",
)
_CUSTOM = frozenset(CUSTOM_LABELS)
AI_SUBJECT_LABELS = frozenset({"AI_SYSTEM", "EDU_TECH"})

#: OntoNotes labels whose spans are emitted in ``ents`` (as ``source: "ner"``).
#: Numeric/temporal labels are only counted (``ner_label_counts``); PERSON is only counted.
KEPT_NER_LABELS = frozenset({"ORG", "GPE", "NORP", "LOC", "FAC", "LAW", "PRODUCT",
                             "EVENT", "WORK_OF_ART", "LANGUAGE"})

#: Mapping from the project lead's entity categories to how they are produced.
CATEGORY_SOURCES: dict[str, str] = {
    "researchers": "NER PERSON (count only, never listed; ADR-0005)",
    "universities": "NER ORG, kind=university (rule-based subtype)",
    "educational_institutions": "NER ORG, kind=educational_institution (rule-based subtype)",
    "ai_systems": "EntityRuler AI_SYSTEM, kind=ai_system",
    "generative_ai_models": "EntityRuler AI_SYSTEM, kind=generative_ai_model",
    "educational_technologies": "EntityRuler EDU_TECH",
    "research_datasets": "EntityRuler DATASET",
    "research_methodologies": "EntityRuler RESEARCH_METHOD",
    "learning_outcomes": "EntityRuler LEARNING_OUTCOME",
    "student_populations": "EntityRuler POPULATION",
    "policy_frameworks": "EntityRuler POLICY_FRAMEWORK",
}

# ---- ORG subtype rules (documented in docs/nlp-spacy.md section 3) -------------------
_UNIVERSITY_RE = re.compile(
    r"\b(?:universit(?:y|ies|é|e|at|ät|ad|à|eit|as)|college|polytechnic|institute of technology)\b",
    re.IGNORECASE)
_EDU_INSTITUTION_RE = re.compile(
    r"\b(?:schools?|school district|district|(?:ministry|department|board|office|bureau) "
    r"(?:of|for) (?:\w+ )?education|education (?:bureau|authority|department|ministry)|kindergartens?)\b",
    re.IGNORECASE)

_ET_AL_RE = re.compile(r"\bet\s+al\b", re.IGNORECASE)

# ---- Ambiguity gate: bare surface forms accepted only with context in the same text ---
#: surface form (lower case, whole entity text) -> context key
GATED_SURFACES: dict[str, str] = {
    "claude": "ai", "gemini": "ai", "bard": "ai", "copilot": "ai", "llama": "ai",
    "mistral": "ai", "grok": "ai", "alexa": "ai", "siri": "ai",
    "canvas": "lms", "blackboard": "lms",
}
#: Context regexes. JS-compatible syntax (exported for the browser matcher).
GATE_CONTEXTS: dict[str, str] = {
    "ai": r"\b(?:ai|artificial intelligence|chatbots?|chatgpt|gpt|llms?|large language models?|"
          r"language models?|generative|genai|openai|anthropic|google|microsoft|conversational|"
          r"machine learning|virtual assistants?|voice assistants?)\b",
    "lms": r"\b(?:lms|learning management|moodle|online|e-learning|course|courses|platforms?|"
           r"blended|virtual learning)\b",
}
_GATE_RES = {k: re.compile(v, re.IGNORECASE) for k, v in GATE_CONTEXTS.items()}

# ---- Concepts (noun chunks) ---------------------------------------------------------
GENERIC_HEADS = frozenset({
    "study", "paper", "article", "research", "result", "finding", "use", "approach", "way",
    "aim", "purpose", "objective", "author", "work", "number", "part", "type", "kind", "term",
    "field", "area", "time", "year", "aspect", "issue", "focus", "context", "implication",
    "contribution", "literature", "insight", "lot", "thing", "case", "level", "set", "order",
    "end", "basis", "addition", "respect", "regard", "example", "instance", "total",
    "need", "importance", "conclusion", "role", "future", "variety", "range", "majority",
    "extent", "degree", "significance", "light", "means",
})
#: head-lemma repairs (sm lemmatizer turns "data" into "datum")
HEAD_LEMMA_FIX: dict[str, str] = {"datum": "data", "medium": "media"}
_ALPHA_TOKEN_RE = re.compile(r"^[a-z][a-z'\-]*[a-z]$|^[a-z]$")
MAX_CONCEPT_MODIFIERS = 3

# ---- Claims -------------------------------------------------------------------------
CAUSAL_WORDING_VERBS: tuple[str, ...] = (
    "improve", "increase", "enhance", "reduce", "decrease", "boost", "foster", "promote",
    "affect", "impact", "influence", "hinder", "impair", "undermine", "lower", "raise",
    "strengthen", "facilitate", "benefit",
)
COMPARATIVE_VERBS: tuple[str, ...] = ("outperform",)
PREDICTIVE_VERBS: tuple[str, ...] = ("predict",)
ASSOCIATION_VERBS: tuple[str, ...] = ("associate", "correlate", "link", "relate")
ACTIVE_VERBS: tuple[str, ...] = CAUSAL_WORDING_VERBS + COMPARATIVE_VERBS + PREDICTIVE_VERBS

HEDGE_AUX = frozenset({"may", "might", "could"})
HEDGE_ADV = frozenset({"possibly", "potentially", "likely", "perhaps", "probably", "presumably"})
HEDGE_ANCESTOR_LEMMAS = frozenset({"suggest", "seem", "appear", "tend"})
ATTRIBUTION_LEMMAS = frozenset({"fear", "claim", "believe", "hypothesize", "hypothesise", "argue",
                                "expect", "assume", "perceive", "think", "worry", "speculate",
                                "hope", "anticipate", "feel"})
NEG_WORDS = frozenset({"no", "never", "without", "not", "n't", "neither", "nor"})
NEG_ANCESTOR_LEMMAS = frozenset({"fail"})
CLAIM_NOTE = "surface phrasing, not causal evidence"
_SUBJ_SKIP = frozenset({"that", "which", "who", "whom", "what"})
_PHRASE_DEPS = ("compound", "amod", "nummod", "poss", "case")

# Surface-sequence fallback (used when sm mis-parses "<Product> improved ..." as amod/ADJ).
_FALLBACK_SKIP = frozenset({
    "did", "does", "do", "has", "have", "had", "was", "were", "is", "are", "can", "could", "may",
    "might", "would", "will", "should", "not", "n't", "never", "also", "further", "significantly",
    "substantially", "greatly", "considerably", "markedly", "slightly", "consistently",
    "effectively", "positively", "negatively", "largely", "potentially", "possibly", "likely",
    "generally", "often", "partially", "partly", "modestly", "dramatically", "notably",
    "clearly", "indeed", "both", "statistically",
})
_FALLBACK_BOUNDARY = frozenset({".", ";", ":", "!", "?", "which", "that", "who", "whereas",
                                "while", "but", "however", "although", "because", "when", "if"})
FALLBACK_WINDOW = 6  # max tokens between the verb and the start of the object entity
_POSSESSIVE_MARKS = frozenset({"'", "'s", "’", "’s"})
_MODIFIER_STOP_POS = frozenset({"ADP", "VERB", "AUX", "CCONJ", "PUNCT", "SCONJ"})


def _inflections(verb: str) -> set[str]:
    """Return simple English inflections of a regular target verb (base, -s, -ed, -ing)."""
    forms = {verb}
    if verb.endswith("e"):
        forms |= {verb + "s", verb + "d", verb[:-1] + "ing"}
    else:
        forms |= {verb + "s", verb + "ed", verb + "ing"}
    if verb == "benefit":
        forms |= {"benefitted", "benefitting"}
    return forms


_FALLBACK_VERB_FORMS: dict[str, str] = {
    form: verb for verb in ACTIVE_VERBS for form in sorted(_inflections(verb))
}

# ---- displaCy ------------------------------------------------------------------------
#: Shared with Visual (site/js/charts.js legends); the label text is printed in the markup,
#: so colour is never the only carrier of meaning.
LABEL_COLORS: dict[str, str] = {
    "AI_SYSTEM": "#fde68a", "EDU_TECH": "#bbf7d0", "RESEARCH_METHOD": "#bfdbfe",
    "LEARNING_OUTCOME": "#fbcfe8", "POPULATION": "#ddd6fe", "POLICY_FRAMEWORK": "#fecaca",
    "DATASET": "#e5e7eb", "ORG": "#fed7aa", "GPE": "#d9f99d",
}
DISPLACY_SAMPLES: tuple[tuple[str, str], ...] = (
    ("ChatGPT improved undergraduates' writing performance in a quasi-experimental study.",
     "Synthetic sentence. AI_SYSTEM, LEARNING_OUTCOME, POPULATION and RESEARCH_METHOD from the "
     "EntityRuler. The parser attaches 'improved' as an adjective here (a known sm error); "
     "the claim is recovered by the surface-sequence fallback."),
    ("AI chatbots did not increase K-12 learning outcomes.",
     "Synthetic sentence. Negated claim phrasing ('did not'). Known sm error: 'K-12' is "
     "tagged X and parsed as the direct object, with 'learning' as a verb."),
    ("Teachers feared that generative AI could reduce critical thinking.",
     "Synthetic sentence. Hedged ('could') and attributed ('feared') phrasing: a reported "
     "concern, not a finding."),
    ("GPT-4 and Gemini were compared with Duolingo under the EU AI Act.",
     "Synthetic sentence. Without the EntityRuler, en_core_web_sm tagged GPT-4 and Gemini as "
     "PERSON and Duolingo as LOC (docs/spacy-research.md section 2.3)."),
)
DISPLACY_MAX_BYTES_PER_SAMPLE = 20_000
_UUID_RE = re.compile(r"[0-9a-f]{32}")

BROWSER_ATTRS = frozenset({"LOWER", "ORTH", "TEXT"})
BROWSER_NOTE = "spaCy patterns applied in-browser by a JS matcher — not the spaCy model"


# --------------------------------------------------------------------------------------
# Versions and resources
# --------------------------------------------------------------------------------------

def patterns_version(patterns_path: Path = PATTERNS_PATH) -> str:
    """Return ``"<semver>+sha256.<12 hex>"`` for the pattern file (content-addressed, stable)."""
    digest = hashlib.sha256(Path(patterns_path).read_bytes()).hexdigest()[:12]
    return f"{PATTERNS_SEMVER}+sha256.{digest}"


def versions(nlp: Language | None = None, patterns_path: Path = PATTERNS_PATH) -> dict[str, str]:
    """Return the library, model and pattern versions to stamp into outputs."""
    if nlp is not None:
        model_version = str(nlp.meta.get("version"))
    else:
        model_version = importlib.metadata.version(MODEL_NAME)
    return {"spacy": spacy.__version__, "model": f"{MODEL_NAME}-{model_version}",
            "patterns_version": patterns_version(patterns_path)}


@lru_cache(maxsize=4)
def _load_kinds_cached(path_str: str) -> dict[str, dict[str, Any]]:
    with open(path_str, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path_str}: expected an object mapping id -> {{kind, display}}")
    return data


def load_entity_kinds(kinds_path: Path = KINDS_PATH) -> dict[str, dict[str, Any]]:
    """Load ``entity_kinds.json``: canonical id -> {label, kind, display, generic}.

    ``kind`` is ``"generative_ai_model"`` or ``"ai_system"`` for AI_SYSTEM ids, and the
    category name (``educational_technology``, ``research_methodology``, ...) otherwise.
    """
    return _load_kinds_cached(str(Path(kinds_path).resolve()))


def read_patterns(patterns_path: Path = PATTERNS_PATH) -> list[dict[str, Any]]:
    """Read the JSONL pattern file, failing loudly on a missing file or malformed line."""
    path = Path(patterns_path)
    if not path.is_file():
        raise FileNotFoundError(f"EntityRuler pattern file not found: {path}")
    out: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            pat = json.loads(line)
            if set(pat) != {"label", "pattern", "id"} or pat["label"] not in _CUSTOM:
                raise ValueError(f"{path}:{n}: expected keys label/pattern/id with a custom label")
            out.append(pat)
    return out


# --------------------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------------------

@Language.component("eduintel_ambiguity_gate")
def ambiguity_gate(doc: Doc) -> Doc:
    """Drop ruler entities for ambiguous bare names unless the text has matching context.

    Runs after ``entity_ruler`` and before ``ner``: a dropped span (e.g. "Claude" in a text
    with no AI context) is left for the statistical NER to label (often PERSON).
    """
    kept: list[Span] = []
    changed = False
    for ent in doc.ents:
        key = GATED_SURFACES.get(ent.text.lower()) if ent.label_ in _CUSTOM else None
        if key is not None and not _GATE_RES[key].search(doc.text):
            changed = True
            continue
        kept.append(ent)
    if changed:
        doc.ents = kept
    return doc


def load_nlp(patterns_path: Path = PATTERNS_PATH, model: str = MODEL_NAME) -> Language:
    """Load ``en_core_web_sm`` with the EDUINTEL EntityRuler and ambiguity gate before ``ner``.

    The ruler uses ``phrase_matcher_attr="LOWER"`` (case-insensitive) and ``validate=True``.
    Patterns are loaded inside ``select_pipes(enable="entity_ruler")`` so pattern strings are
    only tokenised (avoids spaCy warning W012). The pattern version is stored in
    ``nlp.meta["eduintel"]["patterns_version"]``.

    Raises:
        FileNotFoundError: if the pattern file is missing.
        OSError: if the spaCy model is not installed.
    """
    patterns_path = Path(patterns_path)
    read_patterns(patterns_path)  # fail loudly before the (slower) model load
    nlp = spacy.load(model)
    ruler = nlp.add_pipe("entity_ruler", before="ner",
                         config={"phrase_matcher_attr": "LOWER", "validate": True,
                                 "overwrite_ents": False})
    with nlp.select_pipes(enable="entity_ruler"):
        ruler.from_disk(patterns_path)
    nlp.add_pipe("eduintel_ambiguity_gate", after="entity_ruler")
    nlp.meta["eduintel"] = {"patterns_version": patterns_version(patterns_path)}
    return nlp


@lru_cache(maxsize=1)
def get_nlp() -> Language:
    """Process-wide cached :func:`load_nlp` with default paths (load the model once)."""
    return load_nlp()


_DEP_MATCHERS: "weakref.WeakKeyDictionary[Language, DependencyMatcher]" = weakref.WeakKeyDictionary()

#: pattern name -> role of each node, in pattern order
_DEP_ROLES: dict[str, tuple[str, ...]] = {
    "SVO_ACTIVE": ("verb", "subj", "obj"),
    "SVO_CONJ": ("verb", "head_verb", "subj", "obj"),
    "SVO_PASSIVE": ("verb", "obj", "agent", "subj"),
    "ASSOC_WITH": ("verb", "subj", "prep", "obj"),
}


def build_dependency_matcher(nlp: Language) -> DependencyMatcher:
    """Build the claim DependencyMatcher (active SVO, conjoined verb, passive+agent, associated-with)."""
    dm = DependencyMatcher(nlp.vocab, validate=True)
    active = list(ACTIVE_VERBS)
    dm.add("SVO_ACTIVE", [[
        {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": active}, "POS": "VERB"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "nsubj"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "dobj"}},
    ]])
    dm.add("SVO_CONJ", [[
        {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": active}, "POS": "VERB", "DEP": "conj"}},
        {"LEFT_ID": "verb", "REL_OP": "<", "RIGHT_ID": "head_verb", "RIGHT_ATTRS": {"POS": "VERB"}},
        {"LEFT_ID": "head_verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "nsubj"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "dobj"}},
    ]])
    dm.add("SVO_PASSIVE", [[
        {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": active}, "POS": "VERB"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "nsubjpass"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "agent", "RIGHT_ATTRS": {"DEP": "agent"}},
        {"LEFT_ID": "agent", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "pobj"}},
    ]])
    dm.add("ASSOC_WITH", [[
        {"RIGHT_ID": "verb", "RIGHT_ATTRS": {"LEMMA": {"IN": list(ASSOCIATION_VERBS)}}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "subj", "RIGHT_ATTRS": {"DEP": "nsubjpass"}},
        {"LEFT_ID": "verb", "REL_OP": ">", "RIGHT_ID": "prep",
         "RIGHT_ATTRS": {"DEP": "prep", "LOWER": {"IN": ["with", "to"]}}},
        {"LEFT_ID": "prep", "REL_OP": ">", "RIGHT_ID": "obj", "RIGHT_ATTRS": {"DEP": "pobj"}},
    ]])
    return dm


def _dep_matcher_for(nlp: Language) -> DependencyMatcher:
    dm = _DEP_MATCHERS.get(nlp)
    if dm is None:
        dm = build_dependency_matcher(nlp)
        _DEP_MATCHERS[nlp] = dm
    return dm


# --------------------------------------------------------------------------------------
# Per-document extraction
# --------------------------------------------------------------------------------------

def org_subtype(text: str) -> str:
    """Rule-based ORG subtype: ``university`` | ``educational_institution`` | ``other_org``.

    University/college patterns win over school/district/ministry-of-education patterns.
    """
    if _UNIVERSITY_RE.search(text):
        return "university"
    if _EDU_INSTITUTION_RE.search(text):
        return "educational_institution"
    return "other_org"


def sentence_offsets(doc: Doc) -> list[list[int]]:
    """Parser sentence boundaries as ``[start, end)`` character pairs, whitespace-trimmed.

    Whitespace-only sentences are dropped, so pairs are sorted, non-overlapping and
    ``text[start:end]`` never starts or ends with whitespace (ADR-0002).
    """
    return [[s, e] for s, e, _ in _sentence_table(doc)]


def _sentence_table(doc: Doc) -> list[tuple[int, int, int]]:
    """Return (start_char, end_char, first_token_index) for each non-blank sentence."""
    table: list[tuple[int, int, int]] = []
    text = doc.text
    for sent in doc.sents:
        seg = text[sent.start_char:sent.end_char]
        stripped = seg.strip()
        if not stripped:
            continue
        start = sent.start_char + (len(seg) - len(seg.lstrip()))
        table.append((start, start + len(stripped), sent.start))
    return table


def _entity_dicts(doc: Doc, kinds: Mapping[str, Mapping[str, Any]]
                  ) -> tuple[list[dict[str, Any]], Counter[str]]:
    """Serialise ``doc.ents`` (custom labels + kept NER labels; never PERSON) and count NER labels."""
    ents: list[dict[str, Any]] = []
    ner_counts: Counter[str] = Counter()
    for ent in doc.ents:
        label = ent.label_
        if label in _CUSTOM:
            cid = ent.ent_id_ or None
            kind = kinds.get(cid, {}).get("kind") if cid else None
            ents.append({"start": ent.start_char, "end": ent.end_char, "text": ent.text,
                         "label": label, "id": cid, "source": "ruler", "kind": kind})
            continue
        if label == "ORG" and _ET_AL_RE.search(ent.text):
            label = "PERSON"  # "Smith et al." is an author citation: count only, never emit
        ner_counts[label] += 1
        if label not in KEPT_NER_LABELS:  # PERSON and numeric labels: counted only
            continue
        kind = org_subtype(ent.text) if label == "ORG" else None
        ents.append({"start": ent.start_char, "end": ent.end_char, "text": ent.text,
                     "label": label, "id": None, "source": "ner", "kind": kind})
    return ents, ner_counts


def extract_concepts(doc: Doc, max_concepts: int = 25) -> list[dict[str, Any]]:
    """Filtered noun-chunk concepts as ``[{"key", "n"}]``, most frequent first (ties by key).

    Key = lower-cased modifier **text** (at most 3, nearest the head) + head **lemma**, so
    "higher education" stays "higher education". Chunks are dropped when the head is a
    pronoun, stopword, number, generic head (``GENERIC_HEADS``) or inside a custom entity
    (those are counted by canonical id instead). Determiners, pronouns, stopwords,
    numbers and non-alphabetic tokens are removed from modifiers. Chunks headed by any
    named entity (custom or OntoNotes) are skipped.
    """
    counts: Counter[str] = Counter()
    for chunk in doc.noun_chunks:
        root = chunk.root
        # Named entities (custom: counted by id; NER ORG/GPE/...: metadata, not concepts).
        if root.ent_type_ or root.pos_ in {"PRON", "NUM"} or root.is_stop:
            continue
        head = HEAD_LEMMA_FIX.get(root.lemma_.lower(), root.lemma_.lower())
        if head in GENERIC_HEADS or len(head) < 3 or not _ALPHA_TOKEN_RE.match(head):
            continue
        mods = [t.lower_ for t in chunk
                if t.i != root.i and t.pos_ not in {"DET", "PRON", "NUM", "PUNCT", "SYM"}
                and not t.is_stop and not t.like_num and _ALPHA_TOKEN_RE.match(t.lower_)]
        key = " ".join(mods[-MAX_CONCEPT_MODIFIERS:] + [head])
        counts[key] += 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:max_concepts]
    return [{"key": k, "n": n} for k, n in ranked]


def _phrase(tok: Token) -> tuple[int, int]:
    """Token index range [first, last]: the head plus the subtrees of its compound/amod/nummod/poss
    left children (never relative clauses or prepositional phrases)."""
    first = tok.i
    for child in tok.lefts:
        if child.dep_ in _PHRASE_DEPS:
            first = min(first, child.left_edge.i)
    return first, tok.i


def _span_text(doc: Doc, first: int, last: int) -> str:
    return doc[first:last + 1].text


def _entity_at(ent_by_token: Mapping[int, Span], first: int, last: int,
               head: int) -> Span | None:
    """Custom entity covering the head token, else the rightmost one inside [first, last]."""
    if head in ent_by_token:
        return ent_by_token[head]
    for i in range(last, first - 1, -1):
        if i in ent_by_token:
            return ent_by_token[i]
    return None


def _link(tok: Token, ent_by_token: Mapping[int, Span]) -> tuple[Span | None, tuple[int, int]]:
    """Link a subject/object head to a custom entity; return (entity, phrase token range).

    First the head phrase (:func:`_phrase`); then one ``of``/``with`` hop ("the use **of**
    ChatGPT"), in which case the returned range is extended to the end of that phrase.
    """
    first, last = _phrase(tok)
    ent = _entity_at(ent_by_token, first, last, tok.i)
    if ent is not None:
        return ent, (first, last)
    for prep in tok.rights:
        if prep.dep_ == "prep" and prep.lower_ in {"of", "with"}:
            for pobj in prep.children:
                if pobj.dep_ == "pobj":
                    f, l = _phrase(pobj)
                    ent = _entity_at(ent_by_token, f, l, pobj.i)
                    if ent is not None:
                        return ent, (first, max(l, ent.end - 1))
    return None, (first, last)


def _is_question(doc: Doc, tok: Token) -> bool:
    """True if the token's sentence ends with '?' (research questions are not claim phrasing)."""
    sent_text = doc.text[tok.sent.start_char:tok.sent.end_char].rstrip()
    return sent_text.endswith("?")


def _is_bad_object(doc: Doc, first: int, last: int) -> bool:
    """Objects without any alphabetic content word (e.g. '0.633' from a statistics bracket)."""
    return not any(t.is_alpha and not t.is_stop for t in doc[first:last + 1])


def _flags(verb: Token, local_tokens: Sequence[Token] = ()) -> tuple[bool, bool, bool]:
    """(negated, hedged, attributed) for a claim verb.

    negated: ``neg`` child of the verb, a negator among ``local_tokens`` (fallback path), a
    matrix-clause negator ("found **no** evidence that ...") or a ``fail`` ancestor.
    hedged: modal ``may/might/could`` or hedge adverb on the verb, or a ``suggest/seem/appear``
    ancestor. attributed: an ancestor such as ``fear/claim/believe/perceive``.
    """
    negated = any(c.dep_ == "neg" or c.lower_ in {"never"} for c in verb.children)
    hedged = any((c.dep_ == "aux" and c.lower_ in HEDGE_AUX) or
                 (c.dep_ == "advmod" and c.lower_ in HEDGE_ADV) for c in verb.children)
    for t in local_tokens:
        negated |= t.lower_ in NEG_WORDS
        hedged |= t.lower_ in HEDGE_AUX or t.lower_ in HEDGE_ADV
    attributed = False
    for anc in verb.ancestors:
        lemma = anc.lemma_.lower()
        attributed |= lemma in ATTRIBUTION_LEMMAS
        hedged |= lemma in HEDGE_ANCESTOR_LEMMAS
        negated |= lemma in NEG_ANCESTOR_LEMMAS
        for a in (anc, *anc.children):
            if any(c.dep_ in ("neg", "det") and c.lower_ in NEG_WORDS for c in a.children):
                negated = True
    return negated, hedged, attributed


def _verb_class(pattern: str, lemma: str) -> str:
    if pattern == "ASSOC_WITH" or lemma in PREDICTIVE_VERBS:
        return "associational"
    if lemma in COMPARATIVE_VERBS:
        return "comparative"
    return "causal_wording"


def _claim(doc: Doc, sent_idx: int, pattern: str, verb: Token, lemma: str,
           subj: tuple[int, int], subj_ent: Span | None,
           obj: tuple[int, int], obj_ent: Span | None,
           flags: tuple[bool, bool, bool]) -> dict[str, Any]:
    subj_label = subj_ent.label_ if subj_ent is not None else None
    obj_label = obj_ent.label_ if obj_ent is not None else None
    labels = {subj_label, obj_label}
    claim_type = ("ai_to_outcome" if labels & AI_SUBJECT_LABELS and "LEARNING_OUTCOME" in labels
                  else "ai_to_other")
    return {
        "sent": sent_idx, "pattern": pattern,
        "subj": _span_text(doc, *subj), "subj_ent": (subj_ent.ent_id_ or None) if subj_ent is not None else None,
        "subj_label": subj_label,
        "verb": lemma, "verb_text": verb.text,
        "obj": _span_text(doc, *obj), "obj_ent": (obj_ent.ent_id_ or None) if obj_ent is not None else None,
        "obj_label": obj_label,
        "negated": flags[0], "hedged": flags[1], "attributed": flags[2],
        "verb_class": _verb_class(pattern, lemma), "claim_type": claim_type,
        "causal": False, "confidence": "low", "note": CLAIM_NOTE,
    }


_OBJ_REPAIR_STOP_DEPS = frozenset({"prep", "relcl", "punct", "cc", "conj", "mark", "advcl"})


def _repair_object(obj: Token, span: tuple[int, int], obj_ent: Span | None,
                   ent_by_token: Mapping[int, Span]) -> tuple[tuple[int, int], Span | None]:
    """Extend an object whose head is not a LEARNING_OUTCOME to a following outcome entity.

    Handles the known sm mis-parse "increase K-12 learning outcomes" (``K-12`` as ``dobj``,
    ``learning`` as ``acl``): scan up to 4 tokens right of the head, inside its subtree,
    stopping at prepositions, clauses and punctuation.
    """
    if obj_ent is not None and obj_ent.label_ == "LEARNING_OUTCOME":
        return span, obj_ent
    doc = obj.doc
    subtree = {t.i for t in obj.subtree}
    end = obj_ent.end if obj_ent is not None else obj.i + 1
    for i in range(end, min(end + 4, len(doc))):
        if i not in subtree or doc[i].dep_ in _OBJ_REPAIR_STOP_DEPS:
            break
        found = ent_by_token.get(i)
        if found is not None and found.label_ == "LEARNING_OUTCOME":
            return (span[0], found.end - 1), found
    return span, obj_ent


def _conj_chain(tok: Token) -> list[Token]:
    """The token plus its coordinated nouns ("writing and motivation")."""
    out, stack = [tok], [tok]
    while stack:
        cur = stack.pop()
        for c in cur.children:
            if c.dep_ == "conj" and c.pos_ in {"NOUN", "PROPN"}:
                out.append(c)
                stack.append(c)
    return sorted(out, key=lambda t: t.i)


def extract_claims(doc: Doc, dep_matcher: DependencyMatcher,
                   sent_index: Mapping[int, int] | None = None) -> list[dict[str, Any]]:
    """Extract low-confidence claim phrasing ``AI_SYSTEM/EDU_TECH -> verb -> object``.

    Two passes:

    1. ``DependencyMatcher`` patterns ``SVO_ACTIVE``, ``SVO_CONJ``, ``SVO_PASSIVE``
       (subject = ``by``-agent) and ``ASSOC_WITH``. The subject (or, for ASSOC_WITH, either
       side) must link to an AI_SYSTEM or EDU_TECH ruler entity.
    2. ``SURFACE_SEQ`` fallback for verbs the parser did not treat as a clause head
       (en_core_web_sm often parses "<Product> improved X" with "improved" as an adjective):
       AI_SYSTEM/EDU_TECH entity, optional auxiliaries/negators/adverbs, a target verb form,
       then a custom entity within ``FALLBACK_WINDOW`` tokens and no clause boundary.

    Sentences ending in "?" (research questions) and objects without an alphabetic content
    word (e.g. a number from a statistics bracket) are skipped.

    Every claim has ``causal: False``, ``confidence: "low"`` and the note
    "surface phrasing, not causal evidence". ``sent`` indexes :func:`sentence_offsets`.
    """
    if sent_index is None:
        sent_index = {first_tok: i for i, (_, _, first_tok) in enumerate(_sentence_table(doc))}
    sent_starts = sorted(sent_index)

    def sent_of(tok: Token) -> int:
        pos = bisect.bisect_right(sent_starts, tok.i) - 1
        return sent_index[sent_starts[max(pos, 0)]] if sent_starts else 0

    custom_ents = [e for e in doc.ents if e.label_ in _CUSTOM]
    ent_by_token = {i: e for e in custom_ents for i in range(e.start, e.end)}
    claims: dict[tuple[int, int, int], dict[str, Any]] = {}

    for match_id, token_ids in dep_matcher(doc):
        pattern = doc.vocab.strings[match_id]
        roles = dict(zip(_DEP_ROLES[pattern], token_ids))
        verb, subj = doc[roles["verb"]], doc[roles["subj"]]
        if subj.pos_ == "PRON" or subj.lower_ in _SUBJ_SKIP:
            continue
        if pattern == "SVO_CONJ" and any(c.dep_ in ("nsubj", "nsubjpass") for c in verb.children):
            continue  # the conjoined verb has its own subject; SVO_ACTIVE handles it
        if _is_question(doc, verb):
            continue
        subj_ent, subj_span = _link(subj, ent_by_token)
        flags = _flags(verb)
        for obj in _conj_chain(doc[roles["obj"]]):
            obj_ent, obj_span = _link(obj, ent_by_token)
            obj_span, obj_ent = _repair_object(obj, obj_span, obj_ent, ent_by_token)
            if _is_bad_object(doc, *obj_span):
                continue
            sides = {e.label_ for e in (subj_ent, obj_ent) if e is not None}
            if pattern == "ASSOC_WITH":
                if not sides & AI_SUBJECT_LABELS:
                    continue
            elif subj_ent is None or subj_ent.label_ not in AI_SUBJECT_LABELS:
                continue
            key = (verb.i, subj.i, obj.i)
            if key in claims:
                continue
            claims[key] = _claim(doc, sent_of(verb), pattern, verb, verb.lemma_.lower(),
                                 subj_span, subj_ent, obj_span, obj_ent, flags)

    covered_verbs = {k[0] for k in claims}

    def skip_modifiers(i: int) -> tuple[int, list[Token]]:
        skipped: list[Token] = []
        while i < len(doc) and doc[i].lower_ in _FALLBACK_SKIP:
            skipped.append(doc[i])
            i += 1
        return i, skipped

    def is_obj_ent(j: int) -> bool:
        return j in ent_by_token and ent_by_token[j].label_ not in AI_SUBJECT_LABELS

    for ent in custom_ents:
        if ent.label_ not in AI_SUBJECT_LABELS:
            continue
        if _is_question(doc, ent.root):
            continue
        i, skipped = skip_modifiers(ent.end)
        # One subject may govern a chain: "ChatGPT improved X and reduced Y".
        while (i < len(doc) and doc[i].lower_ in _FALLBACK_VERB_FORMS
               and i not in covered_verbs and doc[i].sent.start == ent.sent.start):
            verb, lemma = doc[i], _FALLBACK_VERB_FORMS[doc[i].lower_]
            flags = _flags(verb, skipped)
            objs: list[tuple[int, Span]] = []  # (first token of object phrase, entity)
            j = i + 1
            while j < len(doc) and j - i <= FALLBACK_WINDOW and doc[j].sent.start == verb.sent.start:
                if doc[j].lower_ in _FALLBACK_BOUNDARY or doc[j].lower_ in _FALLBACK_VERB_FORMS:
                    break
                if is_obj_ent(j):
                    found = ent_by_token[j]
                    first = i + 1
                    # "K-12 learning outcomes", "undergraduates' writing performance": prefer
                    # an outcome entity that the first entity only modifies (no preposition,
                    # verb or clause boundary in between).
                    m = found.end
                    while (found.label_ != "LEARNING_OUTCOME" and m < len(doc)
                           and m - i <= FALLBACK_WINDOW + 2):
                        tok = doc[m]
                        if tok.lower_ not in _POSSESSIVE_MARKS and (
                                tok.pos_ in _MODIFIER_STOP_POS or tok.lower_ in _FALLBACK_BOUNDARY):
                            break
                        if is_obj_ent(m) and ent_by_token[m].label_ == "LEARNING_OUTCOME":
                            found = ent_by_token[m]
                        m += 1
                    objs.append((first, found))
                    j = found.end
                    # coordinated objects: "... engagement and motivation"
                    while j + 1 < len(doc) and doc[j].lower_ in {"and", ","} and is_obj_ent(j + 1):
                        found = ent_by_token[j + 1]
                        objs.append((found.start, found))
                        j = found.end
                    break
                j += 1
            for first, obj_ent in objs:
                key = (verb.i, ent.root.i, obj_ent.root.i)
                if key not in claims:
                    claims[key] = _claim(doc, sent_of(verb), "SURFACE_SEQ", verb, lemma,
                                         (ent.start, ent.end - 1), ent,
                                         (first, obj_ent.end - 1), obj_ent, flags)
            if not objs or j >= len(doc) or doc[j].lower_ not in {"and", ","}:
                break
            i, skipped = skip_modifiers(j + 1)
    return [claims[k] for k in sorted(claims, key=lambda k: (claims[k]["sent"], k))]


def _empty_output(record_id: str) -> dict[str, Any]:
    return {"record_id": record_id, "text_source": None, "sentences": [], "ents": [],
            "concepts": [], "claims": [], "method_mentions": [], "outcome_mentions": [],
            "population_mentions": [], "ner_label_counts": {}, "person_count": 0,
            "pos_counts": {}, "dep_counts": {}, "lemma_count": 0, "n_tokens": 0}


def doc_to_record(doc: Doc, record_id: str, *, dep_matcher: DependencyMatcher,
                  kinds: Mapping[str, Mapping[str, Any]], max_concepts: int = 25) -> dict[str, Any]:
    """Serialise one processed abstract into the per-record spaCy output (see :func:`process_records`)."""
    table = _sentence_table(doc)
    sent_index = {first_tok: i for i, (_, _, first_tok) in enumerate(table)}
    ents, ner_counts = _entity_dicts(doc, kinds)

    def mentions(label: str) -> list[str]:
        return sorted({e["id"] for e in ents if e["label"] == label and e["id"]})

    toks = [t for t in doc if not t.is_space]
    return {
        "record_id": record_id,
        "text_source": "abstract",
        "sentences": [[s, e] for s, e, _ in table],
        "ents": ents,
        "concepts": extract_concepts(doc, max_concepts),
        "claims": extract_claims(doc, dep_matcher, sent_index),
        "method_mentions": mentions("RESEARCH_METHOD"),
        "outcome_mentions": mentions("LEARNING_OUTCOME"),
        "population_mentions": mentions("POPULATION"),
        "ner_label_counts": dict(sorted(ner_counts.items())),
        "person_count": ner_counts.get("PERSON", 0),
        "pos_counts": dict(sorted(Counter(t.pos_ for t in toks).items())),
        "dep_counts": dict(sorted(Counter(t.dep_ for t in toks).items())),
        "lemma_count": len({t.lemma_.lower() for t in toks if t.is_alpha}),
        "n_tokens": len(toks),
    }


def process_records(records: Iterable[Mapping[str, Any]], batch_size: int = 64, *,
                    nlp: Language | None = None, n_process: int = 1,
                    max_concepts: int = 25) -> Iterator[dict[str, Any]]:
    """Run the spaCy layer over records, yielding one output dict per record, in input order.

    Input: mappings with ``record_id`` (required) and ``abstract`` (optional; ``None``, absent
    or blank -> empty output with ``text_source=None``). Only the abstract is processed,
    unchanged, so all offsets index into ``record["abstract"]``.

    Output keys: ``record_id``, ``text_source`` ("abstract" | None), ``sentences`` [[start, end]],
    ``ents`` [{start, end, text, label, id, source: "ruler"|"ner", kind}] (PERSON never emitted),
    ``concepts`` [{key, n}], ``claims`` (see :func:`extract_claims`), ``method_mentions``,
    ``outcome_mentions``, ``population_mentions`` (sorted canonical ids), ``ner_label_counts``
    {label: n} (all OntoNotes labels incl. PERSON), ``person_count``, ``pos_counts``,
    ``dep_counts``, ``lemma_count`` (distinct lower-cased lemmas of alphabetic tokens) and
    ``n_tokens`` (non-whitespace tokens).

    Raises:
        ValueError: if a record has no ``record_id``.
    """
    nlp = nlp if nlp is not None else get_nlp()
    dm = _dep_matcher_for(nlp)
    kinds = load_entity_kinds()

    def stream() -> Iterator[tuple[str, tuple[str, bool]]]:
        for n, rec in enumerate(records):
            rid = rec.get("record_id")
            if not rid or not isinstance(rid, str):
                raise ValueError(f"record at position {n} has no string record_id")
            abstract = rec.get("abstract")
            has_text = isinstance(abstract, str) and bool(abstract.strip())
            yield (abstract if has_text else ""), (rid, has_text)

    for doc, (rid, has_text) in nlp.pipe(stream(), as_tuples=True, batch_size=batch_size,
                                         n_process=n_process):
        if not has_text:
            yield _empty_output(rid)
        else:
            yield doc_to_record(doc, rid, dep_matcher=dm, kinds=kinds, max_concepts=max_concepts)


# --------------------------------------------------------------------------------------
# Corpus statistics
# --------------------------------------------------------------------------------------

def _share(n: int, total: int) -> float:
    return round(n / total, 4) if total else 0.0


def _distribution(counter: Counter[str]) -> dict[str, dict[str, float | int]]:
    total = sum(counter.values())
    return {k: {"count": v, "share": _share(v, total)} for k, v in sorted(counter.items())}


def corpus_spacy_stats(per_record_outputs: Iterable[Mapping[str, Any]], *, top_n: int = 50,
                       top_n_per_label: int = 15) -> dict[str, Any]:
    """Aggregate per-record outputs into corpus-level spaCy statistics (deterministic).

    Returns keys: ``n_records``, ``n_records_with_text``, ``entity_counts_by_label``
    {label: {mentions, n_records}}, ``top_entities`` and ``top_entities_by_label`` (canonical
    ids with ``mentions`` and ``n_records``), ``ai_system_kinds``, ``categories`` (the project
    lead's 11 entity categories with their source), ``ner_vs_ruler``,
    ``institution_subtypes``, ``person`` (count only), ``ner_label_counts``,
    ``pos_distribution``, ``top_concepts``, ``claims`` (``n``, ``n_records``, ``by_verb``,
    ``by_pattern``, ``by_pattern_class``, ``by_claim_type``), ``dep_label_distribution`` and
    ``versions``. Counts are mentions unless the key says ``n_records`` (records with >= 1
    mention). None of these counts is evidence that an intervention works.
    """
    kinds = load_entity_kinds()
    n_records = n_with_text = 0
    label_mentions: Counter[str] = Counter()
    label_docs: Counter[str] = Counter()
    id_mentions: Counter[str] = Counter()
    id_docs: Counter[str] = Counter()
    id_label: dict[str, str] = {}
    source_counts: Counter[str] = Counter()
    subtype_mentions: Counter[str] = Counter()
    subtype_docs: Counter[str] = Counter()
    ner_all: Counter[str] = Counter()
    person_mentions = person_docs = 0
    pos: Counter[str] = Counter()
    deps: Counter[str] = Counter()
    concept_docs: Counter[str] = Counter()
    concept_mentions: Counter[str] = Counter()
    claims_by_verb: dict[str, Counter[str]] = defaultdict(Counter)
    claims_by_pattern: Counter[str] = Counter()
    claims_by_pattern_class: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    claims_by_type: Counter[str] = Counter()
    claim_records = 0
    kind_mentions: Counter[str] = Counter()
    kind_docs: Counter[str] = Counter()

    for rec in per_record_outputs:
        n_records += 1
        if rec.get("text_source"):
            n_with_text += 1
        seen_labels, seen_ids, seen_sub, seen_kinds = set(), set(), set(), set()
        for e in rec.get("ents", []):
            label_mentions[e["label"]] += 1
            seen_labels.add(e["label"])
            if e["source"] == "ruler":
                source_counts["ruler"] += 1
                if e["id"]:
                    id_mentions[e["id"]] += 1
                    seen_ids.add(e["id"])
                    id_label[e["id"]] = e["label"]
                if e.get("kind"):
                    kind_mentions[e["kind"]] += 1
                    seen_kinds.add(e["kind"])
            else:
                source_counts["ner"] += 1  # emitted NER spans only (never PERSON or numeric)
                if e["label"] == "ORG" and e.get("kind"):
                    subtype_mentions[e["kind"]] += 1
                    seen_sub.add(e["kind"])
        for lab in seen_labels:
            label_docs[lab] += 1
        for cid in seen_ids:
            id_docs[cid] += 1
        for sub in seen_sub:
            subtype_docs[sub] += 1
        for k in seen_kinds:
            kind_docs[k] += 1
        ner_counts = rec.get("ner_label_counts", {})
        ner_all.update(ner_counts)
        source_counts["ner_all_labels"] += sum(ner_counts.values())
        pc = int(rec.get("person_count", 0))
        person_mentions += pc
        person_docs += 1 if pc else 0
        pos.update(rec.get("pos_counts", {}))
        deps.update(rec.get("dep_counts", {}))
        for c in rec.get("concepts", []):
            concept_docs[c["key"]] += 1
            concept_mentions[c["key"]] += c["n"]
        cl = rec.get("claims", [])
        claim_records += 1 if cl else 0
        for c in cl:
            v = claims_by_verb[c["verb"]]
            v["n"] += 1
            v["negated"] += int(c["negated"])
            v["hedged"] += int(c["hedged"])
            v["attributed"] += int(c["attributed"])
            claims_by_pattern[c["pattern"]] += 1
            row = claims_by_pattern_class[(c["pattern"], c["verb_class"])]
            row["n"] += 1
            row["n_negated"] += int(c["negated"])
            row["n_hedged"] += int(c["hedged"])
            row["n_attributed"] += int(c["attributed"])
            claims_by_type[c["claim_type"]] += 1

    def entity_row(cid: str) -> dict[str, Any]:
        meta = kinds.get(cid, {})
        return {"id": cid, "label": id_label.get(cid, meta.get("label")), "kind": meta.get("kind"),
                "display": meta.get("display", cid), "generic": bool(meta.get("generic", False)),
                "mentions": id_mentions[cid], "n_records": id_docs[cid]}

    ranked = sorted(id_docs, key=lambda c: (-id_docs[c], -id_mentions[c], c))
    by_label: dict[str, list[dict[str, Any]]] = {}
    for label in CUSTOM_LABELS:
        rows = [entity_row(c) for c in ranked if id_label.get(c) == label]
        by_label[label] = rows[:top_n_per_label]

    def cat(mentions: int, docs: int) -> dict[str, int]:
        return {"mentions": mentions, "n_records": docs}

    categories = {
        "researchers": cat(person_mentions, person_docs),
        "universities": cat(subtype_mentions["university"], subtype_docs["university"]),
        "educational_institutions": cat(subtype_mentions["educational_institution"],
                                        subtype_docs["educational_institution"]),
        "ai_systems": cat(kind_mentions["ai_system"], kind_docs["ai_system"]),
        "generative_ai_models": cat(kind_mentions["generative_ai_model"],
                                    kind_docs["generative_ai_model"]),
        "educational_technologies": cat(label_mentions["EDU_TECH"], label_docs["EDU_TECH"]),
        "research_datasets": cat(label_mentions["DATASET"], label_docs["DATASET"]),
        "research_methodologies": cat(label_mentions["RESEARCH_METHOD"],
                                      label_docs["RESEARCH_METHOD"]),
        "learning_outcomes": cat(label_mentions["LEARNING_OUTCOME"], label_docs["LEARNING_OUTCOME"]),
        "student_populations": cat(label_mentions["POPULATION"], label_docs["POPULATION"]),
        "policy_frameworks": cat(label_mentions["POLICY_FRAMEWORK"], label_docs["POLICY_FRAMEWORK"]),
    }
    total_ent = source_counts["ruler"] + source_counts["ner"]  # = all emitted entities
    total_all = source_counts["ruler"] + source_counts["ner_all_labels"]
    n_claims = sum(claims_by_pattern.values())
    return {
        "n_records": n_records,
        "n_records_with_text": n_with_text,
        "entity_counts_by_label": {lab: {"mentions": label_mentions[lab], "n_records": label_docs[lab]}
                                   for lab in sorted(label_mentions)},
        "top_entities": [entity_row(c) for c in ranked[:top_n]],
        "top_entities_by_label": by_label,
        "ai_system_kinds": {k: cat(kind_mentions[k], kind_docs[k])
                            for k in ("ai_system", "generative_ai_model")},
        "categories": {k: {**v, "source": CATEGORY_SOURCES[k]} for k, v in categories.items()},
        "ner_vs_ruler": {"ruler": source_counts["ruler"], "ner": source_counts["ner"],
                         "ruler_share": _share(source_counts["ruler"], total_ent),
                         "ner_share": _share(source_counts["ner"], total_ent),
                         "ner_all_labels": source_counts["ner_all_labels"],
                         "ruler_share_all_labels": _share(source_counts["ruler"], total_all),
                         "note": "ner and ruler_share use emitted entities only (ents: custom labels "
                                 "plus ORG/GPE/NORP/LOC/FAC/LAW/PRODUCT/EVENT/WORK_OF_ART/LANGUAGE); "
                                 "ner_all_labels and ruler_share_all_labels also count PERSON and "
                                 "numeric/temporal NER spans, which are counted but never emitted"},
        "institution_subtypes": {k: cat(subtype_mentions[k], subtype_docs[k])
                                 for k in ("university", "educational_institution", "other_org")},
        "person": {"mentions": person_mentions, "n_records": person_docs,
                   "note": "PERSON spans are counted only; names are never listed (ADR-0005)"},
        "ner_label_counts": dict(sorted(ner_all.items())),
        "pos_distribution": _distribution(pos),
        "top_concepts": [{"key": k, "n_records": concept_docs[k], "mentions": concept_mentions[k]}
                         for k in sorted(concept_docs, key=lambda k: (-concept_docs[k],
                                                                      -concept_mentions[k], k))[:top_n]],
        "claims": {"n": n_claims, "n_records": claim_records,
                   "by_verb": {v: dict(sorted(c.items())) for v, c in sorted(claims_by_verb.items())},
                   "by_pattern": dict(sorted(claims_by_pattern.items())),
                   "by_pattern_class": [
                       {"pattern": pat, "verb_class": vc, "n": c["n"], "n_negated": c["n_negated"],
                        "n_hedged": c["n_hedged"], "n_attributed": c["n_attributed"]}
                       for (pat, vc), c in sorted(claims_by_pattern_class.items())],
                   "by_claim_type": dict(sorted(claims_by_type.items())),
                   "note": "extracted claim phrasing; " + CLAIM_NOTE},
        "dep_label_distribution": _distribution(deps),
        "versions": versions(),
    }


# --------------------------------------------------------------------------------------
# displaCy samples
# --------------------------------------------------------------------------------------

_MARK_RE = re.compile(
    r'<mark class="entity" style="[^"]*">(\s*)(.*?)(\s*)<span style="[^"]*">([A-Z_]+)</span>',
    re.DOTALL)
_STYLE_ATTR_RE = re.compile(r'\s+style="[^"]*"')
_SVG_SIZE_RE = re.compile(r'<svg ([^>]*?)width="([0-9.]+)" height="([0-9.]+)"')


def _ents_html_without_styles(html: str) -> str:
    """Replace displaCy's inline styles by classes (``entity entity-<LABEL>``, ``entity-label``).

    Keeps the label text in the markup (colour is never the only carrier of meaning) and
    makes the HTML compatible with a ``style-src 'self'`` Content-Security-Policy.
    """
    html = _MARK_RE.sub(lambda m: (f'<mark class="entity entity-{m[4]}">{m[1]}{m[2]}{m[3]}'
                                   f'<span class="entity-label">{m[4]}</span>'), html)
    html = html.replace('<div class="entities" style="line-height: 2.5; direction: ltr">',
                        '<div class="entities" dir="ltr">')
    return _STYLE_ATTR_RE.sub("", html)


def _dep_svg_without_styles(svg: str) -> str:
    """Drop inline styles from a displaCy dependency SVG and add a ``viewBox`` for scaling."""
    svg = svg.replace('<text dy="1.25em" style="font-size: 0.8em; letter-spacing: 1px">',
                      '<text dy="1.25em" class="displacy-label-text">')
    svg = _SVG_SIZE_RE.sub(lambda m: f'<svg {m[1]}viewBox="0 0 {m[2]} {m[3]}" width="{m[2]}" '
                                     f'height="{m[3]}"', svg, count=1)
    return _STYLE_ATTR_RE.sub("", svg)


def _stable_dep_svg(doc: Doc | Span, key: str) -> str:
    """Render a compact dependency SVG (each token shows its lemma, via displaCy ``add_lemma``) with displaCy's random uuid replaced by ``key``."""
    svg = displacy.render(doc, style="dep", page=False, jupyter=False,
                          options={"compact": True, "distance": 110, "bg": "transparent",
                                   "color": "currentColor", "add_lemma": True})
    for found in sorted(set(_UUID_RE.findall(svg))):
        svg = svg.replace(found, key)
    return svg


def _sample_key(text: str) -> str:
    return "dx-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def render_displacy_samples(nlp: Language,
                            sentences: Sequence[str | Mapping[str, Any]] | None = None, *,
                            max_bytes_per_sample: int = DISPLACY_MAX_BYTES_PER_SAMPLE,
                            strip_styles: bool = True) -> list[dict[str, Any]]:
    """Render entity HTML and dependency SVG for a few curated sentences (build time only).

    ``sentences``: strings, or mappings ``{text, record_id?, sent?, caption?}`` (as returned by
    :func:`select_displacy_sentences`). Defaults to the four synthetic sentences in
    ``DISPLACY_SAMPLES`` (custom labels, a negated claim, a hedged/attributed claim and a
    known sm error).

    Output items: ``{id, text, caption, synthetic, record_id, sent, ents_html, dep_svg, arcs,
    bytes, over_budget}``. ``id`` is ``dx-<sha256(text)[:12]>`` and replaces displaCy's random
    uuid, so builds are byte-identical and ids are unique per sentence. With
    ``strip_styles`` (default) inline ``style`` attributes are replaced by classes (CSP).
    The budget applies per markup item (the ``spacy_stats`` schema caps each ``markup`` at
    20,000 characters): an SVG over ``max_bytes_per_sample`` bytes is dropped (``dep_svg: None``,
    ``over_budget: True``); entity HTML over budget raises ``ValueError``. ``bytes`` is the
    total UTF-8 size of the kept markup. ``arcs`` is a text alternative
    ``[[child, dep, head], ...]`` (punctuation omitted). The markup shows model output,
    errors included.
    """
    if sentences is None:
        items: list[Mapping[str, Any]] = [{"text": t, "caption": c, "synthetic": True}
                                          for t, c in DISPLACY_SAMPLES]
    else:
        items = [{"text": s} if isinstance(s, str) else s for s in sentences]
    out: list[dict[str, Any]] = []
    for spec in items:
        text = spec["text"]
        sid = _sample_key(text)
        doc = nlp(text)
        ents_html = displacy.render(doc, style="ent", page=False, jupyter=False,
                                    options={"ents": list(LABEL_COLORS), "colors": LABEL_COLORS})
        dep_svg: str | None = _stable_dep_svg(doc, sid)
        if strip_styles:
            ents_html = _ents_html_without_styles(ents_html)
            dep_svg = _dep_svg_without_styles(dep_svg)
        item: dict[str, Any] = {
            "id": sid, "text": text, "caption": spec.get("caption", ""),
            "synthetic": bool(spec.get("synthetic", spec.get("record_id") is None)),
            "record_id": spec.get("record_id"), "sent": spec.get("sent"),
            "ents_html": ents_html, "over_budget": False,
        }
        if len(dep_svg.encode("utf-8")) > max_bytes_per_sample:
            dep_svg = None
            item["over_budget"] = True
        if len(ents_html.encode("utf-8")) > max_bytes_per_sample:
            raise ValueError(f"displaCy entity markup over budget for sample {sid}")
        size = len(ents_html.encode("utf-8")) + len(dep_svg.encode("utf-8") if dep_svg else b"")
        item["dep_svg"] = dep_svg
        item["arcs"] = [[t.text, t.dep_, t.head.text] for t in doc
                        if not t.is_punct and not t.is_space and t.dep_ != "ROOT"]
        item["bytes"] = size
        out.append(item)
    return out


#: (category, caption) for corpus sample selection, in display order
_SAMPLE_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("ai_outcome", "Claim phrasing: an AI system or educational technology as subject of a "
                   "change verb with a learning-outcome object."),
    ("negated", "Negated claim phrasing (a negator on the verb or in the matrix clause)."),
    ("hedged_or_attributed", "Hedged or attributed claim phrasing (modal, 'suggest', or a "
                             "reported belief): wording, not a finding."),
    ("entities", "Several EntityRuler labels in one sentence."),
)
DISPLACY_CAPTION_SUFFIX = (" spaCy en_core_web_sm 3.8.0 + EDUINTEL EntityRuler; model output, may "
                           "be wrong; surface phrasing, not causal evidence.")


def select_displacy_sentences(records: Iterable[Mapping[str, Any]],
                              outputs: Iterable[Mapping[str, Any]], *,
                              eligible: Any = None, max_words: int = 20,
                              open_tier_only: bool = True) -> list[dict[str, Any]]:
    """Deterministically pick up to 4 short corpus sentences for displaCy samples.

    One sentence per category in ``_SAMPLE_CATEGORIES`` (AI -> outcome claim, negated claim,
    hedged/attributed claim, >= 3 custom labels), scanning records in ``record_id`` order and
    sentences in order; a sentence is used at most once. Only sentences of at most
    ``max_words`` words, from records with ``abstract_rights_tier == "open"`` (when
    ``open_tier_only`` and the field exists) and accepted by ``eligible(record_id)``
    (default :func:`is_tuning_partition`, i.e. Validation's dev split) are considered.

    Returns ``[{record_id, sent, text, caption, category}]`` (``text`` sliced from the
    abstract with the ADR-0002 offsets). An empty list is a valid result: restricted-tier
    sentences are excluded on purpose because they count toward the 100-word per-record
    display budget (``docs/data-licensing.md``), so a sample with no short open-tier
    candidate yields nothing; the synthetic ``DISPLACY_SAMPLES`` then still illustrate the
    layer. Raises ``ValueError`` if the records carry no ``abstract`` field at all.
    """
    accept = is_tuning_partition if eligible is None else eligible
    by_id = {r["record_id"]: r for r in records}
    if by_id and not any("abstract" in r for r in by_id.values()):
        raise ValueError("records have no 'abstract' field: load them with load_snapshot_records() "
                         "(the snapshot keeps abstracts in data/raw/abstracts-<date>.json)")
    picked: dict[str, dict[str, Any]] = {}
    used: set[tuple[str, int]] = set()
    for out in sorted(outputs, key=lambda o: o["record_id"]):
        rid = out["record_id"]
        rec = by_id.get(rid)
        if rec is None or not out.get("text_source") or not accept(rid):
            continue
        if open_tier_only and rec.get("abstract_rights_tier", "open") != "open":
            continue
        text = rec["abstract"]
        sents = out["sentences"]

        def short(i: int) -> bool:
            s, e = sents[i]
            return len(text[s:e].split()) <= max_words

        candidates: dict[str, list[int]] = defaultdict(list)
        for c in out["claims"]:
            if c["negated"]:
                candidates["negated"].append(c["sent"])
            elif c["hedged"] or c["attributed"]:
                candidates["hedged_or_attributed"].append(c["sent"])
            elif c["claim_type"] == "ai_to_outcome":
                candidates["ai_outcome"].append(c["sent"])
        labels_by_sent: dict[int, set[str]] = defaultdict(set)
        starts = [s for s, _ in sents]
        for e in out["ents"]:
            if e["source"] == "ruler":
                labels_by_sent[bisect.bisect_right(starts, e["start"]) - 1].add(e["label"])
        candidates["entities"] = sorted(i for i, labs in labels_by_sent.items() if len(labs) >= 3)
        for cat, caption in _SAMPLE_CATEGORIES:
            if cat in picked:
                continue
            for i in sorted(set(candidates.get(cat, []))):
                if 0 <= i < len(sents) and (rid, i) not in used and short(i):
                    s, e = sents[i]
                    picked[cat] = {"record_id": rid, "sent": i, "text": text[s:e], "category": cat,
                                   "caption": caption + DISPLACY_CAPTION_SUFFIX}
                    used.add((rid, i))
                    break
        if len(picked) == len(_SAMPLE_CATEGORIES):
            break
    return [picked[c] for c, _ in _SAMPLE_CATEGORIES if c in picked]


# --------------------------------------------------------------------------------------
# Projections onto the site/data contracts (schemas/*.schema.json, ADR-0006)
# --------------------------------------------------------------------------------------

SHARD_CLAIM_KEYS: tuple[str, ...] = ("sent", "subj", "subj_ent", "verb", "obj", "obj_ent", "pattern",
                                     "verb_class", "negated", "hedged", "attributed", "confidence")
SPACY_STATS_CAPTION = ("spaCy en_core_web_sm 3.8.0 with an EDUINTEL EntityRuler before ner. Counts "
                       "are mentions in abstracts, not evidence that an intervention works; "
                       "claims are surface phrasing, not causal evidence. Accuracy on this corpus: "
                       "see the evaluation page (published OntoNotes scores do not apply). "
                       "source_counts count emitted entities only (PERSON and numeric NER spans are "
                       "excluded), so ruler / (ruler + ner) is the ruler's share of displayed entities.")


def shard_fields(output: Mapping[str, Any], max_concepts: int = 15) -> dict[str, Any]:
    """Project one per-record output onto the ``records_shard`` schema 1.x fields.

    Returns ``{"n_sentences_total", "entities" (rows [start, end, label, id, source]),
    "concepts" (keys, at most ``max_concepts``), "claims" (only ``SHARD_CLAIM_KEYS``)}``.
    Offsets index the **full** abstract; Pipeline must filter/shift them when it displays an
    excerpt (restricted tier). Sentence rows are built by Pipeline (they join NLTK cues).
    """
    return {
        "n_sentences_total": len(output["sentences"]),
        "entities": [[e["start"], e["end"], e["label"], e["id"], e["source"]] for e in output["ents"]],
        "concepts": [c["key"] for c in output["concepts"][:max_concepts]],
        "claims": [{k: c[k] for k in SHARD_CLAIM_KEYS} for c in output["claims"]],
    }


def spacy_stats_data(stats: Mapping[str, Any], displacy_samples: Sequence[Mapping[str, Any]] = (), *,
                     max_top_entities: int = 200, max_concepts: int = 300) -> dict[str, Any]:
    """Project :func:`corpus_spacy_stats` output (+ rendered samples) onto ``spacy_stats`` schema 1.1.0.

    Each rendered sample yields an ``ent`` and, if present, a ``dep`` item. Corpus samples
    carry ``record_id``/``sent``; synthetic samples (no ``record_id``) are kept with
    ``record_id: None``, ``sent: None``, ``synthetic: True`` and a caption containing
    "Synthetic". Optional 1.1.0 blocks (``categories``, ``person``, ``institution_subtypes``,
    ``ai_system_kinds``, ``dep_label_distribution``, ``claims``) use ``n_mentions`` and
    sorted lists; no surface text of PERSON or ORG spans is ever included.
    ``source_counts`` counts **emitted** entities only (``ruler`` + ``ner`` equals the sum of
    ``entity_counts_by_label``); the all-label NER count stays in ``corpus_spacy_stats``
    (``ner_vs_ruler.ner_all_labels``) because schema 1.1.0 has no field for it.
    """
    kinds = load_entity_kinds()

    def counts(v: Mapping[str, Any]) -> dict[str, int]:
        return {"n_mentions": v["mentions"], "n_records": v["n_records"]}

    samples: list[dict[str, Any]] = []
    for s in displacy_samples:
        synthetic = not s.get("record_id")
        caption = s.get("caption") or ""
        if synthetic and not re.search(r"[Ss]ynthetic", caption):
            caption = ("Synthetic sentence. " + caption).strip()
        for style, key in (("ent", "ents_html"), ("dep", "dep_svg")):
            if not s.get(key):
                continue
            item = {"record_id": None if synthetic else s["record_id"],
                    "sent": None if synthetic else s["sent"], "text": s["text"],
                    "style": style, "markup": s[key], "caption": caption}
            if synthetic:
                item["synthetic"] = True
            samples.append(item)
    claims = stats["claims"]
    return {
        "model": MODEL_NAME,
        "patterns_version": stats["versions"]["patterns_version"],
        "entity_counts_by_label": [{"label": lab, **counts(v)}
                                   for lab, v in sorted(stats["entity_counts_by_label"].items())],
        "top_entities": [{"id": r["id"], "label": r["label"],
                          "display": kinds.get(r["id"], {}).get("display", r["id"]),
                          "n_mentions": r["mentions"], "n_records": r["n_records"]}
                         for r in stats["top_entities"][:max_top_entities]],
        "source_counts": {"ruler": stats["ner_vs_ruler"]["ruler"], "ner": stats["ner_vs_ruler"]["ner"]},
        "pos_distribution": [{"pos": pos, "n": v["count"], "share": v["share"]}
                             for pos, v in sorted(stats["pos_distribution"].items())],
        "concepts": [{"concept": c["key"], "n_records": c["n_records"]}
                     for c in stats["top_concepts"][:max_concepts]],
        "claim_patterns": [dict(row) for row in claims["by_pattern_class"]],
        "displacy_samples": samples,
        "caption": SPACY_STATS_CAPTION,
        "categories": {k: {**counts(v), "source": v["source"]}
                       for k, v in sorted(stats["categories"].items())},
        "person": {**counts(stats["person"]), "note": stats["person"]["note"]},
        "institution_subtypes": {k: counts(v) for k, v in sorted(stats["institution_subtypes"].items())},
        "ai_system_kinds": {k: counts(v) for k, v in sorted(stats["ai_system_kinds"].items())},
        "dep_label_distribution": [{"dep": dep, "n": v["count"], "share": v["share"]}
                                   for dep, v in sorted(stats["dep_label_distribution"].items())],
        "claims": {
            "n": claims["n"], "n_records": claims["n_records"], "note": claims["note"],
            "by_verb": [{"verb": verb, "n": c.get("n", 0), "n_negated": c.get("negated", 0),
                         "n_hedged": c.get("hedged", 0), "n_attributed": c.get("attributed", 0)}
                        for verb, c in sorted(claims["by_verb"].items())],
            "by_pattern_class": [dict(row) for row in claims["by_pattern_class"]],
            "by_claim_type": [{"claim_type": t, "n": n} for t, n in sorted(claims["by_claim_type"].items())],
        },
    }


# --------------------------------------------------------------------------------------
# Browser export
# --------------------------------------------------------------------------------------

def export_patterns_for_browser(patterns_path: Path = PATTERNS_PATH, *,
                                include_extensions: bool = True) -> dict[str, Any]:
    """Return the ``data`` payload of ``site/data/entity_patterns.json`` (schema 1.1.0; Pipeline adds the envelope).

    Shape (``schemas/entity_patterns.schema.json``): ``{"patterns_version", "spacy",
    "case": "lower", "note", "skipped": [{label, id, reason}], "phrases": [{label, id, text}],
    "token_patterns": [{label, id, pattern}]}``. Token patterns using attributes other than
    LOWER/ORTH/TEXT (e.g. LEMMA/POS) cannot run without spaCy and go to ``skipped``. Lists
    are sorted (label, id, text) for stable output.

    ``include_extensions=True`` (default) adds the optional 1.1.0 fields ``gates`` and
    ``gate_contexts`` (the ambiguity gate), so the JS matcher applies the same rule as the
    ``eduintel_ambiguity_gate`` component. ``False`` gives the 1.0.0-compatible payload.
    """
    phrases: list[dict[str, str]] = []
    tokens: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for p in read_patterns(patterns_path):
        if isinstance(p["pattern"], str):
            phrases.append({"label": p["label"], "id": p["id"], "text": p["pattern"].lower()})
        elif all(set(tok) <= BROWSER_ATTRS for tok in p["pattern"]):
            tokens.append({"label": p["label"], "id": p["id"], "pattern": p["pattern"]})
        else:
            skipped.append({"label": p["label"], "id": p["id"], "reason": "needs spaCy LEMMA/POS"})
    phrases.sort(key=lambda d: (d["label"], d["id"], d["text"]))
    tokens.sort(key=lambda d: (d["label"], d["id"], json.dumps(d["pattern"], sort_keys=True)))
    skipped.sort(key=lambda d: (d["label"], d["id"]))
    data: dict[str, Any] = {
        "patterns_version": patterns_version(patterns_path), "spacy": spacy.__version__,
        "case": "lower", "note": BROWSER_NOTE, "skipped": skipped,
        "phrases": phrases, "token_patterns": tokens,
    }
    if include_extensions:
        data["gates"] = dict(sorted(GATED_SURFACES.items()))
        data["gate_contexts"] = dict(sorted(GATE_CONTEXTS.items()))
    return data


# --------------------------------------------------------------------------------------
# Throughput measurement (developer tool; not used by the build)
# --------------------------------------------------------------------------------------

def is_tuning_partition(record_id: str) -> bool:
    """True if the record is in Validation's development split (sha256 buckets 0-5).

    Delegates to ``nlp.evaluation.split.split_of`` (owner: Validation) so the tuning set is
    exactly the dev split; benchmark-eligible records (buckets 6-9) are never used for tuning.
    """
    from nlp.evaluation.split import split_of  # local import: developer tool only

    return split_of(record_id) == "dev"


def measure_throughput(records: Sequence[Mapping[str, Any]], *, nlp: Language | None = None,
                       batch_size: int = 64, n_process: int = 1) -> dict[str, Any]:
    """Time :func:`process_records` end to end (spaCy + extraction) on ``records``.

    Returns ``{n_records, n_with_text, n_words, seconds, docs_per_s, words_per_s, batch_size,
    n_process}``; ``n_words`` is whitespace-split words of the abstracts. Wall-clock times
    vary run to run (about +/-15% measured in docs/spacy-research.md section 2.11).
    """
    nlp = nlp if nlp is not None else get_nlp()
    n_words = sum(len((r.get("abstract") or "").split()) for r in records)
    t0 = time.perf_counter()
    outs = list(process_records(records, batch_size, nlp=nlp, n_process=n_process))
    secs = time.perf_counter() - t0
    return {"n_records": len(outs), "n_with_text": sum(1 for o in outs if o["text_source"]),
            "n_words": n_words, "seconds": round(secs, 3),
            "docs_per_s": round(len(outs) / secs, 1) if secs else None,
            "words_per_s": round(n_words / secs, 0) if secs else None,
            "batch_size": batch_size, "n_process": n_process}


def load_snapshot_records(path: Path) -> list[dict[str, Any]]:
    """Load snapshot records and attach abstracts from the sibling ``abstracts-<date>.json``.

    Curator's snapshot (``data/raw/snapshot-YYYY-MM-DD.json``) holds metadata only; the
    abstracts live in ``data/raw/abstracts-YYYY-MM-DD.json`` as ``{"abstracts": {record_id:
    {"abstract", ...}}}``. Records without an abstract keep ``abstract = None``.
    """
    path = Path(path)
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    records = data.get("records", data) if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise ValueError(f"{path}: expected a list of records or an object with 'records'")
    side = path.with_name(path.name.replace("snapshot-", "abstracts-", 1))
    if side != path and side.is_file():
        with open(side, encoding="utf-8") as fh:
            abstracts = json.load(fh).get("abstracts", {})
        records = [{**r, "abstract": (abstracts.get(r["record_id"]) or {}).get("abstract", r.get("abstract"))}
                   for r in records]
    return records


def main(argv: Sequence[str] | None = None) -> int:
    """CLI: ``python -m nlp.spacy_layer throughput [snapshot.json] [--repeat N]``.

    With a snapshot, only the development split (:func:`is_tuning_partition`) is processed.
    Without one, the four synthetic displaCy sentences are combined into 200 synthetic
    abstracts (clearly reported as synthetic).
    """
    ap = argparse.ArgumentParser(prog="python -m nlp.spacy_layer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    tp = sub.add_parser("throughput", help="measure docs/s of process_records")
    tp.add_argument("snapshot", nargs="?", type=Path)
    tp.add_argument("--repeat", type=int, default=3)
    tp.add_argument("--n-process", type=int, default=1)
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    nlp = get_nlp()
    load_s = round(time.perf_counter() - t0, 2)
    if args.snapshot:
        records = [r for r in load_snapshot_records(args.snapshot)
                   if is_tuning_partition(str(r.get("record_id", "")))]
        corpus = f"{args.snapshot} (dev split only, n={len(records)})"
    else:
        sents = [s for s, _ in DISPLACY_SAMPLES]
        records = [{"record_id": f"SYN{i:04d}",
                    "abstract": " ".join(sents[(i + k) % len(sents)] for k in range(8))}
                   for i in range(200)]
        corpus = "200 synthetic abstracts (8 template sentences each)"
    runs = [measure_throughput(records, nlp=nlp, n_process=args.n_process)
            for _ in range(args.repeat)]
    print(json.dumps({"corpus": corpus, "model_load_s": load_s, "versions": versions(nlp),
                      "runs": runs}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
