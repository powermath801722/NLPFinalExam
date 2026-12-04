"""Per-record analysis: spaCy layer, NLTK layer and the rule-based classifiers.

One pass over the corpus. spaCy owns sentence boundaries (ADR-0002); the classifiers consume the
same tokens and offsets, and NLTK consumes the offsets. Nothing here touches the network.
Titles are analysed with a light pipeline (tagger, lemmatizer; no parser, NER or ruler).

The ``nlp.pipe`` loop is the public ``spacy_layer.doc_to_record`` applied to each Doc, i.e. the
same serialisation as ``spacy_layer.process_records`` (tests assert the two are equal), with the
Doc kept just long enough to build the token view the classifiers need.
"""

from __future__ import annotations

import time
from typing import Any, Mapping, Sequence

from nlp import nltk_layer, spacy_layer
from nlp.classification.claims import ClaimAnalyzer
from nlp.classification.common import (Lemmatizer, TextDoc, load_spec, textdoc_from_spacy)
from nlp.classification.populations import PopulationDetector
from nlp.classification.study_design import DesignClassifier
from nlp.classification.taxonomy import TaxonomyClassifier

LIGHT_DISABLE = ["parser", "ner", "entity_ruler", "eduintel_ambiguity_gate"]


class Analyzer:
    """Holds the compiled classifiers and runs them over records."""

    def __init__(self, nlp: Any) -> None:
        self.nlp = nlp
        self.dep_matcher = spacy_layer._dep_matcher_for(nlp)
        self.kinds = spacy_layer.load_entity_kinds()

        def light(text: str) -> Any:
            with nlp.select_pipes(disable=LIGHT_DISABLE):
                return nlp(text)

        self.light = light
        self.taxonomy = TaxonomyClassifier(load_spec("taxonomy"), Lemmatizer(light))
        self.design = DesignClassifier(load_spec("design_rules"))
        self.claims = ClaimAnalyzer(load_spec("claim_cues"), load_spec("design_rules"))
        self.populations = PopulationDetector(load_spec("gap_matrix_spec"))

    def title_doc(self, title: str) -> TextDoc | None:
        if not title or not title.strip():
            return None
        return textdoc_from_spacy(self.light(title), [[0, len(title)]])

    def classify_one(self, rec: Mapping[str, Any], out: Mapping[str, Any], td: TextDoc | None,
                     title_td: TextDoc | None) -> dict[str, Any]:
        """Run every classifier for one record; ``td`` is None when there is no abstract."""
        rid = rec["record_id"]
        title = rec.get("title") or ""
        tax = self.taxonomy.classify(title_td, td)
        ss = self.design.extract_sample_sizes(td) if td else []
        design = self.design.classify(title or None, td, sample_matches=ss)
        claims = self.claims.analyze_record(td, design=design, outcome_ents=out["ents"],
                                            sample_matches=ss) if td else None
        roles = [s["role"] for s in claims["sentences"]] if claims else []
        pops = self.populations.detect_record(title, td, roles)
        nl = nltk_layer.record_nlp(rid, rec["abstract"], out["sentences"]) if td else None
        return {"rec": dict(rec), "out": out, "td": td, "tax": tax, "design": design, "ss": ss,
                "claims": claims, "pops": pops, "nltk": nl}


def analyze_corpus(records: Sequence[Mapping[str, Any]], nlp: Any, *, n_process: int = 2,
                   batch_size: int = 64) -> tuple[list[dict[str, Any]], dict[str, float]]:
    """Analyse all records in input order; returns bundles and stage timings in seconds."""
    an = Analyzer(nlp)
    timings: dict[str, float] = {}
    t0 = time.perf_counter()
    texts = [(r["abstract"] if isinstance(r.get("abstract"), str) and r["abstract"].strip() else "", i)
             for i, r in enumerate(records)]
    bundles: list[dict[str, Any] | None] = [None] * len(records)
    outs: list[dict[str, Any]] = [None] * len(records)  # type: ignore[list-item]
    tds: list[TextDoc | None] = [None] * len(records)
    for doc, i in nlp.pipe(texts, as_tuples=True, batch_size=batch_size, n_process=n_process):
        r = records[i]
        if not texts[i][0]:
            outs[i] = spacy_layer._empty_output(r["record_id"])
            continue
        outs[i] = spacy_layer.doc_to_record(doc, r["record_id"], dep_matcher=an.dep_matcher, kinds=an.kinds)
        tds[i] = textdoc_from_spacy(doc, outs[i]["sentences"])
    timings["spacy"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    title_tds = list(an.light_titles([r.get("title") or "" for r in records])) if hasattr(an, "light_titles") else None
    for i, r in enumerate(records):
        ttd = an.title_doc(r.get("title") or "")
        bundles[i] = an.classify_one(r, outs[i], tds[i], ttd)
    timings["classify_and_nltk"] = time.perf_counter() - t1
    return [b for b in bundles if b is not None], timings
