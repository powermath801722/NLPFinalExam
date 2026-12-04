"""Build-time screening of ERIC records: inclusion criteria I5(b) and I6 (Atlas decision).

``data/metadata/inclusion_criteria.json`` (owner Method) says OpenAlex records pass I5(b) and I6
by construction (the query requires an AI term in the title) while the ERIC query matches any
field. This stage applies both criteria to ERIC records at build time, reports the exclusions as
a separately labelled stage in ``flow.json`` and drops the excluded records from every output.

Rule (first failing criterion wins, in the spec's order):

* I5(b): at least one AI term in the title or abstract (both ``ai_terms`` regexes).
* I6: an AI term in the title, or at least ``tau`` = 2 non-overlapping abstract matches after
  merging overlapping spans. Exactly one abstract match and none in the title is excluded and
  counted as borderline (for the human audit sample). Passing only through the title with zero
  abstract matches is included and also counted as borderline.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping, Sequence

from nlp.classification.common import compile_rx, load_spec

KEY_NO_AI = "no_ai_term_in_title_or_abstract"
KEY_PASSING = "ai_in_passing_below_threshold"


@dataclass(frozen=True)
class ScreenResult:
    kept: list[dict[str, Any]]
    excluded: dict[str, list[str]]  # reason key -> record ids
    borderline_excluded: list[str]
    borderline_included: list[str]
    tau: int
    criteria_version: str


def _spans(rxs: Sequence[re.Pattern[str]], text: str) -> list[tuple[int, int]]:
    raw = sorted((m.start(), m.end()) for rx in rxs for m in rx.finditer(text or ""))
    merged: list[list[int]] = []
    for s, e in raw:
        if merged and s < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def screen_records(records: Sequence[Mapping[str, Any]]) -> ScreenResult:
    """Apply I5(b) and I6 to ERIC records; other sources pass unchanged."""
    spec = load_spec("inclusion_criteria")
    crit = {c["id"]: c for c in spec["criteria"]}
    rxs = [compile_rx(t) for t in crit["I5"]["terms"]["ai_terms"]]
    tau = int(crit["I6"]["threshold"]["tau_abstract_mentions"])
    kept: list[dict[str, Any]] = []
    excluded: dict[str, list[str]] = {KEY_NO_AI: [], KEY_PASSING: []}
    b_ex: list[str] = []
    b_in: list[str] = []
    for r in records:
        if r.get("source") != "eric":
            kept.append(dict(r))
            continue
        n_title = len(_spans(rxs, r.get("title") or ""))
        n_abs = len(_spans(rxs, r.get("abstract") or ""))
        if n_title + n_abs == 0:
            excluded[KEY_NO_AI].append(r["record_id"])
        elif n_title == 0 and n_abs < tau:
            excluded[KEY_PASSING].append(r["record_id"])
            b_ex.append(r["record_id"])
        else:
            if n_title > 0 and n_abs == 0:
                b_in.append(r["record_id"])
            kept.append(dict(r))
    return ScreenResult(kept, excluded, sorted(b_ex), sorted(b_in), tau, spec["version"])


KEY_NON_ENGLISH = "non_english"


@dataclass(frozen=True)
class LanguageResult:
    kept: list[dict[str, Any]]
    excluded: dict[str, list[str]]       # source -> record ids excluded by either rule
    by_rule: dict[str, list[str]]        # "script" / "function_words" -> record ids
    min_tokens: int
    min_ratio: float
    max_non_latin_share: float
    criteria_version: str


def function_word_ratio(text: str, words: frozenset[str], rx: re.Pattern[str]) -> tuple[int, float]:
    """(number of word tokens, share of them that are English function words)."""
    toks = [m.group(0).lower() for m in rx.finditer(text)]
    if not toks:
        return 0, 0.0
    return len(toks), sum(1 for t in toks if t in words) / len(toks)


@lru_cache(maxsize=None)
def _is_latin_letter(ch: str) -> bool:
    return unicodedata.name(ch, "").startswith("LATIN")


def non_latin_share(text: str) -> float:
    """Share of alphabetic characters that are not Latin script (0.0 when there are none)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if not _is_latin_letter(c)) / len(letters)


def language_check(records: Sequence[Mapping[str, Any]]) -> LanguageResult:
    """Build-time language check (inclusion_criteria I3 ``build_check``), applied to all sources.

    Rule A: non-Latin alphabetic characters are more than ``max_non_latin_share`` of the letters.
    Rule B (records passing A): at least ``min_word_tokens`` Latin tokens and an English
    function-word ratio below ``min_function_word_ratio``. Shorter abstracts are left alone by B.
    """
    spec = load_spec("inclusion_criteria")
    check = [c for c in spec["criteria"] if c["id"] == "I3"][0]["build_check"]
    a, b = check["rule_a_script"], check["rule_b_function_words"]
    rx = re.compile(b["token_regex"])
    words = frozenset(b["function_words"])
    kept: list[dict[str, Any]] = []
    excluded: dict[str, list[str]] = {"openalex": [], "eric": []}
    by_rule: dict[str, list[str]] = {"script": [], "function_words": []}
    for r in records:
        text = r.get("abstract") or ""
        if non_latin_share(text) > a["max_non_latin_share"]:
            excluded[r["source"]].append(r["record_id"])
            by_rule["script"].append(r["record_id"])
            continue
        n, ratio = function_word_ratio(text, words, rx)
        if n >= b["min_word_tokens"] and ratio < b["min_function_word_ratio"]:
            excluded[r["source"]].append(r["record_id"])
            by_rule["function_words"].append(r["record_id"])
        else:
            kept.append(dict(r))
    return LanguageResult(kept, excluded, by_rule, b["min_word_tokens"], b["min_function_word_ratio"],
                          a["max_non_latin_share"], spec["version"])
