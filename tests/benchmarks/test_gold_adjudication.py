"""Benchmark gold integrity: rebuilt from passes + adjudication log, hashed, aligned, disclosed.

Skips only when the git-ignored pass/gold files or the local abstracts snapshot are absent.
The committed artifacts (adjudication_log.json, agreement.json, GOLD.json, PROVENANCE.json)
must not contain abstract text.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from nlp.evaluation.adjudicate import build_gold, disagreements
from nlp.evaluation.run_eval import load_gold

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data" / "annotations" / "benchmark"
NEEDED = [BENCH / n for n in ("pass_a.jsonl", "pass_b.jsonl", "gold.jsonl", "adjudication_log.json", "GOLD.json")]
DISCLOSURE = "AI-assisted reference labels, not human gold"
COMMITTED = ("adjudication_log.json", "agreement.json", "GOLD.json", "PROVENANCE.json")

pytestmark = pytest.mark.skipif(not all(p.exists() for p in NEEDED),
                                reason="benchmark passes / gold not present in this checkout (git-ignored)")


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.fixture(scope="module")
def data():
    return {"a": _jsonl(BENCH / "pass_a.jsonl"), "b": _jsonl(BENCH / "pass_b.jsonl"),
            "gold": _jsonl(BENCH / "gold.jsonl"),
            "log": json.loads((BENCH / "adjudication_log.json").read_text(encoding="utf-8")),
            "manifest": json.loads((BENCH / "GOLD.json").read_text(encoding="utf-8"))}


def test_gold_hash_matches_manifest(data):
    sha = hashlib.sha256((BENCH / "gold.jsonl").read_bytes()).hexdigest()
    assert sha == data["manifest"]["gold_sha256"]
    assert data["manifest"]["n_records"] == len(data["gold"]) == 80


def test_gold_is_exactly_rebuilt_from_passes_and_log(data):
    rebuilt = build_gold(data["a"], data["b"], data["log"])  # raises if any disagreement is undecided
    assert rebuilt == data["gold"]
    assert len(data["log"]["decisions"]) == len(disagreements(data["a"], data["b"]))


def test_inputs_hashes_match_log(data):
    sha = lambda n: hashlib.sha256((BENCH / n).read_bytes()).hexdigest()  # noqa: E731
    assert data["log"]["pass_a_sha256"] == sha("pass_a.jsonl")
    assert data["log"]["pass_b_sha256"] == sha("pass_b.jsonl")
    assert data["log"]["guidelines_sha256"] == hashlib.sha256(
        (ROOT / "data" / "annotations" / "GUIDELINES.md").read_bytes()).hexdigest()


def test_gold_loads_in_scorer_and_aligns_to_spacy_tokens(data):
    spacy = pytest.importorskip("spacy")
    rows, prov = load_gold(BENCH)
    assert len(rows) == 80 and prov["split"] == "benchmark"
    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    for r in data["gold"]:
        doc = nlp(r["text"])
        for s, e, label, cid in r["entities"]:
            assert doc.char_span(s, e) is not None, (r["record_id"], s, e)
            assert cid, (r["record_id"], s, e)
        for s in r["sentences"]:
            assert (s["role"] == "finding") == ("direction" in s)
            assert isinstance(s["hedged"], bool) and isinstance(s["negated"], bool)


def test_disclosure_everywhere(data):
    assert all(DISCLOSURE in r["label_provenance"] for r in data["gold"])
    assert DISCLOSURE in data["log"]["label_provenance"] and DISCLOSURE in data["log"]["disclosure"]
    assert "pass A annotator" in data["log"]["disclosure"]
    prov = json.loads((BENCH / "PROVENANCE.json").read_text(encoding="utf-8"))
    for comp in prov["components"].values():
        assert DISCLOSURE in comp["label_provenance"] and comp["kind"] == "ai_assisted"


def test_committed_artifacts_hold_no_abstract_text(data):
    texts = [r["text"] for r in data["gold"]]

    def strings(o):
        if isinstance(o, str):
            yield o
        elif isinstance(o, dict):
            for k, v in o.items():
                yield k
                yield from strings(v)
        elif isinstance(o, list):
            for v in o:
                yield from strings(v)

    for name in COMMITTED:
        p = BENCH / name
        if not p.exists():
            continue
        obj = json.loads(p.read_text(encoding="utf-8"))
        for s in strings(obj):
            if len(s) >= 40:
                assert not any(s in t for t in texts), f"{name} contains abstract text: {s[:60]!r}"
