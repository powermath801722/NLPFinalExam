---
name: prisma-flow-reporting
description: Report how EDUINTEL records were identified, deduplicated, screened and included, as a PRISMA 2020-style flow (flow.json plus an SVG diagram) that always carries the mandatory statement that EDUINTEL is not a PRISMA-compliant systematic review. Use when generating or checking site/data/flow.json, drawing the flow diagram, writing the methodology page or dataset report, mapping exclusion reasons, or answering whether EDUINTEL follows PRISMA.
---

# PRISMA-Style Flow Reporting

## Purpose

Readers must be able to see where the corpus came from and what was dropped, with counts that add up. PRISMA 2020 offers a well-known layout for this. EDUINTEL borrows the **layout**, not the label. It is a descriptive research map with automated, abstract-only screening, so it must never call itself a systematic review or claim "PRISMA compliance", partial or otherwise.

## When to use / when not to

Use it when:
- writing the export step that computes `site/data/flow.json` from record statuses;
- rendering the flow diagram on the methodology page or in `reports/dataset-report.md`;
- adding or renaming an inclusion criterion or exclusion reason;
- someone asks "is this a systematic review?" or "is this PRISMA compliant?".

Do not use it for:
- per-record provenance (see `dataset-acquisition-provenance`);
- quality or certainty statements. The flow says nothing about study quality.

## Procedure

1. **Make selection stateful.** Every record carries `status` ∈ {`included`, `excluded`, `removed`}, `exclusion_reason` (the **first** failing criterion only), `source_ids`, `query_id`, `retrieved_at`. The flow is computed from these fields and never hand-edited.
2. **Apply the criteria in a fixed order** (from `research-methodology.md` §2.4):
   - Removed before screening: duplicates by DOI, duplicates by title (exact or fuzzy), missing abstract, retracted (`is_retracted = true`).
   - Screened and excluded: I1 abstract under 50 words; I2 outside the year window (the acquisition queries use 2015–2026); I3 non-English (a known bias, logged); I4 excluded document type (erratum, retraction notice, editorial without abstract, paratext, dataset); I5 no AI term or no education term in title/abstract; I6 AI only in passing (relevance below threshold τ; borderline records flagged).
3. **Fill** [flow-template.json](flow-template.json) and write it to `site/data/flow.json`. Copy `honesty_statement` verbatim.
4. **Run the arithmetic checks** listed in the template's `checks` and fail the build on any mismatch. Also check that the dedup counts equal the `merge` rows in `data/metadata/dedup_log.json`.
5. **Render the diagram** as static SVG with three bands (Identification → Screening → Included in the research map). Label the screening box "automated, rule-based (titles and abstracts)". Put the honesty statement directly next to the diagram, not behind a tooltip. Provide the same numbers as an HTML table (see `data-visualization`, `frontend-accessibility`).
6. **Report item coverage honestly.** On the methodology page, list which PRISMA 2020 items EDUINTEL can report (rationale, objectives, eligibility criteria, information sources, search strategy, selection process described as automated, data items, study-selection flow) and which it **cannot** (risk of bias, effect measures, synthesis methods, reporting-bias assessment, certainty assessment, protocol registration). Say so item by item.
7. **Retracted records** are counted in the flow and listed by title and DOI in the Retracted records panel ("retracted per OpenAlex at snapshot").

## EDUINTEL conventions

- The **mandatory statement**, shown next to every rendering of the flow:

> This diagram follows the *layout* of the PRISMA 2020 flow diagram so that readers can see how records were selected. EDUINTEL is **not** a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out.

- File: `site/data/flow.json` (schema `eduintel-flow v1`). `research-methodology.md` §2.2 calls it `data/flow.json`; the build writes the published copy under `site/data/`.
- Included-box sub-counts: records classified to ≥ 1 of the 18 taxonomy categories; records whose study design was classified with confidence ≥ medium.
- Wording: "records" (not "studies") before inclusion; "included in the research map" (not "included in the review").
- Source boxes show the query ids (e.g. `oa-core-v1`, `eric-v1`), the snapshot date and the API's reported total at retrieval time, because live counts drift.

## Quality checklist

- [ ] Honesty statement present, verbatim, adjacent to the diagram and in the dataset report.
- [ ] No text anywhere says "systematic review", "PRISMA-compliant" or "partially compliant" about EDUINTEL.
- [ ] All arithmetic checks pass; each excluded record is counted once.
- [ ] Exclusion reasons use the fixed vocabulary; the language exclusion is labelled as a known bias.
- [ ] Threshold τ and the per-dimension caps (if any) are stated, since caps limit completeness.
- [ ] Diagram has a text/table alternative; numbers match `flow.json`.

## Common pitfalls

- Hand-editing counts in the SVG so they drift from the data.
- Counting one record under two exclusion reasons.
- Calling rule-based screening "screening by reviewers".
- Omitting the "missing abstract" and "retracted" boxes, which hides real losses.
- Using the official PRISMA logo or template styling in a way that implies endorsement.

## Who holds this skill

- ★ Expert: **Method** (`methodology-expert`).
- ○ Working: **Curator** (`dataset-expert`, supplies counts and reasons), **Visual** (`visualization-expert`, renders the diagram).

## Additional resources

- [flow-template.json](flow-template.json): the `flow.json` shape, the verbatim honesty statement and the arithmetic checks.

## References

- `docs/research-methodology.md` §2.2 (flow and statement), §2.4 (criteria I1–I8), §3.1, §4.1
- `docs/ethics-and-responsible-research.md` R11, R12 (flow + retracted panel)
- `docs/academic-datasets.md` §2.1 (live counts drift), §4.2 (query ids)
- `knowledge/methodology-expert/`, `knowledge/dataset-expert/`
- PRISMA 2020 flow diagram: https://www.prisma-statement.org/prisma-2020-flow-diagram (the diagram "depicts the flow of information through the different phases of a systematic review"; verified 2026-12-03)
- Page MJ et al. (2021) PRISMA 2020 statement, BMJ 372:n71: https://doi.org/10.1136/bmj.n71
- PRISMA-ScR (scoping reviews): https://doi.org/10.7326/M18-0850 · PRISMA-S (search reporting): https://doi.org/10.1186/s13643-020-01542-z
