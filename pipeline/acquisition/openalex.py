"""OpenAlex acquisition: query ``oa-core-v1`` with per-year seeded sampling (ADR-0003).

No API key is used or accepted: keyless pulls only. ``include_pulled=true`` is always set
so retracted ("pulled") works are returned and can be counted and excluded.
"""

from __future__ import annotations

import math
import urllib.parse
from typing import Any

from pipeline.acquisition.client import Fetcher, Page

QUERY_ID = "oa-core-v1"
COUNTS_QUERY_ID = "oa-core-years-v1"
OPENALEX_SEED = 20261204  # fixed constant; recorded in the manifest
TARGET_TOTAL = 3000
MIN_PER_YEAR = 50
PER_PAGE = 100
WINDOW = (2015, 2026)
BASE = "https://api.openalex.org/works"

CORE_FILTER = (
    'title.search:("artificial intelligence" OR ChatGPT OR "generative AI" OR "intelligent tutoring"),'
    "primary_topic.id:T14414,has_abstract:true,from_publication_date:2015-01-01,"
    "to_publication_date:2026-12-31,language:en,type:article|review"
)
SELECT = (
    "id,doi,title,abstract_inverted_index,publication_year,publication_date,publication_date_precision,"
    "language,type,primary_location,open_access,authorships,topics,primary_topic,cited_by_count,"
    "is_retracted,updated_date"
)
_SAFE = ":,|()"


def _url(params: dict[str, str]) -> str:
    return BASE + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote, safe=_SAFE)


def counts_url() -> str:
    """URL of the per-year count call (``group_by=publication_year``)."""
    return _url({"filter": CORE_FILTER, "group_by": "publication_year", "include_pulled": "true"})


def sample_url(year: int, n: int, page: int, seed: int = OPENALEX_SEED) -> str:
    """URL for page ``page`` of the seeded sample of ``n`` works for ``year``."""
    return _url({
        "filter": f"{CORE_FILTER},publication_year:{year}",
        "select": SELECT,
        "sample": str(n),
        "seed": str(seed),
        "per_page": str(PER_PAGE),
        "page": str(page),
        "include_pulled": "true",
    })


def url_template() -> str:
    """Sample URL with ``{year}``, ``{n}``, ``{seed}`` and ``{page}`` placeholders (no key)."""
    u = sample_url(2000, 7, 9, 5)
    return (u.replace("publication_year:2000", "publication_year:{year}").replace("sample=7", "sample={n}")
            .replace("seed=5", "seed={seed}").replace("page=9", "page={page}"))


def allocate(counts: dict[int, int], target: int = TARGET_TOTAL, minimum: int = MIN_PER_YEAR) -> dict[int, int]:
    """Proportional per-year allocation with a floor and a cap.

    Each year gets ``max(min(minimum, count), proportional share)``, never more than its
    count. Years whose proportional share is below the floor are fixed at the floor and
    the remaining target is re-spread over the others (largest-remainder rounding, ties
    by year), so the total equals ``min(target, total count)`` when feasible.
    """
    years = sorted(counts)
    fixed: dict[int, int] = {}
    free = [y for y in years if counts[y] > 0]
    remaining = target
    while True:
        free_total = sum(counts[y] for y in free)
        if not free or free_total == 0:
            break
        shares = {y: counts[y] * remaining / free_total for y in free}
        low = [y for y in free if shares[y] < min(minimum, counts[y])]
        capped = [y for y in free if shares[y] > counts[y]]
        if not low and not capped:
            break
        for y in low:
            fixed[y] = min(minimum, counts[y])
        for y in capped:
            if y not in fixed:
                fixed[y] = counts[y]
        remaining -= sum(fixed[y] for y in low + [c for c in capped if c not in low])
        free = [y for y in free if y not in fixed]
        remaining = max(remaining, 0)
    out = dict(fixed)
    if free:
        free_total = sum(counts[y] for y in free)
        exact = {y: counts[y] * remaining / free_total for y in free}
        base = {y: int(math.floor(exact[y])) for y in free}
        left = remaining - sum(base.values())
        for y in sorted(free, key=lambda y: (-(exact[y] - base[y]), y))[:max(left, 0)]:
            base[y] += 1
        out.update({y: min(base[y], counts[y]) for y in free})
    for y in years:
        out.setdefault(y, 0)
    return dict(sorted(out.items()))


def fetch_year_counts(fetcher: Fetcher) -> tuple[Page, dict[int, int]]:
    """Call ``group_by=publication_year`` once; return the page and ``{year: count}`` in the window."""
    page = fetcher.get_json("openalex/oa-core-v1/counts-by-year", counts_url())
    counts: dict[int, int] = {}
    for g in page.body.get("group_by", []):
        try:
            y = int(g["key"])
        except (KeyError, TypeError, ValueError):
            continue
        if WINDOW[0] <= y <= WINDOW[1]:
            counts[y] = int(g["count"])
    return page, dict(sorted(counts.items()))


def fetch_samples(fetcher: Fetcher, allocation: dict[int, int]) -> list[tuple[int, int, Page]]:
    """Fetch the seeded per-year samples page by page; returns ``(year, page_no, Page)``."""
    pages: list[tuple[int, int, Page]] = []
    for year, n in allocation.items():
        if n <= 0:
            continue
        for k in range(1, math.ceil(n / PER_PAGE) + 1):
            page = fetcher.get_json(f"openalex/oa-core-v1/year-{year}-page-{k}", sample_url(year, n, k))
            pages.append((year, k, page))
    return pages


def extract_works(pages: list[tuple[int, int, Page]]) -> list[tuple[dict[str, Any], str]]:
    """Flatten pages to ``(work, retrieved_at)``, dropping repeated work ids (first wins)."""
    seen: set[str] = set()
    out: list[tuple[dict[str, Any], str]] = []
    for _year, _k, page in pages:
        for w in page.body.get("results", []):
            if w["id"] in seen:
                continue
            seen.add(w["id"])
            out.append((w, page.retrieved_at))
    return out
