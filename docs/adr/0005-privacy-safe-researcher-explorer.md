# ADR-0005: Privacy-safe Researcher & Institution Explorer; network view scope

**Status:** Accepted, 2026-12-04

## Context
The requested module list includes a "Researcher & Institution Explorer". CLAUDE.md §7 forbids author leaderboards and individual profiling, because author names are personal data (GDPR Art. 4(1), `knowledge/research-ethics/gdpr-basics.md`). That is finding TV-011.

## Decision
* **Institutions and countries:** aggregate counts of records by institution (ROR-identified, from OpenAlex) and by country, labelled "as reported in affiliations", with the caveat that indexing coverage is uneven. Institution counts are shown only through search or an **alphabetical** table, never as a ranked top-N or leaderboard. Country counts may be shown as a map or table.
* **Researchers:** bibliographic **author search only**. Typing a name returns the matching records with their citation details, as a library catalogue does. There are **no per-person counts, rankings, profiles, "top authors" charts or person-level metrics**. Author names appear only as part of a record's citation.
* **Network view (TV-018):** V1 shows an entity co-occurrence **table** plus small precomputed **ego-network** SVGs for the 15 most frequent entities, with minimum support ≥ 5 records. Every edge lists its supporting record ids in the field `records` (with `n_records`), and the caption reads "co-occurrence in abstracts, not causation". A full interactive force-directed graph is future work.
