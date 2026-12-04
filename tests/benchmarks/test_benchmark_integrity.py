"""Benchmark integrity (ADR-0004): disjoint splits, frozen hash, no benchmark text in rule files.

Skips only when data/annotations/benchmark/FROZEN.json does not exist yet.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp.evaluation import leakage as L  # noqa: E402
from nlp.evaluation.split import canonical_id, file_sha256, hash_bucket, ids_sha256  # noqa: E402

ANN = ROOT / "data" / "annotations"
FROZEN = ANN / "benchmark" / "FROZEN.json"
DEV_FILES = [ANN / "dev" / "SAMPLE.json", ANN / "dev" / "PILOT.json"]

pytestmark = pytest.mark.skipif(not FROZEN.exists(),
                                reason="data/annotations/benchmark/FROZEN.json not created yet "
                                       "(benchmark not frozen; run python -m nlp.evaluation.make_samples)")


def _load(p: Path) -> dict:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def frozen() -> dict:
    return _load(FROZEN)


@pytest.fixture(scope="module")
def dev_ids() -> set[str]:
    ids: set[str] = set()
    for p in DEV_FILES:
        if p.exists():
            ids |= set(_load(p)["ids"])
    gold = ANN / "dev" / "gold.jsonl"
    if gold.exists():
        ids |= {canonical_id(json.loads(line)["record_id"])
                for line in gold.read_text(encoding="utf-8").splitlines() if line.strip()}
    return ids


def test_frozen_hash_matches_ids(frozen):
    assert frozen["ids"] == sorted(set(frozen["ids"])), "ids must be sorted and unique"
    assert all(i == canonical_id(i) for i in frozen["ids"]), "ids must be stored in canonical form"
    assert frozen["n"] == len(frozen["ids"])
    assert frozen["ids_sha256"] == ids_sha256(frozen["ids"]), "FROZEN.json ids were changed after freezing"


def test_dev_and_benchmark_ids_disjoint(frozen, dev_ids):
    assert dev_ids, "no dev sample found in data/annotations/dev/"
    overlap = sorted(dev_ids & set(frozen["ids"]))
    assert overlap == [], f"{len(overlap)} ids are in both dev and benchmark: {overlap[:5]}"


def test_ids_follow_hash_split_rule(frozen, dev_ids):
    assert all(hash_bucket(i) in {6, 7, 8, 9} for i in frozen["ids"])
    assert all(hash_bucket(i) in {0, 1, 2, 3, 4, 5} for i in dev_ids)


def test_dev_files_hash_matches_ids():
    for p in DEV_FILES:
        if p.exists():
            d = _load(p)
            assert d["ids_sha256"] == ids_sha256(d["ids"]), p


def test_benchmark_gold_only_contains_frozen_ids(frozen):
    gold = ANN / "benchmark" / "gold.jsonl"
    if not gold.exists():
        pytest.skip("benchmark gold.jsonl not annotated yet")
    ids = {canonical_id(json.loads(line)["record_id"])
           for line in gold.read_text(encoding="utf-8").splitlines() if line.strip()}
    assert ids <= set(frozen["ids"]), sorted(ids - set(frozen["ids"]))[:5]


def _benchmark_texts(frozen: dict) -> dict[str, str]:
    """Benchmark title + abstract text from the snapshot (and its abstracts file) and from gold."""
    want = set(frozen["ids"])
    texts: dict[str, list[str]] = {i: [] for i in want}
    snap = ROOT / frozen["snapshot"]
    if snap.exists():
        obj = _load(snap)
        for r in obj["records"] if isinstance(obj, dict) else obj:
            rid = canonical_id(r["record_id"])
            if rid in want:
                texts[rid] += [r.get("title") or "", r.get("abstract") or ""]
        ab = snap.with_name(snap.name.replace("snapshot-", "abstracts-"))
        if ab.exists():
            for raw_id, v in _load(ab)["abstracts"].items():
                rid = canonical_id(raw_id)
                if rid in want:
                    texts[rid].append((v or {}).get("abstract") or "")
    gold = ANN / "benchmark" / "gold.jsonl"
    if gold.exists():
        for line in gold.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                texts.setdefault(canonical_id(r["record_id"]), []).append(r.get("text") or "")
    return {k: "\n".join(t for t in v if t) for k, v in texts.items()}


def test_snapshot_hash_matches_frozen(frozen):
    snap = ROOT / frozen["snapshot"]
    assert snap.exists(), f"snapshot {frozen['snapshot']} named in FROZEN.json is missing"
    assert file_sha256(snap) == frozen["snapshot_sha256"], "snapshot changed after the benchmark was frozen"


def test_no_benchmark_text_in_rule_files(frozen):
    texts = _benchmark_texts(frozen)
    with_text = {k: v for k, v in texts.items() if len(L.words(v)) >= L.DEFAULT_N}
    assert len(with_text) == len(frozen["ids"]), (
        f"only {len(with_text)} of {len(frozen['ids'])} benchmark texts found; leakage cannot be verified")
    files = L.rule_files(ROOT)
    hits = L.find_overlaps(with_text, files)
    assert hits == [], ("benchmark abstract text (12-word overlap) found in rule files: "
                        + "; ".join(f"{h['file']} <- {h['record_id']} ({h['n_shared']} shared 12-grams)"
                                    for h in hits[:10]))
