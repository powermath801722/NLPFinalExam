# ADR-0003: Corpus scope, sampling, retractions and deduplication

**Status:** Accepted, 2026-12-04. Method and Scholar confirm the final numbers in Phase 1 and record them in `data/metadata/manifest.json`.

## Context
* The research docs disagreed on the start year: 2010 in `docs/research-methodology.md`, 2015 in every query (TV-008).
* Retracted works are hidden from OpenAlex lists unless `include_pulled=true` is set (TV-009, verified live 2026-12-04).
* The OpenAlex precision query returns about 28,696 works without a citation floor and 5,478 with `cited_by_count:>9`. The 5,478 figure had been quoted without the floor (TV-010).
* Three different fuzzy-dedup rules existed (TV-013), and retractions sat in different PRISMA boxes (TV-014).

## Decision
1. **Window:** publication years **2015–2026** inclusive (2026 marked as a partial year in every trend). English. Types article and review.
2. **Sampling (no citation floor):** a citation floor would bias the corpus toward older, highly cited work. Instead:
   * **OpenAlex (primary):** the precision query (`docs/academic-datasets.md` §4) with `include_pulled=true`, sampled **per publication year** with OpenAlex's `sample` and a fixed `seed`. The per-year sample is proportional to that year's count, with a minimum of 50 per year where available, for a target of **about 3,000 records**.
   * **ERIC (supplement):** the peer-reviewed query, a seeded per-year sample of **about 1,000 records**.
   * The exact counts, seeds and query strings go in the manifest. The app reports the actual numbers, and states that the corpus is a **seeded sample** of the indexed literature, not a census.
3. **Retractions:** query with `include_pulled=true`, then **remove before screening** records with `is_retracted: true` (PRISMA 2020 box "Records removed before screening: other reasons"). Count them and list them on the Retracted Records panel.
4. **Deduplication:**
   * (a) normalised DOI equality → merge;
   * (b) else normalised-title `SequenceMatcher` ratio ≥ **0.95** and |year difference| ≤ 1 → merge (tested `dedup.py`);
   * (c) ratio 0.90–0.95 → logged for review, not merged automatically;
   * (d) two different DOIs are never merged.
   These are untested defaults until checked on ≥ 100 pairs, and the check is reported in the dataset report.
