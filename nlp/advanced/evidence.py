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
N_BANDS = ("lt30", "30_99", "100_499", "ge500", "not_stated")
DIRECTIONS = ("positive", "mixed", "null", "negative", "not_stated")
MIN_PER_SIDE = 2
MAX_ITEMS_PER_GROUP = 60
REVIEW_GROUP = "review"


def _keyed(counter: Mapping[str, int]) -> list[dict[str, Any]]:
    return [{"key": k, "n": counter[k]} for k in sorted(counter)]


def schema_n_band(value: int | None, group: str) -> str:
    """Spec bands, with ``not_reported`` and ``not_applicable`` merged into the schema's ``not_stated``."""
    b = n_band(value, group)
    return "not_stated" if b in ("not_reported", "not_applicable") else b


def profile_direction(d: str) -> str:
    """``unclear`` is not a schema direction: it is reported as ``not_stated``."""
    return "not_stated" if d == "unclear" else d


def evidence_profile_data(rows: Sequence[Mapping[str, Any]], category_ids: Sequence[str]) -> dict[str, Any]:
    by_cat: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        for c in r["categories"]:
            by_cat[c].append(r)
    profiles = []
    for c in category_ids:
        rs = by_cat.get(c, [])
        design = Counter(r["design"] for r in rs)
        para = Counter(r["paradigm"] or "unclassified" for r in rs)
        nb = Counter(schema_n_band(r["n_value"], r["design_group"]) for r in rs)
        dr = Counter(profile_direction(r["direction"]) for r in rs)
        lim = sum(1 for r in rs if r["limitation_present"])
        profiles.append({
            "category": c, "n_records": len(rs), "by_design": _keyed(design), "by_paradigm": _keyed(para),
            "by_n_band": [{"key": k, "n": nb.get(k, 0)} for k in N_BANDS],
            "by_direction": [{"key": k, "n": dr.get(k, 0)} for k in DIRECTIONS],
            "causal_wording_non_experimental": sum(1 for r in rs if "causal_language_nonexperimental" in r["flags"]),
            "limitation_stated": lim, "limitation_not_detected": len(rs) - lim})
    return {"caption": PROFILE_CAPTION, "profiles": profiles}


def conflicts_data(rows: Sequence[Mapping[str, Any]], category_ids: Sequence[str],
                   min_per_side: int = MIN_PER_SIDE) -> dict[str, Any]:
    """Groups (category, population) with >= ``min_per_side`` primary-study records on each side.

    A record is eligible when its category label has confidence high or medium, its design
    group is not ``review``, its record direction is positive, negative or null with direction
    confidence high or medium, and a displayable finding sentence carries that direction.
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
                    "sample_n": r["n_value"], "hedged": ev["hedged"], "negated": ev["negated"], "_year": r["year"] or 0}
            cand[(c, None)].append(item)
            for p in r["populations"]:
                cand[(c, p)].append(item)
    groups = []
    for (c, p) in sorted(cand, key=lambda k: (k[0], k[1] or "")):
        items = cand[(c, p)]
        pos = [i for i in items if i["direction"] == "positive"]
        neg = [i for i in items if i["direction"] in ("negative", "null")]
        if len(pos) < min_per_side or len(neg) < min_per_side:
            continue
        order = lambda i: (-i["_year"], i["record_id"])  # noqa: E731
        half = MAX_ITEMS_PER_GROUP // 2
        keep = sorted(pos, key=order)[:half] + sorted(neg, key=order)[:half]
        out = [{k: v for k, v in i.items() if k != "_year"} for i in keep]
        groups.append({"category": c, "population": p, "n_records": len(items), "items": out})
    return {"caption": ("Reported findings that point in different directions for the same category (and "
                        "population), shown side by side in the authors' wording. A group needs at least "
                        f"{min_per_side} records on each side; counts are never netted, averaged or voted, and "
                        "differences in design, sample, outcome or measure may explain them. This is not a "
                        "verdict on which side is right."),
            "groups": groups}
