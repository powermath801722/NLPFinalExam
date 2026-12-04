# Architecture Decision Records (ADRs)

These are binding decisions for the EDUINTEL team (format: Michael Nygard, "Documenting Architecture Decisions", 2011, https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions; see `knowledge/software-architect/architecture-decision-records.md`). An ADR overrides any older statement in a skill, knowledge note or research doc. When a note disagrees with an ADR, the ADR wins, and the note carries a "superseded" banner.

| ADR | Title | Status | Resolves audit findings |
|---|---|---|---|
| [0001](0001-static-data-layout.md) | Static data layout, schemas, envelope and caching | Accepted 2026-12-04 | TV-001, TV-003, TV-019 |
| [0002](0002-shared-contracts.md) | Sentence-offset contract, Pyodide worker protocol, entity ids | Accepted 2026-12-04 | TV-002, TV-007, TV-016, TV-017 |
| [0003](0003-corpus-scope-and-screening.md) | Corpus scope, sampling, retractions, deduplication | Accepted 2026-12-04 (numbers confirmed in Phase 1) | TV-008, TV-009, TV-010, TV-013, TV-014 |
| [0004](0004-ownership-and-benchmark-integrity.md) | Implementation ownership, phase plan, benchmark protection | Accepted 2026-12-04 | TV-004, TV-005, TV-006, TV-012, TV-022 |
| [0005](0005-privacy-safe-researcher-explorer.md) | Privacy-safe Researcher & Institution Explorer; network view scope | Accepted 2026-12-04 | TV-011, TV-018 |
| [0006](0006-json-contracts-and-file-set.md) | JSON contracts, file set, record ids (`ERIC:` form), abstract display tiers, compact layout (row tables, 50 records per shard) | Accepted 2026-12-04 | Step 6 contracts; record-id conflict between skills |
| [0007](0007-prebuilt-site-data-and-netlify-verify.md) | Commit the prebuilt `site/data/`; Netlify runs the offline `pipeline.verify` (lead decision 1, option c1) | Accepted 2026-12-04 | First Netlify build failed (abstracts git-ignored by design) |

The audit itself is `reports/meta-team-audit.md`, and the resolution log is `docs/team-validation.md`.
