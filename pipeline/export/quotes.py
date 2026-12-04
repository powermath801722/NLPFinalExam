"""Licensing filters for corpus-level files that quote abstract text (KWIC lines, displaCy samples).

For a restricted-tier record a quote may only appear if it lies inside the excerpt that is
displayed for that record (so no restricted text beyond the 100-word excerpt reaches ``site/``).
Open-tier quotes pass unchanged. Dropped quotes are counted, never replaced.
"""

from __future__ import annotations

from typing import Any, Mapping

from pipeline.export.common import Display


def filter_kwic(kwic: Mapping[str, Any], displays: Mapping[str, Display | None],
                restricted: Mapping[str, bool]) -> tuple[dict[str, Any], int]:
    """Return (kwic payload with only displayable lines, number of dropped lines)."""
    dropped = 0
    terms = []
    for t in kwic["terms"]:
        lines = []
        for ln in t["lines"]:
            rid = ln["record_id"]
            disp = displays.get(rid)
            if not restricted.get(rid, True):
                lines.append(ln)
                continue
            shown = disp.text if disp else ""
            left, right = ln["left"].rstrip(), ln["right"].lstrip()
            span = " ".join([left, ln["match"], right])  # single-space form: the form checked against the excerpt
            pos = shown.find(span)
            if disp is None or pos < 0:
                dropped += 1
                continue
            s = pos + len(left) + 1
            lines.append({**ln, "left": left, "right": right, "start": s, "end": s + len(ln["match"])})
        terms.append({**t, "lines": lines})
    return {**kwic, "terms": terms}, dropped


def filter_displacy(samples: list[Mapping[str, Any]], displays: Mapping[str, Display | None],
                    restricted: Mapping[str, bool]) -> tuple[list[Mapping[str, Any]], int]:
    """Keep synthetic samples, open-tier samples and restricted samples whose text is inside the excerpt."""
    kept, dropped = [], 0
    for s in samples:
        rid = s.get("record_id")
        if rid is None or not restricted.get(rid, True):
            kept.append(s)
            continue
        disp = displays.get(rid)
        if disp is not None and s["text"] in disp.text:
            kept.append(s)
        else:
            dropped += 1
    return kept, dropped


def filter_error_examples(evaluation: dict[str, Any], displays: Mapping[str, Display | None],
                          restricted: Mapping[str, bool]) -> int:
    """Drop evaluation error examples that quote restricted text outside the excerpt (in place); returns count dropped.

    Examples for records that are not in the analysed corpus are dropped too. Kept restricted
    examples get their offsets recomputed against the displayed text (or null).
    """
    dropped = 0
    for comp in evaluation["components"]:
        kept = []
        for ex in comp.get("error_examples") or []:
            rid = ex["record_id"]
            if rid not in restricted:
                dropped += 1
                continue
            if restricted[rid]:
                disp = displays.get(rid)
                pos = disp.text.find(ex["text"]) if disp else -1
                if pos < 0:
                    dropped += 1
                    continue
                if ex.get("start") is not None:
                    ex = {**ex, "start": pos, "end": pos + len(ex["text"])}
            kept.append(ex)
        comp["error_examples"] = kept
    return dropped
