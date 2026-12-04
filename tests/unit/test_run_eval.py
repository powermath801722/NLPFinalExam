"""Unit tests for nlp/evaluation/run_eval.py on SYNTHETIC gold (not real abstracts, not benchmark items)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp.evaluation import run_eval as R  # noqa: E402

T1 = "ChatGPT helped 214 undergraduates. Results may suggest gains. No effect on anxiety was found."
T2 = "A survey of teachers used Khan Academy. Future work is needed."
PROV = "AI-assisted reference labels, not human gold; synthetic test fixture"


def _sent(text: str, frag: str) -> tuple[int, int]:
    s = text.index(frag)
    return s, s + len(frag)


def _gold_rows() -> list[dict]:
    s1, s2, s3 = _sent(T1, "ChatGPT helped 214 undergraduates."), _sent(T1, "Results may suggest gains."), \
        _sent(T1, "No effect on anxiety was found.")
    u1, u2 = _sent(T2, "A survey of teachers used Khan Academy."), _sent(T2, "Future work is needed.")
    return [
        {"record_id": "W1", "text": T1, "text_sha256": "sha256:" + hashlib.sha256(T1.encode()).hexdigest(),
         "title": "Synthetic one",
         "entities": [[0, 7, "AI_SYSTEM", "chatgpt"], [19, 33, "POPULATION", "undergraduate_students"]],
         "taxonomy": ["writing", "assessment"], "study_design": "quasi_experimental",
         "sentences": [{"start": s1[0], "end": s1[1], "role": "method", "hedged": False, "negated": False},
                       {"start": s2[0], "end": s2[1], "role": "finding", "hedged": True, "negated": False},
                       {"start": s3[0], "end": s3[1], "role": "finding", "hedged": False, "negated": True}]},
        {"record_id": "W2", "text": T2, "text_sha256": hashlib.sha256(T2.encode()).hexdigest(),
         "title": "Synthetic two",
         "entities": [[12, 20, "POPULATION"], [26, 38, "EDU_TECH"]],
         "taxonomy": ["none"], "study_design": "survey",
         "sentences": [{"start": u1[0], "end": u1[1], "role": "method", "hedged": False, "negated": False},
                       {"start": u2[0], "end": u2[1], "role": "future_work", "hedged": False, "negated": False}]},
        {"record_id": "W3", "text": "Unclear.", "entities": [], "taxonomy": ["ethics"],
         "study_design": "unsure", "sentences": None},
    ]


def _preds() -> dict:
    g = {r["record_id"]: r for r in _gold_rows()}
    s = g["W1"]["sentences"]
    u = g["W2"]["sentences"]
    return {
        "W1": {"entities": [[0, 7, "AI_SYSTEM", "gpt_4"], [15, 33, "POPULATION"], [15, 18, "CARDINAL"]],
               "taxonomy": ["writing"], "study_design": "survey",
               "sentences": [{**{k: s[0][k] for k in ("start", "end")}, "role": "method", "hedged": False, "negated": False},
                             {**{k: s[1][k] for k in ("start", "end")}, "role": "interpretation", "hedged": True, "negated": False},
                             {**{k: s[2][k] for k in ("start", "end")}, "role": "finding", "hedged": False, "negated": True}]},
        "W2": {"entities": [{"start": 26, "end": 38, "label": "EDU_TECH"}, {"start": 26, "end": 38, "label": "ORG"}],
               "taxonomy": ["unclassified"], "study_design": "survey",
               "sentences": [{"start": u[0]["start"], "end": u[0]["end"], "role": "method", "hedged": True},
                             {"start": u[1]["start"], "end": u[1]["end"], "role": "future_work"}]},
    }


def _gold_dir(tmp_path: Path, rows=None, provenance=True, split="benchmark") -> Path:
    d = tmp_path / split
    d.mkdir()
    with open(d / "gold.jsonl", "w", encoding="utf-8") as f:
        for r in rows if rows is not None else _gold_rows():
            f.write(json.dumps(r) + "\n")
    if provenance:
        comps = {c: {"label_provenance": PROV, "agreement": None} for c in R.COMPONENTS}
        comps["taxonomy"]["labels"] = ["assessment", "ethics", "writing"]
        (d / "PROVENANCE.json").write_text(json.dumps({"split": split, "guidelines_version": "test",
                                                       "components": comps}), encoding="utf-8")
    return d


def test_entities_exact_overlap_and_confusion(tmp_path):
    out = R.evaluate_full(_gold_dir(tmp_path), _preds(), n_boot=200)
    e = out["components"]["entities"]
    assert e["status"] == "evaluated" and e["n_docs"] == 3 and e["n_gold_spans"] == 4
    # exact: AI_SYSTEM tp, POPULATION(W1) boundary fp+fn, POPULATION(W2) fn, EDU_TECH tp; ORG W2 fp
    assert (e["exact"]["micro"]["tp"], e["exact"]["micro"]["fp"], e["exact"]["micro"]["fn"]) == (2, 2, 2)
    assert (e["overlap"]["micro"]["tp"], e["overlap"]["micro"]["fp"], e["overlap"]["micro"]["fn"]) == (3, 1, 1)
    assert e["unscored_pred_labels"] == {"CARDINAL": 1}
    assert e["canonical_id_agreement"] == {"n_exact_spans_with_gold_id": 1, "n_same_id": 0, "share": 0.0}
    # any predicted span on gold offsets with another label is a label confusion
    assert e["label_confusion"] == [{"gold": "EDU_TECH", "pred": "ORG", "n": 1}]
    assert e["labels_provenance"] == PROV
    assert {x["type"] for x in e["errors"]} == {"FP", "FN"} and len(e["errors"]) == 4
    fn = [x for x in e["errors"] if x["type"] == "FN" and x["record_id"] == "W1"][0]
    assert fn["text"] == "undergraduates"
    assert e["ci95"]["f_exact"]["lo"] <= e["ci95"]["f_exact"]["point"] == e["exact"]["micro"]["f"] <= e["ci95"]["f_exact"]["hi"]


def test_taxonomy_none_is_empty_set(tmp_path):
    t = R.evaluate_full(_gold_dir(tmp_path), _preds(), n_boot=200)["components"]["taxonomy"]
    m = t["metrics"]
    assert t["labels"] == ["assessment", "ethics", "writing"]
    assert m["per_class"]["writing"]["tp"] == 1 and m["per_class"]["assessment"]["fn"] == 1
    assert m["per_class"]["ethics"]["fn"] == 1  # W3 has no prediction at all
    assert m["n_empty_gold"] == 1 and m["n_empty_pred"] == 2


def test_study_design_excludes_unsure_and_counts_it(tmp_path):
    d = R.evaluate_full(_gold_dir(tmp_path), _preds(), n_boot=200)["components"]["study_design"]
    assert d["n_excluded_unsure"] == 1 and d["n_items"] == 2
    assert d["metrics"]["accuracy"] == 0.5
    assert d["confusion"]["by_label"]["quasi_experimental"]["survey"] == 1
    assert d["errors"][0]["record_id"] == "W1" and d["errors"][0]["title"] == "Synthetic one"


def test_sentence_roles_and_hedge_negation(tmp_path):
    c = R.evaluate_full(_gold_dir(tmp_path), _preds(), n_boot=200)["components"]
    roles = c["sentence_roles"]
    assert roles["n_items"] == 5 and roles["n_docs"] == 2 and roles["metrics"]["accuracy"] == 0.8
    assert roles["errors"][0]["text"] == "Results may suggest gains."
    hn = c["hedge_negation"]["flags"]
    assert hn["hedged"]["metrics"]["tp"] == 1 and hn["hedged"]["metrics"]["fp"] == 1
    assert hn["negated"]["metrics"]["f"] == 1.0 and hn["negated"]["low_support"] is True


def test_missing_components_report_not_evaluated(tmp_path):
    rows = [{"record_id": "W9", "text": "x y", "study_design": "survey"}]
    out = R.evaluate_full(_gold_dir(tmp_path, rows), {}, n_boot=50)
    assert out["components"]["entities"] == {"component": "entities", "status": "not_evaluated",
                                             "message": "Accuracy not yet evaluated", "n_docs": 0}
    assert out["components"]["study_design"]["status"] == "evaluated"
    assert out["n_missing_predictions"] == 1


def test_no_gold_at_all_is_not_evaluated_everywhere(tmp_path):
    d = tmp_path / "benchmark"
    d.mkdir()
    out = R.evaluate_full(d, {})
    assert all(v["status"] == "not_evaluated" for v in out["components"].values())
    assert out["benchmark_runs"] == 0 and out["gold_sha256"] is None


def test_undisclosed_provenance_raises(tmp_path):
    with pytest.raises(ValueError, match="label_provenance"):
        R.evaluate_full(_gold_dir(tmp_path, provenance=False), _preds(), n_boot=50)


def test_text_hash_mismatch_and_bad_offsets_raise(tmp_path):
    rows = _gold_rows()
    rows[0]["text_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="text_sha256"):
        R.evaluate_full(_gold_dir(tmp_path, rows), {}, n_boot=50)
    rows = _gold_rows()
    rows[1]["entities"] = [[0, 999, "POPULATION"]]
    (tmp_path / "b2").mkdir()
    with pytest.raises(ValueError, match="outside"):
        R.evaluate_full(_gold_dir(tmp_path / "b2", rows), {}, n_boot=50)


def test_benchmark_run_counter_increments_only_when_recorded(tmp_path):
    g = _gold_dir(tmp_path)
    assert R.evaluate_full(g, _preds(), n_boot=50)["benchmark_runs"] == 0
    assert not (g / "RUNS.json").exists()
    assert R.evaluate_full(g, _preds(), n_boot=50, record_run=True, run_label="v1.0.0")["benchmark_runs"] == 1
    assert R.evaluate_full(g, _preds(), n_boot=50)["benchmark_runs"] == 1
    out = R.evaluate_full(g, _preds(), n_boot=50, record_run=True, run_label="v1.1.0")
    runs = json.loads((g / "RUNS.json").read_text(encoding="utf-8"))
    assert out["benchmark_runs"] == 2 and [h["label"] for h in runs["history"]] == ["v1.0.0", "v1.1.0"]
    assert runs["history"][0]["gold_sha256"] == out["gold_sha256"]


def test_record_run_refused_on_dev_split(tmp_path):
    g = _gold_dir(tmp_path, split="dev")
    with pytest.raises(ValueError, match="benchmark"):
        R.evaluate_full(g, _preds(), n_boot=50, record_run=True)


def test_gold_outside_frozen_set_raises(tmp_path):
    g = _gold_dir(tmp_path)
    (g / "FROZEN.json").write_text(json.dumps({"ids": ["W1", "W2"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="FROZEN"):
        R.evaluate_full(g, _preds(), n_boot=50)


def test_output_is_deterministic_json(tmp_path):
    g = _gold_dir(tmp_path)
    ds = lambda: R.dataset_completeness([{"record_id": "W1", "abstract": "a", "doi": "10.1/x", "source": "openalex"},
                                         {"record_id": "W2", "abstract": "", "source": "eric"}])
    a = json.dumps(R.evaluate_full(g, _preds(), n_boot=200, dataset_metrics=ds), sort_keys=True)
    b = json.dumps(R.evaluate_full(g, _preds(), n_boot=200, dataset_metrics=ds), sort_keys=True)
    assert a == b
    data = json.loads(a)
    assert data["dataset"]["abstract_coverage"] == 0.5 and data["dataset"]["doi_coverage"] == 0.5
    assert data["dataset"]["by_source"] == {"eric": 1, "openalex": 1}
    assert data["labels_provenance"] == [PROV]


# ------------------------------------------------ schema payload (site/data/evaluation.json)

SCHEMA_DIR = ROOT / "schemas"
ENVELOPE = {"schema": "eduintel/evaluation", "schema_version": "1.0.0",
            "provenance": {"snapshot": "data/raw/snapshot-2026-12-04.json", "snapshot_date": "2026-12-04",
                           "corpus_sha256": "0" * 64, "pipeline_version": "test",
                           "sources": ["OpenAlex (CC0 metadata)", "ERIC"], "generated_by": ["benchmark scoring"]}}


def _schema_errors(data: dict) -> list[str]:
    jsonschema = pytest.importorskip("jsonschema", reason="jsonschema not installed")
    referencing = pytest.importorskip("referencing", reason="referencing not installed")
    from referencing.jsonschema import DRAFT202012
    if not (SCHEMA_DIR / "evaluation.schema.json").exists():
        pytest.skip("schemas/evaluation.schema.json not present")
    schemas = [json.loads(p.read_text(encoding="utf-8")) for p in SCHEMA_DIR.glob("*.schema.json")]
    reg = referencing.Registry().with_resources(
        [(s["$id"], referencing.Resource.from_contents(s, default_specification=DRAFT202012)) for s in schemas])
    main = next(s for s in schemas if s["$id"].endswith("/evaluation.schema.json"))
    v = jsonschema.Draft202012Validator(main, registry=reg)
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in v.iter_errors({**ENVELOPE, "data": data})]


def _with_frozen_and_dev(tmp_path: Path) -> Path:
    g = _gold_dir(tmp_path)
    (g / "FROZEN.json").write_text(json.dumps({"ids": ["W1", "W2", "W3"], "n": 3, "ids_sha256": "a" * 64}),
                                   encoding="utf-8")
    (tmp_path / "dev").mkdir()
    (tmp_path / "dev" / "SAMPLE.json").write_text(json.dumps({"ids": ["W7"]}), encoding="utf-8")
    return g


def test_schema_payload_validates_with_gold(tmp_path):
    data = R.evaluate(_with_frozen_and_dev(tmp_path), _preds(), n_boot=100)
    assert _schema_errors(data) == []
    comps = {c["component"]: c for c in data["components"]}
    assert [c["component"] for c in data["components"]] == sorted(comps)
    assert set(comps) == {"boosters", "causal_language", "entities", "hedges", "negation",
                          "sentence_roles", "study_design", "taxonomy"}
    e = comps["entities"]
    assert e["status"] == "evaluated" and e["match"] == "exact" and e["overall"]["f1"] == 0.5
    assert e["label_provenance"]["kind"] == "ai_assisted"
    assert comps["boosters"]["status"] == "not_yet_evaluated" and comps["boosters"]["overall"] is None
    assert comps["negation"]["confusion"] == {"labels": ["false", "true"], "matrix": [[4, 0], [0, 1]]}
    assert data["benchmark"] == {"split": "benchmark", "n_docs": 3, "frozen_sha256": "a" * 64,
                                 "n_benchmark_runs": 0, "dev_benchmark_disjoint": True}


def test_schema_payload_undefined_ratios_are_null(tmp_path):
    data = R.evaluate(_with_frozen_and_dev(tmp_path), _preds(), n_boot=100)
    ent = {c["component"]: c for c in data["components"]}["entities"]
    org = [x for x in ent["per_label"] if x["label"] == "ORG"][0]
    assert org["support"] == 0 and org["r"] is None and org["f1"] is None and org["p"] == 0.0


def test_schema_payload_without_gold_validates_and_says_not_yet_evaluated(tmp_path):
    d = tmp_path / "benchmark"
    d.mkdir()
    data = R.evaluate(d, {})
    assert _schema_errors(data) == []
    assert all(c["status"] == "not_yet_evaluated" for c in data["components"])
    assert all("AI-assisted reference labels, not human gold" in c["label_provenance"]["text"]
               for c in data["components"])


def test_schema_payload_flags_dev_benchmark_overlap(tmp_path):
    g = _with_frozen_and_dev(tmp_path)
    (tmp_path / "dev" / "SAMPLE.json").write_text(json.dumps({"ids": ["W2"]}), encoding="utf-8")
    assert R.evaluate(g, _preds(), n_boot=50)["benchmark"]["dev_benchmark_disjoint"] is False


def test_schema_payload_refuses_dev_split(tmp_path):
    with pytest.raises(ValueError, match="benchmark"):
        R.evaluate(_gold_dir(tmp_path, split="dev"), _preds(), n_boot=50)


def test_schema_payload_on_repo_benchmark_dir_validates():
    bench = ROOT / "data" / "annotations" / "benchmark"
    if not (bench / "FROZEN.json").exists():
        pytest.skip("benchmark not frozen yet")
    if (bench / "gold.jsonl").exists():
        pytest.skip("benchmark gold exists; scoring it here would read benchmark labels outside a release run")
    data = R.evaluate(bench, {})
    assert _schema_errors(data) == []
    assert data["benchmark"]["n_docs"] == 80 and data["benchmark"]["dev_benchmark_disjoint"] is True
    assert not (bench / "RUNS.json").exists()  # a non-recorded call never creates the counter


def test_canonical_predictions_merges_eric_aliases_and_rejects_conflicts():
    from nlp.evaluation.run_eval import canonical_predictions
    row = {"study_design": "survey"}
    assert canonical_predictions({"ERIC:EJ1": row, "EJ1": row, "W2": {}}) == {"EJ1": row, "W2": {}}
    assert canonical_predictions({"ERIC:EJ1": row}) == {"EJ1": row}
    with pytest.raises(ValueError, match="conflicting"):
        canonical_predictions({"ERIC:EJ1": row, "EJ1": {"study_design": "qualitative"}})
