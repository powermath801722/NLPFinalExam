# Handoff template

Copy into your final report. Delete the hints in parentheses. Keep it short; link instead of pasting long content.

```markdown
## Handoff: <task name> → <next-owner agent-id>

**From:** <your agent-id>    **Date:** YYYY-MM-DD    **Phase:** <1–13>

### Inputs consumed
- `<repo-relative path>` (version / snapshot date / sha256 prefix)
- `docs/<file>.md` §N, `knowledge/<agent-id>/<note>.md`

### Outputs produced
| Path | What it is | Shape / schema | schema_version |
|---|---|---|---|
| `site/data/<name>.json` | ... | `pipeline/export/schemas/<name>.schema.json` | 1.0.0 |
| `nlp/<module>.py` | public function(s): `name(args) -> type` | — | — |

### Verification performed
- `<exact command>` → <exact result, e.g. "37 passed, 0 skipped">
- Measured: <metric> = <value> (n=<n>, environment)
- Not run (and why): <list, or "none">

### Assumptions
- ...

### Open risks / known gaps
- [UNVERIFIED] ...
- Breaking change for: <consumer agent-ids>, or "none"

### Next owner and action
- **<agent-id>**: <one concrete action>
- Reviewers: <agent-ids>, if any
```

## Example (abridged)

```markdown
## Handoff: sentence offsets export → nltk-expert

**From:** spacy-expert    **Date:** 2026-12-10    **Phase:** 4

### Outputs produced
| Path | What it is | Shape | schema_version |
|---|---|---|---|
| `data/processed/sentences.json` | spaCy sentence boundaries per record | `{"schema_version":"1.0.0","records":[{"record_id":"W123","sentences":[{"start":0,"end":142}]}]}` | 1.0.0 |

### Verification performed
- `pytest tests/unit/test_spacy_layer.py -q` → 12 passed
- Spot-checked 20 abstracts containing "et al." and "e.g.": 0 wrong splits (n=20)

### Assumptions
- Offsets are character offsets into the cleaned abstract text from `data/processed/records.json`.

### Next owner and action
- **nltk-expert**: consume offsets in `nlp/nltk_layer.py` instead of punkt for corpus records.
```
