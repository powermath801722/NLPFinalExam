"""Stage the browser copies of the NLTK core and its data zips into ``site/``.

Copies (byte for byte, generated, never hand-edited):

* ``nlp/nltk_core.py``                      -> ``site/py/nltk_core.py``
* ``nlp/nltk_data/<sub>/<name>.zip`` (x3)   -> ``site/nltk_data/<sub>/<name>.zip``

The relative layout of the zips is kept (``tokenizers/``, ``corpora/``,
``sentiment/``) because ``site/js/pyodide-worker.mjs`` mounts them under
``/nltk_data`` with the same layout. ``SHA256SUMS`` is copied too and every copy is
verified against it. Pipeline calls :func:`stage` from ``pipeline/export``.

Usage: ``python scripts/dev/stage_browser_assets.py [--root REPO_ROOT]``
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path

ZIPS = (
    "tokenizers/punkt_tab.zip",
    "corpora/stopwords.zip",
    "sentiment/vader_lexicon.zip",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _expected(sums_file: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            out[name.strip()] = digest
    return out


def stage(root: Path) -> list[Path]:
    """Copy the core and data zips into ``root/site``; return the written paths."""
    src_data = root / "nlp" / "nltk_data"
    sums = _expected(src_data / "SHA256SUMS")
    written: list[Path] = []

    core_dst = root / "site" / "py" / "nltk_core.py"
    core_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "nlp" / "nltk_core.py", core_dst)
    written.append(core_dst)

    for rel in ZIPS:
        src, dst = src_data / rel, root / "site" / "nltk_data" / rel
        if _sha256(src) != sums[rel]:
            raise ValueError(f"{src}: SHA-256 does not match nlp/nltk_data/SHA256SUMS")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        if _sha256(dst) != sums[rel]:
            raise ValueError(f"{dst}: copy does not match SHA256SUMS")
        written.append(dst)

    sums_dst = root / "site" / "nltk_data" / "SHA256SUMS"
    shutil.copyfile(src_data / "SHA256SUMS", sums_dst)
    written.append(sums_dst)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    for path in stage(parser.parse_args().root):
        print(f"staged {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
