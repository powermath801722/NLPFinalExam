"""Deterministic JSON writing, ADR-0001 envelopes, schema validation and the abstract display policy.

Everything here is pure and offline. ``canonical_json`` sorts keys and uses fixed separators so
two builds of one snapshot produce byte-identical files. Validation uses the schemas in
``schemas/`` with a ``referencing`` registry keyed by ``$id`` (no network).
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Mapping, Sequence

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas"
PIPELINE_VERSION = "1.0.0"
RECORDS_PER_SHARD = 50
TOTAL_DATA_BUDGET = 25_000_000
RESTRICTED_WORD_BUDGET = 100
MAX_FILE_BYTES = 10_000_000
GENERATED_BY = ("NLTK", "spaCy", "rule-based classifier", "scikit-learn", "source metadata",
                "curated specification", "benchmark scoring")


class BuildError(RuntimeError):
    """A build failure that must stop the build with a clear message."""


def canonical_json(obj: Any) -> bytes:
    """UTF-8 JSON with sorted keys, compact separators, no NaN (raises on NaN/Infinity)."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class SchemaSet:
    """All schemas of ``schemas/`` plus a validator per name."""

    def __init__(self, schema_dir: Path = SCHEMA_DIR) -> None:
        self.schemas: dict[str, dict[str, Any]] = {}
        for p in sorted(schema_dir.glob("*.schema.json")):
            self.schemas[p.name.removesuffix(".schema.json")] = json.loads(p.read_text(encoding="utf-8"))
        self.registry = Registry().with_resources(
            [(s["$id"], Resource.from_contents(s, default_specification=DRAFT202012))
             for s in self.schemas.values()])
        self._validators: dict[str, Draft202012Validator] = {}

    def version(self, name: str) -> str:
        return self.schemas[name]["x-eduintel"]["schema_version"]

    def budget(self, name: str) -> int:
        return int(self.schemas[name]["x-eduintel"]["budget_bytes"])

    def errors(self, name: str, instance: Any, limit: int = 12) -> list[str]:
        v = self._validators.get(name)
        if v is None:
            v = self._validators[name] = Draft202012Validator(self.schemas[name], registry=self.registry)
        out = []
        for e in v.iter_errors(instance):
            out.append(f"/{'/'.join(map(str, e.absolute_path))}: {e.message[:200]}")
            if len(out) >= limit:
                break
        return out


@dataclass(frozen=True)
class Provenance:
    snapshot: str
    snapshot_date: str
    corpus_sha256: str
    pipeline_version: str = PIPELINE_VERSION
    sources: tuple[str, ...] = ("OpenAlex (CC0 metadata)", "ERIC (IES)")

    def block(self, generated_by: Sequence[str]) -> dict[str, Any]:
        return {"snapshot": self.snapshot, "snapshot_date": self.snapshot_date,
                "corpus_sha256": self.corpus_sha256, "pipeline_version": self.pipeline_version,
                "sources": list(self.sources), "generated_by": list(generated_by)}


def envelope(schemas: SchemaSet, name: str, data: Any, prov: Provenance,
             generated_by: Sequence[str]) -> dict[str, Any]:
    return {"schema": f"eduintel/{name}", "schema_version": schemas.version(name),
            "provenance": prov.block(generated_by), "data": data}


# --------------------------------------------------------------------------------------
# Abstract display policy (licences.json: 100 whitespace-delimited words for restricted tier)
# --------------------------------------------------------------------------------------

@dataclass
class Segment:
    """A kept stretch of the original abstract: original [start, end) shown at ``new_start``."""

    start: int
    end: int
    new_start: int


@dataclass
class Display:
    """What is shown for one abstract and how original offsets map onto it."""

    text: str
    is_excerpt: bool
    segments: list[Segment]
    kept_sentences: frozenset[int]

    def rebase(self, start: int, end: int) -> tuple[int, int] | None:
        """Map an original span onto the displayed text, or ``None`` if not fully displayed."""
        for s in self.segments:
            if s.start <= start and end <= s.end:
                return start - s.start + s.new_start, end - s.start + s.new_start
        return None


def full_display(text: str, n_sentences: int) -> Display:
    return Display(text, False, [Segment(0, len(text), 0)], frozenset(range(n_sentences)))


WINDOW_WORDS = 25


def norm_words(text: str) -> list[str]:
    """Lower-cased, whitespace-collapsed words (the normalisation of ``tests/integration/test_licensing.py``)."""
    return re.sub(r"\s+", " ", text.lower()).strip().split(" ")


def shingles(text: str, n: int = WINDOW_WORDS) -> set[str]:
    """All runs of ``n`` consecutive normalised words of ``text``."""
    w = norm_words(text)
    return {" ".join(w[i:i + n]) for i in range(max(len(w) - n + 1, 0))}


def has_shared_run(text: str, shared: Collection[str], n: int = WINDOW_WORDS) -> bool:
    if not shared:
        return False
    w = norm_words(text)
    return any(" ".join(w[i:i + n]) in shared for i in range(max(len(w) - n + 1, 0)))


def shared_runs(abstracts: Mapping[str, str], n: int = WINDOW_WORDS) -> frozenset[str]:
    """``n``-word runs that occur in at least two different abstracts (order-independent)."""
    seen: dict[str, str] = {}
    shared: set[str] = set()
    for rid in sorted(abstracts):
        for sh in shingles(abstracts[rid], n):
            other = seen.setdefault(sh, rid)
            if other != rid:
                shared.add(sh)
    return frozenset(shared)


def open_twins_of_restricted(restricted: Mapping[str, str], open_tier: Mapping[str, str],
                             n: int = WINDOW_WORDS) -> set[str]:
    """Open-tier record ids whose abstract shares an ``n``-word run with a restricted abstract.

    Identical wording in two works means the rights are unclear for at least one of them, and
    ``licences.json`` says "when unsure, restricted": such open-tier records are displayed as
    restricted excerpts (see ``pipeline.build``). Order-independent.
    """
    runs: set[str] = set()
    for rid in sorted(restricted):
        runs |= shingles(restricted[rid], n)
    return {rid for rid in sorted(open_tier) if shingles(open_tier[rid], n) & runs}


def build_excerpt(text: str, sentences: Sequence[Sequence[int]], priority: Sequence[int],
                  budget: int = RESTRICTED_WORD_BUDGET, *, shared: Collection[str] = frozenset(),
                  forced: Collection[int] = ()) -> Display:
    """Whole-sentence excerpt of at most ``budget`` whitespace-delimited words.

    ``priority[i]`` is the rank of sentence ``i`` (lower is chosen first; ties by position).
    ``forced`` sentences are chosen first (their rank is -1) when they fit the budget. Chosen
    sentences are shown in original order, joined by `` ... `` where sentences were skipped and
    ended by a trailing ellipsis if the abstract continues; ellipses count as words. If no
    whole sentence fits, the first-ranked sentence is truncated at a word boundary.

    ``shared`` holds 25-word runs that also occur in another restricted abstract. The excerpt
    never shows such a run: sentences containing one (alone or across two adjacent chosen
    sentences) are banned and others are chosen instead. The rule depends only on the text, so
    it is symmetric between the records that share a run.
    """
    n = len(sentences)
    pr = [-1 if i in set(forced) else priority[i] for i in range(n)]
    order = sorted(range(n), key=lambda i: (pr[i], i))
    words = [len(text[s:e].split()) for s, e in sentences]
    banned = {i for i, (s, e) in enumerate(sentences) if has_shared_run(text[s:e], shared)}

    def cost(chosen: set[int]) -> int:
        idx = sorted(chosen)
        c = sum(words[i] for i in idx)
        gaps = sum(1 for a, b in zip(idx, idx[1:]) if b != a + 1) + (1 if idx and idx[0] != 0 else 0)
        trailing = 1 if idx and idx[-1] != n - 1 else 0
        return c + gaps + trailing

    def select() -> set[int]:
        chosen: set[int] = set()
        for i in order:
            if i not in banned and words[i] > 0 and cost(chosen | {i}) <= budget:
                chosen.add(i)
        return chosen

    while True:
        chosen = select()
        bad = None
        if shared:
            idx = sorted(chosen)
            for a, b in zip(idx, idx[1:]):
                if b == a + 1 and has_shared_run(text[sentences[a][0]:sentences[b][1]], shared):
                    bad = max((a, b), key=lambda i: (pr[i], i))
                    break
        if bad is None:
            break
        banned.add(bad)
    segments: list[Segment] = []
    parts: list[str] = []
    pos = 0
    kept: set[int] = set()
    if chosen:
        idx = sorted(chosen)
        for k, i in enumerate(idx):
            s, e = sentences[i]
            if (k == 0 and i != 0) or (k > 0 and idx[k - 1] != i - 1):
                parts.append("\u2026")
                pos += 2
            segments.append(Segment(s, e, pos))
            parts.append(text[s:e])
            pos += (e - s) + 1
            kept.add(i)
        if idx[-1] != n - 1:
            parts.append("\u2026")
        shown = " ".join(parts)
    else:
        usable = [i for i in order if words[i] > 0] or order
        s, e = sentences[usable[0]]
        limit = budget - 1
        while True:
            toks = list(re.finditer(r"\S+", text[s:e]))[:limit]
            cut_end = s + toks[-1].end()
            if not has_shared_run(text[s:cut_end], shared) or limit <= 1:
                break
            limit = min(limit - 1, WINDOW_WORDS - 1)
        segments.append(Segment(s, cut_end, 0))
        shown = text[s:cut_end] + " \u2026"
    assert len(shown.split()) <= budget, "excerpt exceeds the display budget"
    return Display(shown, True, segments, frozenset(kept))
