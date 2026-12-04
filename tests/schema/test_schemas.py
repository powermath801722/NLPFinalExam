"""Contract tests for the EDUINTEL static JSON schemas (ADR-0001, ADR-0006).

Two parts:

1. Schema checks that ALWAYS run: every ``schemas/*.schema.json`` is a valid
   JSON Schema draft 2020-12 document, follows the envelope conventions, has a
   size budget, accepts its own embedded ``examples`` and rejects known-bad
   instances.
2. Data checks that run only when the build has produced ``site/data/``:
   every JSON file there validates against its schema and fits its budget.
   Only this existence-dependent part is skipped when nothing is built yet.

Run: ``.venv/bin/python -m pytest tests/schema -q``
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any, Iterator

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

REPO = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO / "schemas"
DATA_DIR = REPO / "site" / "data"
BASE_URI = "https://eduintel.invalid/schemas/"
TOTAL_DATA_BUDGET = 25_000_000  # bytes, raw; docs/architecture.md section 5
NON_FILE_SCHEMAS = {"_envelope", "live_result"}  # no site/data file of their own
FORBIDDEN_FIELDS = {
    "quality_score", "certainty", "effect_size", "evidence_score", "works",
    "risk_of_bias", "rank", "ranking", "author_count", "h_index",
}
SHARD_RE = re.compile(r"^records/shard-[0-9]{3}\.json$")

SCHEMA_PATHS = sorted(SCHEMA_DIR.glob("*.schema.json"))


def _stem(path: Path) -> str:
    return path.name.removesuffix(".schema.json")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


SCHEMAS: dict[str, dict[str, Any]] = {_stem(p): _load(p) for p in SCHEMA_PATHS}
FILE_SCHEMAS = sorted(name for name in SCHEMAS if name not in NON_FILE_SCHEMAS)


def build_registry() -> Registry:
    """Register every schema under its $id so relative $refs resolve offline."""
    resources = [
        (schema["$id"], Resource.from_contents(schema, default_specification=DRAFT202012))
        for schema in SCHEMAS.values()
    ]
    return Registry().with_resources(resources)


REGISTRY = build_registry()


def validator_for(name: str) -> Draft202012Validator:
    return Draft202012Validator(SCHEMAS[name], registry=REGISTRY)


def errors_for(name: str, instance: Any) -> list[str]:
    return [
        f"/{'/'.join(map(str, e.absolute_path))}: {e.message}"
        for e in validator_for(name).iter_errors(instance)
    ]


def schema_name_for_data_file(rel: str) -> str:
    """Map a path relative to site/data/ to its schema stem."""
    if SHARD_RE.match(rel):
        return "records_shard"
    return rel.removesuffix(".json")


def walk_property_names(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "properties" and isinstance(value, dict):
                yield from value.keys()
            if key not in {"examples", "const", "enum"}:
                yield from walk_property_names(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk_property_names(item)


# --------------------------------------------------------------------------- part 1: schemas (always run)

def test_schema_directory_is_populated() -> None:
    assert SCHEMA_PATHS, f"no schemas found in {SCHEMA_DIR}"
    assert "_envelope" in SCHEMAS


@pytest.mark.parametrize("path", SCHEMA_PATHS, ids=_stem)
def test_schema_is_valid_draft_2020_12(path: Path) -> None:
    schema = _load(path)
    assert schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_schema_id_matches_file_name(name: str) -> None:
    assert SCHEMAS[name]["$id"] == f"{BASE_URI}{name}.schema.json"


@pytest.mark.parametrize("name", FILE_SCHEMAS)
def test_file_schema_uses_envelope_and_declares_budget(name: str) -> None:
    schema = SCHEMAS[name]
    assert {"$ref": "_envelope.schema.json"} in schema.get("allOf", []), "must extend the ADR-0001 envelope"
    assert schema["properties"]["schema"] == {"const": f"eduintel/{name}"}
    meta = schema["x-eduintel"]
    assert isinstance(meta["budget_bytes"], int) and meta["budget_bytes"] > 0
    assert meta["file"].startswith("site/data/")
    assert meta["content_owner"] and meta["consumers"] and meta["load"]


def test_budgets_from_the_brief() -> None:
    assert SCHEMAS["records_index"]["x-eduintel"]["budget_bytes"] <= 1_500_000
    assert SCHEMAS["records_shard"]["x-eduintel"]["budget_bytes"] <= 500_000
    budget_sum = sum(SCHEMAS[n]["x-eduintel"]["budget_bytes"] for n in FILE_SCHEMAS if n != "records_shard")
    assert budget_sum < TOTAL_DATA_BUDGET, "single-file budgets must leave room for the shards"


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_embedded_examples_validate(name: str) -> None:
    examples = SCHEMAS[name].get("examples", [])
    assert examples, "every schema carries at least one example instance"
    for example in examples:
        assert errors_for(name, example) == []


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_no_forbidden_fields(name: str) -> None:
    found = FORBIDDEN_FIELDS.intersection(walk_property_names(SCHEMAS[name]))
    assert not found, f"forbidden verdict/ranking fields in schema: {sorted(found)}"


def _example(name: str) -> dict[str, Any]:
    return copy.deepcopy(SCHEMAS[name]["examples"][0])


def _mutations() -> list[tuple[str, str, Any]]:
    """(schema, description, mutate-function) triples that must be rejected."""

    def drop_provenance(d: dict) -> None:
        del d["provenance"]

    def wrong_schema_name(d: dict) -> None:
        d["schema"] = "eduintel/aggregates"

    def bad_hash(d: dict) -> None:
        d["provenance"]["corpus_sha256"] = "abc"

    def extra_index_value(d: dict) -> None:
        d["data"]["records"][0].append("unexpected")

    def reordered_columns(d: dict) -> None:
        cols = d["data"]["columns"]
        cols[0], cols[1] = cols[1], cols[0]

    def bad_record_id(d: dict) -> None:
        d["data"]["records"][0][0] = "EJ123"  # snapshot form is ERIC:EJ123

    def percent_share(d: dict) -> None:
        d["data"]["series"][0]["points"][0]["share"] = 45

    def low_support_edge(d: dict) -> None:
        d["data"]["edges"][0]["n_records"] = 4

    def causal_graph(d: dict) -> None:
        d["data"]["causal"] = True

    def person_entity(d: dict) -> None:
        d["data"]["records"][0]["entities"] = [[0, 3, "PERSON", None, "ner"]]

    def restricted_full_abstract(d: dict) -> None:
        d["data"]["records"][0]["abstract_display"]["text"] = " ".join(["word"] * 101)

    def restricted_not_excerpt(d: dict) -> None:
        d["data"]["records"][0]["abstract_display"]["is_excerpt"] = False

    def raw_abstract_field(d: dict) -> None:
        d["data"]["records"][0]["abstract"] = {"text": "full text"}

    def unknown_component(d: dict) -> None:
        d["data"]["components"][0]["component"] = "hedge_negation"

    def object_sentence(d: dict) -> None:
        d["data"]["records"][0]["sentences"] = [{"start": 0, "end": 21}]

    def ai_labels_without_disclosure(d: dict) -> None:
        d["data"]["components"][0]["label_provenance"]["text"] = "gold labels"

    def ranked_institutions(d: dict) -> None:
        d["data"]["ordering"] = "by_count"

    def quality_score(d: dict) -> None:
        d["data"]["profiles"][0]["quality_score"] = 3

    def wrong_pyodide(d: dict) -> None:
        d["data"]["versions"]["pyodide"] = "0.27.0"

    def no_prisma_disclaimer(d: dict) -> None:
        d["data"]["honesty_statement"] = "Follows PRISMA."

    def other_org_texts(d: dict) -> None:
        d["data"]["institution_subtypes"]["other_org"]["texts"] = ["Smith"]

    def person_names(d: dict) -> None:
        d["data"]["person"]["names"] = ["Smith"]

    def corpus_sample_without_record(d: dict) -> None:
        d["data"]["displacy_samples"][0]["synthetic"] = False

    def gates_without_contexts(d: dict) -> None:
        del d["data"]["gate_contexts"]

    def nan_like(d: dict) -> None:
        d["data"]["records"][0]["nltk"]["ttr"] = "NaN"

    def gap_cell_wrong_sentinel(d: dict) -> None:
        cell = next(c for c in d["data"]["cells"] if c["grid"] == "category_by_design_group")
        cell["grid"] = "category_by_population"  # design_group is a real id, not 'all'

    def gap_unknown_grid(d: dict) -> None:
        d["data"]["cells"][0]["grid"] = "category_by_population_by_design_group"

    def named_without_cues(d: dict) -> None:
        d["data"]["items"][0].update({"named_by_authors": True, "named_cues": []})

    def named_cues_without_flag(d: dict) -> None:
        d["data"]["items"][0].pop("named_by_authors")
        d["data"]["items"][0]["named_cues"] = ["k12"]

    def nltk_path_outside_nltk_data(d: dict) -> None:
        d["data"]["nltk_data"][0]["path"] = "data/vader_lexicon.zip"

    def nltk_path_traversal(d: dict) -> None:
        d["data"]["nltk_data"][0]["path"] = "nltk_data//vader_lexicon.zip"

    def stage_at_request_time(d: dict) -> None:
        d["data"]["screening"]["stages"][0]["applied_by"] = "netlify_function"

    def merged_n_band_value(d: dict) -> None:
        d["data"]["profiles"][0]["by_n_band"][0]["key"] = "not_known"

    def profile_share_positive(d: dict) -> None:
        d["data"]["profiles"][0]["share_positive"] = 0.5

    def limitation_rate(d: dict) -> None:
        d["data"]["profiles"][0]["reporting_cues"]["limitation_by_design_group"][0]["rate"] = 0.5

    def conflict_source_without_citation(d: dict) -> None:
        del d["data"]["groups"][0]["items"][0]["citation"]

    def conflict_side_with_share(d: dict) -> None:
        d["data"]["groups"][0]["sides"][0]["share"] = 0.5

    def gap_summary_score(d: dict) -> None:
        d["data"]["summary"]["gap_score"] = 1

    def empty_eval_spec_versions(d: dict) -> None:
        d["data"]["spec_versions"] = {}

    def unclassified_key_without_axis(d: dict) -> None:
        d["data"]["row_unclassified"][0]["key"] = "k12"

    def unknown_direction(d: dict) -> None:
        d["data"]["groups"][0]["items"][0]["direction"] = "inconclusive"

    return [
        ("aggregates", "envelope without provenance", drop_provenance),
        ("trends", "schema name of another file", wrong_schema_name),
        ("topics", "invalid corpus hash", bad_hash),
        ("records_index", "row longer than columns", extra_index_value),
        ("records_index", "columns reordered", reordered_columns),
        ("records_index", "ERIC id without the snapshot's ERIC: prefix", bad_record_id),
        ("trends", "percent instead of 0-1 share", percent_share),
        ("graph", "edge below minimum support 5", low_support_edge),
        ("graph", "graph claiming causality", causal_graph),
        ("records_shard", "PERSON entity exported", person_entity),
        ("records_shard", "sentence as object instead of tuple row", object_sentence),
        ("records_shard", "restricted excerpt over 100 words", restricted_full_abstract),
        ("records_shard", "restricted abstract not marked as excerpt", restricted_not_excerpt),
        ("records_shard", "raw abstract field", raw_abstract_field),
        ("evaluation", "component outside the agreed list", unknown_component),
        ("evaluation", "AI-assisted labels without disclosure", ai_labels_without_disclosure),
        ("institutions", "ranked institutions", ranked_institutions),
        ("evidence_profile", "quality score field", quality_score),
        ("build_info", "wrong Pyodide version", wrong_pyodide),
        ("flow", "missing not-PRISMA statement", no_prisma_disclaimer),
        ("records_shard", "NaN written as a string", nan_like),
        ("spacy_stats", "other_org surface texts listed", other_org_texts),
        ("spacy_stats", "PERSON names listed", person_names),
        ("spacy_stats", "null record_id on a non-synthetic sample", corpus_sample_without_record),
        ("entity_patterns", "gates without gate_contexts", gates_without_contexts),
        ("gap_matrix", "population-grid cell without the 'all' design sentinel", gap_cell_wrong_sentinel),
        ("gap_matrix", "unknown grid", gap_unknown_grid),
        ("future_work", "named_by_authors without named cues", named_without_cues),
        ("future_work", "named cues without named_by_authors", named_cues_without_flag),
        ("build_info", "NLTK zip path outside nltk_data/", nltk_path_outside_nltk_data),
        ("build_info", "NLTK zip path with an empty segment", nltk_path_traversal),
        ("flow", "screening stage run outside acquisition or build", stage_at_request_time),
        ("conflicts", "direction outside the shared enum", unknown_direction),
        ("gap_matrix", "row_unclassified key without its population:/design: axis", unclassified_key_without_axis),
        ("evidence_profile", "n band outside the spec values", merged_n_band_value),
        ("evidence_profile", "vote-count share field", profile_share_positive),
        ("evidence_profile", "limitation shown as a rate", limitation_rate),
        ("conflicts", "source link without its citation", conflict_source_without_citation),
        ("conflicts", "side with a share instead of counts", conflict_side_with_share),
        ("gap_matrix", "gap score in the summary", gap_summary_score),
        ("evaluation", "empty spec_versions", empty_eval_spec_versions),
    ]


@pytest.mark.parametrize(("name", "case", "mutate"), _mutations(), ids=[m[1] for m in _mutations()])
def test_known_bad_instances_are_rejected(name: str, case: str, mutate: Any) -> None:
    instance = _example(name)
    mutate(instance)
    assert errors_for(name, instance), f"{name}: '{case}' was accepted but must be rejected"


# --------------------------------------------------------------------------- part 2: built data (only if built)

DATA_FILES = sorted(DATA_DIR.rglob("*.json")) if DATA_DIR.is_dir() else []
NOT_BUILT = "site/data/ has no JSON files yet (run `python -m pipeline.build`); data validation skipped"


@pytest.mark.parametrize("path", DATA_FILES or [None], ids=lambda p: p.relative_to(DATA_DIR).as_posix() if p else "not-built")
def test_built_file_matches_schema_and_budget(path: Path | None) -> None:
    if path is None:
        pytest.skip(NOT_BUILT)
    rel = path.relative_to(DATA_DIR).as_posix()
    name = schema_name_for_data_file(rel)
    assert name in FILE_SCHEMAS, f"site/data/{rel} has no schema (expected schemas/{name}.schema.json)"
    raw = path.read_bytes()
    instance = json.loads(raw.decode("utf-8"))
    errors = errors_for(name, instance)
    assert not errors, f"site/data/{rel} violates {name}: " + "; ".join(errors[:20])
    budget = SCHEMAS[name]["x-eduintel"]["budget_bytes"]
    assert len(raw) <= budget, f"site/data/{rel} is {len(raw)} B, budget {budget} B"


def test_built_data_total_budget() -> None:
    if not DATA_FILES:
        pytest.skip(NOT_BUILT)
    total = sum(p.stat().st_size for p in DATA_DIR.rglob("*") if p.is_file())
    assert total <= TOTAL_DATA_BUDGET, f"site/data/ is {total} B, budget {TOTAL_DATA_BUDGET} B"


def test_built_index_and_shards_agree() -> None:
    if not DATA_FILES:
        pytest.skip(NOT_BUILT)
    index = _load(DATA_DIR / "records_index.json")["data"]
    col = {name: i for i, name in enumerate(index["columns"])}
    shard_ids: dict[int, list[str]] = {}
    for path in sorted((DATA_DIR / "records").glob("shard-*.json")):
        shard = _load(path)["data"]
        assert path.name == f"shard-{shard['shard']:03d}.json"
        shard_ids[shard["shard"]] = [r["record_id"] for r in shard["records"]]
    for row in index["records"]:
        rid, shard_no = row[col["record_id"]], row[col["shard"]]
        assert rid in shard_ids.get(shard_no, []), f"{rid} missing from shard {shard_no}"
    assert sum(len(v) for v in shard_ids.values()) == index["n_records"] == len(index["records"])


RESTRICTED_WORD_BUDGET = 100  # data/metadata/licences.json display_budget_words_per_restricted_record


def _words(text: str) -> int:
    return len(text.split())


def test_built_restricted_text_within_display_budget() -> None:
    """Restricted-tier abstracts: <= 100 words of their text across ALL files in site/data/.

    Text already inside the record's displayed excerpt is not double-counted.
    """
    if not DATA_FILES:
        pytest.skip(NOT_BUILT)
    excerpt: dict[str, str] = {}
    extra: dict[str, set[str]] = {}
    for path in sorted((DATA_DIR / "records").glob("shard-*.json")):
        for rec in _load(path)["data"]["records"]:
            shown = rec.get("abstract_display")
            if shown and shown["rights_tier"] == "restricted":
                excerpt[rec["record_id"]] = shown["text"]
                for claim in rec.get("claims", []):
                    extra.setdefault(rec["record_id"], set()).update({claim["subj"], claim["obj"]})

    def add(record_id: str, text: str | None) -> None:
        if text:
            extra.setdefault(record_id, set()).add(text)

    def load_optional(name: str) -> Any:
        p = DATA_DIR / f"{name}.json"
        return _load(p)["data"] if p.exists() else None

    if (conflicts := load_optional("conflicts")) is not None:
        for group in conflicts["groups"]:
            for item in group["items"]:
                add(item["record_id"], item["text"])
    if (future := load_optional("future_work")) is not None:
        for item in future["items"]:
            add(item["record_id"], item["text"])
    if (evaluation := load_optional("evaluation")) is not None:
        for comp in evaluation["components"]:
            for err in comp["error_examples"]:
                add(err["record_id"], err["text"])
    if (nltk_stats := load_optional("nltk_stats")) is not None:
        for term in (nltk_stats.get("kwic") or {}).get("terms", []):
            for line in term["lines"]:
                add(line["record_id"], " ".join([line["left"], line["match"], line["right"]]))
    if (spacy_stats := load_optional("spacy_stats")) is not None:
        for sample in spacy_stats["displacy_samples"]:
            if sample["record_id"] is not None:  # synthetic samples are not corpus text
                add(sample["record_id"], sample["text"])

    over = {}
    for rid, text in excerpt.items():
        outside = [t for t in extra.get(rid, set()) if t not in text]
        total = _words(text) + sum(_words(t) for t in outside)
        if total > RESTRICTED_WORD_BUDGET:
            over[rid] = total
    assert not over, f"{len(over)} restricted records exceed {RESTRICTED_WORD_BUDGET} displayed words, e.g. {sorted(over.items())[:5]}"


def test_excerpt_pattern_boundary() -> None:
    """The schema's excerpt rule accepts exactly 100 words and rejects 101."""
    instance = _example("records_shard")
    instance["data"]["records"][0]["abstract_display"]["text"] = " ".join(["word"] * 100)
    assert errors_for("records_shard", instance) == []
    instance["data"]["records"][0]["abstract_display"]["text"] += " extra"
    assert errors_for("records_shard", instance)


def test_document_level_error_example_needs_no_offsets() -> None:
    instance = _example("evaluation")
    instance["data"]["components"][0]["error_examples"] = [
        {"record_id": "ERIC:EJ123", "kind": "confusion", "level": "document", "gold": "survey",
         "predicted": "qualitative", "text": "Example title (schema fixture)"}]
    assert errors_for("evaluation", instance) == []


COUNT_ONLY_BLOCKS = {"other_org", "person", "researchers", "institution_subtypes"}
ALLOWED_TEXT_FIELDS = {"note", "source"}  # fixed caveat/provenance strings, never surface texts


def _count_only(node: Any, path: str) -> list[str]:
    """Return violations: anything other than counts (and fixed note/source strings)."""
    if not isinstance(node, dict):
        return [path]
    bad = []
    for key, sub in node.get("properties", {}).items():
        if key in ALLOWED_TEXT_FIELDS:
            continue
        if sub.get("$ref", "").endswith("#/$defs/count") or sub.get("type") == "integer":
            continue
        if sub.get("type") == "object":
            bad += _count_only(sub, f"{path}.{key}")
            continue
        bad.append(f"{path}.{key}")
    if node.get("additionalProperties", False) is not False:
        bad.append(f"{path} (additionalProperties)")
    return bad


def _find_properties(node: Any, names: set[str], path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "properties" and isinstance(value, dict):
                for prop, sub in value.items():
                    if prop in names:
                        yield f"{path}.{prop}", sub
            if key not in {"examples", "const", "enum"}:
                yield from _find_properties(value, names, f"{path}.{key}" if key != "properties" else path)
    elif isinstance(node, list):
        for item in node:
            yield from _find_properties(item, names, path)


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_person_and_other_org_blocks_are_counts_only(name: str) -> None:
    """ADR-0005: no schema may list PERSON names or other_org surface texts (which can hold
    mis-tagged author surnames). Such blocks may contain counts only."""
    violations = []
    for path, sub in _find_properties(SCHEMAS[name], COUNT_ONLY_BLOCKS):
        violations += _count_only(sub, path)
    assert not violations, f"non-count fields in count-only blocks: {violations}"


def test_built_gates_reference_known_contexts() -> None:
    if not DATA_FILES:
        pytest.skip(NOT_BUILT)
    path = DATA_DIR / "entity_patterns.json"
    if not path.exists():
        pytest.skip("entity_patterns.json not built")
    data = _load(path)["data"]
    missing = sorted(set(data.get("gates", {}).values()) - set(data.get("gate_contexts", {})))
    assert not missing, f"gates refer to unknown gate_contexts: {missing}"


# --------------------------------------------------------------------------- 1.1.0 contract checks on built data
# Each check applies once the built file declares the minor version that introduced the rule, so a
# build made before the change (1.0.0 files) still passes, and the next build is held to the rule.

def _minor(doc: dict[str, Any]) -> tuple[int, int]:
    major, minor, *_ = (int(x) for x in doc["schema_version"].split("."))
    return major, minor


def _built(name: str) -> dict[str, Any]:
    path = DATA_DIR / f"{name}.json"
    if not path.exists():
        pytest.skip(f"site/data/{name}.json not built")
    return _load(path)


def test_built_nltk_data_paths_resolve() -> None:
    """build_info >= 1.1.0: path is 'nltk_data/' + package + '.zip' and the zip is in the publish directory."""
    doc = _built("build_info")
    if _minor(doc) < (1, 1):
        pytest.skip("build_info built before 1.1.0 (flat path rule)")
    for entry in doc["data"]["nltk_data"]:
        assert entry["path"] == f"nltk_data/{entry['package']}.zip", entry
        assert (REPO / "site" / entry["path"]).is_file(), f"site/{entry['path']} missing"


def test_built_gap_cells_name_their_grid() -> None:
    """gap_matrix >= 1.1.0: every cell names its grid; each grid covers its full row x column set."""
    doc = _built("gap_matrix")
    if _minor(doc) < (1, 1):
        pytest.skip("gap_matrix built before 1.1.0 (no grid field)")
    data = doc["data"]
    assert all("grid" in c for c in data["cells"])
    pop = {(c["category"], c["population"]) for c in data["cells"] if c["grid"] == "category_by_population"}
    des = {(c["category"], c["design_group"]) for c in data["cells"] if c["grid"] == "category_by_design_group"}
    rows = set(data["rows"])
    assert {r for r, _ in pop} <= rows and {r for r, _ in des} <= rows
    assert {p for _, p in pop} <= set(data["populations"])
    assert {g for _, g in des} <= set(data["design_groups"])
    axes = {"population": set(data["populations"]), "design": set(data["design_groups"])}
    for entry in data["row_unclassified"]:
        axis, col = entry["key"].split(":", 1)
        assert col in axes[axis], entry


def test_built_flow_stages_sum_to_excluded() -> None:
    """flow >= 1.1.0 with stages: screening.excluded is the per-key sum over stages."""
    doc = _built("flow")
    stages = doc["data"]["screening"].get("stages")
    if not stages:
        pytest.skip("flow has no screening stages")
    total: dict[str, int] = {}
    for st in stages:
        for k, v in st["excluded"].items():
            total[k] = total.get(k, 0) + v
    assert total == doc["data"]["screening"]["excluded"]


# --------------------------------------------------------------------------- 1.2.0 contract checks on built data

PROFILE_DIRECTIONS = ["positive", "null", "negative", "mixed", "unclear", "not_stated"]
PROFILE_N_BANDS = ["lt30", "30_99", "100_499", "ge500", "not_reported", "not_applicable"]


def test_built_evidence_profiles_are_complete() -> None:
    """evidence_profile >= 1.2.0: every facet lists every value (zeros included) in the spec order, each facet sums
    to n_records, cross tables are complete, and the minimum-n flags follow the spec (evidence_profile_spec)."""
    doc = _built("evidence_profile")
    if _minor(doc) < (1, 2):
        pytest.skip("evidence_profile built before 1.2.0")
    groups = _built("gap_matrix")["data"]["design_groups"]
    for p in doc["data"]["profiles"]:
        cat, n = p["category"], p["n_records"]
        assert [x["key"] for x in p["by_n_band"]] == PROFILE_N_BANDS, cat
        assert [x["key"] for x in p["by_direction"]] == PROFILE_DIRECTIONS, cat
        assert [x["key"] for x in p["label_confidence"]] == ["high", "medium", "low"], cat
        assert [x["key"] for x in p["by_design_confidence"]] == ["high", "medium", "low", "unclassified"], cat
        assert [x["key"] for x in p["by_design_group"]] == groups, cat
        for facet in ("by_n_band", "by_direction", "by_design", "by_design_group", "by_design_confidence",
                      "by_paradigm"):
            assert sum(x["n"] for x in p[facet]) == n, f"{cat}.{facet} does not sum to n_records"
        expected_conf = 0 if cat == "unclassified" else n  # no category label, so no label confidence
        assert sum(x["n"] for x in p["label_confidence"]) == expected_conf, cat
        years = [y["year"] for y in p["by_year"]]
        assert years == list(range(years[0], years[-1] + 1)) and sum(y["n"] for y in p["by_year"]) == n, cat
        assert p["chartable"] == (n >= 5) and p["cross_tables_shown"] == (n >= 20), cat
        if p["cross_tables_shown"]:
            assert {(c["row"], c["col"]) for c in p["n_band_by_direction"]} == \
                {(b, d) for b in PROFILE_N_BANDS for d in PROFILE_DIRECTIONS}, cat
            assert {(c["row"], c["col"]) for c in p["design_group_by_direction"]} == \
                {(g, d) for g in groups for d in PROFILE_DIRECTIONS}, cat
            assert sum(c["n"] for c in p["n_band_by_direction"]) == n, cat
            assert sum(c["n"] for c in p["design_group_by_direction"]) == n, cat
        else:
            assert p["n_band_by_direction"] == [] and p["design_group_by_direction"] == [], cat
        assert p["reporting_cues"]["causal_language_nonexperimental"] == p["causal_wording_non_experimental"], cat


def test_built_conflict_sides_match_items() -> None:
    """conflicts >= 1.2.0: every item links its source; sides count exactly the listed items."""
    doc = _built("conflicts")
    if _minor(doc) < (1, 2):
        pytest.skip("conflicts built before 1.2.0")
    for g in doc["data"]["groups"]:
        assert all({"doi", "source_url", "citation"} <= set(i) for i in g["items"]), g["category"]
        shown = {}
        for i in g["items"]:
            shown[i["direction"]] = shown.get(i["direction"], 0) + 1
        sides = {s["direction"]: s["n_shown"] for s in g["sides"]}
        assert set(shown) <= set(sides), f"{g['category']}: a listed direction has no side"
        assert all(n == shown.get(direction, 0) for direction, n in sides.items()), g["category"]
        assert all(s["n_shown"] <= s["n_total"] for s in g["sides"]), g["category"]


def test_built_gap_summary_matches_cells() -> None:
    """gap_matrix >= 1.2.0: the summary exists and its flagged count equals the flagged cells."""
    doc = _built("gap_matrix")
    if _minor(doc) < (1, 2):
        pytest.skip("gap_matrix built before 1.2.0")
    data = doc["data"]
    flagged = sum(1 for c in data["cells"] if c["signal"] in ("low_count_vs_expected", "zero_count_vs_expected"))
    sm = data["summary"]
    assert sm["cells_flagged"] == flagged
    assert sm["cells_hatched_low_confidence"] <= sm["cells_eligible"] <= len(data["cells"])
    assert set(sm["rows_reliable"]) <= set(data["rows"])


def test_built_evaluation_names_its_rule_versions() -> None:
    """evaluation >= 1.2.0: the scored rule versions are recorded."""
    doc = _built("evaluation")
    if _minor(doc) < (1, 2):
        pytest.skip("evaluation built before 1.2.0")
    assert doc["data"].get("spec_versions"), "evaluation.json does not record the scored spec versions"
