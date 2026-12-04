"""Unit tests for nlp/nltk_layer.py (build-time corpus NLTK features).

The corpus below is SYNTHETIC and built to exercise the collocation floors:
* "machine learning" occurs in 6 records (freq 6, docs 6) -> must pass min_freq=5, min_docs=3;
* "kazakh pedagogy" occurs 6 times in ONE record (freq 6, docs 1) -> blocked by min_docs;
* "rubric design" occurs once in each of 4 records (freq 4, docs 4) -> blocked by min_freq.
"""

from __future__ import annotations

import json
import random
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp import nltk_core as core  # noqa: E402
from nlp import nltk_layer as layer  # noqa: E402

DATA_DIR = ROOT / "nlp" / "nltk_data"


@pytest.fixture(autouse=True, scope="module")
def _data():
    layer.setup_nltk_data(DATA_DIR)
    yield


def _corpus() -> list[dict]:
    recs = []
    for i in range(6):
        recs.append({
            "record_id": f"W{100 + i}",
            "publication_year": 2023 if i < 3 else 2024,
            "abstract": (f"Machine learning supports teachers in school {i}. "
                         "Students used ChatGPT for feedback on essays. "
                         + ("Rubric design was discussed. " if i < 4 else "")
                         + "Results may improve critical thinking."),
        })
    recs.append({"record_id": "W200", "publication_year": 2022,
                 "abstract": " ".join(["Kazakh pedagogy matters."] * 6)})
    recs.append({"record_id": "W300", "publication_year": 2022, "abstract": ""})
    recs.append({"record_id": "W400", "publication_year": None,
                 "abstract": "No significant differences were found for academic integrity."})
    return recs


# ---------------------------------------------------------------- data setup


def test_setup_nltk_data_verifies_checksums_and_returns_them():
    sums = layer.setup_nltk_data(DATA_DIR)
    assert sorted(sums) == ["corpora/stopwords.zip", "sentiment/vader_lexicon.zip",
                            "tokenizers/punkt_tab.zip"]
    assert all(len(v) == 64 for v in sums.values())
    assert core.nltk_data_dir() == str(DATA_DIR)


def test_setup_nltk_data_fails_loudly_on_tampered_zip(tmp_path):
    copy = tmp_path / "nltk_data"
    shutil.copytree(DATA_DIR, copy)
    with (copy / "corpora" / "stopwords.zip").open("ab") as fh:
        fh.write(b"tampered")
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        layer.setup_nltk_data(copy)
    layer.setup_nltk_data(DATA_DIR)


def test_setup_nltk_data_missing_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        layer.setup_nltk_data(tmp_path / "missing")


# ---------------------------------------------------------------- record_nlp


def test_record_nlp_uses_provided_offsets_and_matches_browser_shape():
    text = "Smith et al. found no gains. The tool may help."
    rec = layer.record_nlp("W1", text, [[0, 28], [29, 47]])
    browser = core.analyze_text(text, sentences=[[0, 28], [29, 47]])
    assert rec["record_id"] == "W1"
    assert set(rec) == (set(browser) - {"text"}) | {"record_id"}
    assert [(s["start"], s["end"]) for s in rec["sentences"]] == [(0, 28), (29, 47)]
    assert rec["sentences"][0]["negated"] is True
    assert rec["sentences"][1]["hedged"] is True
    assert rec["measures"] == browser["measures"]
    assert "spaCy" in rec["meta"]["sentence_splitter"]


def test_record_nlp_invalid_offsets_name_the_record():
    with pytest.raises(ValueError, match="W9"):
        layer.record_nlp("W9", "Short text.", [[0, 99]])


# ---------------------------------------------------------------- corpus_stats


@pytest.fixture(scope="module")
def stats():
    return layer.corpus_stats(_corpus())


def test_corpus_stats_top_level_keys(stats):
    assert set(stats) == {"meta", "top_terms", "terms_by_year", "collocations",
                          "domain_terms", "lexical_diversity", "hedging_negation_by_year",
                          "tone_by_year", "kwic"}
    m = stats["meta"]
    assert m["n_records_input"] == 9
    assert m["n_records_analyzed"] == 8
    assert m["n_records_skipped_no_text"] == 1
    assert m["n_records_punkt_fallback"] == 8
    assert m["n_records_no_year"] == 1
    assert m["years"] == [2022, 2023, 2024]


def test_collocation_frequency_and_document_floors(stats):
    col = stats["collocations"]
    assert col["meta"]["min_freq"] == 5 and col["meta"]["min_docs"] == 3
    assert "not a significance test" in col["meta"]["note"]
    grams = {tuple(r["ngram"]): r for r in col["bigrams"]}
    assert ("machine", "learning") in grams
    ml = grams[("machine", "learning")]
    assert ml["freq"] == 6 and ml["docs"] == 6
    assert ("kazakh", "pedagogy") not in grams      # freq 6 but only 1 record
    assert ("rubric", "design") not in grams        # 4 records but freq 4
    for rows in (col["bigrams"], col["trigrams"], col["trigrams_with_query_bigram"]):
        for r in rows:
            assert r["freq"] >= 5 and r["docs"] >= 3
            assert set(r) == {"ngram", "llr", "pmi", "t_score", "freq", "docs"}
    llrs = [r["llr"] for r in col["bigrams"]]
    assert llrs == sorted(llrs, reverse=True)


def test_collocations_floors_are_parameters():
    s = layer.corpus_stats(_corpus(), min_freq=4, min_docs=1)
    grams = {tuple(r["ngram"]) for r in s["collocations"]["bigrams"]}
    assert ("kazakh", "pedagogy") in grams and ("rubric", "design") in grams


def test_trigrams_with_query_bigram_are_separate():
    recs = [{"record_id": f"R{i}", "publication_year": 2024,
             "abstract": "Artificial intelligence tools support learners. "
                         "Teachers value timely feedback loops."} for i in range(5)]
    col = layer.corpus_stats(recs)["collocations"]
    assert ["artificial", "intelligence", "tools"] in [r["ngram"] for r in
                                                       col["trigrams_with_query_bigram"]]
    assert all(r["ngram"][:2] != ["artificial", "intelligence"]
               and r["ngram"][1:] != ["artificial", "intelligence"] for r in col["trigrams"])
    assert ["teachers", "value", "timely"] in [r["ngram"] for r in col["trigrams"]]


def test_top_terms_exclude_query_and_stop_words_and_report_docs(stats):
    top = {t["term"]: t for t in stats["top_terms"]}
    assert "the" not in top and "results" not in top
    assert top["chatgpt"]["count"] == 6 and top["chatgpt"]["docs"] == 6
    assert top["pedagogy"]["count"] == 6 and top["pedagogy"]["docs"] == 1
    n = stats["meta"]["n_word_tokens"]
    assert top["chatgpt"]["per_1k"] == round(6000 / n, 4)


def test_terms_by_year_conditional_frequencies(stats):
    tby = stats["terms_by_year"]
    rows = {r["year"]: r for r in tby["years"]}
    assert rows[2023]["terms"]["chatgpt"]["count"] == 3
    assert rows[2024]["terms"]["chatgpt"]["docs"] == 3
    assert rows[2022]["terms"]["chatgpt"]["count"] == 0
    assert rows[2023]["terms"]["critical_thinking"]["count"] == 3
    assert rows[2023]["suppressed"] is True                 # < 20 records
    r = rows[2023]
    assert r["terms"]["chatgpt"]["per_1k"] == round(3000 / r["n_word_tokens"], 4)


def test_domain_terms_counts(stats):
    cats = {c["category"]: c for c in stats["domain_terms"]["categories"]}
    ai = {t["id"]: t for t in cats["ai_systems"]["terms"]}
    assert ai["chatgpt"]["count"] == 6 and ai["machine_learning"]["docs"] == 6
    eth = {t["id"]: t for t in cats["ethics_integrity"]["terms"]}
    assert eth["academic_integrity"]["docs"] == 1
    assert cats["ai_systems"]["n_records_any"] == 6


def test_hedging_negation_and_tone_by_year(stats):
    hn = {r["year"]: r for r in stats["hedging_negation_by_year"]["rows"]}
    # 2023: 3 records x (3 or 4) sentences, exactly one hedged ("may") per record
    assert hn[2023]["hedged_sentences"] == 3
    assert hn[2023]["n_sentences"] == 12
    assert hn[2023]["hedged_share"] == 0.25
    tone = stats["tone_by_year"]
    assert "exploratory" in tone["caveat"] and "not finding direction" in tone["caveat"]
    for r in tone["rows"]:
        assert r["n_positive"] + r["n_negative"] + r["n_neutral"] == r["n_sentences"]
    assert tone["label_thresholds"] == [-0.05, 0.05]


def test_lexical_diversity_summary_excludes_short_records(stats):
    ld = stats["lexical_diversity"]
    assert ld["min_tokens"] == 100
    assert ld["n_records_excluded_short"] == 8   # every fixture abstract is short
    assert ld["ttr"]["n"] == 0 and ld["ttr"]["median"] is None


def test_kwic_lines(stats):
    kw = {k["term"]: k for k in stats["kwic"]["terms"]}
    assert set(kw) == set(layer.DEFAULT_KWIC_TERMS)
    cg = kw["chatgpt"]
    assert cg["n_matches"] == 6 and cg["n_records"] == 6
    assert [ln["record_id"] for ln in cg["lines"]] == [f"W{100 + i}" for i in range(6)]
    for ln in cg["lines"]:
        assert ln["match"] == "ChatGPT"
        assert len(ln["left"]) <= 40 and len(ln["right"]) <= 40
    assert kw["academic_integrity"]["lines"][0]["record_id"] == "W400"
    small = layer.corpus_stats(_corpus(), kwic_terms=["chatgpt"], kwic_max_lines=2)
    assert len(small["kwic"]["terms"][0]["lines"]) == 2
    with pytest.raises(ValueError):
        layer.corpus_stats(_corpus(), kwic_terms=["not_a_term"])


def test_corpus_stats_deterministic_and_order_independent(stats):
    a = json.dumps(stats, sort_keys=True, allow_nan=False)
    shuffled = _corpus()
    random.Random(7).shuffle(shuffled)
    b = json.dumps(layer.corpus_stats(shuffled), sort_keys=True, allow_nan=False)
    assert a == b


def test_corpus_stats_uses_provided_sentences_and_rejects_duplicates():
    text = "Smith et al. found gains. Tools may help."
    s = layer.corpus_stats([{"record_id": "A", "publication_year": 2024, "abstract": text,
                             "sentences": [[0, 25], [26, 41]]}])
    assert s["meta"]["n_records_punkt_fallback"] == 0
    assert s["hedging_negation_by_year"]["rows"][0]["n_sentences"] == 2
    with pytest.raises(ValueError, match="duplicate"):
        layer.corpus_stats([{"record_id": "A", "abstract": "x."},
                            {"record_id": "A", "abstract": "y."}])


def test_export_lexicons_roundtrip(tmp_path):
    paths = layer.export_lexicons(tmp_path)
    assert len(paths) == 5
    for name, lex in core.LEXICONS.items():
        assert json.loads((tmp_path / f"{name}.json").read_text("utf-8")) == lex


# ---------------------------------------------------------------- nltk_stats schema


def _validator(schema_name: str):
    jsonschema = pytest.importorskip("jsonschema")
    referencing = pytest.importorskip("referencing")
    resources = []
    for p in sorted((ROOT / "schemas").glob("*.schema.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        resources.append((doc["$id"], referencing.Resource.from_contents(doc)))
    registry = referencing.Registry().with_resources(resources)
    schema = json.loads((ROOT / "schemas" / schema_name).read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(schema, registry=registry)


def test_to_nltk_stats_data_validates_against_architect_schema(stats):
    data = layer.to_nltk_stats_data(stats)
    doc = {"schema": "eduintel/nltk_stats", "schema_version": "1.0.0",
           "provenance": {"snapshot": "data/raw/snapshot-2026-12-04.json",
                          "snapshot_date": "2026-12-04", "corpus_sha256": "0" * 64,
                          "pipeline_version": "test", "sources": ["OpenAlex (CC0 metadata)"],
                          "generated_by": ["NLTK"]},
           "data": data}
    errors = sorted(_validator("nltk_stats.schema.json").iter_errors(doc), key=str)
    assert not errors, [e.message for e in errors[:5]]
    assert data["bigrams"]["items"][0]["ngram"] == stats["collocations"]["bigrams"][0]["ngram"]
    assert data["vader"]["n_sents"] == sum(r["n_sentences"]
                                           for r in stats["tone_by_year"]["rows"])
    assert "exploratory" in data["vader"]["caveat"]


def test_distribution_histogram_counts_sum_to_n(stats):
    comp = stats["tone_by_year"]["overall_compound"]
    assert sum(b["n"] for b in comp["histogram"]) == comp["n"]
    assert comp["histogram"][0]["lo"] == -1.0 and comp["histogram"][-1]["hi"] == 1.0


# ---------------------------------------------------------------- Phase 10: adapter owns 1.1.0 fields


def test_to_nltk_stats_data_fills_all_1_1_0_fields(stats):
    data = layer.to_nltk_stats_data(stats)
    assert data["min_records_per_year"] == layer.MIN_RECORDS_PER_YEAR == 20
    # every year row carries the suppression flag (fixture years all have < 20 records)
    assert [y["suppressed"] for y in data["terms_by_year"]] == [True, True, True]
    assert [r["suppressed"] for r in data["cue_rates"]] == [True, True, True]
    assert [r["suppressed"] for r in data["tone_by_year"]["rows"]] == [True, True, True]
    assert data["tone_by_year"]["rows"] == stats["tone_by_year"]["rows"]
    assert "exploratory" in data["tone_by_year"]["caveat"]
    assert "intervention works" in data["tone_by_year"]["caveat"]
    # trigrams with the query bigram are listed apart, never merged
    assert data["trigrams"]["items"] == [
        {"ngram": r["ngram"], "score": r["llr"], "freq": r["freq"], "n_docs": r["docs"],
         "pmi": r["pmi"], "student_t": r["t_score"]}
        for r in stats["collocations"]["trigrams"]]
    for it in data["trigrams_with_query_bigram"]["items"]:
        assert "artificial" in it["ngram"] and "intelligence" in it["ngram"]
    cats = data["domain_term_categories"]
    assert [c["category"] for c in cats] == [c["category"] for c in core.DOMAIN_TERMS["categories"]]
    assert sum(len(c["terms"]) for c in cats) == sum(len(c["terms"])
                                                     for c in core.DOMAIN_TERMS["categories"])


def test_to_nltk_stats_data_never_copies_raw_kwic(stats):
    assert "kwic" not in layer.to_nltk_stats_data(stats)
    filtered = {**stats["kwic"], "terms": [{**t, "lines": t["lines"][:1]}
                                           for t in stats["kwic"]["terms"]]}
    assert layer.to_nltk_stats_data(stats, kwic=filtered)["kwic"] is filtered


def test_to_nltk_stats_data_suppression_threshold_boundary():
    recs = [{"record_id": f"W{i}", "publication_year": 2024 if i < 20 else 2025,
             "abstract": "Tutors may help students. Results were not significant."}
            for i in range(39)]
    data = layer.to_nltk_stats_data(layer.corpus_stats(recs))
    sup = {r["year"]: r["suppressed"] for r in data["tone_by_year"]["rows"]}
    assert sup == {2024: False, 2025: True}          # 20 records kept, 19 suppressed
    assert {r["key"]: r["suppressed"] for r in data["cue_rates"]} == sup


def test_to_nltk_stats_data_with_kwic_validates_schema_1_1_0(stats):
    data = layer.to_nltk_stats_data(stats, kwic=stats["kwic"])
    doc = {"schema": "eduintel/nltk_stats", "schema_version": "1.1.0",
           "provenance": {"snapshot": "data/raw/snapshot-2026-12-04.json",
                          "snapshot_date": "2026-12-04", "corpus_sha256": "0" * 64,
                          "pipeline_version": "test", "sources": ["OpenAlex (CC0 metadata)"],
                          "generated_by": ["NLTK"]},
           "data": data}
    errors = sorted(_validator("nltk_stats.schema.json").iter_errors(doc), key=str)
    assert not errors, [e.message for e in errors[:5]]


def test_to_nltk_stats_data_splits_query_trigrams_non_vacuously():
    # 6 records, each with "generative artificial intelligence" and "peer feedback loops"
    recs = [{"record_id": f"W{i}", "publication_year": 2024,
             "abstract": f"Generative artificial intelligence supports writing {i}. "
                         "Teachers studied peer feedback loops."}
            for i in range(6)]
    data = layer.to_nltk_stats_data(layer.corpus_stats(recs, min_freq=5, min_docs=3))
    q = [it["ngram"] for it in data["trigrams_with_query_bigram"]["items"]]
    other = [it["ngram"] for it in data["trigrams"]["items"]]
    assert ["generative", "artificial", "intelligence"] in q
    assert ["peer", "feedback", "loops"] in other
    assert not any("artificial" in g and "intelligence" in g for g in other)
