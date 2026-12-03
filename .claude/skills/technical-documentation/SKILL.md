---
name: technical-documentation
description: Write clear EDUINTEL Markdown documentation in the project's research-doc structure (research question, findings, technical implications, recommendations, limitations, sources with verification dates, verified facts vs. recommendations). Use when creating or updating anything in docs/, reports/, knowledge/ notes, module READMEs or the site's methodology and limitations text.
when_to_use: Writing a research doc, design note, report, knowledge note, README, test or evaluation report, or user-facing methodology/limitations copy; restructuring a doc that mixes facts and recommendations.
---

# Technical Documentation

## Purpose

EDUINTEL's docs are the foundation every agent reads before acting, and part of what the project is graded on. They must be easy to scan, consistent in structure, honest about uncertainty and traceable to sources. This skill fixes one structure and one style so any agent can write a doc that any other agent can trust and reuse.

## When to use / when not to

Use it for:
- Research and design docs in `docs/` (the ten research documents use this structure).
- Reports in `reports/` (`test-report.md`, `nlp-evaluation.md`, `meta-audit.md`, `ethics-review.md`).
- Knowledge notes in `knowledge/<agent-id>/`.
- READMEs for `nlp/`, `pipeline/`, `site/`, `data/annotations/GUIDELINES.md`.
- User-facing methodology, limitations and licensing text on the site.

Do not use it for code docstrings (follow `python-engineering`) or for handoff messages (follow `structured-handoff`). Do not create a new doc when an existing one covers the topic: update it.

## Procedure

1. **Check for an existing doc.** Read `docs/README.md` (the index) and grep `docs/` and `knowledge/`. Prefer updating over adding.
2. **Write the question first.** One or two sentences: what decision or question does this doc answer?
3. **Draft with the standard sections** (see [doc-template.md](doc-template.md)):
   1. Research question
   2. Detailed findings (tables welcome; each fact sourced and tagged)
   3. Technical implications (what this means for our system)
   4. Implementation recommendations (concrete: paths, commands, pins)
   5. Limitations and uncertainties
   6. Sources (links with `Verified: YYYY-MM-DD`)
   7. Verified facts vs. recommendations (table)
   For knowledge notes, end with "How this applies to EDUINTEL" instead of section 4.
4. **Separate fact from recommendation.** Tag `[VERIFIED]`, `[MEASURED]`, `[RECOMMENDATION]`, `[UNVERIFIED]`. Never phrase a recommendation as an established fact.
5. **Be concrete.** Use exact paths (`site/data/entity_patterns.json`), commands (`python -m pipeline.build`), versions (`nltk==3.9.4`) and numbers with n.
6. **Keep EDUINTEL's methodological wording.** "Research map", not "systematic review"; "potential gaps requiring human verification"; "co-occurrence is not causation"; VADER as "exploratory evaluative tone"; "AI-assisted reference labels, not human gold" where applicable.
7. **Edit for plain English.** Short sentences, active voice, defined acronyms, no marketing language, no emojis.
8. **Link it.** Add new docs to `docs/README.md`; cross-link related docs with relative links.
9. **Generated docs.** `docs/expert-roster.md` and `docs/skill-matrix.md` are generated from `scripts/team/team_data.py`: edit the data file and run `python scripts/team/generate_docs.py`, never the Markdown by hand.

## EDUINTEL conventions

- File names: lowercase kebab-case, `.md` (`netlify-architecture.md`).
- One H1 per file; numbered H2 sections for research docs (`## 1. Research question`).
- GitHub Flavored Markdown: pipe tables, fenced code blocks with a language (`toml`, `python`, `json`, `bash`).
- Dates in ISO format (`2026-12-03`).
- Status tags in square brackets, upper case.
- Quotations under about 25 words, in quotation marks, with a link.

## Quality checklist

- [ ] The doc states its question at the top.
- [ ] All seven standard sections are present (or the knowledge-note variant).
- [ ] Every factual claim has a source or a measurement; every source has a verification date.
- [ ] A "Verified facts vs. recommendations" table closes the doc.
- [ ] No contradiction with `docs/technical-recommendations.md` (or the conflict is raised).
- [ ] Paths, commands and versions are exact and current.
- [ ] Limitations are specific, not boilerplate.
- [ ] Linked from `docs/README.md` (for new docs).
- [ ] Renders correctly as GFM (tables, code fences).

## Common pitfalls

- Long narrative with the recommendation buried at the end; lead with findings and implications.
- Mixing "we will" and "it is" in one sentence so readers cannot tell plan from fact.
- Copying large passages from sources (licensing and honesty issue); paraphrase.
- Overclaiming: "proves", "shows that AI improves learning". EDUINTEL describes what the literature reports.
- Hand-editing generated files, which then drift from `team_data.py`.
- Stale numbers copied between docs; link to the source doc instead of duplicating.

## Who holds this skill

- **Expert ★:** Architect (`software-architect`), Method (`methodology-expert`).
- **Working:** all other agents (foundational skill for the whole team of 18).

## References

- Template: [doc-template.md](doc-template.md)
- Project: [docs/README.md](../../../docs/README.md) (structure and index), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) (model document), [docs/research-methodology.md](../../../docs/research-methodology.md), [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md)
- Knowledge: `knowledge/software-architect/`, `knowledge/methodology-expert/`
- Related skills: `evidence-based-citation`, `knowledge-base-consultation`
- Official: [GitHub Flavored Markdown Spec](https://github.github.com/gfm/) (Verified: 2026-12-03)
