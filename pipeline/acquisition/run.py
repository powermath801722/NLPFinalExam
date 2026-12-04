"""Orchestrates the whole acquisition run: fetch, normalise, deduplicate, screen, write outputs.

Developer machine only. Keyless OpenAlex (about 1 request/s); no credential is read or written.
"""

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline.acquisition import eric, openalex
from pipeline.acquisition.client import BudgetExhausted, Fetcher, sha256_file, utc_now_iso
from pipeline.acquisition.dedup import AUTO_MERGE, REVIEW_FLOOR, SIMILARITY_IMPL, YEAR_WINDOW, deduplicate
from pipeline.acquisition.normalize import ERIC_LICENCE_NOTE, normalise_eric, normalise_openalex
from pipeline.acquisition.provenance import (ATTRIBUTION, build_coverage, build_flow, build_snapshot,
                                              canonical_dumps, page_entry, split_abstracts)
from pipeline.acquisition.screen import screen

ROOT = Path(__file__).resolve().parents[2]


NOTICE = """# Notice: third-party abstracts

`abstracts-*.json` in this folder holds abstract text reconstructed from OpenAlex (`abstract_inverted_index`)
and supplied by ERIC. Rights in these abstracts remain with their authors and publishers; they are not covered by
any EDUINTEL licence. They are used here only as a build input for non-commercial, scholarly NLP, are not
offered as a bulk export, and appear on the site only under the display rules in `docs/data-licensing.md`.

Requests to remove or correct an abstract: open an issue at https://github.com/powermath801722/NLPFinalExam/issues
with the label `takedown` (copyright), `privacy` or `correction`, giving the record id. Do not post sensitive
details. This notice is a design stance for a course project and is not legal advice.
"""


def _git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 text, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: Any) -> None:
    """Write canonical JSON (sorted keys, compact) with a trailing newline."""
    write_text(path, canonical_dumps(obj))


def queries_registry(snapshot_date: str) -> dict[str, Any]:
    """The ``queries.json`` content: exact query strings and URL templates (no credentials)."""
    return {"schema": "eduintel/queries", "schema_version": "1.0.0", "snapshot_date": snapshot_date, "queries": [
        {"query_id": openalex.COUNTS_QUERY_ID, "source": "openalex",
         "description": "Per-year counts of the oa-core-v1 precision query (group_by=publication_year, include_pulled=true).",
         "filter": openalex.CORE_FILTER, "url_template": openalex.counts_url()},
        {"query_id": openalex.QUERY_ID, "source": "openalex",
         "description": "OpenAlex precision query: AI terms in title, primary topic T14414 'Artificial Intelligence in "
                        "Education', has abstract, 2015-2026, English, article|review, no citation floor; per-year "
                        "seeded sample (ADR-0003).",
         "filter": openalex.CORE_FILTER, "select": openalex.SELECT, "url_template": openalex.url_template(),
         "sampling": {"method": "OpenAlex sample+seed per publication_year, page-based paging",
                      "seed": openalex.OPENALEX_SEED, "target_total": openalex.TARGET_TOTAL,
                      "min_per_year": openalex.MIN_PER_YEAR, "per_page": openalex.PER_PAGE}},
        {"query_id": eric.QUERY_ID, "source": "eric",
         "description": "ERIC peer-reviewed records matching the AI terms, 2015-2026; all matches fetched, then a "
                        "seeded per-year proportional sample taken locally (ADR-0003).",
         "search": eric.SEARCH, "fields": eric.FIELDS, "url_template": eric.url_template(),
         "sampling": {"method": "local per-year proportional sample, ranked by sha256(seed:id)",
                      "seed": eric.ERIC_SEED, "target_total": eric.TARGET_TOTAL, "rows": eric.ROWS}},
    ]}


def run(root: Path, snapshot_date: str, *, fetcher: Fetcher | None = None) -> dict[str, Any]:
    """Execute the pull and write every output; returns the flow counts."""
    root_len = len(str(root))
    snapshot_id = f"{snapshot_date}-v1"
    raw_dir = root / "data" / "raw" / snapshot_date
    meta_dir = root / "data" / "metadata"
    f = fetcher or Fetcher(raw_dir)
    started = utc_now_iso()

    # --- OpenAlex
    counts_page, year_counts = openalex.fetch_year_counts(f)
    allocation = openalex.allocate(year_counts)
    oa_pages = openalex.fetch_samples(f, allocation)
    oa_works = openalex.extract_works(oa_pages)
    oa_records = [normalise_openalex(w, query_id=openalex.QUERY_ID, retrieved_at=ts) for w, ts in oa_works]
    oa_total = sum(year_counts.values())

    # --- ERIC
    eric_pages, eric_total = eric.fetch_all(f)
    eric_docs = eric.extract_docs(eric_pages)
    ids, eric_year_counts, eric_alloc = eric.sample_ids([d for d, _ in eric_docs])
    idset = set(ids)
    eric_records = [normalise_eric(d, query_id=eric.QUERY_ID, retrieved_at=ts) for d, ts in eric_docs if d["id"] in idset]
    eric_missing_year = sum(1 for d, _ in eric_docs if not str(d.get("publicationdateyear") or "").isdigit())

    # --- dedup, screen
    retrieved = oa_records + eric_records
    kept, dedup_log, dedup_counts = deduplicate(retrieved, snapshot_date)
    included, scr, retracted = screen(kept)
    flow = build_flow(oa_reported_total=counts_page.body["meta"]["count"], oa_identified=len(oa_records),
                      eric_reported_total=eric_total, eric_identified=len(eric_records),
                      eric_missing_year=eric_missing_year, dedup_counts=dedup_counts, screen_counts=scr,
                      included=included, snapshot_date=snapshot_date)
    flow["identification"]["openalex"]["years_population"] = {str(y): n for y, n in year_counts.items()}
    flow["identification"]["openalex"]["years_allocation"] = {str(y): n for y, n in allocation.items()}
    flow["identification"]["eric"]["years_population"] = {str(y): n for y, n in eric_year_counts.items()}
    flow["identification"]["eric"]["years_allocation"] = {str(y): n for y, n in eric_alloc.items()}

    # --- write outputs
    snap_path = root / "data" / "raw" / f"snapshot-{snapshot_date}.json"
    meta_records, abstracts = split_abstracts(included)
    write_text(snap_path, canonical_dumps(build_snapshot(meta_records, snapshot_date, snapshot_id)))
    snap_sha = sha256_file(snap_path)
    abs_path = root / "data" / "raw" / f"abstracts-{snapshot_date}.json"
    write_text(abs_path, canonical_dumps({"schema": "eduintel/abstracts", "schema_version": "1.0.0",
                                          "snapshot_id": snapshot_id, "snapshot_date": snapshot_date,
                                          "notice": "data/raw/NOTICE-third-party-abstracts.md",
                                          "abstracts": abstracts}))
    abs_sha = sha256_file(abs_path)
    write_text(root / "data" / "raw" / "NOTICE-third-party-abstracts.md", NOTICE)
    write_json(meta_dir / "dedup_log.json", {
        "schema": "eduintel/dedup_log", "schema_version": "1.0.0", "snapshot_date": snapshot_date,
        "thresholds": {"auto_merge": AUTO_MERGE, "review_floor": REVIEW_FLOOR, "year_window": YEAR_WINDOW,
                       "similarity_impl": SIMILARITY_IMPL,
                       "status": "untested defaults (not validated on >= 100 hand-labelled pairs)"},
        "counts": dedup_counts, "entries": dedup_log})
    write_json(meta_dir / "retracted.json", {
        "schema": "eduintel/retracted", "schema_version": "1.0.0", "snapshot_date": snapshot_date,
        "note": "Flagged is_retracted by OpenAlex at retrieval; excluded from the snapshot.",
        "n_retracted": len(retracted), "records": retracted})
    write_json(meta_dir / "flow_counts.json", flow)
    write_json(meta_dir / "coverage_report.json", build_coverage(included, retrieved, snapshot_date))
    write_json(meta_dir / "queries.json", queries_registry(snapshot_date))

    oa_page_entries = [page_entry(p, k, root_len, year=y) for y, k, p in oa_pages]
    eric_page_entries = [page_entry(p, i + 1, root_len, start=i * eric.ROWS) for i, p in enumerate(eric_pages)]
    status = _git(root, "status", "--porcelain")
    last = lambda pages: max(p.retrieved_at for p in pages)  # noqa: E731
    manifest = {
        "snapshot_id": snapshot_id,
        "snapshot_file": f"data/raw/snapshot-{snapshot_date}.json",
        "snapshot_sha256": snap_sha,
        "abstracts_file": f"data/raw/abstracts-{snapshot_date}.json",
        "abstracts_sha256": abs_sha,
        "created_at": utc_now_iso(),
        "run_started_at": started,
        "script": {"entry_point": "python -m pipeline.acquisition", "git_commit": _git(root, "rev-parse", "HEAD") or "unknown",
                   "dirty_worktree": bool(status)},
        "environment": {"python": platform.python_version(), "platform": sys.platform, "packages": {},
                        "api_key_used": {"openalex": False, "eric": False}},
        "seeds": {"openalex": openalex.OPENALEX_SEED, "eric": eric.ERIC_SEED},
        "window": {"from": openalex.WINDOW[0], "to": openalex.WINDOW[1], "language": "en", "types": ["article", "review"]},
        "queries": [
            {"query_id": openalex.COUNTS_QUERY_ID, "source": "openalex", "description": "per-year counts of oa-core-v1",
             "url_template": counts_page.url, "retrieved_at": counts_page.retrieved_at, "reported_total": counts_page.body["meta"]["count"],
             "records_retrieved": 0, "sampling": None, "pages": [page_entry(counts_page, 1, root_len)]},
            {"query_id": openalex.QUERY_ID, "source": "openalex", "description": "OpenAlex precision query, per-year seeded sample",
             "url_template": openalex.url_template(), "retrieved_at": min(p.retrieved_at for _, _, p in oa_pages),
             "retrieved_at_last": last([p for _, _, p in oa_pages]), "reported_total": oa_total,
             "records_retrieved": len(oa_records),
             "parameters": {"include_pulled": True, "per_page": openalex.PER_PAGE, "select": openalex.SELECT,
                            "population_by_year": {str(y): n for y, n in year_counts.items()},
                            "allocation_by_year": {str(y): n for y, n in allocation.items()}},
             "sampling": {"method": "sample+seed per year, page-based paging", "seed": openalex.OPENALEX_SEED,
                          "cap": openalex.TARGET_TOTAL, "order": "per-year allocation, then page 1..k",
                          "min_per_year": openalex.MIN_PER_YEAR},
             "pages": oa_page_entries},
            {"query_id": eric.QUERY_ID, "source": "eric", "description": "ERIC peer-reviewed AI query, local seeded sample",
             "url_template": eric.url_template(), "retrieved_at": min(p.retrieved_at for p in eric_pages),
             "retrieved_at_last": last(eric_pages), "reported_total": eric_total,
             "records_retrieved": len(eric_docs),
             "parameters": {"search": eric.SEARCH, "fields": eric.FIELDS, "rows": eric.ROWS,
                            "population_by_year": {str(y): n for y, n in eric_year_counts.items()},
                            "allocation_by_year": {str(y): n for y, n in eric_alloc.items()},
                            "records_sampled": len(eric_records)},
             "sampling": {"method": "local per-year proportional sample, rank by sha256(seed:id)",
                          "seed": eric.ERIC_SEED, "cap": eric.TARGET_TOTAL, "order": "ascending hash rank within year"},
             "pages": eric_page_entries},
        ],
        "dedup": {"log_file": "data/metadata/dedup_log.json",
                  "thresholds": {"auto_merge": AUTO_MERGE, "review_floor": REVIEW_FLOOR, "year_window": YEAR_WINDOW,
                                 "similarity_impl": SIMILARITY_IMPL},
                  "counts": dedup_counts},
        "counts": {"records_retrieved": len(retrieved), "records_after_dedup": len(kept),
                   "by_source": flow["included_by_source"], "retracted": scr["retracted"],
                   "with_abstract": sum(1 for r in kept if r.get("abstract")), "included": len(included)},
        "flow_file": "data/metadata/flow_counts.json",
        "coverage_file": "data/metadata/coverage_report.json",
        "queries_file": "data/metadata/queries.json",
        "retracted_file": "data/metadata/retracted.json",
        "raw_pages": {"directory": f"data/raw/{snapshot_date}/", "git_ignored": True,
                      "n_pages": len(oa_pages) + len(eric_pages) + 1, "network_calls_this_run": f.network_calls},
        "licences": [
            {"source": "openalex", "metadata_licence": "CC0",
             "abstract_status": "Reconstructed from abstract_inverted_index; third-party text (copyright publisher/author). "
                                "Display with attribution and a link; no bulk abstract export.",
             "attribution": ATTRIBUTION["openalex"], "terms_url": "https://help.openalex.org/data/licenses/", "verified": "2026-12-03"},
            {"source": "eric", "metadata_licence": "no explicit licence found; freely available metadata",
             "abstract_status": ERIC_LICENCE_NOTE, "attribution": ATTRIBUTION["eric"],
             "terms_url": "https://eric.ed.gov/?copyright", "verified": "2026-12-03"},
        ],
    }
    write_json(meta_dir / "manifest.json", manifest)
    from pipeline.acquisition.report import write_report
    write_report(root)
    return flow


def main(argv: list[str] | None = None) -> int:
    """CLI entry point (``python -m pipeline.acquisition``)."""
    ap = argparse.ArgumentParser(description="EDUINTEL acquisition (developers only; keyless, ~1 request/s).")
    ap.add_argument("--date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    help="snapshot date (UTC); same-day reruns reuse stored raw pages")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    try:
        flow = run(args.root, args.date)
    except BudgetExhausted as e:
        print(f"STOP: OpenAlex budget exhausted: {e}. Raw pages fetched so far are kept; no snapshot was written.",
              file=sys.stderr)
        return 2
    print(canonical_dumps({k: flow[k] for k in ("identification", "removed_before_screening", "screened",
                                                "excluded_by_reason", "included", "included_by_source")}))
    return 0
