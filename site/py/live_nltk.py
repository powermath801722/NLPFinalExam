"""EDUINTEL browser wrapper: runs inside Pyodide in the module worker.

Thin by design (ADR-0004): all analysis lives in ``nltk_core`` (a generated copy of
``nlp/nltk_core.py``). This file only points NLTK at the mounted data, calls the core and
serialises the result. No network access, no ``nltk.download``.

``analyze(text)`` returns a JSON string::

    {"computed": "in your browser (Pyodide)",
     "env": {"python": ..., "nltk": ..., "pyodide": ...},
     "result": <nltk_core.to_live_result(...), schemas/live_result.schema.json>}

``result`` is kept schema-clean (the schema forbids extra keys); ``computed`` and ``env``
travel next to it.
"""

import json
import sys

import nltk_core

MAX_CHARS = 20_000
COMPUTED = "in your browser (Pyodide)"

nltk_core.configure_nltk_data("/nltk_data")


def _pyodide_version() -> str | None:
    try:
        import pyodide_js  # type: ignore[import-not-found]

        return str(pyodide_js.version)
    except Exception:  # not running in Pyodide (native test)
        return None


def analyze(text: str) -> str:
    """Analyse ``text`` with the shared NLTK core and return a JSON string."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Please enter some text to analyse.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"Text is {len(text):,} characters; the limit is {MAX_CHARS:,}.")
    result = nltk_core.to_live_result(nltk_core.analyze_text(text))
    return json.dumps({
        "computed": COMPUTED,
        "env": {"python": sys.version.split()[0], "nltk": nltk_core.nltk.__version__,
                "pyodide": _pyodide_version()},
        "result": result,
    }, ensure_ascii=False)
