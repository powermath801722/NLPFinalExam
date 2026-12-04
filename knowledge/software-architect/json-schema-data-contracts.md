# JSON Schema (draft 2020-12) for the build-to-browser data contracts

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 (json-schema.org via Firecrawl; the Python `jsonschema` package via PyPI and a local test)

## Why schemas

The Python build and the vanilla-JS front end never share code; they share **files**. A JSON Schema per file type turns "the shape we agreed on" into something the build can check mechanically. The technical recommendations already require that the build "fails loudly ... if any JSON fails schema validation" (`docs/technical-recommendations.md` §4.4).

## Draft 2020-12 essentials

From [json-schema.org, Draft 2020-12](https://json-schema.org/draft/2020-12):

- Meta-schema URI: `https://json-schema.org/draft/2020-12/schema`. Core and Validation specs published 16 June 2022 (`draft-bhutton-json-schema-01` and `draft-bhutton-json-schema-validation-01`).
- Changes from 2019-09 that matter to us: `items`/`additionalItems` were replaced by **`prefixItems` and `items`** (tuple validation); `$dynamicRef`/`$dynamicAnchor` replaced `$recursiveRef`/`$recursiveAnchor`; regular expressions are expected to support Unicode; `format` was split into **format-annotation** and **format-assertion** vocabularies (so by default `"format": "date"` is an annotation, not a check).

From [Understanding JSON Schema, The basics](https://json-schema.org/understanding-json-schema/basics):

- `{}` (or `true`) accepts any JSON; `false` accepts nothing.
- `type` restricts the JSON type (`"string"`, `"integer"`, `"number"`, `"object"`, `"array"`, `"boolean"`, `"null"`).
- Declare the dialect with `$schema`: it is not required, but the guide says it "should always be used in the real world".
- Give each schema a unique `$id` URI (it does not need to resolve).

Object keywords ([Understanding JSON Schema, object](https://json-schema.org/understanding-json-schema/reference/object), read as a summary): `properties`, `required`, `additionalProperties`, `patternProperties`, `propertyNames` and `unevaluatedProperties`.

## A contract for one Explorer index row

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://eduintel.invalid/schemas/index-entry.schema.json",
  "title": "Explorer index entry",
  "type": "object",
  "properties": {
    "id":     { "type": "string", "pattern": "^(W\\d+|E[DJ]\\d+)$" },
    "title":  { "type": "string", "minLength": 1 },
    "year":   { "type": "integer", "minimum": 2015, "maximum": 2026 },
    "source": { "enum": ["openalex", "eric"] },
    "design": { "type": "array", "items": { "type": "string" }, "uniqueItems": true },
    "shard":  { "type": "integer", "minimum": 0 }
  },
  "required": ["id", "title", "year", "source", "shard"],
  "additionalProperties": false
}
```

`additionalProperties: false` is deliberate: a misspelled key (`"yaer"`) fails the build instead of silently disappearing from the UI. The ID pattern (OpenAlex `W…`, ERIC `ED…`/`EJ…`) must be confirmed against the actual snapshot by the dataset expert.

## Validating in the build (Python)

The `jsonschema` package (4.26.0 on PyPI, `requires_python >=3.10`) states "Full support for Draft 2020-12" via `Draft202012Validator` ([python-jsonschema README](https://github.com/python-jsonschema/jsonschema)).

```python
# pipeline/export/validate.py
import json
from pathlib import Path
from jsonschema import Draft202012Validator

def validate_file(data_path: Path, schema_path: Path) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)          # the schema itself is valid
    validator = Draft202012Validator(schema)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    rows = data["rows"] if isinstance(data, dict) and "rows" in data else [data]
    return [f"{data_path.name}[{i}] {'/'.join(map(str, e.path))}: {e.message}"
            for i, row in enumerate(rows) for e in validator.iter_errors(row)]
```

We ran the schema above with jsonschema 4.26.0 on 2026-12-03 (in a scratch directory, not the project venv). A valid row produced no errors; a bad row produced, for example: `'scopus' is not one of ['openalex', 'eric']`, `2031 is greater than the maximum of 2026`, `'' should be non-empty`, and `Additional properties are not allowed ('extra' was unexpected)`.

## Contract conventions for EDUINTEL

| Convention | Rule |
|---|---|
| Location | `schemas/<file>.schema.json`; copied to `site/data/v/<hash>/schemas/` so the front end and reviewers can read them |
| Envelope | Every top-level file is an object: `{"schema_version": "1.0.0", "data_version": "<hash>", "generated_by": "...", "rows": [...]}` or a page-specific body |
| Versioning | Semantic version per file type: add an optional field = minor; remove/rename/retype = major (front end must be updated in the same PR) |
| Units and labels | Fields that are exploratory carry it in the name or metadata (`vader_compound_sentence_mean`, `"method_note": "exploratory"`); no single "evidence score" field exists |
| Provenance | `label_source` on any classification: `"rule"`, `"model"`, `"human"`, `"ai_assisted"`; AI-assisted labels are never called human gold |
| Nulls | Use `null` for "not available" and document it with `"type": ["string", "null"]`; never use empty strings as missing |

## How this applies to EDUINTEL

- Add `jsonschema` (pinned) to `requirements.txt`; it runs only in the Netlify build and locally, never in the browser.
- `pipeline/build.py` validates every file in `site/data/v/<hash>/` before exiting; any error fails the deploy with the first 20 messages printed.
- Unit tests in `tests/unit/` keep one valid and several invalid fixtures per schema, so a schema change that accidentally loosens a rule is caught.
- The front end does not validate at runtime (no extra dependency), but `fetchJSON()` checks `schema_version` against the major version it supports and shows a clear error on mismatch.

## Sources

- JSON Schema Draft 2020-12 (specification index): https://json-schema.org/draft/2020-12 (Verified: 2026-12-03 via Firecrawl)
- Understanding JSON Schema, The basics: https://json-schema.org/understanding-json-schema/basics (Verified: 2026-12-03 via Firecrawl)
- Understanding JSON Schema, object (summary only): https://json-schema.org/understanding-json-schema/reference/object (Verified: 2026-12-03 via Firecrawl)
- python-jsonschema README: https://github.com/python-jsonschema/jsonschema (Verified: 2026-12-03 via raw.githubusercontent.com)
- PyPI jsonschema: https://pypi.org/project/jsonschema/ (Verified: 2026-12-03, version 4.26.0)
