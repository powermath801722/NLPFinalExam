"""Format and offset checks for the pass A reference labels (data/annotations/benchmark/pass_a.jsonl).

Reads pass A only (pass B is written independently and is not opened here). Checks against
guidelines-v1.1: ids equal FROZEN.json, text hash, provenance wording, label sets, spaCy
sentence offsets, entity offsets (in range, sorted, non-overlapping, token-aligned).
Skips only when the git-ignored abstracts file or the pass A file is absent.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data" / "annotations" / "benchmark"
PASS_A = BENCH / "pass_a.jsonl"
ABSTRACTS = ROOT / "data" / "raw" / "abstracts-2026-12-04.json"

pytestmark = pytest.mark.skipif(not (PASS_A.exists() and ABSTRACTS.exists()),
                                reason="pass_a.jsonl or the local abstracts snapshot is not present")

PROVENANCE = "AI-assisted reference labels, not human gold (annotator: Validation, pass A, 2026-12-04)"
ENT_LABELS = {"AI_SYSTEM", "EDU_TECH", "RESEARCH_METHOD", "LEARNING_OUTCOME", "POPULATION",
              "POLICY_FRAMEWORK", "DATASET", "ORG"}
ROLES = {"background", "objective", "method", "finding", "interpretation", "recommendation",
         "limitation", "future_work", "unsure"}
DIRECTIONS = {"positive", "negative", "mixed", "null", "unclear"}


def _load_json(p: Path) -> dict:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return [json.loads(line) for line in PASS_A.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture(scope="module")
def abstracts() -> dict:
    return _load_json(ABSTRACTS)["abstracts"]


@pytest.fixture(scope="module")
def nlp():
    spacy = pytest.importorskip("spacy")
    return spacy.load("en_core_web_sm", exclude=["ner"])


def test_ids_match_frozen_benchmark(rows):
    frozen = _load_json(BENCH / "FROZEN.json")
    canon = sorted(r["record_id"].removeprefix("ERIC:") for r in rows)
    assert canon == frozen["ids"]


def test_text_hash_and_provenance(rows, abstracts):
    for r in rows:
        text = abstracts[r["record_id"]]["abstract"]
        assert r["text"] == text, r["record_id"]
        assert r["text_sha256"] == hashlib.sha256(text.encode("utf-8")).hexdigest(), r["record_id"]
        assert r["label_provenance"] == PROVENANCE
        assert r["guidelines"] == "guidelines-v1.1"


def test_document_labels_use_spec_ids(rows):
    design = _load_json(ROOT / "data" / "metadata" / "design_rules.json")
    taxonomy = _load_json(ROOT / "data" / "metadata" / "taxonomy.json")
    design_ids = set(design["labels"]) | {"unclassified", "unsure"}
    tax_ids = {c["id"] for c in taxonomy["categories"]} | {"none"}
    for r in rows:
        assert r["study_design"] in design_ids, r["record_id"]
        assert r["taxonomy"] and set(r["taxonomy"]) <= tax_ids, r["record_id"]
        assert "none" not in r["taxonomy"] or r["taxonomy"] == ["none"], r["record_id"]


def test_sentences_are_spacy_parser_sentences(rows, nlp):
    for r in rows:
        text = r["text"]
        expected = []
        for s in nlp(text).sents:
            seg = text[s.start_char:s.end_char]
            stripped = seg.strip()
            if stripped:
                start = s.start_char + (len(seg) - len(seg.lstrip()))
                expected.append((start, start + len(stripped)))
        assert [(s["start"], s["end"]) for s in r["sentences"]] == expected, r["record_id"]
        for s in r["sentences"]:
            assert s["role"] in ROLES
            assert s["hedged"] in (True, False, None) and s["negated"] in (True, False, None)
            if s["role"] == "finding":
                assert s["direction"] in DIRECTIONS, r["record_id"]
            else:
                assert "direction" not in s, r["record_id"]


def test_entity_offsets_slice_and_align(rows, nlp):
    for r in rows:
        text, doc, prev_end = r["text"], nlp(r["text"]), -1
        for start, end, label, cid in r["entities"]:
            assert 0 <= start < end <= len(text), r["record_id"]
            assert start >= prev_end, f"overlap in {r['record_id']} at {start}"
            assert text[start:end] == text[start:end].strip(), r["record_id"]
            assert doc.char_span(start, end) is not None, f"{r['record_id']} {text[start:end]!r}"
            assert label in ENT_LABELS
            assert cid is None or (cid == cid.lower() and " " not in cid)
            prev_end = end
