"""Build-time language check (inclusion_criteria I3 build_check): script rule A and function-word rule B."""

from __future__ import annotations

from nlp.classification.common import load_spec
from pipeline.screening import language_check, non_latin_share

EN = ("The study examined whether students in the course used the tool and how it was related to their results, "
      "which can be seen as a sign that the approach has been adopted by the teachers of this school.")
ID = ("Penelitian ini bertujuan untuk mengetahui pengaruh penggunaan kecerdasan buatan terhadap hasil belajar siswa "
      "pada mata pelajaran matematika di sekolah menengah pertama negeri.")
# invented samples (not copied from any abstract), each with fewer than 20 Latin tokens
KO = "이 연구는 인공지능 기반 학습 도구가 학생의 학습 동기에 미치는 영향을 알아보기 위해 수행되었다. 결과는 의미 있는 차이를 보여 주었다."
AR = "هدفت هذه الدراسة إلى معرفة أثر استخدام أدوات الذكاء الاصطناعي في التعليم على دافعية الطلاب وتحصيلهم الدراسي في المدارس."
RU = "Целью данного исследования было изучение влияния инструментов искусственного интеллекта на мотивацию студентов и их успеваемость."
BILINGUAL = "Learning tools. " + RU + " " + RU


def _rec(i: str, text: str, source: str = "openalex") -> dict:
    return {"record_id": i, "source": source, "abstract": text}


def test_indonesian_excluded_english_kept_short_untouched() -> None:
    short_id = "Penelitian ini tentang kecerdasan buatan."  # fewer than 20 tokens, never excluded by rule B
    res = language_check([_rec("W1", ID), _rec("W2", EN), _rec("W3", short_id), _rec("ERIC:EJ4", ID, "eric")])
    assert res.excluded == {"openalex": ["W1"], "eric": ["ERIC:EJ4"]}
    assert res.by_rule == {"script": [], "function_words": ["W1", "ERIC:EJ4"]}
    assert [r["record_id"] for r in res.kept] == ["W2", "W3"]


def test_hangul_arabic_and_cyrillic_are_excluded_by_the_script_rule() -> None:
    for name, text in (("hangul", KO), ("arabic", AR), ("cyrillic", RU)):
        assert non_latin_share(text) > 0.9, name
        res = language_check([_rec("W1", text), _rec("W2", EN)])
        assert res.by_rule["script"] == ["W1"] and [r["record_id"] for r in res.kept] == ["W2"], name


def test_script_rule_bilingual_majority_non_latin_is_excluded_and_latin_majority_kept() -> None:
    assert language_check([_rec("W1", BILINGUAL)]).by_rule["script"] == ["W1"]
    mostly_latin = EN + " " + RU[:25]
    assert 0 < non_latin_share(mostly_latin) < 0.5
    assert language_check([_rec("W1", mostly_latin)]).kept


def test_threshold_and_word_list_live_in_the_spec() -> None:
    spec = load_spec("inclusion_criteria")
    c = [c for c in spec["criteria"] if c["id"] == "I3"][0]["build_check"]
    assert c["rule_a_script"]["max_non_latin_share"] == 0.5
    b = c["rule_b_function_words"]
    assert b["min_word_tokens"] == 20 and b["min_function_word_ratio"] == 0.05 and "the" in b["function_words"]
    assert c["exclusion_reason_key"] == "non_english" and spec["version"] == "inclusion_criteria v1.1"


def test_language_check_is_deterministic_and_order_independent() -> None:
    recs = [_rec("W1", ID), _rec("W2", EN), _rec("ERIC:EJ3", ID, "eric"), _rec("W5", KO)]
    a, b = language_check(recs), language_check(list(reversed(recs)))
    assert {k: sorted(v) for k, v in a.excluded.items()} == {k: sorted(v) for k, v in b.excluded.items()}
