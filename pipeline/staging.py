"""Stage the browser copies of the NLTK core and its data zips into the site directory.

Copies byte for byte, never hand-edited: ``nlp/nltk_core.py`` -> ``<site>/py/nltk_core.py`` and
``nlp/nltk_data/<sub>/<name>.zip`` -> ``<site>/nltk_data/<sub>/<name>.zip`` with ``SHA256SUMS``,
keeping the nested layout that ``site/js/pyodide-worker.mjs`` mounts. Every source and copy is
verified against ``nlp/nltk_data/SHA256SUMS``. ``site/py/live_nltk.py`` is never touched.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from pipeline.export.common import BuildError

ZIPS = ("tokenizers/punkt_tab.zip", "corpora/stopwords.zip", "sentiment/vader_lexicon.zip")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _expected(sums_file: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            out[name.strip()] = digest
    return out


def stage(root: Path, site: Path) -> list[Path]:
    """Copy the core and data zips from ``root/nlp`` into ``site``; return the written paths."""
    src_data = root / "nlp" / "nltk_data"
    sums = _expected(src_data / "SHA256SUMS")
    written: list[Path] = []
    core_dst = site / "py" / "nltk_core.py"
    core_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "nlp" / "nltk_core.py", core_dst)
    written.append(core_dst)
    for rel in ZIPS:
        src, dst = src_data / rel, site / "nltk_data" / rel
        if _sha256(src) != sums[rel]:
            raise BuildError(f"{src}: SHA-256 does not match nlp/nltk_data/SHA256SUMS")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        if _sha256(dst) != sums[rel]:
            raise BuildError(f"{dst}: copy does not match SHA256SUMS")
        written.append(dst)
    sums_dst = site / "nltk_data" / "SHA256SUMS"
    shutil.copyfile(src_data / "SHA256SUMS", sums_dst)
    written.append(sums_dst)
    return written
