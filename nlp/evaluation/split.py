"""Deterministic dev / benchmark split and stratified sampling (ADR-0004).

Split rule (fixed before any rule tuning):

* ``bucket = int(sha256(canonical_id(record_id).encode("utf-8")).hexdigest(), 16) % 10``
  where ``canonical_id`` strips an ``ERIC:`` prefix (so ``ERIC:EJ1`` and ``EJ1`` agree)
* buckets 6, 7, 8, 9 -> benchmark-eligible (about 40% of records);
  buckets 0-5 -> development split (about 60%).

The split depends only on ``record_id``, so it is stable across snapshots,
machines and Python hash seeds. A record never moves between splits.

Sampling draws from one split only, stratified by publication-year band and
source, with proportional (largest-remainder) allocation and a seeded
``random.Random`` per stratum. ``freeze`` writes the frozen id list with the
seed, the snapshot sha256 and the sha256 of the sorted id list.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Mapping, Sequence

BENCHMARK_BUCKETS: frozenset[int] = frozenset({6, 7, 8, 9})
SPLIT_RULE = ("bucket = int(sha256(canonical_id(record_id)).hexdigest(), 16) % 10, where canonical_id "
              "strips an 'ERIC:' prefix; benchmark if bucket in {6,7,8,9}, else dev")
YEAR_BAND_STRATUM = "publication_year band"
DEFAULT_STRATA: tuple[str, ...] = (YEAR_BAND_STRATUM, "source")

# Year bands over the ADR-0003 window 2015-2026. 2023 starts the band after the
# public release of ChatGPT (30 Nov 2022), the main discontinuity in this literature.
YEAR_BANDS: tuple[tuple[str, int, int], ...] = (
    ("2015-2018", 2015, 2018),
    ("2019-2022", 2019, 2022),
    ("2023-2026", 2023, 2026),
)


ERIC_PREFIX = "ERIC:"


def canonical_id(record_id: str) -> str:
    """Record id without the ``ERIC:`` prefix (``ERIC:EJ123`` -> ``EJ123``; ``W1`` unchanged).

    The snapshot of 2026-12-04 uses ``ERIC:ED...`` while ``schemas/_envelope.schema.json``
    requires the native ``ED.../EJ...`` form. Hashing the canonical form keeps
    the split identical under either convention.
    """
    if not isinstance(record_id, str) or not record_id:
        raise ValueError(f"record_id must be a non-empty string, got {record_id!r}")
    return record_id[len(ERIC_PREFIX):] if record_id.startswith(ERIC_PREFIX) else record_id


def hash_bucket(record_id: str) -> int:
    """Return the 0-9 bucket: sha256 of the UTF-8 bytes of ``canonical_id(record_id)``, mod 10."""
    return int(hashlib.sha256(canonical_id(record_id).encode("utf-8")).hexdigest(), 16) % 10


def split_of(record_id: str) -> str:
    """``"benchmark"`` if the record is benchmark-eligible, else ``"dev"``."""
    return "benchmark" if hash_bucket(record_id) in BENCHMARK_BUCKETS else "dev"


def is_benchmark_eligible(record_id: str) -> bool:
    """True when ``record_id`` hashes into buckets 6-9."""
    return split_of(record_id) == "benchmark"


def partition(records: Iterable[Mapping]) -> dict[str, list[str]]:
    """Split record ids into ``{"dev": [...], "benchmark": [...]}`` (each sorted)."""
    out: dict[str, list[str]] = {"benchmark": [], "dev": []}
    for r in records:
        out[split_of(r["record_id"])].append(r["record_id"])
    return {k: sorted(v) for k, v in out.items()}


def year_band(year: object) -> str:
    """Map a publication year to its band label; ``"unknown"`` / ``"out_of_window"`` otherwise."""
    try:
        y = int(year)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "unknown"
    for label, lo, hi in YEAR_BANDS:
        if lo <= y <= hi:
            return label
    return "out_of_window"


def stratum_key(record: Mapping, strata: Sequence[str] = DEFAULT_STRATA) -> tuple[str, ...]:
    """Stratum of a record. ``"publication_year band"`` uses :func:`year_band`;
    any other name is read as a record field (missing -> ``"unknown"``)."""
    key = []
    for s in strata:
        if s == YEAR_BAND_STRATUM:
            key.append(year_band(record.get("publication_year")))
        else:
            v = record.get(s)
            key.append("unknown" if v in (None, "") else str(v))
    return tuple(key)


def is_annotatable(record: Mapping) -> bool:
    """A record can be sampled only if it has a non-empty abstract, is not
    retracted, and is English when a ``language`` field is present (ADR-0003)."""
    abstract = record.get("abstract")
    lang = record.get("language")
    return (isinstance(abstract, str) and bool(abstract.strip())
            and not bool(record.get("is_retracted", False))
            and (lang in (None, "") or str(lang).lower().startswith("en")))


def _allocate(sizes: Mapping[tuple[str, ...], int], n: int) -> dict[tuple[str, ...], int]:
    """Proportional allocation with largest remainders (ties broken by stratum key)."""
    total = sum(sizes.values())
    quotas = {k: n * v / total for k, v in sizes.items()}
    alloc = {k: min(sizes[k], int(q)) for k, q in quotas.items()}
    remaining = n - sum(alloc.values())
    order = sorted(sizes, key=lambda k: (-(quotas[k] - int(quotas[k])), k))
    while remaining > 0:
        progressed = False
        for k in order:
            if remaining == 0:
                break
            if alloc[k] < sizes[k]:
                alloc[k] += 1
                remaining -= 1
                progressed = True
        if not progressed:  # cannot happen when n <= total; guard against loops
            raise ValueError("allocation failed")
    return alloc


def _stratum_seed(seed: int, key: tuple[str, ...]) -> int:
    digest = hashlib.sha256(f"{seed}|{'|'.join(key)}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def sample_benchmark(records: Iterable[Mapping], n: int, seed: int,
                     strata: Sequence[str] = DEFAULT_STRATA, *, pool: str = "benchmark",
                     exclude: Iterable[str] = ()) -> list[str]:
    """Draw a stratified random sample of ``n`` record ids from one split.

    Args:
        records: snapshot records with ``record_id``, ``abstract``,
            ``publication_year`` and ``source``.
        n: sample size.
        seed: integer seed; each stratum uses ``random.Random`` seeded with
            sha256(f"{seed}|{stratum}").
        strata: stratification variables (default: year band and source).
        pool: ``"benchmark"`` (buckets 6-9) or ``"dev"`` (buckets 0-5).
        exclude: ids never to sample (for example an earlier sample).

    Returns:
        The sampled record ids, sorted. Only annotatable records (non-empty
        abstract, not retracted) are eligible. Duplicate record ids raise.

    Raises:
        ValueError: unknown pool, duplicate ids, or n larger than the pool.
    """
    if pool not in ("benchmark", "dev"):
        raise ValueError("pool must be 'benchmark' or 'dev'")
    if n < 0:
        raise ValueError("n must be >= 0")
    excluded = set(exclude)
    seen: set[str] = set()
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for r in records:
        rid = r["record_id"]
        if rid in seen:
            raise ValueError(f"duplicate record_id in input: {rid}")
        seen.add(rid)
        if rid in excluded or split_of(rid) != pool or not is_annotatable(r):
            continue
        groups[stratum_key(r, strata)].append(rid)
    total = sum(len(v) for v in groups.values())
    if n > total:
        raise ValueError(f"requested n={n} but only {total} eligible records in the {pool} pool")
    if n == 0:
        return []
    alloc = _allocate({k: len(v) for k, v in groups.items()}, n)
    picked: list[str] = []
    for key in sorted(groups):
        k = alloc[key]
        if k:
            rng = random.Random(_stratum_seed(seed, key))
            picked.extend(rng.sample(sorted(groups[key]), k))
    return sorted(picked)


def describe_sample(records: Iterable[Mapping], ids: Iterable[str],
                    strata: Sequence[str] = DEFAULT_STRATA) -> dict[str, int]:
    """Count sampled ids per stratum, keyed ``"band|source"`` (sorted)."""
    want = {canonical_id(i) for i in ids}
    c = Counter("|".join(stratum_key(r, strata)) for r in records if canonical_id(r["record_id"]) in want)
    return dict(sorted(c.items()))


def ids_sha256(ids: Iterable[str]) -> str:
    """sha256 hex of the sorted, de-duplicated ids joined by ``"\\n"`` (UTF-8)."""
    return hashlib.sha256("\n".join(sorted(set(ids))).encode("utf-8")).hexdigest()


def file_sha256(path: str | Path) -> str:
    """sha256 hex of a file's bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_snapshot_records(path: str | Path) -> list[dict]:
    """Load records from a snapshot file (a JSON list, or an object with ``"records"``)."""
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)
    recs = obj.get("records") if isinstance(obj, dict) else obj
    if not isinstance(recs, list):
        raise ValueError(f"{path}: expected a list of records or an object with 'records'")
    return recs


def freeze(ids: Iterable[str], path: str | Path, *, seed: int, snapshot_path: str | Path,
           split: str = "benchmark", strata: Sequence[str] = DEFAULT_STRATA,
           frozen_on: str | None = None, stratum_counts: Mapping[str, int] | None = None,
           overwrite: bool = False) -> dict:
    """Write a frozen sample file (e.g. ``data/annotations/benchmark/FROZEN.json``).

    Ids are stored in canonical form (:func:`canonical_id`). The file holds the sorted ids, n, seed, strata, split rule, snapshot path
    and sha256, and ``ids_sha256`` (see :func:`ids_sha256`). Refuses to
    overwrite an existing file unless ``overwrite=True`` and refuses ids that
    do not belong to ``split``. Returns the written object.
    """
    ids = sorted({canonical_id(i) for i in ids})
    wrong = [i for i in ids if split_of(i) != split]
    if wrong:
        raise ValueError(f"{len(wrong)} ids are not in the {split} split, e.g. {wrong[:3]}")
    path = Path(path)
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; a frozen sample is never silently replaced")
    obj = {
        "split": split,
        "split_rule": SPLIT_RULE,
        "n": len(ids),
        "seed": seed,
        "strata": list(strata),
        "year_bands": [list(b) for b in YEAR_BANDS],
        "snapshot": Path(snapshot_path).as_posix(),
        "snapshot_sha256": file_sha256(snapshot_path),
        "ids_sha256": ids_sha256(ids),
        "ids_sha256_rule": "sha256 of sorted ids joined by '\\n', UTF-8",
        "frozen_on": frozen_on,
        "stratum_counts": dict(sorted((stratum_counts or {}).items())),
        "ids": ids,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, indent=1)
        f.write("\n")
    return obj


def verify_frozen(path: str | Path) -> bool:
    """True when the stored ``ids_sha256`` matches the stored ids and n."""
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)
    return obj["ids_sha256"] == ids_sha256(obj["ids"]) and obj["n"] == len(obj["ids"])
