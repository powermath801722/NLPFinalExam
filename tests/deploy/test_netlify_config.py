"""Static checks on the repo-root netlify.toml (owner: netlify-engineer).

These tests parse the file with tomllib and assert the decisions recorded in
docs/deploy.md, docs/adr/0001-static-data-layout.md and docs/adr/0002-shared-contracts.md.
They do not contact Netlify and they do not deploy anything.
"""

from __future__ import annotations

import fnmatch
import json
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NETLIFY_TOML = ROOT / "netlify.toml"

# The exact policy measured in headless Chromium (reports/pyodide-performance.md, CSP table,
# header row "works; 0 console errors / CSP violations"). The shipped header must equal it.
TESTED_CSP = (
    "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; "
    "worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; "
    "style-src 'self'; font-src 'self'; form-action 'none'; base-uri 'self'; frame-ancestors 'none'"
)

# Un-hashed publish paths that must keep Netlify's revalidating default (ADR-0001 decision 2).
UNHASHED_PREFIXES = ("/data", "/nltk_data", "/py", "/js")


@pytest.fixture(scope="module")
def cfg() -> dict:
    assert NETLIFY_TOML.is_file(), f"missing {NETLIFY_TOML}"
    with NETLIFY_TOML.open("rb") as fh:
        return tomllib.load(fh)


def _header_rules(cfg: dict) -> list[dict]:
    return list(cfg.get("headers", []))


def _rules_for(cfg: dict, path: str) -> list[dict]:
    """Rules that could apply under `path`: the glob matches it, or the rule's `for` starts with it.

    The second condition stops a mis-typed glob (for example /js/*.js instead of /js/*.mjs)
    from hiding a long-cache rule. Approximation of Netlify's globbing, not an exact copy.
    """
    prefix = "/" + path.split("/")[1]
    return [
        r
        for r in _header_rules(cfg)
        if fnmatch.fnmatch(path, r["for"]) or r["for"].startswith(prefix)
    ]


def _parse_csp(policy: str) -> dict[str, list[str]]:
    directives: dict[str, list[str]] = {}
    for part in policy.split(";"):
        tokens = part.strip().split()
        if tokens:
            directives[tokens[0]] = tokens[1:]
    return directives


# ---------------------------------------------------------------- build


def test_build_command_is_the_pipeline_entry_point(cfg: dict) -> None:
    # ADR-0007 (lead decision 1, option c1): site/data is built locally and committed; Netlify runs the offline
    # verification of the committed output, which fails the deploy on any missing, edited or non-compliant file.
    assert cfg["build"]["command"] == "python -m pipeline.verify"
    assert (ROOT / "pipeline" / "verify.py").exists()


def test_prebuilt_site_data_is_committed() -> None:
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "site/data/build_info.json"], cwd=ROOT, capture_output=True, text=True).stdout
    assert tracked.strip() == "site/data/build_info.json", "ADR-0007: site/data must be committed for Netlify to publish it"


def test_publish_directory_is_site(cfg: dict) -> None:
    assert cfg["build"]["publish"] == "site"


def test_python_version_is_pinned_to_3_13(cfg: dict) -> None:
    assert cfg["build"]["environment"]["PYTHON_VERSION"] == "3.13"


def test_python_version_hint_file_agrees_with_netlify_pin(cfg: dict) -> None:
    hint = ROOT / ".python-version"
    if not hint.exists():
        pytest.skip(".python-version not present")
    assert hint.read_text(encoding="utf-8").strip() == cfg["build"]["environment"]["PYTHON_VERSION"]


def test_no_functions_or_edge_functions_declared(cfg: dict) -> None:
    assert "functions" not in cfg, "EDUINTEL uses no Netlify Functions (TS/JS/Go only; no Python)"
    assert "edge_functions" not in cfg
    assert not (ROOT / "netlify" / "functions").exists()


def test_no_redirects_declared(cfg: dict) -> None:
    assert "redirects" not in cfg, "hash routing needs no redirect; a SPA fallback would mask 404s"


# ---------------------------------------------------------------- CSP


def test_csp_on_all_paths_includes_the_worker(cfg: dict) -> None:
    """A '/*' rule covers /js/pyodide-worker.mjs, which the page <meta> CSP does not govern."""
    rules = [r for r in _header_rules(cfg) if r["for"] == "/*"]
    assert rules, "no header rule for /*"
    assert "Content-Security-Policy" in rules[0]["values"]
    assert fnmatch.fnmatch("/js/pyodide-worker.mjs", rules[0]["for"])


def test_csp_allows_pyodide_wasm_and_jsdelivr(cfg: dict) -> None:
    csp = _parse_csp(next(r for r in _header_rules(cfg) if r["for"] == "/*")["values"]["Content-Security-Policy"])
    assert "'wasm-unsafe-eval'" in csp["script-src"]
    assert "https://cdn.jsdelivr.net" in csp["script-src"]
    assert "https://cdn.jsdelivr.net" in csp["connect-src"]


def test_csp_has_no_unsafe_eval_or_inline(cfg: dict) -> None:
    csp = _parse_csp(next(r for r in _header_rules(cfg) if r["for"] == "/*")["values"]["Content-Security-Policy"])
    for directive in ("script-src", "default-src"):
        assert "'unsafe-eval'" not in csp.get(directive, [])
        assert "'unsafe-inline'" not in csp.get(directive, [])


def test_csp_equals_the_policy_that_was_tested(cfg: dict) -> None:
    shipped = next(r for r in _header_rules(cfg) if r["for"] == "/*")["values"]["Content-Security-Policy"]
    assert shipped == TESTED_CSP


def test_security_headers_on_all_paths(cfg: dict) -> None:
    values = next(r for r in _header_rules(cfg) if r["for"] == "/*")["values"]
    assert values["Referrer-Policy"] == "no-referrer"
    assert values["X-Content-Type-Options"] == "nosniff"
    assert values["X-Frame-Options"] == "DENY"
    assert values["Permissions-Policy"] == "camera=(), microphone=(), geolocation=(), interest-cohort=()"


# ---------------------------------------------------------------- MIME and caching


def test_mjs_worker_is_served_as_javascript(cfg: dict) -> None:
    rules = [r for r in _header_rules(cfg) if r["for"] == "/js/*.mjs"]
    assert rules, "no Content-Type rule for /js/*.mjs"
    assert rules[0]["values"]["Content-Type"].startswith("text/javascript")
    assert fnmatch.fnmatch("/js/pyodide-worker.mjs", rules[0]["for"])


@pytest.mark.parametrize("prefix", UNHASHED_PREFIXES)
def test_no_immutable_on_unhashed_paths(cfg: dict, prefix: str) -> None:
    for rule in _rules_for(cfg, prefix + "/example.json"):
        for name, value in rule["values"].items():
            assert "immutable" not in str(value).lower(), f"{name} on {rule['for']} must not be immutable"


def test_no_immutable_in_any_parsed_value(cfg: dict) -> None:
    """Checks parsed values only, so explanatory comments in netlify.toml do not count."""
    assert "immutable" not in json.dumps(cfg).lower()


@pytest.mark.parametrize("prefix", UNHASHED_PREFIXES)
def test_no_long_max_age_on_unhashed_paths(cfg: dict, prefix: str) -> None:
    for rule in _rules_for(cfg, prefix + "/example.json"):
        cache = str(rule["values"].get("Cache-Control", ""))
        match = re.search(r"max-age=(\d+)", cache)
        if match:
            assert int(match.group(1)) == 0, f"{rule['for']} caches for {match.group(1)} s"


# ---------------------------------------------------------------- requirements


@pytest.fixture(scope="module")
def requirements_text() -> str:
    path = ROOT / "requirements.txt"
    if not path.exists():
        pytest.skip("requirements.txt not present yet (Pipeline writes it)")
    return path.read_text(encoding="utf-8")


def test_requirements_pins_nltk_3_9_4(requirements_text: str) -> None:
    pins = [line.strip() for line in requirements_text.splitlines() if re.match(r"^\s*nltk\s*==", line)]
    assert pins == ["nltk==3.9.4"], f"expected exactly one nltk==3.9.4 pin, found {pins}"


# ---------------------------------------------------------------- publish directory hygiene


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_publish_directory_tracks_no_dev_or_raw_files() -> None:
    """Netlify builds from a git clone, so the tracked files are what could reach site/."""
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "site"],
        capture_output=True,
        text=True,
        check=True,
    )
    tracked = [p for p in result.stdout.splitlines() if p]
    forbidden = [
        p
        for p in tracked
        if "__pycache__" in p
        or p.endswith((".pyc", ".env"))
        or "abstracts" in Path(p).name
        or "snapshot" in Path(p).name
        or Path(p).name.startswith(".")
    ]
    assert not forbidden, f"dev, secret or raw files under site/: {forbidden}"
