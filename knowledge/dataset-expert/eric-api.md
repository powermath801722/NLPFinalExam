# ERIC API (api.ies.ed.gov/eric): parameters, fields, terms

Verified: 2026-12-03 (OpenAPI spec read with curl; two live calls)

## Endpoint and parameters

The ERIC API is described by an OpenAPI spec at `https://eric.ed.gov/api/eric-api.yaml`, which is rendered at `https://eric.ed.gov/?api`. It has one GET endpoint, `https://api.ies.ed.gov/eric/`, with these parameters:

| Parameter | Behaviour (per spec) |
|---|---|
| `search` | Query string. Unless it is prefixed with a field name, it searches the **core fields** `title`, `author`, `source`, `subject` and `description`. |
| `format` | `xml` (default), `json` or `csv`. |
| `start` | Starting record number, for pagination. Omitted means the first record. |
| `rows` | Default **20**, maximum **2000** ("a number between 1 and 2000"). |
| `fields` | Comma-separated list of fields to return. If omitted, the "frequently used fields" are returned, and not every record has every field. |

**Search syntax (from the spec):**

- Field searches use `field:value`, for example `peerreviewed:T` or `author:"Creamer, Don"`.
- **For a phrase across core fields, the spec says to join the words with `AND`** (`Blended AND Learning`). Quotes are fine inside a field search (`title:"Blended Learning"`).
- Only the year is searchable for dates (`publicationdateyear`).
- The earlier research found that `publicationdateyear:[2015 TO 2026]` range syntax works in practice. That syntax is not described in the spec.

## Field names (from the spec)

All field names in the spec's field tables:

`abstractor, audience, author, authorxlink, description, e_datemodified, e_fulltextauth, e_yearadded, educationlevel, id, identifiersgeo, identifierslaw, identifierstest, iescited, iesfunded, iesgrantcontractnum, iesgrantcontractnumxlink, ieslinkdatasource, ieslinkpublication, ieslinkwwcreviewguide, ieswwcreviewed, institution, isbn, issn, language, peerreviewed, publicationdateyear, publicationtype, publisher, source, sourceid, sponsor, subject, title, url`

Fields that matter most for EDUINTEL:

- **`peerreviewed`:** `T` or `F`. The flag displays on all peer-reviewed journal records. Coverage for non-journal records depends on dates: back to 2002 for IES products and to 2013 for grantee submissions.
- **`publicationtype`:** the format and content type, up to three values. Every journal article has "Journal Articles". This field is **not** study design.
- **`educationlevel`:** populated only when the content specifies an education level.
- **`subject`:** **ERIC Thesaurus descriptors**, assigned to every record. There is no field called "descriptors".
- **`abstractor`:** "As Provided" means the abstract was supplied by the publisher or author; "ERIC" means it was written by ERIC staff.
- **`e_fulltextauth`:** `1` means ERIC may display the full text, at `https://files.eric.ed.gov/fulltext/<id>.pdf`.
- **`publicationdateyear`:** always shows a year. If no date is available, the year of processing is used.
- **There is no DOI field.** DOIs appear inside `url` (`http://dx.doi.org/...`). The funded flag is spelled `iesfunded`, not `ies_funded`.

## Live checks (2026-12-03)

**Call 1.**

```
search=title:"intelligent tutoring" AND peerreviewed:T AND publicationdateyear:2024
&format=json&rows=2&start=0
&fields=id,title,peerreviewed,publicationtype,educationlevel,subject,abstractor,url,publicationdateyear
```

- `numFound` 17, `numFoundExact: true`.
- First record: `EJ1430124`, `peerreviewed: "T"`, `publicationtype: ["Journal Articles", "Information Analyses"]`, `abstractor: "As Provided"`, `url: http://dx.doi.org/10.1007/s10639-023-12245-y`.
- **`educationlevel` was requested but absent** on both records. Fields with no value are omitted, not returned as null.

**Call 2.** `subject:"Intelligent Tutoring Systems" AND educationlevel:"Higher Education"` with `rows=1&start=5` and no `fields`:

- `numFound` 653 and `start` 5, so paging behaved as documented.
- The default field set was `id, title, author, description, subject, publicationtype, publicationdateyear, language, issn, publisher, peerreviewed`.

Responses were kept outside the repo.

## Rate limits

**No rate limit is documented** in the spec or the FAQ pages read. Treat it as unknown: send requests serially at about 1 per second and back off on 429/5xx.

## Terms of use and copyright

- **FAQ:** "IES also makes the ERIC metadata available to the public"; the API offers "ERIC's freely available metadata". No membership or registration is required.
- **Copyright Policy:** authors or publishers retain copyright to the indexed works. ERIC "does not retain copyright to the works indexed" and cannot grant permission to use them. Works authored by the U.S. government are public domain; works by government contractors "are not necessarily".
- **The spec's `license` block points only to that Copyright Policy.** No formal open licence for the metadata (such as CC0) was found.

## How this applies to EDUINTEL

- **`pipeline/acquisition/eric.py`:**
  - use `format=json`, `rows=2000`, and an explicit `fields=` list that includes `abstractor`, `educationlevel`, `subject`, `peerreviewed`, `publicationtype`, `url`, `e_fulltextauth` and `ieswwcreviewed`;
  - page with `start` in steps of 2000;
  - record `numFound` per query in the manifest.
- **Parsing:** treat missing keys as "unknown", not "false". Parse DOIs out of `url` only when it contains `doi.org/10.`. HTML-unescape titles and abstracts.
- **ERIC-only enrichments:** map `peerreviewed` to `peer_reviewed` and `subject` to `descriptors`. Keep `publicationtype` verbatim and do not treat it as study design.
- **Abstract provenance:** map `abstractor` to `abstract_provenance`. "As Provided" abstracts are publisher or author text and fall under the conservative display policy in `data-licensing-summary.md`.
- **Dates:** ERIC gives year-only dates, so set `date_precision = "year"`.

## Sources

- ERIC API OpenAPI spec: https://eric.ed.gov/api/eric-api.yaml (UI: https://eric.ed.gov/?api) (Verified: 2026-12-03)
- Live API: https://api.ies.ed.gov/eric/ (Verified: 2026-12-03)
- ERIC FAQ: https://eric.ed.gov/?faq (Verified: 2026-12-03)
- ERIC Copyright Policy: https://eric.ed.gov/?copyright (Verified: 2026-12-03)
