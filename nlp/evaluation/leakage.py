"""Leakage check: does benchmark abstract text appear in rule, pattern or lexicon files?

A leak is any run of ``n`` (default 12) consecutive word tokens shared by a
benchmark abstract and a rule file. Tokens are ``\\w+`` runs (Unicode),
lower-cased; JSON files are checked on their decoded string values (so
``\\u2019`` escapes cannot hide a match), concatenated in document order.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, Mapping

_WORD = re.compile(r"\w+", re.UNICODE)
DEFAULT_N = 12

# Files that encode rules, patterns or lexicons (ADR-0004), relative to the repo root.
RULE_FILE_GLOBS: tuple[str, ...] = (
    "nlp/patterns/*.jsonl",
    "nlp/lexicons/*.json",
    "data/metadata/*_rules.json",
    "data/metadata/claim_cues.json",
    "data/metadata/taxonomy.json",
)


def words(text: str) -> list[str]:
    """Lower-cased ``\\w+`` tokens."""
    return [w.lower() for w in _WORD.findall(text)]


def ngrams(tokens: list[str], n: int = DEFAULT_N) -> set[tuple[str, ...]]:
    """All contiguous n-grams (empty when the text is shorter than n)."""
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def _strings(obj: object) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, Mapping):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def file_text(path: str | Path) -> str:
    """Searchable text of a rule file: decoded JSON / JSONL strings, else raw text."""
    raw = Path(path).read_text(encoding="utf-8")
    p = str(path)
    try:
        if p.endswith(".jsonl"):
            parts = [s for line in raw.splitlines() if line.strip()
                     for s in _strings(json.loads(line))]
            return "\n".join(parts)
        if p.endswith(".json"):
            return "\n".join(_strings(json.loads(raw)))
    except json.JSONDecodeError:
        pass  # malformed files are still checked on their raw text
    return raw


def rule_files(repo_root: str | Path, globs: Iterable[str] = RULE_FILE_GLOBS) -> list[Path]:
    """Existing rule/pattern/lexicon files under ``repo_root`` (sorted, unique)."""
    root = Path(repo_root)
    return sorted({p for g in globs for p in root.glob(g) if p.is_file()})


def find_overlaps(benchmark_texts: Mapping[str, str], files: Iterable[str | Path],
                  n: int = DEFAULT_N) -> list[dict]:
    """Return one finding per (file, record) with a shared n-gram.

    Each finding: ``{"file", "record_id", "n_shared", "example"}`` where
    ``example`` is the first shared n-gram (sorted) joined by spaces.
    """
    bench = {rid: ngrams(words(t), n) for rid, t in sorted(benchmark_texts.items()) if t}
    findings = []
    for f in sorted(Path(x) for x in files):
        grams = ngrams(words(file_text(f)), n)
        if not grams:
            continue
        for rid, bg in bench.items():
            shared = bg & grams
            if shared:
                findings.append({"file": f.as_posix(), "record_id": rid,
                                 "n_shared": len(shared), "example": " ".join(min(shared))})
    return findings
