"""Unit tests for nlp/nltk_core.py (pure NLTK functions shared with the browser).

All example sentences are SYNTHETIC (written for these tests), not corpus records.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import nltk  # noqa: E402

from nlp import nltk_core as core  # noqa: E402

DATA_DIR = ROOT / "nlp" / "nltk_data"


@pytest.fixture(autouse=True, scope="module")
def _project_data():
    core.configure_nltk_data(str(DATA_DIR))
    yield


# ---------------------------------------------------------------- environment / data


def test_nltk_version_is_pinned_build_and_pyodide_version():
    assert nltk.__version__ == "3.9.4"


def test_resources_resolve_inside_project_data_dir_only():
    assert core.nltk_data_dir() == str(DATA_DIR)
    for zip_form, plain in [
        ("tokenizers/punkt_tab.zip/punkt_tab/english/", "tokenizers/punkt_tab/english/"),
        ("corpora/stopwords.zip/stopwords/english", "corpora/stopwords/english"),
        ("sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt",
         "sentiment/vader_lexicon/vader_lexicon.txt"),
    ]:
        assert str(DATA_DIR) in str(core._find(zip_form, plain))


def test_configure_rejects_missing_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        core.configure_nltk_data(str(tmp_path / "nope"))
    core.configure_nltk_data(str(DATA_DIR))


def test_vader_from_located_lexicon_matches_default_constructor():
    from nltk.sentiment.vader import SentimentIntensityAnalyzer

    default = SentimentIntensityAnalyzer(
        lexicon_file="sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt")
    ours = core._sia()
    assert len(ours.lexicon) == 7502
    assert ours.lexicon == default.lexicon
    for s in ["The intervention did not significantly improve outcomes.",
              "ChatGPT may pose risks to academic integrity.", "GREAT results!!!"]:
        assert ours.polarity_scores(s) == default.polarity_scores(s)


def test_core_imports_are_pyodide_safe():
    """nltk_core must use only the standard library and nltk (no numpy/sklearn/spaCy/net)."""
    tree = ast.parse((ROOT / "nlp" / "nltk_core.py").read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    allowed = {"__future__", "collections", "nltk", "os", "re", "statistics", "typing",
               "unicodedata"}
    assert mods <= allowed, mods - allowed
    src = (ROOT / "nlp" / "nltk_core.py").read_text(encoding="utf-8")
    assert "nltk.download" not in src.replace("``nltk.download``", "")
    assert "open(" not in src.replace("ptr.open(", "")


# ---------------------------------------------------------------- normalisation


def test_normalize_text_quotes_dashes_whitespace_and_soft_hyphen():
    raw = "ChatGPT‑based tutors didn’t   help­ students “much”."
    assert core.normalize_text(raw) == 'ChatGPT-based tutors didn\'t help students "much".'


def test_normalize_text_strips_trailing_copyright_but_keeps_copyright_topic():
    assert core.normalize_text(
        "Tutors helped. © 2024 Elsevier Ltd. All rights reserved.") == "Tutors helped."
    topic = "Copyright law and AI tools were studied. Results were mixed."
    assert core.normalize_text(topic) == topic


def test_normalize_text_keeps_negations_and_hedges():
    s = "It may not improve outcomes; no gains were seen."
    assert core.normalize_text(s) == s
    assert core.normalize_text(None) == ""  # type: ignore[arg-type]


# ---------------------------------------------------------------- sentences and tokens

ABBR_TEXT = ("Large language models, e.g. ChatGPT, were used in K-12 settings. "
             "Smith et al. 2023 reported gains vs. baseline. Tools, i.e. chatbots, "
             "were common. AI-based tutors didn't help.")


def test_split_sentences_does_not_split_after_et_al_eg_ie():
    spans = core.split_sentences(ABBR_TEXT)
    sents = [ABBR_TEXT[s:e] for s, e in spans]
    assert sents == [
        "Large language models, e.g. ChatGPT, were used in K-12 settings.",
        "Smith et al. 2023 reported gains vs. baseline.",
        "Tools, i.e. chatbots, were common.",
        "AI-based tutors didn't help.",
    ]


def test_abbreviation_patch_is_what_prevents_the_split():
    """Regression guard: the stock English Punkt parameters split after 'et al.'."""
    from nltk.tokenize.punkt import PunktSentenceTokenizer, load_punkt_params

    stock = PunktSentenceTokenizer()
    stock._params = load_punkt_params(core._find(
        "tokenizers/punkt_tab.zip/punkt_tab/english/", "tokenizers/punkt_tab/english/"))
    assert "al" not in stock._params.abbrev_types
    assert len(stock.tokenize(ABBR_TEXT)) > 4
    assert {"al", "e.g", "i.e", "etc"} <= core._punkt()._params.abbrev_types


def test_split_sentences_etc_and_offsets():
    text = "We used tools etc. The results were mixed."
    spans = core.split_sentences(text)
    assert [text[s:e] for s, e in spans] == ["We used tools etc.",
                                            "The results were mixed."]
    assert all(isinstance(s, int) and isinstance(e, int) for s, e in spans)
    assert core.split_sentences("") == [] and core.split_sentences("   ") == []


def test_tokenize_keeps_negation_and_splits_final_period_per_sentence():
    toks = core.tokenize("It cannot work. AI-based tutors didn't help.")
    assert toks == ["It", "can", "not", "work", ".", "AI-based", "tutors", "did", "n't",
                    "help", "."]


def test_content_tokens_keep_negators_and_drop_stop_and_domain_words():
    toks = core.tokenize("The study did not find no evidence against using ChatGPT, "
                         "nor AI-based tutors.")
    assert core.content_tokens(toks) == ["not", "find", "no", "evidence", "against",
                                         "chatgpt", "nor", "ai-based", "tutors"]


def test_content_stoplist_composition():
    stop = core.content_stoplist()
    nltk_sw = core.nltk_stopwords()
    assert len(nltk_sw) == 198
    assert {"not", "no", "nor", "against"} <= nltk_sw
    assert not ({"not", "no", "nor", "against", "never", "without"} & stop)
    assert {"study", "results", "the", "and"} <= stop
    assert not ({"may", "might", "could", "suggest"} & stop)


def test_content_tokens_query_terms_only_excluded_on_request():
    toks = core.tokenize("Artificial intelligence in education supports AI tutors.")
    assert "intelligence" in core.content_tokens(toks)
    assert core.content_tokens(toks, exclude_query_terms=True) == ["supports", "tutors"]


# ---------------------------------------------------------------- VADER tone


@pytest.mark.parametrize("sentence,compound,label", [
    ("The intervention significantly improved outcomes.", 0.4767, "evaluative_positive"),
    ("No significant differences were found.", -0.1027, "evaluative_negative"),
    ("This study examines the use of large language models in higher education.", 0.0,
     "neutral_descriptive"),
    ("The chatbot reduced cheating.", -0.5574, "evaluative_negative"),
    ("The intervention did not significantly improve outcomes.", -0.3412,
     "evaluative_negative"),
])
def test_sentence_tone_known_values_and_labels(sentence, compound, label):
    t = core.sentence_tone(sentence)
    assert set(t) == {"compound", "pos", "neg", "neu", "label"}
    assert t["compound"] == compound
    assert t["label"] == label


def test_tone_label_thresholds_are_inclusive_at_005():
    assert core.tone_label(0.05) == "evaluative_positive"
    assert core.tone_label(-0.05) == "evaluative_negative"
    assert core.tone_label(0.0499) == "neutral_descriptive"
    assert core.tone_label(-0.0499) == "neutral_descriptive"


# ---------------------------------------------------------------- hedging / negation


def _cues(items):
    return [c["cue"] for c in items]


def test_no_significant_difference_is_negated_with_comma_and_but_scope_end():
    s = "No significant difference was found, but engagement increased."
    r = core.hedge_negation(s)
    assert r["negated"] is True
    neg = r["negations"][0]
    assert neg["cue"] == "no" and neg["text"] == "No"
    assert neg["scope"] == ["significant", "difference", "was", "found"]
    assert s[neg["start"]:neg["end"]] == "No"
    assert s[neg["start"]:neg["scope_end"]] == "No significant difference was found"


def test_may_improve_is_hedged_with_offsets():
    s = "AI tutors may improve writing to some extent."
    r = core.hedge_negation(s)
    assert r["hedged"] is True and r["negated"] is False
    assert _cues(r["hedges"]) == ["may", "to some extent"]
    for c in r["hedges"]:
        assert s[c["start"]:c["end"]] == c["text"]


def test_not_only_is_not_negation_but_contracted_negation_is():
    r = core.hedge_negation("Not only did the tool help, it didn't harm learning.")
    assert [(n["cue"], n["scope"]) for n in r["negations"]] == [("n't", ["harm", "learning"])]


def test_month_may_and_noun_potential_are_not_hedges():
    assert core.hedge_negation("In May 2023 we explored the potential of AI.")["hedged"] is False
    r = core.hedge_negation("We report a potential benefit.")
    assert _cues(r["hedges"]) == ["potential"]


def test_boosters_show_requires_finding_context():
    assert _cues(core.hedge_negation("Results show that feedback helps.")["boosters"]) == ["show"]
    assert core.hedge_negation("We show how the tool works.")["boosters"] == []
    assert _cues(core.hedge_negation("The findings clearly demonstrated gains.")["boosters"]) \
        == ["clearly", "demonstrate"]


def test_as_suggested_by_is_not_a_hedge_but_results_suggest_is():
    assert core.hedge_negation("As suggested by prior work, we used surveys.")["hedged"] is False
    assert _cues(core.hedge_negation("Results suggest modest gains.")["hedges"]) == ["suggest"]


def test_hedge_negation_keys_and_empty_sentence():
    r = core.hedge_negation("")
    assert r == {"hedges": [], "boosters": [], "negations": [], "hedged": False,
                 "negated": False}


# ---------------------------------------------------------------- lexical diversity


def test_lexical_diversity_known_values_on_toy_text():
    toks = "a b c a b c d e f g".split()
    ld = core.lexical_diversity(toks)
    assert ld["n_tokens"] == 10 and ld["n_types"] == 7
    assert ld["ttr"] == 0.7
    assert ld["mattr"] == 0.7 and ld["mattr_is_ttr"] is True  # fewer tokens than window
    assert ld["mtld"] == 10.0
    assert ld["comparable"] is False
    assert core.lexical_diversity(toks, window=5)["mattr"] == 0.8333


def test_mtld_known_values_and_undefined_case():
    assert core.lexical_diversity("a a a a".split())["mtld"] == 2.0
    assert core.lexical_diversity("a b a b c".split())["mtld"] == 5.0
    # all-unique tokens: no factor closes, partial factor is 0 -> undefined
    assert core.lexical_diversity("a b c d e".split())["mtld"] is None


def test_mattr_matches_brute_force_on_long_text():
    toks = [f"w{(i * 7) % 23}" for i in range(250)]
    w = 50
    brute = sum(len(set(toks[i:i + w])) / w for i in range(len(toks) - w + 1)) \
        / (len(toks) - w + 1)
    ld = core.lexical_diversity(toks)
    assert ld["mattr"] == round(brute, 4) and ld["mattr_is_ttr"] is False
    assert ld["comparable"] is True


def test_lexical_diversity_empty():
    ld = core.lexical_diversity([])
    assert ld["ttr"] is None and ld["mattr"] is None and ld["mtld"] is None
    assert ld["n_tokens"] == 0


# ---------------------------------------------------------------- analyze_text

DOC = ("This study examines ChatGPT feedback in higher education. Results suggest that "
       "ChatGPT feedback may improve writing. No significant differences were found in "
       "motivation, but engagement increased. The intervention significantly improved "
       "outcomes. Concerns about privacy remain.")

TOP_KEYS = {"text", "sentence_source", "counts", "top_terms", "bigrams", "lexical_diversity",
            "sentences", "measures", "boosters", "tone", "caveats", "meta"}
ROW_KEYS = {"start", "end", "tone", "hedged", "negated", "boosted", "hedges", "boosters",
            "negations"}


def test_analyze_text_keys_and_measures():
    r = core.analyze_text(DOC)
    assert set(r) == TOP_KEYS
    assert set(r["measures"]) == {"positive_evaluative", "negative_evaluative",
                                  "neutral_descriptive", "hedging", "negation"}
    for m in r["measures"].values():
        assert {"label", "n_sentences", "share", "definition"} <= set(m)
    assert r["counts"]["n_sentences"] == 5
    assert all(set(row) == ROW_KEYS for row in r["sentences"])
    tone_n = sum(r["measures"][k]["n_sentences"] for k in
                 ("positive_evaluative", "negative_evaluative", "neutral_descriptive"))
    assert tone_n == 5
    assert r["measures"]["hedging"]["n_sentences"] == 1
    assert r["measures"]["hedging"]["share"] == 0.2
    assert r["measures"]["negation"]["n_sentences"] == 1
    assert r["boosters"]["n_sentences"] == 1
    assert r["sentence_source"] == "nltk_punkt"


def test_analyze_text_caveats_label_vader_exploratory():
    r = core.analyze_text(DOC)
    joined = " ".join(r["caveats"]).lower()
    assert "exploratory" in joined and "not evidence" in joined
    assert "sentence-level" in joined
    assert "exploratory" in r["measures"]["positive_evaluative"]["label"].lower()


def test_analyze_text_offsets_index_returned_text():
    r = core.analyze_text("Tools—like ChatGPT—may help. They didn’t harm.")
    text = r["text"]
    assert text == "Tools-like ChatGPT-may help. They didn't harm."
    for row in r["sentences"]:
        assert text[row["start"]:row["end"]].strip()
        for c in row["hedges"] + row["boosters"] + row["negations"]:
            assert text[c["start"]:c["end"]] == c["text"]


def test_analyze_text_top_terms_and_bigrams():
    r = core.analyze_text(DOC)
    top = {t["term"]: t for t in r["top_terms"]}
    assert top["chatgpt"]["count"] == 2 and top["feedback"]["count"] == 2
    n_words = r["counts"]["n_word_tokens"]
    assert top["chatgpt"]["per_1k"] == round(2000 / n_words, 4)
    assert {"ngram": ["chatgpt", "feedback"], "count": 2} in r["bigrams"]
    assert "study" not in top and "the" not in top


def test_analyze_text_with_provided_sentences_uses_text_as_is():
    text = "A  first one.  A second   one."
    r = core.analyze_text(text, sentences=[[0, 13], [15, 30]])
    assert r["text"] == text and r["sentence_source"] == "provided"
    assert [(s["start"], s["end"]) for s in r["sentences"]] == [(0, 13), (15, 30)]
    with pytest.raises(ValueError):
        core.analyze_text(text, sentences=[[0, 13], [10, 30]])


def test_analyze_text_empty_text():
    r = core.analyze_text("")
    assert r["counts"]["n_sentences"] == 0
    assert r["measures"]["hedging"]["share"] is None
    assert r["tone"]["mean_compound"] is None


def test_analyze_text_is_deterministic_and_json_serialisable():
    a = json.dumps(core.analyze_text(DOC), sort_keys=True, allow_nan=False)
    b = json.dumps(core.analyze_text(DOC), sort_keys=True, allow_nan=False)
    assert a == b


# ---------------------------------------------------------------- lexicon files


@pytest.mark.parametrize("name", sorted(core.LEXICONS))
def test_lexicon_json_files_match_embedded_constants(name):
    path = ROOT / "nlp" / "lexicons" / f"{name}.json"
    assert json.loads(path.read_text(encoding="utf-8")) == core.LEXICONS[name]


def test_lexicons_carry_version_and_source_note():
    for lex in core.LEXICONS.values():
        assert lex["version"] and lex["source_note"]
    assert "not Hyland's published inventory".lower() in HEDGE_NOTE_LOWER


HEDGE_NOTE_LOWER = core.HEDGES["source_note"].lower()


# ---------------------------------------------------------------- live_result schema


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


@pytest.mark.parametrize("text", [DOC, "", "Short.", ABBR_TEXT * 8])
def test_to_live_result_validates_against_architect_schema(text):
    live = core.to_live_result(core.analyze_text(text))
    errors = sorted(_validator("live_result.schema.json").iter_errors(live), key=str)
    assert not errors, [e.message for e in errors[:5]]
    assert "text" not in live
    assert live["parity_note"] == core.PARITY_NOTE


def test_to_live_result_values_follow_analyze_text():
    full = core.analyze_text(DOC)
    live = core.to_live_result(full)
    assert [s["tone"] for s in live["sentences"]] == \
        [r["tone"]["compound"] for r in full["sentences"]]
    assert live["tone"]["share_pos"] == full["measures"]["positive_evaluative"]["share"]
    assert live["tokens"]["mattr"] is None          # DOC is shorter than the 50-token window
    assert live["hedge_lexicon_version"] == "eduintel-hedges-1.0.0"


# ---------------------------------------------------------------- Phase 10: offset-preserving fold


def test_fold_chars_keeps_length_and_maps_dashes_and_quotes():
    raw = "didn’t ‘x’ “y” a–b c—d e−f g′"
    folded = core.fold_chars(raw)
    assert len(folded) == len(raw)
    assert folded == "didn't 'x' \"y\" a-b c-d e-f g'"


def test_curly_apostrophe_negation_found_on_unnormalised_corpus_text():
    # Regression (Phase 10 cross-review): build-time text is not normalised (spaCy offsets
    # index the raw abstract), and word_tokenize split "didn’t" into didn / ’ / t, so the
    # negation cue was lost at build time but found in the browser.
    sent = "The chatbot didn’t improve writing scores."
    hn = core.hedge_negation(sent)
    assert [c["cue"] for c in hn["negations"]] == ["n't"]
    c = hn["negations"][0]
    assert sent[c["start"]:c["end"]] == "n’t"          # offsets index the ORIGINAL text
    assert core.sentence_tone(sent) == core.sentence_tone("The chatbot didn't improve writing scores.")


def test_build_path_equals_browser_path_when_sentences_are_shared():
    # Same sentence offsets, raw (build) vs normalised (browser) text of equal length:
    # tokens, tone and cues must agree.
    raw = "Students didn’t use the tool. Results may suggest pre–post gains."
    norm = core.normalize_text(raw)
    assert len(norm) == len(raw)
    spans = core.split_sentences(norm)
    a = core.analyze_text(raw, spans)
    b = core.analyze_text(norm, spans)
    for k in ("counts", "top_terms", "lexical_diversity", "measures", "tone"):
        assert a[k] == b[k], k
    assert [(r["tone"], r["hedged"], r["negated"]) for r in a["sentences"]] == \
        [(r["tone"], r["hedged"], r["negated"]) for r in b["sentences"]]
