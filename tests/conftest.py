"""Shared pytest fixtures: one spaCy pipeline per session (loading it per test is slow)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def pipeline_nlp():
    """The project spaCy pipeline (en_core_web_sm 3.8.0 + EntityRuler), loaded once."""
    from nlp import spacy_layer

    return spacy_layer.get_nlp()


@pytest.fixture(scope="session")
def lemmatizer(pipeline_nlp):
    from nlp.classification.common import Lemmatizer

    def process(text: str):
        with pipeline_nlp.select_pipes(disable=["parser", "ner", "entity_ruler", "eduintel_ambiguity_gate"]):
            return pipeline_nlp(text)

    return Lemmatizer(process)
