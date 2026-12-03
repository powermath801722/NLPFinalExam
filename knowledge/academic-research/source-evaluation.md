# Evaluating academic sources: peer review, preprints, predatory journals, retractions

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

EDUINTEL ingests thousands of records automatically, so it cannot appraise each venue by hand. It can, however, carry machine-readable signals about publication status (peer-reviewed or not, preprint, retracted) and show them next to every record. The rule for the Scholar agent: **a signal about the venue is not a verdict on the study**. Peer review does not guarantee validity, and a preprint is not automatically wrong.

## Peer review status

- **ERIC** exposes a `peerreviewed` flag (T/F) and `publicationtype`. Our acquisition query uses `peerreviewed:T` (`docs/academic-datasets.md`).
- **OpenAlex** has no peer-review flag. Its `type` distinguishes `article`, `review`, `preprint` and others, and `primary_location` points to the version closest to the version of record. OpenAlex documents that a preprint and its published version may be merged into one work, with the published DOI preferred as `doi`.
- Being peer reviewed tells us a venue's editorial process was applied. It does not tell us whether the design supports the claims. That is the evidence agent's job (`../evidence-expert/`).

## Preprints

The Cochrane Handbook (ch. 4, section 4.4.5) treats preprints, "versions of scientific articles that precede formal peer review and publication in a journal", as a potentially relevant source, especially for emerging topics. It also notes practical problems: limited search features in preprint servers and the need to track later published versions. For GenAI-in-education (post-2022), much early evidence appeared as preprints, so excluding them biases towards older, slower-to-publish work. Including them without a label overstates their vetting.

**Rule:** keep preprints when the inclusion criteria allow it, flag them (`type = preprint`), prefer the published version when both exist, and never merge a preprint's claims with the published version's without noting it.

## Predatory journals

- Shamseer et al. (2017, *BMC Medicine*) compared 93 potential predatory journals (from Beall's List), 99 legitimate open-access and 100 subscription journals. Predatory journals' home pages much more often had spelling errors (66% vs 6% and 3%) and distorted or possibly unauthorised images (63% vs 5% and 1%). 33% promoted a bogus "Index Copernicus Value" metric, 73% had editors whose affiliation could not be verified, and the median fee was about $100 against $1,865 for legitimate open-access journals. The authors derived 13 evidence-based characteristics.
- Grudniewicz et al. (2019, *Nature* 576:210–212), a Comment by scholars and publishers from ten countries, report reaching a consensus definition of predatory publishing after 12 hours of discussion, 18 questions and 3 rounds. (Only the summary was accessible here. The full definition text sits behind a paywall and is not quoted.)

**Practical stance:** EDUINTEL has no verified, openly licensed predatory-journal list in its pipeline, and blacklists are contested and go stale. Do not label journals "predatory". Do show the venue name and ISSN on every record so a reader can judge it. A venue flag would need a documented, cited list and a human decision.

## Retractions and other post-publication changes

- **Definition.** Cochrane ch. 4 (section 4.4.6) quotes the COPE retraction guidelines: retraction is "a mechanism for correcting the literature and alerting readers" to articles whose findings and conclusions cannot be relied on, whether because of honest error or misconduct. Errata correct errors that do not invalidate conclusions. Cochrane's MECIR C48 makes examining retraction notices and errata **mandatory** for its reviews.
- **Retraction Watch via Crossref.** Crossref acquired the Retraction Watch database in September 2023 and made it public. It is updated every working day and also includes corrections and expressions of concern, less comprehensively. In the Crossref REST API, a retraction notice carries the retracted DOI in `update-to`, and the retracted item carries `updated-by`. A `source` field shows `publisher` or `retraction-watch`. The full CSV is at `gitlab.com/crossref/retraction-watch-data`.
- **OpenAlex.** `is_retracted` is true when Retraction Watch lists the DOI as retracted (and not reinstated), or Crossref or PubMed records a retraction, or the title starts with "Retracted". OpenAlex says it reads Retraction Watch daily. Retracted works are also `is_pulled`, and **pulled works are left out of list and search results unless `include_pulled=true`**.

**Live check (2026-12-03).** Wang & Fan (2025), a ChatGPT meta-analysis in *Humanities and Social Sciences Communications* (doi:10.1057/s41599-025-04787-y), returns `is_retracted: true` and `is_pulled: true`. Its `pull_notice_works` points to the "Retraction Note" (doi:10.1057/s41599-026-07310-z). Crossref's `updated-by` lists that notice twice, once from `publisher` and once from `retraction-watch` (record 70475), dated 2026-04-22. A title search for the paper returned **0** results by default and **1** with `include_pulled=true`. OpenAlex still counted 806 citations.

## Checklist per record

1. Venue name, ISSN and publisher visible.
2. `type` shown (article, review, preprint…), with ERIC `peerreviewed` where available.
3. Retraction status at the snapshot date, from OpenAlex and cross-checked with Crossref `updated-by` for DOIs.
4. Citation count shown with its date, never as a quality score.

## How this applies to EDUINTEL

- **Important correction for `pipeline/acquisition/`.** Because OpenAlex hides pulled works by default, our corpus queries would *silently* omit retracted papers. The planned "Retracted records" panel and the PRISMA-style "retracted" exclusion count (`docs/research-methodology.md` §2.2) would then show zero. Fix: run each corpus query a second time with `include_pulled=true` (or filter `is_pulled:true`), store those records with `inclusion_status = excluded` and `exclusion_reason = retracted`, and count them in `flow.json`.
- Cross-check DOIs against Crossref `updated-by` during the developer-run acquisition (never at Netlify build time) and record both sources in provenance.
- A retraction can happen after our snapshot. The UI should say "retraction status as of <snapshot date>".

## Sources

- Lefebvre C, et al. Cochrane Handbook ch. 4, sections 4.4.5–4.4.6 (v6.5.1, 2025): https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 (via Firecrawl)
- Crossref, Retraction Watch documentation (last updated 2025-01-19): https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/ (via Firecrawl)
- OpenAlex Works attributes (`is_retracted`, `is_pulled`, `pull_notice_works`, `doi`, `type`): https://help.openalex.org/data/works/attributes/ (via Firecrawl)
- Shamseer L, Moher D, Maduekwe O, et al. (2017). Potential predatory and legitimate biomedical journals: can you tell the difference? *BMC Medicine* 15:28. https://doi.org/10.1186/s12916-017-0785-9 (Crossref and OpenAlex abstract checked)
- Grudniewicz A, Moher D, Cobey KD, et al. (2019). Predatory journals: no definition, no defence. *Nature* 576:210–212. https://doi.org/10.1038/d41586-019-03759-y (Crossref and summary checked; full text paywalled)
- Live API checks: https://api.openalex.org/works/doi:10.1057/s41599-025-04787-y and https://api.crossref.org/works/10.1057/s41599-025-04787-y (2026-12-03)

Verified: 2026-12-03
