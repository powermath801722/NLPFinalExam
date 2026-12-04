# Knowledge base: Visual, Data Visualization Expert (`visualization-expert`)

Reference notes for EDUINTEL's dependency-free SVG charts (`site/js/charts.js`) and chart specs. Sources were checked on **2026-12-03** (W3C WCAG 2.2 Understanding pages, MDN, prisma-statement.org, Crossref-verified papers). Code snippets were run in Node 22 where marked. Each note ends with a "How this applies to EDUINTEL" section.

| Note | One-line summary |
|---|---|
| [chart-choice-by-task.md](chart-choice-by-task.md) | Choose the chart by the user's task: Munzner's expressiveness and effectiveness, Cleveland & McGill's perceptual ranking, EDUINTEL task → chart table, mandatory chart furniture |
| [accessible-svg-charts.md](accessible-svg-charts.md) | WCAG 2.2 SC 1.1.1, 1.4.1 and 1.4.11 for charts; SVG `<title>`/`<desc>`, `role="img"`, data tables; Okabe–Ito contrast table |
| [misleading-chart-pitfalls.md](misleading-chart-pitfalls.md) | Truncated axes, area distortion, dual axes, partial-year and growth-confounded trends, with empirical sources and a review checklist |
| [colour-and-colour-blind-safe-palettes.md](colour-and-colour-blind-safe-palettes.md) | Okabe–Ito palette (hex from R's definition), which colours fail 3:1 on white, entity-label mapping, sequential ramps for counts |
| [heatmaps-for-gap-matrices.md](heatmaps-for-gap-matrices.md) | Heatmap spec for the potential-gap matrix: printed counts, binned sequential scale, zero and low-confidence cells, fixed caption |
| [small-multiples.md](small-multiples.md) | Faceted panels with shared scales instead of stacked areas, dual axes or hairballs; layout and accessibility |
| [prisma-2020-flow-diagram.md](prisma-2020-flow-diagram.md) | Official PRISMA 2020 template boxes and conventions, EDUINTEL's PRISMA-style mapping, and the mandatory "not a systematic review" statement |
| [displacy-svg-embedding.md](displacy-svg-embedding.md) | Making build-time displaCy SVG responsive (`viewBox`), accessible and theme-aware; unique ids; CSP note |
| [vanilla-js-svg-charts.md](vanilla-js-svg-charts.md) | Tested scales, ticks, a bar-chart builder and a contrast helper in dependency-free JS; string vs DOM building; testing |

**Standing constraints:** every chart has a title, axis labels with units, n and a plain-language caption. Bars start at zero. No dual axes. The partial year is marked. Colour is never the only cue. No layout or arrow implies causation. Gaps are "potential gaps requiring human verification".
