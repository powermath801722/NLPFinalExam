"""Unit tests for nlp/advanced/graph.py (toy data only; no benchmark records)."""
import json
import math
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from nlp.advanced.graph import CAPTION, MIN_SUPPORT, build_graph, npmi

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
KINDS = {
    "chatgpt": {"label": "AI_SYSTEM", "display": "ChatGPT", "generic": False, "kind": "ai_system"},
    "k12": {"label": "POPULATION", "display": "K-12", "generic": False, "kind": "x"},
    "rct": {"label": "RESEARCH_METHOD", "display": "RCT", "generic": False, "kind": "x"},
    "artificial_intelligence": {"label": "AI_SYSTEM", "display": "AI", "generic": True, "kind": "x"},
}


def ent(i, label, source="ruler"):
    return {"id": i, "label": label, "source": source, "text": i, "start": 0, "end": 1, "kind": None}


def rec(n, *ents, text_source="abstract"):
    return {"record_id": f"W{n}", "text_source": text_source, "ents": list(ents)}


def corpus(n_both=5, n_extra=3):
    outs = [rec(i, ent("chatgpt", "AI_SYSTEM"), ent("k12", "POPULATION"),
                ent("artificial_intelligence", "AI_SYSTEM"), ent("Smith", "PERSON", "ner"),
                ent(None, "ORG", "ner")) for i in range(n_both)]
    outs += [rec(100 + i, ent("rct", "RESEARCH_METHOD"), ent("chatgpt", "AI_SYSTEM")) for i in range(n_extra)]
    return outs, [{"record_id": o["record_id"]} for o in outs]


def validator():
    reg = Registry()
    for p in SCHEMAS.glob("*.json"):
        s = json.loads(p.read_text())
        reg = reg.with_resource(s.get("$id", p.name), Resource.from_contents(s, DRAFT202012))
        reg = reg.with_resource(p.name, Resource.from_contents(s, DRAFT202012))
    return Draft202012Validator(json.loads((SCHEMAS / "graph.schema.json").read_text()), registry=reg)


def test_min_support_threshold():
    outs, recs = corpus(n_both=5)
    g = build_graph(outs, recs, kinds=KINDS)
    assert [(e["source"], e["target"], e["n_records"]) for e in g["edges"]] == [("chatgpt", "k12", 5)]
    outs, recs = corpus(n_both=4)
    assert build_graph(outs, recs, kinds=KINDS)["edges"] == []
    with pytest.raises(ValueError):
        build_graph(outs, recs, kinds=KINDS, min_support=MIN_SUPPORT - 1)


def test_npmi_toy_example():
    # k=3, n_a=4, n_b=3, N=10: pmi = ln(.3/(.4*.3)), npmi = pmi / -ln(.3)
    assert npmi(3, 4, 3, 10) == pytest.approx(math.log(.3 / .12) / -math.log(.3))
    assert npmi(5, 5, 5, 5) == 1.0
    assert npmi(0, 1, 1, 10) is None
    outs, recs = corpus()
    e = build_graph(outs, recs, kinds=KINDS)["edges"][0]
    # chatgpt in all 8 docs, k12 in 5 of 8, both in 5: pmi = ln(.625/(1*.625)) = 0
    assert e["npmi"] == 0.0


def test_deterministic_and_order_independent():
    outs, recs = corpus()
    a = json.dumps(build_graph(outs, recs, kinds=KINDS), sort_keys=True)
    b = json.dumps(build_graph(list(reversed(outs)), recs, kinds=KINDS), sort_keys=True)
    assert a == b


def test_no_person_org_or_generic_nodes():
    outs, recs = corpus()
    g = build_graph(outs, recs, kinds=KINDS)
    assert {n["id"] for n in g["nodes"]} == {"chatgpt", "k12"}
    assert all(n["label"] in {"AI_SYSTEM", "POPULATION"} for n in g["nodes"])


def test_caption_causal_records_and_ego():
    outs, recs = corpus()
    g = build_graph(outs, recs, kinds=KINDS)
    assert g["caption"] == CAPTION and g["causal"] is False
    e = g["edges"][0]
    assert e["type"] == "co_occurs_in_abstract" and e["weight"] == e["n_records"] == len(e["records"])
    assert e["records"] == sorted(e["records"])
    assert {x["center"] for x in g["ego_networks"]} == {"chatgpt", "k12"}
    assert g["n_docs"] == 8


def test_abstractless_records_not_counted_and_unknown_id_rejected():
    outs, recs = corpus()
    outs.append(rec(999, text_source=None))
    recs.append({"record_id": "W999"})
    assert build_graph(outs, recs, kinds=KINDS)["n_docs"] == 8
    with pytest.raises(ValueError):
        build_graph(outs, recs[:-2], kinds=KINDS)


def test_output_validates_against_schema():
    outs, recs = corpus()
    data = build_graph(outs, recs, kinds=KINDS)
    doc = {"schema": "eduintel/graph", "schema_version": "1.0.0",
           "provenance": {"snapshot": "data/raw/snapshot-2026-12-04.json", "snapshot_date": "2026-12-04",
                          "corpus_sha256": "0" * 64, "pipeline_version": "0.1.0",
                          "sources": ["OpenAlex (CC0 metadata)"], "generated_by": ["spaCy"]},
           "data": data}
    errors = list(validator().iter_errors(doc))
    assert not errors, errors[:3]
