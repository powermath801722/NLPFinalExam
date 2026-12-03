# displaCy: rendering dependency and entity visualizations at build time

**Owner:** Syntax (`spacy-expert`) · **Skill:** `displacy-visualization` · **Verified:** 2026-12-03 (spacy.io/api/top-level, /usage/visualizers + runs in `.venv`)

## The API

Signature in spaCy 3.8.18 (verified with `inspect.signature`):

```python
displacy.render(docs, style="dep", page=False, minify=False, jupyter=None,
                options={}, manual=False) -> str
```

* `style`: `"dep"`, `"ent"` or `"span"` (span since v3.3). The default is `"dep"`.
* `page`: "Render markup as full HTML page. Defaults to False". With `page=True` the output starts with `<!DOCTYPE html>` (verified).
* `jupyter`: `None` auto-detects a notebook. The visualizers guide says the keyword can explicitly enable or disable "Jupyter mode". **Always pass `jupyter=False` in build scripts** so you get a string back.
* `manual=True` renders dicts in the documented `{"words": [...], "arcs": [...]}` or entity formats instead of Docs. `displacy.parse_deps` and `displacy.parse_ents` produce those dicts.
* `displacy.serve(...)` starts a web server. Never use it in a build.

## Options

Dependency visualizer (from the API table): `compact`, `color`, `bg`, `font`, `offset_x`, `arrow_stroke`, `arrow_width`, `arrow_spacing`, `word_spacing` ("Defaults to 45"), `distance` ("Defaults to 175 in regular mode and 150 in compact mode"), `collapse_punct`, `collapse_phrases`, `fine_grained`, `add_lemma`.

Entity visualizer: `ents` (labels to show, `None` = all), `colors` (label → CSS colour), `template` (format string for spans), `kb_url_template`.

```python
from spacy import displacy
svg  = displacy.render(doc, style="dep", jupyter=False,
                       options={"compact": True, "distance": 100, "bg": "transparent"})
html = displacy.render(doc, style="ent", jupyter=False,
                       options={"ents": ["AI_SYSTEM", "ORG"], "colors": {"AI_SYSTEM": "#f9c"}})
```

## What the output looks like (measured)

* **dep** returns one `<svg xmlns=... class="displacy" width="750" height="224.5" style="... background: #ffffff; font-family: Arial ...">`. Elements used: `svg, text, tspan, g, path, textPath`. Words are `<tspan class="displacy-word">`, tags `<tspan class="displacy-tag">`, arcs `<path class="displacy-arc">` with `<textPath>` labels.
  * It has **fixed `width`/`height` attributes and no `viewBox`**, so it does not scale to its container on its own.
  * It has **no `<title>`, `<desc>` or `role`**, so it is inaccessible as emitted.
  * The `id` is built from `uuid.uuid4().hex` (in `spacy/displacy/render.py`), so **two renders of the same Doc produce different strings** (verified: `a == b` is `False`). The arc labels reference these ids through `textPath`, so they must stay unique within a page.
* **ent** returns `<div class="entities" style="line-height: 2.5; direction: ltr">` with `<mark class="entity" style="background: ...">` spans and inline styles. A short sentence produced about 1 KB.
* Sizes (measured): about 3.0 KB for a compact dep SVG of a 5-token sentence, and about 7.2 KB for a 10-token sentence in both compact and regular mode. Size grows with the number of tokens and arcs.

## Build-time recipe

```python
import hashlib, re
from spacy import displacy

def deterministic_dep_svg(span_or_doc, key):
    svg = displacy.render(span_or_doc, style="dep", jupyter=False,
                          options={"compact": True, "bg": "transparent", "color": "currentColor"})
    m = re.search(r'id="([0-9a-f]{32})-', svg)
    if m:                                   # replace random uuid with a stable per-sentence id
        svg = svg.replace(m.group(1), "dp" + hashlib.sha1(key.encode()).hexdigest()[:12])
    return svg
```

* Render only **representative sample sentences** (for example 20–30), not the whole corpus. 25k sentences × 3–10 KB would bloat `site/data/`.
* Add accessibility wrappers before shipping (see `knowledge/visualization-expert/displacy-svg-embedding.md`).
* Render a `Span` (one sentence), not a whole abstract. Long docs give extremely wide SVGs.

## Pitfalls

* `options={"color": ...}` with a fixed colour ignores dark mode. Use `currentColor` plus CSS.
* Rendering an EntityRuler span with no entry in `colors` falls back to a default colour. Give every custom label an explicit colour that meets the visualization contrast rules.
* The default `font-family: Arial` is inline. Override it with CSS on `.displacy` if the site uses another font.

## How this applies to EDUINTEL

* `render_displacy_samples(docs, n=30)` in `nlp/spacy_layer.py` writes `site/data/displacy_samples.json` as `{id, record_id, sent_index, style, markup}`. Ids are hash-based, so builds stay byte-reproducible.
* Colours for AI_SYSTEM … DATASET come from the visualization agent's palette (Okabe–Ito based), not ad-hoc pinks.
* These samples are pre-rendered at build time. Nothing renders spaCy in the browser. Pasted user text gets only the JS pattern matcher, which is labelled as such.

## Sources

* spaCy API: top-level `displacy.render`, options tables: https://spacy.io/api/top-level (Verified: 2026-12-03)
* spaCy usage: Visualizers (Jupyter mode, serve vs render): https://spacy.io/usage/visualizers (Verified: 2026-12-03)
* spaCy source: `spacy/displacy/render.py` (uuid4 id prefix), installed copy in `.venv` (Verified: 2026-12-03)
* Rendering measurements and the `deterministic_dep_svg` helper were run in `/home/user/NLPFinalExam/.venv`. Two calls with the same key gave identical output (Verified: 2026-12-03).
