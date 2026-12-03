# EDUINTEL chart checklist

Run this for every chart before it ships. A "no" on any starred item blocks release.

## Data and honesty

- [ ] * The chart reads from a `site/data/*.json` file produced by the build; no numbers are typed into JS or SVG.
- [ ] * n is visible (total records in view, and per bar/cell where it matters).
- [ ] * Counts are described as records, not studies or evidence: "N records mention X".
- [ ] * No single "evidence score", quality score, certainty label, traffic-light or good/bad colour scale.
- [ ] * Tone (VADER) is labelled "evaluative tone (exploratory)", sentence-level, and is not coloured as good/bad.
- [ ] * Co-occurrence charts/tables carry "Co-occurrence means mentioned together, not that one affects the other."
- [ ] * Gap matrices are titled "Potential gaps in this corpus (requiring human verification)".
- [ ] Trend charts show shares of each year's corpus as well as counts; the partial current year is shaded and labelled; years with fewer than about 20 records are suppressed for shares; no extrapolation.
- [ ] "Unclassified" and "not stated" categories are shown, not dropped.
- [ ] Low-confidence classifications are visually distinct (outline/hatched) or can be filtered out, and their share is stated.
- [ ] Every mark or cell links to the list of underlying records.
- [ ] "Exploratory" badge on tone, NMF topics, co-occurrence, gap matrix and trend charts.

## Encoding

- [ ] Bar/column charts start at zero; no truncated axes for counts.
- [ ] Axes labelled with units (records, % of year's records); tick labels readable.
- [ ] Categorical colours are distinguishable for colour-vision deficiency and paired with labels or patterns; no colour-only meaning.
- [ ] Sequential palette for counts (light = low); diverging palette only for a meaningful midpoint.
- [ ] No 3-D, no pie charts with more than about 5 slices, no dual y-axes, no area-encoded bubbles without a legend.
- [ ] Sorting is meaningful (by count or by the fixed dimension order), and stated.

## Accessibility

- [ ] `<figure>` + `<figcaption>` with title, what is counted, n, snapshot date and caveat.
- [ ] SVG `role="img"` with accessible name/description; "Show data table" toggle with a real `<table>`.
- [ ] Text 4.5:1 and marks 3:1 contrast; targets at least 24×24 CSS px or reachable via the table.
- [ ] Keyboard access to every interactive mark (or its table row); tooltips also on focus.
- [ ] Respects `prefers-reduced-motion`; readable at 320 px width.

## Provenance

- [ ] Footer or caption: "Data snapshot YYYY-MM-DD · pipeline vX.Y.Z".
- [ ] Method label: which library/method produced the values (NLTK, spaCy, rule-based classifier, scikit-learn NMF).
