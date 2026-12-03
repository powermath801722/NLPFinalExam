"""EDUINTEL deduplication helpers (standard library only).

Reference implementation for the `deduplication-record-linkage` skill.
Copy or import these functions into `pipeline/acquisition/` (for example
`pipeline/acquisition/dedup.py`); keep the behaviour and the tests in sync.

Rules implemented (docs/academic-datasets.md §4.3, docs/research-methodology.md §2.5):
  1. exact match on the normalised DOI;
  2. exact match on normalised title + year (|year difference| <= 1);
  3. fuzzy title match: auto-merge at similarity >= 0.95 and |year diff| <= 1;
     0.90-0.95 goes to manual review and needs a shared first-author surname.
Every decision is returned as a log entry; nothing is merged silently.

The thresholds are untested defaults and must be validated on a
hand-labelled sample of pairs before they are trusted.

Run the self-tests with:
    .venv/bin/python .claude/skills/deduplication-record-linkage/dedup.py
"""

from __future__ import annotations

import html
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Iterable

AUTO_MERGE = 0.95
REVIEW_FLOOR = 0.90

_DOI_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi.org/",
    "dx.doi.org/",
    "doi:",
)
_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_DOI_IN_URL_RE = re.compile(r"doi\.org/(10\.\d{4,9}/[^\s?#]+)", re.IGNORECASE)
_LEADING_ARTICLE_RE = re.compile(r"^(the|a|an) ")


def normalise_doi(raw: str | None) -> str | None:
    """Lower-case a DOI, strip URL/`doi:` prefixes, whitespace and trailing punctuation.

    Returns None when the value is empty or does not look like a DOI.
    """
    if not raw:
        return None
    doi = html.unescape(raw).strip().lower()
    for prefix in _DOI_PREFIXES:
        if doi.startswith(prefix):
            doi = doi[len(prefix):]
            break
    doi = doi.strip().rstrip(".,;:)]}>\"'")
    return doi if _DOI_RE.match(doi) else None


def doi_from_eric_url(url: str | None) -> str | None:
    """ERIC has no `doi` field; take a DOI from `url` only if it contains doi.org/10."""
    if not url:
        return None
    m = _DOI_IN_URL_RE.search(url)
    return normalise_doi(m.group(1)) if m else None


def normalise_title(raw: str | None) -> str:
    """HTML-unescape, NFKC, strip diacritics, casefold, drop punctuation,
    collapse whitespace and drop one leading 'the/a/an'."""
    if not raw:
        return ""
    text = unicodedata.normalize("NFKC", html.unescape(raw))
    text = "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    )
    text = text.casefold()
    text = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text)
    text = " ".join(text.split())
    return _LEADING_ARTICLE_RE.sub("", text, count=1)


def title_similarity(a: str, b: str) -> float:
    """Token-sort similarity in [0, 1] on normalised titles (stdlib difflib).

    A stand-in for rapidfuzz.fuzz.token_sort_ratio / 100 so the helper has no
    dependency; scores are close but not identical, so re-validate thresholds
    if you swap implementations.
    """
    ta = " ".join(sorted(normalise_title(a).split()))
    tb = " ".join(sorted(normalise_title(b).split()))
    if not ta or not tb:
        return 0.0
    return SequenceMatcher(None, ta, tb).ratio()


def first_author_surname(authors: Iterable[str] | None) -> str | None:
    """Surname of the first author ('Last, First' or 'First Last'), normalised."""
    for name in authors or []:
        name = (name or "").strip()
        if not name:
            continue
        surname = name.split(",")[0] if "," in name else name.split()[-1]
        return normalise_title(surname) or None
    return None


def compare(a: dict, b: dict) -> dict:
    """Compare two records and return a decision log entry.

    Records use the snapshot schema keys: id, doi, title, year, authors (list of
    names). Returns {"pair": [id_a, id_b], "decision": "merge"|"review"|"distinct",
    "rule": ..., "score": float|None}.
    """
    pair = [a.get("id"), b.get("id")]
    doi_a, doi_b = normalise_doi(a.get("doi")), normalise_doi(b.get("doi"))
    if doi_a and doi_b:
        if doi_a == doi_b:
            return {"pair": pair, "decision": "merge", "rule": "doi_exact", "score": 1.0}
        # Two different DOIs: still check for preprint vs published versions below,
        # but never auto-merge them; at most send to review.
    ya, yb = a.get("year"), b.get("year")
    if ya is None or yb is None or abs(int(ya) - int(yb)) > 1:
        return {"pair": pair, "decision": "distinct", "rule": "year_gap", "score": None}
    na, nb = normalise_title(a.get("title")), normalise_title(b.get("title"))
    different_dois = bool(doi_a and doi_b)
    if na and na == nb:
        decision = "review" if different_dois else "merge"
        return {"pair": pair, "decision": decision, "rule": "title_year_exact", "score": 1.0}
    score = round(title_similarity(na, nb), 4)
    same_author = (
        first_author_surname(a.get("authors")) is not None
        and first_author_surname(a.get("authors")) == first_author_surname(b.get("authors"))
    )
    if score >= AUTO_MERGE and not different_dois:
        return {"pair": pair, "decision": "merge", "rule": "title_fuzzy", "score": score}
    if score >= REVIEW_FLOOR and same_author:
        return {"pair": pair, "decision": "review", "rule": "title_fuzzy_author", "score": score}
    return {"pair": pair, "decision": "distinct", "rule": "below_threshold", "score": score}


SOURCE_PRECEDENCE = ("openalex", "eric", "crossref", "semanticscholar", "arxiv", "pubmed")


def choose_canonical(records: list[dict]) -> dict:
    """Pick the record to keep: has DOI and abstract, then source precedence
    (OpenAlex over ERIC), then published over preprint, then smallest id."""

    def key(r: dict):
        src = r.get("source", "")
        rank = SOURCE_PRECEDENCE.index(src) if src in SOURCE_PRECEDENCE else len(SOURCE_PRECEDENCE)
        return (
            0 if normalise_doi(r.get("doi")) else 1,
            0 if r.get("abstract") else 1,
            1 if r.get("type") == "preprint" else 0,
            rank,
            str(r.get("id")),
        )

    return sorted(records, key=key)[0]


# --------------------------------------------------------------------------- tests
def _self_test() -> None:
    assert normalise_doi("https://doi.org/10.1186/S41239-019-0171-0") == "10.1186/s41239-019-0171-0"
    assert normalise_doi("http://dx.doi.org/10.3102/0034654315581420.") == "10.3102/0034654315581420"
    assert normalise_doi("doi: 10.1037/a0037123") == "10.1037/a0037123"
    assert normalise_doi("  10.1016/J.LINDIF.2023.102274 ") == "10.1016/j.lindif.2023.102274"
    assert normalise_doi("not a doi") is None
    assert normalise_doi("") is None and normalise_doi(None) is None
    assert doi_from_eric_url("http://dx.doi.org/10.1177/0735633120952063") == "10.1177/0735633120952063"
    assert doi_from_eric_url("https://example.org/paper.pdf") is None

    assert normalise_title("Teachers&apos; Attitudes toward ChatGPT") == "teachers attitudes toward chatgpt"
    assert normalise_title("The Effectiveness of Intelligent Tutoring Systems: A Meta-Analytic Review") == (
        "effectiveness of intelligent tutoring systems a meta analytic review"
    )
    assert normalise_title("Évaluation   de l'IA") == "evaluation de l ia"
    assert normalise_title(None) == ""

    a = {"id": "openalex:W1", "doi": "https://doi.org/10.1234/X", "title": "AI tutors", "year": 2024}
    b = {"id": "eric:EJ1", "doi": "10.1234/x", "title": "Something else", "year": 2020}
    assert compare(a, b)["decision"] == "merge" and compare(a, b)["rule"] == "doi_exact"

    c = {"id": "openalex:W2", "doi": None, "title": "The Impact of ChatGPT on Writing", "year": 2024}
    d = {"id": "eric:EJ2", "doi": None, "title": "Impact of ChatGPT on writing.", "year": 2023}
    assert compare(c, d)["rule"] == "title_year_exact"
    e = dict(d, year=2021)
    assert compare(c, e)["decision"] == "distinct"

    f = {"id": "x1", "title": "Generative AI and student learning outcomes in higher education",
         "year": 2025, "authors": ["Smith, J."]}
    g = {"id": "x2", "title": "Generative AI and student learning outcome in higher education",
         "year": 2025, "authors": ["Jane Smith"]}
    res = compare(f, g)
    assert res["decision"] == "merge" and res["score"] >= AUTO_MERGE, res
    h = {"id": "x3", "title": "Generative AI and teacher workload in secondary schools", "year": 2025}
    assert compare(f, h)["decision"] == "distinct"

    # Different DOIs with identical titles (preprint vs published) -> review, never auto-merge.
    p = {"id": "p", "doi": "10.48550/arxiv.1", "title": "AI feedback on essays", "year": 2024}
    q = {"id": "q", "doi": "10.1000/journal.1", "title": "AI feedback on essays", "year": 2025}
    assert compare(p, q)["decision"] == "review"

    keep = choose_canonical([
        {"id": "eric:EJ9", "source": "eric", "doi": "10.1234/a", "abstract": "text"},
        {"id": "openalex:W9", "source": "openalex", "doi": "10.1234/a", "abstract": "text"},
        {"id": "openalex:W8", "source": "openalex", "doi": None, "abstract": "text"},
    ])
    assert keep["id"] == "openalex:W9"
    print("dedup.py self-tests passed")


if __name__ == "__main__":
    _self_test()
