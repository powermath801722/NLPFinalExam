"""``python -m pipeline.verify``: check the committed, prebuilt site before Netlify publishes it (ADR-0007).

Netlify runs this command instead of ``python -m pipeline.build``. The NLP build needs the git-ignored
abstracts file (third-party text, never committed), so it runs on a developer machine, and its output
``site/data/`` is committed. This command makes no network calls, needs no abstracts and no NLP models,
and fails loudly (non-zero exit, a ``[verify] ERROR`` line) if the committed site is incomplete,
inconsistent or breaks a licensing rule. Nothing is repaired or regenerated here.

Checks:
1. ``site/data/build_info.json`` exists and validates; every file it lists exists, has the recorded byte
   size, is canonical JSON, validates against its schema and is within its budget; no unlisted JSON file
   is present.
2. Every envelope carries the same snapshot, snapshot date, corpus sha256 and pipeline version as
   ``build_info.json``, and that corpus sha256 equals ``data/metadata/manifest.json``.
3. Records: the index count equals the shard records and ``build_info.counts.n_records``.
4. Licensing: no ``abstract`` field anywhere; every displayed abstract has attribution and an http(s)
   source; restricted excerpts are at most 100 words.
5. Browser assets: the page, worker and analyser files exist, and the NLTK data zips match
   ``nlp/nltk_data/SHA256SUMS`` byte for byte.
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

from pipeline.export.common import RESTRICTED_WORD_BUDGET, MAX_FILE_BYTES, TOTAL_DATA_BUDGET, SchemaSet, canonical_json

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DATA = SITE / "data"
REQUIRED_ASSETS = ("index.html", "js/app.js", "js/pyodide-worker.mjs", "js/analyzer-client.js",
                   "js/pattern-matcher.js", "py/live_nltk.py", "py/nltk_core.py")


class VerifyError(RuntimeError):
    """The committed site must not be published."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _walk_keys(node: Any):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_keys(v)


def verify(root: Path = ROOT) -> dict[str, int]:
    """Run every check; return summary counts or raise VerifyError with all problems found."""
    site, data = root / "site", root / "site" / "data"
    problems: list[str] = []
    bi_path = data / "build_info.json"
    if not bi_path.exists():
        raise VerifyError(f"{bi_path.relative_to(root)} is missing: build locally with `python -m pipeline.build` and commit site/data/ (ADR-0007)")
    schemas = SchemaSet(root / "schemas")
    bi = json.loads(bi_path.read_text(encoding="utf-8"))
    problems += [f"build_info.json: {e}" for e in schemas.errors("build_info", bi)]
    prov = bi["provenance"]
    listed = {e["path"]: e for e in bi["data"]["files"]}

    # 1. files: present, sized, canonical, schema-valid, within budget; nothing unlisted
    total = bi_path.stat().st_size
    docs: dict[str, Any] = {}
    for rel, e in sorted(listed.items()):
        p = site / rel
        if not p.exists():
            problems.append(f"{rel}: listed in build_info.json but missing")
            continue
        raw = p.read_bytes()
        total += len(raw)
        if len(raw) != e["bytes"]:
            problems.append(f"{rel}: {len(raw)} B on disk, build_info.json records {e['bytes']} B (edited after the build?)")
        doc = json.loads(raw)
        if canonical_json(doc) != raw:
            problems.append(f"{rel}: not in canonical form (hand-edited?)")
        name = e["schema"].removeprefix("eduintel/")
        problems += [f"{rel}: {m}" for m in schemas.errors(name, doc)]
        if len(raw) > min(e["budget_bytes"], MAX_FILE_BYTES):
            problems.append(f"{rel}: {len(raw)} B exceeds its budget")
        docs[rel] = doc
    on_disk = {"data/" + p.relative_to(data).as_posix() for p in data.rglob("*.json")} - {"data/build_info.json"}
    for extra in sorted(on_disk - set(listed)):
        problems.append(f"{extra}: present but not listed in build_info.json (stale file?)")
    if total > TOTAL_DATA_BUDGET:
        problems.append(f"site/data totals {total} B, budget {TOTAL_DATA_BUDGET} B")

    # 2. one provenance for the whole site, matching the manifest
    man = json.loads((root / "data" / "metadata" / "manifest.json").read_text(encoding="utf-8"))
    if prov.get("corpus_sha256") != man.get("snapshot_sha256"):
        problems.append("build_info corpus_sha256 does not match data/metadata/manifest.json snapshot_sha256")
    for rel, doc in docs.items():
        p = doc.get("provenance", {})
        for k in ("snapshot", "snapshot_date", "corpus_sha256", "pipeline_version"):
            if p.get(k) != prov.get(k):
                problems.append(f"{rel}: provenance.{k} {p.get(k)!r} differs from build_info ({prov.get(k)!r})")

    # 3. record counts
    shards = [d for r, d in docs.items() if r.startswith("data/records/shard-")]
    n_shard = sum(len(d["data"]["records"]) for d in shards)
    n_index = len(docs.get("data/records_index.json", {}).get("data", {}).get("records", []))
    n_bi = bi["data"]["counts"]["n_records"]
    if not (n_shard == n_index == n_bi):
        problems.append(f"record counts disagree: shards {n_shard}, index {n_index}, build_info {n_bi}")

    # 4. licensing rules
    for rel, doc in docs.items():
        bad = {k for k in _walk_keys(doc) if k in ("abstract", "abstract_text", "full_text")}
        if bad:
            problems.append(f"{rel}: forbidden field(s) {sorted(bad)} (no bulk abstract export)")
    n_restricted = 0
    for d in shards:
        for rec in d["data"]["records"]:
            ad = rec.get("abstract_display")
            if not ad:
                continue
            if not (ad.get("attribution") or "").strip() or not str(ad.get("source_url", "")).startswith("http"):
                problems.append(f"{rec['record_id']}: abstract shown without attribution or source link")
            if ad.get("rights_tier") == "restricted":
                n_restricted += 1
                words = len(ad["text"].split())
                if words > RESTRICTED_WORD_BUDGET or ad.get("is_excerpt") is not True:
                    problems.append(f"{rec['record_id']}: restricted excerpt has {words} words (max {RESTRICTED_WORD_BUDGET})")

    # 5. browser assets and NLTK data integrity
    for a in REQUIRED_ASSETS:
        if not (site / a).exists():
            problems.append(f"site/{a} is missing")
    sums = root / "nlp" / "nltk_data" / "SHA256SUMS"
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split()
        p = site / "nltk_data" / rel
        if not p.exists() or _sha(p) != digest:
            problems.append(f"site/nltk_data/{rel} is missing or does not match nlp/nltk_data/SHA256SUMS")

    if problems:
        raise VerifyError(f"{len(problems)} problem(s):\n  - " + "\n  - ".join(problems[:50]))
    return {"files": len(listed) + 1, "bytes": total, "records": n_bi, "restricted_excerpts": n_restricted}


def main() -> int:
    print(f"[verify] Python {platform.python_version()} on {platform.system()} ({platform.machine()})", flush=True)
    try:
        s = verify()
    except VerifyError as exc:
        print(f"[verify] ERROR: {exc}", flush=True)
        return 1
    print(f"[verify] OK: {s['files']} files, {s['bytes']} B, {s['records']} records, "
          f"{s['restricted_excerpts']} restricted excerpts within {RESTRICTED_WORD_BUDGET} words; no network used", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
