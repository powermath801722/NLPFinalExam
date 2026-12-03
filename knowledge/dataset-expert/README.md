# Knowledge base: `dataset-expert` (Curator)

Reference notes for acquiring, cleaning, deduplicating and documenting EDUINTEL's literature snapshot. All notes were verified against official sources on **2026-12-03**. They extend `docs/academic-datasets.md`; where they differ, the notes are newer.

| Note | One line |
|---|---|
| [openalex-works-api.md](openalex-works-api.md) | `/works` filter and search syntax, `select=`, `per_page`, page vs cursor paging (a key is needed past page 1), plus live checks. |
| [openalex-access-pricing-and-limits.md](openalex-access-pricing-and-limits.md) | API keys, $0.10/$1 daily budgets, per-second limits, 429 reasons, `mailto` now ignored, CC0 data. |
| [openalex-abstracts-topics-retractions.md](openalex-abstracts-topics-retractions.md) | Tested abstract reconstruction, the "legal reasons" note, topics/primary_topic, retracted works now hidden by default, `study_designs`. |
| [eric-api.md](eric-api.md) | `api.ies.ed.gov/eric` parameters (`search`, `fields`, `rows` ≤ 2000, `start`, `format`), real field names, live checks, terms. |
| [semantic-scholar-and-crossref.md](semantic-scholar-and-crossref.md) | S2 licence and attribution, Crossref pools/limits and `mailto` etiquette, abstract availability. |
| [data-licensing-summary.md](data-licensing-summary.md) | Metadata vs abstract rights per source, and what EDUINTEL may commit and display. |
| [api-limitations-retries-idempotence.md](api-limitations-retries-idempotence.md) | Limits table, tested backoff/retry snippet, how to make the pull resumable and idempotent. |
| [provenance-and-reproducibility.md](provenance-and-reproducibility.md) | Snapshot manifest fields, hashes, query IDs, timestamps, W3C PROV-O starting terms, FAIR principles. |

## Changes since `docs/academic-datasets.md`

- **OpenAlex `mailto` is ignored.** The polite pool has been replaced by API keys.
- **Retracted works are excluded by default.** Since 19 Nov 2026, OpenAlex hides "pulled" works (including retracted ones) unless `include_pulled=true`.
- **Filter-form search is deprecated.** OpenAlex now recommends `search.title_and_abstract=` over `filter=title_and_abstract.search:`.
- **`study_designs` is now documented,** with stated precision targets.
- **ERIC omits empty fields.** The funded flag is spelled `iesfunded`.

## Ground rules

- **No secrets in the repo.** Keys live in environment variables or a gitignored `.env`.
- **Never commit raw API responses.** Only the curated snapshot goes in `data/raw/`; raw pages go to a gitignored cache, with their hashes kept.
- **Reports use real counts.** Every count in `reports/dataset-report.md` comes from the manifest, not an estimate.
