# Validity audit (pre-registration)

**Status:** initial version, pre-registered on 2026-12-04 before any classifier output, aggregate or UI copy exists. · **Auditor:** Evidence (`evidence-expert`) · **Reviewer:** Scholar (`academic-research`) · **Audit run:** Phase 10

## 1. Purpose and question

Do EDUINTEL's analytical conclusions, data files and interface wording stay within what an abstract-only, rule-based research map can support? The audit checks for overclaiming, for causal or evaluative wording in EDUINTEL's own voice, for vote counting and hidden scores, and for gap or conflict views that read as verdicts.

The checklist below is fixed **before** the outputs exist, so the audit cannot be tuned to pass. Any later change to it is logged in §7, with the reason and date. Changes made after the Phase 10 run started are reported separately.

## 2. Scope and inputs (to be recorded at audit time)

| Input | Record at audit time |
|---|---|
| Snapshot | `data/raw/snapshot-YYYY-MM-DD.json`, `corpus_sha256` |
| Build | `site/data/build_info.json` (pipeline_version, library versions) |
| Spec versions | claim_cues, evidence_profile_spec, gap_matrix_spec, taxonomy, design_rules |
| Evaluation | `site/data/evaluation.json` (benchmark run count, per-component metrics, label provenance) |
| Files audited | `site/data/*.json`, `site/index.html`, `site/js/**`, `site/css/**`, `docs/*.md` shown or linked from the site, `README.md` |
| Rendered pages | Every view at 360 px and desktop width (screenshots by qa-engineer) |

## 3. Method

1. **Automated string scan** over `site/` (HTML, JS, JSON) and the user-facing docs, using the forbidden-term lists in §4.1. Each hit is reviewed in context. A hit on the methodology page that *explains* a term (for example "GRADE rates certainty…") is allowed and noted.
2. **Automated data checks** (§4.2–4.5), run as scripts or pytest against `site/data/`. The command and its exact result are recorded.
3. **Manual review** of every rendered view against §4.3–4.8. Each item is marked pass, fail or n/a, with a file reference.
4. **Sample check of claims:** take 20 conflict entries, 20 causal-wording flags, 20 flagged gap cells and 20 profile counts, sampled with a recorded seed. Check each against its source records. Numbers must match, quotes must be verbatim, and the sentence role must be plausible. These are audit samples, not benchmark scores, and are reported with n.
5. **Findings** are numbered and marked blocking, major or minor, each with a file reference and a suggested fix. Blocking findings stop the release.

## 4. Checklist

### 4.1 Language in EDUINTEL's own voice

Blocking if any of these appears outside a quotation or an explanatory methodology passage:

- [ ] "research shows", "studies show", "evidence shows", "studies prove", "proves", "demonstrates that AI"
- [ ] "AI improves", "AI works", "AI is effective", "AI harms", "effective / ineffective" as EDUINTEL's judgement
- [ ] "strong evidence", "moderate evidence", "weak evidence", "promising evidence", "high/low certainty", "high/low quality", "risk of bias: low/high"
- [ ] "most studies", "the majority of studies", "N% of studies", "consensus", "the literature agrees", "the evidence is contradictory"
- [ ] "research gap discovered", "no one has studied", "the literature ignores", "understudied" without "in this corpus"
- [ ] "EDUINTEL found", "our analysis shows that X causes Y"
- [ ] "causes", "leads to", "impact of X on Y" in EDUINTEL's own sentences, unless quoting an author
- [ ] "sentiment of the research", "positive research", or tone used as an effectiveness word

Major if missing:

- [ ] Counts are phrased "N records in this corpus …" (not "N studies", "N papers show").
- [ ] Quotes are labelled "reported finding (authors' words)", "authors' interpretation", "limitation stated by the authors" or "future research suggested by the authors".
- [ ] Direction labels use the attributed display strings ("Authors report a favourable result"), never bare "positive/negative".

### 4.2 No hidden scores or vote counts (data files)

Blocking:

- [ ] No key named `effect_size`, `quality_score`, `risk_of_bias`, `certainty`, `evidence_score`, `evidence_strength`, `works`, `verdict`, `score`, `grade`, `rating`, `rank`, `share_positive`, `percent_positive`, `net_direction`, `pooled_n`, `total_participants`, `gap_score`, `importance`, `priority`, `confirmed_gap` in any `site/data/*.json`.
- [ ] No percentage, ratio or net value computed over reported directions anywhere in data or UI.
- [ ] No sum or mean of extracted sample sizes anywhere.
- [ ] VADER tone does not appear in the evidence profiles, conflicts, gap matrix or design labels, and is not an input to them (code read of `nlp/classification/claims.py`, `nlp/advanced/gaps.py` and the profile aggregation).

### 4.3 Evidence profiles

- [ ] The caption "Descriptive counts from abstracts. Not a quality or certainty rating." is present verbatim on every profile (blocking).
- [ ] Every facet shows all values, including `unclassified`, `unclear`, `not_stated`, `not_reported` and zeros (major).
- [ ] Direction bars use one neutral colour, in fixed order, and are not sorted by count (major).
- [ ] The partial year is marked (minor).
- [ ] Each facet sums to `n_records` (major; automated).
- [ ] Every count opens exactly the counted records (major; 20-count sample).
- [ ] The "What this profile cannot tell you" box is present (major).
- [ ] The N band × direction table carries the Cheung & Slavin reporting-pattern caption (major).
- [ ] The design facet does not imply a hierarchy, either visually (no colour ramp by design) or in wording (major).

### 4.4 Causal-wording cues

- [ ] Flags are worded as cues about the text: "Causal wording in an abstract classified as non-experimental" (blocking if worded as an accusation, error, or "misleading").
- [ ] No red, error-style or warning-triangle styling that implies fault (major).
- [ ] The tooltip shows the matched cue, the sentence role and the design label with its confidence (major).
- [ ] Negated causal sentences and objective or background sentences are not flagged (major; 20-flag sample).
- [ ] The display gate is respected: "Accuracy not yet evaluated" is shown until precision is published (major).

### 4.5 Conflict view

- [ ] Every entry links its source (DOI or landing page) and its record card, on both sides (blocking).
- [ ] Minimum support of at least 2 records on each side is applied, and the rule is shown on the page (major).
- [ ] Column headers carry no counts. There are no totals, ratios, bars or winner (blocking if any vote-count display exists).
- [ ] Entries are ordered by year then id, never by citations or tone (minor).
- [ ] The caption is present verbatim, and "differences to check" is shown (major).
- [ ] Quotes are verbatim (20-entry sample; blocking if any quote is altered).
- [ ] Retracted records never appear (blocking; automated).

### 4.6 Gap matrix and future work

- [ ] The title is "Apparent gaps in this corpus". The flag text is "Potential gap in this corpus, requires human verification." (blocking).
- [ ] The flagging rule and thresholds are stated on the page (major).
- [ ] Unspecified and unclassified columns, unclassified rows, sparse rows and hatched cells are never flagged (major; automated).
- [ ] No red or alarm colours, and counts are printed in cells (major).
- [ ] Verification status is shown as text, and nothing reads as confirmed without a recorded human check (blocking).
- [ ] Future-work sentences are verbatim, attributed and linked, and are never summarised into "the literature needs…" (major).
- [ ] There is no "top gaps" list and no sorting by gap (minor).
- [ ] The design grid carries the caveat that few experimental records is not a shortcoming for non-causal questions (major).

### 4.7 Corpus-level honesty

- [ ] Statements that the site is "not a systematic review" and "a seeded sample, not a census" are present (owner Method; checked here) (blocking).
- [ ] The retracted-records panel exists and its count matches the flow counts (major).
- [ ] Citation counts carry "as of {snapshot date}", and there is no citation-weighted ranking of evidence (major).
- [ ] The publication-bias caveat appears on any chart of reported directions (major).
- [ ] Anchor syntheses are labelled correctly: Kasneci et al. 2023 as a position paper, and no retracted work listed (major).
- [ ] AI-assisted labels are disclosed as "AI-assisted reference labels, not human gold" wherever metrics are shown (blocking).
- [ ] Every number in the UI comes from generated JSON, with none typed by hand (major; grep for digits in HTML and copy strings).

### 4.8 Spec-to-implementation fidelity

- [ ] The rules_version stamps in outputs match the spec versions in `data/metadata/` (major).
- [ ] All `test_cases` in `claim_cues.json` are implemented as tests and their actual results are reported. Failures are listed, not hidden (major).
- [ ] `tests_required` in the profile and gap specs are implemented (major).
- [ ] Rule files contain no benchmark text (ADR-0004; automated by Validation) (blocking).

## 5. Pre-registered decision rules

- Release is blocked while any blocking item fails.
- Major items need a fix, or a written acceptance by Atlas with the reason, before release.
- Minor items are logged for the next version.
- Audit sample results are reported as "k of n checked items passed" with the seed. They are never extrapolated to an accuracy claim.

## 6. Results

Run on 2026-12-04. See "Phase 10 audit of built outputs (2026-12-04)" at the end of this file. The checklist above was not changed.

## 7. Change log

| Date | Change | Reason |
|---|---|---|
| 2026-12-04 | Initial pre-registration | Step 6, Phases 2 and 5 |

## Sources

- Specs audited against: `data/metadata/claim_cues.json`, `data/metadata/evidence_profile_spec.json`, `data/metadata/gap_matrix_spec.json`, `docs/evidence-framework.md`
- Project rules: CLAUDE.md §§1, 7, 8, 9, 10; ADR-0001, ADR-0003, ADR-0004
- `docs/research-methodology.md` §§2.11, 4.2 (language rules, no GRADE-like labels)
- `knowledge/evidence-expert/grade-evidence-certainty.md` (QA string search suggestion), `publication-bias-small-study-effects.md` (no vote-count headlines), `causal-language-and-spin.md` (tag, do not judge). Verified: 2026-12-03
