# Small multiples (faceting) for EDUINTEL trends and comparisons

**Owner:** Visual (`visualization-expert`) · **Verified:** 2026-12-03

## What they are and why they work

Midway (2020, *Patterns*) describes the technique: "repeat a figure to highlight differences. This approach is often called *small multiples*", also known as "paneling or faceting". Each panel varies one factor (a time step, a group, a category), and "the objective of small multiples is to make the data inevitably comparable". The term is commonly attributed to Edward Tufte; that attribution was not checked against Tufte's books in this pass.

In Munzner's (2014) vocabulary this is **juxtaposition**: separate views side by side instead of superimposing everything in one view (a search excerpt of the book text refers to "juxtaposed small multiples"; the chapter was not read in this pass).

Perceptually, panels with **identical scales** turn comparisons into "positions along nonaligned scales", which Cleveland & McGill (1984) rank second only to position on a common scale. A stacked area chart forces every inner layer onto a shifting baseline, where only length judgements are possible. Few (2008) recommends separate, closely placed graphs as the alternative to dual-scaled axes.

## When to use them in EDUINTEL

| Question | Instead of… | Use |
|---|---|---|
| How did each research dimension's share change 2015–2026? | 12-layer stacked area or 12 coloured lines | 12 small line panels of share, same y-scale, same x-range |
| Do designs differ across populations? | One heatmap with a third variable encoded in colour | One heatmap per design group, shared colour scale |
| Compare total records and the share about chatbots | Dual y-axis | Two aligned panels (counts above, share below) with a shared x-axis |
| Entity co-mentions for several AI systems | One hairball network | One ego-list or bar panel per AI system |

## Design rules

1. **Shared scales by default.** Same y-domain across panels (for shares, 0 to the max across panels, or 0–100%), same x-domain, same colour scale. If a panel must use its own scale, mark it visibly ("independent y-scale") because readers assume shared scales.
2. **Consistent order.** Order panels by a meaningful key (taxonomy order, or the latest share), and say which.
3. **Minimal repetition.** Show axis labels on the outer panels only. Put the panel title (the category name) inside or directly above each panel.
4. **One highlight colour.** Each panel shows its own series in the accent colour. Optionally show the corpus total or other series in light grey behind it for context.
5. **Partial year and small-n rules apply in every panel** (`misleading-chart-pitfalls.md`): mark the partial year and suppress shares when a year has too few records.
6. **Responsive layout.** At 360 px width, use a single column (or two). The CSS grid reflows, and each panel's SVG uses `viewBox` so it scales.
7. **Accessibility.** Wrap the set in a `<figure>` with one caption. Each panel SVG gets its own short `<title>`. One combined data table covers all panels.

```html
<figure class="multiples" aria-labelledby="sm-cap">
  <div class="grid"> <!-- CSS: grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)) -->
    <svg viewBox="0 0 200 120" role="img" aria-labelledby="sm1-t"><title id="sm1-t">Chatbots: share of records by year</title>…</svg>
    …
  </div>
  <figcaption id="sm-cap">Share of each year's records classified into each dimension (same scale in every panel).
    2026* = partial year to snapshot date. n per year in the table.</figcaption>
</figure>
```

```js
// Shared domain computed once for all panels
const yMax = Math.max(...series.flatMap((s) => s.points.filter((p) => !p.suppressed).map((p) => p.share)));
const y = linearScale([0, niceTicks(yMax).at(-1)], [height - m.bottom, m.top]); // reuse in every panel
```

## Pitfalls

* Independent y-scales without a warning make small categories look as dynamic as big ones.
* Too many panels (> ~16) turns into a texture. Filter or group.
* Panels sorted by an unexplained criterion invite false readings.
* Tiny panels with unreadable tick labels. Keep at least 3 labelled ticks somewhere in each row.

## How this applies to EDUINTEL

* `site/js/charts.js` exposes `smallMultiples(container, series, panelFn, {sharedY: true})`. The shared-scale default lives in code, not in the caller.
* Trends JSON already carries `share`, `partial` and `suppressed`, so each panel applies the same rules.
* The dimension-trends page and the design-by-population view use small multiples instead of stacked or dual-axis charts.

## Sources

* Midway, S. R. (2020). Principles of Effective Data Visualization. *Patterns* 1(9):100141. https://doi.org/10.1016/j.patter.2020.100141; full text https://pmc.ncbi.nlm.nih.gov/articles/PMC7733875/ (Verified: 2026-12-03; DOI via Crossref, small-multiples passage via a search excerpt of the PMC page)
* Munzner, T. (2014). *Visualization Analysis and Design*. https://doi.org/10.1201/b17511 (Verified: 2026-12-03 bibliographic record only)
* Cleveland, W. S. & McGill, R. (1984). *JASA* 79(387):531–554. https://doi.org/10.1080/01621459.1984.10478080 (Verified: 2026-12-03)
* Few, S. (2008). Dual-Scaled Axes in Graphs. https://www.perceptualedge.com/articles/visual_business_intelligence/dual-scaled_axes.pdf (Verified: 2026-12-03, excerpt)
* Tufte attribution: **not verified** in this pass.
