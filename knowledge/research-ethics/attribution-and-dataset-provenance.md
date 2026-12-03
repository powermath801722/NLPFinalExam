# Academic attribution and dataset provenance

Verified: 2026-12-03 (ACM Code text, Semantic Scholar licence, OpenAlex pricing page, GO FAIR and W3C PROV-O re-read)

## Attribution duties that apply to EDUINTEL

**1. Credit the authors of every work we analyse.**

- ACM Code principle **1.5**, "Respect the work required to produce new ideas, inventions, creative works, and computing artifacts", says computing professionals "should therefore credit the creators of ideas, inventions, work, and artifacts, and respect copyrights, patents, trade secrets, license agreements".
- Principle **1.3**, "Be honest and trustworthy", calls "fabricating or falsifying data" and "deliberately false or misleading claims" violations.
- So every sentence, label or statistic shown for a paper must link to that paper (DOI or landing page), with authors, year and venue.

**2. Credit the data infrastructure, as each source requires.**

- OpenAlex: attribution "welcome but not required"; suggested line "Data from OpenAlex (openalex.org), CC0".
- Semantic Scholar: **required**. "Semantic Scholar" must appear on the website or in published materials, and scientific publications must cite *The Semantic Scholar Open Data Platform*.
- ERIC: no formal attribution rule was found in the pages read. Acknowledge "ERIC, Institute of Education Sciences, U.S. Department of Education" as good practice.

**3. Credit software and methods.** Cite NLTK, spaCy (and the `en_core_web_sm` version), scikit-learn and VADER (Hutto & Gilbert 2014), with versions. Cite the reviews the taxonomy was derived from.

**4. Keep their words and our labels apart.**

- A quoted sentence from an abstract appears in quotation styling, with its source.
- An EDUINTEL label appears as a badge, for example "tagged: hedged · causal verb".
- A label must never read as the authors' own claim.

## Dataset provenance

Provenance records how each displayed item came to be. FAIR principle **R1.2** asks that "(meta)data are associated with detailed provenance". W3C PROV-O (Recommendation, 30 Apr 2013) provides a vocabulary of entities, activities and agents:

- `prov:wasGeneratedBy`
- `prov:used`
- `prov:wasDerivedFrom`
- `prov:wasAttributedTo`
- `prov:startedAtTime` / `prov:endedAtTime`

The minimum provenance per record, the same as `docs/ethics-and-responsible-research.md` §2.3 plus two fields:

| Field | Purpose |
|---|---|
| `source`, `source_id`, `source_ids` | Where it came from, including merged duplicates. |
| `doi` | Persistent identifier (FAIR F1). |
| `query_id`, `retrieved_at` | Which versioned query found it, and when. |
| `abstract_source`, `abstract_provenance` | Which source supplied the text and who wrote it (ERIC `abstractor`). |
| `license` | Work-level licence as reported. **Not** a licence for our copy. |
| `is_retracted` (at snapshot), `include_pulled` | Retraction status and whether the query could see retracted works. |
| `pipeline_version`, `inclusion_status`, `exclusion_reason` | How it was processed and why it is in or out. |

**ACM 1.6 explicitly mentions provenance.** It asks professionals to ensure data accuracy and to understand "the provenance of the data". It also warns that "merged data collections can compromise privacy features", which is relevant when OpenAlex and ERIC records are merged.

## Practices

- **Cite the snapshot, not "the literature".** Every chart caption carries "Data: EDUINTEL snapshot 2026-12-03 (OpenAlex + ERIC), pipeline vX.Y".
- **Show counts as of a date.** Citation counts change daily, so show "cited by N (OpenAlex, 2026-12-03)".
- **Disclose AI assistance.** Labels produced or pre-filled by an AI model are disclosed as such and never called human gold, per the project's evaluation rule.

## How this applies to EDUINTEL

- **`site/` footer and About page:**
  - OpenAlex CC0 line, ERIC acknowledgement, software citations with versions;
  - S2 attribution, if S2 fields are used;
  - takedown contact.
- **Record cards** show the citation, DOI link, source database(s), retrieval date and inclusion reason.
- **`data/metadata/manifest.json` and `build_info`** carry the provenance chain from query to snapshot to `site/data/*.json`.
- **Review step:** the Ethics agent reviews this attribution set with the Dataset Expert before release (roster Phase 10).

## Sources

- ACM Code of Ethics and Professional Conduct (adopted by ACM Council 22 June 2018): https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
- Semantic Scholar API License Agreement: https://www.semanticscholar.org/product/api/license (Verified: 2026-12-03)
- OpenAlex, Pricing / free data: https://help.openalex.org/access/pricing/ (Verified: 2026-12-03)
- GO FAIR Foundation, FAIR Principles: https://www.gofair.foundation/fair-principles (Verified: 2026-12-03)
- W3C, PROV-O: https://www.w3.org/TR/prov-o/ (Verified: 2026-12-03)
