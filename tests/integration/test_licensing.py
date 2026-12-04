"""Licensing of abstract text in the built ``site/data`` (Ethics hard rules, data/metadata/licences.json).

* Restricted tier: ``abstract_display`` is an excerpt of at most 100 whitespace-delimited words
  with ``is_excerpt`` true, attribution and a source link.
* No string anywhere in ``site/data`` contains a run of 25 consecutive words of a restricted
  abstract unless that string lies inside the record's displayed excerpt (so future-work and
  conflict quotes, KWIC lines and displaCy samples cannot leak more than the excerpt).
* No bulk abstract export: no field named abstract, and the open tier is the only tier shown in full.

Skipped when ``site/data`` is not built or the (git-ignored) abstracts file is absent.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
WINDOW = 25
BUDGET = 100


def _abstracts() -> dict[str, str]:
    files = sorted((ROOT / "data" / "raw").glob("abstracts-*.json"))
    if not files:
        return {}
    d = json.loads(files[-1].read_text(encoding="utf-8"))["abstracts"]
    return {k: v["abstract"] for k, v in d.items() if v.get("abstract")}


def _norm(s: str) -> list[str]:
    return re.sub(r"\s+", " ", s.lower()).strip().split(" ")


def _strings(node: Any) -> Iterator[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def _shards() -> list[dict[str, Any]]:
    recs = []
    for p in sorted((DATA / "records").glob("shard-*.json")):
        recs.extend(json.loads(p.read_text(encoding="utf-8"))["data"]["records"])
    return recs


pytestmark = pytest.mark.skipif(not (DATA / "records_index.json").is_file(), reason="site/data not built")


def test_restricted_excerpt_rules() -> None:
    n_restricted = 0
    for rec in _shards():
        ad = rec["abstract_display"]
        if ad is None:
            continue
        assert ad["attribution"].strip() and ad["source_url"].startswith("http"), rec["record_id"]
        if ad["rights_tier"] == "restricted":
            n_restricted += 1
            assert ad["is_excerpt"] is True, rec["record_id"]
            assert len(ad["text"].split()) <= BUDGET, f"{rec['record_id']}: {len(ad['text'].split())} words"
        else:
            assert ad["rights_tier"] == "open" and ad["is_excerpt"] is False
    assert n_restricted > 0


def test_open_tier_shows_the_unmodified_abstract() -> None:
    abstracts = _abstracts()
    if not abstracts:
        pytest.skip("abstracts file absent")
    for rec in _shards():
        ad = rec["abstract_display"]
        if ad and ad["rights_tier"] == "open":
            assert ad["text"] == abstracts[rec["record_id"]], rec["record_id"]


def test_no_25_word_run_of_a_restricted_abstract_outside_its_excerpt() -> None:
    abstracts = _abstracts()
    if not abstracts:
        pytest.skip("abstracts file absent")
    excerpt: dict[str, str] = {}
    restricted: set[str] = set()
    open_texts: set[str] = set()
    for rec in _shards():
        ad = rec["abstract_display"]
        if ad and ad["rights_tier"] == "open":
            open_texts.add(ad["text"])  # a different work with the same wording carries its own open licence
        if ad and ad["rights_tier"] == "restricted":
            restricted.add(rec["record_id"])
            excerpt[rec["record_id"]] = ad["text"]
    shingles: dict[int, str] = {}
    for rid in restricted:
        w = _norm(abstracts[rid])
        for i in range(0, max(len(w) - WINDOW + 1, 0)):
            shingles[hash(" ".join(w[i:i + WINDOW]))] = rid
    assert shingles
    offenders: list[str] = []
    for path in sorted(DATA.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for s in _strings(doc):
            if len(s) < 120 or s in open_texts:
                continue
            w = _norm(s)
            for i in range(0, max(len(w) - WINDOW + 1, 0)):
                rid = shingles.get(hash(" ".join(w[i:i + WINDOW])))
                if rid is None:
                    continue
                shown = excerpt[rid]
                if " ".join(w[i:i + WINDOW]) not in " ".join(_norm(shown)):
                    offenders.append(f"{path.relative_to(DATA)}: {rid}")
                    break
    assert not offenders, offenders[:10]


def test_no_abstract_field_names() -> None:
    for path in sorted(DATA.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        assert '"abstract":' not in text and '"abstract_text":' not in text, path.name
