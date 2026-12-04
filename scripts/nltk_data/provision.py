"""Provision the NLTK data that EDUINTEL needs, once, into ``nlp/nltk_data/``.

This is a **developer step** (network allowed). The Netlify build and the browser
never download NLTK data: the build reads the vendored zips from ``nlp/nltk_data/``
and Pipeline copies the same zips to ``site/nltk_data/`` for Pyodide.

What it does
------------
1. ``nltk.download()`` of ``punkt_tab``, ``stopwords`` and ``vader_lexicon`` into a
   temporary directory (the NLTK data index serves the *current* package; packages
   are not versioned with the library, see ``knowledge/nltk-expert/nltk-data-and-security.md``).
2. Re-packs each package as a small, deterministic zip in the layout NLTK expects,
   keeping **English only** for ``punkt_tab`` and ``stopwords``:

   * ``nlp/nltk_data/tokenizers/punkt_tab.zip``  -> ``punkt_tab/README``, ``punkt_tab/english/*``
   * ``nlp/nltk_data/corpora/stopwords.zip``     -> ``stopwords/README``, ``stopwords/english``
   * ``nlp/nltk_data/sentiment/vader_lexicon.zip`` -> ``vader_lexicon/*`` (unchanged content)

   Zip entries are sorted and carry a fixed timestamp, so re-running on the same
   upstream data yields byte-identical zips.
3. Writes ``nlp/nltk_data/SHA256SUMS`` and ``nlp/nltk_data/MANIFEST.json`` (upstream
   package checksums, NLTK version, provisioning date, sizes).
4. Verifies each resource with ``nltk.data.find(..., paths=[DIR])`` and a smoke test.

Usage (from the repository root)::

    .venv/bin/python scripts/nltk_data/provision.py            # download + repack + verify
    .venv/bin/python scripts/nltk_data/provision.py --verify   # verify only (no network)
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import nltk

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "nlp" / "nltk_data"
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)

# package id -> (category dir, keep(name) predicate on zip member names)
PACKAGES: dict[str, tuple[str, object]] = {
    "punkt_tab": (
        "tokenizers",
        lambda n: n in ("punkt_tab/", "punkt_tab/README", "punkt_tab/english/")
        or n.startswith("punkt_tab/english/"),
    ),
    "stopwords": (
        "corpora",
        lambda n: n in ("stopwords/", "stopwords/README", "stopwords/english"),
    ),
    "vader_lexicon": ("sentiment", lambda n: True),
}

# resource name used by nltk.data.find for verification
VERIFY = {
    "punkt_tab": "tokenizers/punkt_tab/english/",
    "stopwords": "corpora/stopwords/english",
    "vader_lexicon": "sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt",
}


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def repack(src_zip: Path, dst_zip: Path, keep) -> list[str]:
    """Copy the members of ``src_zip`` selected by ``keep`` into a deterministic ``dst_zip``."""
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    kept: list[str] = []
    with zipfile.ZipFile(src_zip) as zin, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zout:
        for name in sorted(zin.namelist()):
            if not keep(name) or "__MACOSX" in name:
                continue
            info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_STORED if name.endswith("/") else zipfile.ZIP_DEFLATED
            info.external_attr = (0o40755 << 16) | 0x10 if name.endswith("/") else 0o644 << 16
            info.create_system = 3
            zout.writestr(info, b"" if name.endswith("/") else zin.read(name))
            kept.append(name)
    if not kept:
        raise RuntimeError(f"No members kept from {src_zip}")
    return kept


def provision(out_dir: Path) -> dict:
    """Download, repack and describe the three packages. Returns the manifest dict."""
    manifest: dict = {
        "nltk_version": nltk.__version__,
        "provisioned_on": _dt.date.today().isoformat(),
        "source": "nltk.download() from the NLTK data index (https://www.nltk.org/nltk_data/)",
        "note": "NLTK data packages are not versioned with the library; these zips are vendored "
        "and checksummed. English only for punkt_tab and stopwords.",
        "packages": {},
    }
    with tempfile.TemporaryDirectory(prefix="eduintel-nltk-") as tmp:
        for pkg, (cat, keep) in PACKAGES.items():
            ok = nltk.download(pkg, download_dir=tmp, quiet=True, raise_on_error=True)
            if not ok:
                raise RuntimeError(f"nltk.download({pkg!r}) failed")
            upstream = Path(tmp) / cat / f"{pkg}.zip"
            dst = out_dir / cat / f"{pkg}.zip"
            kept = repack(upstream, dst, keep)
            manifest["packages"][pkg] = {
                "path": f"{cat}/{pkg}.zip",
                "bytes": dst.stat().st_size,
                "sha256": sha256_file(dst),
                "members": kept,
                "upstream_zip_sha256": sha256_file(upstream),
                "upstream_zip_bytes": upstream.stat().st_size,
            }
    (out_dir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    sums = "".join(
        f"{v['sha256']}  {v['path']}\n" for _, v in sorted(manifest["packages"].items())
    )
    (out_dir / "SHA256SUMS").write_text(sums, encoding="utf-8")
    return manifest


def verify(out_dir: Path) -> list[str]:
    """Check checksums and that every resource resolves under ``out_dir`` only."""
    report: list[str] = []
    for line in (out_dir / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        actual = sha256_file(out_dir / rel)
        if actual != digest:
            raise RuntimeError(f"Checksum mismatch for {rel}: {actual} != {digest}")
        report.append(f"sha256 ok  {rel}  {(out_dir / rel).stat().st_size} bytes")
    for pkg, res in VERIFY.items():
        ptr = nltk.data.find(res, paths=[str(out_dir)])
        if str(out_dir) not in str(ptr):
            raise RuntimeError(f"{pkg} resolved outside {out_dir}: {ptr}")
        report.append(f"find ok    {res} -> {ptr}")
    # functional smoke test, with the project dir first on the search path
    nltk.data.path.insert(0, str(out_dir))
    from nltk.corpus import stopwords
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    from nltk.tokenize.punkt import PunktTokenizer

    n_sw = len(stopwords.words("english"))
    n_sents = len(PunktTokenizer("english").tokenize("One sentence here. Another one there."))
    comp = SentimentIntensityAnalyzer().polarity_scores("No significant differences were found.")[
        "compound"
    ]
    report.append(f"smoke ok   stopwords={n_sw} punkt_sents={n_sents} vader_compound={comp}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--verify", action="store_true", help="verify only; no download")
    args = ap.parse_args(argv)
    out = args.out.resolve()
    if not args.verify:
        out.mkdir(parents=True, exist_ok=True)
        m = provision(out)
        for pkg, v in sorted(m["packages"].items()):
            print(f"wrote {v['path']}: {v['bytes']} bytes (upstream {v['upstream_zip_bytes']})")
    for line in verify(out):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
