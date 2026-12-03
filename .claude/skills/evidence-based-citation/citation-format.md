# Citation format and status tags (EDUINTEL)

Copy these patterns. Replace every placeholder; never leave a placeholder or an invented value in a committed file.

## Status tags (inline)

| Tag | Meaning | Required alongside |
|---|---|---|
| `[VERIFIED]` | You opened the source and it says this | Link + `Verified: YYYY-MM-DD` |
| `[MEASURED]` | Our own run produced this number | Script path, input/snapshot, versions, n |
| `[RECOMMENDATION]` | A project decision, not a fact | Short reason or ADR link |
| `[UNVERIFIED]` | Could not reach or confirm | What you tried and why it failed |

## Source list entries

Official documentation:

```markdown
- [Manage dependencies — Python](https://docs.netlify.com/build/configure-builds/manage-dependencies/) — PYTHON_VERSION env var; requirements.txt installed with pip. Verified: 2026-12-03
```

Peer-reviewed paper:

```markdown
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46. https://doi.org/10.1177/001316446002000104 — definition of kappa. Verified: 2026-12-03
```

Live API response:

```markdown
- OpenAlex works endpoint, query `<exact query string, keys removed>` — returned N records on YYYY-MM-DD. Verified: YYYY-MM-DD
```

Local measurement:

```markdown
- [MEASURED] `python scripts/bench_vader.py --sample data/processed/dev_sample.json` (nltk 3.9.2 local, n=300): median compound 0.95. See docs/nltk-research.md. Verified: YYYY-MM-DD
```

Unverified:

```markdown
- [UNVERIFIED] Netlify default build timeout of 15 min: only found in a 2024 staff forum post; not on any current docs.netlify.com page fetched on 2026-12-03.
```

## Closing sections every note or doc needs

```markdown
## Sources
- ...

## Verified facts vs. recommendations
| Statement | Status |
|---|---|

## How this applies to EDUINTEL
- Which file, decision or risk this affects.
```
