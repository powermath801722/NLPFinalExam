# PRISMA 2020 flow diagram conventions, and EDUINTEL's PRISMA-style flow

**Owner:** Visual (`visualization-expert`) draws it; Method (`methodology-expert`) owns the counts and wording · **Skill:** `prisma-flow-reporting` (working) · **Verified:** 2026-12-03

## What PRISMA says the diagram is

prisma-statement.org: the flow diagram "depicts the flow of information through the different phases of a systematic review. It maps out the number of records identified, included and excluded, and the reasons for exclusions." There are four official templates: new or updated reviews, each in a version for "databases and registers only" and a version that also covers "other sources". The site also links a Shiny app for generating diagrams (https://eshackathon.org/projects/prisma2020/). The templates are licensed **CC BY 4.0**, with attribution to Page et al., BMJ 2021;372:n71.

## Template structure (new review, databases and registers only)

Box text, read from the official Word template:

**Identification** (side label)
* *Records identified from\**: Databases (n = ), Registers (n = )
* → *Records removed before screening*: Duplicate records removed (n = ); Records marked as ineligible by automation tools (n = ); Records removed for other reasons (n = )

**Screening**
* *Records screened* (n = ) → *Records excluded\*\** (n = )
* *Reports sought for retrieval* (n = ) → *Reports not retrieved* (n = )
* *Reports assessed for eligibility* (n = ) → *Reports excluded*: Reason 1 (n = ), Reason 2 (n = ), Reason 3 (n = ), etc.

**Included**
* *Studies included in review* (n = ); *Reports of included studies* (n = )

Template footnotes:
* \* "Consider, if feasible to do so, reporting the number of records identified from each database or register searched (rather than the total number across all databases/registers)."
* \*\* "If automation tools were used, indicate how many records were excluded by a human and how many were excluded by automation tools."

### Visual conventions

* Main flow runs **top → bottom**. Exclusion boxes sit to the **right**, joined by horizontal arrows.
* Phase labels (Identification / Screening / Included) run down the **left** side.
* Every box has an **"(n = )"** count. Excluded-report boxes list **reasons with counts**.
* Arithmetic must reconcile: identified − removed = screened; screened − excluded = sought; and so on.

## EDUINTEL mapping (PRISMA-*style*, not PRISMA-compliant)

| Template box | EDUINTEL meaning |
|---|---|
| Records identified: Databases | OpenAlex (per query id) and ERIC, **listed separately** (footnote *) |
| Registers | none: show "n = 0" or omit with a note |
| Duplicate records removed | DOI, then title+year, then logged fuzzy matches (`dedup_log.json`) |
| Marked ineligible by automation tools | rule-based filters: language ≠ English, no abstract, out of 2015–2026, non-article type |
| Removed for other reasons | **retracted works** (excluded and counted, per project rules) |
| Records screened / excluded | relevance screening by **rule-based classifier**. All exclusions are automated, so say so (footnote **) |
| Reports sought / not retrieved / assessed | **Not applicable**: EDUINTEL works on abstracts and metadata only, with no full-text retrieval. Show these boxes as "not performed (abstract-level map)" rather than inventing numbers |
| Studies included | "Records included in the research map (n = …)" |

**Mandatory statement** on the diagram and the methodology page: "EDUINTEL is a descriptive research map built from abstracts and metadata. This PRISMA 2020-style flow reports how records moved through automated acquisition and screening; it is **not** a PRISMA-compliant systematic review." (`docs/research-methodology.md` §2.2; CLAUDE.md §10.)

## Drawing it in dependency-free SVG

```js
// flow = JSON from site/data/flow.json; boxes laid out on a fixed grid, viewBox for scaling
const box = (x, y, w, h, lines, id) =>
  `<g id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="#fff" stroke="#333"/>` +
  lines.map((t, i) => `<text x="${x + 10}" y="${y + 22 + i * 18}">${esc(t)}</text>`).join("") + `</g>`;
const arrow = (x1, y1, x2, y2) =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#333" marker-end="url(#arrowhead)"/>`;
// <defs><marker id="arrowhead" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z"/></marker></defs>
```

(Design sketch, not run.)

* Text in boxes uses black on white (21:1), and arrows and borders are #333 (well above 3:1).
* Provide the same counts as an ordered list or table under the SVG (WCAG 1.1.1 long description). `role="img"` plus `<title>` "PRISMA 2020-style flow of records (not a systematic review)".
* At 360 px, scale the SVG with `viewBox` and/or switch to a vertical list layout. Never shrink text below legibility.

## Checks before publishing

- [ ] All numbers come from `flow.json`, which the build derives from the manifest and dedup and screening logs. None are typed by hand
- [ ] Each box reconciles arithmetically (a unit test asserts it)
- [ ] Per-source identification counts shown
- [ ] Automation stated for exclusions; full-text boxes marked "not performed"
- [ ] The not-a-systematic-review statement is present
- [ ] CC BY 4.0 attribution to Page et al. 2021 for the template design

## How this applies to EDUINTEL

* The Curator and Method agents produce `site/data/flow.json`. Visual renders it with `site/js/charts.js` `flowDiagram()`. QA asserts the reconciliation and the statement.
* This chart is where "research map, not systematic review" is most visible, so the wording is fixed and reviewed by Method and Ethics.

## Sources

* PRISMA statement, "PRISMA 2020 flow diagram" page: https://www.prisma-statement.org/prisma-2020-flow-diagram (Verified: 2026-12-03, page text fetched)
* Official template "PRISMA 2020 flow diagram for new systematic reviews which included searches of databases and registers only" (Word): https://www.prisma-statement.org/s/PRISMA_2020_flow_diagram_new_SRs_v1-lml8.docx (Verified: 2026-12-03, box text read via Firecrawl)
* Page, M. J., McKenzie, J. E., Bossuyt, P. M. et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ* 372:n71. https://doi.org/10.1136/bmj.n71 (Verified: 2026-12-03 via Crossref)
* MDN, `<marker>`: https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/marker (not fetched; standard SVG element, used in the sketch)
* Project docs: `docs/research-methodology.md` §2.2; `knowledge/methodology-expert/prisma-2020-reporting.md`
