# EDUINTEL visualization guide

**Owner:** Visual (`visualization-expert`) · **Code:** `site/js/charts.js`, `site/css/charts.css` · **Tests:** `tests/browser/test_charts.mjs` · **Written:** 2026-12-04

## 1. Research question

Which chart forms, encodings and captions let EDUINTEL show what its corpus contains (records, designs, years, mentions) without implying that an intervention works, that a count is a quality score, or that co-occurrence is causation, and how is each chart made accessible?

## 2. Detailed findings: what each chart is, and what it must not be read as

Every chart is a `<figure>` with a visible caption (title, plain-language caption, `Method: … · n = … · Snapshot …`, caveats), an SVG with `role="img"`, and a "Show data table" `<details>` holding a real `<table>`. Counts are **records**, never studies, participants or effects. Rules come from `CLAUDE.md` §§1, 6, 9, 10, ADR-0005, ADR-0006 §10, `data/metadata/evidence_profile_spec.json`, `data/metadata/gap_matrix_spec.json` and `docs/methodology.md` §4.

| Chart (function) | Used for | Encoding | Fixed wording and rules | Must NOT be read as |
|---|---|---|---|---|
| Bar (`barChart`) | Records per category, design, population, source, theme, entity type | Length from a zero baseline; value printed at the bar end (with `n` when it differs); one neutral colour; order as supplied, with the order stated | "N records in this corpus carry …". Suppressed bars (below the minimum N) print the word "suppressed" and have no bar. Zero is drawn as an empty bar with "0" | "More records means better or stronger evidence". Bars from multi-label data overlap and need not sum to n (the caption says so when `multiLabel` is set) |
| Stacked bar (`stackedBar`) | Mix of designs or populations within a category or year | Segment length; colour **and** texture **and** a direct legend; segment counts printed; "Unclassified" and "Not stated" are ordinary series and are never dropped; normalised mode prints each category's n | Normalised bars: "compare shares, not heights" | A ranking of series, or a verdict that one design is "best". Not a vote count |
| Line (`lineChart`) | Share of each year's records over time | Shares from y = 0; marker **shape** per series (colour is secondary); partial year: shaded band labelled "partial year", dashed segment and hollow marker; suppressed years: line breaks and years are listed | "Share of each year's included records. YYYY is incomplete (indexing lag). Not a forecast." Years under the minimum N are not plotted | Growth in "interest" (the corpus is a seeded sample and heavily recent), a forecast, or a trend in effectiveness |
| Heatmap (`heatmap`) | Gap matrix (category × population or design group); evidence landscape | Single-hue sequential ramp, 5 steps plus white for zero; **the count is printed in every cell**; low-confidence cells are hatched (pattern); a potential gap is a dashed outline plus the words "potential gap" | "Potential gaps in this corpus, requiring human verification. Low counts can reflect search terms, English-only inclusion, missing abstracts or classifier misses." No red, orange, traffic lights or sorting by gap count | "Research is missing here". An empty or low cell is a *potential* gap. Cells do not add up to n (multi-label) |
| Flow (`flowDiagram`) | How records were selected (Identification → Screening → Included) | Boxes and flow arrows (arrows show records moving between stages, not influence); neutral greys; counts from `flow.json` only | The mandatory statement (below) is shown in a bordered box directly above the diagram, and the browser re-checks the arithmetic | A PRISMA-compliant systematic review. Counts are records, not studies |
| Ego network (`networkEgo`) | Which entities are mentioned together with one entity (V1 per ADR-0005: the 15 most frequent entities, min support 5) | Fixed ring layout, deterministic, **not** force-directed; neighbours ordered by weight; equal node size and equal line width; the number of records together is printed; entity type is printed as text | "Co-occurrence in abstracts, not causation" and "Distance, angle and line length carry no meaning" | Influence, direction, strength of effect, or importance of an entity. No arrows are ever drawn |
| Distribution (`distribution`) | Sentence-level VADER compound scores; lexical diversity | Histogram of equal-width bins from zero; one neutral colour (no good/bad colours); median as a solid line; thresholds as dotted lines; summary statistics in the caption | "Evaluative tone (VADER) is exploratory and sentence-level; it does not measure whether an intervention works." "Exploratory" badge | A measure of whether AI helps. Never aggregate into a per-category "positivity" score |
| Confusion matrix (`confusionMatrix`) | Rows = reference label, columns = prediction (from `evaluation.json`) | Counts printed; sequential colour by count; heavy outline on the diagonal (agreement) | "AI-assisted reference labels, not human gold" whenever the data says so | Accuracy on other abstracts. The benchmark number does not transfer automatically |

Mandatory PRISMA-style statement (verbatim from `docs/methodology.md` §4; the build's `honesty_statement` is used when it contains the full text, otherwise this text):

> This diagram follows the *layout* of the PRISMA 2020 flow diagram so that readers can see how records were selected. EDUINTEL is **not** a PRISMA-compliant systematic review. It had no pre-registered protocol. Screening was automated, rule-based and applied to titles and abstracts only, with no independent human screeners. No full texts were assessed. No risk-of-bias or certainty-of-evidence assessment was carried out.

### 2.1 What is deliberately not offered

* No single "evidence score", star, grade, traffic light, ranking or net direction. Evidence-profile facets (design, paradigm, N band, direction, limitations) are separate bar charts of counts in a fixed facet order, with "unclear" and "not stated" shown (evidence spec `by_direction` rules). Categories with fewer than 5 records show **numbers only** (`tableOnly`, `data-table-only="true"`).
* No author or institution charts (ADR-0005). No function accepts person-level data.
* No pie, 3-D, dual-axis or area-encoded bubble charts. No force-directed layout.
* No `innerHTML`. All text is inserted with `textContent`, so labels cannot inject markup (tested). Links are accepted only if they are not `javascript:`, `data:` or `vbscript:`.

## 3. Technical implications and API

All functions take `(container, spec)`, clear the container, render a `<figure>` into it and return that `<figure>`. `method` and `caption` are required (a `TypeError` is thrown without them: an unlabelled chart is not shown). `title` is recommended (the first sentence of the caption is used otherwise). Pass `n` so the caption can state it; otherwise it says "n not stated by the caller".

```js
barChart(el, {data:[{label,value,n?,suppressed?,href?}], xLabel, yLabel, caption, method, orientation?:"horizontal"|"vertical",
              title?, n?, valueFormat?:"count"|"percent", unit?, multiLabel?, sortNote?, minN?, tableOnly?, caveat?, snapshot?, exploratory?, width?, id?})
stackedBar(el, {categories:[string|{label,partial?,suppressed?}], series:[{name,values:[number|null]}], xLabel, yLabel, caption, method,
                orientation?, normalize?, n?, multiLabel?, ...})      // also accepts {groups:[{label, parts:[{key,label,n}]}]}
lineChart(el, {series:[{name, points:[{x,y,n?,partial?,suppressed?}]}], xLabel, yLabel, caption, method, yFormat?:"percent"|"share"|"count", minN?, n?, ...})
heatmap(el, {rows:[string|{id,label}], cols:[...], cells:[{row,col,value|n,flag|flagged?,lowConfidence|low?,expected?,lowConfShare?,href?}],
             caption, method, legend?:{hatch?,flag?}, rowLabel?, colLabel?, gap?, n?, ...})
flowDiagram(el, flowData /* flow.json envelope or its data */, opts?:{method?,caption?,title?,snapshot?})
networkEgo(el, {center:{id,label,n_records?}, neighbours:[{id,label,weight,n_records?,kind?,href?}], minSupport?, caption?, method?, ...})
            // also accepts {center, nodes, edges} (graph.json shape)
distribution(el, {bins:[{lo,hi,n}], stats?:{n,min,q1,median,q3,max,mean}, xLabel, yLabel, caption, method, caveat?, markers?:[{x,label}], unit?, ...})
confusionMatrix(el, {labels, matrix, caption, method, provenance?, title?, n?})   // matrix[i][j] = reference i predicted as j
autoResize(el, renderFn, delayMs?)   // re-render on container width change (debounced, no animation)
```

**Axis titles are semantic:** for bar and stacked charts, `xLabel` names the categories and `yLabel` names the value (for example "Records"), in both orientations.

**Table-row contract (what the tests count):** bar = one row per `data` item; stacked = one row per category; line = one row per distinct x; heatmap = one row per supplied cell; flow = one row per displayed count (each source, identified, each removal reason, screened, each exclusion reason, 3 included lines); network = one row per neighbour; distribution = one row per bin; confusion = one row per reference label.

**Adapters** (convenience, no invented numbers; accept the ADR-0001 envelope or its `data`): `barSpecFromAggregates`, `stackedSpecFromAggregates`, `lineSpecFromTrends`, `heatmapSpecFromGapMatrix`, `barSpecFromEvidenceProfile`, `barSpecFromTopics`, `barSpecFromSpacyStats`, `distributionSpecFromNltkStats`, `confusionSpecFromEvaluation`, `egoSpecFromGraph`. Gap flags follow `gap_matrix_spec.json`: `signal` of `low_count_vs_expected` or `zero_count_vs_expected` is a flag; `unreliable_cell` (or `low_conf_share >= 0.5`) is hatched, never flagged.

**CSP and rendering:** no `style` attributes anywhere (classes in `site/css/charts.css`; SVG presentation attributes only for geometry and pattern fills). Ids derive from a hash of the spec, so output is byte-identical across renders and two identical charts on one page still get distinct ids. Charts size to the container width (320 to 960 px); a chart whose natural width is larger (heatmap, flow, network, many bars) sits in a keyboard-focusable horizontal scroller (`role="group"`, `aria-label`). Call `autoResize` or re-render on width change.

## 4. Palette and contrast

Okabe–Ito fails 3:1 against white for orange, sky blue, yellow and grey (`knowledge/visualization-expert/colour-and-colour-blind-safe-palettes.md`, recomputed in the test). Adjustments, all computed with the WCAG 2.2 relative-luminance formula against `#FFFFFF`:

| Mark colour | Hex | Contrast | Change from Okabe–Ito |
|---|---|---|---|
| blue | `#0072B2` | 5.19 | unchanged |
| vermillion | `#D55E00` | 3.87 | unchanged |
| bluish green | `#009E73` | 3.42 | unchanged |
| reddish purple | `#B6709F` | 3.62 | darkened from `#CC79A7` (3.06, borderline) |
| dark orange | `#B07A00` | 3.73 | darkened from `#E69F00` (2.25, fails) |
| mid blue | `#4890C8` | 3.44 | darkened from sky blue `#56B4E9` (2.31, fails) |
| grey | `#767676` | 4.54 | darkened from `#999999` (2.85, fails) |
| yellow `#F0E442` | not used | 1.32 | dropped |

Sequential ramp for counts (white for zero): `#FFFFFF #E3EDF7 #B7D0E8 #86AED6 #4F86BE #1F5F9E`. Printed numbers use ink on steps 0–4 (≥ 5.49:1 against black, ≥ 4.5:1 with the `#1A1A1A` ink) and white on step 5 (6.59:1). Cell borders and axes use `#767676` (4.54:1). Ink `#1A1A1A` 17.40:1, muted text `#595959` 7.00:1. Series are never separated by colour alone: each has a texture, a marker shape or a printed label, and a printed value or table row. Adjacent colours do not need 3:1 against each other (WCAG 2.2 Understanding 1.4.11, line-graph example, as recorded in the knowledge note). Only a light theme exists; if Interface adds a dark theme, the custom properties on `.chart` must be overridden and the contrast test re-run against the new background.

## 5. Implementation recommendations

* Views call charts through `site/js/chartbridge.js`; pass `n`, `title` and a `caption` built from the fixed captions above (never typed numbers: take them from the JSON).
* Use the adapters where possible so the caption and flags come from the data files.
* Run `node tests/browser/test_charts.mjs` after any change to `charts.js` or `charts.css`. The same file re-computes the contrast table.

## 6. Limitations and uncertainties

* **Not run:** axe-core (not installed here) and a screen-reader pass (NVDA or VoiceOver). WCAG 2.2 AA is an intent, not a conformance claim. The harness checks structure (role, labelled title and description, table fallback, no inline style, contrast numbers), not how a screen reader announces it.
* Tested in Chromium only (Playwright 1.63.0), at 1000 px and 360 px viewport widths. Text-width estimates use an average character width; unusually long unbroken words can overflow their box.
* Fixtures in `tests/browser/fixtures/charts-fixtures.json` are invented layout data, labelled as such, and are never shipped in `site/`.
* The ring layout is intended for up to about 15 neighbours; more would need a larger radius.
* Flow arithmetic is re-checked in the browser (identified − removed = screened; screened − excluded = included; sources sum to identified). If it does not reconcile, the figure says so; the build's own checks remain the authority.

## 7. Sources

* `CLAUDE.md`; `docs/adr/0001`, `0005`, `0006`; `docs/architecture.md` §5; `docs/evidence-framework.md`; `docs/methodology.md` §4 (flow statement); `data/metadata/evidence_profile_spec.json` (captions, minimum N 5 and 20, direction rules); `data/metadata/gap_matrix_spec.json` (captions, flag rule, `hatch_low_conf_share` 0.5, visual rules); `data/metadata/flow_labels.json`.
* `knowledge/visualization-expert/` (verified 2026-12-03 per its README): `accessible-svg-charts.md`, `colour-and-colour-blind-safe-palettes.md`, `heatmaps-for-gap-matrices.md`, `prisma-2020-flow-diagram.md`, `misleading-chart-pitfalls.md`, `chart-choice-by-task.md`.
* W3C, WCAG 2.2: SC 1.1.1, 1.4.1, 1.4.3, 1.4.11. https://www.w3.org/TR/WCAG22/ (the knowledge note records these as verified 2026-12-03; not re-fetched in this task).

## 8. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| Palette contrast values in §4 | [MEASURED] by `tests/browser/test_charts.mjs`, WCAG relative-luminance formula, 2026-12-04 |
| Charts render without console errors, CSP violations or inline styles in Chromium at 1000 and 360 px | [MEASURED] same test (counts in the handoff report) |
| The chart forms and "must not be read as" rules | [RECOMMENDATION], derived from the project specs cited in §7 |
| WCAG conformance of the whole site | [UNVERIFIED]: needs axe-core and a manual screen-reader pass |
