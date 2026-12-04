# Provenance and reproducibility: manifests, hashes, query IDs, PROV-O, FAIR

Verified: 2026-12-03 (W3C PROV-O and GO FAIR read via Firecrawl; Wilkinson et al. 2016 metadata checked via the Crossref API)

## Why a snapshot, not a query

**Live API results are not reproducible:**

- OpenAlex counts drifted between calls in our earlier measurements.
- OpenAlex says a search that hits its 5 s limit returns `timed_out: true` and "can give a different count each time".
- OpenAlex updates its data nightly.
- Pulled works have been hidden by default since 19 Nov 2026.

The reproducible artefact is therefore the **dated snapshot committed to `data/raw/`** plus a manifest that lets anyone see exactly how it was made. The Netlify build reads only the snapshot.

## Manifest fields (recommended)

`data/metadata/manifest.json`, one entry per query:

| Field | Example / note |
|---|---|
| `query_id` | `oa-core-v1`, `eric-v1`. Bump the version on any change to terms or filters. |
| `request_template` | Exact URL or parameters, **with `api_key` removed**. |
| `oql` | OpenAlex `meta.x_query.oql`: the query the server says it ran. |
| `retrieved_at_start` / `retrieved_at_end` | UTC ISO 8601 (`2026-12-03T21:57:00Z`). |
| `reported_total` | `meta.count` / `numFound` / `total-results` at retrieval time. |
| `records_retrieved`, `pages` | Counts actually saved. |
| `include_pulled` | OpenAlex setting used (affects retracted works). |
| `timed_out_pages` | Must be 0; otherwise the pull failed. |
| `http_status_counts` | `{"200": 55, "429": 2}`. |
| `raw_page_sha256` | One hash per raw page file. |
| `snapshot_sha256` | Hash of the canonical snapshot file (see the pipeline-engineer note on deterministic JSON). |
| `tool_versions` | Python, `requests`/`httpx`, script git commit. |
| `source_terms` | Licence or attribution line per source. |

## Hashes

- **What to hash:** use SHA-256 over the **exact bytes written**. Python's `hashlib.file_digest(f, "sha256")` (Python 3.11+) does this for files.
- **Canonical serialisation first:** sorted keys, fixed separators, UTF-8. Otherwise the same records can produce different bytes and different hashes.
- **What the hashes answer:**
  - Is this the snapshot the manifest describes? Compare `snapshot_sha256`.
  - Did the build read the same input? `corpus_sha256` in `site/data/build_info.json` (and in every file's `provenance`) must equal the manifest's `snapshot_sha256` (ADR-0001).

## W3C PROV-O in brief

PROV-O, *The PROV Ontology*, is a **W3C Recommendation of 30 April 2013**. Its terms are grouped into Starting Point, Expanded and Qualified categories. The Starting Point terms are enough for EDUINTEL:

- **Three classes:**
  - `prov:Entity`: a "physical, digital, conceptual, or other kind of thing with some fixed aspects";
  - `prov:Activity`: something that "occurs over a period of time and acts upon or with entities";
  - `prov:Agent`: something that bears responsibility for an activity or entity.
- **Properties:** `prov:used`, `prov:wasGeneratedBy`, `prov:wasDerivedFrom`, `prov:wasAttributedTo`, `prov:wasAssociatedWith`, `prov:actedOnBehalfOf`, `prov:wasInformedBy`, `prov:startedAtTime`, `prov:endedAtTime`.

Mapping to EDUINTEL (we use plain JSON, not RDF; the vocabulary only guides the field names):

- **Entities:** raw API page, snapshot file, `site/data/*.json`.
- **Activities:** `acquire:oa-core-v1` (a developer-run script), `build` (Netlify).
- **Agents:** the developer running the pull, the Netlify build, OpenAlex/ERIC as the sources the data is attributed to.
- **Relations:**
  - snapshot `wasGeneratedBy` acquire;
  - acquire `used` OpenAlex API;
  - acquire `startedAtTime`/`endedAtTime`;
  - `site/data/records.json` `wasDerivedFrom` snapshot.

## FAIR Guiding Principles

Wilkinson MD et al. (2016), "The FAIR Guiding Principles for scientific data management and stewardship", *Scientific Data* 3:160018, doi:10.1038/sdata.2016.18, published 15 Mar 2016. This was checked via the Crossref API: 53 authors, article licensed CC BY 4.0. GO FAIR lists the 15 principles:

- **Findable:**
  - F1 globally unique, persistent identifiers;
  - F2 rich metadata;
  - F3 metadata include the identifier of the data;
  - F4 registered or indexed in a searchable resource.
- **Accessible:**
  - A1 retrievable by identifier over a standard protocol (A1.1 open and free; A1.2 allows authentication where needed);
  - A2 metadata stay accessible even when the data are not.
- **Interoperable:**
  - I1 a formal, shared language for knowledge representation;
  - I2 FAIR vocabularies;
  - I3 qualified references to other (meta)data.
- **Reusable:**
  - R1 richly described;
  - R1.1 a clear usage licence;
  - R1.2 **detailed provenance**;
  - R1.3 domain community standards.

`https://www.go-fair.org/fair-principles/` now redirects to `https://www.gofair.foundation/fair-principles`.

## How this applies to EDUINTEL

- **F1/F3:** every record carries a DOI and/or OpenAlex W-ID or ERIC EJ/ED number, plus a stable EDUINTEL ID derived from them.
- **A2:** metadata stay published even where abstract text is withheld for copyright reasons.
- **R1.1:** state EDUINTEL's own licence for its code and derived data, *separately* from third-party abstract rights.
- **R1.2:** the manifest above, plus `build_info` (pipeline version, snapshot date, corpus hash) in `site/data/`.
- **Pipeline:**
  - `pipeline/acquisition/` writes the manifest;
  - `pipeline/build.py` refuses to run if the snapshot hash does not match;
  - `reports/dataset-report.md` reports actual counts from the manifest, never estimates.

## Sources

- W3C, PROV-O: The PROV Ontology (Recommendation, 30 April 2013): https://www.w3.org/TR/prov-o/ (Verified: 2026-12-03)
- GO FAIR Foundation, FAIR Principles: https://www.gofair.foundation/fair-principles (redirect target of https://www.go-fair.org/fair-principles/) (Verified: 2026-12-03)
- Wilkinson MD, et al. (2016). *Scientific Data* 3:160018. https://doi.org/10.1038/sdata.2016.18 (metadata via https://api.crossref.org/works/10.1038/sdata.2016.18) (Verified: 2026-12-03)
- OpenAlex, Search (timed_out behaviour): https://help.openalex.org/api/searching/ (Verified: 2026-12-03)
- Python, hashlib.file_digest: https://docs.python.org/3/library/hashlib.html (Verified: 2026-12-03)
