"""Build-time language check (inclusion_criteria I3 build_check): deterministic function-word ratio."""

from __future__ import annotations

from nlp.classification.common import load_spec
from pipeline.screening import language_check

EN = ("The study examined whether students in the course used the tool and how it was related to their results, "
      "which can be seen as a sign that the approach has been adopted by the teachers of this school.")
ID = ("Penelitian ini bertujuan untuk mengetahui pengaruh penggunaan kecerdasan buatan terhadap hasil belajar siswa "
      "pada mata pelajaran matematika di sekolah menengah pertama negeri.")


def _rec(i: str, text: str, source: str = "openalex") -> dict:
    return {"record_id": i, "source": source, "abstract": text}


def test_indonesian_excluded_english_kept_short_untouched() -> None:
    short_id = "Penelitian ini tentang kecerdasan buatan."  # fewer than 20 tokens, never excluded by this check
    res = language_check([_rec("W1", ID), _rec("W2", EN), _rec("W3", short_id), _rec("ERIC:EJ4", ID, "eric")])
    assert res.excluded == {"openalex": ["W1"], "eric": ["ERIC:EJ4"]}
    assert [r["record_id"] for r in res.kept] == ["W2", "W3"]


def test_threshold_and_word_list_live_in_the_spec() -> None:
    c = [c for c in load_spec("inclusion_criteria")["criteria"] if c["id"] == "I3"][0]["build_check"]
    assert c["min_word_tokens"] == 20 and c["min_function_word_ratio"] == 0.05
    assert "the" in c["function_words"] and c["exclusion_reason_key"] == "non_english"
    assert load_spec("inclusion_criteria")["version"] == "inclusion_criteria v1.1"


def test_language_check_is_deterministic_and_order_independent() -> None:
    recs = [_rec("W1", ID), _rec("W2", EN), _rec("ERIC:EJ3", ID, "eric")]
    a, b = language_check(recs), language_check(list(reversed(recs)))
    assert {k: sorted(v) for k, v in a.excluded.items()} == {k: sorted(v) for k, v in b.excluded.items()}
