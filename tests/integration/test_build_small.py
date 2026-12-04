"""End-to-end build on 20 synthetic records: schema-valid output, determinism and loud failures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.build import BuildConfig, main, run
from pipeline.export.common import BuildError, SchemaSet
from tests.integration.fixture_small import write_fixture

ROOT = Path(__file__).resolve().parents[2]


def _cfg(tmp: Path, name: str, **kw) -> BuildConfig:
    snap, fc = write_fixture(tmp / "inputs") if not (tmp / "inputs").exists() else (
        tmp / "inputs" / "data" / "raw" / "snapshot-2026-01-01.json", tmp / "inputs" / "flow_counts.json")
    return BuildConfig(root=ROOT, snapshot=snap, flow_counts=fc, site=tmp / name / "site",
                       predictions_dir=tmp / name / "pred", check_manifest=False, stage_assets=False,
                       n_process=1, **kw)


@pytest.fixture(scope="module")
def two_builds(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("small")
    a = run(_cfg(tmp, "a"))
    b = run(_cfg(tmp, "b"))
    return tmp, a, b


def _files(site: Path) -> dict[str, bytes]:
    return {p.relative_to(site).as_posix(): p.read_bytes() for p in sorted((site / "data").rglob("*.json"))}


def test_every_file_validates_and_fits_its_budget(two_builds):
    tmp, a, _ = two_builds
    schemas = SchemaSet(ROOT / "schemas")
    site = tmp / "a" / "site"
    names = set()
    for rel, raw in _files(site).items():
        name = "records_shard" if rel.startswith("data/records/") or rel.startswith("records/") else Path(rel).stem
        names.add(name)
        assert not schemas.errors(name, json.loads(raw)), rel
        assert len(raw) <= schemas.budget(name), rel
    expected = {p.name.removesuffix(".schema.json") for p in (ROOT / "schemas").glob("*.schema.json")} - {"_envelope", "live_result"}
    assert expected <= names, expected - names


def test_build_time_screening_excludes_only_eric_and_flow_balances(two_builds):
    tmp, a, _ = two_builds
    assert a["n_snapshot"] == 20
    assert sum(a["screen"].values()) == 3 and a["n_records"] == 17
    flow = json.loads((tmp / "a" / "site" / "data" / "flow.json").read_text())["data"]
    ex = flow["screening"]["excluded"]
    assert flow["included"]["records_in_map"] == 17
    assert flow["screening"]["records_screened"] - sum(ex.values()) == 17
    assert "no_ai_term_in_title_or_abstract" in ex and "ai_in_passing_below_threshold" in ex
    assert "EDUINTEL is not a PRISMA-compliant systematic review" in flow["honesty_statement"]
    index = json.loads((tmp / "a" / "site" / "data" / "records_index.json").read_text())["data"]
    assert all(r[0].startswith("W") or r[0].startswith("ERIC:") for r in index["records"])
    assert len(index["records"]) == 17


def test_two_builds_are_identical_except_build_info(two_builds):
    tmp, _, _ = two_builds
    fa, fb = _files(tmp / "a" / "site"), _files(tmp / "b" / "site")
    assert fa.keys() == fb.keys()
    for rel in fa:
        if rel == "data/build_info.json" or rel.endswith("/build_info.json") or rel == "build_info.json":
            continue
        assert fa[rel] == fb[rel], f"{rel} differs between two builds"
    ia, ib = (json.loads(f["data/build_info.json" if "data/build_info.json" in f else "build_info.json"]) for f in (fa, fb))
    for d in (ia, ib):
        d["data"].pop("built_at")
        d["data"].pop("durations")
    assert ia == ib


def test_restricted_excerpts_within_budget_in_fixture(two_builds):
    tmp, _, _ = two_builds
    for p in (tmp / "a" / "site" / "data" / "records").glob("shard-*.json"):
        for rec in json.loads(p.read_text())["data"]["records"]:
            ad = rec["abstract_display"]
            if ad["rights_tier"] == "restricted":
                assert ad["is_excerpt"] and len(ad["text"].split()) <= 100


def test_missing_abstracts_file_fails_loudly(tmp_path, capsys):
    snap, fc = write_fixture(tmp_path)
    snap.with_name("abstracts-2026-01-01.json").unlink()
    cfg = BuildConfig(root=ROOT, snapshot=snap, flow_counts=fc, site=tmp_path / "s", predictions_dir=tmp_path / "p",
                      check_manifest=False, stage_assets=False)
    with pytest.raises(BuildError, match="abstracts file missing"):
        run(cfg)
    assert not (tmp_path / "s" / "data").exists()


def test_manifest_hash_mismatch_fails(tmp_path):
    snap, fc = write_fixture(tmp_path)
    cfg = BuildConfig(root=ROOT, snapshot=snap, flow_counts=fc, site=tmp_path / "s", predictions_dir=tmp_path / "p",
                      check_manifest=True, stage_assets=False)
    with pytest.raises(BuildError, match="does not match data/metadata/manifest.json"):
        run(cfg)


def test_first_log_line_is_the_python_version(tmp_path, capsys):
    snap, fc = write_fixture(tmp_path)
    snap.with_name("abstracts-2026-01-01.json").unlink()
    cfg = BuildConfig(root=ROOT, snapshot=snap, flow_counts=fc, site=tmp_path / "s", predictions_dir=tmp_path / "p",
                      check_manifest=False, stage_assets=False)
    with pytest.raises(BuildError):
        run(cfg)
    first = capsys.readouterr().out.splitlines()[0]
    assert first.startswith("[build] Python 3.13.")
