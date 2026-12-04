"""Shared helpers for the rule-based classifiers: spec loading and token features.

The classifiers in this package implement the curated specifications in
``data/metadata/`` exactly (taxonomy, design rules, claim cues, populations). They never
edit a spec. Specs are read once (:func:`load_spec`); the classifiers take spec dictionaries
as arguments so unit tests can pass the real files or small variants.

Text offsets: every character offset produced here indexes the exact string that was
analysed (the unmodified abstract or title), per ADR-0002. The "matching copy" used by the
regex rules only substitutes characters one-for-one, so offsets never shift.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, NamedTuple, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
METADATA_DIR = REPO_ROOT / "data" / "metadata"


@lru_cache(maxsize=None)
def load_spec(name: str) -> dict[str, Any]:
    """Load ``data/metadata/<name>.json`` (cached). Raises FileNotFoundError if absent."""
    path = METADATA_DIR / f"{name}.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def spec_version(spec: dict[str, Any]) -> str:
    """The ``version`` string of a spec (fails loudly when missing)."""
    version = spec.get("version")
    if not isinstance(version, str) or not version:
        raise ValueError("spec has no version string")
    return version


class Tok(NamedTuple):
    """One spaCy token reduced to what the rule classifiers need."""

    i: int
    start: int
    end: int
    text: str
    lower: str
    lemma: str
    pos: str
    tag: str
    dep: str
    head: int
    sent: int
    is_punct: bool


@dataclass
class TextDoc:
    """Tokens and sentence offsets of one analysed text (abstract or title)."""

    text: str
    tokens: list[Tok] = field(default_factory=list)
    sentences: list[tuple[int, int]] = field(default_factory=list)

    def sentence_text(self, i: int) -> str:
        s, e = self.sentences[i]
        return self.text[s:e]


def textdoc_from_spacy(doc: Any, sentences: Sequence[Sequence[int]] | None = None) -> TextDoc:
    """Build a :class:`TextDoc` from a spaCy ``Doc``.

    ``sentences`` are the ADR-0002 offsets (spaCy owns them); when ``None`` they are taken
    from ``nlp.spacy_layer.sentence_offsets``. A token's ``sent`` is the index of the
    sentence containing its start offset (-1 for whitespace between sentences).
    """
    if sentences is None:
        from nlp.spacy_layer import sentence_offsets  # local import keeps this module spaCy-free

        sentences = sentence_offsets(doc) if doc.has_annotation("SENT_START") else [[0, len(doc.text)]]
    spans = [(int(s), int(e)) for s, e in sentences]
    starts = [s for s, _ in spans]
    import bisect

    toks: list[Tok] = []
    for t in doc:
        if t.is_space:
            continue
        k = bisect.bisect_right(starts, t.idx) - 1
        sent = k if 0 <= k < len(spans) and t.idx < spans[k][1] else -1
        toks.append(Tok(t.i, t.idx, t.idx + len(t.text), t.text, t.lower_, t.lemma_.lower(),
                        t.pos_, t.tag_, t.dep_, t.head.i, sent, bool(t.is_punct)))
    return TextDoc(doc.text, toks, spans)


# --------------------------------------------------------------------------------------
# Matching copy and regex helpers
# --------------------------------------------------------------------------------------

_MATCH_TABLE = {**{c: "-" for c in "‐‑‒–—―−"},
                "‘": "'", "’": "'", "“": '"', "”": '"', " ": " "}
_MATCH_TRANS = str.maketrans(_MATCH_TABLE)


def matching_copy(text: str) -> str:
    """One-for-one character substitutions (design_rules matching.text_normalisation); same length."""
    out = text.translate(_MATCH_TRANS)
    assert len(out) == len(text)
    return out


def compile_rx(entry: dict[str, Any]) -> re.Pattern[str]:
    """Compile a spec regex entry ``{"regex", "flags"}`` (flags 'i' -> IGNORECASE)."""
    flags = re.IGNORECASE if "i" in (entry.get("flags") or "") else 0
    return re.compile(entry["regex"], flags)


def word_count(text: str) -> int:
    """Whitespace-delimited word count, the unit of the display budget (licences.json)."""
    return len(text.split())


class Lemmatizer:
    """Surface and lemma token sequences of a short string, using the project's spaCy pipeline."""

    def __init__(self, process: Callable[[str], Any]) -> None:
        self._process = process
        self._cache: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {}

    def __call__(self, text: str) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
        """Return ``(cased surface tokens, lower surface tokens, lemma tokens)`` of ``text``."""
        hit = self._cache.get(text)
        if hit is None:
            doc = self._process(text)
            toks = [t for t in doc if not t.is_space]
            toks = [t for t in toks if not is_dash_or_possessive(t.text)]
            hit = (tuple(t.text for t in toks), tuple(t.lower_ for t in toks),
                   tuple(t.lemma_.lower() for t in toks))
            self._cache[text] = hit
        return hit


_DASH_ONLY = re.compile(r"^[-‐‑‒–—―−/]+$")
_POSSESSIVES = frozenset({"'s", "'", "’s", "’"})


def is_dash_or_possessive(text: str) -> bool:
    """True for tokens dropped before matching: hyphen/dash/slash-only tokens and possessives."""
    return bool(_DASH_ONLY.match(text)) or text in _POSSESSIVES


def analyze_text(nlp: Any, text: str, *, whole_text_is_one_sentence: bool = False) -> TextDoc:
    """Run ``nlp`` over ``text`` and return its :class:`TextDoc` (used by tests and titles).

    ``whole_text_is_one_sentence=True`` (titles) skips the parser's sentence split and
    treats ``[0, len(text)]`` as the only sentence.
    """
    doc = nlp(text)
    sentences = [[0, len(text)]] if whole_text_is_one_sentence else None
    return textdoc_from_spacy(doc, sentences)
