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


from pipeline.analysis import strip_boilerplate


@pytest.mark.parametrize("text,expected,n", [
    ("We studied tutors. © 2024 Elsevier Ltd. All rights reserved.", "We studied tutors.", 1),
    ("We studied tutors. Copyright © The Authors. Published by X.", "We studied tutors.", 1),
    ("Copyright law and AI tools were studied. Results were mixed.", "Copyright law and AI tools were studied. Results were mixed.", 0),
    ("We studied tutors. [This paper was published in the Journal of Examples, 2020.]", "We studied tutors.", 1),
    ("We studied tutors. [Another bracket in the middle] and more text.", "We studied tutors. [Another bracket in the middle] and more text.", 0),
    ("We studied tutors. [This paper was published in X.] © 2020 Y.", "We studied tutors.", 2),
    ("(c) 2020 only", "(c) 2020 only", 0),
])
def test_strip_boilerplate(text: str, expected: str, n: int) -> None:
    out, k = strip_boilerplate(text)
    assert (out, k) == (expected, n)
    assert text.startswith(out)  # only a suffix is removed, so offsets stay valid


def _row(i: int, **kw):
    base = {"id": f"W{i}", "year": 2024, "categories": {"learning_achievement": "high"}, "design": "survey",
            "design_confidence": "high", "design_group": "non_experimental", "paradigm": "quantitative",
            "populations": {}, "direction": "positive", "entities": [], "flags": [], "limitation_present": False,
            "longitudinal": False, "n_value": 120, "doi": None, "source_url": "https://openalex.org/W1",
            "citation": "Doe (2024). T", "no_comparison_group_cue": False, "self_report_only": False,
            "structured_abstract": False}
    return base | kw


def test_evidence_profile_min_n_and_separate_n_bands() -> None:
    from nlp.advanced.evidence import evidence_profile_data
    small = [_row(i) for i in range(4)]
    big = [_row(i, n_value=None, design_group="review" if i % 2 else "non_experimental") for i in range(25)]
    p4 = evidence_profile_data(small, ["learning_achievement"])["profiles"][0]
    assert p4["chartable"] is False and p4["cross_tables_shown"] is False and p4["n_band_by_direction"] == []
    p25 = evidence_profile_data(big, ["learning_achievement"])["profiles"][0]
    assert p25["chartable"] is True and p25["cross_tables_shown"] is True
    nb = {x["key"]: x["n"] for x in p25["by_n_band"]}
    assert nb["not_applicable"] == 12 and nb["not_reported"] == 13 and "not_stated" not in nb
    assert sum(x["n"] for x in p25["by_direction"]) == 25


def test_conflicts_report_true_n_per_direction_and_links() -> None:
    from nlp.advanced.evidence import conflicts_data
    ev = {"sent": 0, "start": 0, "end": 5, "text": "Text.", "hedged": False, "negated": False}
    rows = [_row(i, direction="positive" if i < 30 else "null", evidence_sentence=ev) for i in range(34)]
    g = conflicts_data(rows, ["learning_achievement"])["groups"][0]
    sides = {s["direction"]: s for s in g["sides"]}
    assert sides["positive"] == {"direction": "positive", "n_total": 30, "n_shown": 20}
    assert sides["null"]["n_total"] == 4 and sides["negative"]["n_total"] == 0
    assert all(i["source_url"].startswith("http") and i["citation"] for i in g["items"])


def test_author_html_residue_is_stripped_and_affiliations_rejected() -> None:
    from pipeline.export.small import clean_author, clean_authors
    assert clean_author("Ana Lopez<sup>1</sup>") == "Ana Lopez"
    assert clean_author("Ana &amp; Co <b>Lopez</b>") == "Ana & Co Lopez"
    assert clean_author("<p>Jane  Doe</p>") == "Jane Doe"
    residue = "Jane Doe<sup>1</sup></p> <p>Department of Education, University of Somewhere</p>"
    assert clean_authors([residue, "Ana Lopez<sup>2</sup>", "College of Engineering Hall", "x" * 80]) == ["Ana Lopez"]
    assert clean_authors(None) == []
    assert not is_person_name_like("A B C D E F G H I")  # more than 8 words
