"""`python -m pipeline.verify` passes on the committed site and fails loudly on each kind of damage (ADR-0007)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from pipeline.export.common import canonical_json
from pipeline.verify import VerifyError, verify

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(not (ROOT / "site/data/build_info.json").exists(), reason="site/data not built")


@pytest.fixture()
def copy(tmp_path: Path) -> Path:
    """A self-contained copy of what verify reads: site/, schemas/, the manifest and the NLTK checksums."""
    shutil.copytree(ROOT / "site", tmp_path / "site", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")
    (tmp_path / "data/metadata").mkdir(parents=True)
    shutil.copy(ROOT / "data/metadata/manifest.json", tmp_path / "data/metadata/manifest.json")
    (tmp_path / "nlp/nltk_data").mkdir(parents=True)
    shutil.copy(ROOT / "nlp/nltk_data/SHA256SUMS", tmp_path / "nlp/nltk_data/SHA256SUMS")
    return tmp_path


def _first_shard(root: Path) -> Path:
    return sorted((root / "site/data/records").glob("shard-*.json"))[0]


def test_committed_site_passes(copy: Path) -> None:
    s = verify(copy)
    assert s["records"] > 0 and s["files"] > 20


def test_lengthened_restricted_excerpt_fails(copy: Path) -> None:
    p = _first_shard(copy)
    doc = json.loads(p.read_text(encoding="utf-8"))
    rec = next(r for r in doc["data"]["records"] if r.get("abstract_display") and r["abstract_display"]["rights_tier"] == "restricted")
    rec["abstract_display"]["text"] += " extra" * 120
    p.write_bytes(canonical_json(doc))
    with pytest.raises(VerifyError, match="restricted excerpt|B on disk"):
        verify(copy)


def test_missing_listed_file_fails(copy: Path) -> None:
    (copy / "site/data/aggregates.json").unlink()
    with pytest.raises(VerifyError, match="missing"):
        verify(copy)


def test_unlisted_file_fails(copy: Path) -> None:
    (copy / "site/data/stale.json").write_text("{}", encoding="utf-8")
    with pytest.raises(VerifyError, match="not listed"):
        verify(copy)


def test_abstract_field_fails(copy: Path) -> None:
    p = copy / "site/data/aggregates.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["data"]["abstract"] = "bulk text"
    p.write_bytes(canonical_json(doc))
    with pytest.raises(VerifyError, match="forbidden field"):
        verify(copy)


def test_modified_nltk_zip_fails(copy: Path) -> None:
    z = copy / "site/nltk_data/corpora/stopwords.zip"
    z.write_bytes(z.read_bytes() + b"x")
    with pytest.raises(VerifyError, match="SHA256SUMS"):
        verify(copy)


def test_missing_build_info_fails(copy: Path) -> None:
    (copy / "site/data/build_info.json").unlink()
    with pytest.raises(VerifyError, match="pipeline.build"):
        verify(copy)
