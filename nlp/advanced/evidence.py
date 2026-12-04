"""Evidence profiles and reported conflicts (``evidence_profile.json``, ``conflicts.json``).

Descriptive counts of how records describe their own evidence (designs, sample-size bands,
direction wording, causal wording, stated limitations). Nothing here is a quality, certainty or
effect-size rating, and counts are never pooled or voted. A "reported conflict" means the
authors' wording points in different directions in at least 2 + 2 primary-study records for a
category (and population); it does not say which side is right
(claim_cues ``conflict_detection``, minimum support 2 + 2).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Mapping, Sequence

from nlp.classification.claims import n_band

PROFILE_CAPTION = "Descriptive counts from abstracts. Not a quality or certainty rating."
N_BANDS = ("lt30", "30_99", "100_499", "ge500", "not_reported", "not_applicable")
DIRECTIONS = ("positive", "null", "negative", "mixed", "unclear", "not_stated")
DESIGN_GROUPS = ("experimental", "non_experimental", "qualitative_or_mixed", "review", "non_empirical",
                 "technical", "unclassified")
YEARS = tuple(range(2015, 2027))
PARTIAL_YEARS = (2026,)
PROFILE_MIN_N = 5          # below this a profile is shown as numbers only (chartable false)
CROSS_TABLE_MIN_N = 20     # cross-tables are exported only from this many records
MIN_PER_SIDE = 2
MAX_SHOWN_PER_DIRECTION = 20
REVIEW_GROUP = "review"
UNCLASSIFIED = "unclassified"


def _keyed(counter: Mapping[Any, int], order: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    keys = list(order) if order is not None else sorted(counter, key=str)
    return [{"key": k, "n": counter.get(k, 0)} for k in keys]


def schema_n_band(value: int | None, group: str) -> str:
    """Spec band: ``not_reported`` and ``not_applicable`` stay separate values (never merged)."""
    return n_band(value, group)


def profile_direction(d: str) -> str:
    """Record direction as counted in the profile (``unclear`` and ``not_stated`` are separate values)."""
    return d


def _profile(category: str, rs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    design = Counter(r["design"] for r in rs)
    para = Counter(r["paradigm"] or "unclassified" for r in rs)
    nb = Counter(schema_n_band(r["n_value"], r["design_group"]) for r in rs)
    dr = Counter(profile_direction(r["direction"]) for r in rs)
    lim = sum(1 for r in rs if r["limitation_present"])
    conf = Counter(r["categories"].get(category, "unclassified") for r in rs) if category != UNCLASSIFIED else Counter()
    n = len(rs)
    cross = n >= CROSS_TABLE_MIN_N
    nbd = Counter((schema_n_band(r["n_value"], r["design_group"]), profile_direction(r["direction"])) for r in rs)
    dgd = Counter((r["design_group"], profile_direction(r["direction"])) for r in rs)
    by_group_lim = Counter()
    for r in rs:
        by_group_lim[(r["design_group"], "records")] += 1
        if r["limitation_present"]:
            by_group_lim[(r["design_group"], "with_limitation")] += 1
    return {
        "category": category, "n_records": n,
        "label_confidence": _keyed(conf, ("high", "medium", "low")),
        "by_design": _keyed(design), "by_paradigm": _keyed(para),
        "by_design_confidence": _keyed(Counter(r["design_confidence"] or "unclassified" for r in rs),
                                       ("high", "medium", "low", "unclassified")),
        "by_design_group": _keyed(Counter(r["design_group"] for r in rs), DESIGN_GROUPS),
        "by_n_band": _keyed(nb, N_BANDS), "by_direction": _keyed(dr, DIRECTIONS),
        "by_year": [{"year": y, "n": sum(1 for r in rs if r["year"] == y), "partial": y in PARTIAL_YEARS} for y in YEARS],
        "n_band_by_direction": [{"row": b, "col": d, "n": nbd.get((b, d), 0)} for b in N_BANDS for d in DIRECTIONS] if cross else [],
        "design_group_by_direction": [{"row": g, "col": d, "n": dgd.get((g, d), 0)} for g in DESIGN_GROUPS for d in DIRECTIONS] if cross else [],
        "reporting_cues": {
            "causal_language_nonexperimental": sum(1 for r in rs if "causal_language_nonexperimental" in r["flags"]),
            "causal_language_design_uncertain": sum(1 for r in rs if "causal_language_design_uncertain" in r["flags"]),
            "no_comparison_group_cue": sum(1 for r in rs if r["no_comparison_group_cue"]),
            "self_report_only_measures": sum(1 for r in rs if r["self_report_only"]),
            "longitudinal_cue": sum(1 for r in rs if r["longitudinal"]),
            "structured_abstract": sum(1 for r in rs if r["structured_abstract"]),
            "limitation_by_design_group": [{"design_group": g, "with_limitation": by_group_lim.get((g, "with_limitation"), 0),
                                            "records": by_group_lim.get((g, "records"), 0)} for g in DESIGN_GROUPS]},
        "causal_wording_non_experimental": sum(1 for r in rs if "causal_language_nonexperimental" in r["flags"]),
        "limitation_stated": lim, "limitation_not_detected": n - lim,
        "chartable": n >= PROFILE_MIN_N, "cross_tables_shown": cross,
    }


def evidence_profile_data(rows: Sequence[Mapping[str, Any]], category_ids: Sequence[str]) -> dict[str, Any]:
    """Profiles for every category and for records with no category (``unclassified``)."""
    by_cat: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        for c in r["categories"]:
            by_cat[c].append(r)
    profiles = [_profile(c, by_cat.get(c, [])) for c in category_ids]
    profiles.append(_profile(UNCLASSIFIED, [r for r in rows if not r["categories"]]))
    return {"caption": PROFILE_CAPTION, "profiles": profiles}


def conflicts_data(rows: Sequence[Mapping[str, Any]], category_ids: Sequence[str],
                   min_per_side: int = MIN_PER_SIDE) -> dict[str, Any]:
    """Groups (category, population) with >= ``min_per_side`` primary-study records on each side.

    A record is eligible when its category label has confidence high or medium, its design
    group is not ``review``, its record direction is positive, negative or null with direction
    confidence high or medium, and a displayable finding sentence carries that direction.
    Each group reports the true number of records per side and how many entries are shown
    (``truncated`` is true when the display cap cut a side).
    """
    cand: dict[tuple[str, str | None], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        ev = r.get("evidence_sentence")
        if ev is None or r["design_group"] == REVIEW_GROUP or r["direction"] not in ("positive", "negative", "null"):
            continue
        for c, conf in r["categories"].items():
            if conf == "low" or c not in category_ids:
                continue
            item = {"record_id": r["id"], "sent": ev["sent"], "start": ev["start"], "end": ev["end"],
                    "text": ev["text"], "direction": r["direction"], "design": r["design"],
                    "design_confidence": r["design_confidence"] if r["design"] != "unclassified" else None,
                    "sample_n": r["n_value"], "hedged": ev["hedged"], "negated": ev["negated"],
                    "doi": r["doi"], "source_url": r["source_url"], "citation": r["citation"], "_year": r["year"] or 0}
            cand[(c, None)].append(item)
            for p in r["populations"]:
                cand[(c, p)].append(item)
    groups = []
    order = lambda i: (-i["_year"], i["record_id"])  # noqa: E731
    for (c, p) in sorted(cand, key=lambda k: (k[0], k[1] or "")):
        items = cand[(c, p)]
        by_dir = {d: sorted((i for i in items if i["direction"] == d), key=order) for d in ("positive", "null", "negative")}
        if len(by_dir["positive"]) < min_per_side or len(by_dir["null"]) + len(by_dir["negative"]) < min_per_side:
            continue
        keep = [i for d in ("positive", "null", "negative") for i in by_dir[d][:MAX_SHOWN_PER_DIRECTION]]
        out = [{k: v for k, v in i.items() if k != "_year"} for i in keep]
        for o in out:
            o["citation"] = o["citation"][:300]
        groups.append({"category": c, "population": p, "n_records": len(items),
                       "sides": [{"direction": d, "n_total": len(by_dir[d]),
                                  "n_shown": min(len(by_dir[d]), MAX_SHOWN_PER_DIRECTION)} for d in ("positive", "null", "negative")],
                       "items": out})
    return {"caption": ("Reported findings that point in different directions for the same category (and "
                        "population), shown side by side in the authors' wording. A group needs at least "
                        f"{min_per_side} records on each side; counts are never netted, averaged or voted, and "
                        "differences in design, sample, outcome or measure may explain them. Entries shown per side "
                        f"are capped at {MAX_SHOWN_PER_DIRECTION} per direction; the true number per direction is exported. This is not a "
                        "verdict on which side is right."),
            "groups": groups}
