# Deterministic JSON export (`sort_keys`, `separators`, `ensure_ascii`, `allow_nan`)

Verified: 2026-12-03 (docs.python.org/3/library/json.html read via Firecrawl; snippet tested locally with Python 3.13)

## Why it matters

- **Same input, same bytes.** The site's JSON must be byte-identical when the snapshot and code are unchanged.
- **This enables:**
  - meaningful diffs in review;
  - stable content hashes in `build_info.json`;
  - a cheap regression test (build twice, compare hashes).

## What the Python docs say (`json.dump` / `json.dumps`)

- **`sort_keys`:** "If `True`, dictionaries will be outputted sorted by key." The encoder docs add that this "is useful for regression tests to ensure that JSON serializations can be compared on a day-to-day basis". The default is `False`, which keeps dict insertion order. That is deterministic only if every code path inserts keys in the same order.
- **`separators`:** an `(item_separator, key_separator)` tuple.
  - The default is `(', ', ': ')` if `indent` is `None`, and `(',', ': ')` otherwise.
  - "To get the most compact JSON representation, you should specify `(',', ':')` to eliminate whitespace."
- **`indent`:** `None` (the default) "selects the most compact representation". A positive integer pretty-prints.
- **`ensure_ascii`:** default `True`, which escapes all non-ASCII and non-printable characters. With `False`, characters are output as-is. Either choice is deterministic. `False` gives smaller, human-readable UTF-8, so the file must then be written as UTF-8 explicitly.
- **`allow_nan`:** default `True`, which emits `NaN`/`Infinity`. The docs note that this "is not JSON specification compliant", and JavaScript's `JSON.parse` rejects these tokens. With `False`, out-of-range floats (`nan`, `inf`, `-inf`) "will result in a ValueError".

## Tested helper (2026-12-03)

```python
import hashlib, json
from pathlib import Path

def dumps_canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def write_json(path: Path, obj) -> str:
    data = dumps_canonical(obj) + b"\n"
    path.write_bytes(data)                 # bytes: no platform newline translation
    return hashlib.sha256(data).hexdigest()
```

Local checks, all passed:

- Two dicts with different insertion order gave identical bytes.
- The output was `{"a":[3,2],"b":1,"t":"Évaluation"}`. Lists keep their order and keys are sorted.
- Plain `json.dumps` without `sort_keys` gave different strings for the two insertion orders.
- `float("nan")` raised `ValueError`.
- The file hash recomputed with `hashlib.file_digest` matched the hash returned by `write_json`.

## Things `sort_keys` does not fix

- **List order.** Lists keep the order you build them in. Sort every list explicitly:
  - records by `id`;
  - terms by (−count, term);
  - entities by (start, end, label).
  Always add a total tiebreaker, because Python's sort is stable but equal counts would otherwise inherit an upstream order.
- **Sets.** `json` cannot serialise them. Convert with `sorted(s)`, never `list(s)`, because set iteration order for strings varies between runs with hash randomisation.
- **Floats.** `json` writes Python's `repr`, which is deterministic for a given value. Values computed with different library versions or summation orders may differ in the last bits. Round at export, for example `round(x, 4)`, and pin library versions. This is a recommendation, not a documented guarantee.
- **Timestamps.**
  - A build time inside each data file makes every build differ.
  - Put volatile fields (build time, `BUILD_ID`) only in `build_info.json`, and leave them out of the reproducibility hash.
  - The `snapshot_date` comes from the snapshot manifest, not from `datetime.now()`.
- **Non-string keys.** `json` converts int keys to strings. Combining int and str keys with `sort_keys=True` raises `TypeError`, so use string keys throughout.
- **Library objects.** Never dump spaCy or NLTK objects directly. Convert them to plain dicts, lists, str, int, float, bool and None first.

## How this applies to EDUINTEL

- **`pipeline/export/` writes all JSON through `write_json`.**
  - Its returned sha256 goes into `build_info.json` under `files: {path: {sha256, bytes}}`.
  - Use compact separators for data, which is also smaller on the CDN. Use `indent=2` only for small human-facing files such as `build_info.json`, still with `sort_keys=True`.
- **Schema validation** (`schemas/`) runs before writing, and the build fails on any violation.
- **Regression test in `tests/`:** run the export twice on the fixture and assert identical hashes for every file except the volatile fields in `build_info.json`.
- **Front end:** it receives valid, strict JSON only, because `allow_nan=False` guarantees `JSON.parse` never sees `NaN`.

## Sources

- Python 3 docs, `json`: https://docs.python.org/3/library/json.html (Verified: 2026-12-03)
- Python 3 docs, `hashlib.file_digest`: https://docs.python.org/3/library/hashlib.html#hashlib.file_digest (Verified: 2026-12-03)
- Local test script (scratch, not in repo): `/tmp/claude-0/s/026955201255/scratchpad/kb/detjson.py`, output `ok 33c45c953db08201 36`
