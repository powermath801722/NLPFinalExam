"""Population detector: the population-related ``tests_required`` of gap_matrix_spec."""
from __future__ import annotations

import pytest

from nlp.classification.common import analyze_text, load_spec
from nlp.classification.populations import PopulationDetector


@pytest.fixture(scope="module")
def det():
    return PopulationDetector(load_spec("gap_matrix_spec"))


def _rec(nlp, det, text, role="method"):
    doc = analyze_text(nlp, text)
    return det.detect_record(None, doc, [role] * len(doc.sentences))


def _ids(rec):
    return {p["id"]: p for p in rec["populations"]}


def test_teacher_rule_primary_school_teachers(pipeline_nlp, det):
    pops = _ids(_rec(pipeline_nlp, det, "We surveyed 30 primary school teachers about ChatGPT."))
    assert set(pops) == {"teachers"}
    assert "primary" in pops["teachers"]["sublevels"]


def test_teacher_led_is_not_teachers(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "Teacher-led instruction was compared.")
    assert rec["populations"] == [] and rec["status"] == "unspecified"


def test_future_work_population_is_mentioned_only(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "Future research should examine K-12 settings.", role="future_work")
    assert rec["populations"] == []
    assert [m["population"] for m in rec["mentioned"]] == ["k12"]


def test_university_of_place_does_not_set_higher_education(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "Data came from University of Hong Kong records.")
    assert rec["populations"] == []


def test_undergraduates_are_higher_education(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "We recruited 120 undergraduate students at a university.")
    assert set(_ids(rec)) == {"higher_education"}


def test_generic_students_is_unspecified(pipeline_nlp, det):
    assert _rec(pipeline_nlp, det, "We surveyed students about ChatGPT.")["status"] == "unspecified"


def test_special_needs_detected(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "Interviews with children with autism were conducted.")
    assert "special_needs_disability" in _ids(rec)


def test_populations_sorted_and_versioned(pipeline_nlp, det):
    rec = _rec(pipeline_nlp, det, "We surveyed teachers and undergraduate students.")
    ids = [p["id"] for p in rec["populations"]]
    assert ids == sorted(ids) and rec["population_cues_version"]
