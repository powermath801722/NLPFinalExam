# JSON Schema validation in tests (jsonschema, or a small hand-written validator)

**Owner:** Quality (`qa-engineer`), with Architect (schemas) · **Verified:** 2026-12-03 against python-jsonschema.readthedocs.io (stable, jsonschema 4.26.0) via Firecrawl. PyPI latest: **jsonschema 4.26.0**. Not installed in the local `.venv` on 2026-12-03 (`ModuleNotFoundError`).

## Why

Every file in `site/data/` is a contract between the Python build and the JS front end. `CLAUDE.md` §6 requires these files to follow the schemas in `schemas/`, and `docs/technical-recommendations.md` §4.4 says the build "fails loudly" if any JSON fails schema validation. Tests enforce the same thing independently.

## jsonschema library: the essentials

* `jsonschema.validate(instance, schema)` raises `ValidationError` on the first error. It **first checks that the schema itself is valid**, which is convenient but repeats work in loops.
* For many instances, build a validator once: `Draft202012Validator(schema)`. Then use `.is_valid(x)` for a boolean, `.validate(x)` to raise, or `.iter_errors(x)` to get **all** errors (best for useful test failure messages).
* `Draft202012Validator.check_schema(schema)` validates the schema against its metaschema; run it as its own test.
* Validators exist for Drafts 3, 4, 6, 7, 2019-09 and 2020-12. Declare `"$schema"` in each schema so the right one is chosen.
* **`format` is not enforced by default** (per the specification). Pass `format_checker=Draft202012Validator.FORMAT_CHECKER` to enforce formats such as `date` or `uri`. Some formats need extra packages; the docs list them under format-specific notes.

```python
# tests/integration/test_site_data_schemas.py
import json, pathlib, pytest
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAIRS = [  # data file -> schema (Architect owns schemas/)
    ("site/data/build_info.json",       "schemas/build_info.schema.json"),
    ("site/data/evaluation.json",       "schemas/evaluation.schema.json"),
    ("site/data/entity_patterns.json",  "schemas/entity_patterns.schema.json"),
    ("site/data/graph.json",            "schemas/graph.schema.json"),
]

@pytest.mark.parametrize("schema_path", sorted({s for _, s in PAIRS}))
def test_schema_is_valid(schema_path):
    Draft202012Validator.check_schema(json.loads((ROOT / schema_path).read_text()))

@pytest.mark.parametrize("data_path,schema_path", PAIRS)
def test_site_data_matches_schema(built_site, data_path, schema_path):
    schema = json.loads((ROOT / schema_path).read_text())
    v = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    instance = json.loads((built_site / pathlib.Path(data_path).relative_to("site")).read_text())
    errors = sorted(v.iter_errors(instance), key=lambda e: list(e.path))
    assert not errors, "\n".join(f"{list(e.path)}: {e.message}" for e in errors[:20])
```

## Beyond structure: semantic assertions schemas cannot express

```python
def test_evaluation_reports_n_and_disclosure(built_site):
    ev = json.loads((built_site / "data/evaluation.json").read_text())
    for label, m in ev["entities"].items():
        assert m["n_gold"] > 0 and 0 <= m["f1"] <= 1, label
    if ev["annotation"]["source"] != "human":
        assert ev["annotation"]["disclosure"] == "AI-assisted reference labels, not human gold"

def test_every_record_has_provenance(built_site):
    for rec in json.loads((built_site / "data/index.json").read_text())["records"]:
        assert {"source", "source_id", "query_id", "retrieved_at", "licence_note"} <= rec.keys()
```

(Field names here are illustrative; use the names fixed in `schemas/` by Architect.)

## Option B: a hand-written validator (if no dependency is wanted)

The build pins only NLTK, spaCy, the model wheel and scikit-learn. If adding `jsonschema` as a **test-only** dependency is rejected, a 30-line checker covers the types EDUINTEL uses:

```python
def check(instance, spec, path="$"):
    """spec: {"type": dict, "required": {...}, "props": {k: spec}, "items": spec, "enum": [...]}"""
    errs = []
    t = spec.get("type")
    if t and not isinstance(instance, t):
        return [f"{path}: expected {t.__name__}, got {type(instance).__name__}"]
    if "enum" in spec and instance not in spec["enum"]:
        errs.append(f"{path}: {instance!r} not in {spec['enum']}")
    if isinstance(instance, dict):
        for k in spec.get("required", ()):
            if k not in instance: errs.append(f"{path}: missing {k}")
        for k, sub in spec.get("props", {}).items():
            if k in instance: errs += check(instance[k], sub, f"{path}.{k}")
    if isinstance(instance, list) and "items" in spec:
        for i, x in enumerate(instance): errs += check(x, spec["items"], f"{path}[{i}]")
    return errs
```

Trade-off: it is simple and dependency-free, but it duplicates the schema in Python and can drift from `schemas/*.json`. Prefer `jsonschema` in `requirements-dev.txt` (it is not needed at build time) so tests and the JSON Schema files stay one source of truth.

## Sources

* jsonschema, "Schema Validation" (validate, Validator protocol, versioned validators, `check_schema`, format checking off by default): https://python-jsonschema.readthedocs.io/en/stable/validate/. Verified: 2026-12-03.
* Version: https://pypi.org/pypi/jsonschema/json → 4.26.0. Verified: 2026-12-03.
* `CLAUDE.md` §6 and §9; `docs/technical-recommendations.md` §4.4; `docs/evaluation-and-benchmarks.md` §2.2–3. Verified: 2026-12-03.

## How this applies to EDUINTEL

* Schema tests run on the fixture build (fast) and again on the full build in Phase 9.
* Pair every schema test with at least one **negative** test: a deliberately broken instance must fail. This proves the schema is not vacuously permissive (for example missing `required` or `additionalProperties`).
* The disclosure assertion turns the "AI-assisted reference labels" rule into an executable check.
