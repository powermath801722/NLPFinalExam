"""Validate design_rules.json: structure, regex compilation (Python + Node), and a reference run of test_cases.

Usage: python3 validate_design_rules.py PATH_TO_design_rules.json
The reference classifier is a minimal, spec-following prototype used only to check that the spec is
implementable and internally consistent. Pipeline owns the production implementation (ADR-0004).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import Any

path = sys.argv[1]
spec = json.load(open(path, encoding="utf-8"))
errors: list[str] = []

# ---------------------------------------------------------------- structure
labels = spec["labels"]
for lid, lab in labels.items():
    for key in ("display", "definition", "experimental", "design_group", "paradigm", "explicit", "indirect", "counter_cues", "ambiguous_example", "confusions"):
        if key not in lab:
            errors.append(f"{lid}: missing {key}")
    if not isinstance(lab.get("experimental"), bool):
        errors.append(f"{lid}: experimental not bool")
    if not lab["explicit"]:
        errors.append(f"{lid}: no explicit cues")
    if not lab["indirect"]:
        errors.append(f"{lid}: no indirect cues")
    for c in lab["indirect"]:
        if "group" not in c:
            errors.append(f"{lid}/{c['id']}: indirect cue without group")
if sorted(spec["precedence"]) != sorted(labels):
    errors.append("precedence does not cover labels exactly")
required = {"randomized_controlled_trial", "quasi_experimental", "observational", "survey", "qualitative", "mixed_methods", "case_study",
            "design_based_research", "system_evaluation", "literature_review", "systematic_review", "scoping_review", "meta_analysis",
            "conceptual_theoretical", "position_editorial"}
if set(labels) != required:
    errors.append(f"label set mismatch: {set(labels) ^ required}")
if "version" not in spec:
    errors.append("no version")
# labels with no counter-cues (allowed but reported)
no_counter = [k for k, v in labels.items() if not v["counter_cues"]]

# ---------------------------------------------------------------- collect every pattern
patterns: list[tuple[str, str, str]] = []


def walk(o: Any, where: str) -> None:
    if isinstance(o, dict):
        if "regex" in o and "id" in o:
            patterns.append((f"{where}/{o['id']}", o["regex"], o.get("flags", "i")))
        for k, v in o.items():
            walk(v, f"{where}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, f"{where}[{i}]")


walk(spec, "$")
ids = [p[0].rsplit("/", 1)[1] for p in patterns]
dups = sorted({i for i in ids if ids.count(i) > 1})
if dups:
    errors.append(f"duplicate pattern ids: {dups}")

py_ok = 0
for name, rx, fl in patterns:
    if "(see sample_size" in rx:
        continue
    try:
        re.compile(rx, re.I if "i" in fl else 0)
        py_ok += 1
    except re.error as e:
        errors.append(f"python re: {name}: {e}")
    if "(?<" in rx or "(?P" in rx or "(?i" in rx:
        errors.append(f"non-portable construct: {name}")

js_in = json.dumps([[n, r, f] for n, r, f in patterns if "(see sample_size" not in r])
js = "const ps=JSON.parse(require('fs').readFileSync(0,'utf8'));let ok=0,bad=[];for(const [n,r,f] of ps){try{new RegExp(r,f.includes('i')?'gi':'g');ok++}catch(e){bad.push(n+': '+e.message)}}console.log(JSON.stringify({ok,bad}))"
res = subprocess.run(["node", "-e", js], input=js_in, capture_output=True, text=True, check=True)
js_res = json.loads(res.stdout)
errors.extend("node RegExp: " + b for b in js_res["bad"])


# ---------------------------------------------------------------- reference classifier
def rx(p: dict) -> re.Pattern:
    return re.compile(p["regex"], re.I if "i" in p.get("flags", "i") else 0)


CTX = spec["sentence_context"]
SELF = rx(CTX["self_reference"])
ML = [rx(p) for p in CTX["method_like"]["patterns"]]
HEAD = rx(CTX["method_like"]["structured_headings"])
METHOD_HEADS = set(CTX["method_like"]["method_headings"])
SC = spec["scope_rules"]
BOUND = rx(SC["clause_boundaries"])
R = {r["id"]: r for r in SC["rules"]}
NEG_B, NEG_A = rx(R["negation"]["before"]), rx(R["negation"]["after"])
FUT, PREV, ENUM, REVCTX = rx(R["future_or_normative"]["marker"]), rx(R["previous_work"]["marker"]), rx(R["enumeration"]["marker"]), rx(R["review_context"]["marker"])
SS = {p["id"]: p for p in spec["extraction"]["sample_size"]["patterns"]}
SS_HUMAN = [rx(SS[k]) for k in ("SS_N_EQUALS", "SS_COUNT_HUMAN", "SS_WORD_HUMAN")]
ORDER = {k: i for i, k in enumerate(spec["precedence"])}
RANK = {"high": 3, "medium": 2, "low": 1}
EMPIRICAL = {"experimental", "non_experimental", "qualitative", "technical", "review"}


def units(title: str, abstract: str) -> list[dict]:
    out = []
    if title:
        for m in re.finditer(r"[^?:]+[?:]?", title):
            seg = m.group(0)
            if seg.strip(" :"):
                out.append({"field": "title", "sent": None, "text": seg, "base": m.start(), "method_like_forced": True})
    after_method_head = False
    for i, m in enumerate(re.finditer(r"[^.!?]+(?:[.!?]+|$)", abstract)):
        t = m.group(0)
        if not t.strip():
            continue
        h = HEAD.match(t)
        if h:
            after_method_head = h.group(0).strip(" :.-").lower() in METHOD_HEADS
        out.append({"field": "abstract", "sent": i, "text": t, "base": m.start(), "method_like_forced": after_method_head})
    return out


def has_human_n(t: str) -> bool:
    for r_ in SS_HUMAN:
        for m in r_.finditer(t):
            num = re.search(r"\d[\d,]*", m.group(0))
            if num and re.fullmatch(r"(19|20)\d\d", num.group(0)) and "=" not in m.group(0):
                continue
            return True
    return False


def clause_span(t: str, s: int, e: int) -> tuple[int, int]:
    lo, hi = 0, len(t)
    for b in BOUND.finditer(t):
        if b.end() <= s:
            lo = b.end()
        elif b.start() >= e and hi == len(t):
            hi = b.start()
    return lo, hi


def classify(title: str, abstract: str) -> dict:
    us = units(title, abstract)
    cues: list[dict] = []
    for ui, u in enumerate(us):
        t = u["text"]
        u["self"] = bool(SELF.search(t))
        u["method_like"] = u["method_like_forced"] or any(p.search(t) for p in ML) or has_human_n(t)
        for lid, lab in labels.items():
            for kind in ("explicit", "indirect"):
                for p in lab[kind]:
                    for m in rx(p).finditer(t):
                        cues.append({"label": lid, "kind": kind, "rule": p["id"], "group": p.get("group"), "u": ui, "s": m.start(), "e": m.end(),
                                     "text": m.group(0), "cap": p.get("caps_label_at"), "cancel": None})
    # counter-cues
    for c in cues:
        t = us[c["u"]]["text"]
        for cc in labels[c["label"]]["counter_cues"]:
            for m in rx(cc).finditer(t):
                if cc["id"] == "RCT_X_RANDOM_SAMPLE" and c["rule"] in ("RCT_ASSIGNED", "RCT_ASSIGNMENT"):
                    continue
                if cc["effect"] == "sentence" or (m.start() < c["e"] and c["s"] < m.end()):
                    c["cancel"] = cc["id"]
    # scope rules
    for c in cues:
        if c["cancel"]:
            continue
        u = us[c["u"]]
        t = u["text"]
        exempt = labels[c["label"]].get("scope_exempt", [])
        if t.strip().endswith("?"):
            c["cancel"] = "interrogative"; continue
        lo, hi = clause_span(t, c["s"], c["e"])
        win_start = lo
        toks = [m for m in re.finditer(r"\w+", t[lo:c["s"]])]
        if len(toks) > 3:
            win_start = lo + toks[-3].start()
        if NEG_B.search(t[win_start:c["s"]]) or NEG_A.search(t[c["e"]:hi]):
            c["cancel"] = "negation"; continue
        for rid, marker in (("future_or_normative", FUT), ("previous_work", PREV)):
            if rid in exempt:
                continue
            for m in marker.finditer(t):
                if m.start() < c["e"] and c["s"] < m.end() and rid == "future_or_normative" and m.group(0) == c["text"]:
                    continue
                if not u["self"]:
                    c["cancel"] = rid; break
                mlo, mhi = clause_span(t, m.start(), m.end())
                if mlo <= c["s"] < mhi:
                    c["cancel"] = rid; break
            if c["cancel"]:
                break
        if c["cancel"]:
            continue
        if not u["self"]:
            toks = list(re.finditer(r"\w+", t[:c["s"]]))
            ws = toks[-6].start() if len(toks) >= 6 else 0
            if ENUM.search(t[ws:c["s"]]):
                c["cancel"] = "enumeration"; continue
        if labels[c["label"]]["design_group"] != "review" and REVCTX.search(t):
            c["cancel"] = "review_context"
    live = [c for c in cues if not c["cancel"]]
    # within-label overlap: keep longest (explicit wins tie)
    live.sort(key=lambda c: (c["kind"] != "explicit", -(c["e"] - c["s"]), c["u"], c["s"]))
    kept: list[dict] = []
    for c in live:
        if any(k["label"] == c["label"] and k["u"] == c["u"] and k["s"] < c["e"] and c["s"] < k["e"] for k in kept):
            continue
        kept.append(c)
    allowed = {frozenset(p) for p in spec["matching"]["allowed_overlaps"]}
    live = [c for c in kept if not any(k is not c and k["label"] != c["label"] and k["u"] == c["u"] and k["s"] <= c["s"] and c["e"] <= k["e"]
                                       and (k["e"] - k["s"]) > (c["e"] - c["s"]) and frozenset((k["label"], c["label"])) not in allowed for k in kept)]
    # requires_no_empirical_cues
    if any(labels[c["label"]]["design_group"] in EMPIRICAL for c in live):
        live = [c for c in live if not ("requires_no_empirical_cues" in labels[c["label"]] and c["kind"] == "indirect")]

    def score(lid: str) -> str | None:
        cs = [c for c in live if c["label"] == lid]
        if not cs:
            return None
        if any(c["kind"] == "explicit" and us[c["u"]]["method_like"] for c in cs):
            conf = "high"
        elif any(c["kind"] == "explicit" for c in cs) or len({c["group"] for c in cs if c["kind"] == "indirect"}) >= 2:
            conf = "medium"
        else:
            conf = "low"
        if any(c["cap"] == "low" for c in cs):
            conf = "low"
        return conf

    if (score("randomized_controlled_trial") or "") in ("high", "medium"):
        live = [c for c in live if not (c["label"] == "quasi_experimental" and c["kind"] == "indirect" and c["group"] in ("comparison_group", "pre_post", "generic_experiment"))]
    if (score("system_evaluation") or "") in ("high", "medium"):
        live = [c for c in live if not (c["label"] == "observational" and c["group"] == "prediction")]
    conf = {lid: score(lid) for lid in labels}
    conf = {k: v for k, v in conf.items() if v}
    demoted = set()
    if "literature_review" in conf:
        emp = any(labels[k]["design_group"] in EMPIRICAL - {"review"} and RANK[v] >= 2 for k, v in conf.items())
        lr_this = any(c["label"] == "literature_review" and c["rule"] == "LR_THIS_REVIEW" for c in live) and conf["literature_review"] == "high"
        if emp and not lr_this:
            demoted.add("literature_review")
    cand = {k: v for k, v in conf.items() if k not in demoted}
    if not cand:
        return {"labels": sorted(conf), "primary": "unclassified", "confidence": "unclassified", "status": "abstained_no_cues"}
    top = max(RANK[v] for v in cand.values())
    tier = [k for k, v in cand.items() if RANK[v] == top]
    if top >= 2:
        for a, b in spec["confidence_rules"]["record_level"]["conflict_pairs"]:
            if a in tier and b in tier:
                return {"labels": sorted(conf), "primary": "unclassified", "confidence": "unclassified", "status": "abstained_conflict"}
    primary = min(tier, key=lambda k: ORDER[k])
    return {"labels": sorted(conf), "primary": primary, "confidence": cand[primary], "status": "classified", "conf": conf}


fails = []
cases = spec["test_cases"]["cases"]
for case in cases:
    out = classify(case.get("title", ""), case["abstract"])
    problems = []
    if "expected_primary" in case and out["primary"] != case["expected_primary"]:
        problems.append(f"primary {out['primary']} != {case['expected_primary']}")
    if "expected_confidence" in case and out["confidence"] != case["expected_confidence"]:
        problems.append(f"confidence {out['confidence']} != {case['expected_confidence']}")
    if "expected_status" in case and out["status"] != case["expected_status"]:
        problems.append(f"status {out['status']} != {case['expected_status']}")
    for a in case.get("expected_absent", []):
        if a in out["labels"]:
            problems.append(f"{a} should be absent")
    for a in case.get("expected_labels_include", []):
        if a not in out["labels"]:
            problems.append(f"{a} missing")
    if "expected_labels_include" in case and out["primary"] != case["expected_labels_include"][0]:
        problems.append(f"primary {out['primary']} != {case['expected_labels_include'][0]}")
    if problems:
        fails.append((case["id"], problems, out))

# sample-size examples
ss_fail = []
for ex in spec["extraction"]["sample_size"]["test_examples"]:
    found = []
    for p in spec["extraction"]["sample_size"]["patterns"]:
        for m in rx(p).finditer(ex["text"]):
            num = re.search(r"\d[\d,]*", m.group(0))
            if p["id"] != "SS_N_EQUALS" and num and re.fullmatch(r"(19|20)\d\d", num.group(0)):
                continue
            found.append(p["id"])
    exp = sorted(e["rule"] for e in ex["expected"])
    if sorted(found) != exp:
        ss_fail.append((ex["text"], sorted(found), exp))

print(json.dumps({
    "labels": len(labels), "patterns_total": len(patterns), "python_compiled": py_ok, "node_compiled": js_res["ok"],
    "labels_without_counter_cues": no_counter,
    "structure_and_regex_errors": errors,
    "test_cases": len(cases), "test_failures": [[f[0], f[1], {k: f[2][k] for k in ("primary", "confidence", "status", "labels")}] for f in fails],
    "sample_size_examples": len(spec["extraction"]["sample_size"]["test_examples"]), "sample_size_failures": ss_fail,
}, indent=1))
sys.exit(1 if errors or fails or ss_fail else 0)
