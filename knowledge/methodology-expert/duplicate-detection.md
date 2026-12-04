# Duplicate detection and record linkage in evidence collections

**Agent:** Method (`methodology-expert`) · **Verified:** 2026-12-03

## Two different problems

The Cochrane Handbook ch. 4 separates two problems:

1. **Duplicate records of the same report.** The same article retrieved from several databases. The typical selection process starts by merging results and removing "duplicate records of the same report (i.e. records reporting the same journal title, volume and page numbers)" (§4.6.3).
2. **Multiple reports of the same study.** A conference paper and its journal version, a preprint and its published version, or several papers from one dataset. Cochrane requires collating these "so that each study, rather than each report, is the unit of interest" (MECIR C42). Secondary reports are not discarded, because they may hold extra detail. §4.6.2 notes that duplicate publication "can introduce substantial biases" if a study is counted twice in a meta-analysis.

Useful criteria for spotting multiple reports (§4.6.2): trial registration numbers, shared author names, location and setting, intervention details, numbers of participants and baseline data, and study dates. "Detective work" may be needed.

## Evidence on de-duplication methods

- **Bramer et al. (2016, *JMLA* 104(3))** note that systematic-review searches across overlapping databases produce duplicates. Information specialists usually remove them to reduce screening workload. The article describes a de-duplication method in EndNote. Its point for us: default reference-manager matching is not enough on its own, and a documented, staged method is needed.
- **McKeown & Mir (2021, *Systematic Reviews* 10:38)** built a manually de-duplicated benchmark from MEDLINE, Embase, CENTRAL and PsycINFO searches. They then compared the default settings of Ovid multifile search, EndNote, Mendeley, Zotero, Covidence and Rayyan. Ovid, Covidence and Rayyan were the most accurate. Ovid and Covidence had the highest specificity and Rayyan the highest sensitivity. They warn that de-duplication errors can "unintentionally" remove eligible studies and introduce bias.

Lesson: de-duplication is a classifier with **false merges** (two different papers collapsed, a loss that biases the corpus) and **missed duplicates** (double counting, which inflates counts). Both rates should be measured against a hand-checked benchmark.

## EDUINTEL's staged procedure (from `docs/research-methodology.md` §2.5 and `docs/academic-datasets.md` §4.3)

1. **Normalise DOIs**: lower-case, strip `https://doi.org/`, `http://dx.doi.org/` and `doi:`, and trim. For ERIC, extract DOIs only from `url` values containing `doi.org/10.`. Exact match → merge.
2. **Normalised title + year**: lower-case, strip punctuation and diacritics, collapse whitespace, exact match.
3. **Fuzzy title** (binding thresholds, ADR-0003, 2026-12-04): normalised-title similarity ≥ 0.95 **and** year difference ≤ 1 merges; 0.90–0.95 goes to manual review (first-author surname check); two different DOIs are never merged. Every decision is logged. (The earlier ≥ 0.92 token-set proposal is superseded.)
4. **Precedence**: keep the record with a DOI and an abstract, the published version over the preprint, and OpenAlex over ERIC. Keep `merged_from[]` with every source ID.

OpenAlex already merges some preprint/published pairs into one work. Its documentation says a secondary DOI (a preprint's, a Zenodo version's) can find the work it belongs to through the `doi:` filter, because the filter matches the DOIs of all locations. So a DOI that "disappears" may have been merged, not lost.

**Report vs study.** EDUINTEL counts **records (reports)**, not studies. Linking several papers from the same study (for example a conference paper plus a journal extension with a different title) is not reliably possible from abstracts. The UI must say "records", never "studies", in counts.

## Edge cases

| Case | Handling |
|---|---|
| Same title, different years (conference → journal) | Year ±1 window plus author overlap → probable duplicate, logged |
| Generic titles ("Editorial", "Introduction") | Exclude from fuzzy matching; require a DOI |
| Translated titles | Not detectable; English-only corpus reduces exposure |
| Erratum or retraction notice sharing the title | Excluded earlier by type (I4) or retraction rules (I7) |
| Different papers with near-identical titles from one project | Author overlap passes; require abstract similarity as a tiebreak and log for review |

## How this applies to EDUINTEL

- De-duplication runs in the developer-run acquisition or processing step (`pipeline/acquisition/` → `data/processed/`), never against live APIs at build time.
- Output `data/dedup_pairs.csv` lists each pair with stage, score and decision. A random sample of at least 100 fuzzy decisions is hand-checked, and false-merge and missed-duplicate rates are reported in `reports/dataset-report.md`.
- `flow.json` reports DOI duplicates and title duplicates separately, matching the "records removed before screening" box.
- Never claim "each study counted once". Claim "duplicate records removed by documented rules; multiple reports of one study may remain".

## Sources

- Lefebvre C, et al. Chapter 4, §4.6.2–4.6.3, MECIR C42 (last updated March 2025). *Cochrane Handbook* v6.5.1. https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (via Firecrawl)
- Bramer WM, Giustini D, de Jonge GB, Holland L, et al. (2016). De-duplication of database search results for systematic reviews in EndNote. *JMLA* 104(3). https://doi.org/10.5195/jmla.2016.24 (Crossref and OpenAlex abstract checked; page numbers not in Crossref)
- McKeown S, Mir ZM (2021). Considerations for conducting systematic reviews: evaluating the performance of different methods for de-duplicating references. *Systematic Reviews* 10:38. https://doi.org/10.1186/s13643-021-01583-y (Crossref and OpenAlex abstract checked)
- OpenAlex Works attributes (`doi`, locations): https://help.openalex.org/data/works/attributes/ (via Firecrawl)
- Project docs: `docs/research-methodology.md` §2.5, `docs/academic-datasets.md` §4.3

Verified: 2026-12-03
