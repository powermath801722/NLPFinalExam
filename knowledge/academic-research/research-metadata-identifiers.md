# Research metadata: DOI, ORCID, ROR and the OpenAlex work record

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

Every number EDUINTEL shows must trace back to identifiable records. Persistent identifiers (PIDs) make that possible. They also drive de-duplication, linking OpenAlex records to ERIC records, and showing authors and institutions without guessing from name strings.

## The three core identifiers

**DOI (Digital Object Identifier).** The DOI Foundation describes a DOI as "a unique number made up of a prefix and a suffix separated by a forward slash" (example `10.1000/182`), designed for humans and machines to identify objects persistently. It complies with **ISO 26324**, which defines DOI syntax. The DOI Foundation stresses that "Persistence is a function of organizations, not of technology". A DOI is only as stable as the registration agency (Crossref, DataCite and others) and the publisher that maintain it. DOIs are case-insensitive. Normalise them to lower case without a resolver prefix before matching (the rule in `docs/academic-datasets.md` §4.3).

**ORCID iD.** ORCID is a not-for-profit organisation whose stated mission is to enable "transparent, trustworthy connections between researchers and their contributions by providing a unique, persistent identifier". ORCID iDs are researcher-controlled. Not every author has one, and records only hold what researchers or trusted organisations add.

**ROR ID.** The Research Organization Registry is "a global, community-led registry of open persistent identifiers for research organizations". ROR says its data are CC0 and available via an open REST API and data dump. It was launched in 2019 by California Digital Library, Crossref and DataCite. ROR IDs look like `https://ror.org/033n9gh91`.

## The OpenAlex work object (fields EDUINTEL uses)

From the OpenAlex Works attributes documentation:

| Field | What it is (paraphrased from the docs) | Caveat |
|---|---|---|
| `id` | OpenAlex ID, e.g. `https://openalex.org/W2741809807` | Stable key for our records |
| `ids` | External IDs as URIs: `openalex`, `doi`, `mag`, `pmid`, `pmcid` | Keys absent when unknown |
| `doi` | The work's canonical DOI. When several exist (preprint and published), a Crossref DOI is preferred, the published version over the preprint | The `doi:` filter also matches DOIs of other locations |
| `type` | One type per work, e.g. `article`, `preprint`, `dataset`, `paratext` | Reviews are typed `review` |
| `abstract_inverted_index` | Abstract as word → positions. OpenAlex "does not ship plaintext abstracts for legal reasons" | Reconstructed text is third-party copyrighted text |
| `authorships` | List of authorship objects. List endpoints show the first 100; the single-work endpoint shows all | `is_authors_truncated` flags truncation |
| `primary_location` | The copy closest to the version of record, with its `source` (journal) | Source lists can filter by external journal lists |
| `primary_topic` / `topics` | Up to three topics, best first, each with a `score` and subfield/field/domain | `score` is a calibrated probability that the topic is the main one |
| `keywords` | Short phrases with a model confidence `score` | Not sorted by score |
| `study_designs` | Automated tags (RCT, Clinical Trial, Observational Study, Case Report, Systematic Review, Meta-Analysis, Study Protocol) | Automated and coarse; see `docs/academic-datasets.md` |
| `cited_by_count` | Number of citing works matched by OpenAlex | Changes daily; attention, not validity |
| `is_retracted` | True if Retraction Watch, Crossref or PubMed records a retraction, or the title starts "Retracted" | See `source-evaluation.md` |
| `is_pulled`, `pull_notice_works` | Retracted, withdrawn or removed works and their notices | Pulled works are hidden from lists unless `include_pulled=true` |

**Authorship object.** OpenAlex documents an authorship as the join between a work and one author. It records the raw name as printed, `author_position`, `is_corresponding`, the listed `institutions` (ROR-backed) and CRediT roles where stated. A live record checked on 2026-12-03 (Zawacki-Richter et al. 2019, W2981863007) contained `author_position`, `author` (with `orcid`), `institutions` (with `ror` and `country_code`), `countries`, `is_corresponding`, `raw_author_name`, `raw_affiliation_strings`, `raw_orcid` and `affiliations`. Each raw affiliation string is matched to one or more ROR-backed institutions. The match can be wrong or missing, so `raw_affiliation_strings` is the audit trail.

**Topics hierarchy.** Topics roll up to subfield, field and domain. In the same live record, the primary topic was `T14414` "Artificial Intelligence in Education" (score 0.993), in subfield 3304 "Education", field "Social Sciences". These are the IDs our acquisition queries use (`docs/academic-datasets.md`, OA-2 and OA-5).

## ERIC equivalents

ERIC records have no `doi` field. DOIs appear only inside `url` (72.5% of a 200-record sample). ERIC offers `peerreviewed`, `publicationtype`, `educationlevel` and Thesaurus descriptors (`subject`), but no ORCID or ROR. All per `docs/academic-datasets.md`.

## How this applies to EDUINTEL

- Primary key: the OpenAlex `id`. Join key across sources: the normalised DOI (`pipeline/acquisition/`, de-duplication step). Records without a DOI fall back to title + year matching (see `../methodology-expert/duplicate-detection.md`).
- Geography and institution facets must come from `authorships[].institutions[].country_code` and be labelled "as reported in affiliations", with the raw string available. A ROR match is not ground truth.
- Topic facets must keep the `score`. Showing only the label hides low-confidence assignments. Second and third topics often score near 0 and should not be counted as topics of the work.
- `study_designs` from OpenAlex may be shown as an external, automated tag, never as our design label, and never merged into our gold annotations.
- Store `cited_by_count` with the snapshot date (`retrieved_at`) and never sort the default view by it without a retraction check.

## Sources

- DOI Foundation, What is a DOI?: https://www.doi.org/the-identifier/what-is-a-doi/ · DOI Handbook: https://www.doi.org/doi-handbook/html/index.html (search excerpts via Firecrawl)
- ORCID, About ORCID: https://info.orcid.org/what-is-orcid/ (via Firecrawl; the mission wording is from the page description)
- ROR, About: https://ror.org/about/ and home page https://ror.org/ (search excerpts via Firecrawl)
- OpenAlex Works attributes: https://help.openalex.org/data/works/attributes/ · Authorships: https://help.openalex.org/data/authorships/ (via Firecrawl; help.openalex.org is not reachable by curl here)
- Live record: https://api.openalex.org/works/doi:10.1186/s41239-019-0171-0 (fetched 2026-12-03)
- Project data: `docs/academic-datasets.md`

Verified: 2026-12-03
