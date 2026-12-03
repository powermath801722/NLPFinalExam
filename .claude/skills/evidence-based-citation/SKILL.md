---
name: evidence-based-citation
description: Ground every factual or technical claim in a named, linkable source (official documentation, peer-reviewed paper, live API response or local measurement) with "Verified - date" and mark anything unverified. Use whenever an EDUINTEL agent states a version, limit, API behaviour, statistic, study finding or quotation in a doc, report, note, code comment, handoff or UI text.
when_to_use: Writing or reviewing docs/, knowledge/, reports/ or site text; quoting library, Netlify, Pyodide, OpenAlex or ERIC behaviour; citing a study or a measured number; a reviewer asks "how do we know?".
---

# Evidence-Based Citation

## Purpose

EDUINTEL is a research map about AI-in-education evidence. If the platform itself states unsourced or invented facts, it undermines its whole purpose. This skill makes every claim traceable: a reader can open the link, see the date it was checked, and tell what was verified from what is only recommended.

## When to use / when not to

Use it for:
- Versions and pins (`nltk==3.9.4`, Pyodide 314.0.8, spaCy 3.8.x, `en_core_web_sm` 3.8.0), limits (Netlify Functions languages, Edge CPU limits, OpenAlex rate limits) and API behaviour.
- Statistics and measurements (record counts, VADER saturation, build time, Pyodide cold-load size).
- Claims about studies, methods (PRISMA 2020, GRADE, Cohen's kappa) or licences (OpenAlex CC0, ERIC terms).
- Any sentence a reviewer could reasonably ask "how do we know?" about.

You do not need it for project decisions that are clearly labelled as recommendations, or for plain descriptions of code in the same commit (the code is the evidence). Still say "Recommendation" so readers do not take it for a verified fact.

## Procedure

1. **Identify each claim.** Before writing, list the factual statements in your text. Split compound sentences so each claim can carry its own source.
2. **Find the authoritative source.** Prefer, in order: official documentation (nltk.org, spacy.io, pyodide.org, docs.netlify.com, docs.openalex.org, eric.ed.gov, code.claude.com); the primary paper (DOI); a live API response or a local experiment you ran; and only then secondary sources. Use the existing `docs/*.md` research files first, because they already hold verified sources.
3. **Actually open it.** Fetch the page (curl for the allowed hosts, Firecrawl for others) and confirm it says what you claim. Note the exact URL, including any anchor.
4. **Quote sparingly.** Quote short phrases only (under about 25 words) in quotation marks; otherwise paraphrase. Never change a quote's meaning by cutting it.
5. **Stamp the date.** Write `Verified: YYYY-MM-DD` (the date you checked it) next to the source or once for the source list.
6. **Classify the status.** Tag each claim as `[VERIFIED]` (source checked), `[MEASURED]` (our own run: give the command, the environment and n), `[RECOMMENDATION]` (our decision) or `[UNVERIFIED]` (could not reach or confirm: say what you tried).
7. **Record measurements reproducibly.** For local numbers, give the script path, the input (snapshot date or sample), library versions and n, for example "VADER median compound 0.95 on 300 abstracts (`docs/nltk-research.md`)".
8. **Write the sources section.** End every note or doc with a `Sources` list using the format in [citation-format.md](citation-format.md).

## EDUINTEL conventions

- Source line format: `- [Title of page](https://url) — what it supports. Verified: 2026-12-03`
- Papers: author(s), year, title, venue, DOI link, for example Cohen (1960), *Educational and Psychological Measurement* 20(1), https://doi.org/10.1177/001316446002000104.
- Every research doc ends with a "Verified facts vs. recommendations" table (see `docs/technical-recommendations.md` §7).
- Every knowledge note ends with "How this applies to EDUINTEL".
- Numbers in the app come from generated JSON (`site/data/evaluation.json`, `site/data/build_info.json`), never typed in by hand.
- Known open items must stay marked `[UNVERIFIED]` until rechecked, for example the Netlify default build timeout (15 min, from a staff forum post only) in `docs/netlify-architecture.md`.

## Quality checklist

- [ ] Every version, limit, number and quotation has a link or a reproducible measurement.
- [ ] Every source has `Verified: YYYY-MM-DD`.
- [ ] Quotes are short, exact and in quotation marks; everything else is paraphrased.
- [ ] Unreachable or unconfirmed sources are labelled `[UNVERIFIED]`, with the reason.
- [ ] Recommendations are labelled as recommendations, not facts.
- [ ] No source is cited that you did not open in this task or that is not already verified in `docs/`.
- [ ] Measured numbers state n, the metric definition and the environment.

## Common pitfalls

- **Fabrication (forbidden).** Never invent a citation, DOI, URL, quote, version number, statistic, benchmark result or study finding. A plausible-looking reference that does not exist is worse than "source not found". If you cannot find a source, say so.
- Citing from memory: library behaviour changes (for example Pyodide 314 dropped classic workers). Recheck against the live docs.
- Citing a secondary blog for something the official docs state.
- Using a vendor's benchmark (spaCy's OntoNotes F1 of 0.8433 for `en_core_web_sm`) as if it held for academic abstracts. Only our own benchmark counts for our data.
- Dropping the date, which makes it impossible to tell whether a fact is stale.
- Calling AI-assisted labels "human gold" (see `docs/evaluation-and-benchmarks.md` §2.2).

## Who holds this skill

- **Expert ★:** Scholar (`academic-research`), Ethics (`research-ethics`), Meta (`meta-agent`). They set the standard and review others' citations.
- **Working:** all other agents (foundational skill for the whole team of 18).

## References

- Project: [docs/README.md](../../../docs/README.md) (research-doc structure), [docs/technical-recommendations.md](../../../docs/technical-recommendations.md) §6–7, [docs/evaluation-and-benchmarks.md](../../../docs/evaluation-and-benchmarks.md), [docs/ethics-and-responsible-research.md](../../../docs/ethics-and-responsible-research.md)
- Knowledge: `knowledge/academic-research/`, `knowledge/research-ethics/`, `knowledge/meta-agent/`, plus your own `knowledge/<your-agent-id>/README.md`
- Template: [citation-format.md](citation-format.md)
- Official: [Claude Code skills docs](https://code.claude.com/docs/en/skills.md) (Verified: 2026-12-03); [Crossref REST API](https://api.crossref.org/) for checking that a DOI exists (Verified: 2026-12-03)
