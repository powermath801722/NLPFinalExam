# EDUINTEL presentation

`EDUINTEL.pptx` is a 25-slide deck by Jacob Ignatius Lain (December 11, 2026). Its speaker notes are the presenter transcript, which is also in `TRANSCRIPT.md` and `TRANSCRIPT.docx`, with timings and an appendix of anticipated reviewer questions. It opens in Microsoft PowerPoint (16:9; fonts Bookman Old Style and Calibri). Its charts are native PowerPoint charts, so you can edit them.

| Section | Slides |
|---|---|
| Opening | Title (author, date, live URL); executive summary; a research map, not a verdict |
| Data | The corpus in five numbers; record flow from 4,000 records to 3,555 |
| How it works | Where Python runs; NLTK; spaCy |
| What the corpus says | Research categories; who is studied; study designs; years; topics and entity graph; findings, conflicts and gaps; in-browser analysis |
| How well it works | How accuracy was measured; measured accuracy; team and tests; the live deployment |
| Limits and close | Ethics by design; what EDUINTEL cannot establish; next steps; conclusion; sources; questions |

`build_deck.js` generates the deck from the project's built data (`site/data/*.json` and `data/annotations/benchmark/*.json`). The few figures that are not in `site/data` are quoted from the report named on the slide or in its notes. To regenerate it after a rebuild:

```bash
NODE_PATH=<directory containing node_modules/pptxgenjs> node presentation/build_deck.js
```

```bash
python3 presentation/transcript_to_docx.py
```

Design motif: every slide carries the same method tags that the app puts on its panels: **[NLTK]**, **[spaCy]**, **[rule-based]**, **[measured]** and **[caution]**. The sources are on the last slide; their DOIs were verified against the OpenAlex API on 2026-12-04.
