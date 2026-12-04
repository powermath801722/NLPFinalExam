"""Gap matrix and future-work harvesting (``gap_matrix.json``, ``future_work.json``).

Implements ``data/metadata/gap_matrix_spec.json`` (owner Evidence). An empty or low cell is a
*potential gap requiring human verification*, never a proven gap: counts depend on the search
terms, English-only and abstract-only coverage and the rule-based classifiers. Two grids
(category x population, category x design group) share the schema's cell list; the other axis
of a cell holds the sentinel ``"all"``.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, Sequence

LABEL = "Potential gap in this corpus, requiring human verification"
ALL = "all"
POP_COLUMNS = ("k12", "higher_education", "teachers", "adult_professional", "special_needs_disability", "unspecified")
DESIGN_COLUMNS = ("experimental", "non_experimental", "qualitative_or_mixed", "review", "non_empirical",
                  "technical", "unclassified")
EXCLUDED_COLUMNS = frozenset({"unspecified", "unclassified"})
MAX_IDS_PER_CELL = 12
MAX_REFS_PER_CELL = 20
ALWAYS_ARTEFACTS = (
    "search_terms: the corpus was retrieved with fixed search strings; categories with varied vocabulary may be under-retrieved",
    "coverage: English-language records from OpenAlex and ERIC with an available abstract only; seeded sample, not a census (ADR-0003)",
    "abstract_only: populations and designs not named in the abstract cannot be detected",
)


def gap_design_group(group: str) -> str:
    """design_rules group id -> gap-matrix column id (``qualitative`` -> ``qualitative_or_mixed``)."""
    return "qualitative_or_mixed" if group == "qualitative" else group


def future_work_named_designs(sentence: str, cues: Mapping[str, Sequence[str]]) -> list[str]:
    """Design cue groups named inside one future-work sentence.

    ``experimental`` and ``qualitative_or_mixed`` are gap-grid columns; ``longitudinal`` is a cue only.
    """
    low = sentence.lower()
    return sorted(g for g in ("experimental", "qualitative_or_mixed", "longitudinal")
                  if any(c in low for c in cues.get(g, ())))


def _dist(items: Sequence[str]) -> int:
    return len(set(items))


def gap_matrix_data(rows: Sequence[Mapping[str, Any]], category_ids: Sequence[str], spec: Mapping[str, Any],
                    verifications: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Build the ``gap_matrix.json`` payload.

    ``rows``: per record ``id``, ``year``, ``categories`` {id: conf}, ``populations`` {id: conf},
    ``design_group`` (gap naming), ``design_confidence``, ``future_work`` (displayable sentences:
    ``sent``, ``named_pops``, ``named_designs``).
    """
    thr = spec["flag_rules"]
    low_t = thr["potential_gap"]["low_count_threshold"]
    floor = thr["potential_gap"]["expected_floor"]
    row_min = thr["potential_gap"]["row_minimum"]
    zero_floor = 3
    hatch = 0.5
    n_with_cat = sum(1 for r in rows if r["categories"])
    too_small = n_with_cat < 200
    verifications = verifications or {}

    # membership: grid -> (cat, col) -> {rid: low?}
    pop_cells: dict[tuple[str, str], dict[str, bool]] = defaultdict(dict)
    des_cells: dict[tuple[str, str], dict[str, bool]] = defaultdict(dict)
    row_ids: dict[str, set[str]] = defaultdict(set)
    row_low: dict[str, int] = defaultdict(int)
    row_unspec: dict[str, int] = defaultdict(int)
    row_unclass: dict[str, int] = defaultdict(int)
    by_id = {r["id"]: r for r in rows}
    for r in rows:
        pops = r["populations"] or {"unspecified": "high"}
        dg = r["design_group"]
        for c, cconf in r["categories"].items():
            row_ids[c].add(r["id"])
            if cconf == "low":
                row_low[c] += 1
            if "unspecified" in pops:
                row_unspec[c] += 1
            if dg == "unclassified":
                row_unclass[c] += 1
            for p, pconf in pops.items():
                pop_cells[(c, p)][r["id"]] = (cconf == "low" or pconf == "low")
            des_cells[(c, dg)][r["id"]] = (cconf == "low" or r["design_confidence"] == "low")

    def totals(cells: Mapping[tuple[str, str], Mapping[str, bool]], excl: frozenset[str]) -> tuple[dict, dict, int]:
        rt: dict[str, int] = defaultdict(int)
        ct: dict[str, int] = defaultdict(int)
        for (c, col), ids in cells.items():
            if col in excl:
                continue
            rt[c] += len(ids)
            ct[col] += len(ids)
        return rt, ct, sum(rt.values())

    cells_out: list[dict[str, Any]] = []
    fw_index: dict[str, dict[str, list[tuple[bool, int, str, int]]]] = {"pop": defaultdict(list), "des": defaultdict(list)}
    for r in rows:
        for fw in r.get("future_work", []):
            for c in r["categories"]:
                for p in (r["populations"] or {"unspecified": "high"}):
                    fw_index["pop"][f"{c}|{p}"].append((False, -(r["year"] or 0), r["id"], fw["sent"]))
                for p in fw["named_pops"]:
                    fw_index["pop"][f"{c}|{p}"].append((True, -(r["year"] or 0), r["id"], fw["sent"]))
                fw_index["des"][f"{c}|{r['design_group']}"].append((False, -(r["year"] or 0), r["id"], fw["sent"]))
                for d in fw["named_designs"]:
                    if d in DESIGN_COLUMNS:
                        fw_index["des"][f"{c}|{d}"].append((True, -(r["year"] or 0), r["id"], fw["sent"]))

    def refs_for(kind: str, key: str) -> list[str]:
        seen: dict[str, tuple[bool, int, str, int]] = {}
        for named, ny, rid, sent in fw_index[kind].get(key, []):
            ref = f"{rid}#s{sent}"
            old = seen.get(ref)
            if old is None or (named and not old[0]):
                seen[ref] = (named, ny, rid, sent)
        ordered = sorted(seen.items(), key=lambda kv: (not kv[1][0], kv[1][1], kv[1][2], kv[1][3]))
        return [ref for ref, _ in ordered[:MAX_REFS_PER_CELL]]

    def emit(grid: str, cells: Mapping[tuple[str, str], Mapping[str, bool]], columns: Sequence[str],
             excl: frozenset[str], unreliable_col_share: Mapping[str, int]) -> None:
        rt, ct, grand = totals(cells, excl)
        for c in category_ids:
            n_row = len(row_ids.get(c, ()))
            reliable = (n_row > 0 and row_low[c] / n_row < 0.5 and unreliable_col_share[c] / n_row < 0.6)
            for col in columns:
                ids = cells.get((c, col), {})
                n = len(ids)
                lcs = round(sum(ids.values()) / n, 4) if n else None
                exp = None if (col in excl or grand == 0) else round(rt.get(c, 0) * ct.get(col, 0) / grand, 1)
                signal = None
                artefacts: list[str] = []
                if col in excl:
                    signal = "excluded_column"
                elif n_row < row_min:
                    signal = "sparse_row"
                elif lcs is not None and lcs >= hatch:
                    signal = "unreliable_cell"
                elif not too_small and reliable and exp is not None:
                    if n <= low_t and exp >= floor and n > 0:
                        signal = "low_count_vs_expected"
                    elif n == 0 and exp >= zero_floor:
                        signal = "zero_count_vs_expected"
                if signal in ("low_count_vs_expected", "zero_count_vs_expected"):
                    artefacts = list(ALWAYS_ARTEFACTS)
                    if lcs is not None and lcs >= 0.3:
                        artefacts.append("classifier_low_confidence: row or column has low_conf_share >= 0.3")
                    if unreliable_col_share[c] / n_row >= 0.3:
                        artefacts.append("many_unspecified: row has >= 30% of records in the 'unspecified' or 'unclassified' column")
                    if col in ("special_needs_disability", "adult_professional"):
                        artefacts.append("vocabulary_population: population vocabulary varies widely")
                    if n_row < 40:
                        artefacts.append("small_row: row has between 20 and 39 records")
                vkey = f"{grid}|{c}|{col}"
                ver = verifications.get(vkey, {})
                cells_out.append({
                    "grid": "category_by_population" if grid == "population" else "category_by_design_group",
                    "category": c,
                    "population": col if grid == "population" else ALL,
                    "design_group": col if grid == "design" else ALL,
                    "n": n, "expected": exp, "low_conf_share": lcs, "signal": signal,
                    "possible_artefacts": artefacts,
                    "future_work_refs": refs_for("pop" if grid == "population" else "des", f"{c}|{col}"),
                    "record_ids": sorted(ids)[:MAX_IDS_PER_CELL] if n <= MAX_IDS_PER_CELL else [],
                    "verification": {"status": ver.get("status", "not_checked"), "by": ver.get("by"),
                                     "date": ver.get("date"), "note": ver.get("note")},
                })

    emit("population", pop_cells, POP_COLUMNS, EXCLUDED_COLUMNS, row_unspec)
    emit("design", des_cells, DESIGN_COLUMNS, EXCLUDED_COLUMNS, row_unclass)
    none_cat = [r for r in rows if not r["categories"]]
    unclass: list[dict[str, Any]] = []
    for col in POP_COLUMNS:
        unclass.append({"key": f"population:{col}",
                        "n": sum(1 for r in none_cat if (col in r["populations"]) or (col == "unspecified" and not r["populations"]))})
    for col in DESIGN_COLUMNS:
        unclass.append({"key": f"design:{col}", "n": sum(1 for r in none_cat if r["design_group"] == col)})
    flag_rule = ("A cell is marked when it has 2 or fewer records while at least 5 would be expected from its row and "
                 "column totals (or 0 records while at least 3 would be expected), in a reliable row with at least 20 "
                 "records. Hatched or low-confidence cells, sparse rows and the 'unspecified' and 'unclassified' "
                 "columns are never marked. Thresholds are heuristics (gap_matrix_spec "
                 f"{spec['version']}); a marked cell is a potential gap requiring human verification, not a finding. "
                 "Records with several labels count in every matching cell; the other axis of a cell is 'all'.")
    flagged = ("low_count_vs_expected", "zero_count_vs_expected")
    eligible = [c for c in cells_out if c["signal"] not in ("excluded_column", "sparse_row")]
    meets_count = [c for c in eligible if c["expected"] is not None and c["expected"] >= (
        zero_floor if c["n"] == 0 else floor) and c["n"] <= low_t]
    rows_reliable = []
    for c in category_ids:
        n_row = len(row_ids.get(c, ()))
        if n_row and row_low[c] / n_row < 0.5 and row_unspec[c] / n_row < 0.6 and row_unclass[c] / n_row < 0.6:
            rows_reliable.append(c)
    summary = {"n_cells": len(cells_out), "n_cells_excluded_column": sum(1 for c in cells_out if c["signal"] == "excluded_column"),
               "n_cells_sparse_row": sum(1 for c in cells_out if c["signal"] == "sparse_row"),
               "n_cells_eligible": len(eligible), "n_cells_meeting_count_rule": len(meets_count),
               "n_cells_hatched_low_confidence": sum(1 for c in eligible if c["low_conf_share"] is not None
                                                      and c["low_conf_share"] >= hatch),
               "n_cells_flagged": sum(1 for c in cells_out if c["signal"] in flagged),
               "n_rows_reliable": len(rows_reliable), "rows_reliable": sorted(rows_reliable),
               "corpus_too_small": too_small}
    return {"label": LABEL, "summary": summary, "flag_rule": flag_rule, "rows": list(category_ids), "populations": list(POP_COLUMNS),
            "design_groups": list(DESIGN_COLUMNS), "row_unclassified": unclass, "cells": cells_out}


def future_work_data(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Build ``future_work.json`` from displayable future-work sentences (authors' words, one per item)."""
    items = []
    for r in rows:
        for fw in r.get("future_work", []):
            cues = sorted(set(fw["named_pops"]) | set(fw["named_designs"]))
            items.append({"ref": f"{r['id']}#s{fw['sent']}", "record_id": r["id"], "sent": fw["sent"],
                          "start": fw["start"], "end": fw["end"], "text": fw["text"],
                          "categories": sorted(r["categories"]),
                          "populations": sorted(set(r["populations"]) | set(fw["named_pops"])),
                          "named_by_authors": bool(cues), "named_cues": cues})
    items.sort(key=lambda i: (i["record_id"], i["sent"]))
    return {"caption": ("What the authors say future research should do (verbatim sentences, authors' words, "
                        "shown only where the sentence is part of the displayed abstract text). These sentences "
                        "show what authors call for; they are not evidence that no such research exists."),
            "items": items}
