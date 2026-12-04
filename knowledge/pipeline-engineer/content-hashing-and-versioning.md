# Content hashing with `hashlib` (corpus hash, file hashes, `build_info`)

Verified: 2026-12-03 (docs.python.org/3/library/hashlib.html read via Firecrawl; helpers tested locally with Python 3.13)

## What the Python docs say

- **Constructors.** `hashlib` provides named constructors such as `sha256()`, plus `hashlib.new(name, ...)`.
  - All constructors take a keyword-only `usedforsecurity` argument (added in 3.9).
  - SHA-3 and SHAKE constructors were added in 3.6.
- **Streaming.** A hash object is fed with `update(data)` (bytes), and `hexdigest()` returns the digest as hex.
- **`hashlib.file_digest(fileobj, digest, /)`** returns "a digest object that has been updated with contents of file object".
  - `fileobj` must be "opened for reading in binary mode" and in blocking mode.
  - `digest` may be an algorithm name string, a constructor, or a callable that returns a hash object.
  - The function "may bypass Python's I/O and use the file descriptor" directly, so the file object is in an unknown state afterwards and the caller closes it.
  - It is available since Python 3.11, which covers EDUINTEL's 3.13.
- **Algorithm choice.** SHA-256 is the conventional choice. pip also recommends sha256 for hash-checking (see `reproducible-builds-pinning-and-hashes.md`). MD5 and SHA-1 are not suitable where collision resistance matters.

## Three hashes EDUINTEL should record

1. **Per-file hash.**
   - For every file in `site/data/` and `site/nltk_data/`, record the sha256 of the exact bytes written. `write_json` returns it (see `deterministic-json-export.md`).
   - For other files: `hashlib.file_digest(f, "sha256").hexdigest()` with `open(path, "rb")`.
2. **Snapshot (corpus) hash.** A single digest identifying the input snapshot in `data/raw/`.
   - Hash the files in a **sorted** order of their relative POSIX paths.
   - Include each path and length so that renames and concatenation ambiguities change the digest:

   ```python
   import hashlib
   from pathlib import Path

   def tree_sha256(root: Path) -> str:
       h = hashlib.sha256()
       for p in sorted(x for x in root.rglob("*") if x.is_file()):
           rel = p.relative_to(root).as_posix().encode("utf-8")
           with p.open("rb") as f:
               fd = hashlib.file_digest(f, "sha256").digest()
           h.update(len(rel).to_bytes(4, "big") + rel + fd)
       return h.hexdigest()
   ```

   - `sorted()` on `Path` objects orders the paths deterministically on a given OS. Using `as_posix()` keeps the digest platform-independent, except that case-sensitivity differences between filesystems could reorder the paths. Skip editor and OS junk (`.DS_Store`) explicitly.
   - The acquisition manifest (`data/metadata/manifest.json`) already records per-page hashes. The tree hash is what `build_info.json` cites as `corpus_sha256`.
3. **Output (build) hash.**
   - Compute `tree_sha256(site/data)`, excluding the volatile `build_info.json`.
   - If the snapshot hash and the pins are equal but the output hash differs, the build is non-deterministic. Investigate it.

## Uses beyond integrity

- **Cache-busting.** The front end can request `records.<first-12-hex>.json`, or append `?v=<hash>`, so long-lived CDN caching is safe. Netlify's atomic deploys keep the old and new files coherent.
- **Record identity.** `sha256(normalised_title + year)` can key records that lack DOIs, but it must stay secondary to source IDs and be logged in the dedup log.
- **Pattern parity.** Hash `site/data/entity_patterns.json` and show the hash on the methodology page. The JS matcher and the build then visibly use the same pattern set.

## Pitfalls

- Hash **bytes**, never `str(obj)` or `repr(obj)` of Python structures. Their formatting is not a stable contract.
- Text-mode reads translate newlines on some platforms. Always read and write in binary mode (`"rb"`, `write_bytes`).
- `hash()` (the built-in) is salted per process for strings. Never use it for persistent IDs.
- A hash proves integrity, not provenance. Pair it with the manifest (query, timestamp, source), as in the dataset-expert's provenance note.

## How this applies to EDUINTEL

- **`pipeline/build.py`:**
  - at start, computes `corpus_sha256 = sha256(Path("data/raw/snapshot-YYYY-MM-DD.json").read_bytes())` (the single snapshot file, ADR-0001) and fails if it differs from `snapshot_sha256` in `data/metadata/manifest.json`;
  - at the end, writes `site/data/build_info.json` with:
    - `pipeline_version`;
    - `snapshot_date`;
    - `corpus_sha256`;
    - `output_sha256`;
    - per-file `{sha256, bytes}`;
    - library versions: Python, nltk, spaCy, `en_core_web_sm`, scikit-learn;
    - NLTK resource hashes;
    - a volatile `built_at` field and `BUILD_ID` from Netlify's env, excluded from the output hash.
- **The About/Methodology page** shows the snapshot hash prefix and the date, so users can cite the exact corpus version.
- **`tests/test_determinism.py`:** builds the fixture twice and asserts equal `output_sha256`.

## Sources

- Python 3 docs, `hashlib` (constructors, `usedforsecurity`, `file_digest`): https://docs.python.org/3/library/hashlib.html (Verified: 2026-12-03)
- Python 3 docs, `pathlib` (`rglob`, `as_posix`): https://docs.python.org/3/library/pathlib.html (consulted; not re-fetched today)
- Netlify, Deploy overview (atomic deploys): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
