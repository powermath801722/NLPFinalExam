"""Unit tests for pipeline.acquisition (inline fixtures only; no network)."""

from __future__ import annotations

import json
import re

import pytest

from pipeline.acquisition.client import BudgetExhausted, FatalAPIError, Fetcher
from pipeline.acquisition.dedup import deduplicate, normalise_doi
from pipeline.acquisition.normalize import normalise_eric, normalise_openalex, reconstruct_abstract, rights_tier
from pipeline.acquisition.openalex import allocate, sample_url
from pipeline.acquisition.provenance import canonical_dumps, split_abstracts
from pipeline.acquisition.screen import screen, screen_record

WORDS = " ".join(f"w{i}" for i in range(60))


def rec(rid, *, doi=None, title="Some title about AI tutors in schools", year=2024, source="openalex", abstract=WORDS,
        authors=("Ann Lee",), retracted=False, language="en", type_="article", topics=("Artificial Intelligence in Education",)):
    return {"record_id": rid, "source": source, "doi": doi, "title": title, "publication_year": year, "abstract": abstract,
            "authors": list(authors), "is_retracted": retracted, "language": language, "type": type_,
            "openalex_topics": list(topics), "query_id": "q", "peer_reviewed": None}


# --- abstract reconstruction
def test_reconstruct_abstract_orders_by_position_with_repeated_words():
    inv = {"the": [0, 3], "model": [1], "beats": [2], "baseline": [4]}
    assert reconstruct_abstract(inv) == "the model beats the baseline"


def test_reconstruct_abstract_empty_and_none():
    assert reconstruct_abstract(None) is None
    assert reconstruct_abstract({}) is None


def test_reconstruct_abstract_strips_markup_and_entities():
    assert reconstruct_abstract({"<jats:p>Tom&apos;s": [0], "study</jats:p>": [1]}) == "Tom's study"


def test_normalise_eric_unescapes_html_and_year_only_dates():
    r = normalise_eric({"id": "EJ1", "title": "Teachers&apos; views", "description": "A &amp; B study", "language": ["English"],
                        "publicationdateyear": 2023, "publicationtype": ["Journal Articles"], "peerreviewed": "T",
                        "url": "http://dx.doi.org/10.1234/ABC", "abstractor": "As Provided"},
                       query_id="eric-v1", retrieved_at="2026-12-04T00:00:00Z")
    assert r["title"] == "Teachers' views" and r["abstract"] == "A & B study"
    assert r["doi"] == "10.1234/abc" and r["date_precision"] == "year" and r["publication_date"] is None
    assert r["record_id"] == "ERIC:EJ1" and r["peer_reviewed"] is True and r["abstract_rights_tier"] == "restricted"


def test_normalise_openalex_authors_names_only_and_licence_tier():
    w = {"id": "https://openalex.org/W9", "doi": "https://doi.org/10.1234/X", "title": "T", "publication_year": 2024,
         "abstract_inverted_index": {"a": [0], "b": [1]}, "primary_location": {"license": "cc-by", "source": {"display_name": "J"}},
         "authorships": [{"author": {"display_name": "Ann Lee", "orcid": "https://orcid.org/0000"},
                          "institutions": [{"display_name": "U", "ror": "https://ror.org/x", "country_code": "GB"}]}],
         "topics": [{"display_name": "AIED"}], "cited_by_count": 3, "is_retracted": False}
    r = normalise_openalex(w, query_id="oa-core-v1", retrieved_at="2026-12-04T10:00:00Z")
    assert r["record_id"] == "W9" and r["doi"] == "10.1234/x" and r["authors"] == ["Ann Lee"]
    assert "orcid" not in json.dumps(r) and r["countries"] == ["GB"] and r["abstract_rights_tier"] == "open"
    assert r["abstract_word_count"] == 2 and r["cited_by_as_of"] == "2026-12-04"


def test_rights_tier_rules():
    assert rights_tier("cc0", "openalex", None) == "open"
    assert rights_tier("CC-BY", "openalex", None) == "open"
    assert rights_tier("cc-by-nc", "openalex", None) == "restricted"
    assert rights_tier(None, "openalex", None) == "restricted"
    assert rights_tier("cc-by", "eric", "As Provided") == "restricted"


# --- DOI normalisation
@pytest.mark.parametrize("raw,expected", [
    ("https://doi.org/10.1186/S41239-019-0171-0", "10.1186/s41239-019-0171-0"),
    ("doi:10.1037/a0037123.", "10.1037/a0037123"),
    ("  http://dx.doi.org/10.1/ABC ", None),  # suffix too short registrant (needs 4+ digits)
    ("not a doi", None), ("", None), (None, None),
])
def test_normalise_doi(raw, expected):
    assert normalise_doi(raw) == expected


# --- dedup
def test_dedup_merges_same_doi_and_prefers_openalex():
    a = rec("W1", doi="10.1234/x")
    b = rec("ERIC:EJ1", doi="10.1234/x", source="eric", title="Other words entirely")
    b["subjects"] = ["Tutoring"]
    kept, log, counts = deduplicate([b, a], "2026-12-04")
    assert [r["record_id"] for r in kept] == ["W1"] and kept[0]["also_in"] == ["ERIC:EJ1"]
    assert kept[0]["subjects"] == ["Tutoring"]
    assert counts["duplicates_doi"] == 1 and log[0]["rule"] == "doi_exact" and log[0]["kept"] == "W1"


def test_dedup_merges_fuzzy_title_without_doi():
    t1 = "Generative AI and student learning outcomes in higher education institutions"
    t2 = "Generative AI and student learning outcome in higher education institutions"
    kept, log, counts = deduplicate([rec("W1", title=t1), rec("ERIC:EJ2", title=t2, source="eric")], "d")
    assert len(kept) == 1 and counts["duplicates_title"] == 1 and log[0]["rule"] == "title_fuzzy"


def test_dedup_sends_borderline_similarity_to_review_not_merge():
    t1 = "Teachers perceptions of artificial intelligence in secondary school mathematics classrooms"
    t2 = "Teachers perceptions of artificial intelligence in secondary school science classrooms today"
    kept, log, counts = deduplicate([rec("W1", title=t1), rec("W2", title=t2)], "d")
    assert len(kept) == 2 and counts["duplicates_title"] == 0
    assert all(e["decision"] != "merge" for e in log)


def test_dedup_never_merges_different_dois_even_with_identical_titles():
    t = "AI feedback on student essays in university writing courses"
    kept, log, counts = deduplicate([rec("W1", doi="10.1000/aaaa", title=t), rec("W2", doi="10.2000/bbbb", title=t)], "d")
    assert len(kept) == 2 and counts["duplicates_title"] == 0 and counts["review_pending"] == 1
    assert log[0]["decision"] == "review"


def test_dedup_short_title_needs_matching_author():
    kept, log, _ = deduplicate([rec("W1", title="ChatGPT in education", authors=("Ann Lee",)),
                                rec("W2", title="ChatGPT in education", authors=("Bo Chen",))], "d")
    assert len(kept) == 2 and log[0]["decision"] == "review"


def test_dedup_is_deterministic_under_input_order():
    rs = [rec("W1", doi="10.1234/x"), rec("ERIC:EJ1", doi="10.1234/x", source="eric"), rec("W3", title="Unrelated physics paper")]
    one = deduplicate(rs, "d")
    two = deduplicate(list(reversed(rs)), "d")
    assert canonical_dumps(one) == canonical_dumps(two)


# --- screening
def test_screen_record_reasons_in_order():
    assert screen_record(rec("W", abstract="too short")) == "abstract_under_50_words"
    assert screen_record(rec("W", year=2014)) == "outside_window_2015_2026"
    assert screen_record(rec("W", language="fr")) == "non_english"
    assert screen_record(rec("W", type_="book-chapter")) == "document_type_not_article_or_review"
    assert screen_record(rec("W", topics=())) == "not_about_education"
    assert screen_record(rec("W")) is None
    assert screen_record(rec("ERIC:EJ1", source="eric", topics=())) is None  # education by construction


def test_screen_counts_retracted_missing_abstract_and_reasons_once():
    rs = [rec("W1"), rec("W2", retracted=True), rec("W3", abstract=None), rec("W4", abstract="short one"),
          rec("W5", year=2014, language="fr")]
    included, c, retracted = screen(rs)
    assert [r["record_id"] for r in included] == ["W1"]
    assert c["retracted"] == 1 and c["no_abstract"] == 1 and c["screened"] == 3 and c["included"] == 1
    assert c["excluded_by_reason"]["abstract_under_50_words"] == 1
    assert c["excluded_by_reason"]["outside_window_2015_2026"] == 1  # counted once, first failing reason
    assert c["excluded_by_reason"]["non_english"] == 0
    assert retracted[0]["record_id"] == "W2" and set(retracted[0]) >= {"doi", "title", "record_id"}


# --- allocation, serialisation, abstracts split, client
def test_allocate_floor_cap_and_total():
    counts = {2015: 4, 2016: 30, 2017: 60, 2018: 1000, 2019: 9000}
    a = allocate(counts, target=1000, minimum=50)
    assert a[2015] == 4 and a[2016] == 30 and a[2017] == 50
    assert sum(a.values()) == 1000 and all(a[y] <= counts[y] for y in counts)
    assert a[2019] > a[2018]


def test_sample_url_has_seed_pagination_include_pulled_and_no_key():
    u = sample_url(2024, 455, 3)
    assert "sample=455" in u and "seed=" in u and "page=3" in u and "include_pulled=true" in u
    assert "cursor" not in u and not re.search(r"api_key|[?&]key=", u)


def test_canonical_dumps_sorted_compact_utf8_trailing_newline():
    s = canonical_dumps({"b": 1, "a": "é"})
    assert s == '{"a":"é","b":1}\n'


def test_split_abstracts_removes_text_from_metadata():
    meta, ab = split_abstracts([rec("W1", abstract="hello world")])
    assert "abstract" not in meta[0] and ab["W1"]["abstract"] == "hello world"


def test_fetcher_retries_429_then_stops_on_daily_budget(tmp_path):
    seq = iter([(429, {"Retry-After": "1"}, b'{"reason":"requests_per_second"}'), (200, {}, b'{"ok":1}')])
    f = Fetcher(tmp_path, transport=lambda u: next(seq), sleep=lambda s: None)
    p = f.get_json("a/p1", "https://x/y")
    assert p.body == {"ok": 1} and p.retries_429 == 1
    assert f.get_json("a/p1", "https://x/y").from_cache and f.network_calls == 2
    f2 = Fetcher(tmp_path, transport=lambda u: (429, {}, b'{"reason":"daily_budget"}'), sleep=lambda s: None)
    with pytest.raises(BudgetExhausted):
        f2.get_json("b/p1", "https://x/z")
    f3 = Fetcher(tmp_path, transport=lambda u: (400, {}, b"bad"), sleep=lambda s: None)
    with pytest.raises(FatalAPIError):
        f3.get_json("c/p1", "https://x/w")
