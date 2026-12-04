"""Unit tests for nlp/spacy_layer.py (EDUINTEL spaCy layer; owner: Syntax).

All sentences below are SYNTHETIC, written for these tests; none comes from the corpus or
the held-out benchmark. They need en_core_web_sm 3.8.0 (loaded once per module).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlp import spacy_layer as L  # noqa: E402

SNAKE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
LEAD_CATEGORIES = {
    "researchers", "universities", "educational_institutions", "ai_systems",
    "generative_ai_models", "educational_technologies", "research_datasets",
    "research_methodologies", "learning_outcomes", "student_populations", "policy_frameworks",
}


@pytest.fixture(scope="module")
def nlp():
    return L.load_nlp()


def run(nlp, text: str, rid: str = "W1") -> dict:
    return next(L.process_records([{"record_id": rid, "abstract": text}], nlp=nlp))


def ents_of(out: dict) -> list[tuple[str, str, str | None]]:
    return [(e["text"], e["label"], e["id"]) for e in out["ents"]]


# ------------------------------------------------------------------ pipeline and patterns

def test_ruler_and_gate_precede_ner(nlp):
    names = nlp.pipe_names
    assert names.index("entity_ruler") < names.index("ner")
    assert names.index("entity_ruler") < names.index("eduintel_ambiguity_gate") < names.index("ner")
    ruler = nlp.get_pipe("entity_ruler")
    assert ruler.phrase_matcher_attr == "LOWER"
    assert set(ruler.labels) == set(L.CUSTOM_LABELS)
    assert nlp.meta["eduintel"]["patterns_version"] == L.patterns_version()


def test_load_nlp_emits_no_w012():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        L.load_nlp()
    assert not [w for w in caught if "W012" in str(w.message)]


def test_load_nlp_fails_loudly_on_missing_patterns(tmp_path):
    with pytest.raises(FileNotFoundError):
        L.load_nlp(patterns_path=tmp_path / "missing.jsonl")


def test_pattern_file_contract():
    patterns = L.read_patterns()
    kinds = L.load_entity_kinds()
    assert len(patterns) >= 250
    assert {p["label"] for p in patterns} == set(L.CUSTOM_LABELS)
    keys = [(p["label"], json.dumps(p["pattern"], sort_keys=True)) for p in patterns]
    assert len(keys) == len(set(keys)), "duplicate (label, pattern) pairs"
    for p in patterns:
        assert SNAKE.match(p["id"]), p
        assert p["id"] in kinds, p
        assert kinds[p["id"]]["label"] == p["label"], p
        if isinstance(p["pattern"], str):
            assert p["pattern"] == p["pattern"].lower(), p
    for cid, meta in kinds.items():
        assert SNAKE.match(cid)
        assert set(meta) == {"label", "kind", "display", "generic"}
        if meta["label"] == "AI_SYSTEM":
            assert meta["kind"] in {"generative_ai_model", "ai_system"}, cid


def test_generative_flags_in_entity_kinds():
    kinds = L.load_entity_kinds()
    for cid in ("chatgpt", "gpt_4", "gpt_4o", "gpt_3_5", "claude", "gemini", "bard", "copilot", "llama",
                "large_language_model", "generative_ai"):
        assert kinds[cid]["kind"] == "generative_ai_model", cid
    for cid in ("bert", "intelligent_tutoring_system", "khanmigo", "automated_essay_scoring"):
        assert kinds[cid]["kind"] == "ai_system", cid


def test_every_phrase_pattern_matches_its_own_text(nlp):
    """Each phrase, tokenised by the pipeline tokenizer, must be found whole with its own id."""
    ruler = nlp.get_pipe("entity_ruler")
    failures = []
    for p in L.read_patterns():
        if not isinstance(p["pattern"], str):
            continue
        doc = ruler(nlp.make_doc(p["pattern"]))
        got = [(e.start_char, e.end_char, e.ent_id_) for e in doc.ents]
        if got != [(0, len(p["pattern"]), p["id"])]:
            failures.append((p["pattern"], got))
    assert failures == []


# ------------------------------------------------------------------ entities

def test_chatgpt_and_gpt4_are_ai_systems_not_person(nlp):
    out = run(nlp, "In this study, ChatGPT and GPT-4 were used as writing tutors for K-12 students.")
    found = {e["text"]: e for e in out["ents"]}
    assert (found["ChatGPT"]["label"], found["ChatGPT"]["id"]) == ("AI_SYSTEM", "chatgpt")
    assert (found["GPT-4"]["label"], found["GPT-4"]["id"]) == ("AI_SYSTEM", "gpt_4")
    assert found["ChatGPT"]["source"] == "ruler"
    assert found["GPT-4"]["kind"] == "generative_ai_model"
    assert all(e["label"] != "PERSON" for e in out["ents"])
    assert out["person_count"] == 0


def test_baseline_model_errors_are_what_the_ruler_fixes(nlp):
    """Documents the measured sm error (GPT-4 -> PERSON, K-12 -> PRODUCT) without the ruler."""
    with nlp.select_pipes(disable=["entity_ruler", "eduintel_ambiguity_gate"]):
        doc = nlp("In this study, ChatGPT and GPT-4 were used as writing tutors for K-12 students.")
    base = {(e.text, e.label_) for e in doc.ents}
    assert ("GPT-4", "PERSON") in base
    assert not any(t == "ChatGPT" for t, _ in base)


def test_k12_is_population_k12(nlp):
    out = run(nlp, "We surveyed K-12 teachers and K12 students in rural districts.")
    k12 = [e for e in out["ents"] if e["id"] == "k12"]
    assert [e["text"] for e in k12] == ["K-12 teachers", "K12 students"]
    assert all(e["label"] == "POPULATION" and e["kind"] == "student_population" for e in k12)
    assert out["population_mentions"] == ["k12"]


def test_required_surface_forms_get_canonical_ids(nlp):
    text = ("A quasi-experimental study and a meta-analysis compared Gemini, Bard, Copilot, LLaMA, BERT, "
            "GPT-3.5 and GPT-4o with an intelligent tutoring system, Khanmigo, Duolingo, a MOOC on Moodle, "
            "learning analytics, automated essay scoring and Turnitin under the EU AI Act, GDPR and FERPA. "
            "Pre-service teachers, EFL learners and medical students in higher education reported higher "
            "self-efficacy, engagement and motivation on PISA, NAEP and TIMSS items.")
    ids = {e["id"] for e in run(nlp, text)["ents"]}
    expected = {"quasi_experimental", "meta_analysis", "gemini", "bard", "copilot", "llama", "bert",
                "gpt_3_5", "gpt_4o", "intelligent_tutoring_system", "khanmigo", "duolingo", "mooc", "moodle",
                "learning_analytics", "automated_essay_scoring", "turnitin", "eu_ai_act", "gdpr", "ferpa",
                "preservice_teachers", "efl_learners", "medical_students", "higher_education",
                "self_efficacy", "engagement", "motivation", "pisa", "naep", "timss"}
    assert expected - ids == set()


def test_entity_offsets_round_trip(nlp):
    text = "  Undergraduates at Arizona State University used ChatGPT's feedback.  Survey data were analysed."
    out = run(nlp, text)
    assert out["ents"]
    for e in out["ents"]:
        assert text[e["start"]:e["end"]] == e["text"]
        assert e["source"] in {"ruler", "ner"}
        assert (e["source"] == "ruler") == (e["label"] in L.CUSTOM_LABELS)


def test_person_is_counted_never_emitted(nlp):
    out = run(nlp, "Claude Monet painted water lilies in Giverny.")
    assert out["person_count"] == 1
    assert out["ner_label_counts"]["PERSON"] == 1
    assert all(e["label"] != "PERSON" for e in out["ents"])
    assert "Monet" not in json.dumps(out["ents"])
    stats = L.corpus_spacy_stats([out])
    assert stats["person"]["mentions"] == 1
    assert stats["categories"]["researchers"]["mentions"] == 1
    assert "Monet" not in json.dumps(stats)


def test_ambiguity_gate_requires_context(nlp):
    assert [e for e in run(nlp, "Claude Monet painted water lilies.")["ents"] if e["id"] == "claude"] == []
    assert [e for e in run(nlp, "The canvas was blank.")["ents"] if e["id"] == "canvas_lms"] == []
    with_ctx = run(nlp, "Claude, a large language model, answered questions in an online course on Canvas.")
    assert {"claude", "canvas_lms"} <= {e["id"] for e in with_ctx["ents"]}


def test_org_subtypes(nlp):
    assert L.org_subtype("Stanford University") == "university"
    assert L.org_subtype("Universität Wien") == "university"
    assert L.org_subtype("Boston College") == "university"
    assert L.org_subtype("the Ministry of Education") == "educational_institution"
    assert L.org_subtype("Los Angeles Unified School District") == "educational_institution"
    assert L.org_subtype("OpenAI") == "other_org"
    out = run(nlp, "Researchers at Stanford University worked with the Ministry of Education in Chile.")
    kinds = {e["text"]: e["kind"] for e in out["ents"] if e["label"] == "ORG"}
    assert kinds == {"Stanford University": "university", "the Ministry of Education": "educational_institution"}


# ------------------------------------------------------------------ sentences

def test_sentence_offsets_slice_correctly(nlp):
    text = ("  Smith et al. (2023) used ChatGPT, e.g. for feedback (p < .05).  "
            "Survey data from 1,203 teachers in higher education were analysed.\n")
    out = run(nlp, text)
    assert out["sentences"] == [[2, 64], [66, 132]]
    assert [text[s:e] for s, e in out["sentences"]] == [
        "Smith et al. (2023) used ChatGPT, e.g. for feedback (p < .05).",
        "Survey data from 1,203 teachers in higher education were analysed.",
    ]
    flat = [x for pair in out["sentences"] for x in pair]
    assert flat == sorted(flat)
    for s, e in out["sentences"]:
        assert e > s and text[s:e] == text[s:e].strip()


# ------------------------------------------------------------------ claims

def _one_claim(out: dict) -> dict:
    assert len(out["claims"]) == 1, out["claims"]
    return out["claims"][0]


def test_claim_chatgpt_improved_writing_performance(nlp):
    c = _one_claim(run(nlp, "ChatGPT improved students' writing performance."))
    assert (c["subj"], c["subj_ent"], c["subj_label"]) == ("ChatGPT", "chatgpt", "AI_SYSTEM")
    assert (c["verb"], c["obj"], c["obj_ent"]) == ("improve", "students' writing performance",
                                                   "writing_performance")
    assert c["obj_label"] == "LEARNING_OUTCOME" and c["claim_type"] == "ai_to_outcome"
    assert (c["negated"], c["hedged"], c["attributed"]) == (False, False, False)
    assert (c["causal"], c["confidence"], c["note"]) == (False, "low", "surface phrasing, not causal evidence")
    assert c["verb_class"] == "causal_wording" and c["sent"] == 0


def test_fallback_prefers_outcome_over_possessive_population(nlp):
    c = _one_claim(run(nlp, "ChatGPT improved undergraduates' writing performance in a quasi-experimental study."))
    assert (c["pattern"], c["obj"], c["obj_ent"]) == (
        "SURFACE_SEQ", "undergraduates' writing performance", "writing_performance")


def test_claim_negated_version(nlp):
    c = _one_claim(run(nlp, "ChatGPT did not improve students' writing performance."))
    assert (c["subj_ent"], c["verb"], c["obj_ent"]) == ("chatgpt", "improve", "writing_performance")
    assert c["negated"] is True and c["causal"] is False


def test_claim_matrix_clause_negation(nlp):
    c = _one_claim(run(nlp, "We found no evidence that ChatGPT improved learning outcomes."))
    assert (c["subj_ent"], c["obj_ent"], c["negated"]) == ("chatgpt", "learning_outcomes", True)


def test_claim_hedged_and_attributed(nlp):
    c = _one_claim(run(nlp, "Teachers feared that chatbots could reduce critical thinking."))
    assert (c["subj_ent"], c["verb"], c["obj_ent"]) == ("ai_chatbot", "reduce", "critical_thinking")
    assert c["hedged"] is True and c["attributed"] is True and c["negated"] is False


def test_claim_k12_parse_error_is_repaired(nlp):
    c = _one_claim(run(nlp, "AI chatbots did not significantly increase K-12 learning outcomes."))
    assert (c["obj"], c["obj_ent"], c["negated"]) == ("K-12 learning outcomes", "learning_outcomes", True)


def test_claim_passive_and_sentence_index(nlp):
    out = run(nlp, "Two cohorts took part. Writing performance was improved by ChatGPT.")
    c = _one_claim(out)
    assert (c["pattern"], c["subj_ent"], c["obj_ent"], c["sent"]) == (
        "SVO_PASSIVE", "chatgpt", "writing_performance", 1)


def test_claim_association_is_associational(nlp):
    c = _one_claim(run(nlp, "Higher self-efficacy was associated with increased use of AI tools."))
    assert c["pattern"] == "ASSOC_WITH" and c["verb_class"] == "associational"


def test_claim_subject_via_of_phrase_keeps_full_text(nlp):
    c = _one_claim(run(nlp, "The use of ChatGPT improved writing quality among novice writers."))
    assert (c["subj"], c["subj_ent"], c["obj_ent"]) == ("use of ChatGPT", "chatgpt", "writing_performance")


def test_no_claim_in_research_questions(nlp):
    assert run(nlp, "To what extent do AI chatbots influence student engagement?")["claims"] == []


def test_no_claim_with_numeric_object(nlp):
    out = run(nlp, "Furthermore, AI promotes inclusivity by improving accessibility for learners "
                   "(Average score = 3.46, STD = 0.633).")
    assert [(c["subj"], c["verb"], c["obj"]) for c in out["claims"]] == [("AI", "promote", "inclusivity")]


def test_et_al_org_is_counted_as_person_not_emitted(nlp):
    out = run(nlp, "Smith et al. (2023) used ChatGPT, e.g. for feedback (p < .05).")
    assert "Smith" not in json.dumps(out["ents"])
    assert out["person_count"] == 1


def test_dev_derived_patterns(nlp):
    out = run(nlp, "Learners used GAI and ML tools; reliability was checked with Cronbach's alpha and "
                   "TPACK guided the design. Records came from Google Scholar.")
    ids = {e["id"] for e in out["ents"]}
    assert {"generative_ai", "machine_learning", "reliability_analysis", "tpack", "google_scholar"} <= ids


def test_no_claim_without_ai_subject(nlp):
    assert run(nlp, "Using ChatGPT, students improved their critical thinking.")["claims"] == []
    assert run(nlp, "The intervention improved engagement.")["claims"] == []


# ------------------------------------------------------------------ concepts, counts, edge cases

def test_concepts_filtered_and_head_lemmatised(nlp):
    out = run(nlp, "The data were analysed. This study examines how it affects them. "
                   "Teachers reported heavy workloads.")
    keys = [c["key"] for c in out["concepts"]]
    assert "data" in keys and "datum" not in keys
    assert "heavy workload" in keys
    assert not {"study", "it", "them", "this study"} & set(keys)


def test_pos_dep_and_lemma_counts(nlp):
    out = run(nlp, "Students wrote essays.")
    assert out["pos_counts"] == {"NOUN": 2, "PUNCT": 1, "VERB": 1}
    assert out["dep_counts"]["ROOT"] == 1
    assert out["lemma_count"] == 3 and out["n_tokens"] == 4


def test_missing_or_blank_abstract(nlp):
    recs = [{"record_id": "A"}, {"record_id": "B", "abstract": None},
            {"record_id": "C", "abstract": "   "}, {"record_id": "D", "abstract": "ChatGPT helped."}]
    outs = list(L.process_records(recs, nlp=nlp))
    assert [o["record_id"] for o in outs] == ["A", "B", "C", "D"]
    for o in outs[:3]:
        assert o["text_source"] is None and o["sentences"] == [] and o["ents"] == [] and o["claims"] == []
    assert outs[3]["text_source"] == "abstract"
    stats = L.corpus_spacy_stats(outs)
    assert (stats["n_records"], stats["n_records_with_text"]) == (4, 1)


def test_missing_record_id_raises(nlp):
    with pytest.raises(ValueError):
        list(L.process_records([{"abstract": "ChatGPT helped."}], nlp=nlp))


FIXTURE = [
    {"record_id": "SYN1", "abstract": "ChatGPT improved students' writing performance. "
                                      "A quasi-experimental design with 120 undergraduates was used."},
    {"record_id": "SYN2", "abstract": "AI chatbots did not increase K-12 learning outcomes in Chile. "
                                      "Interviews were analysed with thematic analysis."},
    {"record_id": "SYN3", "abstract": "Teachers at the University of Oslo feared that ChatGPT could reduce "
                                      "critical thinking. GDPR compliance was discussed."},
    {"record_id": "SYN4"},
]


def test_determinism_two_runs_identical(nlp):
    a = json.dumps(list(L.process_records(FIXTURE, nlp=nlp)), sort_keys=True)
    b = json.dumps(list(L.process_records(FIXTURE, nlp=nlp, batch_size=1)), sort_keys=True)
    assert a == b
    sa = json.dumps(L.corpus_spacy_stats(json.loads(a)), sort_keys=True)
    sb = json.dumps(L.corpus_spacy_stats(json.loads(b)), sort_keys=True)
    assert sa == sb


def test_corpus_stats_shape_and_values(nlp):
    stats = L.corpus_spacy_stats(L.process_records(FIXTURE, nlp=nlp))
    assert set(stats["categories"]) == LEAD_CATEGORIES
    assert stats["categories"]["generative_ai_models"] == {
        "mentions": 2, "n_records": 2, "source": L.CATEGORY_SOURCES["generative_ai_models"]}
    assert stats["categories"]["universities"]["n_records"] == 1
    assert stats["institution_subtypes"]["university"]["mentions"] == 1
    top = {r["id"]: r for r in stats["top_entities"]}
    assert top["chatgpt"]["n_records"] == 2 and top["chatgpt"]["display"] == "ChatGPT"
    nr = stats["ner_vs_ruler"]
    assert nr["ruler"] > 0 and abs(nr["ruler_share"] + nr["ner_share"] - 1) < 1e-3
    assert stats["claims"]["by_verb"]["improve"]["n"] == 1
    assert stats["claims"]["by_verb"]["increase"]["negated"] == 1
    assert stats["claims"]["by_verb"]["reduce"]["attributed"] == 1
    assert abs(sum(v["share"] for v in stats["pos_distribution"].values()) - 1) < 1e-3
    assert "nsubj" in stats["dep_label_distribution"]
    assert set(stats["versions"]) == {"spacy", "model", "patterns_version"}
    assert stats["versions"]["model"] == "en_core_web_sm-3.8.0"


def test_ruler_share_uses_emitted_entities_only(nlp):
    """Review Finding 12: PERSON and numeric NER spans must not enter the ruler-share denominator."""
    out = run(nlp, "In 2023, John Smith surveyed 120 undergraduates at Stanford University who used ChatGPT.")
    ruler = sum(1 for e in out["ents"] if e["source"] == "ruler")
    emitted_ner = sum(1 for e in out["ents"] if e["source"] == "ner")
    all_ner = sum(out["ner_label_counts"].values())
    assert out["person_count"] >= 1 and all_ner > emitted_ner >= 1 and ruler >= 2
    nr = L.corpus_spacy_stats([out])["ner_vs_ruler"]
    assert (nr["ruler"], nr["ner"], nr["ner_all_labels"]) == (ruler, emitted_ner, all_ner)
    assert nr["ruler_share"] == round(ruler / (ruler + emitted_ner), 4)
    assert nr["ruler_share_all_labels"] == round(ruler / (ruler + all_ner), 4)
    assert nr["ruler_share"] > nr["ruler_share_all_labels"]
    data = L.spacy_stats_data(L.corpus_spacy_stats([out]))
    assert data["source_counts"] == {"ruler": ruler, "ner": emitted_ner}
    assert sum(r["n_mentions"] for r in data["entity_counts_by_label"]) == ruler + emitted_ner
    assert "emitted entities only" in data["caption"]


def test_no_claim_is_ever_causal(nlp):
    outs = list(L.process_records(FIXTURE, nlp=nlp))
    claims = [c for o in outs for c in o["claims"]]
    assert len(claims) == 3
    assert all(c["causal"] is False and c["confidence"] == "low" for c in claims)


# ------------------------------------------------------------------ displaCy

def test_displacy_samples_stable_and_within_budget(nlp):
    a = L.render_displacy_samples(nlp)
    b = L.render_displacy_samples(nlp)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert len(a) == 4 and len({s["id"] for s in a}) == 4
    for s in a:
        assert {"text", "ents_html", "dep_svg", "caption", "arcs", "bytes", "synthetic"} <= set(s)
        assert s["synthetic"] is True and s["record_id"] is None
        assert s["dep_svg"].startswith("<svg") and s["id"] in s["dep_svg"] and "viewBox=" in s["dep_svg"]
        assert not re.search(r"[0-9a-f]{32}", s["dep_svg"])
        assert "style=" not in s["dep_svg"] and "style=" not in s["ents_html"]  # CSP style-src 'self'
        assert s["bytes"] <= L.DISPLACY_MAX_BYTES_PER_SAMPLE and s["over_budget"] is False
    assert 'class="entity entity-AI_SYSTEM"' in a[3]["ents_html"]
    assert '<span class="entity-label">AI_SYSTEM</span>' in a[3]["ents_html"]
    assert "PERSON" not in a[3]["ents_html"]
    tiny = L.render_displacy_samples(nlp, ["ChatGPT helped."], max_bytes_per_sample=1000)
    assert tiny[0]["dep_svg"] is None and tiny[0]["over_budget"] is True
    assert tiny[0]["bytes"] == len(tiny[0]["ents_html"].encode("utf-8"))
    with pytest.raises(ValueError):
        L.render_displacy_samples(nlp, ["ChatGPT helped."], max_bytes_per_sample=10)


SELECT_RECORDS = [
    {"record_id": "W2", "abstract_rights_tier": "open",
     "abstract": "Background is given here. ChatGPT did not improve students' writing performance."},
    {"record_id": "W1", "abstract_rights_tier": "open",
     "abstract": "ChatGPT improved students' writing performance. "
                 "Teachers feared that chatbots could reduce critical thinking."},
    {"record_id": "W3", "abstract_rights_tier": "restricted",
     "abstract": "Khanmigo improved K-12 students' critical thinking in a quasi-experimental study."},
    {"record_id": "W4", "abstract_rights_tier": "open",
     "abstract": "In a quasi-experimental study, EFL learners used ChatGPT."},
]


def test_select_displacy_sentences_deterministic(nlp):
    outs = list(L.process_records(SELECT_RECORDS, nlp=nlp))
    picked = L.select_displacy_sentences(SELECT_RECORDS, outs, eligible=lambda rid: True)
    assert [(p["category"], p["record_id"], p["sent"]) for p in picked] == [
        ("ai_outcome", "W1", 0), ("negated", "W2", 1), ("hedged_or_attributed", "W1", 1),
        ("entities", "W4", 0)]
    assert picked[1]["text"] == "ChatGPT did not improve students' writing performance."
    assert all("W3" != p["record_id"] for p in picked)  # restricted tier skipped
    assert L.select_displacy_sentences(SELECT_RECORDS, outs, eligible=lambda rid: False) == []
    # only restricted-tier records: an empty result is intended (display budget)
    restricted = [{**r, "abstract_rights_tier": "restricted"} for r in SELECT_RECORDS]
    assert L.select_displacy_sentences(restricted, outs, eligible=lambda rid: True) == []
    # records without the abstracts join fail loudly instead of silently returning []
    with pytest.raises(ValueError):
        L.select_displacy_sentences([{k: v for k, v in r.items() if k != "abstract"} for r in SELECT_RECORDS],
                                    outs, eligible=lambda rid: True)


def test_displacy_markup_is_escaped_and_style_free(nlp):
    s = L.render_displacy_samples(nlp, ['ChatGPT <b>rose</b> & "Gemini" <script>x</script> helped.'])[0]
    for markup in (s["ents_html"], s["dep_svg"]):
        assert "<script>" not in markup and "<b>" not in markup
        assert "&lt;script&gt;" in markup or "&lt;" in markup
        assert "style=" not in markup


# ------------------------------------------------------------------ site/data contracts

def _schema_errors(name: str, data) -> list[str]:
    jsonschema = pytest.importorskip("jsonschema")
    referencing = pytest.importorskip("referencing")
    from referencing.jsonschema import DRAFT202012

    schemas = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "schemas").glob("*.schema.json")}
    registry = referencing.Registry().with_resources(
        [(sch["$id"], referencing.Resource.from_contents(sch, default_specification=DRAFT202012))
         for sch in schemas.values()])
    instance = {"schema": f"eduintel/{name}", "schema_version": "1.1.0",
                "provenance": {"snapshot": "data/raw/snapshot-2026-12-04.json", "snapshot_date": "2026-12-04",
                               "corpus_sha256": "0" * 64, "pipeline_version": "test",
                               "sources": ["OpenAlex (CC0 metadata)"], "generated_by": ["spaCy"]},
                "data": data}
    validator = jsonschema.Draft202012Validator(schemas[f"{name}.schema.json"], registry=registry)
    return [f"{list(e.absolute_path)}: {e.message}" for e in validator.iter_errors(instance)]


def test_browser_export_shape_and_schema():
    data = L.export_patterns_for_browser()
    assert set(data) == {"patterns_version", "spacy", "case", "note", "skipped", "phrases", "token_patterns",
                         "gates", "gate_contexts"}
    assert set(data["gates"].values()) <= set(data["gate_contexts"])
    assert data["case"] == "lower"
    assert data["note"] == "spaCy patterns applied in-browser by a JS matcher — not the spaCy model"
    assert data["patterns_version"] == L.patterns_version()
    assert len(data["phrases"]) + len(data["token_patterns"]) + len(data["skipped"]) == len(L.read_patterns())
    assert data["phrases"] == sorted(data["phrases"], key=lambda d: (d["label"], d["id"], d["text"]))
    for p in data["phrases"]:
        assert set(p) == {"label", "id", "text"} and p["text"] == p["text"].lower()
    for t in data["token_patterns"]:
        assert all(set(tok) <= {"LOWER", "ORTH", "TEXT"} for tok in t["pattern"])
    assert {"text": "chatgpt", "label": "AI_SYSTEM", "id": "chatgpt"} in data["phrases"]
    assert json.dumps(data, sort_keys=True) == json.dumps(L.export_patterns_for_browser(), sort_keys=True)
    assert _schema_errors("entity_patterns", data) == []
    assert data["gates"]["claude"] == "ai" and set(data["gate_contexts"]) == {"ai", "lms"}
    legacy = L.export_patterns_for_browser(include_extensions=False)
    assert "gates" not in legacy and _schema_errors("entity_patterns", legacy) == []


def test_spacy_stats_data_matches_schema(nlp):
    outs = list(L.process_records(FIXTURE + SELECT_RECORDS, nlp=nlp))
    stats = L.corpus_spacy_stats(outs)
    picked = L.select_displacy_sentences(SELECT_RECORDS, outs, eligible=lambda rid: True)
    samples = L.render_displacy_samples(nlp, picked)
    data = L.spacy_stats_data(stats, samples + L.render_displacy_samples(nlp))
    assert _schema_errors("spacy_stats", data) == []
    items = data["displacy_samples"]
    assert len(items) == 2 * (len(picked) + 4)
    synthetic = [i for i in items if i.get("synthetic")]
    assert len(synthetic) == 8
    assert all(i["record_id"] is None and i["sent"] is None and "Synthetic" in i["caption"] for i in synthetic)
    assert all(i["record_id"] and "synthetic" not in i for i in items if i not in synthetic)
    assert {r["pattern"] for r in data["claim_patterns"]} >= {"SURFACE_SEQ", "SVO_ACTIVE"}
    assert sum(r["n"] for r in data["claim_patterns"]) == stats["claims"]["n"]
    assert all(r["label"] in L.CUSTOM_LABELS for r in data["top_entities"])
    # 1.1.0 optional blocks
    assert set(data["categories"]) == LEAD_CATEGORIES
    assert data["categories"]["generative_ai_models"]["n_mentions"] == stats["categories"]["generative_ai_models"]["mentions"]
    assert set(data["person"]) == {"n_mentions", "n_records", "note"}
    assert set(data["institution_subtypes"]) == {"university", "educational_institution", "other_org"}
    assert set(data["ai_system_kinds"]) == {"ai_system", "generative_ai_model"}
    deps = [r["dep"] for r in data["dep_label_distribution"]]
    assert deps == sorted(deps) and "nsubj" in deps
    verbs = [r["verb"] for r in data["claims"]["by_verb"]]
    assert verbs == sorted(verbs) and "improve" in verbs
    assert "by_pattern" not in data["claims"]
    assert data["claims"]["by_claim_type"] == [
        {"claim_type": t, "n": n} for t, n in sorted(stats["claims"]["by_claim_type"].items())]
    assert sum(r["n"] for r in data["claims"]["by_claim_type"]) == stats["claims"]["n"]
    dump = json.dumps(data)
    assert "Stanford" not in dump and "Oslo" not in dump  # no ORG/PERSON surface text outside samples


def test_shard_fields_match_schema_parts(nlp):
    out = run(nlp, "ChatGPT improved students' writing performance at Stanford University.", rid="W9")
    f = L.shard_fields(out)
    assert f["n_sentences_total"] == 1
    assert f["entities"][0] == [0, 7, "AI_SYSTEM", "chatgpt", "ruler"]
    assert all(row[2] != "PERSON" and len(row) == 5 for row in f["entities"])
    assert set(f["claims"][0]) == set(L.SHARD_CLAIM_KEYS)
    schema = json.loads((ROOT / "schemas" / "records_shard.schema.json").read_text(encoding="utf-8"))
    claim_props = schema["properties"]["data"]["properties"]["records"]["items"]["properties"]["claims"]["items"]
    assert set(claim_props["properties"]) == set(L.SHARD_CLAIM_KEYS)
    assert set(claim_props["required"]) <= set(L.SHARD_CLAIM_KEYS)


def test_js_matcher_against_real_export(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed; JS matcher test not run")
    path = tmp_path / "entity_patterns.json"
    path.write_text(json.dumps(L.export_patterns_for_browser(), ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([node, str(ROOT / "tests" / "js" / "test_pattern_matcher.mjs"), str(path)],
                          capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "# 12 passed" in proc.stdout



def test_dependency_svg_shows_each_tokens_lemma(nlp_model=None) -> None:
    """Checklist item 17: the published dependency SVGs expose spaCy's lemmatizer output."""
    import re
    import spacy
    from nlp.spacy_layer import _stable_dep_svg
    nlp = spacy.load("en_core_web_sm")
    doc = nlp("Students were using chatbots in classrooms.")
    svg = _stable_dep_svg(doc, "dx-test")
    lemmas = re.findall(r'<tspan class="displacy-lemma"[^>]*>([^<]*)</tspan>', svg)
    # displaCy collapses punctuation into the preceding token (collapse_punct), so punctuation has no lemma of its own
    assert lemmas == [t.lemma_ for t in doc if not t.is_punct], lemmas
    assert "student" in lemmas and "use" in lemmas
