"""Export rules: cross-record excerpt rule, title rule, author-name filter, takedown file."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.build import load_takedown_ids
from pipeline.export.common import BuildError, build_excerpt, has_shared_run, norm_words, shared_runs
from pipeline.export.records import title_sentences
from pipeline.export.small import author_index_data, is_person_name_like


def _doc(sentences: list[str]) -> tuple[str, list[list[int]]]:
    text, spans, pos = "", [], 0
    for s in sentences:
        text += s + " "
        spans.append([pos, pos + len(s)])
        pos += len(s) + 1
    return text.rstrip(), spans


SHARED = " ".join(f"shared{i}" for i in range(30)) + "."


def _abstract(tag: str) -> list[str]:
    return [f"{tag} opening sentence about teaching with {tag} tools in class.",
            SHARED,
            f"{tag} method sentence with {tag} participants and {tag} data.",
            f"{tag} result sentence reports {tag} scores."]


def test_shared_25_word_run_is_never_shown_and_rule_is_symmetric() -> None:
    a_text, a_sp = _doc(_abstract("alpha"))
    b_text, b_sp = _doc(_abstract("beta"))
    shared = shared_runs({"A": a_text, "B": b_text})
    assert shared
    prio = [0, 0, 1, 1]  # the shared sentence has the best rank: it would be chosen first without the rule
    for text, sp in ((a_text, a_sp), (b_text, b_sp)):
        plain = build_excerpt(text, sp, prio)
        ruled = build_excerpt(text, sp, prio, shared=shared)
        assert has_shared_run(plain.text, shared) and not has_shared_run(ruled.text, shared)
        assert len(ruled.text.split()) <= 100
    # swapping the order of the two records changes nothing
    assert shared == shared_runs({"B": b_text, "A": a_text})


def test_excerpt_without_whole_sentence_is_truncated_below_25_words_if_shared() -> None:
    long = " ".join(f"w{i}" for i in range(150)) + "."
    text, sp = _doc([long])
    shared = shared_runs({"A": text, "B": text})
    d = build_excerpt(text, sp, [0], shared=shared)
    assert not has_shared_run(d.text, shared) and len(d.text.split()) <= 25


def test_title_opening_sentence_is_forced_into_the_excerpt() -> None:
    title = "The effects of tutoring tools on outcomes in many varied settings of schooling"
    text, sp = _doc([title + ".", "Second sentence here.", "Third sentence here."])
    rec = {"title": title, "abstract": text}
    assert title_sentences(rec, sp) == [0]
    d = build_excerpt(text, sp, [9, 0, 0], forced=title_sentences(rec, sp))
    assert title in d.text
    assert title_sentences({"title": "Other title", "abstract": text}, sp) == []


def test_title_inside_the_abstract_after_a_short_label() -> None:
    title = "Alpha beta gamma delta"
    text, sp = _doc(["Purpose: " + title + " is studied.", "More."])
    assert title_sentences({"title": title, "abstract": text}, sp) == [0]


@pytest.mark.parametrize("name,ok", [
    ("Ana López-García", True), ("J. R. R. Tolkien", True), ("Müller", True),
    ("12 High Street, Leeds LS1 4AB", False), ("Department of Education, University of Somewhere", False),
    ("Institute for Learning Technologies", False), ("Jane Doe 1", False), ("name@example.org", False),
    ("Jan van der Berg", True),
])
def test_author_filter(name: str, ok: bool) -> None:
    assert is_person_name_like(name) is ok


def test_author_index_leaves_out_addresses_and_affiliations() -> None:
    recs = [{"record_id": "W1", "authors": ["Ana Lopez", "12 High Street, Leeds LS1 4AB", "Dept of X, University of Y"]}]
    data = author_index_data(recs)
    assert [e["display"] for e in data["entries"]] == ["Ana Lopez"]


def test_takedown_file_validation(tmp_path: Path) -> None:
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"schema": "eduintel/takedowns", "entries": [
        {"record_id": "W1", "requested_on": "2026-12-04"}, {"record_id": "ERIC:EJ1", "requested_on": "2026-12-04"}]}))
    assert load_takedown_ids(p) == {"W1", "ERIC:EJ1"}
    p.write_text(json.dumps({"schema": "eduintel/takedowns", "entries": [{"record_id": "EJ1", "requested_on": "x"}]}))
    with pytest.raises(BuildError):
        load_takedown_ids(p)
    p.write_text(json.dumps({"schema": "other", "entries": []}))
    with pytest.raises(BuildError):
        load_takedown_ids(p)
    with pytest.raises(BuildError):
        load_takedown_ids(tmp_path / "missing.json")


def test_repository_takedown_file_is_valid_and_empty() -> None:
    root = Path(__file__).resolve().parents[2]
    assert load_takedown_ids(root / "data" / "metadata" / "takedowns.json") == set()
