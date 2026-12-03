---
name: research-ethics-licensing
description: Assess and enforce EDUINTEL's licensing, attribution and research-ethics rules - CC0 metadata vs copyrighted abstracts, attribution and link-back, no bulk abstract export, takedown handling, misrepresentation risks, bias disclosure and explainability. Use when deciding whether a field, page, export or quote may be published, adding a data source, writing attribution or copy for the site, reviewing a feature for misleading claims (counts as evidence, tone as effect, gaps as proof), or answering a takedown or licence question. Not legal advice.
---

# Research Ethics and Licensing

## Purpose

A polished dashboard lends unearned authority. EDUINTEL republishes other people's words (abstracts) and draws public-looking conclusions about their work. This skill keeps the platform legally cautious about third-party text and epistemically honest about what abstract-level NLP can show. It is a design stance, not legal advice.

## When to use / when not to

Use it when:
- adding a source, field, export or page that shows abstract text or quotes;
- writing attribution, notices, the privacy page, the methodology page or UI copy;
- reviewing a feature for misrepresentation (see the risk table below);
- handling a takedown or correction request;
- documenting language, coverage, publication and lexicon bias.

Do not use it for:
- the mechanics of keeping user text in the browser and CSP (see `privacy-by-design`);
- the per-query provenance manifest (see `dataset-acquisition-provenance`).

## Procedure

1. **Classify every field by rights tier**: `metadata` (CC0/public), `abstract_text` (third-party), `derived` (EDUINTEL's own). Apply [abstract-display-policy.md](abstract-display-policy.md).
2. **Check the source terms** before using a new source, and record them in the manifest `licences` block with a verification date. Summary (from `academic-datasets.md` §2.3): OpenAlex metadata CC0, abstracts served only as an inverted index "for legal reasons"; ERIC authors/publishers keep copyright, no explicit metadata licence found; Crossref metadata usable "for any purpose" except some abstracts; Semantic Scholar needs attribution and has mixed licences; arXiv metadata including abstracts is CC0.
3. **Attribute everything.** Every displayed sentence, claim or statistic from a paper links to that paper. Authors' words appear in quotation styling; EDUINTEL's labels appear as badges ("tagged as: interpretation · hedged · causal wording"). Cite the infrastructure (OpenAlex, ERIC, NLTK, spaCy, VADER, scikit-learn) with versions.
4. **Run the misrepresentation review** on any new view:

   | Risk | Required mitigation |
   |---|---|
   | Counting as evidence | "N records mention X", never "research shows" or "N studies show X works" |
   | Tone as effect | "evaluative tone (exploratory)"; no good/bad colour for tone |
   | Attention as validity | citation count "as of snapshot"; retraction flag |
   | False consensus | side-by-side conflict view, no netting or vote counting |
   | Gap as proof of absence | "potential gap in this corpus, requires human verification" |
   | Co-occurrence as causation | caption "mentioned together, not that one affects the other" |
   | Pseudo-rigour | PRISMA-style flow with the "not a PRISMA-compliant systematic review" statement |
   | Cherry-picked quote | show rhetorical role, hedges and design next to the sentence |

5. **Explainability:** every automated label shows its cue spans, rule id, confidence, and a "Report a misclassification" link (mailto or issue tracker, so the site collects no text). Publish per-label accuracy or "not yet evaluated".
6. **Bias disclosure** on the methodology page and in "About this data": English-only inclusion, OpenAlex/ERIC coverage skew, abstract availability by publisher, publication bias, lexicons built on Anglophone academic writing, VADER built for social media. Differences in tone or hedging between regions are never read as differences in rigour.
7. **People:** author names appear only inside citations. No author profiles, rankings, "most prolific" leaderboards or affiliation scoring of individuals. No searchable index of NER-extracted person names. No attempt to re-identify participants or institutions described in abstracts.
8. **Takedown:** footer contact; remove abstract text on request in the next build; log it.

## EDUINTEL conventions

- No `quality_score`, `certainty`, `effect_size` or per-author aggregate fields anywhere in `site/data/`.
- Global banner (R1): "EDUINTEL describes what published abstracts say. It does not test whether AI interventions work. Counts, tone and topics are exploratory and are not evidence of effectiveness."
- Record-card provenance panel (R4): source database(s) and ids, DOI link, retrieval date, inclusion reason, merged duplicates, retraction status, citation count as of snapshot, pipeline and lexicon versions.
- Retracted works are excluded from analysis and listed in a Retracted records panel. Cautionary example: Wang & Fan (2025), doi:10.1057/s41599-025-04787-y, retracted yet 806 OpenAlex citations on 2026-12-03.
- No API keys or secrets in the repository, ever.

## Quality checklist

- [ ] Every page passes the misrepresentation table.
- [ ] No export or download contains `abstract_text` (unit test in `tests/unit/`).
- [ ] Attribution strings present in the footer, README and manifest.
- [ ] Takedown contact and privacy notice pages exist.
- [ ] Bias and coverage notice present; per-dimension retrieval counts reported.
- [ ] Flags are phrased about text features ("causal verb detected; design cues suggest non-experimental"), never about authors' conduct.

## Common pitfalls

- Reading CC0 metadata as permission to republish abstracts.
- A "download dataset" button that silently includes abstracts.
- Paraphrasing a finding without a citation, or quoting an interpretation as "the finding".
- Ranking papers or authors with automated labels.
- Treating disclaimers as sufficient; structural safeguards (wording rules, evidence profiles, click-through) are required too.

## Who holds this skill

- ★ Expert: **Ethics** (`research-ethics`).
- ○ Working: **Curator** (`dataset-expert`), **Scholar** (`academic-research`).

## Additional resources

- [abstract-display-policy.md](abstract-display-policy.md): rights tiers, display rules, attribution strings and sources.

## References

- `docs/ethics-and-responsible-research.md` (all sections; requirements R1–R15)
- `docs/academic-datasets.md` §2.3 (licence table), §4.6 (abstract policy options)
- `docs/research-methodology.md` §2.4 (retraction), §2.11
- `knowledge/research-ethics/`, `knowledge/dataset-expert/`
- ACM Code of Ethics (1.3, 1.5, 1.6, 2.5): https://www.acm.org/code-of-ethics
- UNESCO Recommendation on the Ethics of AI (2021): https://unesdoc.unesco.org/ark:/48223/pf0000380455
- FAIR principles: https://doi.org/10.1038/sdata.2016.18
- OpenAlex licences: https://help.openalex.org/data/licenses/ · ERIC copyright: https://eric.ed.gov/?copyright
