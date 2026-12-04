"""Adjudication of the two benchmark passes into gold (GUIDELINES.md §9 steps 5-6).

Owner: Validation (``nlp-evaluator``).

``disagreements(pass_a, pass_b)`` enumerates the adjudication queue.
``build_gold(pass_a, pass_b, log)`` rebuilds ``gold.jsonl`` rows from the two
passes plus the decisions in ``adjudication_log.json``; it raises if any
disagreement has no decision, so gold cannot silently inherit one pass.

Agreed labels are kept as they are. Sentence units are pass A's spaCy parser
sentences (ADR-0002); pass B sentences that do not map one to one onto them
(``agreement.map_sentences``) are always adjudicated, with pass B's label
projected from the pass B sentence of maximum overlap.

The decision log holds ids, offsets, labels, rule references and short notes
only, never abstract text, so it can be committed.
"""
from __future__ import annotations

from typing import Iterable, Mapping, Sequence

from nlp.evaluation.agreement import map_sentences
from nlp.evaluation.split import canonical_id

SENT_FIELDS = ("role", "direction", "hedged", "negated")
GOLD_DISCLOSURE = "AI-assisted reference labels, not human gold"


def _by_id(rows: Iterable[Mapping]) -> dict[str, Mapping]:
    return {canonical_id(r["record_id"]): r for r in rows}


def _sent_view(s: Mapping) -> dict:
    return {"role": s["role"], "direction": s.get("direction"), "hedged": s["hedged"],
            "negated": s["negated"]}


def _ent_key(e: Sequence) -> tuple[int, int, str]:
    return (int(e[0]), int(e[1]), str(e[2]))


def _clusters(only_a: list, only_b: list) -> list[dict]:
    """Group pass-specific spans that overlap into clusters (sorted, deterministic)."""
    items = sorted([(tuple(e[:3]), "a", e) for e in only_a] + [(tuple(e[:3]), "b", e) for e in only_b])
    out: list[dict] = []
    cur: dict | None = None
    for key, who, e in items:
        if cur is not None and key[0] < cur["end"]:
            cur[who].append(list(e))
            cur["end"] = max(cur["end"], key[1])
        else:
            if cur is not None:
                out.append(cur)
            cur = {"start": key[0], "end": key[1], "a": [], "b": []}
            cur[who].append(list(e))
    if cur is not None:
        out.append(cur)
    return out


def disagreements(pass_a: Sequence[Mapping], pass_b: Sequence[Mapping]) -> list[dict]:
    """Every item on which the passes differ, in a stable order, with both values."""
    a, b = _by_id(pass_a), _by_id(pass_b)
    if set(a) != set(b):
        raise ValueError("passes cover different records")
    queue: list[dict] = []
    for rid in sorted(a):
        ra, rb = a[rid], b[rid]
        if ra["text_sha256"] != rb["text_sha256"]:
            raise ValueError(f"{rid}: passes annotated different texts")
        if ra["study_design"] != rb["study_design"]:
            queue.append({"record_id": rid, "component": "study_design",
                          "a": ra["study_design"], "b": rb["study_design"]})
        ta, tb = set(ra["taxonomy"]), set(rb["taxonomy"])
        for lab in sorted(ta ^ tb):
            queue.append({"record_id": rid, "component": "taxonomy", "label": lab,
                          "a": lab in ta, "b": lab in tb})
        ea = {_ent_key(e): e for e in ra["entities"]}
        eb = {_ent_key(e): e for e in rb["entities"]}
        for c in _clusters([ea[k] for k in ea if k not in eb], [eb[k] for k in eb if k not in ea]):
            queue.append({"record_id": rid, "component": "entities", "start": c["start"], "end": c["end"],
                          "a": c["a"], "b": c["b"]})
        for k in sorted(ea.keys() & eb.keys()):
            if ea[k][3] != eb[k][3]:
                queue.append({"record_id": rid, "component": "entity_id", "start": k[0], "end": k[1],
                              "label": k[2], "a": ea[k][3], "b": eb[k][3]})
        mp = map_sentences(ra["text"], ra["sentences"], rb["sentences"])
        for i, sa in enumerate(ra["sentences"]):
            j = mp["one_to_one"][i]
            mapped = j is not None
            jb = j if mapped else mp["max_overlap"][i]
            vb = _sent_view(rb["sentences"][jb]) if jb is not None else None
            va = _sent_view(sa)
            if mapped and va == vb:
                continue
            queue.append({"record_id": rid, "component": "sentence", "start": sa["start"], "end": sa["end"],
                          "mapped_one_to_one": mapped, "a": va, "b": vb,
                          "fields": [f for f in SENT_FIELDS if vb is None or va[f] != vb[f]] or list(SENT_FIELDS)})
    return queue


def item_key(d: Mapping) -> tuple:
    """Key that identifies a queue item and its decision."""
    c = d["component"]
    if c == "study_design":
        return (d["record_id"], c)
    if c == "taxonomy":
        return (d["record_id"], c, d["label"])
    if c == "entity_id":
        return (d["record_id"], c, d["start"], d["end"], d["label"])
    return (d["record_id"], c, d["start"], d["end"])


def outcome(item: Mapping, decision) -> str:
    """'A', 'B', 'both' (A and B agree after projection) or 'neither' for one decision."""
    c = item["component"]
    if c == "entities":
        key = lambda spans: sorted(tuple(s[:3]) for s in spans)  # noqa: E731
        dec, a, b = key(decision), key(item["a"]), key(item["b"])
    elif c == "sentence":
        fields = item["fields"] or list(SENT_FIELDS)
        dec = tuple(decision.get(f) for f in fields)
        a = tuple(item["a"].get(f) for f in fields)
        b = tuple(item["b"].get(f) for f in fields) if item["b"] else None
    else:
        dec, a, b = decision, item["a"], item["b"]
    if dec == a and dec == b:
        return "both"
    if dec == a:
        return "A"
    if dec == b:
        return "B"
    return "neither"


def build_gold(pass_a: Sequence[Mapping], pass_b: Sequence[Mapping], log: Mapping) -> list[dict]:
    """Gold rows (sorted by record_id) from the passes and the decision log.

    Raises ``ValueError`` if a disagreement has no decision or a decision has
    no matching disagreement (the log and the passes are out of sync).
    """
    queue = disagreements(pass_a, pass_b)
    decisions = {item_key(d): d["decision"] for d in log["decisions"]}
    keys = {item_key(d) for d in queue}
    missing = sorted(keys - decisions.keys())
    extra = sorted(decisions.keys() - keys)
    if missing or extra:
        raise ValueError(f"log out of sync: {len(missing)} undecided (e.g. {missing[:2]}), "
                         f"{len(extra)} unknown (e.g. {extra[:2]})")
    by_rec: dict[str, list[dict]] = {}
    for d in queue:
        by_rec.setdefault(d["record_id"], []).append(d)
    a, b = _by_id(pass_a), _by_id(pass_b)
    gold = []
    for rid in sorted(a):
        ra, rb = a[rid], b[rid]
        items = by_rec.get(rid, [])
        design = ra["study_design"]
        tax = set(ra["taxonomy"]) & set(rb["taxonomy"])
        ea = {_ent_key(e): e for e in ra["entities"]}
        eb = {_ent_key(e): e for e in rb["entities"]}
        ents = {k: list(ea[k]) for k in ea.keys() & eb.keys()}
        sents = {(s["start"], s["end"]): dict(s) for s in ra["sentences"]}
        for d in items:
            dec = decisions[item_key(d)]
            c = d["component"]
            if c == "study_design":
                design = dec
            elif c == "taxonomy":
                if dec:
                    tax.add(d["label"])
            elif c == "entities":
                for e in dec:
                    ents[_ent_key(e)] = list(e)
            elif c == "entity_id":
                ents[(d["start"], d["end"], d["label"])][3] = dec
            elif c == "sentence":
                s = sents[(d["start"], d["end"])]
                for f in SENT_FIELDS:
                    s.pop(f, None)
                s.update({"role": dec["role"], "hedged": dec["hedged"], "negated": dec["negated"]})
                if dec["role"] == "finding":
                    s["direction"] = dec["direction"]
        if "none" in tax and len(tax) > 1:
            raise ValueError(f"{rid}: 'none' combined with categories after adjudication")
        if not tax:
            tax = {"none"}
        ent_list = sorted(ents.values(), key=lambda e: (e[0], e[1], e[2]))
        for x, y in zip(ent_list, ent_list[1:]):
            if y[0] < x[1]:
                raise ValueError(f"{rid}: overlapping gold spans {x[:3]} and {y[:3]}")
        sent_list = []
        for key in sorted(sents):
            s = sents[key]
            out = {"start": s["start"], "end": s["end"], "role": s["role"], "hedged": s["hedged"],
                   "negated": s["negated"]}
            if s["role"] == "finding":
                out["direction"] = s["direction"]
            if s.get("bad_split"):
                out["bad_split"] = True
            sent_list.append(out)
        gold.append({
            "record_id": ra["record_id"], "text_sha256": ra["text_sha256"], "text": ra["text"],
            "title": ra.get("title"), "guidelines": ra["guidelines"],
            "guidelines_sha256": log["guidelines_sha256"],
            "annotators": ["A", "B"], "adjudicated": True,
            "label_provenance": log["label_provenance"],
            "entities": ent_list, "taxonomy": sorted(tax), "study_design": design,
            "sentences": sent_list,
            "notes": "Adjudicated from pass A and pass B; decisions in adjudication_log.json."
                     + (" non_english" if rid in set(log.get("non_english_records", [])) else ""),
        })
    return gold


def outcome_summary(log: Mapping, queue: Sequence[Mapping]) -> dict:
    """Counts of decisions that went to A, B, both (projection agreed) or neither, per component."""
    decisions = {item_key(d): d["decision"] for d in log["decisions"]}
    out: dict[str, dict[str, int]] = {}
    for item in queue:
        comp = item["component"]
        if comp == "sentence":  # one count per disputed field
            for f in item["fields"] or list(SENT_FIELDS):
                one = {**item, "fields": [f]}
                o = outcome(one, decisions[item_key(item)])
                if not item["mapped_one_to_one"] and o == "both":
                    o = "projected_agree"
                key = f"sentence.{f}" + ("" if item["mapped_one_to_one"] else ".unmapped")
                out.setdefault(key, {}).setdefault(o, 0)
                out[key][o] += 1
            continue
        o = outcome(item, decisions[item_key(item)])
        if comp == "entity_id" and str(item["a"]).startswith("new:") and str(item["b"]).startswith("new:"):
            o = "naming_only"
        out.setdefault(comp, {}).setdefault(o, 0)
        out[comp][o] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(out.items())}


# ------------------------------------------------------------------------- CLI


def _main(argv: Sequence[str] | None = None) -> int:
    """Rebuild gold.jsonl from the passes + adjudication_log.json; write GOLD.json and PROVENANCE.json."""
    import argparse
    import hashlib
    import json
    from pathlib import Path

    from nlp.evaluation import agreement as G

    ap = argparse.ArgumentParser(description="Rebuild benchmark gold from passes A/B and the adjudication log.")
    ap.add_argument("--bench", default="data/annotations/benchmark")
    a = ap.parse_args(argv)
    bench = Path(a.bench)
    read = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]  # noqa: E731
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    pa, pb = read(bench / "pass_a.jsonl"), read(bench / "pass_b.jsonl")
    log_path = bench / "adjudication_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8"))
    gold = build_gold(pa, pb, log)
    gold_path = bench / "gold.jsonl"
    gold_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in gold),
                         encoding="utf-8")
    gsha = sha(gold_path)
    queue = disagreements(pa, pb)
    manifest = {
        "schema": "eduintel.gold_manifest", "version": "1.0.0", "split": "benchmark",
        "gold_file": "data/annotations/benchmark/gold.jsonl (git-ignored; third-party abstract text)",
        "gold_sha256": gsha, "n_records": len(gold),
        "n_entity_spans": sum(len(r["entities"]) for r in gold),
        "n_sentences": sum(len(r["sentences"]) for r in gold),
        "guidelines": log["guidelines"], "guidelines_sha256": log["guidelines_sha256"],
        "pass_a_sha256": sha(bench / "pass_a.jsonl"), "pass_b_sha256": sha(bench / "pass_b.jsonl"),
        "adjudication_log_sha256": sha(log_path), "n_adjudication_items": len(queue),
        "label_provenance": log["label_provenance"], "disclosure": log["disclosure"],
        "rebuild": "python -m nlp.evaluation.adjudicate --bench data/annotations/benchmark",
        "written_on": log["date"],
        "hashed_before_system_output_was_read": True,
    }
    (bench / "GOLD.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                                     encoding="utf-8")
    agr_path = bench / "agreement.json"
    agr = json.loads(agr_path.read_text(encoding="utf-8")) if agr_path.exists() else G.agreement_report(bench)
    meta = bench.parents[1] / "metadata"
    cats = [c["id"] for c in json.loads((meta / "taxonomy.json").read_text(encoding="utf-8"))["categories"]]
    designs = list(json.loads((meta / "design_rules.json").read_text(encoding="utf-8"))["labels"]) + ["unclassified"]
    prov = G.provenance_payload(agr, gsha, log["guidelines_sha256"], taxonomy_labels=cats, design_labels=designs)
    (bench / "PROVENANCE.json").write_text(json.dumps(prov, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                                           encoding="utf-8")
    print(f"gold {gsha} ({len(gold)} records); wrote GOLD.json, PROVENANCE.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
