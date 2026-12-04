---
name: displacy-visualization
description: Pre-render spaCy displaCy entity HTML and dependency SVG at build time for a small, curated sample of representative EDUINTEL sentences, with EDUINTEL label colours, deterministic element ids and size budgets, written into static JSON for the NLP Methodology page. Use when writing render_displacy_samples in nlp/spacy_layer.py, choosing which sentences to illustrate, embedding displaCy markup in the site, or when someone suggests displacy.serve or rendering every sentence.
---

# displaCy Visualization

## Purpose
Show readers what the spaCy layer actually does (entities, including the custom labels, and dependency arcs) on a handful of sentences, including failure cases, as static markup produced at build time. The browser never runs spaCy.

## When to use / when not to
- Use: `site/data/displacy_samples.json`, methodology and validation pages, error-analysis illustrations.
- Do not use: for every sentence of the corpus (about 25k sentences at 3-10 KB each would bloat the site), for user-pasted text (no spaCy in Pyodide), or `displacy.serve` (starts a web server; never in a build).

## Procedure
1. **Select samples** (about 20-30): deterministic choice (e.g. fixed ids) covering each custom label, a negated claim, a hedged claim, and at least two known errors (e.g. a sentence where `en_core_web_sm` alone would tag GPT-4 as PERSON). Prefer synthetic or short quoted sentences, with record attribution if quoted.
2. **Render entities** with `displacy.render(doc, style="ent", page=False, jupyter=False, options={"ents": [...], "colors": LABEL_COLORS})`. The function returns a string.
3. **Render dependencies** with `style="dep"`, `options={"compact": True, "distance": 110}`; replace displaCy's random uuid in element ids with a stable key (below) so rebuilds are byte-identical and ids are unique on the page.
4. **Bundle** into JSON with record id, sentence index, plain text, versions, and a caption; keep the total under the agreed budget (measure `len(json.dumps(...))`).
5. **Accessibility**: the frontend wraps each SVG with a text alternative (the sentence plus a list of arcs/entities). The colour palette must not be the only carrier of meaning: labels are printed in the markup.
6. **Insert safely**: the markup comes from our build, not from users; insert it only from `displacy_samples.json`, never by rendering user text.

## EDUINTEL conventions
- Function `render_displacy_samples(docs, n=30)` in `nlp/spacy_layer.py` -> `site/data/displacy_samples.json`.
- Item shape: `{"id": "W1", "sent": 0, "text": "...", "ent_html": "<div class=\"entities\" ...>", "dep_svg": "<svg ...>", "spacy": "3.8.18", "model": "en_core_web_sm-3.8.0", "synthetic": true, "caption": "..."}`.
- `LABEL_COLORS` is defined once and shared with `site/js/charts.js` legends (owned with Visual).

## Tested code (spaCy 3.8.18, en_core_web_sm 3.8.0)
```python
import json, re, spacy
from spacy import displacy

nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER"})
with nlp.select_pipes(enable="entity_ruler"):
    ruler.add_patterns([{"label": "AI_SYSTEM", "pattern": "chatgpt", "id": "chatgpt"},
                        {"label": "POPULATION", "pattern": "undergraduates", "id": "undergraduate_students"}])
LABEL_COLORS = {"AI_SYSTEM": "#fde68a", "EDU_TECH": "#bbf7d0", "RESEARCH_METHOD": "#bfdbfe",
                "LEARNING_OUTCOME": "#fbcfe8", "POPULATION": "#ddd6fe",
                "POLICY_FRAMEWORK": "#fecaca", "DATASET": "#e5e7eb"}

doc = nlp("Undergraduates who used ChatGPT did not improve their essay scores.")
ent_html = displacy.render(doc, style="ent", page=False, jupyter=False,
                           options={"ents": list(LABEL_COLORS), "colors": LABEL_COLORS})

UUID_RE = re.compile(r"[0-9a-f]{32}")
def stable_dep_svg(doc, key):
    """displaCy embeds a random uuid4 hex in each dep SVG's ids; swap in a stable key."""
    svg = displacy.render(doc, style="dep", page=False, jupyter=False,
                          options={"compact": True, "distance": 110})
    found = set(UUID_RE.findall(svg))
    assert len(found) == 1, found
    return svg.replace(found.pop(), key)

dep_svg = stable_dep_svg(doc, "W1-s0")
assert dep_svg == stable_dep_svg(doc, "W1-s0")          # deterministic across renders
sample = {"id": "W1", "sent": 0, "text": doc.text, "ent_html": ent_html, "dep_svg": dep_svg,
          "spacy": spacy.__version__, "model": "en_core_web_sm-" + nlp.meta["version"],
          "synthetic": True}
print(len(ent_html), len(dep_svg), len(json.dumps(sample)))   # 737 7683 9334 (bytes, this sentence)
print(displacy.render(nlp("Scores <b>rose</b> & ChatGPT helped."), style="ent",
                      page=False, jupyter=False)[:90])          # text is HTML-escaped (&lt;b&gt;)
```

## Quality checklist
- [ ] Only `displacy.render(..., page=False, jupyter=False)`; never `serve`.
- [ ] Sample list is fixed and versioned; includes failure cases, not only flattering examples.
- [ ] Dep SVG ids are stable and unique; two builds produce identical JSON.
- [ ] Each sample has a caption and a text alternative in the UI.
- [ ] Total size of `displacy_samples.json` measured and within budget.

## Common pitfalls
- **Non-deterministic output**: two renders of the same doc differed because of the random uuid in ids (measured); this breaks reproducible builds and caching.
- `displacy.serve` defaults to `page=True` and starts a server.
- A short 10-word sentence already gives a ~7.7 KB dependency SVG with these options; long abstract sentences are wider. Budget per sample.
- Without `options["ents"]`, every NER label (CARDINAL, DATE, ...) is drawn and custom labels get the default grey; pass the label list and colours.
- displaCy shows the model's output, errors included: label the panel "model output, may be wrong" and point to the evaluation page.
- Inline styles in the HTML may conflict with a strict Content-Security-Policy (`style-src`); check with the CSP the Netlify engineer sets [not tested here].

## Who holds this skill
- Expert: Syntax (`spacy-expert`).
- Working: Visual (`visualization-expert`).

## References
- `docs/spacy-research.md` §2.10, §4.4; `docs/technical-recommendations.md` §4.1 (displaCy in the build).
- `knowledge/spacy-expert/`, `knowledge/visualization-expert/` (when present).
- https://spacy.io/usage/visualizers · https://spacy.io/api/top-level#displacy (verified 2026-12-03 per `docs/spacy-research.md`).
