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
        pytest.skip("abstracts file absent (git-ignored)")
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


def _restricted_excerpts() -> tuple[dict[str, str], set[str]]:
    excerpt = {rec["record_id"]: rec["abstract_display"]["text"] for rec in _shards()
               if rec["abstract_display"] and rec["abstract_display"]["rights_tier"] == "restricted"}
    assert excerpt
    return excerpt, set(excerpt)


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
    """Deterministic: sorted iteration, a SET of record ids per run, no hashing of runs.

    A run is flagged when it lies outside the excerpt of EVERY restricted record whose
    abstract contains it. No exemption for open-tier text, record titles or any string.
    """
    abstracts = _abstracts()
    excerpt, restricted = _restricted_excerpts()
    shingles: dict[str, set[str]] = {}
    for rid in sorted(restricted):
        w = _norm(abstracts[rid])
        for i in range(0, max(len(w) - WINDOW + 1, 0)):
            shingles.setdefault(" ".join(w[i:i + WINDOW]), set()).add(rid)
    assert shingles
    excerpt_norm = {rid: " ".join(_norm(t)) for rid, t in excerpt.items()}
    offenders: list[str] = []
    for path in sorted(DATA.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for s in _strings(doc):
            w = _norm(s)
            for i in range(0, max(len(w) - WINDOW + 1, 0)):
                run = " ".join(w[i:i + WINDOW])
                rids = shingles.get(run)
                if rids and not any(run in excerpt_norm[r] for r in sorted(rids)):
                    offenders.append(f"{path.relative_to(DATA)}: {sorted(rids)}")
                    break
    assert not offenders, offenders[:10]


def test_runs_shared_by_several_restricted_abstracts_are_never_shown() -> None:
    """Order-independent export rule: a 25-word run found in two or more restricted abstracts is shown nowhere."""
    abstracts = _abstracts()
    excerpt, restricted = _restricted_excerpts()
    owners: dict[str, set[str]] = {}
    for rid in sorted(restricted):
        w = _norm(abstracts[rid])
        for i in range(0, max(len(w) - WINDOW + 1, 0)):
            owners.setdefault(" ".join(w[i:i + WINDOW]), set()).add(rid)
    shared = {run for run, rids in owners.items() if len(rids) > 1}
    offenders: list[str] = []
    for path in sorted(DATA.rglob("*.json")):
        for s in _strings(json.loads(path.read_text(encoding="utf-8"))):
            w = _norm(s)
            if any(" ".join(w[i:i + WINDOW]) in shared for i in range(max(len(w) - WINDOW + 1, 0))):
                offenders.append(str(path.relative_to(DATA)))
    assert not offenders, sorted(set(offenders))[:10]


def test_cumulative_restricted_text_per_record_stays_within_the_budget() -> None:
    """Across ALL files and all occurrences, at most 100 distinct words of a restricted abstract appear.

    Count = words of the record's displayed excerpt + words of any OTHER string under site/data that
    shares an 8-word run with the record's abstract outside the excerpt (each distinct string counted
    once). Text that is inside the excerpt (quotes, KWIC lines, claims) adds nothing; text that
    is not adds its matched words (Ethics finding 4).
    """
    abstracts = _abstracts()
    excerpt, restricted = _restricted_excerpts()
    window = 8
    owners: dict[str, set[str]] = {}
    for rid in sorted(restricted):
        w = _norm(abstracts[rid])
        for i in range(max(len(w) - window + 1, 0)):
            owners.setdefault(" ".join(w[i:i + window]), set()).add(rid)
    in_excerpt: dict[str, set[str]] = {}
    for rid in sorted(restricted):
        w = _norm(excerpt[rid])
        in_excerpt[rid] = {" ".join(w[i:i + window]) for i in range(max(len(w) - window + 1, 0))}
    extra: dict[str, int] = {rid: 0 for rid in restricted}
    seen: set[str] = set()
    for path in sorted(DATA.rglob("*.json")):
        for s in _strings(json.loads(path.read_text(encoding="utf-8"))):
            if s in seen:
                continue
            seen.add(s)
            w = _norm(s)
            covered: dict[str, set[int]] = {}
            for i in range(max(len(w) - window + 1, 0)):
                run = " ".join(w[i:i + window])
                for rid in sorted(owners.get(run, ())):
                    if run not in in_excerpt[rid]:
                        covered.setdefault(rid, set()).update(range(i, i + window))
            for rid, idx in covered.items():
                extra[rid] += len(idx)
    over = {rid: len(excerpt[rid].split()) + n for rid, n in sorted(extra.items())
            if len(excerpt[rid].split()) + n > BUDGET}
    assert not over, f"{len(over)} restricted records have more than {BUDGET} distinct words shown, e.g. {list(over.items())[:5]}"


def test_no_abstract_field_names() -> None:
    for path in sorted(DATA.rglob("*.json")):
        text = path.read_text(encoding="utf-8")
        assert '"abstract":' not in text and '"abstract_text":' not in text, path.name
