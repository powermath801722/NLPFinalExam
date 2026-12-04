# Visualization best practice: choose the chart by the task

**Owner:** Visual (`visualization-expert`) · **Skill:** `data-visualization` · **Verified:** 2026-12-03

## Start from the task, not the chart type

Munzner's *Visualization Analysis and Design* (2014) frames every design as **what** data, **why** (the user's task) and **how** (the visual encoding). Two of its principles are commonly cited, and are visible in her course slides ("Channels: Expressiveness Types And Effectiveness Ranks"):

* **Expressiveness:** the encoding should express exactly the data's structure and no more. For example, do not imply an order for categories that have none.
* **Effectiveness:** put the most important attribute on the most accurately perceived channel.

The empirical basis for "most accurately perceived" is Cleveland & McGill (1984), *JASA* 79(387):531–554. They identified elementary perceptual tasks and ordered them by how accurately people extract quantities. The paper lists them "from most to least accurate":

1. Position along a common scale
2. Positions along nonaligned scales
3. Length, direction, angle
4. Area
5. Volume, curvature
6. Shading, color saturation

Their resulting guideline: graphs "should employ elementary tasks as high in the ordering as possible". They base length > area > volume partly on psychophysics. Perceived magnitude follows a power law in which area and volume judgements are biased downward compared with length.

## EDUINTEL tasks → chart forms

| User task (why) | Data (what) | Recommended form (how) | Avoid |
|---|---|---|---|
| Compare counts across categories (records per design, per population) | 1 categorical + 1 count | **Horizontal bar chart** sorted by value, zero baseline, labels on bars | Pie/donut with >3 slices, 3-D bars, bubbles |
| Compare a share within each year (e.g. % of records about chatbots) | year × share | **Line or dot chart of shares** with counts in the tooltip and the partial year marked | Raw counts alone, because total output grows every year |
| See composition over time | year × category shares | **Small multiples** of share lines (one panel per category, common y scale) | Stacked areas with >4 layers (inner layers sit on nonaligned baselines) |
| Find empty or sparse cells (gap matrix) | category × category × count | **Heatmap** with numbers in cells and a sequential palette | Diverging palette for counts, colour without numbers |
| Rank entities by mentions | entity × count | Sorted bar or dot plot, top-N with N stated | Word clouds (font size encodes area poorly, and word length confounds it) |
| Read the method flow (records in/out) | stage counts | PRISMA-style flow diagram | Sankey with unlabeled widths |
| Explore co-mentions | entity pairs | **Sortable table** (V1) | Force-directed graph (positions are not measurements) |
| Inspect one sentence's structure | parse | displaCy SVG sample | Parses for every sentence |

Why each choice follows the ranking:

* Bars and dot plots use **position on a common scale** (rank 1). Pies use **angle and area** (ranks 3–4).
* Small multiples move comparison onto **identical nonaligned scales** (rank 2) and avoid stacked inner layers. In a stacked chart only the bottom layer and the totals share a common baseline.
* Heatmaps use **colour saturation/shading** (rank 6, the least accurate), so print the numbers in the cells. The colour shows the overall pattern and the number gives the value.

## Mandatory chart furniture (project standard)

Every chart has:

1. A **title** that states what is shown, not a conclusion ("Records per study design, 2015–2026, n = 2,487").
2. **Axis labels with units** ("Number of records", "Share of the year's records, %").
3. **n**: the total, and per group where groups differ.
4. A **plain-language caption** with the definition and the main caveat (classifier-based, abstract-level, snapshot date).
5. A **text alternative** (see `accessible-svg-charts.md`) and a data table toggle.
6. **Provenance:** snapshot date and pipeline version, from `build_info.json`.

## Minimalism without deception

* Remove decorative gridlines, 3-D, gradients and drop shadows. Keep light reference gridlines, because they help people read position.
* Sort categorical bars by value unless the categories have a natural order (years, education levels).
* Label directly instead of using a distant legend where possible.
* Use one accent colour for the focus series and grey for context.

## How this applies to EDUINTEL

* `site/js/charts.js` implements four primitives: sorted bar, share line/dot with partial-year marker, heatmap with cell labels, and small-multiples wrapper. Every view composes these, which keeps the visual language consistent and testable.
* Each chart spec (in the chart-spec doc) records: task, data file, encoding, n source, caption text and alternative-text template. The QA agent checks the furniture list in Playwright tests.
* Boundaries from the roster: no encodings that exaggerate small differences, no layout that implies causation.

## Sources

* Munzner, T. (2014). *Visualization Analysis and Design*. A K Peters/CRC Press. https://doi.org/10.1201/b17511 (Verified: 2026-12-03 via Crossref metadata; the book text was not read. The two principles are cited from Munzner's course slides, https://www.cs.ubc.ca/~tmm/talks/vad/436V-22-4x4.pdf, seen as a search excerpt only)
* Cleveland, W. S. & McGill, R. (1984). Graphical Perception: Theory, Experimentation, and Application to the Development of Graphical Methods. *JASA* 79(387):531–554. https://doi.org/10.1080/01621459.1984.10478080 (JSTOR: https://doi.org/10.2307/2288400) (Verified: 2026-12-03; Crossref metadata, JSTOR abstract, and the ordered list read in a hosted copy of the paper)
* Midway, S. R. (2020). Principles of Effective Data Visualization. *Patterns* 1(9). https://doi.org/10.1016/j.patter.2020.100141 (Verified: 2026-12-03 via Crossref; small-multiples passage seen in the PMC search excerpt)
* Project docs: `docs/expert-roster.md` §14 (quality standards and boundaries), `docs/advanced-nlp-methods.md` §2.6 (normalised trends)
