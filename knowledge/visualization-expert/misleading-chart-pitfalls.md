# Misleading-chart pitfalls: truncated axes, area distortion, dual axes, partial-year trends

**Owner:** Visual (`visualization-expert`) · **Boundary:** "Must not use encodings that exaggerate small differences" · **Verified:** 2026-12-03

## 1. Truncated value axes

* **Evidence.** Pandey et al. (CHI 2015) tested three common distortions: "truncated axis", "area as quantity" and "aspect ratio" (plus an inverted axis). They found that viewers' judgements of the size of differences were measurably exaggerated by the deceptive versions. Correll, Bertini & Franconeri (CHI 2020) open with: "Bar charts with y-axes that don't begin at zero can visually exaggerate effect sizes". They also found that "the subjective impact of axis truncation is persistent across visualizations designs, even for designs with explicit visual cues that indicate truncation has taken place".
* **Nuance.** Correll et al. also show cases where truncation helps, depending on "communicative and analytic intent". They suggest designers consider "the scale of the meaningful effect sizes".
* **EDUINTEL rule.** **Bars always start at zero** (bar length encodes the value). Dot and line charts of shares may use a non-zero baseline only if the axis is clearly labelled **and** the differences shown are meaningful at that scale. Default to zero for shares (0–100%) unless the task is reading change. A break mark does not undo the effect (Correll et al.), so do not rely on one.

## 2. Area and volume distortion

* Cleveland & McGill (1984) rank area below length and position, and volume lower still. Area judgements are biased compared with length.
* Pandey et al.'s "area as quantity" condition (a bubble chart) misled participants.
* **Common EDUINTEL traps:** bubble charts of entity counts, node sizes in network views, word clouds, and icons scaled in two dimensions.
* **Rules.** Prefer bars or dots. If size must encode a quantity, scale **area** (radius ∝ √value), add a size legend, and print the numbers. Never scale both width and height of an icon by the value.

## 3. Dual value axes

* Few (2008) argues that two quantitative scales on one axis encourage magnitude comparisons that are "completely meaningless and inaccurate". Where the lines cross "is arbitrary". He concludes: "It is inappropriate to use more than one quantitative scale on a single axis". His alternatives are side-by-side graphs, or indexing both series to a common scale.
* Isenberg et al. (2011) studied a related but different design, **dual-scale charts** (two resolutions on one chart for focus + context). Their study suggests "cut-out charts" that keep full context work best, and that "superimposed charts in which focus and context overlap … should be avoided".
* **EDUINTEL rule.** No dual y-axes. To compare "records per year" with "share mentioning chatbots", use two aligned panels with a shared x-axis (small multiples), or index both to 100 in a base year and label that clearly.

## 4. Partial-year and growth-confounded trends

* The latest year in a snapshot is **always incomplete**: the snapshot date plus indexing lag. `docs/advanced-nlp-methods.md` §2.6 states: "the latest year is always incomplete". Raw counts also grow with total publishing volume.
* **What goes wrong:** a bar for 2026 (to snapshot date) looks like a collapse, and a raw-count rise for any topic looks like growing interest when the whole field is growing.
* **Rules (project V1):**
  * Show **shares** (topic records ÷ all records that year) next to counts.
  * **Mark the partial year:** hatched or lighter fill, an asterisk in the label ("2026*"), and a caption "*to snapshot date YYYY-MM-DD; incomplete".
  * **Minimum-N suppression:** do not plot a share when the year has fewer than about 20 records. Show "n too small" instead.
  * **Never extrapolate** or fit a trend line through the partial year.

## 5. Other pitfalls that matter here

| Pitfall | Why it misleads | EDUINTEL guard |
|---|---|---|
| Aspect ratio stretched to steepen slopes (Pandey et al.) | Exaggerates change | Fixed chart aspect ratio from the spec; same y-range across small multiples |
| Inverted axis | Reverses perceived direction | Never invert value axes |
| Unequal year bins or a missing year | Fake gaps or trends | Continuous year scale; zero-count years shown explicitly |
| Rainbow or red–green colour maps | Uneven perceptual steps; inaccessible (Crameri et al. 2020) | Sequential single-hue or perceptually uniform map |
| Percentages without n | Hides tiny denominators | n in labels and tooltips; suppression rule |
| Cherry-picked window | Trend depends on start year | Default to the full 2015–2026 range; state any filters |
| Classifier output shown as fact | Hides error rates | Caption "automatic classification; see evaluation"; link to P/R/F1 |
| Causal layout (arrows, "leads to") | Implies effects | No arrows between topics; neutral verbs |

## Review checklist (before merge of any chart)

- [ ] Bars start at zero; no dual axes; no inverted axes
- [ ] Size encodings use area with a legend, or have been replaced by position
- [ ] Partial year marked, shares shown, small-n suppressed
- [ ] Same scale across small multiples (or each panel's scale stated clearly)
- [ ] Caption states the denominator, snapshot date and classifier caveat
- [ ] No causal wording or arrows

## How this applies to EDUINTEL

* `site/js/charts.js` hard-codes `y(0)` as the bar baseline. There is no API option to change it.
* The trends JSON from `nlp/advanced/trends` carries `{year, count, total, share, partial: bool, suppressed: bool}`, so the chart cannot forget the partial-year and small-n rules.
* The QA agent's browser tests check for the partial-year marker and that bar `y + height` equals the zero line.

## Sources

* Pandey, A. V., Rall, K., Satterthwaite, M. L., Nov, O. & Bertini, E. (2015). How Deceptive are Deceptive Visualizations? An Empirical Analysis of Common Distortion Techniques. *CHI '15*, 1469–1478. https://doi.org/10.1145/2702123.2702608 (Verified: 2026-12-03 via Crossref; technique names from a ResearchGate excerpt; full text not read)
* Correll, M., Bertini, E. & Franconeri, S. (2020). Truncating the Y-Axis: Threat or Menace? *CHI '20*, 1–12. https://doi.org/10.1145/3313831.3376222 (Verified: 2026-12-03; abstract read via Semantic Scholar API)
* Few, S. (2008). Dual-Scaled Axes in Graphs: Are They Ever the Best Solution? Perceptual Edge. https://www.perceptualedge.com/articles/visual_business_intelligence/dual-scaled_axes.pdf (Verified: 2026-12-03; text excerpt read via search)
* Isenberg, P., Bezerianos, A., Dragicevic, P. & Fekete, J.-D. (2011). A Study on Dual-Scale Data Charts. *IEEE TVCG* 17(12):2469–2478. https://doi.org/10.1109/TVCG.2011.160 (Verified: 2026-12-03; abstract read)
* Cleveland, W. S. & McGill, R. (1984). *JASA* 79(387):531–554. https://doi.org/10.1080/01621459.1984.10478080 (Verified: 2026-12-03)
* Crameri, F., Shephard, G. E. & Heron, P. J. (2020). The misuse of colour in science communication. *Nature Communications* 11:5444. https://doi.org/10.1038/s41467-020-19160-7 (Verified: 2026-12-03; abstract read)
* Project docs: `docs/advanced-nlp-methods.md` §2.6 (partial year, shares, minimum-N)
