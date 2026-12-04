# Bias and fairness: index coverage, English-language bias, NER bias on names

Verified: 2026-12-03 (each study's bibliographic data checked via the Crossref or OpenAlex API, and its abstract read at the publisher or source; only findings stated in those abstracts are reported)

## 1. Index coverage bias

**Mongeon P, Paul-Hus A (2016).** "The journal coverage of Web of Science and Scopus: a comparative analysis." *Scientometrics* 106:213–228. doi:10.1007/s11192-015-1765-5.

- The study compared active journals in WoS (13,605) and Scopus (20,346) with Ulrich's directory (63,013).
- Findings (per the abstract):
  - both databases favour Natural Sciences, Engineering and Biomedical Research over the Social Sciences and Arts & Humanities;
  - "English-language journals are overrepresented";
  - the two databases' coverage "differs substantially", so results depend on the database used.

**Visser M, van Eck NJ, Waltman L (2021).** "Large-scale comparison of bibliographic data sources: Scopus, Web of Science, Dimensions, Crossref, and Microsoft Academic." *Quantitative Science Studies* 2:20–41. doi:10.1162/qss_a_00112.

- Title and venue verified via Crossref.
- **The abstract was not re-read in this session.** Cite it only as evidence that sources differ in coverage.

**Simard M-A, Basson I, Hare M, Larivière V, Mongeon P (2025).** "Examining the geographic and linguistic coverage of gold and diamond open access journals in OpenAlex, Scopus, and Web of Science." *Quantitative Science Studies* 6:732–752. doi:10.1162/qss.a.1.

- Per the abstract, which was read via Crossref:
  - WoS and Scopus have lower coverage of diamond OA journals;
  - the share of English-only journals is considerably higher among gold journals in every database;
  - high-income countries have the highest share of authorship in nearly every category.

**For EDUINTEL:**

- OpenAlex is broader than WoS/Scopus but still depends on what publishers and repositories expose.
- Abstract availability depends on publisher deposit. I4OA says only about 7% of Crossref records carry abstracts (undated figure on its site).
- ERIC is a U.S. Department of Education (IES) service.
- The corpus is therefore "the indexed, abstract-bearing, mostly English literature", not "the field".

## 2. English-language bias

- The inclusion criterion `language:en` excludes research published in other languages.
- OpenAlex's `language` is detected from the **metadata** (title and start of the abstract) with fastText `lid.176`. A paper with an English abstract but a non-English body may therefore be included.
- Mongeon & Paul-Hus (2016) and Simard et al. (2025) both report English over-representation in major indexes.
- The size of this bias **in our corpus is not measured.**
  - **Measurement plan:** run the same OpenAlex query without `language:en` and with `group_by=language`, and report the share that was excluded.

## 3. NER bias on names

**Mishra S, He S, Belli L (2020).** "Assessing Demographic Bias in Named Entity Recognition." arXiv:2008.03415.

- Per the abstract, which was read via the OpenAlex API:
  - English NER systems were tested on synthetically generated corpora;
  - "models perform better at identifying names from specific demographic groups";
  - debiased embeddings did not resolve this;
  - character-based contextual models (ELMo) showed the least bias.
- This is a workshop-style preprint using synthetic data. It shows a **risk class**. It does not measure the error rate of `en_core_web_sm` on our corpus.

**EDUINTEL's exposure:**

- PERSON entities are not used for any analysis. Author names come from metadata, not NER.
- GPE/ORG/NORP extraction for countries and institutions may still be uneven for non-Western names and transliterations, so geography facets could under-count some regions.
- **Mitigations:**
  - curate EntityRuler country patterns for global coverage (all UN member names plus common variants);
  - measure recall on a sample of non-Western contexts;
  - label geography "as mentioned in abstracts".

## 4. Other fairness concerns

- **Lexicon bias.** Hedging and booster lexicons and VADER were built from Anglophone and social-media text. Do not read regional differences in tone or hedging as differences in rigour.
- **Framing bias.** The taxonomy categories (18 in v1.0, updated 2026-12-04) reflect the project's framing. Report per-dimension retrieval counts.
- **Topic-model bias.** OpenAlex topics are classifier output. Education subfields may be assigned unevenly.

**Normative anchors:**

- ACM 1.4: "The use of information and technology may cause new, or enhance existing, inequities."
- UNESCO principle 10, "Fairness and non-discrimination", asks AI actors to "promote social justice, fairness, and non-discrimination".

## How this applies to EDUINTEL

- **`reports/dataset-report.md` and the site's About page** carry a limitations statement: English-only metadata, indexed sources, publisher-dependent abstracts, U.S.-based ERIC, NER bias.
- **Coverage-gap counts:**
  - the dataset-expert adds the `group_by=language` measurement;
  - the spacy-expert adds a recall check for country patterns.
- **Geography and institution charts** carry "as mentioned in abstracts / affiliations, English-language indexed literature".

## Sources

- Mongeon & Paul-Hus 2016, abstract: https://link.springer.com/article/10.1007/s11192-015-1765-5; metadata: https://api.crossref.org/works/10.1007/s11192-015-1765-5 (Verified: 2026-12-03)
- Visser, van Eck & Waltman 2021 (metadata only): https://doi.org/10.1162/qss_a_00112 (Verified: 2026-12-03)
- Simard et al. 2025 (abstract via Crossref): https://doi.org/10.1162/qss.a.1 (Verified: 2026-12-03)
- Mishra, He & Belli 2020 (abstract via OpenAlex): https://arxiv.org/abs/2008.03415 (Verified: 2026-12-03; arxiv.org itself not reachable from this session)
- OpenAlex, Works attributes (`language`): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- I4OA: https://i4oa.org/ (Verified: 2026-12-03)
- ACM Code 1.4: https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
- UNESCO principles: https://www.unesco.org/en/artificial-intelligence/recommendation-ethics (Verified: 2026-12-03)
- Not verified: Vera-Baceta, Thelwall & Kousha (2019), "Web of Science and Scopus language coverage", *Scientometrics* 121:1803–1813, doi:10.1007/s11192-019-03264-z. Bibliographic data was confirmed via Crossref, but the publisher page was blocked, so **no findings are cited from it**.
