"""The committed, frozen benchmark result (data/annotations/benchmark/evaluation_result.json).

Atlas decision (2026-12-04): the build publishes this frozen result and never scores the benchmark
itself. The file is the ``data`` payload of site/data/evaluation.json (schema 1.1.0) from counted
run 1 in RUNS.json. It must validate and must hold no abstract text and no gold spans or offsets.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data" / "annotations" / "benchmark"
RESULT = BENCH / "evaluation_result.json"
DISCLOSURE = "AI-assisted reference labels, not human gold"

pytestmark = pytest.mark.skipif(not RESULT.exists(), reason="evaluation_result.json not written yet")


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def result() -> dict:
    return _load(RESULT)


def _validator() -> jsonschema.Draft202012Validator:
    reg = Registry()
    for f in (ROOT / "schemas").glob("*.json"):
        s = _load(f)
        reg = reg.with_resource(f.name, Resource.from_contents(s))
        if "$id" in s:
            reg = reg.with_resource(s["$id"], Resource.from_contents(s))
    return jsonschema.Draft202012Validator(_load(ROOT / "schemas" / "evaluation.schema.json"), registry=reg)


def test_validates_as_evaluation_payload(result):
    frozen = _load(BENCH / "FROZEN.json")
    env = {"schema": "eduintel/evaluation",
           "schema_version": _load(ROOT / "schemas" / "evaluation.schema.json")["x-eduintel"]["schema_version"],
           "provenance": {"snapshot": frozen["snapshot"], "snapshot_date": "2026-12-04",
                          "corpus_sha256": frozen["snapshot_sha256"], "pipeline_version": "1.0.0",
                          "sources": ["OpenAlex (CC0 metadata)", "ERIC (IES)"],
                          "generated_by": ["benchmark scoring"]},
           "data": result}
    _validator().validate(env)


def test_matches_counted_run(result):
    runs = _load(BENCH / "RUNS.json")
    assert result["benchmark"]["n_benchmark_runs"] == runs["runs"] >= 1
    assert result["benchmark"]["frozen_sha256"] == _load(BENCH / "FROZEN.json")["ids_sha256"]
    assert runs["history"][-1]["gold_sha256"] == _load(BENCH / "GOLD.json")["gold_sha256"]


def test_disclosure_on_every_evaluated_component(result):
    evaluated = [c for c in result["components"] if c["status"] == "evaluated"]
    assert evaluated
    for c in evaluated:
        assert DISCLOSURE in c["label_provenance"]["text"]
        assert c["label_provenance"]["kind"] == "ai_assisted"
        assert c["benchmark_used_for_tuning"] is False


def _walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield path + "/" + k, k, v
            yield from _walk(v, path + "/" + k)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v, path + "[]")


def test_no_text_spans_or_offsets(result):
    for c in result["components"]:
        assert c["error_examples"] == [], c["component"]
    for path, key, _ in _walk(result):
        assert key not in ("start", "end", "excerpt"), path
        if key == "text":
            assert path.endswith("/label_provenance/text"), path


def test_no_abstract_text(result):
    """No string of 25+ characters in the result occurs in any benchmark abstract."""
    ab = sorted((ROOT / "data" / "raw").glob("abstracts-*.json"))
    if not ab:
        pytest.skip("local abstracts snapshot not present")
    ids = set(_load(BENCH / "FROZEN.json")["ids"])
    texts = [(v or {}).get("abstract") or "" for k, v in _load(ab[-1])["abstracts"].items()
             if k.removeprefix("ERIC:") in ids]
    assert len(texts) == len(ids)
    strings = [v for _, _, v in _walk(result) if isinstance(v, str) and len(v) >= 25]
    for s in strings:
        assert not any(s in t for t in texts), s[:60]


def test_spec_versions_match_metadata_and_runs(result):
    meta = ROOT / "data" / "metadata"
    for name in ("claim_cues", "design_rules", "taxonomy"):
        assert result["spec_versions"][name] == _load(meta / f"{name}.json")["version"]
    last = _load(BENCH / "RUNS.json")["history"][-1]
    for name, short in last.get("spec_versions", {}).items():
        assert result["spec_versions"][name].endswith("v" + short)
