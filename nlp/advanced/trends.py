"""Yearly counts and shares for categories, designs, populations, entities and terms (``trends.json``).

Shares are ``n / n_year_total`` in [0, 1]. A point whose year total is below ``MIN_N_YEAR`` is
*suppressed* (``share`` null, ``suppressed`` true): shares from a handful of records are not
shown. Partial years (2026 for a snapshot taken in December 2026 with an incomplete year of
indexing, per inclusion criterion I2) are flagged ``partial_year``. Counts describe this
seeded sample, not research volume in the field.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

import numpy as np

from nlp.advanced.matrix import CorpusMatrix

MIN_N_YEAR = 15
PARTIAL_YEARS = (2026,)
YEAR_RANGE = tuple(range(2015, 2027))
N_ENTITY_SERIES = 20
N_TERM_SERIES = 15


def _series(dim: str, key: str, per_year: Mapping[int, int], totals: Mapping[int, int]) -> dict[str, Any]:
    pts = []
    for y in YEAR_RANGE:
        tot = totals.get(y, 0)
        n = per_year.get(y, 0)
        sup = tot < MIN_N_YEAR
        pts.append({"year": y, "n": n, "n_year_total": tot,
                    "share": None if sup else round(n / tot, 4), "suppressed": sup,
                    "partial_year": y in PARTIAL_YEARS})
    return {"dimension": dim, "key": key, "points": pts}


def trends_data(rows: Sequence[Mapping[str, Any]], m: CorpusMatrix | None = None) -> dict[str, Any]:
    """Build the ``trends.json`` payload from record rows (keys: year, categories, design, populations, entities)."""
    totals: Counter[int] = Counter(r["year"] for r in rows if r["year"] in YEAR_RANGE)
    dims: dict[str, dict[str, Counter[int]]] = {d: {} for d in ("category", "design", "population", "entity", "term")}

    def bump(dim: str, key: str, year: int) -> None:
        dims[dim].setdefault(key, Counter())[year] += 1

    for r in rows:
        y = r["year"]
        if y not in YEAR_RANGE:
            continue
        for c in r["categories"]:
            bump("category", c, y)
        if r["design"] != "unclassified":
            bump("design", r["design"], y)
        for p in r["populations"]:
            bump("population", p, y)
        for e in r["entities"]:
            bump("entity", e, y)
    if m is not None:
        df = np.asarray((m.counts > 0).sum(axis=0)).ravel()
        unigrams = [j for j in range(len(m.vocab)) if " " not in m.vocab[j]]
        top = sorted(unigrams, key=lambda j: (-int(df[j]), m.vocab[j]))[:N_TERM_SERIES]
        col = m.counts.tocsc()
        years = [rows[i]["year"] for i in range(len(rows))]
        for j in top:
            for i in col[:, j].nonzero()[0]:
                if years[i] in YEAR_RANGE:
                    bump("term", m.vocab[j], years[i])
    series = []
    for dim in ("category", "design", "population", "entity", "term"):
        keys = sorted(dims[dim], key=lambda k: (-sum(dims[dim][k].values()), k))
        if dim == "entity":
            keys = keys[:N_ENTITY_SERIES]
        series.extend(_series(dim, k, dims[dim][k], totals) for k in sorted(keys))
    return {"min_n_year": MIN_N_YEAR, "partial_years": list(PARTIAL_YEARS),
            "year_totals": [{"key": y, "n": totals.get(y, 0)} for y in YEAR_RANGE],
            "series": series,
            "caption": (f"Records per year in this corpus (a seeded sample, not a census of the field). "
                        f"Shares are hidden for years with fewer than {MIN_N_YEAR} records. 2026 is a partial "
                        "year. Series show how this sample's composition changes, not research volume.")}
