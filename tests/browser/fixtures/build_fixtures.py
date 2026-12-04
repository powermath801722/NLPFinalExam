"""Build development fixtures for the EDUINTEL front end (tests/browser/fixtures/data/*.json).

These are NOT research records and must never be copied to site/data/. They start from each
schema's embedded `examples` instance (the envelope and field shapes) and add a handful of
clearly labelled placeholder records ("schema fixture") so that every view has something to
render. Every file is validated against its schema before it is written.

Run:  .venv/bin/python tests/browser/fixtures/build_fixtures.py
Use:  open the site with ?fixtures=1 (see site/js/data.js and tests/browser/serve.mjs).
"""

from __future__ import annotations

import copy
import json
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

REPO = Path(__file__).resolve().parents[3]
SCHEMAS = {p.name.replace(".schema.json", ""): json.loads(p.read_text("utf-8"))
           for p in (REPO / "schemas").glob("*.schema.json")}
OUT = REPO / "tests" / "browser" / "fixtures" / "data"
REGISTRY = Registry().with_resources(
    (s["$id"], Resource.from_contents(s, default_specification=DRAFT202012)) for s in SCHEMAS.values())

SNAP = "2026-12-05"
PROV = copy.deepcopy(SCHEMAS["aggregates"]["examples"][0]["provenance"])


def envelope(name: str, data: dict, generated_by: list[str]) -> dict:
    ex = SCHEMAS[name]["examples"][0]
    prov = {**PROV, "generated_by": generated_by}
    return {"schema": f"eduintel/{name}", "schema_version": ex["schema_version"], "provenance": prov, "data": data}


# ---------------------------------------------------------------------------------------------
# Taxonomy (real category ids from data/metadata/taxonomy.json, so the section mapping is real)
# ---------------------------------------------------------------------------------------------
META = json.loads((REPO / "data/metadata/taxonomy.json").read_text("utf-8"))
SECTION_OF: dict[str, str] = {}
for key, sec in META["app_sections"].items():
    if sec["role"] == "topic_section":
        for cid in sec["primary_categories"]:
            SECTION_OF.setdefault(cid, key)
CATS = [{"id": c["id"], "name": c["label"], "definition": c["definition"][:300],
         "inclusion": [], "exclusion": [], "view": SECTION_OF.get(c["id"])} for c in META["categories"]]

DESIGNS = [("rct", "Randomised controlled trial", "quantitative", 4, "experimental"),
           ("quasi_experimental", "Quasi-experimental", "quantitative", 3, "experimental"),
           ("survey", "Survey", "quantitative", 2, "observational"),
           ("qualitative_interview", "Interview study", "qualitative", 2, "observational"),
           ("systematic_review", "Systematic review", "secondary", 5, "review"),
           ("unclassified", "Unclassified", None, 0, "unspecified")]
GROUPS = {"experimental": "Experimental", "observational": "Observational", "review": "Review",
          "unspecified": "Unspecified"}
POPS = [("k12", "K-12"), ("higher_education", "Higher education"), ("teachers", "Teachers")]
ROLES = ["background", "objective", "method", "finding", "interpretation", "recommendation",
         "limitation", "future_work"]
DIRS = [("positive", "Positive reported"), ("mixed", "Mixed reported"), ("null", "No difference reported"),
        ("negative", "Negative reported"), ("unclear", "Unclear reported"), ("not_stated", "Not stated")]
ENT = [("chatgpt", "AI_SYSTEM", "ChatGPT"), ("intelligent_tutoring_system", "AI_SYSTEM", "intelligent tutoring system"),
       ("higher_education", "POPULATION", "higher education"), ("k12", "POPULATION", "K-12"),
       ("randomized_controlled_trial", "RESEARCH_METHOD", "randomized controlled trial"),
       ("learning_outcomes", "LEARNING_OUTCOME", "learning outcomes")]
ENT_LABELS = ["AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME", "POPULATION", "POLICY_FRAMEWORK", "DATASET"]

taxonomy = envelope("taxonomy", {
    "taxonomy_version": "taxonomy v1.0", "design_rules_version": "design_rules v1.0", "claim_cues_version": "claims v1.0",
    "categories": CATS,
    "design_labels": [{"id": i, "display": d, "paradigm": p, "precedence": n} for i, d, p, n, _ in DESIGNS],
    "design_groups": [{"id": g, "display": d, "design_labels": [i for i, _, _, _, gg in DESIGNS if gg == g]}
                      for g, d in GROUPS.items()],
    "populations": [{"id": i, "display": d, "description": None} for i, d in POPS],
    "sentence_roles": [{"id": r, "display": r.replace("_", " ").capitalize(), "description": None} for r in ROLES],
    "directions": [{"id": i, "display": d, "description": None} for i, d in DIRS],
    "entity_labels": [{"id": l, "display": l.replace("_", " ").title(), "description": None} for l in ENT_LABELS],
    "entities": sorted([{"id": i, "label": l, "display": d} for i, l, d in ENT], key=lambda e: e["id"]),
}, ["curated specification"])

# ---------------------------------------------------------------------------------------------
# Fixture records
# ---------------------------------------------------------------------------------------------
ENT_DISPLAY = {i: d for i, _, d in ENT}
ENT_LABEL = {i: l for i, l, _ in ENT}
S = {  # sentence templates: (text, role, direction, cue word, cue kind)
    "bg": ("Fixture background sentence about ChatGPT in higher education.", "background", None),
    "obj": ("This schema fixture examines learning outcomes in a placeholder sample.", "objective", None),
    "m_rct": ("We ran a randomized controlled trial with 120 students.", "method", None),
    "m_q": ("We conducted a quasi-experimental comparison.", "method", None),
    "m_s": ("A survey was administered to participants.", "method", None),
    "f_pos": ("Scores were higher in the placeholder group.", "finding", "positive"),
    "f_null": ("No significant difference was found between the groups.", "finding", "null"),
    "f_unc": ("The effect of the placeholder condition on outcomes was unclear.", "finding", "unclear"),
    "f_neg": ("Reported engagement was lower in the placeholder condition.", "finding", "negative"),
    "i_may": ("These fixture results may suggest a benefit.", "interpretation", None),
    "lim": ("A limitation is the small placeholder sample.", "limitation", None),
    "fw": ("Future work should examine longer periods.", "future_work", None),
}
HEDGES = ["may", "suggest"]
SPEC = [  # id, title, year, source, type, venue, cats, design, dconf, pops, ents, sentence keys, tier, doi
    ("W9000001", "Schema fixture 1: tutoring system and learning outcomes", 2024, "openalex", "article", 0, [("ai_tutoring", "high"), ("learning_achievement", "medium")], "rct", "high", ["higher_education"], ["chatgpt", "higher_education", "learning_outcomes", "randomized_controlled_trial"], ["bg", "obj", "m_rct", "f_pos", "i_may", "lim", "fw"], "restricted", "10.9999/fixture.1"),
    ("W9000002", "Schema fixture 2: tutoring system in K-12", 2025, "openalex", "article", 1, [("ai_tutoring", "medium")], "quasi_experimental", "medium", ["k12"], ["intelligent_tutoring_system", "k12", "learning_outcomes"], ["obj", "m_q", "f_null", "lim"], "open", "10.9999/fixture.2"),
    ("W9000003", "Schema fixture 3: academic integrity and generative AI", 2025, "openalex", "article", 0, [("academic_integrity", "high")], "survey", "medium", ["higher_education"], ["chatgpt", "higher_education"], ["bg", "m_s", "f_neg", "fw"], "restricted", "10.9999/fixture.3"),
    ("W9000004", "Schema fixture 4: privacy concerns in learning analytics", 2023, "openalex", "review", 2, [("privacy", "high"), ("algorithmic_bias", "low")], "systematic_review", "high", ["k12", "higher_education"], ["chatgpt", "k12"], ["bg", "f_pos", "lim"], "restricted", "10.9999/fixture.4"),
    ("W9000005", "Schema fixture 5: teacher workload and automated feedback", 2024, "openalex", "article", 1, [("teacher_workload", "medium"), ("automated_assessment", "medium")], "unclassified", None, ["teachers"], ["chatgpt", "higher_education"], ["obj", "f_pos", "i_may"], "restricted", "10.9999/fixture.5"),
    ("W9000006", "Schema fixture 6: accessibility of conversational agents", 2026, "openalex", "article", 0, [("accessibility", "high"), ("educational_equity", "low")], "qualitative_interview", "medium", ["higher_education"], ["chatgpt", "higher_education"], ["obj", "m_s", "f_pos", "fw"], "open", "10.9999/fixture.6"),
    ("ERIC:EJ9000007", "Schema fixture 7: critical thinking and AI assistants", 2024, "eric", "article", 2, [("critical_thinking", "medium"), ("learning_achievement", "low")], "quasi_experimental", "low", ["higher_education"], ["chatgpt", "higher_education", "learning_outcomes"], ["bg", "m_q", "f_neg", "lim"], "restricted", None),
    ("ERIC:ED9000008", "Schema fixture 8: institutional policy on generative AI", 2025, "eric", "report", 2, [("institutional_governance", "medium")], "unclassified", None, ["higher_education"], ["chatgpt", "higher_education"], ["obj", "f_null", "f_unc"], "restricted", None),
    ("W9000009", "Schema fixture 9: equity of access to AI tutors", 2024, "openalex", "article", 1, [("educational_equity", "medium"), ("ai_tutoring", "medium")], "survey", "medium", ["k12"], ["intelligent_tutoring_system", "k12"], ["bg", "f_neg", "i_may", "fw"], "restricted", "10.9999/fixture.9"),
    ("W9000010", "Schema fixture 10: engagement and motivation with chatbots", 2025, "openalex", "article", 0, [("student_engagement", "high"), ("motivation", "medium")], "rct", "medium", ["higher_education"], ["chatgpt", "higher_education", "randomized_controlled_trial"], ["bg", "m_rct", "f_pos", "lim"], "open", "10.9999/fixture.10"),
    ("W9000011", "Schema fixture 11: bias in automated grading", 2026, "openalex", "article", 1, [("algorithmic_bias", "high"), ("automated_assessment", "high")], "quasi_experimental", "medium", ["higher_education"], ["chatgpt", "higher_education"], ["obj", "m_q", "f_neg"], "restricted", "10.9999/fixture.11"),
    ("W9000012", "Schema fixture 12: creativity and knowledge retention", 2023, "openalex", "article", 2, [("creativity", "medium"), ("knowledge_retention", "medium")], "rct", "high", ["k12"], ["chatgpt", "k12", "randomized_controlled_trial"], ["obj", "m_rct", "f_pos", "f_null"], "restricted", "10.9999/fixture.12"),
]
VENUES = ["Fixture Journal of Placeholder Studies", "Fixture Conference Proceedings", "Fixture Report Series"]
PER_SHARD = 6
DESIGN_GROUP = {i: g for i, _, _, _, g in DESIGNS}


def find(text: str, term: str):
    i = text.lower().find(term.lower())
    return (i, i + len(term)) if i >= 0 else None


def build_record(idx: int, spec: tuple) -> tuple[list, dict]:
    rid, title, year, src, typ, venue, cats, design, dconf, pops, ents, skeys, tier, doi = spec
    sents, text, pos = [], "", 0
    for si, k in enumerate(skeys):
        t, role, direction = S[k]
        start = len(text) + (1 if text else 0)
        text = (text + " " + t) if text else t
        sents.append((si, start, start + len(t), role, direction, t))
    excerpt = tier == "restricted"
    if excerpt:  # restricted tier: at most 100 words; keep the first 4 sentences (fixture texts are short anyway)
        sents = sents[:4]
        text = text[: sents[-1][2]]
    rows, cues, entities = [], [], []
    for si, start, end, role, direction, t in sents:
        low = t.lower()
        hedged = any(h in low.split() or h in low for h in HEDGES) and role == "interpretation"
        rows.append([si, start, end, role, direction, None, hedged, False, "no " in low or "not " in low, 0.0])
        m = find(t, t.split()[0] if role != "finding" else "found" if "found" in low else t.split()[0])
        cues.append(["role", role, si, start + (m[0] if m else 0), start + (m[1] if m else len(t.split()[0])), f"ROLE_{role.upper()}_1"])
        for h in HEDGES:
            if hedged and (mm := find(t, h)):
                cues.append(["hedge", h, si, start + mm[0], start + mm[1], "HEDGE_MODAL"]); break
        if design != "unclassified" and role == "method":
            kw = {"rct": "randomized controlled trial", "quasi_experimental": "quasi-experimental", "survey": "survey"}.get(design)
            if kw and (mm := find(t, kw)):
                cues.append(["design", design, si, start + mm[0], start + mm[1], "DESIGN_" + design.upper()])
        for eid in ents:
            if (mm := find(t, ENT_DISPLAY[eid])):
                entities.append([start + mm[0], start + mm[1], ENT_LABEL[eid], eid, "ruler"])
    entities.sort()
    cues.sort(key=lambda c: (c[3], c[4], c[0]))
    dirs = sorted({r[4] for r in rows if r[4]})
    index_row = [rid, title, year, [src], typ, venue, [list(c) for c in cats], design, dconf, pops, ents[:3], dirs, True, True if tier == "open" else None, idx * 3, idx // PER_SHARD]
    src_id = rid.replace("ERIC:", "")
    url = {"openalex": f"https://openalex.org/{rid}", "eric": f"https://eric.ed.gov/?id={src_id}"}[src]
    source_url = f"https://doi.org/{doi}" if doi else url
    if excerpt:
        attr = "Excerpt from the abstract (not the full text). (c) the authors or publisher. Shown for scholarly analysis. See the source for terms."
    else:
        attr = "(c) the authors or publisher; licence reported by the source: CC BY. Source: " + source_url
    shard_rec = {
        "record_id": rid, "doi": doi, "authors": ["A. Fixture", "B. Placeholder", "C. Example"], "authors_truncated": idx % 4 == 0,
        "source_records": [{"source": src, "source_id": src_id, "url": url, "query_id": "oa-core-v1" if src == "openalex" else "eric-core-v1", "retrieved_at": "2026-12-05T09:00:00Z"}],
        "n_in_corpus_citations": idx % 3,
        "abstract_display": {"text": text, "is_excerpt": excerpt, "rights_tier": tier, "attribution": attr, "source_url": source_url},
        "n_sentences_total": len(skeys), "sentences": rows, "cues": cues, "entities": entities,
        "concepts": ["placeholder sample", "fixture sentence"], "claims": [],
        "design_labels": [] if design == "unclassified" else [design],
        "design_paradigm": next((p for i, _, p, _, _ in DESIGNS if i == design), None),
        "sample_size": {"n": 120, "unit": "students", "start": 0, "end": 3} if "m_rct" in skeys and not excerpt else None,
        "nltk": {"n_tokens": len(text.split()), "n_types": len(set(text.lower().split())), "ttr": 0.8, "mattr": None, "mtld": None, "hedge_rate_per_sent": 0.0, "tone": {"n_sents": len(rows), "mean": 0.1, "share_pos": 0.25, "share_neg": 0.0}},
        "similar": [],
    }
    if shard_rec["sample_size"]:  # point the sample-size span at "120 students" inside the method sentence
        for si, start, end, role, direction, t in sents:
            if (mm := find(t, "120 students")):
                shard_rec["sample_size"].update(start=start + mm[0], end=start + mm[1])
    return index_row, shard_rec


built = [build_record(i, s) for i, s in enumerate(SPEC)]
ids = [s[0] for s in SPEC]
for i, (_, rec) in enumerate(built):  # similar: neighbours sharing a category
    mycats = {c[0] for c in SPEC[i][6]}
    rec["similar"] = [{"record_id": SPEC[j][0], "score": round(0.9 - 0.1 * k, 2)} for k, j in enumerate(
        [j for j in range(len(SPEC)) if j != i and mycats & {c[0] for c in SPEC[j][6]}][:3])]

INDEX_COLS = SCHEMAS["records_index"]["properties"]["data"]["properties"]["columns"]["const"]
SHARD_COLS = SCHEMAS["records_shard"]["properties"]["data"]["properties"]["columns"]["const"] if "const" in SCHEMAS["records_shard"]["properties"]["data"]["properties"]["columns"] else SCHEMAS["records_shard"]["examples"][0]["data"]["columns"]
SHARD_COLS = SCHEMAS["records_shard"]["examples"][0]["data"]["columns"]
records_index = envelope("records_index", {
    "n_records": len(SPEC), "records_per_shard": PER_SHARD, "venues": VENUES, "columns": INDEX_COLS,
    "records": [r for r, _ in built]}, ["source metadata", "spaCy", "rule-based classifier"])
shards = {}
for n in range((len(SPEC) + PER_SHARD - 1) // PER_SHARD):
    recs = [rec for i, (_, rec) in enumerate(built) if i // PER_SHARD == n]
    shards[n] = envelope("records_shard", {
        "shard": n, "captions": SCHEMAS["records_shard"]["examples"][0]["data"]["captions"], "columns": SHARD_COLS,
        "records": recs}, ["NLTK", "spaCy", "rule-based classifier", "scikit-learn", "source metadata"])

# ---------------------------------------------------------------------------------------------
# Aggregates, trends, evidence, conflicts, gaps
# ---------------------------------------------------------------------------------------------
def kc(counter: Counter, order=None):
    keys = sorted(counter, key=lambda k: (-counter[k], str(k))) if order is None else order
    return [{"key": k, "n": counter[k]} for k in keys]

cat_ct, des_ct, pop_ct, dir_ct, ent_ct, yr_ct = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
cxy, cxd, cxp = Counter(), Counter(), Counter()
for s, (row, rec) in zip(SPEC, built):
    for c, _ in s[6]:
        cat_ct[c] += 1; cxy[(c, s[2])] += 1; cxd[(c, s[7])] += 1
        for p in s[9]: cxp[(c, p)] += 1
    des_ct[s[7]] += 1; yr_ct[s[2]] += 1
    for p in s[9]: pop_ct[p] += 1
    for d in row[11]: dir_ct[d] += 1
    for e in s[10]: ent_ct[e] += 1
aggregates = envelope("aggregates", {
    "n_records": len(SPEC), "n_unclassified_category": 0, "n_unclassified_design": des_ct["unclassified"],
    "by_year": kc(yr_ct, sorted(yr_ct)), "by_source": kc(Counter(s[3] for s in SPEC)), "by_type": kc(Counter(s[4] for s in SPEC)),
    "by_category": kc(cat_ct), "by_design": kc(des_ct), "by_population": kc(pop_ct), "by_direction": kc(dir_ct), "by_entity": kc(ent_ct),
    "category_by_year": [{"row": r, "col": c, "n": n} for (r, c), n in sorted(cxy.items())],
    "category_by_design": [{"row": r, "col": c, "n": n} for (r, c), n in sorted(cxd.items())],
    "category_by_population": [{"row": r, "col": c, "n": n} for (r, c), n in sorted(cxp.items())],
    "caption": "Counts of records in this corpus (schema fixtures, not research records). Records can carry several labels."},
    ["source metadata", "rule-based classifier"])

years = sorted(yr_ct)
partial = [2026]
def series(dim, key, pred):
    pts = []
    for y in years:
        n = sum(1 for s in SPEC if s[2] == y and pred(s)); tot = yr_ct[y]
        sup = tot < 2
        pts.append({"year": y, "n": n, "n_year_total": tot, "share": None if sup else round(n / tot, 4), "suppressed": sup, "partial_year": y in partial})
    return {"dimension": dim, "key": key, "points": pts}
trends = envelope("trends", {
    "min_n_year": 2, "partial_years": partial, "year_totals": [{"key": y, "n": yr_ct[y]} for y in years],
    "series": [series("category", c, lambda s, c=c: c in [x for x, _ in s[6]]) for c in sorted(cat_ct)]
              + [series("design", d, lambda s, d=d: s[7] == d) for d in sorted(des_ct)],
    "caption": "Shares of this corpus per year; 2026 is a partial year. Not a forecast."}, ["source metadata", "rule-based classifier"])

NB = {"rct": "100_499", "quasi_experimental": "30_99"}
def profile(cid):
    rs = [s for s in SPEC if cid in [c for c, _ in s[6]]]
    dd = Counter(s[7] for s in rs); nb = Counter(NB.get(s[7], "not_stated") for s in rs)
    dr = Counter(d for s, (row, _) in zip(SPEC, built) if s in rs for d in row[11] or ["not_stated"])
    return {"category": cid, "n_records": len(rs), "by_design": kc(dd), "by_paradigm": [], "by_n_band": kc(nb), "by_direction": kc(dr),
            "causal_wording_non_experimental": sum(1 for s in rs if s[7] in ("survey", "unclassified") and "i_may" in s[11]),
            "limitation_stated": sum(1 for s in rs if "lim" in s[11]), "limitation_not_detected": sum(1 for s in rs if "lim" not in s[11])}
evidence_profile = envelope("evidence_profile", {
    "caption": "Descriptive counts from abstracts. Not a quality or certainty rating.",
    "profiles": [profile(c) for c in sorted(cat_ct)]}, ["rule-based classifier", "spaCy", "NLTK"])

def conflict_items(cid):
    out = []
    for s, (row, rec) in zip(SPEC, built):
        if cid not in [c for c, _ in s[6]]: continue
        for r in rec["sentences"]:
            if r[3] == "finding" and r[4] in ("positive", "negative", "null"):
                out.append({"record_id": s[0], "sent": r[0], "start": r[1], "end": r[2], "text": rec["abstract_display"]["text"][r[1]:r[2]],
                            "direction": r[4], "design": s[7], "design_confidence": s[8], "sample_n": 120 if s[7] == "rct" else None,
                            "hedged": bool(r[6]), "negated": bool(r[8])})
    return out
groups = []
for cid in sorted(cat_ct):
    items = conflict_items(cid)
    if len({i["direction"] for i in items}) > 1:
        groups.append({"category": cid, "population": None, "n_records": len({i["record_id"] for i in items}), "items": items})
conflicts = envelope("conflicts", {"caption": "Findings reported in both directions (authors' words). Not netted or averaged.", "groups": groups}, ["rule-based classifier", "spaCy"])

cells = []
cat_rows = sorted(cat_ct)[:6]
GROUPS = ("experimental", "observational", "review")


def gap_cell(c, p, g, rs, flag_zero):
    # Real build shape (pipeline gap_matrix): two grids, so one axis of every cell is "all". Non-flag signal is null.
    n = len(rs)
    return {"category": c, "population": p, "design_group": g, "n": n, "expected": 1.5,
            "low_conf_share": 0.5 if n == 1 else (0.0 if n else None),
            "signal": "zero_count_vs_expected" if n == 0 and flag_zero else ("unreliable_cell" if n == 1 else None),
            "possible_artefacts": ["English-only inclusion", "abstract-only matching"], "future_work_refs": [],
            "record_ids": [s[0] for s in rs], "verification": {"status": "not_checked", "by": None, "date": None, "note": None}}


for c in cat_rows:
    in_cat = [s for s in SPEC if c in [x for x, _ in s[6]]]
    for p, _ in POPS:
        cells.append(gap_cell(c, p, "all", [s for s in in_cat if p in s[9]], p == "k12"))
    for g in GROUPS:
        cells.append(gap_cell(c, "all", g, [s for s in in_cat if DESIGN_GROUP[s[7]] == g], g == "review"))
cells.sort(key=lambda x: (x["category"], x["population"], x["design_group"]))
gap_matrix = envelope("gap_matrix", {
    "label": "Potential gap in this corpus, requiring human verification",
    "flag_rule": "Flag when n is well below expected and the row is not dominated by low-confidence labels.",
    "rows": cat_rows, "populations": [p for p, _ in POPS], "design_groups": list(GROUPS),
    "row_unclassified": [{"key": f"population:{p}", "n": 0} for p, _ in POPS] + [{"key": f"design:{x}", "n": 0} for x in GROUPS], "cells": cells}, ["rule-based classifier"])

fw_items = []
for s, (row, rec) in zip(SPEC, built):
    for r in rec["sentences"]:
        if r[3] == "future_work":
            fw_items.append({"ref": f"{s[0]}#s{r[0]}", "record_id": s[0], "sent": r[0], "start": r[1], "end": r[2],
                             "text": rec["abstract_display"]["text"][r[1]:r[2]], "categories": [c for c, _ in s[6]], "populations": s[9]})
for cell in cells:
    cell["future_work_refs"] = [i["ref"] for i in fw_items if cell["category"] in i["categories"] and (cell["population"] == "all" or cell["population"] in i["populations"])][:20]
future_work = envelope("future_work", {"caption": "Future-work sentences quoted from abstracts (authors' words). Potential directions, not verified gaps.", "items": fw_items}, ["rule-based classifier", "spaCy"])

# ---------------------------------------------------------------------------------------------
# Graph, institutions, authors
# ---------------------------------------------------------------------------------------------
rec_of = {e: [s[0] for s in SPEC if e in s[10]] for e, _, _ in ENT}
nodes = [{"id": e, "label": l, "display": ENT_DISPLAY[e], "n_records": len(rec_of[e])} for e, l, _ in ENT if len(rec_of[e]) >= 5]
edges = []
for i, a in enumerate(nodes):
    for b in nodes[i + 1:]:
        both = sorted(set(rec_of[a["id"]]) & set(rec_of[b["id"]]))
        if len(both) >= 5:
            edges.append({"source": a["id"], "target": b["id"], "type": "co_occurs_in_abstract", "weight": len(both), "npmi": 0.4, "n_records": len(both), "records": both})
ego = [{"center": n["id"], "rank_basis": "n_records", "node_ids": sorted({n["id"]} | {e["target"] if e["source"] == n["id"] else e["source"] for e in edges if n["id"] in (e["source"], e["target"])}),
        "edges": [[e["source"], e["target"]] for e in edges if n["id"] in (e["source"], e["target"])]} for n in nodes]
graph = envelope("graph", {"unit": "abstract", "n_docs": len(SPEC), "min_support": 5, "causal": False, "caption": "co-occurrence in abstracts, not causation",
                           "nodes": nodes, "edges": edges, "ego_networks": [e for e in ego if e["edges"]]}, ["spaCy"])

institutions = envelope("institutions", {
    "ordering": "alphabetical", "caption": "Institutions and countries as reported in affiliations. Indexing coverage is uneven.",
    "coverage_note": "ERIC records carry no ROR affiliations. Fixture institutions are placeholders.",
    "institutions": [{"ror": "https://ror.org/000000001", "name": "Alpha Fixture University", "country_code": "XX", "n_records": 2, "record_ids": ["W9000001", "W9000002"]},
                     {"ror": "https://ror.org/000000002", "name": "Zeta Placeholder Institute", "country_code": "YY", "n_records": 3, "record_ids": ["W9000003", "W9000004", "W9000005"]}],
    "countries": [{"country_code": "XX", "name": "Exampleland", "n_records": 2}, {"country_code": "YY", "name": "Placeholdia", "n_records": 3}]}, ["source metadata"])
author_index = envelope("author_index", {
    "caption": "Search returns the records whose citation lists the name. No author statistics are shown.",
    "normalisation": SCHEMAS["author_index"]["examples"][0]["data"]["normalisation"],
    "entries": [{"key": "a fixture", "display": "A. Fixture", "record_ids": ids[:8]}, {"key": "b placeholder", "display": "B. Placeholder", "record_ids": ids[:8]},
                {"key": "c example", "display": "C. Example", "record_ids": ids[:8]}]}, ["source metadata"])

# ---------------------------------------------------------------------------------------------
# Pipeline-level files built from schema examples
# ---------------------------------------------------------------------------------------------
def ex(name):
    return copy.deepcopy(SCHEMAS[name]["examples"][0])

flow = ex("flow"); flow["provenance"] = {**PROV, "generated_by": ["source metadata", "rule-based classifier"]}
flow["data"]["included"].update(records_in_map=len(SPEC), classified_to_at_least_one_category=len(SPEC))
flow["data"]["screening"]["records_screened"] = len(SPEC) + 3
flow["data"]["screening"]["excluded"] = {"off_topic": 3}
flow["data"]["identification"].update(records_identified=len(SPEC) + 4)
flow["data"]["identification"]["sources"][0]["records_retrieved"] = len(SPEC) + 4
flow["data"]["identification"]["removed_before_screening"] = {"retracted": 1}
flow["data"]["labels"] = {"retracted": "Retracted (removed before screening)", "off_topic": "Excluded: not about AI in education"}

build_info = ex("build_info"); build_info["data"]["counts"].update(n_records=len(SPEC), n_shards=len(shards), records_per_shard=PER_SHARD)
retracted = ex("retracted"); retracted["data"].update(n_retracted=1, records=[{"record_id": "W9999999", "title": "Retracted placeholder fixture", "year": 2023, "venue": None, "doi": None, "url": "https://openalex.org/W9999999", "cited_by_count": 0}])
spacy_stats = ex("spacy_stats")
spacy_stats["data"]["displacy_samples"] = [{
    "record_id": "W9000001", "sent": 0, "style": "ent", "caption": "Entity highlighting sample (fixture).",
    "text": "Fixture background sentence about ChatGPT in higher education.",
    "markup": '<div class="entities">Fixture background sentence about <mark class="entity ent-ai-system">ChatGPT <span class="entity-label">AI_SYSTEM</span></mark> in <mark class="entity ent-population">higher education <span class="entity-label">POPULATION</span></mark>.</div>'}]
spacy_stats["data"]["concepts"] = [{"concept": "placeholder sample", "n_records": 7}]
spacy_stats["data"]["entity_counts_by_label"] = [{"label": "AI_SYSTEM", "n_mentions": 9, "n_records": 9}, {"label": "POPULATION", "n_mentions": 12, "n_records": 12}]
spacy_stats["data"]["top_entities"] = [{"id": e, "label": ENT_LABEL[e], "display": ENT_DISPLAY[e], "n_mentions": len(rec_of[e]), "n_records": len(rec_of[e])} for e in ("chatgpt", "higher_education", "k12")]
nltk_stats = ex("nltk_stats")
nltk_stats["data"]["top_terms"] = [{"term": "placeholder", "count": 12, "n_docs": 6, "per_1k": 20.0}, {"term": "fixture", "count": 10, "n_docs": 6, "per_1k": 16.7}]
nltk_stats["data"]["bigrams"]["items"] = []
nltk_stats["data"]["n_docs"] = len(SPEC)
tfidf = ex("tfidf"); tfidf["data"]["by_category"] = [{"key": c, "n_docs": cat_ct[c], "terms": [{"term": "fixture term", "score": 0.1}]} for c in sorted(cat_ct)[:4]]
topics = ex("topics"); topics["data"]["n_docs"] = len(SPEC)
ep = ex("entity_patterns"); lex = ex("lexicons")
ep["data"]["phrases"] = [{"label": ENT_LABEL[e], "id": e, "text": ENT_DISPLAY[e].lower()} for e in ("chatgpt", "higher_education", "k12", "learning_outcomes")]

evaluation = ex("evaluation")
comp = evaluation["data"]["components"][0]
evaluated = copy.deepcopy(comp)
evaluated.update(component="finding_direction", status="evaluated", system="rule-based direction classifier", unit="sentence", n_docs=10, n_items=40,
                 overall={"p": 0.5, "r": 0.5, "f1": 0.5, "tp": 20, "fp": 20, "fn": 20, "support": 40}, macro_f1=0.5,
                 per_label=[{"label": "positive", "p": 0.5, "r": 0.5, "f1": 0.5, "tp": 20, "fp": 20, "fn": 20, "support": 40}],
                 ci95={"metric": "macro_f1", "lo": 0.3, "hi": 0.7, "method": "bootstrap", "n_boot": 1000, "seed": 0})
evaluated["error_examples"] = []
evaluation["data"]["components"] = [comp, evaluated]
evaluation["data"]["benchmark"].update(n_docs=10, n_benchmark_runs=1)
resources_src = json.loads((REPO / "data/metadata/resources.json").read_text("utf-8"))
licences_src = json.loads((REPO / "data/metadata/licences.json").read_text("utf-8"))
attribution_items = [{"title": f"Attribution text: {k}", "url": "https://github.com/powermath801722/NLPFinalExam", "description": v,
                      "kind": "attribution", "doi": None, "licence": None, "verified": licences_src["verification_date"]}
                     for k, v in sorted(licences_src["attribution"].items())]
resources = envelope("resources", {"groups": [
    {"id": g["id"], "title": g.get("title") or g["id"].replace("_", " ").title(), "items": g["items"]} for g in resources_src["groups"]]
    + [{"id": "licences_and_attribution", "title": "Licences and attribution strings", "items": attribution_items}]}, ["curated specification"])

FILES = {"build_info": build_info, "taxonomy": taxonomy, "records_index": records_index, "aggregates": aggregates, "trends": trends,
         "nltk_stats": nltk_stats, "spacy_stats": spacy_stats, "entity_patterns": ep, "lexicons": lex, "tfidf": tfidf, "topics": topics,
         "graph": graph, "evidence_profile": evidence_profile, "conflicts": conflicts, "gap_matrix": gap_matrix, "future_work": future_work,
         "flow": flow, "institutions": institutions, "author_index": author_index, "evaluation": evaluation, "resources": resources,
         "retracted": retracted}


def validate(name: str, obj: dict) -> list[str]:
    v = Draft202012Validator(SCHEMAS[name], registry=REGISTRY)
    return [f"{'/'.join(map(str, e.absolute_path))}: {e.message[:200]}" for e in v.iter_errors(obj)][:10]


def main() -> int:
    (OUT / "records").mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, obj in FILES.items():
        errs = validate(name, obj)
        if errs:
            bad += 1; print(f"INVALID {name}:", *errs, sep="\n  ")
        (OUT / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    for n, obj in shards.items():
        errs = validate("records_shard", obj)
        if errs:
            bad += 1; print(f"INVALID shard {n}:", *errs, sep="\n  ")
        (OUT / "records" / f"shard-{n:03d}.json").write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print(f"wrote {len(FILES)} files + {len(shards)} shards to {OUT}; invalid: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
