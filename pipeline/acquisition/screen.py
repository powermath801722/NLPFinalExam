"""Retraction removal, abstract checks and rule-based screening with a PRISMA-style flow.

Order (each record is counted once, at its first failing step):
  1. identified (per source) -> duplicates removed (see ``dedup``);
  2. removed before screening: retracted, then missing abstract;
  3. screened: I1 abstract < 50 words, I2 outside window, I3 non-English,
     I4 document type, I5 not about education.
This is automated, rule-based screening on titles and abstracts; EDUINTEL is not a
PRISMA-compliant systematic review.
"""

from __future__ import annotations

from typing import Any

from pipeline.acquisition.normalize import word_count

MIN_ABSTRACT_WORDS = 50
WINDOW = (2015, 2026)
EXCLUSION_REASONS = (
    "abstract_under_50_words",
    "outside_window_2015_2026",
    "non_english",
    "document_type_not_article_or_review",
    "not_about_education",
)


def retraction_list(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split into ``(not_retracted, retracted_listing)``; the listing holds id, DOI, title, year."""
    keep: list[dict[str, Any]] = []
    gone: list[dict[str, Any]] = []
    for r in records:
        if r.get("is_retracted"):
            gone.append({"record_id": r["record_id"], "doi": r.get("doi"), "title": r.get("title"),
                         "publication_year": r.get("publication_year"), "source": r["source"],
                         "cited_by_count": r.get("cited_by_count"), "cited_by_as_of": r.get("cited_by_as_of")})
        else:
            keep.append(r)
    return keep, sorted(gone, key=lambda x: x["record_id"])


def screen_record(r: dict[str, Any]) -> str | None:
    """First failing screening criterion for a record with an abstract, or None if included."""
    if word_count(r.get("abstract")) < MIN_ABSTRACT_WORDS:
        return "abstract_under_50_words"
    y = r.get("publication_year")
    if y is None or not (WINDOW[0] <= int(y) <= WINDOW[1]):
        return "outside_window_2015_2026"
    if (r.get("language") or "").lower() != "en":
        return "non_english"
    if r.get("type") not in ("article", "review"):
        return "document_type_not_article_or_review"
    if r["source"] == "eric":
        return None  # ERIC is education-specific by construction
    if not r.get("openalex_topics"):
        return "not_about_education"  # the query's primary-topic filter (T14414) is the education criterion
    return None


def screen(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    """Run retraction/abstract/screening steps on deduplicated records.

    Returns ``(included, counts, retracted_listing)`` where ``counts`` has retracted, no_abstract, screened,
    excluded_by_reason (all five reasons, zero-filled), included and per-source splits.
    """
    not_retracted, retracted = retraction_list(records)
    n_retracted = len(retracted)
    with_abs = [r for r in not_retracted if r.get("abstract")]
    no_abstract = len(not_retracted) - len(with_abs)
    excluded = {k: 0 for k in EXCLUSION_REASONS}
    excluded_src: dict[str, dict[str, int]] = {k: {} for k in EXCLUSION_REASONS}
    included: list[dict[str, Any]] = []
    for r in with_abs:
        reason = screen_record(r)
        if reason is None:
            included.append(r)
        else:
            excluded[reason] += 1
            excluded_src[reason][r["source"]] = excluded_src[reason].get(r["source"], 0) + 1
    counts = {
        "retracted": n_retracted,
        "no_abstract": no_abstract,
        "screened": len(with_abs),
        "excluded_by_reason": excluded,
        "excluded_by_reason_and_source": excluded_src,
        "included": len(included),
    }
    return sorted(included, key=lambda r: r["record_id"]), counts, retracted
