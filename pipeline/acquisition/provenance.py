"""Snapshot serialisation, flow counts, coverage report, query registry and manifest builders.

All functions are pure (they return dicts or strings); ``run.py`` does the file I/O.
"""

from __future__ import annotations

import json
from typing import Any

from pipeline.acquisition.client import Page

SNAPSHOT_SCHEMA = "eduintel/snapshot"
SNAPSHOT_SCHEMA_VERSION = "1.0.0"
ATTRIBUTION = {
    "openalex": "Data from OpenAlex (openalex.org), CC0",
    "eric": "Bibliographic data from ERIC (eric.ed.gov), Institute of Education Sciences, U.S. Department of Education",
}
HONESTY_STATEMENT = (
    "This diagram follows the layout of the PRISMA 2020 flow diagram so that readers can see how records were "
    "selected. EDUINTEL is not a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening "
    "was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. "
    "No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out."
)


def canonical_dumps(obj: Any) -> str:
    """Deterministic JSON text (sorted keys, no indent, compact separators) plus a trailing newline."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=None, separators=(",", ":")) + "\n"


def build_snapshot(records: list[dict[str, Any]], snapshot_date: str, snapshot_id: str) -> dict[str, Any]:
    """Snapshot envelope holding the included records only, sorted by ``record_id``."""
    recs = sorted(records, key=lambda r: r["record_id"])
    return {"schema": SNAPSHOT_SCHEMA, "schema_version": SNAPSHOT_SCHEMA_VERSION, "snapshot_id": snapshot_id,
            "snapshot_date": snapshot_date, "n_records": len(recs), "records": recs}


def licence_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Count of each distinct source-reported licence string ("(none)" when absent), sorted by key."""
    out: dict[str, int] = {}
    for r in rows:
        k = r.get("license") or "(none)"
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


def split_abstracts(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Separate abstract text from metadata: returns (records without ``abstract``, id -> abstract block)."""
    meta: list[dict[str, Any]] = []
    abstracts: dict[str, Any] = {}
    for r in records:
        m = {k: v for k, v in r.items() if k != "abstract"}
        meta.append(m)
        abstracts[r["record_id"]] = {"abstract": r.get("abstract"), "abstract_source": r.get("abstract_source"),
                                     "abstract_provenance": r.get("abstract_provenance")}
    return meta, abstracts


def _stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_abs: dict[str, int] = {}
    for r in rows:
        if r.get("abstract"):
            k = r.get("abstract_source") or "unknown"
            by_abs[k] = by_abs.get(k, 0) + 1
    return {
        "n_records": len(rows),
        "n_with_abstract": dict(sorted(by_abs.items())),
        "n_metadata_only": sum(1 for r in rows if not r.get("abstract")),
        "n_with_doi": sum(1 for r in rows if r.get("doi")),
        "n_with_venue": sum(1 for r in rows if r.get("venue")),
        "n_with_institution": sum(1 for r in rows if r.get("institutions")),
        "n_with_ror_institution": sum(1 for r in rows if any(i.get("ror") for i in r.get("institutions") or [])),
        "n_with_country": sum(1 for r in rows if r.get("countries")),
        "n_peer_reviewed_flag_known": sum(1 for r in rows if r.get("peer_reviewed") is not None),
        "n_oa": sum(1 for r in rows if r.get("is_oa") is True),
        "n_fulltext_link": sum(1 for r in rows if r.get("oa_url")),
        "n_abstract_rights_open": sum(1 for r in rows if r.get("abstract_rights_tier") == "open"),
        "n_abstract_rights_restricted": sum(1 for r in rows if r.get("abstract_rights_tier") == "restricted"),
        "licence_counts": licence_counts(rows),
    }


def build_coverage(records: list[dict[str, Any]], retrieved: list[dict[str, Any]], snapshot_date: str) -> dict[str, Any]:
    """Coverage by source and year for the included records, plus totals for all retrieved records."""

    def group(rows: list[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for src in sorted({r["source"] for r in rows}):
            srows = [r for r in rows if r["source"] == src]
            years = sorted({r.get("publication_year") for r in srows if r.get("publication_year") is not None})
            out[src] = {"total": _stats(srows),
                        "by_year": {str(y): _stats([r for r in srows if r.get("publication_year") == y]) for y in years}}
        return out

    return {"schema": "eduintel/coverage_report", "schema_version": "1.0.0", "snapshot_date": snapshot_date,
            "note": "Counts are measured on the records in this file's scope; 'included' = in the snapshot, "
                    "'retrieved' = all normalised records before deduplication.",
            "included": group(records), "retrieved": group(retrieved)}


def build_flow(*, oa_reported_total: int, oa_identified: int, eric_reported_total: int, eric_identified: int,
               eric_missing_year: int, dedup_counts: dict[str, int], screen_counts: dict[str, Any],
               included: list[dict[str, Any]], snapshot_date: str) -> dict[str, Any]:
    """PRISMA-style flow counts with arithmetic checks (EDUINTEL is not a systematic review)."""
    identified_total = oa_identified + eric_identified
    after_dedup = dedup_counts["records_out"]
    dups = dedup_counts["duplicates_doi"] + dedup_counts["duplicates_title"]
    inc_src: dict[str, int] = {}
    inc_year: dict[str, dict[str, int]] = {}
    for r in included:
        inc_src[r["source"]] = inc_src.get(r["source"], 0) + 1
        y = str(r["publication_year"])
        inc_year.setdefault(y, {})
        inc_year[y][r["source"]] = inc_year[y].get(r["source"], 0) + 1
    excl_total = sum(screen_counts["excluded_by_reason"].values())
    checks = {
        "identified_minus_duplicates_equals_after_dedup": identified_total - dups == after_dedup,
        "after_dedup_minus_removed_equals_screened":
            after_dedup - screen_counts["retracted"] - screen_counts["no_abstract"] == screen_counts["screened"],
        "screened_minus_excluded_equals_included": screen_counts["screened"] - excl_total == screen_counts["included"],
        "included_by_source_sums_to_included": sum(inc_src.values()) == screen_counts["included"],
    }
    flow = {
        "schema": "eduintel/flow_counts", "schema_version": "1.0.0", "snapshot_date": snapshot_date,
        "honesty_statement": HONESTY_STATEMENT,
        "identification": {
            "openalex": {"query_id": "oa-core-v1", "api_reported_total": oa_reported_total, "identified_sampled": oa_identified},
            "eric": {"query_id": "eric-v1", "api_reported_total": eric_reported_total, "identified_sampled": eric_identified,
                     "fetched_without_publication_year": eric_missing_year},
            "identified_total": identified_total,
        },
        "removed_before_screening": {
            "duplicates_doi": dedup_counts["duplicates_doi"],
            "duplicates_title": dedup_counts["duplicates_title"],
            "duplicates_total": dups,
            "after_deduplication": after_dedup,
            "retracted": screen_counts["retracted"],
            "no_abstract": screen_counts["no_abstract"],
        },
        "dedup_review_pending": dedup_counts["review_pending"],
        "screened": screen_counts["screened"],
        "excluded_by_reason": screen_counts["excluded_by_reason"],
        "excluded_by_reason_and_source": screen_counts["excluded_by_reason_and_source"],
        "excluded_total": excl_total,
        "included": screen_counts["included"],
        "included_by_source": dict(sorted(inc_src.items())),
        "included_by_year": {y: dict(sorted(v.items())) for y, v in sorted(inc_year.items())},
        "included_with_eric_duplicate": sum(1 for r in included if any(a.startswith("ERIC:") for a in r.get("also_in", []))),
        "checks": checks,
    }
    if not all(checks.values()):
        raise AssertionError(f"flow arithmetic check failed: {checks}")
    return flow


def page_entry(page: Page, page_no: int, root_len: int, **extra: Any) -> dict[str, Any]:
    """Manifest entry for one stored raw page (hash of the stored .json.gz file)."""
    e = {"page": page_no, "sha256": page.sha256, "http_status": page.http_status, "retries_429": page.retries_429,
         "stored_path": page.stored_path[root_len:].lstrip("/"), "url": page.url, "retrieved_at": page.retrieved_at}
    e.update(extra)
    return e
