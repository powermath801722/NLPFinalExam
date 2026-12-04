"""Unit tests for nlp/evaluation/split.py and nlp/evaluation/leakage.py (synthetic records only)."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp.evaluation import leakage as L  # noqa: E402
from nlp.evaluation import split as S  # noqa: E402


def _records(n: int = 400) -> list[dict]:
    """Synthetic records over 3 year bands and 2 sources (no real abstracts)."""
    years = [2015, 2017, 2019, 2021, 2023, 2025]
    return [{"record_id": f"W{100000 + i}", "abstract": f"synthetic abstract {i}",
             "publication_year": years[i % len(years)],
             "source": "openalex" if i % 4 else "eric"} for i in range(n)]


def test_hash_bucket_is_sha256_mod_10():
    rid = "W2741809807"
    assert S.hash_bucket(rid) == int(hashlib.sha256(rid.encode("utf-8")).hexdigest(), 16) % 10
    assert S.split_of(rid) == ("benchmark" if S.hash_bucket(rid) >= 6 else "dev")


def test_hash_bucket_ignores_eric_prefix():
    assert S.canonical_id("ERIC:EJ1234567") == "EJ1234567" and S.canonical_id("W12") == "W12"
    assert S.hash_bucket("ERIC:EJ1234567") == S.hash_bucket("EJ1234567")
    assert S.hash_bucket("ERIC:ED565460") == int(hashlib.sha256(b"ED565460").hexdigest(), 16) % 10


def test_hash_bucket_rejects_empty_id():
    with pytest.raises(ValueError):
        S.hash_bucket("")


def test_partition_disjoint_complete_and_roughly_40_percent():
    recs = _records(2000)
    p = S.partition(recs)
    assert set(p["dev"]).isdisjoint(p["benchmark"])
    assert len(p["dev"]) + len(p["benchmark"]) == 2000
    assert all(S.hash_bucket(i) in {6, 7, 8, 9} for i in p["benchmark"])
    assert all(S.hash_bucket(i) in {0, 1, 2, 3, 4, 5} for i in p["dev"])
    assert 0.35 < len(p["benchmark"]) / 2000 < 0.45  # expected 0.40 for a uniform hash


@pytest.mark.parametrize("year,band", [(2015, "2015-2018"), (2018, "2015-2018"), (2019, "2019-2022"),
                                       (2022, "2019-2022"), (2023, "2023-2026"), (2026, "2023-2026"),
                                       ("2024", "2023-2026"), (2014, "out_of_window"), (None, "unknown"),
                                       ("n.d.", "unknown")])
def test_year_band(year, band):
    assert S.year_band(year) == band


def test_sample_is_deterministic_sorted_and_from_pool():
    recs = _records()
    a = S.sample_benchmark(recs, 30, seed=20261204)
    b = S.sample_benchmark(list(reversed(recs)), 30, seed=20261204)  # input order must not matter
    assert a == b == sorted(a) and len(a) == 30 and len(set(a)) == 30
    assert all(S.split_of(i) == "benchmark" for i in a)
    d = S.sample_benchmark(recs, 30, seed=20261204, pool="dev")
    assert all(S.split_of(i) == "dev" for i in d) and set(d).isdisjoint(a)


def test_sample_changes_with_seed():
    recs = _records()
    assert S.sample_benchmark(recs, 30, seed=1) != S.sample_benchmark(recs, 30, seed=2)


def test_sample_is_proportionally_stratified():
    recs = _records(1200)
    ids = S.sample_benchmark(recs, 60, seed=7)
    pool = [r for r in recs if S.split_of(r["record_id"]) == "benchmark"]
    pool_counts = Counter("|".join(S.stratum_key(r)) for r in pool)
    got = S.describe_sample(recs, ids)
    assert sum(got.values()) == 60
    for key, size in pool_counts.items():
        expected = 60 * size / len(pool)
        assert abs(got.get(key, 0) - expected) < 1.0, (key, got.get(key), expected)


def test_sample_excludes_missing_abstract_retracted_and_excluded_ids():
    recs = _records(200)
    bench = [r for r in recs if S.split_of(r["record_id"]) == "benchmark"]
    bench[0]["abstract"] = ""
    bench[1]["is_retracted"] = True
    bench[2]["abstract"] = None
    bench[4]["language"] = "de"
    bench[5]["language"] = "en"
    ids = S.sample_benchmark(recs, len(bench) - 5, seed=3, exclude=[bench[3]["record_id"]])
    assert {bench[i]["record_id"] for i in range(5)}.isdisjoint(ids)
    assert bench[5]["record_id"] in ids
    with pytest.raises(ValueError):
        S.sample_benchmark(recs, len(bench) - 4, seed=3, exclude=[bench[3]["record_id"]])


def test_sample_rejects_duplicates_and_bad_pool():
    recs = _records(20)
    with pytest.raises(ValueError):
        S.sample_benchmark(recs + recs[:1], 1, seed=1)
    with pytest.raises(ValueError):
        S.sample_benchmark(recs, 1, seed=1, pool="test")
    assert S.sample_benchmark(recs, 0, seed=1) == []


def test_ids_sha256_order_independent():
    assert S.ids_sha256(["b", "a"]) == S.ids_sha256(["a", "b", "a"])
    assert S.ids_sha256(["a", "b"]) == hashlib.sha256(b"a\nb").hexdigest()


def test_freeze_writes_verifiable_file_and_refuses_overwrite(tmp_path):
    recs = _records()
    snap = tmp_path / "snapshot-2026-12-04.json"
    snap.write_text(json.dumps(recs), encoding="utf-8")
    ids = S.sample_benchmark(recs, 20, seed=5)
    out = tmp_path / "benchmark" / "FROZEN.json"
    obj = S.freeze(ids, out, seed=5, snapshot_path=snap, frozen_on="2026-12-04",
                   stratum_counts=S.describe_sample(recs, ids))
    stored = json.loads(out.read_text(encoding="utf-8"))
    assert stored == obj and stored["n"] == 20 and stored["ids"] == sorted(ids)
    assert stored["snapshot_sha256"] == hashlib.sha256(snap.read_bytes()).hexdigest()
    assert stored["ids_sha256"] == S.ids_sha256(ids) and S.verify_frozen(out)
    with pytest.raises(FileExistsError):
        S.freeze(ids, out, seed=5, snapshot_path=snap)
    stored["ids"] = stored["ids"][1:]
    out.write_text(json.dumps(stored), encoding="utf-8")
    assert not S.verify_frozen(out)  # tampering detected


def test_freeze_rejects_ids_from_other_split(tmp_path):
    recs = _records()
    snap = tmp_path / "s.json"
    snap.write_text("[]", encoding="utf-8")
    dev_id = S.partition(recs)["dev"][0]
    with pytest.raises(ValueError):
        S.freeze([dev_id], tmp_path / "F.json", seed=1, snapshot_path=snap)


def test_load_snapshot_accepts_list_or_records_object(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps([{"record_id": "W1"}]), encoding="utf-8")
    b.write_text(json.dumps({"records": [{"record_id": "W1"}]}), encoding="utf-8")
    assert S.load_snapshot_records(a) == S.load_snapshot_records(b)


# --------------------------------------------------------------------------- leakage

SYNTH = ("In this synthetic abstract a chatbot tutor was compared with a printed workbook "
         "across eight weeks in two secondary schools and engagement was recorded.")


def test_leakage_detects_12_word_copy_in_jsonl(tmp_path):
    f = tmp_path / "entity_patterns.jsonl"
    copied = " ".join(SYNTH.split()[3:16])  # 13 words
    f.write_text(json.dumps({"label": "EDU_TECH", "pattern": copied, "id": "x"}) + "\n", encoding="utf-8")
    hits = L.find_overlaps({"W1": SYNTH}, [f])
    assert len(hits) == 1 and hits[0]["record_id"] == "W1" and hits[0]["n_shared"] == 2


def test_leakage_ignores_11_word_overlap_and_short_cues(tmp_path):
    f = tmp_path / "lex.json"
    f.write_text(json.dumps({"hedges": ["may", " ".join(SYNTH.split()[:11])]}), encoding="utf-8")
    assert L.find_overlaps({"W1": SYNTH}, [f]) == []


def test_leakage_sees_through_json_unicode_escapes(tmp_path):
    text = "Teachers’ " + SYNTH
    f = tmp_path / "claim_cues.json"
    f.write_text(json.dumps({"cue": text[:120]}, ensure_ascii=True), encoding="utf-8")
    assert "\\u2019" in f.read_text(encoding="utf-8")
    assert len(L.find_overlaps({"W1": text}, [f])) == 1


def test_rule_files_glob(tmp_path):
    (tmp_path / "nlp" / "patterns").mkdir(parents=True)
    (tmp_path / "data" / "metadata").mkdir(parents=True)
    for p in ["nlp/patterns/a.jsonl", "data/metadata/design_rules.json", "data/metadata/taxonomy.json",
              "data/metadata/manifest.json"]:
        (tmp_path / p).write_text("{}", encoding="utf-8")
    got = [p.relative_to(tmp_path).as_posix() for p in L.rule_files(tmp_path)]
    assert got == ["data/metadata/design_rules.json", "data/metadata/taxonomy.json", "nlp/patterns/a.jsonl"]
