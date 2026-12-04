# Colour: colour-blind-safe palettes (Okabe–Ito), sequential maps and contrast

> **Superseded in part (Meta audit MA-010, 2026-12-04).** The implemented palette is not the raw Okabe–Ito set below. It lives in CSS custom properties in `site/css/charts.css` (there is no `site/js/palette.js`) and is documented in `docs/visualization-guide.md` §4: `--c0` #0072B2, `--c1` #D55E00, `--c2` #009E73, `--c3` #B6709F (darkened from #CC79A7), `--c4` #B07A00 (darkened from #E69F00), `--c5` #4890C8 (darkened from sky blue #56B4E9), `--c6` #767676 (darkened from #999999); yellow #F0E442 is dropped. Sequential ramp: #FFFFFF #E3EDF7 #B7D0E8 #86AED6 #4F86BE #1F5F9E. Contrast against #FFFFFF, recomputed with the WCAG relative-luminance formula on 2026-12-04: 5.19, 3.87, 3.42, 3.62, 3.73, 3.44, 4.54 (ramp step 5: 6.59), so every series colour passes 3:1. The entity-label colour table and the `palette.js` design note below are not what was built.

**Owner:** Visual (`visualization-expert`) · **Verified:** 2026-12-03

## Why colour needs rules

* Okabe & Ito's *Color Universal Design* page (2002, modified 2008) puts the frequency of "red-green" colour blindness at about "One in twelve Caucasian (8%), one in 20 Asian (5%), and one in 25 African (4%) males". Both authors note that they are themselves "strong protanopes".
* Crameri, Shephard & Heron (2020) report that colour maps which "visually distort data through uneven colour gradients or are unreadable to those with colour-vision deficiency remain prevalent in science", and name "rainbow-like and red–green colour maps" as examples. Borland & Taylor (2007), "Rainbow Color Map (Still) Considered Harmful", make the same case (bibliographic record verified only).
* WCAG 1.4.1 forbids colour as the *only* means of conveying information. WCAG 1.4.11 requires 3:1 contrast for graphical objects (see `accessible-svg-charts.md`).

## Categorical palette: Okabe–Ito

Okabe & Ito publish their palette as an image ("Fig. 16 Colorblind barrier-free color pallet"), with design notes:

* vermilion is used for red because it "is recognizable also to protanopes";
* "Colors between yellow and green are all avoided";
* bluish green is used for green "so that it won't be confused with red or brown";
* reddish purple is used instead of violet;
* for thin lines and small objects, darker blue and orange are preferable to sky blue and yellow.

Their advice for combining colours: alternate "warm" and "cool" colours, and when two warm or two cool colours are used together, make them differ clearly in brightness or saturation.

Hex values: the page gives no hex codes in text. The values below are R's built-in `palette.colors(palette = "Okabe-Ito")` definition in the R sources (`grDevices/R/colorstuff.R`), which credits Okabe & Ito:

```js
// site/js/palette.js  (values from R grDevices "Okabe-Ito")
export const OKABE_ITO = {
  black: "#000000", orange: "#E69F00", skyblue: "#56B4E9", bluishgreen: "#009E73",
  yellow: "#F0E442", blue: "#0072B2", vermillion: "#D55E00", reddishpurple: "#CC79A7",
  gray: "#999999",
};
```

Contrast on white, computed with the WCAG relative-luminance formula: blue 5.19, vermillion 3.87, bluish green 3.42, reddish purple 3.06 (these **pass** 3:1). Gray 2.85, sky blue 2.31, orange 2.25 and yellow 1.32 **fail** 3:1. On a #1A1A1A dark background every colour except black and blue (3.36) is above 4.5.

### Proposed EDUINTEL entity-label mapping (light theme)

| Label | Colour | Note |
|---|---|---|
| AI_SYSTEM | blue #0072B2 | 5.19:1 |
| EDU_TECH | bluish green #009E73 | 3.42:1 |
| RESEARCH_METHOD | vermillion #D55E00 | 3.87:1 |
| LEARNING_OUTCOME | reddish purple #CC79A7 | 3.06:1 (borderline; add outline) |
| POPULATION | orange #E69F00 | 2.25:1, so use as a fill behind dark text only, with a #333 outline |
| POLICY_FRAMEWORK | sky blue #56B4E9 | 2.31:1, same treatment as orange |
| DATASET | black outline + white fill + pattern | the eighth colour (yellow) is unusable on white |

Seven categories is at the limit of what colour alone can carry. Always pair colour with a **text label** (displaCy entity marks already print the label; chart legends should label directly).

## Sequential and diverging maps

* **Counts (gap matrix, frequencies):** use a **single-hue sequential** ramp, light → dark, with monotonic lightness. Lighter = fewer. Do not use rainbow or red–green maps (Crameri et al.).
* **Diverging maps** only for data with a meaningful midpoint (e.g. a share above or below the corpus average). Counts have no midpoint, so do not use diverging maps for them.
* Represent zero distinctly (white or hatched, with "0" printed), because "no records" is the cell users care most about in a gap matrix.
* For a dependency-free build, define 5–7 discrete steps by hand and check that each adjacent pair differs in lightness, rather than interpolating in RGB.

```js
// 6-step single-hue blue ramp (light→dark). Check text contrast per cell and switch label colour.
export const SEQ_BLUE = ["#f7fbff", "#d6e6f4", "#a6cbe3", "#6aaed6", "#3182bd", "#08519c"];
export const labelColour = (bgHex) => (contrast(bgHex, "#000000") >= 4.5 ? "#000000" : "#FFFFFF");
```

(The ramp values are a design choice for EDUINTEL, not copied from a published palette; validate them with the contrast function in `vanilla-js-svg-charts.md`.)

## How this applies to EDUINTEL

* `site/js/palette.js` is the single source of colour for charts **and** for the displaCy `colors` option exported at build time (`knowledge/spacy-expert/displacy.md`), so entity colours match across pages.
* A unit test (Node or Python) recomputes contrast for every palette entry against both theme backgrounds and fails if a colour used for lines or marks drops below 3:1 without an outline flag.
* Colour never encodes "positive/negative evidence". EDUINTEL has no single evidence score, so it has no good/bad colours.

## Sources

* Okabe, M. & Ito, K. *Color Universal Design (CUD): How to make figures and presentations that are friendly to Colorblind people* (2002; modified 2008). https://jfly.uni-koeln.de/color/ (Verified: 2026-12-03)
* R source, `grDevices/R/colorstuff.R`, "Okabe-Ito" palette hex values: https://github.com/wch/r-source/blob/trunk/src/library/grDevices/R/colorstuff.R (Verified: 2026-12-03, raw file fetched)
* Crameri, F., Shephard, G. E. & Heron, P. J. (2020). The misuse of colour in science communication. *Nature Communications* 11:5444. https://doi.org/10.1038/s41467-020-19160-7 (Verified: 2026-12-03; abstract read)
* Borland, D. & Taylor, R. M. (2007). Rainbow Color Map (Still) Considered Harmful. *IEEE CG&A* 27(2):14–17. https://doi.org/10.1109/MCG.2007.323435 (Verified: 2026-12-03 via Crossref; full text not read)
* W3C, Understanding SC 1.4.11 (relative luminance and contrast definitions): https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (Verified: 2026-12-03)
* Contrast values computed with Node 22 (Verified: 2026-12-03)
