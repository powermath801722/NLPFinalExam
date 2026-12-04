# Heatmaps for the potential-gap matrix

**Owner:** Visual (`visualization-expert`) with Evidence (`evidence-expert`) · **Skill:** `research-gap-analysis` (working) · **Verified:** 2026-12-03

## What the gap matrix is

`docs/advanced-nlp-methods.md` §2.9 defines EDUINTEL's gap matrix as counts of records per **dimension × population × design** cell. It has a strict caveat: a low count can be "a **retrieval artefact** (search-string coverage, English-only, abstract availability) or a **classifier miss**, not a true gap". The verdict is to label it "Apparent gaps in this corpus" (the project rules: "potential gaps requiring human verification") and to "suppress colour intensity for cells whose classification confidence is mostly low".

## Why a heatmap, and its perceptual cost

A heatmap shows a 2-D table of counts as coloured cells. It is good at **overview tasks**: where are the empty rows, the dense blocks, the isolated cells. Wilkinson & Friendly (2009) trace the history of the cluster heat map in statistics (bibliographic record verified).

Its cost: Cleveland & McGill (1984) rank "shading, color saturation" **last** among elementary perceptual tasks. People cannot read exact values or ratios from colour. Therefore:

* **print the count in every cell** (colour for the pattern, number for the value);
* use a **sequential single-hue** scale with monotonic lightness (see `colour-and-colour-blind-safe-palettes.md`);
* show a **legend with numeric bins**.

## Design specification

| Element | Rule |
|---|---|
| Rows / columns | Taxonomy dimensions × population (or design). Fixed, documented order, not re-sorted per view, so that users can compare views. An optional "sort by total" toggle is fine |
| Third variable (design) | Do **not** encode it as a third colour channel. Use a filter control or **small multiples** (one heatmap per design group, shared colour scale) |
| Colour scale | 5–7 discrete bins (e.g. 0, 1–2, 3–5, 6–10, 11–25, >25), with the bins stated in the legend. Binning avoids one dominant cell washing out everything else; a log scale is an alternative but must be labelled |
| Zero cells | White with a visible border and a printed "0", or a hatch pattern. Never the same colour as missing data |
| Low-confidence cells | Reduced opacity or a hatch pattern plus a "†" marker, with an explanation in the legend. Hatching gives a non-colour cue (WCAG 1.4.1, technique G111 "color and pattern") |
| Small totals | If a row's total is below the minimum-N rule, grey the row out and say "too few records to compare" |
| Cell text | Choose black or white per cell to keep ≥ 4.5:1 text contrast |
| Interaction | Clicking a cell lists the records (ids, titles, links), so every number is traceable |
| Caption (fixed) | "Counts of records in this corpus per cell. Empty or low cells are **potential gaps requiring human verification**: they may reflect search coverage, English-only sources, missing abstracts or classifier errors." |
| Accessible alternative | The same matrix as an HTML `<table>` with row and column headers (`<th scope>`), plus a `<desc>` that names the empty cells |

## SVG sketch

```js
// rows, cols: arrays of {id,label}; cells: Map("rowId|colId" -> {n, lowConf})
function heatmapSVG({ rows, cols, cells, bins, ramp, cell = 44, m = { top: 120, left: 180 } }) {
  const binOf = (n) => bins.findIndex((b) => n <= b);            // bins = [0, 2, 5, 10, 25, Infinity]
  const out = [];
  rows.forEach((r, i) => cols.forEach((c, j) => {
    const v = cells.get(`${r.id}|${c.id}`) ?? { n: 0, lowConf: false };
    const fill = v.n === 0 ? "#ffffff" : ramp[binOf(v.n)];
    const x = m.left + j * cell, y = m.top + i * cell;
    out.push(`<g><rect x="${x}" y="${y}" width="${cell}" height="${cell}" fill="${fill}" stroke="#bbb"`
      + `${v.lowConf ? ' fill-opacity="0.45"' : ""}><title>${r.label} × ${c.label}: ${v.n} records`
      + `${v.lowConf ? " (mostly low-confidence labels)" : ""}</title></rect>`
      + `<text x="${x + cell / 2}" y="${y + cell / 2}" dy="0.35em" text-anchor="middle" fill="${labelColour(fill)}">`
      + `${v.n}${v.lowConf ? "†" : ""}</text></g>`);
  }));
  return out.join("");
}
```

(Design sketch, not run; `labelColour` and the ramp are defined in the colour note.)

## Pitfalls

* Reading a white cell as "nobody studies this". It means only that no record **in this snapshot** was **classified** into that cell.
* Normalizing by row (percentages) hides that some rows have tiny totals. Show counts by default and offer row shares as a toggle that also shows the row n.
* Clustering or reordering rows by similarity creates apparent "blocks" from noise when counts are small.
* Too many columns force tiny cells and rotated labels. Over about 15 columns, split into small multiples or use filters.

## How this applies to EDUINTEL

* `nlp/advanced/gaps` exports **only non-zero cells** plus the full row and column lists (size budget from the methods doc). The chart fills zeros itself. Each cell carries `n`, `low_conf_share` and a record-id list (or a pointer to one).
* The Research Gap Observatory uses this specification. The Evidence agent signs off the caption wording before release.
* QA tests check: the caption is present, every displayed number matches the JSON, zero cells show "0", and the accessible table exists.

## Sources

* Wilkinson, L. & Friendly, M. (2009). The History of the Cluster Heat Map. *The American Statistician* 63(2):179–184. https://doi.org/10.1198/tas.2009.0033 (Verified: 2026-12-03 via Crossref; full text not read)
* Cleveland, W. S. & McGill, R. (1984). *JASA* 79(387):531–554. https://doi.org/10.1080/01621459.1984.10478080 (Verified: 2026-12-03)
* W3C, Understanding SC 1.4.1 Use of Color (G111): https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html (Verified: 2026-12-03)
* Project docs: `docs/advanced-nlp-methods.md` §2.9 and §4 (gap matrix verdict, caption, size budget); `CLAUDE.md` §10 (potential gaps)
