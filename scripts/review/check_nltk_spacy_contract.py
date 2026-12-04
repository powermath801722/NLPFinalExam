"""Lex <-> Syntax cross-review checks on the BUILT site data (Phase 10).

Two checks, both read-only on ``site/`` and ``data/``:

1. ``contract``: ADR-0002 sentence-offset contract. For a deterministic sample of dev-split
   records (default 300, evenly spaced in record_id order) it re-runs the spaCy layer to get
   the sentence offsets, re-runs ``nltk_layer.record_nlp`` on those offsets and compares
   with the shards: sentence counts, ``[start, end)`` pairs, the joined VADER tone, and the
   hedge/booster/negation cue positions. Structural checks that need no recomputation
   (count agreement, null-tone joins, cue containment) run on every shard record.
2. ``parity``: build/browser parity. For 10 dev-split abstracts it runs the browser entry
   point ``site/py/live_nltk.analyze`` (native CPython, same code as the Pyodide worker)
   and compares with the per-record NLTK fields in the shards.

Usage (repo root)::

    .venv/bin/python scripts/review/check_nltk_spacy_contract.py [--n 300] [--parity 10]

Writes a JSON summary to stdout. No network access; benchmark-split records are never used.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from nlp import nltk_core, nltk_layer, spacy_layer  # noqa: E402
from nlp.evaluation.split import split_of  # noqa: E402

SNAPSHOT = ROOT / "data" / "raw" / "snapshot-2026-12-04.json"
SHARD_DIR = ROOT / "site" / "data" / "records"
TOL = 1e-4  # compounds are rounded to 4 dp in both paths


def load_shards() -> dict[str, dict[str, Any]]:
    """record_id -> shard record with row tables converted to dicts."""
    out = {}
    for p in sorted(SHARD_DIR.glob("shard-*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))["data"]
        cols = d["columns"]
        for r in d["records"]:
            r = dict(r)
            for k in ("sentences", "cues", "entities"):
                r[k] = [dict(zip(cols[k], row)) for row in r[k]]
            out[r["record_id"]] = r
    return out


STRUCT_KEYS = ("count_mismatch_spacy_vs_nltk", "full_display_rows_ne_total", "rows_null_tone",
               "rows_bad_sent_index", "rows_unsorted_or_overlapping", "rows_out_of_text",
               "cues_without_sentence_row", "cues_outside_their_sentence")
CONTRACT_KEYS = ("spacy_count_ne_shard_total", "nltk_count_ne_spacy_count",
                 "nltk_offsets_ne_spacy_offsets", "recomputed_nltk_count_ne_shard",
                 "row_sent_index_beyond_spacy", "row_text_ne_spacy_sentence_text",
                 "row_offsets_ne_spacy_offsets_full_display", "row_tone_ne_recomputed")


def structural(shards: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Checks on built data only (all records)."""
    c: Counter = Counter({k: 0 for k in STRUCT_KEYS})
    examples: dict[str, list] = {}

    def ex(key: str, val: Any) -> None:
        examples.setdefault(key, [])
        if len(examples[key]) < 5:
            examples[key].append(val)

    for rid, r in shards.items():
        c["records"] += 1
        n_total = r["n_sentences_total"]
        n_nltk = r["nltk"]["tone"]["n_sents"]
        c["sentence_rows"] += len(r["sentences"])
        if n_total != n_nltk:
            c["count_mismatch_spacy_vs_nltk"] += 1
            ex("count_mismatch_spacy_vs_nltk", [rid, n_total, n_nltk])
        disp = r["abstract_display"]
        if disp and not disp["is_excerpt"]:
            c["records_full_display"] += 1
            if len(r["sentences"]) != n_total:
                c["full_display_rows_ne_total"] += 1
                ex("full_display_rows_ne_total", [rid, len(r["sentences"]), n_total])
        prev_end, seen = -1, set()
        rows = {}
        for s in r["sentences"]:
            if s["tone"] is None:
                c["rows_null_tone"] += 1
                ex("rows_null_tone", [rid, s["sent"], s["start"], s["end"]])
            if not (0 <= s["sent"] < n_total) or s["sent"] in seen:
                c["rows_bad_sent_index"] += 1
            if s["start"] >= s["end"] or s["start"] < prev_end:
                c["rows_unsorted_or_overlapping"] += 1
            if disp and s["end"] > len(disp["text"]):
                c["rows_out_of_text"] += 1
            seen.add(s["sent"])
            prev_end = s["end"]
            rows[s["sent"]] = s
        for q in r["cues"]:
            if q["kind"] not in ("hedge", "booster", "negation"):
                continue
            c[f"cues_{q['kind']}"] += 1
            row = rows.get(q["sent"])
            if row is None:
                c["cues_without_sentence_row"] += 1
                ex("cues_without_sentence_row", [rid, q])
            elif not (row["start"] <= q["start"] < q["end"] <= row["end"]):
                c["cues_outside_their_sentence"] += 1
                ex("cues_outside_their_sentence", [rid, q, [row["start"], row["end"]]])
    return {"counts": dict(sorted(c.items())), "examples": examples}


def sample_ids(shards: dict[str, Any], n: int) -> list[str]:
    dev = sorted(rid for rid in shards if split_of(rid) == "dev")
    if n >= len(dev):
        return dev
    step = len(dev) / n
    return [dev[int(i * step)] for i in range(n)]


def contract(shards: dict[str, Any], recs: dict[str, dict], ids: list[str]) -> dict[str, Any]:
    nlp = spacy_layer.get_nlp()
    c: Counter = Counter({k: 0 for k in CONTRACT_KEYS})
    examples: dict[str, list] = {}

    def ex(key: str, val: Any) -> None:
        examples.setdefault(key, [])
        if len(examples[key]) < 5:
            examples[key].append(val)

    inputs = [{"record_id": rid, "abstract": recs[rid]["abstract"]} for rid in ids]
    for out in spacy_layer.process_records(inputs, nlp=nlp):
        rid = out["record_id"]
        text = recs[rid]["abstract"]
        sh = shards[rid]
        sp = [tuple(x) for x in out["sentences"]]
        c["records"] += 1
        c["spacy_sentences"] += len(sp)
        if len(sp) != sh["n_sentences_total"]:
            c["spacy_count_ne_shard_total"] += 1
            ex("spacy_count_ne_shard_total", [rid, len(sp), sh["n_sentences_total"]])
        nl = nltk_layer.record_nlp(rid, text, out["sentences"])
        nl_spans = [(s["start"], s["end"]) for s in nl["sentences"]]
        nonempty = [p for p in sp if text[p[0]:p[1]].strip()]
        if len(nl_spans) != len(sp):
            c["nltk_count_ne_spacy_count"] += 1
            ex("nltk_count_ne_spacy_count", [rid, len(sp), len(nl_spans),
                                             len(sp) - len(nonempty)])
        if nl_spans != nonempty:
            c["nltk_offsets_ne_spacy_offsets"] += 1
            ex("nltk_offsets_ne_spacy_offsets", rid)
        if nl["counts"]["n_sentences"] != sh["nltk"]["tone"]["n_sents"]:
            c["recomputed_nltk_count_ne_shard"] += 1
        tone_by_span = {(s["start"], s["end"]): s["tone"]["compound"] for s in nl["sentences"]}
        nl_by_span = {(s["start"], s["end"]): s for s in nl["sentences"]}
        disp = sh["abstract_display"]["text"]
        full = not sh["abstract_display"]["is_excerpt"]
        for row in sh["sentences"]:
            c["rows_checked"] += 1
            if row["sent"] >= len(sp):
                c["row_sent_index_beyond_spacy"] += 1
                continue
            s, e = sp[row["sent"]]
            if disp[row["start"]:row["end"]] != text[s:e]:
                c["row_text_ne_spacy_sentence_text"] += 1
                ex("row_text_ne_spacy_sentence_text", [rid, row["sent"]])
            if full and (row["start"], row["end"]) != (s, e):
                c["row_offsets_ne_spacy_offsets_full_display"] += 1
            nrow = nl_by_span.get((s, e))
            if nrow is not None:
                for flag in ("hedged", "boosted", "negated"):
                    c[f"flag_{flag}_nltk_{nrow[flag]}_shard_{row[flag]}"] += 1
            t = tone_by_span.get((s, e))
            if t is None or row["tone"] is None or abs(t - row["tone"]) > TOL:
                c["row_tone_ne_recomputed"] += 1
                ex("row_tone_ne_recomputed", [rid, row["sent"], row["tone"], t])
        # cues: shard (claim layer, filtered) must be a subset of the NLTK cues
        if full:
            mine = {"hedge": set(), "booster": set(), "negation": set()}
            for i, srow in enumerate(nl["sentences"]):
                sent_idx = sp.index((srow["start"], srow["end"]))
                for k, key in (("hedge", "hedges"), ("booster", "boosters"),
                               ("negation", "negations")):
                    for q in srow[key]:
                        if q["start"] is not None:
                            mine[k].add((sent_idx, q["start"], q["end"]))
            theirs = {"hedge": set(), "booster": set(), "negation": set()}
            for q in sh["cues"]:
                if q["kind"] in theirs:
                    theirs[q["kind"]].add((q["sent"], q["start"], q["end"]))
            for k in mine:
                c[f"cues_{k}_nltk"] += len(mine[k])
                c[f"cues_{k}_shard"] += len(theirs[k])
                c[f"cues_{k}_shard_not_in_nltk"] += len(theirs[k] - mine[k])
                c[f"cues_{k}_nltk_not_in_shard"] += len(mine[k] - theirs[k])
                if theirs[k] - mine[k]:
                    ex(f"cues_{k}_shard_not_in_nltk", [rid, sorted(theirs[k] - mine[k])[:3]])
    return {"n_sample": len(ids), "counts": dict(sorted(c.items())), "examples": examples}


def parity(shards: dict[str, Any], recs: dict[str, dict], ids: list[str]) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT / "site" / "py"))
    import nltk_core as site_core  # the browser copy (byte-identical to nlp/nltk_core.py)

    # live_nltk points NLTK at the Pyodide mount "/nltk_data" on import; natively we
    # redirect that one path to the vendored, checksum-verified data.
    real_cfg = site_core.configure_nltk_data
    data = str(ROOT / "nlp" / "nltk_data")
    site_core.configure_nltk_data = lambda d: real_cfg(data if d == "/nltk_data" else d)
    import live_nltk  # noqa: E402  (browser entry point, run natively)
    nlp = spacy_layer.get_nlp()
    rows = []
    for rid in ids:
        text = recs[rid]["abstract"]
        sh = shards[rid]
        live = json.loads(live_nltk.analyze(text))["result"]
        sp = spacy_layer.process_records([{"record_id": rid, "abstract": text}], nlp=nlp)
        sp = next(iter(sp))["sentences"]
        # same text, spaCy offsets, through the browser copy of the core
        same_sents = site_core.to_live_result(site_core.analyze_text(text, sp))
        b = sh["nltk"]
        rows.append({
            "record_id": rid,
            "n_sents_build_spacy": b["tone"]["n_sents"], "n_sents_browser_punkt": live["tone"]["n_sents"],
            "tone_mean_build": b["tone"]["mean"], "tone_mean_browser": live["tone"]["mean"],
            "share_pos_build": b["tone"]["share_pos"], "share_pos_browser": live["tone"]["share_pos"],
            "n_tokens_build": b["n_tokens"], "n_tokens_browser": live["tokens"]["n_tokens"],
            "ttr_build": b["ttr"], "ttr_browser": live["tokens"]["ttr"],
            "mtld_build": b["mtld"], "mtld_browser": live["tokens"]["mtld"],
            "hedge_cues_build": round(b["hedge_rate_per_sent"] * b["tone"]["n_sents"]),
            "hedge_cues_browser": sum(len(s["hedges"]) for s in live["sentences"]),
            "browser_core_on_spacy_sents_tone_mean": same_sents["tone"]["mean"],
            "browser_core_on_spacy_sents_n_tokens": same_sents["tokens"]["n_tokens"],
            "browser_core_on_spacy_sents_hedges": sum(len(s["hedges"]) for s in same_sents["sentences"]),
            "parity_note": live["parity_note"], "method_label": live["method_label"],
        })
    return {"n": len(rows), "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--parity", type=int, default=10)
    a = ap.parse_args(argv)
    nltk_layer.setup_nltk_data()
    shards = load_shards()
    recs = {r["record_id"]: r for r in spacy_layer.load_snapshot_records(SNAPSHOT)}
    ids = sample_ids(shards, a.n)
    pids = sample_ids(shards, a.parity)
    res = {"n_shard_records": len(shards), "structural_all_records": structural(shards),
           "contract_sample": contract(shards, recs, ids), "parity": parity(shards, recs, pids)}
    json.dump(res, sys.stdout, indent=1, sort_keys=True, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
