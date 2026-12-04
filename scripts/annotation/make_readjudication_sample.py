"""Draw a blinded, stratified sample of adjudication decisions for third-party re-adjudication.

Reads data/annotations/benchmark/adjudication_log.json (670 decisions) and writes:

* data/annotations/readjudication/SAMPLE.json: the sampled decision indices, the seed, the per-stratum
  counts and the blinding key (which option is pass A). It holds ids, offsets and labels only, no
  abstract text, so it can be committed. The reviewer must not open it before finishing.
* data/annotations/readjudication/worksheet.csv: what the reviewer fills in. It has no abstract text:
  each row gives the record, a source link, the location, the guideline section and two options in
  random order (Option 1 / Option 2), without saying which pass or the adjudicator chose which.
* data/annotations/readjudication/worksheet_with_text.local.csv: the same rows plus the sentence or
  span text, read from the local git-ignored abstracts file, for the reviewer's convenience. Git-ignored.

Deterministic: same log + same seed gives the same sample and worksheet.
Usage: python scripts/annotation/make_readjudication_sample.py
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import random
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "data/annotations/benchmark/adjudication_log.json"
OUT = ROOT / "data/annotations/readjudication"
SEED = 20261204
# Planned sample: 60 decisions, every component represented (pre-declared before drawing).
PLAN = {"entities": 15, "sentence": 15, "taxonomy": 12, "entity_id": 10, "study_design": 8}


def outcome(d: dict[str, Any]) -> str:
    """Which pass the adjudicator sided with: A, B, or neither (also 'both' if A == B, never sampled)."""
    a, b, dec = d["a"], d["b"], d["decision"]
    if a == b:
        return "both"
    if dec == a:
        return "A"
    if dec == b:
        return "B"
    return "neither"


def fmt_option(comp: str, v: Any, d: dict[str, Any]) -> str:
    """Render one candidate label without any text from the abstract."""
    if comp == "entities":
        return "; ".join(f"chars {s}-{e} {lab} ({cid})" for s, e, lab, cid in v) or "(no entity here)"
    if comp == "entity_id":
        return f"{d.get('label', '')} concept id: {v}"
    if comp == "sentence":
        fields = d.get("fields") or sorted(v)
        return ", ".join(f"{k}={v.get(k)}" for k in fields)
    if comp == "taxonomy":
        return f"category '{d.get('label')}' {'APPLIES' if v else 'does NOT apply'}"
    if comp == "study_design":
        return f"design = {v}"
    return json.dumps(v)


SECTION = {"entities": "§3", "entity_id": "§3.3", "sentence": "§6-§7", "taxonomy": "§4", "study_design": "§5"}


def section(d: dict[str, Any]) -> str:
    """Neutral pointer to the GUIDELINES.md section; never the adjudicator's rule text (that would leak the decision)."""
    return SECTION[d["component"]]


def location(d: dict[str, Any]) -> str:
    if d["component"] in ("entities", "entity_id"):
        return f"characters {d['start']}-{d['end']}"
    if d["component"] == "sentence":
        return f"sentence {d.get('sentence_index', '?')} (characters {d.get('start')}-{d.get('end')})"
    return "whole abstract"


def source_links() -> dict[str, str]:
    snap = sorted(glob.glob(str(ROOT / "data/raw/snapshot-*.json")))[-1]
    recs = json.load(open(snap, encoding="utf-8"))
    recs = recs["records"] if isinstance(recs, dict) else recs
    out = {}
    for r in recs:
        rid = r["record_id"]
        url = f"https://doi.org/{r['doi']}" if r.get("doi") else r.get("landing_url") or (
            f"https://openalex.org/{rid}" if rid.startswith("W") else f"https://eric.ed.gov/?id={rid.split(':')[-1]}")
        out[rid] = url
        out[rid.split(":")[-1]] = url  # the log uses bare ERIC ids
    return out


def main() -> None:
    log = json.load(open(LOG, encoding="utf-8"))
    decs = log["decisions"]
    rng = random.Random(SEED)
    sample: list[int] = []
    strata: dict[str, dict[str, int]] = {}
    for comp, k in PLAN.items():
        pool = [i for i, d in enumerate(decs) if d["component"] == comp and outcome(d) != "both"]
        # stratify by adjudicator outcome, proportional with at least 1 per non-empty outcome
        by_out: dict[str, list[int]] = {}
        for i in pool:
            by_out.setdefault(outcome(decs[i]), []).append(i)
        alloc = {o: max(1, round(k * len(ix) / len(pool))) for o, ix in sorted(by_out.items())}
        while sum(alloc.values()) > k:
            big = max(alloc, key=lambda o: alloc[o]); alloc[big] -= 1
        while sum(alloc.values()) < k:
            big = max(by_out, key=lambda o: len(by_out[o]) - alloc[o]); alloc[big] += 1
        for o in sorted(alloc):
            picked = rng.sample(sorted(by_out[o]), min(alloc[o], len(by_out[o])))
            sample.extend(sorted(picked))
        strata[comp] = {o: alloc[o] for o in sorted(alloc)}
    sample = sorted(sample)
    links = source_links()

    rows, key = [], []
    for n, i in enumerate(sample, 1):
        d = decs[i]
        a_first = rng.random() < 0.5
        o1, o2 = (d["a"], d["b"]) if a_first else (d["b"], d["a"])
        item = f"R{n:02d}"
        rows.append({
            "item": item, "record_id": d["record_id"], "source": links.get(d["record_id"], ""),
            "component": d["component"], "location": location(d),
            "guideline_section": section(d),
            "option_1": fmt_option(d["component"], o1, d), "option_2": fmt_option(d["component"], o2, d),
            "your_choice (1/2/neither)": "", "if_neither_your_label": "", "confidence (high/medium/low)": "", "note": "",
        })
        key.append({"item": item, "decision_index": i, "option_1_is": "A" if a_first else "B",
                    "adjudicator_outcome": outcome(d)})

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "eduintel/readjudication-sample", "version": "1.0", "seed": SEED, "n": len(sample),
        "plan": PLAN, "strata_by_adjudicator_outcome": strata,
        "source_log_sha256": hashlib.sha256(LOG.read_bytes()).hexdigest(),
        "guidelines_sha256": log.get("guidelines_sha256"),
        "blinding_key": key,
        "warning": "REVIEWER: do not open this file, adjudication_log.json, pass_a.jsonl, pass_b.jsonl or gold.jsonl until your worksheet is complete.",
        "text_policy": "No abstract text. Ids, offsets and labels only.",
    }
    (OUT / "SAMPLE.json").write_text(json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    cols = list(rows[0])
    with open(OUT / "worksheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

    # Local convenience copy with the text the reviewer needs (git-ignored: third-party abstracts).
    abs_files = sorted(glob.glob(str(ROOT / "data/raw/abstracts-*.json")))
    if abs_files:
        ab = json.load(open(abs_files[-1], encoding="utf-8"))["abstracts"]
        text = {k: v.get("abstract") or "" for k, v in ab.items()}
        text.update({k.split(":")[-1]: v for k, v in list(text.items())})
        with open(OUT / "worksheet_with_text.local.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["item", "context"] + cols); w.writeheader()
            for r, k in zip(rows, key):
                d = decs[k["decision_index"]]; t = text.get(d["record_id"], "")
                ctx = t[d["start"]:d["end"]] if "start" in d and d.get("start") is not None and t else t
                w.writerow({"item": r["item"], "context": ctx, **r})
    print(f"sampled {len(sample)} of {len(decs)} decisions; strata {strata}")


if __name__ == "__main__":
    main()
