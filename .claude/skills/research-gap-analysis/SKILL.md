---
name: research-gap-analysis
description: Identify apparent research gaps in the EDUINTEL corpus - low-count dimension x population x design cells, missing longitudinal or experimental work, reported conflicts, and authors' own "future research" sentences - and report them only as potential gaps in this corpus requiring human verification, never as discoveries. Use when building the gap matrix (nlp/advanced/gaps), the Research Gap Observatory page, gap captions, or when someone asks "what hasn't been studied?" about AI in education.
---

# Research Gap Analysis

## Purpose

The gap view is EDUINTEL's most distinctive contribution and its easiest to over-read. An empty cell may mean "under-studied", but it may equally mean "our search terms missed it", "abstracts were unavailable", "English-only inclusion excluded it" or "the classifier failed". This skill produces gap signals with their uncertainty attached and routes them to a human for verification.

## When to use / when not to

Use it when:
- computing `site/data/gap_matrix.json` and `site/data/future_work.json` in `nlp/advanced/gaps.py`;
- building or captioning the Research Gap Observatory;
- answering "what is missing in research on X?".

Do not use it for:
- claiming the literature lacks something. EDUINTEL can only describe its own corpus;
- judging whether existing evidence is strong (see `evidence-appraisal`).

## Procedure

1. **Define the cube.** Axes: the 18 taxonomy categories (v1.0) × population (`k12`, `higher_ed`, `teachers`, `adult_vocational`, `not_stated`) × design group (`experimental` = RCT + quasi-experimental; `non_experimental` = observational, survey, case; `qualitative` (incl. mixed); `review` = systematic, scoping, meta-analysis; `non_empirical` = conceptual, position; `technical` = system evaluation; `unclassified`). Optionally add a time facet (pre-2023 vs GenAI era ≥ 2023).
2. **Count included records per cell** (multi-label records count in each of their cells; state this). Store `n`, the confidence mix (`low_conf_share`) and the record ids.
3. **Compute reference expectations** so "low" means something: the row and column marginals and the expected count under independence (row total × column total / grand total). Flag a cell as a **candidate** when n is at or below a small floor (e.g. ≤ 3) **and** well below expectation, or when n = 0 in a row whose total is large. These are heuristics; state the rule.
4. **Add structural gap signals:**
   - few `experimental` records for a dimension that is mostly discussed causally;
   - few longitudinal records (cue: "longitudinal", "over two semesters", "follow-up") in `long_term_consequences`;
   - conflicting reported directions (from claim tags) within the same dimension × population;
   - authors' own future-work sentences ("future research should…", "further studies are needed"), grouped by cell, quoted with citation.
5. **Attach the reasons a gap may be an artefact** to every candidate: retrieval (search terms, dimension vocabulary), coverage (English-only, OpenAlex/ERIC indexing, abstract availability), classification (low-confidence share, unclassified records in the row), recency (2026 incomplete).
6. **Down-weight unreliable cells.** If most records in a row are low-confidence or unclassified, show the cell hatched and do not flag it.
7. **Verify by hand.** For each flagged candidate, a human (Evidence or Scholar) runs a targeted OpenAlex/ERIC query outside the build, checks the known anchor reviews, and records the outcome: `confirmed_in_corpus_and_search`, `retrieval_artefact`, `classifier_artefact`, or `not_checked`. Unchecked candidates stay labelled "not yet verified".
8. **Publish** with the fixed wording and click-through to records and sentences.

## EDUINTEL conventions

Gap candidate shape (in `site/data/gap_matrix.json`):

```json
{"dimension": "equity_accessibility", "population": "k12", "design_group": "experimental",
 "n": 1, "expected": 6.4, "low_conf_share": 0.0,
 "signal": "low_count_vs_expected",
 "possible_artefacts": ["vocabulary: equity terms vary", "English-only inclusion"],
 "future_work_sentence_ids": ["edu:3f2a…#s7"],
 "verification": {"status": "not_checked", "by": null, "date": null, "note": null},
 "label": "Potential gap in this corpus, requiring human verification"}
```

- Wording: "potential gap in this corpus", "apparent gap", "few records in this snapshot". Never "research gap discovered", "no one has studied", "the literature ignores".
- Counts are records, not studies or participants.
- Gap cells never use red/alarm colours; use a neutral sequential palette with the count printed.

## Quality checklist

- [ ] Every candidate has n, expected value, confidence mix and artefact reasons.
- [ ] Rule for flagging is stated on the page.
- [ ] Unclassified records are visible in each row.
- [ ] Verification status shown; nothing reads as confirmed without a human check.
- [ ] Future-work sentences are quoted verbatim with citations.
- [ ] No causal or evaluative language in gap captions.

## Common pitfalls

- Treating zero as proof of absence.
- Flagging cells in sparse rows where every cell is small.
- Ignoring multi-label double counting when reading marginals.
- Taking an author's "future research should…" as evidence that nothing exists.
- Presenting the GenAI-era cells (2023+) without noting that most of the corpus is recent.

## Who holds this skill

- ★ Expert: **Evidence** (`evidence-expert`).
- ○ Working: **Scholar** (`academic-research`), **Graph** (`knowledge-graph-expert`), **Visual** (`visualization-expert`), **Method** (`methodology-expert`), **Pipeline** (`pipeline-engineer`, implements `nlp/advanced/gaps.py`).

## References

- `docs/advanced-nlp-methods.md` §2.9 (gap matrix, pitfalls), §4.7
- `docs/research-methodology.md` §2.3 (search coverage), §2.7 (design labels), §5 (limitations)
- `docs/ethics-and-responsible-research.md` §2.5 ("gap = proof of absence" risk), §2.7 (bias)
- `docs/project-overview.md` (Research Gap Observatory, taxonomy in `docs/research-taxonomy.md`)
- `knowledge/evidence-expert/`, `knowledge/academic-research/`
- Arksey & O'Malley (2005), scoping studies and gap identification: https://doi.org/10.1080/1364557032000119616
- PRISMA-ScR: https://doi.org/10.7326/M18-0850
