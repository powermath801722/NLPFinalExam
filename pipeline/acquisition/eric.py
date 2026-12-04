"""ERIC acquisition: query ``eric-v1`` (peer reviewed, 2015-2026), local seeded sampling (ADR-0003)."""

from __future__ import annotations

import hashlib
import math
import urllib.parse
from typing import Any

from pipeline.acquisition.client import Fetcher, Page
from pipeline.acquisition.openalex import allocate

QUERY_ID = "eric-v1"
ERIC_SEED = 20261204  # fixed constant; recorded in the manifest
TARGET_TOTAL = 1000
ROWS = 2000
BASE = "https://api.ies.ed.gov/eric/"
SEARCH = ('("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring") '
          "AND peerreviewed:T AND publicationdateyear:[2015 TO 2026]")
FIELDS = ("id,title,author,description,subject,publicationdateyear,publicationtype,peerreviewed,"
          "educationlevel,audience,source,sourceid,issn,language,url,e_fulltextauth,e_yearadded,"
          "publisher,abstractor,ieswwcreviewed")


def page_url(start: int) -> str:
    """URL for the ERIC page starting at record ``start``."""
    q = urllib.parse.urlencode({"search": SEARCH, "format": "json", "rows": str(ROWS), "start": str(start),
                                "fields": FIELDS}, quote_via=urllib.parse.quote, safe=':,()[]"')
    return BASE + "?" + q


def url_template() -> str:
    """Page URL with a ``{start}`` placeholder."""
    return page_url(987654321).replace("987654321", "{start}")


def fetch_all(fetcher: Fetcher) -> tuple[list[Page], int]:
    """Page through every match with rows=2000; return pages and the reported ``numFound``."""
    pages: list[Page] = []
    start = 0
    total: int | None = None
    while total is None or start < total:
        page = fetcher.get_json(f"eric/{QUERY_ID}/start-{start}", page_url(start))
        resp = page.body.get("response", {})
        total = int(resp.get("numFound", 0))
        pages.append(page)
        if not resp.get("docs"):
            break
        start += ROWS
    return pages, int(total or 0)


def extract_docs(pages: list[Page]) -> list[tuple[dict[str, Any], str]]:
    """Flatten pages to ``(doc, retrieved_at)``, dropping repeated ids."""
    seen: set[str] = set()
    out: list[tuple[dict[str, Any], str]] = []
    for p in pages:
        for d in p.body.get("response", {}).get("docs", []):
            if d["id"] in seen:
                continue
            seen.add(d["id"])
            out.append((d, p.retrieved_at))
    return out


def _rank(seed: int, eid: str) -> str:
    return hashlib.sha256(f"{seed}:{eid}".encode()).hexdigest()


def sample_ids(docs: list[dict[str, Any]], target: int = TARGET_TOTAL, seed: int = ERIC_SEED
               ) -> tuple[list[str], dict[int, int], dict[int, int]]:
    """Seeded per-year proportional sample of ERIC ids (no per-year floor).

    Within a year, ids are ranked by sha256(seed:id) and the first N are taken, which is
    stable across Python versions. Returns ``(ids, counts_by_year, allocation_by_year)``.
    """
    by_year: dict[int, list[str]] = {}
    for d in docs:
        try:
            y = int(d.get("publicationdateyear"))
        except (TypeError, ValueError):
            continue
        by_year.setdefault(y, []).append(d["id"])
    counts = {y: len(v) for y, v in sorted(by_year.items())}
    alloc = allocate(counts, target=target, minimum=0)
    chosen: list[str] = []
    for y, n in alloc.items():
        chosen.extend(sorted(by_year[y], key=lambda i: _rank(seed, i))[:n])
    return sorted(chosen), counts, alloc
