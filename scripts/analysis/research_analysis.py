"""Compute every number used in reports/research-analysis.md from site/data (read-only)."""
# Usage: python scripts/analysis/research_analysis.py  (after python -m pipeline.build). Read-only; prints every number used in reports/research-analysis.md.
import json, os, sys, collections, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
D = os.path.join(ROOT, "site/data")
def L(f): return json.load(open(os.path.join(D, f + ".json")))["data"]
def pct(a, b): return f"{100*a/b:.1f}%"
C = collections.Counter

agg, flow, bi = L("aggregates"), L("flow"), L("build_info")
N = agg["n_records"]
print("== 1 CORPUS (flow.json, build_info.json, aggregates.json)")
print("records_in_map", flow["included"], "build n_records", bi["counts"]["n_records"])
print("identification", json.dumps(flow["identification"]))
print("screening excluded", flow["screening"]["excluded"], "screened", flow["screening"]["records_screened"], "borderline", flow["screening"]["borderline_flagged"])
print("by_source", agg["by_source"], "by_type", agg["by_type"])
print("versions", bi["versions"]); print("spec", bi["spec_versions"]); print("built_at", bi["built_at"], "counts", bi["counts"])
m = json.load(open(os.path.join(ROOT, "data/metadata/manifest.json")))
print("manifest seeds", m.get("seeds"), "window", m.get("window"), "snapshot_id", m.get("snapshot_id"))

print("\n== EVALUATION (evaluation.json)")
ev = L("evaluation")
print("benchmark", ev["benchmark"])
for c in ev["components"]:
    o = c["overall"] or {}
    print(c["component"], c["status"] if "status" in c else "", "match", c["match"], "n_docs", c["n_docs"], "n_items", c["n_items"],
          {k: o.get(k) for k in ("p", "r", "f1", "accuracy", "support")}, "macro", c["macro_f1"], "ci", c["ci95"] and (c["ci95"]["lo"], c["ci95"]["hi"], c["ci95"]["metric"]),
          "agreement", c["agreement"] and (c["agreement"]["metric"], c["agreement"]["value"], c["agreement"]["n"]))
    if c["component"] == "taxonomy":
        for pl in c["per_label"]:
            print("   tax", pl["label"], "p", pl.get("p"), "r", pl.get("r"), "f1", pl.get("f1"), "support", pl.get("support"))
    if c["component"] == "entities":
        for pl in c["per_label"]:
            print("   entity", pl["label"], "p", pl.get("p"), "r", pl.get("r"), "f1", pl.get("f1"), "support", pl.get("support"))
    if c["component"] == "sentence_roles":
        for pl in c["per_label"]:
            print("   role", pl["label"], "p", pl.get("p"), "r", pl.get("r"), "f1", pl.get("f1"), "support", pl.get("support"))
    if c["component"] == "study_design":
        for pl in c["per_label"]:
            print("   design", pl["label"], "p", pl.get("p"), "r", pl.get("r"), "f1", pl.get("f1"), "support", pl.get("support"))

print("\n== 2 CATEGORIES (aggregates.json, records_index.json, evidence_profile.json)")
ri = json.load(open(os.path.join(D, "records_index.json")))["data"]
cols = ri["columns"]; R = [dict(zip(cols, r)) for r in ri["records"]]
assert len(R) == N
for x in sorted(agg["by_category"], key=lambda x: -x["n"]):
    print(f"  {x['key']:26s} {x['n']:5d} {pct(x['n'], N)}")
print("unclassified", agg["n_unclassified_category"], pct(agg["n_unclassified_category"], N))
ncat = C(len(r["categories"]) for r in R); print("labels per record", sorted(ncat.items()))
labelled = [r for r in R if r["categories"]]
print("labelled", len(labelled), "multi(>=2)", sum(1 for r in labelled if len(r["categories"]) >= 2), "sum labels", sum(len(r["categories"]) for r in R))
conf_all = C(c for r in R for _, c in r["categories"]); print("label confidence all labels", conf_all)
prof = {p["category"]: p for p in L("evidence_profile")["profiles"]}
for k, p in prof.items():
    lc = {x["key"]: x["n"] for x in p["label_confidence"]}
    tot = sum(lc.values()) or 1
    print(f"  conf {k:26s} n={p['n_records']} high={lc.get('high',0)} med={lc.get('medium',0)} low={lc.get('low',0)} low_share={lc.get('low',0)/tot:.2f}")

print("\n== POPULATIONS")
popc = C(p for r in R for p in r["populations"])
nopop = sum(1 for r in R if not r["populations"])
print("by_population agg", agg["by_population"]); print("from index", popc, "no population", nopop, pct(nopop, N))
for k, v in sorted(popc.items(), key=lambda x: -x[1]): print(f"  {k} {v} {pct(v, N)}")
print("multi-pop", sum(1 for r in R if len(r["populations"]) >= 2))

print("\n== TRENDS (trends.json)")
tr = L("trends"); print("partial", tr["partial_years"], "min_n_year", tr["min_n_year"])
yt = {x["key"]: x["n"] for x in tr["year_totals"]}
print("year totals", yt, "sum", sum(yt.values()))
print("<=2022", sum(v for y, v in yt.items() if y <= 2022), ">=2023", sum(v for y, v in yt.items() if y >= 2023), pct(sum(v for y, v in yt.items() if y >= 2023), N))
for s in tr["series"]:
    pts = {p["year"]: p for p in s["points"]}
    def sh(y): p = pts.get(y); return None if not p else (p["share"], p["n"])
    if s["dimension"] in ("category", "design_group", "population"):
        print(f"  {s['dimension']}:{s['key']:26s} 2020={sh(2020)} 2022={sh(2022)} 2023={sh(2023)} 2024={sh(2024)} 2025={sh(2025)} 2026p={sh(2026)}")
print("series dimensions", C(s["dimension"] for s in tr["series"]))
# sampling fractions
mc = m.get("counts") or {}
print("manifest counts keys", list(mc.keys())[:20])

print("\n== 3 DESIGN (aggregates.json, taxonomy.json design_groups, records_index)")
tax = L("taxonomy")
g_of = {lab: g["id"] for g in tax["design_groups"] for lab in g["design_labels"]}
bd = {x["key"]: x["n"] for x in agg["by_design"]}
for k, v in sorted(bd.items(), key=lambda x: -x[1]): print(f"  {k:28s} {v:5d} {pct(v, N)}")
grp = C(); [grp.update({g_of.get(k, k): v}) for k, v in bd.items()]
for k, v in grp.items(): print(f"  group {k:18s} {v:5d} {pct(v, N)}")
print("design confidence", C(r["design_confidence"] for r in R))
print("flow design conf med/high", flow["included"]["design_confidence_medium_or_high"])
exp = bd["randomized_controlled_trial"] + bd["quasi_experimental"]
print("experimental", exp, pct(exp, N), "survey", bd["survey"], pct(bd["survey"], N),
      "conceptual+position", bd["conceptual_theoretical"] + bd["position_editorial"], pct(bd["conceptual_theoretical"] + bd["position_editorial"], N),
      "reviews", sum(bd[k] for k in ("literature_review", "systematic_review", "scoping_review", "meta_analysis")), pct(sum(bd[k] for k in ("literature_review", "systematic_review", "scoping_review", "meta_analysis")), N))
# experimental by confidence
print("RCT/QE confidence", C(r["design_confidence"] for r in R if r["design"] in ("randomized_controlled_trial", "quasi_experimental")))

print("\n== N BANDS + REPORTING CUES (record shards; n_band from nlp.classification.claims)")
from nlp.classification.claims import n_band
gid = {r["record_id"]: r for r in R}
nb = C(); units = C(); lim = 0; nrec = 0
for f in sorted(os.listdir(os.path.join(D, "records"))):
    for rec in json.load(open(os.path.join(D, "records", f)))["data"]["records"]:
        nrec += 1
        ss = rec.get("sample_size") or {}
        g = g_of.get(gid[rec["record_id"]]["design"], "unclassified")
        g = "qualitative_or_mixed" if g == "qualitative" else g
        nb[n_band(ss.get("n"), g)] += 1
        if ss.get("unit"): units[ss["unit"]] += 1
print("shard records", nrec, "n_band", dict(nb))
for k, v in nb.items(): print(f"  {k} {v} {pct(v, N)}")
print("units top", units.most_common(8))
# reporting cues summed per category profile (multi-label, per category only)
for k, p in prof.items():
    rc = p["reporting_cues"]
    print(f"  cues {k:26s} n={p['n_records']} causal_nonexp={rc['causal_language_nonexperimental']} causal_uncertain={rc['causal_language_design_uncertain']} self_report={rc['self_report_only_measures']} no_comp={rc['no_comparison_group_cue']} longit={rc['longitudinal_cue']} lim_stated={p['limitation_stated']} structured={rc['structured_abstract']}")
u = prof["unclassified"]
print("unclassified profile n_band", u["by_n_band"])

print("\n== 4 DIRECTIONS (aggregates.json by_direction, evidence_profile.json)")
print("record directions", agg["by_direction"], "sum", sum(x["n"] for x in agg["by_direction"]))
print("index directions", C(d for r in R for d in r["directions"]), "len dist", C(len(r["directions"]) for r in R))
for k, p in prof.items():
    d = {x["key"]: x["n"] for x in p["by_direction"]}
    print(f"  dir {k:26s} n={p['n_records']} pos={d.get('positive')} null={d.get('null')} neg={d.get('negative')} mixed={d.get('mixed')} unclear={d.get('unclear')} not_stated={d.get('not_stated')}")
# experimental group x direction overall from learning_achievement printed already; overall from all records:
dg = C((g_of.get(r["design"], "unclassified"), r["directions"][0] if r["directions"] else None) for r in R)
for g in ["experimental", "non_experimental", "qualitative", "review", "non_empirical", "technical", "unclassified"]:
    print("  dg", g, {d: dg[(g, d)] for d in ["positive", "null", "negative", "mixed", "unclear", "not_stated"]})

print("\n== 5 CONFLICTS (conflicts.json)")
cf = L("conflicts"); print("groups", len(cf["groups"]))
cats = C(g["category"] for g in cf["groups"]); print("by category", cats)
for g in sorted(cf["groups"], key=lambda g: (g["category"], str(g["population"]))):
    print(f"  {g['category']:26s} pop={g['population']} n_records={g['n_records']} sides={[(s['direction'], s['n_total'], s['n_shown']) for s in g['sides']]}")
items = [i for g in cf["groups"] for i in g["items"]]
print("items", len(items), "distinct records", len({i['record_id'] for i in items}), "designs", C(i["design"] for i in items).most_common(6))
print("items with doi or url", sum(1 for i in items if i.get('doi') or i.get('source_url')))

print("\n== GAP MATRIX (gap_matrix.json)")
gm = L("gap_matrix"); print("summary", gm["summary"], "cells", len(gm["cells"]))
print("grids", C(c["grid"] for c in gm["cells"]))
cand = [c for c in gm["cells"] if (c["n"] <= 2 and (c["expected"] or 0) >= 5) or (c["n"] == 0 and (c["expected"] or 0) >= 3)]
for c in cand: print("  count-rule cell", c["category"], c["population"], c["design_group"], c["n"], c["expected"], c["low_conf_share"], c["signal"], c["verification"]["status"])
elig = [c for c in cand if c["population"] not in ("unspecified",) and c["design_group"] not in ("unclassified",)]
print("count-rule excl. excluded columns", [(c["category"], c["population"], c["design_group"], c["n"], c["expected"], c["low_conf_share"]) for c in elig])
print("signals", C(c["signal"] for c in gm["cells"]), "verification", C(c["verification"]["status"] for c in gm["cells"]))
print("row_unclassified", gm["row_unclassified"])

print("\n== FUTURE WORK (future_work.json)")
fw = L("future_work")["items"]
print("sentences", len(fw), "records", len({i["record_id"] for i in fw}), "named_by_authors", C(i["named_by_authors"] for i in fw))
print("named cues", C(c for i in fw for c in i["named_cues"]).most_common())
print("categories", C(c for i in fw for c in i["categories"]).most_common())
print("no category", sum(1 for i in fw if not i["categories"]))
stop = set("""a an the and or of to in on for with by as at from that this these those is are be been being was were will would should could may might can
it its their they them we our us further future research studies study more also need needed needs into such than how what which whether across other
among within between about based using use used explore examine investigate including include work directions discussed implications findings suggests
suggest provide provides addition additionally well should not well""".split())
toks = C(); big = C(); docs = C()
for i in fw:
    w = [t for t in re.findall(r"[a-z][a-z\-]+", i["text"].lower())]
    seen = set()
    for t in w:
        if t not in stop and len(t) > 2:
            toks[t] += 1; seen.add(t)
    for t in seen: docs[t] += 1
    for a, b in zip(w, w[1:]):
        if a not in stop and b not in stop and len(a) > 2 and len(b) > 2: big[(a, b)] += 1
print("top terms (sentences containing)", sorted(docs.items(), key=lambda x: (-x[1], x[0]))[:30])  # ties broken alphabetically (deterministic)
print("top bigrams", sorted(big.items(), key=lambda x: (-x[1], x[0]))[:20])

print("\n== 6 ENTITIES (aggregates.json by_entity + taxonomy.json labels)")
lab = {e["id"]: e["label"] for e in tax["entities"]}
disp = {e["id"]: e["display"] for e in tax["entities"]}
byl = collections.defaultdict(list)
for x in agg["by_entity"]: byl[lab.get(x["key"], "?")].append((x["n"], x["key"]))
print("n entity keys in aggregate", len(agg["by_entity"]))
for l, v in byl.items(): print(" ", l, sorted(v, reverse=True)[:10])
print("label set", sorted(set(lab.values())))

print("\n== TOPICS (topics.json)")
tp = L("topics"); print({k: tp[k] for k in tp if k != "topics"})
for t in tp["topics"]: print("  topic", t["topic_id"], t["n_records_dominant"], [x["term"] for x in t["top_terms"][:10]])
print("sum dominant", sum(t["n_records_dominant"] for t in tp["topics"]))

print("\n== GRAPH (graph.json)")
gr = L("graph"); print({k: gr[k] for k in ("caption", "causal", "min_support", "n_docs", "unit")}, "nodes", len(gr["nodes"]), "edges", len(gr["edges"]))
print("node labels", C(n["label"] for n in gr["nodes"]))
nl = {n["id"]: n["label"] for n in gr["nodes"]}
print("edge types", C(e["type"] for e in gr["edges"]))
for e in sorted(gr["edges"], key=lambda e: (-e["n_records"], e["source"], e["target"]))[:12]: print("  top-n", e["source"], e["target"], e["n_records"], e["npmi"])
ai_out = [e for e in gr["edges"] if {nl[e["source"]], nl[e["target"]]} == {"AI_SYSTEM", "LEARNING_OUTCOME"}]
for e in sorted(ai_out, key=lambda e: (-e["n_records"], e["source"]))[:10]: print("  ai-outcome", e["source"], e["target"], e["n_records"], e["npmi"])
print("retracted.json", len(L("retracted")) if isinstance(L("retracted"), list) else list(L("retracted").keys()))

print("\n== EXTRA: per-category population-not-stated and experimental shares (aggregates.json, evidence_profile.json)")
uns = {x["row"]: x["n"] for x in agg["category_by_population"] if x["col"] == "unspecified"}
for k, p in prof.items():
    n = p["n_records"]; g = {x["key"]: x["n"] for x in p["by_design_group"]}
    print(f"  {k:26s} n={n} pop_unspecified={uns.get(k)} ({(uns.get(k) or 0)/n:.2f}) experimental={g['experimental']} ({g['experimental']/n:.3f})")

print("\n== EXTRA: anchor-synthesis spot check (records_index.json record ids)")
ids = {r["record_id"] for r in R}
for w, name in [("W2981863007", "Zawacki-Richter 2019"), ("W1985824294", "Kulik & Fletcher 2016"),
                ("W2117655204", "Ma et al. 2014"), ("W2051339053", "VanLehn 2011")]:
    print("  ", w, name, "in corpus" if w in ids else "not in corpus")

print("\n== EXTRA: build-time screening stages (flow.json)")
for s in flow["screening"]["stages"]:
    print("  ", s["id"], s["applies_to"], s["excluded"], "screened", s["records_screened"])
