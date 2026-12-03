# Audit procedure: claim verification (spot-checking what the team asserts)

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03

Meta's roster duty: "Spot-check technical claims in docs/ and reports/ against their cited sources", where each finding "cites a file and line or a source". This note is the procedure for that duty. `verifying-technical-claims.md` covers how to check one claim at its source.

## 1. Extract claims

A **claim** is any sentence that could be false: a version, a limit, a count, an API behaviour, a measured number, an attribution ("Netlify says…"), or a capability ("X runs in Y").

```bash
# numbers with units, versions, percentages and quoted docs in reports and docs
grep -rnoE "[0-9][0-9,.]*\s?(MB|MiB|KB|ms|s|min|%|records|abstracts|credits)|v?[0-9]+\.[0-9]+\.[0-9]+|\"[^\"]{20,}\"" docs reports | head -200
```

Tag each claim with its **status label as written**: VERIFIED, measurement (method and n), recommendation, ESTIMATE or UNVERIFIED. The project docs already use these labels (for example `docs/netlify-architecture.md` uses [VERIFIED]/[UNVERIFIED]/[ESTIMATE]).

## 2. Choose the sample

* **Always check:** every claim that a design decision rests on (Python only at build time, spaCy absent from Pyodide, the Pyodide/NLTK versions, Netlify credit costs, VADER saturation) and every number shown to end users in the app (`site/data/evaluation.json`, dataset counts).
* **Then sample:** at least 10 further claims or 20% per document (whichever is larger), weighted towards claims with no inline source.
* Record the sample so that someone else can re-run it.

## 3. Check each claim

| Claim kind | Check | Pass when |
|---|---|---|
| Quote from docs | Re-fetch the cited URL; search for the quoted words | The words exist and mean the same thing in context |
| Version | PyPI JSON, npm registry, lockfile, or `pip show` in the stated environment | Same version and the environment is stated |
| Limit or price | Re-fetch the official page | Same value; note the page's own date if shown |
| Measurement | Re-run the stated method if it is cheap (it should state n and the command) | Same value within stated tolerance |
| Count in the app | Recompute from `data/` with a script | Exact match |
| Paper citation | Resolve the DOI (api.crossref.org) | Title, authors and year match |
| Test result | Re-run the test command | Same outcome; the test exists and is not skipped |

## 4. Record the verdict

| Verdict | Meaning |
|---|---|
| ✅ Confirmed | Source re-checked today and matches |
| ⚠️ Stale | Was true; the source has since changed (give old and new values) |
| ⚠️ Mis-labelled | True, but its status label is wrong (for example an estimate presented as measured) |
| ❌ Unsupported | No source, the source does not say it, or the source is unreachable and there is no other evidence |
| ❌ False | The source contradicts it |
| ⏸ Unverifiable now | The source is down or paywalled; state what would verify it |

```markdown
| # | Claim (file:line) | Source cited | Re-check (date, method) | Verdict | Severity |
|---|---|---|---|---|---|
| C-03 | "jsDelivr sends max-age=31536000" (docs/netlify-architecture.md:113) | curl headers | 2026-12-03 `curl -sI .../pyodide.mjs` → cache-control: public, max-age=31536000 | ✅ | — |
```

(The C-03 row was actually re-checked while writing this note.)

## 5. Rules for honesty

* Never mark a claim confirmed from memory. The row must show today's re-check method.
* An unreachable source makes a claim **unverifiable now**, not false.
* Do not upgrade a project label: an [ESTIMATE] stays an estimate even if it looks right.
* Mark nothing resolved without re-checking it after the fix (roster boundary).

## Sources

* `docs/expert-roster.md`, Meta profile (responsibilities, quality standards, boundaries). Verified: 2026-12-03.
* `CLAUDE.md` §9 (evidence and citation standards). Verified: 2026-12-03.
* Live re-check example: `curl -sI https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` returned `cache-control: public, max-age=31536000` and `timing-allow-origin: *` on 2026-12-03.
* Crossref REST API (DOI resolution): https://api.crossref.org (reachable from this environment per the project brief; not exercised for this note).

## How this applies to EDUINTEL

* Phase 10 output `reports/meta-audit.md` contains the claim table above for `docs/` and `reports/`, plus a sentence giving the sample size and selection rule.
* Numbers in the app come from `site/data/*.json` by design (`docs/evaluation-and-benchmarks.md` §3). The audit recomputes a few of them from `data/` to prove that nothing was typed in by hand.
* Claims about the browser (Pyodide cold start about 4.5 s, about 7.5 MiB transferred) are measurements from one headless run. Check that the app and reports present them as such, with conditions, not as guarantees.
