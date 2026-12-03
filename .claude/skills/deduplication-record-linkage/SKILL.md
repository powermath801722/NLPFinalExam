---
name: deduplication-record-linkage
description: Merge EDUINTEL bibliographic records from OpenAlex and ERIC into one canonical record per work - normalised DOI first, then normalised title + year, then logged fuzzy title matching with manual review - and log every merge decision. Use when writing or reviewing pipeline/acquisition dedup code, choosing which record and abstract to keep, building dedup_log.json or the duplicate counts in the PRISMA-style flow, or debugging double-counted or wrongly merged papers. Includes a tested standard-library helper (dedup.py).
---

# Deduplication and Record Linkage

## Purpose

The same paper reaches EDUINTEL several times: once from OpenAlex and once from ERIC, as a preprint and as the published article, or as conference and journal versions. Duplicates inflate every count on the site ("N records mention X") and distort the gap matrix. Wrong merges are worse, because they silently delete a real study. This skill gives a deterministic, logged, reviewable linkage procedure.

## When to use / when not to

Use it when:
- writing or changing the dedup step in `pipeline/acquisition/` (run by a developer, never by the Netlify build);
- deciding which source record becomes canonical and which abstract is kept;
- producing `d_doi` and `d_title` for `site/data/flow.json` (see `prisma-flow-reporting`);
- investigating a reported duplicate or a missing paper.

Do not use it for:
- "related records" similarity on record cards. That is TF-IDF cosine in `nlp/advanced/similarity` and never merges anything;
- author disambiguation. EDUINTEL builds no author profiles (see `privacy-by-design`).

## Procedure

1. **Normalise identifiers** with `normalise_doi()` from [dedup.py](dedup.py): lower-case; strip `https://doi.org/`, `http://dx.doi.org/` and `doi:`; trim whitespace and trailing punctuation; reject strings that do not match `^10\.\d{4,9}/\S+$`. ERIC has **no `doi` field**: use `doi_from_eric_url()` on `url` only when it contains `doi.org/10.` (about 72.5% of the ERIC sample had one).
2. **Pass 1, exact DOI.** Group by normalised DOI. Every group of 2+ is a merge with rule `doi_exact`.
3. **Normalise titles** with `normalise_title()`: HTML-unescape (ERIC titles contain `&apos;`), Unicode NFKC, strip diacritics, casefold, replace punctuation with spaces, collapse whitespace, drop one leading "the/a/an".
4. **Pass 2, exact title + year.** For records not merged by DOI, block on the normalised title and require |year difference| ≤ 1 (preprint and online-first dates vary). Merge with rule `title_year_exact`, unless both records carry *different* DOIs; then send the pair to review.
5. **Pass 3, fuzzy title.** Block candidates cheaply (same year ±1 and the same first 3 title tokens, or shared rare tokens) and compute `title_similarity()`.
   - ≥ 0.95 → merge (`title_fuzzy`).
   - 0.90 – 0.95 → manual review, and only if the first-author surname also matches (`title_fuzzy_author`).
   - Below 0.90 → distinct.
   - Two different DOIs → never auto-merge; review at most.
6. **Choose the canonical record** with `choose_canonical()`: has a DOI and an abstract, published over preprint, OpenAlex over ERIC, then lowest id. Store all ids in `source_ids` (e.g. `{"openalex": "W…", "eric": "EJ…"}`) and the query ids in `query_ids`.
7. **Merge fields, don't overwrite.** Take ERIC-only fields from the ERIC record: `peer_reviewed`, `descriptors` (ERIC `subject`), `education_level`, `publication_types`, `ieswwcreviewed`. Keep OpenAlex dates (ERIC is year-only). Record which source supplied the abstract in `abstract_source`.
8. **Log every decision** (merge, review, distinct-but-close) to `data/metadata/dedup_log.json`, and write the review queue to `data/metadata/dedup_review.csv`. A reviewer resolves each review row by hand; the resolution is committed so reruns are deterministic.
9. **Validate thresholds** on a hand-labelled set of 100+ candidate pairs. Report pairwise precision and recall in `reports/dataset-report.md`. Until then, call the thresholds "untested defaults".

## EDUINTEL conventions

- Log entry shape (one per compared pair that reaches pass 2 or 3, plus every DOI merge):

```json
{"pair": ["openalex:W4391234567", "eric:EJ1412345"],
 "decision": "merge", "rule": "title_fuzzy", "score": 0.972,
 "kept": "openalex:W4391234567", "reviewed_by": null, "snapshot": "2026-12-03"}
```

- `decision` ∈ `merge | review | distinct`; `rule` ∈ `doi_exact | title_year_exact | title_fuzzy | title_fuzzy_author | year_gap | below_threshold | manual`.
- Counts flow into `flow.json` as `removed_before_screening.duplicates_doi` and `duplicates_title` (title covers exact and fuzzy).
- Retraction is not a dedup concern: a retracted work is kept as a record, excluded at screening (`is_retracted = true`) and listed in the Retracted records panel.
- The two research docs give slightly different fuzzy thresholds (`research-methodology.md` §2.5: token-set ≥ 0.92 plus a shared surname; `academic-datasets.md` §4.3: ≥ 95 with a 90–95 review band). This skill uses the second as the default. Whichever is used must be written into `data/metadata/manifest.json` (`dedup.thresholds`).

## Quality checklist

- [ ] DOI normalisation is unit-tested (prefixes, case, trailing dot, junk) in `tests/unit/test_dedup.py`.
- [ ] No pair with two different DOIs was auto-merged.
- [ ] Every merged record lists all `source_ids`; `abstract_source` is set.
- [ ] `dedup_log.json` count of `merge` rows equals `d_doi + d_title` in `flow.json`.
- [ ] Rerunning on the same snapshot gives a byte-identical log (sorted input, no randomness).
- [ ] Review queue resolved or explicitly reported as pending.
- [ ] Thresholds and the similarity implementation recorded in the manifest.

## Common pitfalls

- Trusting ERIC `url` as a DOI when it points to a PDF or a publisher page.
- Comparing raw titles: HTML entities, curly quotes and subtitles separated by ":" vs "-" break exact matching.
- Short generic titles ("Editorial", "ChatGPT in education") produce high fuzzy scores between different works. Require year and author for short titles (≤ 4 tokens).
- Merging a preprint and the published version, then reporting the preprint's year.
- Swapping `difflib` for `rapidfuzz` without re-validating; their scores differ.
- Dropping the ERIC enrichment fields when OpenAlex wins.

## Who holds this skill

- ★ Expert: **Curator** (`dataset-expert`), who owns the dedup code and the log.
- ○ Working: **Method** (`methodology-expert`), who reviews the rules and reports the dedup counts in the flow diagram.

## Additional resources

- [dedup.py](dedup.py): standard-library `normalise_doi`, `doi_from_eric_url`, `normalise_title`, `title_similarity`, `compare`, `choose_canonical`, with self-tests. Run: `.venv/bin/python .claude/skills/deduplication-record-linkage/dedup.py`.

## References

- `docs/academic-datasets.md` §4.3 (dedup order, merge policy), §4.4 (record schema), §2.1 (ERIC fields, no DOI field)
- `docs/research-methodology.md` §2.5 (duplicate sources, precedence)
- `docs/advanced-nlp-methods.md` §2.5 (near-duplicate cosine: flag for review, never auto-merge)
- `knowledge/dataset-expert/`, `knowledge/methodology-expert/`
- ERIC API spec: https://eric.ed.gov/api/eric-api.yaml
- OpenAlex work attributes: https://help.openalex.org/data/works/attributes/ (docs.openalex.org redirects here)
- Python `difflib.SequenceMatcher`: https://docs.python.org/3/library/difflib.html
