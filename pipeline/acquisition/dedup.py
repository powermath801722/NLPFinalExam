"""EDUINTEL deduplication helpers (standard library only).

Copied from .claude/skills/deduplication-record-linkage/dedup.py (self-tests kept) and
extended with ``deduplicate`` (union-find, never two DOIs in a group, short-title guard).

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


SHORT_TITLE_TOKENS = 4  # titles this short need a matching first author to auto-merge
YEAR_WINDOW = 1
LOG_FLOOR = 0.85        # "distinct but close" pairs at or above this score are logged
SIMILARITY_IMPL = "difflib.SequenceMatcher.ratio on token-sorted normalised titles"


def _cmp_view(r: dict) -> dict:
    """Adapt a snapshot record to the keys ``compare`` expects."""
    return {"id": r["record_id"], "doi": r.get("doi"), "title": r.get("title"),
            "year": r.get("publication_year"), "authors": r.get("authors")}


def _decide(a: dict, b: dict) -> dict:
    """``compare`` plus the short-title guard: <= 4 tokens need the same first author."""
    res = compare(_cmp_view(a), _cmp_view(b))
    if res["decision"] == "merge" and res["rule"] in ("title_year_exact", "title_fuzzy"):
        if len(normalise_title(a.get("title")).split()) <= SHORT_TITLE_TOKENS:
            sa, sb = first_author_surname(a.get("authors")), first_author_surname(b.get("authors"))
            if not (sa and sa == sb):
                res = dict(res, decision="review", rule="title_fuzzy_author", note="short title, author mismatch")
    return res


def _tokens(r: dict) -> frozenset[str]:
    return frozenset(normalise_title(r.get("title")).split())


def find_candidate_pairs(records: list[dict]) -> list[tuple[int, int]]:
    """Index pairs (i < j) within |year diff| <= 1 whose title token Jaccard >= 0.5.

    The Jaccard pre-filter only avoids needless ``SequenceMatcher`` calls; any pair
    reaching the 0.90 similarity floor shares far more than half its tokens.
    """
    by_year: dict[int, list[int]] = {}
    toks = [_tokens(r) for r in records]
    for i, r in enumerate(records):
        y = r.get("publication_year")
        if y is not None:
            by_year.setdefault(int(y), []).append(i)
    pairs: set[tuple[int, int]] = set()
    for y, idxs in by_year.items():
        for i in idxs:
            for yy in (y, y + 1):
                for j in by_year.get(yy, []):
                    if j == i or (yy == y and j < i):
                        continue
                    a, b = (i, j) if i < j else (j, i)
                    ta, tb = toks[a], toks[b]
                    if not ta or not tb:
                        continue
                    if len(ta & tb) / len(ta | tb) >= 0.5:
                        pairs.add((a, b))
    return sorted(pairs)


def deduplicate(records: list[dict], snapshot_date: str) -> tuple[list[dict], list[dict], dict]:
    """Deduplicate a list of normalised records.

    Pass 1 groups by normalised DOI; passes 2-3 compare candidate pairs by title
    (``compare``). Merges are applied with union-find but a group may never hold two
    different DOIs (a blocked merge is logged as ``review``). The canonical record
    comes from ``choose_canonical`` (OpenAlex over ERIC); the others' ids go to
    ``also_in`` and ERIC-only fields are copied onto the canonical record when it
    lacks them.

    Returns ``(kept_records, log_entries, counts)`` with deterministic ordering.
    """
    recs = sorted(records, key=lambda r: r["record_id"])
    parent = list(range(len(recs)))
    group_dois: dict[int, set[str]] = {}
    for i, r in enumerate(recs):
        group_dois[i] = {r["doi"]} if r.get("doi") else set()

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def try_union(i: int, j: int) -> str:
        """Return "new" (groups joined), "same" (already one group) or "blocked" (two DOIs)."""
        ri, rj = find(i), find(j)
        if ri == rj:
            return "same"
        if len(group_dois[ri] | group_dois[rj]) > 1:
            return "blocked"
        keep, drop = (ri, rj) if ri < rj else (rj, ri)
        parent[drop] = keep
        group_dois[keep] = group_dois[ri] | group_dois[rj]
        return "new"

    log: list[dict] = []

    def entry(i: int, j: int, res: dict, kept: str | None = None, note: str | None = None) -> dict:
        ids = sorted([recs[i]["record_id"], recs[j]["record_id"]])
        e = {"pair": ids, "decision": res["decision"], "rule": res["rule"], "score": res.get("score"),
             "kept": kept, "reviewed_by": None, "snapshot": snapshot_date}
        if note or res.get("note"):
            e["note"] = note or res.get("note")
        return e

    # Pass 1: exact DOI
    by_doi: dict[str, list[int]] = {}
    for i, r in enumerate(recs):
        if r.get("doi"):
            by_doi.setdefault(r["doi"], []).append(i)
    doi_merges = 0
    doi_pairs: set[tuple[int, int]] = set()
    for doi in sorted(by_doi):
        idxs = by_doi[doi]
        for k in range(1, len(idxs)):
            try_union(idxs[0], idxs[k])
            doi_pairs.add((idxs[0], idxs[k]))
            doi_merges += 1
    doi_pair_log = [(i, j) for i, j in sorted(doi_pairs)]
    # Pass 2-3: titles
    pending = []
    for i, j in find_candidate_pairs(recs):
        if (i, j) in doi_pairs:
            continue
        res = _decide(recs[i], recs[j])
        if res["decision"] == "distinct" and (res.get("score") or 0) < LOG_FLOOR:
            continue
        pending.append((i, j, res))
    pending.sort(key=lambda t: (-(t[2].get("score") or 0), recs[t[0]]["record_id"], recs[t[1]]["record_id"]))
    title_merges = 0
    title_entries = []
    review_entries = []
    for i, j, res in pending:
        if res["decision"] == "merge":
            outcome = try_union(i, j)
            if outcome == "new":
                title_merges += 1
                title_entries.append((i, j, res))
            elif outcome == "same":  # already joined through another pair: logged, not counted as a merge
                review_entries.append(entry(i, j, dict(res, decision="merge_transitive"),
                                            note="already in the same group via another merge"))
            else:
                review_entries.append(entry(i, j, dict(res, decision="review"), note="blocked: group would hold two DOIs"))
        else:  # review, or distinct-but-close (logged only)
            review_entries.append(entry(i, j, res))
    # Build groups and choose canonicals
    groups: dict[int, list[int]] = {}
    for i in range(len(recs)):
        groups.setdefault(find(i), []).append(i)
    kept: list[dict] = []
    canon_of: dict[str, str] = {}
    for members in groups.values():
        rows = [recs[m] for m in members]
        canon_view = choose_canonical([{"id": r["record_id"], "source": r["source"], "doi": r.get("doi"),
                                        "abstract": r.get("abstract"), "type": r.get("type")} for r in rows])
        canon = dict(next(r for r in rows if r["record_id"] == canon_view["id"]))
        others = [r for r in rows if r["record_id"] != canon["record_id"]]
        canon["also_in"] = sorted(r["record_id"] for r in others)
        canon["query_ids"] = sorted({r["query_id"] for r in rows})
        canon["is_retracted"] = any(r.get("is_retracted") for r in rows)
        canon_of[canon["record_id"]] = canon["record_id"]
        for r in others:
            canon_of[r["record_id"]] = canon["record_id"]
            for k in ("subjects", "peer_reviewed", "education_level", "publication_types", "abstract_provenance"):
                if canon.get(k) in (None, []) and r.get(k) not in (None, []):
                    canon[k] = r[k]
            if not canon.get("doi") and r.get("doi"):
                canon["doi"] = r["doi"]
        kept.append(canon)
    kept.sort(key=lambda r: r["record_id"])
    for i, j in doi_pair_log:
        res = {"decision": "merge", "rule": "doi_exact", "score": 1.0}
        log.append(entry(i, j, res, kept=canon_of[recs[i]["record_id"]]))
    for i, j, res in title_entries:
        log.append(entry(i, j, res, kept=canon_of[recs[i]["record_id"]]))
    log.extend(review_entries)
    log.sort(key=lambda e: (e["decision"], e["rule"], e["pair"]))
    counts = {
        "duplicates_doi": sum(1 for e in log if e["decision"] == "merge" and e["rule"] == "doi_exact"),
        "duplicates_title": sum(1 for e in log if e["decision"] == "merge" and e["rule"] != "doi_exact"),
        "merge_transitive_pairs": sum(1 for e in log if e["decision"] == "merge_transitive"),
        "review_pending": sum(1 for e in log if e["decision"] == "review"),
        "distinct_close_logged": sum(1 for e in log if e["decision"] == "distinct"),
        "records_in": len(recs),
        "records_out": len(kept),
    }
    return kept, log, counts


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
