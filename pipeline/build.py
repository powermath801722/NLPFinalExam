"""``python -m pipeline.build``: snapshot -> analyses -> schema-valid static JSON in ``site/data``.

Runs on the Netlify build (and locally) with no network access. Reads the dated snapshot and
its abstracts file from ``data/raw`` (git-ignored; a clean clone without the abstracts file
fails loudly), verifies them against ``data/metadata/manifest.json``, then runs spaCy (sentence
boundaries, entities, claims), NLTK (tone, hedges, lexical statistics), the rule-based
classifiers and the scikit-learn analyses, and writes every file of ``schemas/`` in the ADR-0001
envelope. Output is deterministic: sorted keys, stable ordering, fixed random seeds. The only
values that differ between two builds of one snapshot are ``built_at``, ``context``,
``commit_ref`` and the stage durations in ``build_info.json``.

Environment: ``NLTK_DATA`` (default ``<repo>/site/nltk_data``), ``EDUINTEL_N_PROCESS`` (spaCy worker
processes, default 2; use 1 on a memory-constrained builder, about half the peak memory),
``CONTEXT`` and ``COMMIT_REF`` (Netlify, recorded in build_info).
"""

from __future__ import annotations

import argparse
import gzip
import importlib.metadata as md
import json
import os
import platform
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:  # `python pipeline/build.py` convenience; -m already has it
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.export.common import (  # noqa: E402
    MAX_FILE_BYTES, PIPELINE_VERSION, RECORDS_PER_SHARD, TOTAL_DATA_BUDGET, BuildError, Provenance,
    SchemaSet, canonical_json, envelope, sha256_file)


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


@dataclass
class BuildConfig:
    """Paths and switches. Defaults are the real project; tests pass a fixture."""

    root: Path = REPO_ROOT
    snapshot: Path | None = None
    flow_counts: Path | None = None
    site: Path | None = None
    predictions_dir: Path | None = None
    gold_dir: Path | None = None
    takedowns: Path | None = None
    check_manifest: bool = True
    check_pins: bool = True
    n_process: int = field(default_factory=lambda: int(os.environ.get("EDUINTEL_N_PROCESS", "2")))
    stage_assets: bool = True
    timings: list[tuple[str, float, int | None]] = field(default_factory=list)

    def resolve(self) -> "BuildConfig":
        r = self.root
        self.snapshot = self.snapshot or self._latest_snapshot()
        self.flow_counts = self.flow_counts or r / "data" / "metadata" / "flow_counts.json"
        self.takedowns = self.takedowns or r / "data" / "metadata" / "takedowns.json"
        self.site = self.site or r / "site"
        self.predictions_dir = self.predictions_dir or r / "build" / "predictions"
        self.gold_dir = self.gold_dir or r / "data" / "annotations" / "benchmark"
        return self

    def _latest_snapshot(self) -> Path:
        cands = sorted((self.root / "data" / "raw").glob("snapshot-*.json"))
        if not cands:
            raise BuildError("no data/raw/snapshot-*.json found")
        return cands[-1]


class Stage:
    """Context manager that records a stage's wall time for build_info."""

    def __init__(self, cfg: BuildConfig, name: str, n: int | None = None) -> None:
        self.cfg, self.name, self.n = cfg, name, n

    def __enter__(self) -> "Stage":
        self.t0 = time.perf_counter()
        log(f"stage {self.name} ...")
        return self

    def __exit__(self, *exc: Any) -> None:
        dt = time.perf_counter() - self.t0
        if exc[0] is None:
            self.cfg.timings.append((self.name, round(dt, 3), self.n))
            log(f"stage {self.name} done in {dt:.1f}s")


# ------------------------------------------------------------------ preflight

def parse_pins(req: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in req.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([0-9][^\s;#]*)", line.strip())
        if m:
            pins[m.group(1).lower().replace("_", "-")] = m.group(2)
    return pins


def preflight(cfg: BuildConfig) -> None:
    if sys.version_info[:2] != (3, 13):
        raise BuildError(f"Python 3.13 required (PYTHON_VERSION=3.13), found {platform.python_version()}")
    if cfg.check_pins:
        pins = parse_pins(cfg.root / "requirements.txt")
        bad = []
        for name, want in sorted(pins.items()):
            try:
                have = md.version(name)
            except md.PackageNotFoundError:
                bad.append(f"{name}: not installed (pinned {want})")
                continue
            if have != want:
                bad.append(f"{name}: installed {have}, pinned {want}")
        try:
            sm = md.version("en-core-web-sm")
        except md.PackageNotFoundError:
            bad.append("en_core_web_sm: not installed (pinned 3.8.0 wheel)")
        else:
            if sm != "3.8.0":
                bad.append(f"en_core_web_sm: installed {sm}, pinned 3.8.0")
        if bad:
            raise BuildError("installed packages differ from requirements.txt: " + "; ".join(bad))
    if not cfg.snapshot.is_file():
        raise BuildError(f"snapshot missing: {cfg.snapshot}")
    abstracts = cfg.snapshot.with_name(cfg.snapshot.name.replace("snapshot-", "abstracts-", 1))
    if not abstracts.is_file():
        raise BuildError(f"abstracts file missing: {abstracts} (git-ignored; it must be present at build time. "
                         "Never falling back to empty or fabricated text)")
    if cfg.check_manifest:
        man = json.loads((cfg.root / "data" / "metadata" / "manifest.json").read_text(encoding="utf-8"))
        for label, path, key in (("snapshot", cfg.snapshot, "snapshot_sha256"), ("abstracts", abstracts, "abstracts_sha256")):
            got = sha256_file(path)
            if got != man[key]:
                raise BuildError(f"{label} sha256 {got} does not match data/metadata/manifest.json ({man[key]})")


# ------------------------------------------------------------------ build

def _write(path: Path, payload: Mapping[str, Any], name: str, schemas: SchemaSet,
           files: list[dict[str, Any]], bases: Path) -> None:
    errs = schemas.errors(name, payload)
    if errs:
        raise BuildError(f"{path.name} violates schemas/{name}.schema.json: " + "; ".join(errs))
    raw = canonical_json(payload)
    budget = schemas.budget(name)
    if len(raw) > budget:
        raise BuildError(f"{path.relative_to(bases)} is {len(raw)} B, budget {budget} B")
    if len(raw) > MAX_FILE_BYTES:
        raise BuildError(f"{path} exceeds {MAX_FILE_BYTES} B")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    files.append({"path": "data/" + path.relative_to(bases).as_posix(), "schema": f"eduintel/{name}", "bytes": len(raw),
                  "gzip_bytes": len(gzip.compress(raw, mtime=0)), "budget_bytes": budget})


def _context() -> str:
    c = os.environ.get("CONTEXT", "")
    return c if c in ("production", "deploy-preview", "branch-deploy", "dev") else "local"


def load_takedown_ids(path: Path) -> set[str]:
    """Record ids listed in ``data/metadata/takedowns.json`` (fails loudly if the file is malformed)."""
    if not path.is_file():
        raise BuildError(f"takedowns file missing: {path}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("schema") != "eduintel/takedowns" or not isinstance(doc.get("entries"), list):
        raise BuildError(f"{path}: expected {{'schema': 'eduintel/takedowns', 'entries': [...]}}")
    ids: set[str] = set()
    rx = re.compile(r"^(W[0-9]+|ERIC:E[DJ][0-9]+)$")
    for i, e in enumerate(doc["entries"]):
        rid = e.get("record_id") if isinstance(e, dict) else None
        if not isinstance(rid, str) or not rx.match(rid) or not e.get("requested_on"):
            raise BuildError(f"{path}: entry {i} needs a valid record_id and requested_on")
        ids.add(rid)
    return ids


def run(cfg: BuildConfig) -> dict[str, Any]:
    """Run the whole build; returns a summary dict (counts, timings, sizes) for reports and tests."""
    cfg.resolve()
    t_all = time.perf_counter()
    log(f"Python {platform.python_version()} on {platform.system()} ({platform.machine()})")
    preflight(cfg)
    schemas = SchemaSet(cfg.root / "schemas")

    from nlp import nltk_layer, spacy_layer
    from nlp.advanced import graph as graph_mod
    from nlp.advanced.evidence import conflicts_data, evidence_profile_data
    from nlp.advanced.gaps import future_work_data, gap_matrix_data
    from nlp.advanced.matrix import build_matrix
    from nlp.advanced.similarity import top_similar
    from nlp.advanced.tfidf import tfidf_data
    from nlp.advanced.topics import topics_data
    from nlp.advanced.trends import trends_data
    from nlp import nltk_core
    from nlp.classification.common import load_spec
    from pipeline import analysis, screening
    from pipeline.export import evaluation as ev_mod, quotes, small
    from pipeline.export.records import assemble_records, build_record_view

    site = cfg.site
    data_dir = site / "data"

    with Stage(cfg, "stage_browser_assets"):
        if cfg.stage_assets:
            from pipeline.staging import stage
            stage(cfg.root, site)
        if os.environ.get("NLTK_DATA"):
            nltk_dir = Path(os.environ["NLTK_DATA"])
        else:
            nltk_dir = (site if cfg.stage_assets else cfg.root / "nlp") / "nltk_data"
        log(f"NLTK data: {nltk_dir}")
        sums = nltk_layer.setup_nltk_data(nltk_dir)

    with Stage(cfg, "load_and_screen") as st:
        recs_all = spacy_layer.load_snapshot_records(cfg.snapshot)
        if any(not isinstance(r.get("abstract"), str) or not r["abstract"].strip() for r in recs_all):
            raise BuildError("a snapshot record has no abstract text (the snapshot guarantees one)")
        recs_all = sorted(recs_all, key=lambda r: r["record_id"])
        lang = screening.language_check(recs_all)
        screen = screening.screen_records(lang.kept)
        td_ids = load_takedown_ids(cfg.takedowns)
        in_snapshot = {r["record_id"] for r in recs_all}
        recs = [r for r in screen.kept if r["record_id"] not in td_ids]
        n_takedowns = len(screen.kept) - len(recs)
        st.n = len(recs)
        log(f"takedowns: {len(td_ids)} listed, {n_takedowns} applied, {len(td_ids - in_snapshot)} not in this snapshot")
        log(f"{len(recs_all)} snapshot records; build-time language check excluded "
            f"{sum(len(v) for v in lang.excluded.values())} (openalex {len(lang.excluded['openalex'])}, "
            f"eric {len(lang.excluded['eric'])}; rule A script {len(lang.by_rule['script'])}, rule B function words "
            f"{len(lang.by_rule['function_words'])}); ERIC AI-relevance screening excluded "
            f"{sum(len(v) for v in screen.excluded.values())}; {len(recs)} analysed")
    if not recs:
        raise BuildError("empty corpus after screening")

    nlp = spacy_layer.get_nlp()
    with Stage(cfg, "analyze_spacy_nltk_classify", len(recs)):
        bundles, sub = analysis.analyze_corpus(recs, nlp, n_process=cfg.n_process)
    cfg.timings.append(("takedown_filter", 0.0, n_takedowns))
    cfg.timings.append(("boilerplate_stripped", 0.0, int(sub["boilerplate_stripped_pieces"])))
    log(f"boilerplate: {int(sub['boilerplate_stripped_pieces'])} trailing copyright or editorial-note pieces stripped "
        f"from {int(sub['boilerplate_stripped_records'])} abstracts before spaCy and NLTK (display text unchanged)")
    cfg.timings.append(("analysis_spacy", round(sub["spacy"], 3), len(recs)))
    cfg.timings.append(("analysis_classify_nltk_record", round(sub["classify_and_nltk"], 3), len(recs)))

    lic = load_spec("licences")
    gap_spec = load_spec("gap_matrix_spec")
    from nlp.classification.populations import PopulationDetector
    detector = PopulationDetector(gap_spec)

    with Stage(cfg, "record_views", len(bundles)):
        from pipeline.export.common import shared_runs
        from pipeline.export.records import make_display
        from pipeline.export.common import open_twins_of_restricted
        restricted_abs = {b["rec"]["record_id"]: b["rec"]["abstract"] for b in bundles
                          if b["rec"].get("abstract_rights_tier") != "open"}
        open_abs = {b["rec"]["record_id"]: b["rec"]["abstract"] for b in bundles
                    if b["rec"].get("abstract_rights_tier") == "open"}
        twins = open_twins_of_restricted(restricted_abs, open_abs)
        for b in bundles:  # "when unsure, restricted" (licences.json): same wording as a restricted abstract
            if b["rec"]["record_id"] in twins:
                b["rec"]["abstract_rights_tier"] = "restricted"
        n_twins = len(twins)
        log(f"{n_twins} open-tier records share a 25-word run with a restricted abstract and are shown as excerpts")
        restricted_abs.update({rid: open_abs[rid] for rid in twins})
        shared = shared_runs(restricted_abs)
        views = [build_record_view(b, lic, gap_spec, detector.named_in_sentence, shared) for b in bundles]
        # how many excerpts the cross-record rule and the title rule changed (against the same selector without `shared`)
        pairs = [(b, v) for b, v in zip(bundles, views)
                 if b["rec"].get("abstract_rights_tier") != "open" and v["display"] is not None]
        n_changed = sum(1 for b, v in pairs if make_display(b, frozenset(), False).text != v["display"].text)
        n_title = sum(1 for b, v in pairs if make_display(b, frozenset(), False).text != make_display(b, frozenset(), True).text)
        n_shared = sum(1 for b, v in pairs if make_display(b, frozenset(), True).text != v["display"].text)
        log(f"{len(shared)} 25-word runs occur in more than one restricted abstract; excerpts changed by the rules: "
            f"{n_changed} in total ({n_shared} by the cross-record rule, {n_title} by the title rule, of {len(pairs)})")
        rows = [{**v["row"], "source": v["meta"]["source"], "type": v["meta"].get("type") or "article"} for v in views]
        displays = {v["meta"]["record_id"]: v["display"] for v in views}
        restricted = {v["row"]["id"]: v["row"]["restricted"] for v in views}

    with Stage(cfg, "advanced_analyses", len(rows)):
        mat = build_matrix([r["id"] for r in rows], [r["text"] for r in rows], sorted(nltk_core.content_stoplist()))
        similar = top_similar(mat)
        tfidf = tfidf_data(mat, rows)
        topics, topic_table = topics_data(mat)
        trends = trends_data(rows, mat)
        cat_ids = [c["id"] for c in load_spec("taxonomy")["categories"]]
        gaps = gap_matrix_data(rows, cat_ids, gap_spec)
        fwd = future_work_data(rows)
        profiles = evidence_profile_data(rows, cat_ids)
        ep_spec = load_spec("evidence_profile_spec")
        profiles["captions"] = {k: v for k, v in sorted(ep_spec["captions"].items()) if isinstance(v, str) and v.strip()}
        profiles["spec_versions"] = {"evidence_profile_spec": ep_spec["version"], "claim_cues": load_spec("claim_cues")["version"],
                                     "design_rules": load_spec("design_rules")["version"],
                                     "taxonomy": load_spec("taxonomy")["version"]}
        conflicts = conflicts_data(rows, cat_ids)

    outs = [b["out"] for b in bundles]
    with Stage(cfg, "nltk_corpus_stats", len(bundles)):
        nrecs = [{**b["rec"], "abstract": b["td"].text if b["td"] else b["rec"]["abstract"],
                  "sentences": b["out"]["sentences"]} for b in bundles]
        nstats = nltk_layer.corpus_stats(nrecs)
        kwic, kwic_dropped = quotes.filter_kwic(nstats["kwic"], displays, restricted)
        nltk_data = nltk_layer.to_nltk_stats_data(nstats, kwic=kwic)
        if nltk_data.get("kwic") is not None:
            nltk_data["kwic"]["n_dropped"] = kwic_dropped

    with Stage(cfg, "spacy_corpus_stats", len(bundles)):
        sp_stats = spacy_layer.corpus_spacy_stats(outs)
        samples = spacy_layer.render_displacy_samples(nlp, spacy_layer.select_displacy_sentences(recs, outs)) \
            + spacy_layer.render_displacy_samples(nlp)
        samples, disp_dropped = quotes.filter_displacy(samples, displays, restricted)
        spacy_data = spacy_layer.spacy_stats_data(sp_stats, samples)
        patterns = spacy_layer.export_patterns_for_browser()
        graph = graph_mod.build_graph(outs, [b["rec"] for b in bundles])

    with Stage(cfg, "evaluation"):
        gold_dir = cfg.gold_dir
        ids = ev_mod.frozen_ids(gold_dir)
        preds, missing = ev_mod.predictions_for(bundles, ids)
        cfg.predictions_dir.mkdir(parents=True, exist_ok=True)
        (cfg.predictions_dir / "benchmark_predictions.json").write_bytes(canonical_json(preds))
        evaluation, eval_source = ev_mod.evaluation_data(gold_dir)
        eval_dropped = quotes.filter_error_examples(evaluation, displays, restricted)
        if eval_source == "missing":
            log(f"WARNING: {gold_dir / ev_mod.RESULT_NAME} is missing; publishing the 'not yet evaluated' state "
                "(the build never scores the benchmark, ADR-0004)")
        log(f"benchmark predictions for {len(ids) - len(missing)} of {len(ids)} frozen ids ({len(missing)} not in the analysed corpus)")

    # ---- write
    snap_rel = cfg.snapshot.relative_to(cfg.root).as_posix() if cfg.snapshot.is_relative_to(cfg.root) else f"data/raw/{cfg.snapshot.name}"
    snap_date = re.search(r"(\d{4}-\d{2}-\d{2})", cfg.snapshot.name).group(1)
    prov = Provenance(snap_rel, snap_date, sha256_file(cfg.snapshot))
    n_sentences = sum(len(o["sentences"]) for o in outs)
    n_entities = sum(len(o["ents"]) for o in outs)
    n_classified = sum(1 for r in rows if r["categories"])
    n_design = sum(1 for r in rows if r["design_confidence"] in ("high", "medium"))
    by_source: dict[str, list] = {"openalex": [], "eric": []}
    for r in recs_all:
        by_source[r["source"]].append(r)

    with Stage(cfg, "export_write_validate"):
        if data_dir.exists():
            for p in data_dir.rglob("*.json"):
                p.unlink()
        files: list[dict[str, Any]] = []
        index, shards = assemble_records(views, similar, RECORDS_PER_SHARD)

        def w(name: str, data: Any, gen: Sequence[str], path: Path | None = None) -> None:
            _write(path or data_dir / f"{name}.json", envelope(schemas, name, data, prov, gen), name, schemas, files, data_dir)

        w("records_index", index, ["rule-based classifier", "source metadata"])
        for n, s in sorted(shards.items()):
            w("records_shard", s, ["NLTK", "spaCy", "rule-based classifier", "source metadata"],
              data_dir / "records" / f"shard-{n:03d}.json")
        flow = small.flow_data(screen, len(rows), n_classified, n_design, by_source,
                               json.loads(cfg.flow_counts.read_text(encoding="utf-8")), n_takedowns, lang,
                               sum(1 for r in lang.kept if r["source"] == "eric"))
        w("flow", flow, ["source metadata", "curated specification", "rule-based classifier"])
        w("taxonomy", small.taxonomy_data(), ["curated specification"])
        w("aggregates", small.aggregates_data(rows, {}), ["rule-based classifier", "spaCy"])
        w("nltk_stats", nltk_data, ["NLTK"])
        w("spacy_stats", spacy_data, ["spaCy"])
        w("entity_patterns", patterns, ["spaCy", "curated specification"])
        w("lexicons", small.lexicons_data(), ["NLTK", "curated specification"])
        w("resources", small.resources_data(), ["curated specification"])
        w("retracted", small.retracted_data(), ["source metadata"])
        w("institutions", small.institutions_data(recs), ["source metadata"])
        log(f"author index: {small.count_non_names(recs)} author strings left out (address or affiliation, not a name)")
        w("author_index", small.author_index_data(recs), ["source metadata"])
        w("evaluation", evaluation, ["benchmark scoring"])
        w("tfidf", tfidf, ["scikit-learn"])
        w("topics", topics, ["scikit-learn"])
        w("trends", trends, ["rule-based classifier", "spaCy", "scikit-learn"])
        w("gap_matrix", gaps, ["rule-based classifier", "curated specification"])
        w("future_work", fwd, ["rule-based classifier"])
        w("evidence_profile", profiles, ["rule-based classifier"])
        w("conflicts", conflicts, ["rule-based classifier"])
        w("graph", graph, ["spaCy"])

    total = sum(f["bytes"] for f in files)
    if total > TOTAL_DATA_BUDGET:
        raise BuildError(f"site/data is {total} B, total budget {TOTAL_DATA_BUDGET} B")

    # ---- build_info (written last; it lists every other file)
    import sklearn
    import jsonschema
    versions = {"python": platform.python_version(), "nltk": md.version("nltk"), "spacy": md.version("spacy"),
                "en_core_web_sm": nlp.meta["version"], "scikit_learn": md.version("scikit-learn"),
                "jsonschema": md.version("jsonschema"), "pyodide": "314.0.8", "pyodide_nltk": "3.9.4"}
    spec_versions = {n: load_spec(n)["version"] for n in
                     ("taxonomy", "design_rules", "claim_cues", "gap_matrix_spec", "evidence_profile_spec",
                      "inclusion_criteria", "flow_labels")}
    spec_versions["entity_patterns"] = patterns["patterns_version"]
    nd = [{"package": k.removesuffix(".zip"), "path": f"nltk_data/{k}",
           "bytes": (nltk_dir / k).stat().st_size, "sha256": v} for k, v in sorted(sums.items())]
    total_gz = sum(f["gzip_bytes"] for f in files)
    cfg.timings.append(("total_before_build_info", round(time.perf_counter() - t_all, 3), None))
    info = {"built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "context": _context(),
            "commit_ref": (os.environ.get("COMMIT_REF") or None) if re.match(r"^[0-9a-f]{7,40}$", os.environ.get("COMMIT_REF", "")) else None,
            "versions": versions, "spec_versions": spec_versions, "nltk_data": nd,
            "counts": {"n_records": len(rows), "n_shards": len(shards), "records_per_shard": RECORDS_PER_SHARD,
                       "n_sentences": n_sentences, "n_entity_mentions": n_entities,
                       "n_retracted_excluded": load_spec("retracted")["n_retracted"], "n_errors_tolerated": 0},
            "durations": [{"stage": s.replace("-", "_"), "seconds": sec, "n": n} for s, sec, n in cfg.timings],
            "files": sorted(files, key=lambda f: f["path"]),
            "totals": {"data_bytes": total, "data_gzip_bytes": total_gz, "data_budget_bytes": TOTAL_DATA_BUDGET,
                       "n_files": len(files)}}
    _write(data_dir / "build_info.json", envelope(schemas, "build_info", info, prov, ["source metadata"]),
           "build_info", schemas, [], data_dir)
    wall = time.perf_counter() - t_all
    log(f"OK: {len(files) + 1} files, {total} B data ({total_gz} B gzip) in {wall:.1f}s")
    return {"wall_seconds": round(wall, 1), "files": files, "total_bytes": total, "n_records": len(rows),
            "n_snapshot": len(recs_all), "screen": {k: len(v) for k, v in screen.excluded.items()},
            "language_excluded": {k: len(v) for k, v in lang.excluded.items()}, "language_by_rule": {k: len(v) for k, v in lang.by_rule.items()}, "language_excluded_ids": {k: v for k, v in lang.excluded.items()},
            "borderline_included": len(screen.borderline_included), "borderline_excluded": len(screen.borderline_excluded),
            "topic_table": topic_table, "timings": cfg.timings, "kwic_dropped": kwic_dropped,
            "displacy_dropped": disp_dropped, "eval_examples_dropped": eval_dropped, "eval_source": eval_source, "benchmark_missing": missing, "n_frozen": len(ids),
            "n_conflict_groups": len(conflicts["groups"]), "n_flagged": sum(1 for c in gaps["cells"] if c["signal"] in
                                                                             ("low_count_vs_expected", "zero_count_vs_expected")),
            "topic_k": topics["k"], "excerpts_changed_by_rules": n_changed, "excerpts_changed_shared": n_shared, "excerpts_changed_title": n_title, "shared_runs": len(shared), "open_twins_shown_as_excerpt": n_twins, "n_shards": len(shards)}


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n-process", type=int, default=int(os.environ.get("EDUINTEL_N_PROCESS", "2")),
                    help="spaCy worker processes (env EDUINTEL_N_PROCESS; 1 lowers peak memory, 2 is faster)")
    ap.add_argument("--summary", type=Path, help="write the run summary JSON here (scratch)")
    args = ap.parse_args(argv)
    try:
        res = run(BuildConfig(n_process=args.n_process))
    except BuildError as exc:
        print(f"[build] ERROR: {exc}", file=sys.stderr, flush=True)
        return 1
    if args.summary:
        args.summary.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
