# Build report (pipeline-engineer)
> **Superseded figures (Atlas, 2026-12-04).** The tables below describe the Phase 10 build of 3,638 records and 95 files. The final build adds a build-time English check (`inclusion_criteria` v1.1: 36 + 47 = 83 records excluded). It has **3,555 records and 94 files, 18,313,549 B (4,152,280 B gzip)**. It took 194.8 s in-process on the dev tree, and 227.4 s in a clean clone with a fresh venv (Step 7). The clean-clone build is byte-identical to the dev build except `build_info.json`. Authoritative numbers are in `site/data/build_info.json` and `site/data/flow.json`.

Measured 2026-12-04 on the local `.venv` (Python 3.13.18, nltk 3.9.4, spaCy 3.8.18, en_core_web_sm 3.8.0, scikit-learn 1.9.1), snapshot `data/raw/snapshot-2026-12-04.json`. Command: `python -m pipeline.build` (n_process=2).

## Stage timings (last full build, 169.6 s inside the process, 2 m 53 s wall)

| Stage | Seconds | n |
|---|---|---|
| stage_browser_assets | 0.0 | |
| load_and_screen | 0.2 | 3,638 |
| analyze (spaCy 34.8 + classifiers and NLTK per record 61.5) | 97.1 | 3,638 |
| record_views | 1.6 | 3,638 |
| advanced_analyses (matrix, similarity, TF-IDF, NMF, trends, gaps, evidence) | 28.2 | 3,638 |
| nltk_corpus_stats | 20.8 | 3,638 |
| spacy_corpus_stats (+ graph, patterns) | 0.3 | 3,638 |
| evaluation (copy of the frozen result) | 0.0 | |
| export, validate, write | 19.6 | 95 files |

Earlier full builds took 228 s and 184 s (machine load varies). Netlify's default timeout is UNVERIFIED (15 min per a forum post); the margin is about 5x.

## Record counts

- Snapshot: 3,802 included records (857 ERIC, 2,945 OpenAlex).
- Build-time screening of ERIC records (I5(b), I6, tau = 2, untuned default): 84 excluded for no AI term, 80 excluded as AI in passing (borderline-excluded 80; borderline-included 14). 164 records dropped; 3,638 analysed and published.
- flow.json: screened 3,969 minus 167 acquisition exclusions minus 164 build-time exclusions = 3,638; arithmetic checked in code (build fails otherwise).
- Retracted works excluded: 6 (counted, listed in retracted.json).

## File sizes against budgets

95 JSON files, 18,408,356 B (4,216,283 B gzip), total budget 25,000,000 B. No file above 10 MB. Largest: records_index 1,299,771 / 1,500,000; author_index 792,780 / 1,500,000; graph 488,433 / 1,000,000; institutions 332,903 / 1,000,000. 73 shards, largest 244,470 B (budget 500,000).

## Topic model

NMF on TF-IDF (sublinear, unigrams and bigrams, min_df 5, max_df 0.5), `random_state` 20261204, init nndsvda. k chosen from {6, 8, 10, 12, 15} by stability (mean best-match Jaccard of top-10 terms over 4 random restarts); reconstruction error always falls with k so it is not the criterion.

| k | reconstruction error (Frobenius) | stability |
|---|---|---|
| 6 | 58.79 | 1.00 |
| 8 | 58.63 | 0.77 |
| 10 | 58.47 | 0.83 |
| 12 | 58.32 | 0.85 |
| 15 | 58.15 | 0.74 |

Selected k = 6. Labelled exploratory in topics.json. Stability of 1.00 at the smallest k is a property of the criterion (fewer, broader topics are more reproducible), not evidence the topics are real themes.

## Licensing

Restricted tier shows whole-sentence excerpts of at most 100 words with the ellipsis counted. 33 KWIC lines were dropped because they were not inside an excerpt; displaCy and evaluation quotes are filtered the same way.

## Known limitations

- spec inconsistencies and schema mismatches are listed in the handoff.
- 0 gap cells are flagged at the spec thresholds in this corpus; that is a measurement, not a finding about the literature.
- 2 of the 80 frozen benchmark ids were removed by build-time screening and have no prediction.
- Tuning of classifier rules used dev records only; the benchmark was not used.

## Phase 10 update (2026-12-04, last full build)

- Time: 181.3 s in-process, 3 m 5 s wall; second build in a separate process 3 m 8 s. `diff -rq` of the two `site/data` trees shows no differing file; `build_info.json` is equal except `built_at` and `durations`.
- Size: 95 files, 18,619,799 B (4,243,449 B gzip) of the 25,000,000 B budget.
- Excerpts changed by the new rules: 20 of 2,490 restricted-display records (6 by the cross-record 25-word rule, 14 by the title rule). 195 25-word runs occur in more than one restricted abstract. One open-tier record shares a 25-word run with a restricted abstract and is shown as a restricted excerpt ("when unsure, restricted").
- Takedowns: `data/metadata/takedowns.json` (empty); counted in `flow.json` (`takedown_requested`) and `build_info.json` (`takedown_filter`, field n).
- Author data minimisation: HTML residue stripped; 20 author strings (addresses, affiliations, implausible names) are left out of the index and shards.
- Boilerplate: 5 trailing copyright or editorial-note pieces stripped from 5 abstracts before spaCy and NLTK (display text unchanged); counted in `build_info.json` (`boilerplate_stripped`).
- Memory: `EDUINTEL_N_PROCESS=1` runs spaCy in one process (lower peak memory, slower); default 2.
