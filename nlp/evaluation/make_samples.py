"""Draw and freeze the dev sample, the pilot subset and the held-out benchmark (ADR-0004).

Usage (repo root)::

    python -m nlp.evaluation.make_samples --snapshot data/raw/snapshot-2026-12-04.json \\
        --abstracts data/raw/abstracts-2026-12-04.json --frozen-on 2026-12-04

Writes (refusing to overwrite):
    data/annotations/benchmark/FROZEN.json   n = 80, benchmark split (buckets 6-9)
    data/annotations/dev/SAMPLE.json         n = 40, dev split (buckets 0-5)
    data/annotations/dev/PILOT.json          n = 10, drawn from the dev sample

Only ids, hashes and counts are written; no abstract text is copied.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from nlp.evaluation.split import (describe_sample, freeze, is_annotatable, load_snapshot_records,
                                  partition, sample_benchmark)

SEED = 20261204
N_BENCHMARK = 80
N_DEV = 40
N_PILOT = 10


def merged_records(snapshot: str | Path, abstracts: str | Path | None) -> list[dict]:
    """Snapshot records with ``abstract`` filled from the separate abstracts file."""
    recs = load_snapshot_records(snapshot)
    if abstracts:
        with open(abstracts, encoding="utf-8") as f:
            ab = json.load(f)["abstracts"]
        recs = [{**r, "abstract": (ab.get(r["record_id"]) or {}).get("abstract")} for r in recs]
    return recs


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--abstracts")
    ap.add_argument("--out-dir", default="data/annotations")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--frozen-on", required=True, help="ISO date stored in the files")
    a = ap.parse_args(argv)

    recs = merged_records(a.snapshot, a.abstracts)
    out = Path(a.out_dir)
    parts = partition(recs)
    eligible = {k: sum(1 for r in recs if r["record_id"] in set(v) and is_annotatable(r))
                for k, v in parts.items()}

    bench = sample_benchmark(recs, N_BENCHMARK, a.seed, pool="benchmark")
    dev = sample_benchmark(recs, N_DEV, a.seed, pool="dev")
    dev_recs = [r for r in recs if r["record_id"] in set(dev)]
    pilot = sample_benchmark(dev_recs, N_PILOT, a.seed + 1, pool="dev")

    freeze(bench, out / "benchmark" / "FROZEN.json", seed=a.seed, snapshot_path=a.snapshot,
           split="benchmark", frozen_on=a.frozen_on, stratum_counts=describe_sample(recs, bench))
    freeze(dev, out / "dev" / "SAMPLE.json", seed=a.seed, snapshot_path=a.snapshot,
           split="dev", frozen_on=a.frozen_on, stratum_counts=describe_sample(recs, dev))
    freeze(pilot, out / "dev" / "PILOT.json", seed=a.seed + 1, snapshot_path=a.snapshot,
           split="dev", frozen_on=a.frozen_on, stratum_counts=describe_sample(recs, pilot))

    print(json.dumps({"n_records": len(recs),
                      "split_sizes": {k: len(v) for k, v in parts.items()},
                      "annotatable": eligible,
                      "benchmark": describe_sample(recs, bench), "dev": describe_sample(recs, dev),
                      "pilot": describe_sample(recs, pilot)}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
