---
name: evidence-appraisal
description: Describe what the EDUINTEL corpus does and does not support - correlation vs causation, confounding, small samples, publication bias, retractions, conflicting results, citation counts as attention - as a descriptive evidence profile (counts by design, N band, paradigm and reported direction) and never as a single evidence score, quality rating, GRADE-like certainty or vote count. Use when writing evidence-profile cards, conflict views, dimension summaries or methodology text, reviewing UI copy for overclaiming ("research shows"), or answering "does AI X work?" from the map.
---

# Evidence Appraisal

## Purpose

Readers will ask EDUINTEL "does it work?". The honest answer from abstract-level NLP is: here is what has been studied, how, with what samples, and what the authors report, in both directions. This skill guards the boundary between describing a body of literature and judging it. Risk of bias (RoB 2, ROBINS-I), GRADE certainty and meta-analysis need full texts, effect sizes and expert dual assessment. EDUINTEL has none of these, so it says so.

## When to use / when not to

Use it when:
- building the evidence-profile card per dimension (`site/data/evidence_profiles.json`);
- building the conflict view (opposite-direction finding sentences side by side);
- writing summaries, captions, the "What EDUINTEL cannot tell you" box or any sentence about effectiveness;
- reviewing copy and charts for overclaiming;
- handling retracted or heavily cited records.

Do not use it for:
- assigning design labels (see `study-design-classification`) or sentence roles (see `abstract-interpretation`);
- gap detection (see `research-gap-analysis`).

## Procedure

1. **Start from the question type.** For "does X improve Y?" (causal), experimental designs and syntheses matter most. For experience, implementation or ethics questions, qualitative and conceptual work is appropriate evidence. Never rank qualitative work as "low evidence" on non-causal questions.
2. **Build the evidence profile** for a dimension (and optionally population): counts by design label (with `unclassified`), by N band (<30, 30–99, 100–499, ≥500, not stated), by paradigm (quantitative / qualitative / mixed / non-empirical) and by reported direction from finding sentences (positive / mixed / null / negative / not stated). Caption: "Descriptive counts from abstracts. Not a quality or certainty rating."
3. **Check causal language against design.** Count causal-wording × non-experimental flags and show them as reading cues.
4. **Surface reliability cues, not verdicts:** design cues detected ("randomly assigned", "control group", "self-reported"), sample stated or not, limitation sentence present or not. Call them "design and reporting cues detected in the abstract", never "quality" or "risk of bias".
5. **Show conflicts side by side.** For each dimension, list finding sentences with opposite directions with their design, N, population and citation. Never net them, average them, or count votes (vote counting ignores effect size and precision).
6. **Apply known biases explicitly:**
   - small, published, experimenter-measured studies report larger effects (Cheung & Slavin 2016, about twice as large); quasi-experiments larger than randomised ones;
   - the comparison condition matters (Ma et al. 2014: ITS vs large-group instruction g ≈ .42; no significant difference vs individual human tutoring);
   - received wisdom can be wrong (VanLehn 2011: human tutoring d = 0.79, ITS d = 0.76, not the believed 2.0 / 1.0);
   - publication bias: the corpus is a filtered sample (published, indexed, English, abstract available) and EDUINTEL cannot test for it (no effect sizes or standard errors).
7. **Handle retractions and citations.** Exclude `is_retracted` records from analysis, list them in the Retracted records panel, and always show citation counts "as of snapshot". Example: Wang & Fan (2025), doi:10.1057/s41599-025-04787-y, retracted, with 806 OpenAlex citations on 2026-12-03.
8. **Point to real syntheses.** On dimension pages, link the anchor reviews (tutoring: Kulik & Fletcher 2016, VanLehn 2011, Ma et al. 2014; higher-education applications: Zawacki-Richter et al. 2019; GenAI/policy: UNESCO 2023 and Kasneci et al. 2023, labelled as a position paper) as "established syntheses to read first".
9. **Review copy** with the wording rules below before release.

## EDUINTEL conventions

- Wording: "N records mention X"; "reported finding (authors' words)"; "design cues detected"; "findings reported in both directions"; "evaluative tone (exploratory)". Never "research shows", "studies prove", "AI improves X", "strong evidence", "high certainty", "works: yes/no".
- The schema has no `effect_size`, `quality_score`, `certainty`, `evidence_score` or `works` field. Do not add one.
- No traffic-light colours, star ratings or GRADE-like badges anywhere.
- VADER tone is exploratory, sentence-level, and never aggregated into effectiveness.
- Co-occurrence is not causation; dependency relations (AI system → verb → outcome) are low-confidence and non-causal by default.

Evidence profile shape:

```json
{"dimension": "ai_vs_traditional_tutoring", "n_records": 214,
 "by_design": {"rct": 18, "quasi_experimental": 41, "survey": 37, "qualitative": 22, "systematic_review": 9, "meta_analysis": 4, "unclassified": 31},
 "by_n_band": {"lt30": 25, "30_99": 52, "100_499": 48, "ge500": 11, "not_stated": 78},
 "by_direction": {"positive": 96, "mixed": 21, "null": 14, "negative": 6, "not_stated": 77},
 "causal_wording_non_experimental": 29,
 "caption": "Descriptive counts from abstracts. Not a quality or certainty rating."}
```

(The numbers above are illustrative placeholders, not measurements.)

## Quality checklist

- [ ] No single score or certainty label; profiles show all categories incl. unclassified / not stated.
- [ ] Conflicts shown side by side, never netted.
- [ ] Retracted records excluded and listed; citation counts dated.
- [ ] Copy passes the wording rules; no "research shows".
- [ ] "What EDUINTEL cannot tell you" box present: risk of bias, certainty, effect sizes, publication bias.
- [ ] Every number links to its records.

## Common pitfalls

- Reading the positive share of reported directions as "AI works" (publication bias, promotional abstracts).
- Treating highly cited as trustworthy.
- Treating a position paper or system-accuracy paper as evidence of learning effects.
- Pooling sample sizes or "averaging" findings across different outcomes and comparisons.
- Letting a summary sentence on a dashboard drift into a verdict.

## Who holds this skill

- ★ Expert: **Evidence** (`evidence-expert`).
- ○ Working: **Method** (`methodology-expert`), **Scholar** (`academic-research`), **Meta** (`meta-agent`, audits for overclaiming).

## References

- `docs/research-methodology.md` §2.6 (why NLP cannot assess risk of bias), §2.8–2.11, §2.12 (anchor reviews), §3.4, §4.2–4.5
- `docs/ethics-and-responsible-research.md` §2.5 (misrepresentation risks), R1, R6, R7, R12
- `docs/advanced-nlp-methods.md` §2.7 (citations as attention), §2.8 (co-occurrence)
- `knowledge/evidence-expert/`, `knowledge/methodology-expert/`
- Cochrane Handbook ch. 14 (GRADE): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-14
- RoB 2: https://doi.org/10.1136/bmj.l4898 · ROBINS-I: https://doi.org/10.1136/bmj.i4919
- Cheung & Slavin (2016): https://doi.org/10.3102/0013189X16656615 · Ioannidis (2005): https://doi.org/10.1371/journal.pmed.0020124
- Kulik & Fletcher (2016): https://doi.org/10.3102/0034654315581420 · VanLehn (2011): https://doi.org/10.1080/00461520.2011.611369 · Ma et al. (2014): https://doi.org/10.1037/a0037123
