---
name: data-visualization
description: Design honest, accessible SVG charts for EDUINTEL - counts with n, shares over time with partial-year marking, heatmaps for potential-gap matrices, evidence-profile bars, co-occurrence tables, the PRISMA-style flow - with labelled axes and units, fixed caveat captions, text alternatives and data tables, and no single evidence score or misleading encodings. Use when choosing a chart form, building a chart in site/js, shaping the JSON a chart consumes, writing chart captions, or reviewing a dashboard for misleading visuals.
---

# Data Visualization

## Purpose

Charts are where EDUINTEL is most likely to overstate. A tall bar reads as "more evidence", a green cell as "works", an edge as "causes". This skill picks chart forms that show what the corpus contains (records, designs, years, mentions) and prevents encodings that imply effectiveness, quality or causation.

## When to use / when not to

Use it when:
- choosing or building any chart in `site/js/charts/` (vanilla JS, hand-built SVG);
- defining the aggregate JSON a chart reads (`site/data/aggregates.json`, `trends.json`, `gap_matrix.json`, `flow.json`);
- writing captions, legends and tooltips;
- reviewing a page for misleading visuals.

Do not use it for:
- the accessibility mechanics of the page (see `frontend-accessibility`, which this skill relies on);
- deciding whether a cell is a gap (see `research-gap-analysis`).

## Procedure

1. **State the question** the chart answers in one sentence ("How many included records per year mention academic integrity, as a share of that year's records?"). If the honest answer is a table, use a table.
2. **Choose the form:**

   | Question | Form |
   |---|---|
   | Records per category (dimension, design, population) | Horizontal bar, zero baseline, sorted, n labels |
   | Change over time | Line or column of **shares** with counts on hover/table; partial year shaded |
   | Dimension × population × design coverage | Heatmap of counts with numbers in cells; sequential palette; low-confidence cells hatched |
   | Evidence profile per dimension | Stacked or small-multiple bars by design / N band / reported direction, including "unclassified" and "not stated" |
   | Co-occurrence of entities | Sortable table (pair, count, link to sentences); graph view is future work |
   | Selection of records | PRISMA-style flow diagram + honesty statement |
   | Conflicting findings | Side-by-side sentence lists, never a net bar |
   | Tone | Distribution of sentence-level scores, labelled exploratory; never per-dimension "positivity" ranking |

3. **Shape the data in the build**, not in the browser: precomputed rows with `n`, `share`, `low_conf_share`, `record_ids` (or a link key), snapshot date and method label. Keep each chart file small and lazy-loaded.
4. **Encode honestly:** zero baselines for counts; labelled axes with units; colour only for category or magnitude, never for "good/bad"; no 3-D, dual axes or area-scaled bubbles. Show "unclassified".
5. **Caption with the fixed caveat** for the chart type (see conventions). Add the "Exploratory" badge where required.
6. **Make it inspectable:** every bar or cell links to its records; tooltips also work on keyboard focus; a "Show data table" toggle renders the same rows.
7. **Run** [chart-checklist.md](chart-checklist.md). Starred items block release.

## EDUINTEL conventions

- Captions:
  - Counts: "N records mention X (titles and abstracts, snapshot YYYY-MM-DD)." Never "research shows" or "N studies show X works".
  - Evidence profile: "Descriptive counts from abstracts. Not a quality or certainty rating."
  - Co-occurrence: "Co-occurrence means mentioned together, not that one affects the other."
  - Gap matrix: "Potential gaps in this corpus, requiring human verification. Low counts can reflect search terms, English-only inclusion, missing abstracts or classifier misses."
  - Trends: "Share of each year's included records. YYYY is incomplete (indexing lag)."
- No single evidence score, star rating, GRADE-like label or traffic-light colour anywhere.
- No author or institution leaderboards; geography is "as reported in affiliations".
- The corpus is heavily post-2023 (OpenAlex broad query: 3,313 records in 2023 vs 31,394 in 2026 on 2026-12-03), so raw-count trends mostly show publishing growth; shares are required.
- Example gap-matrix row:

```json
{"dimension": "equity_accessibility", "population": "k12", "design_group": "experimental",
 "n": 3, "low_conf_share": 0.67, "records_key": "gap/equity_accessibility/k12/experimental"}
```

## Quality checklist

- [ ] Chart form matches the question; a table was considered.
- [ ] n visible; zero baseline for counts; axes and units labelled.
- [ ] Fixed caveat caption present; exploratory badge where needed.
- [ ] No good/bad colour, no single score, no causal visual metaphor (arrows between concepts).
- [ ] Unclassified / not stated shown; low-confidence distinguished.
- [ ] Data table and click-through to records work.
- [ ] Snapshot date and method label shown.
- [ ] chart-checklist.md completed.

## Common pitfalls

- Plotting raw yearly counts and calling it "growing interest in X".
- Colouring dimensions by average VADER tone.
- A force-directed graph whose distances readers interpret as meaningful.
- Dropping the current partial year's dip without explanation, or leaving it in unshaded.
- Summing sample sizes (students, teachers, essays) across studies.
- Heatmap colour intensity driven by cells that are mostly low-confidence classifications.

## Who holds this skill

- ★ Expert: **Visual** (`visualization-expert`).
- ○ Working: **Interface** (`frontend-engineer`), **Graph** (`knowledge-graph-expert`).

## Additional resources

- [chart-checklist.md](chart-checklist.md): release checklist for every chart (honesty, encoding, accessibility, provenance).

## References

- `docs/advanced-nlp-methods.md` §2.6 (normalised trends, partial year, min-N), §2.8 (co-occurrence table and caption), §2.9 (gap matrix)
- `docs/research-methodology.md` §2.11, §4.3 (evidence profile card), §4.4 (conflict view)
- `docs/ethics-and-responsible-research.md` §2.5 (misrepresentation risks), R2, R6, R7, R15
- `docs/academic-datasets.md` §2.1 (year distribution)
- `knowledge/visualization-expert/`, `knowledge/knowledge-graph-expert/`
- WCAG 2.2 non-text contrast and use of colour: https://www.w3.org/TR/WCAG22/
- W3C WAI images tutorial, complex images: https://www.w3.org/WAI/tutorials/images/complex/
