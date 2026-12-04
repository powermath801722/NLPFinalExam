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


def test_build_never_opens_the_benchmark_gold(tmp_path, monkeypatch):
    """ADR-0004: pipeline.build must not read gold.jsonl, pass_a.jsonl or pass_b.jsonl, nor score."""
    import builtins
    import io

    opened: list[str] = []
    real_open = builtins.open
    real_io_open = io.open

    def spy(file, *a, **k):
        opened.append(str(file))
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", spy)
    monkeypatch.setattr(Path, "read_text", (lambda orig: lambda self, *a, **k: (opened.append(str(self)), orig(self, *a, **k))[1])(Path.read_text))
    monkeypatch.setattr(Path, "read_bytes", (lambda orig: lambda self, *a, **k: (opened.append(str(self)), orig(self, *a, **k))[1])(Path.read_bytes))
    run(_cfg(tmp_path, "g"))
    forbidden = [p for p in opened if p.endswith(("gold.jsonl", "pass_a.jsonl", "pass_b.jsonl"))]
    assert forbidden == []
    assert any(p.endswith("FROZEN.json") for p in opened)  # the frozen id list is read, labels are not


def test_pipeline_sources_never_reference_gold_or_scoring():
    import re
    for src in sorted((ROOT / "pipeline").rglob("*.py")):
        text = src.read_text(encoding="utf-8")
        assert not re.search(r"gold\.jsonl|pass_[ab]\.jsonl|run_eval\.evaluate|\bevaluate_full\b|\bevaluate\(", text), src


def test_takedown_removes_the_record_everywhere_and_is_counted(tmp_path):
    snap, fc = write_fixture(tmp_path / "inputs")
    td = tmp_path / "takedowns.json"
    td.write_text(json.dumps({"schema": "eduintel/takedowns", "entries": [
        {"record_id": "W9900001", "requested_on": "2026-12-04", "basis": "author_request"}]}))
    cfg = BuildConfig(root=ROOT, snapshot=snap, flow_counts=fc, site=tmp_path / "s" / "site",
                      predictions_dir=tmp_path / "p", takedowns=td, check_manifest=False, stage_assets=False, n_process=1)
    out = run(cfg)
    assert out["n_records"] == 16
    data = tmp_path / "s" / "site" / "data"
    assert "W9900001" not in "".join(p.read_text() for p in data.rglob("*.json"))
    flow = json.loads((data / "flow.json").read_text())["data"]
    assert flow["screening"]["excluded"]["takedown_requested"] == 1
    assert flow["included"]["records_in_map"] == 16
    info = json.loads((data / "build_info.json").read_text())["data"]
    assert [d["n"] for d in info["durations"] if d["stage"] == "takedown_filter"] == [1]


def test_nltk_stats_exports_the_number_of_dropped_kwic_lines(two_builds):
    tmp, a, _ = two_builds
    doc = json.loads((tmp / "a" / "site" / "data" / "nltk_stats.json").read_text())
    kwic = doc["data"]["kwic"]
    assert isinstance(kwic["n_dropped"], int) and kwic["n_dropped"] >= 0
    assert doc["schema_version"] == SchemaSet(ROOT / "schemas").version("nltk_stats")
    # the property is optional: a kwic block without it still validates
    del kwic["n_dropped"]
    assert not SchemaSet(ROOT / "schemas").errors("nltk_stats", doc)
