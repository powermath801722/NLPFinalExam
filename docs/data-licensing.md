# EDUINTEL: Data licensing, abstract policy and attribution

**Status:** Phase 1 policy, written by Ethics on 2026-12-04. It is a design stance for a course project, **not legal advice**. Where it says "decision", the project lead must confirm it (see §4.6). Nothing here is certified as lawful in any jurisdiction.

## 1. Research question

EDUINTEL will commit a dated snapshot of about 3,000 OpenAlex and about 1,000 ERIC records to a **public** GitHub repository and publish a **public** Netlify site. The Netlify build needs the full abstracts for NLP. What may EDUINTEL store, commit, display and let people download, under what attribution, and how are requests to remove material handled?

## 2. Detailed findings

### 2.1 Per-source licence table

Status tags: `[VERIFIED]` = page read on the stated date; `[UNVERIFIED]` = could not be read or confirmed.

| Source / field | What the source says | Rights tier | Status |
|---|---|---|---|
| **OpenAlex metadata** (titles, ids, DOIs, years, venues, authorship lists, institutions, topics, counts) | OpenAlex data is released under CC0. See [OpenAlex licences](https://help.openalex.org/data/licenses/). | `metadata`: reusable, including redistribution | `[VERIFIED]` 2026-12-03 (`docs/academic-datasets.md` §2.3; `knowledge/research-ethics/copyright-licensing-abstracts-vs-metadata.md`). Re-fetch on 2026-12-04 **failed**: `help.openalex.org` and `openalex.org` do not resolve in this session's network. A 2026-12-04 web search returned results that corroborate CC0 and the "legal reasons" statement, but those were search excerpts, not the pages. |
| **OpenAlex abstracts** (reconstructed from `abstract_inverted_index`) | OpenAlex "does not ship plaintext abstracts for legal reasons" ([Works attributes](https://help.openalex.org/data/works/attributes/)). CC0 is OpenAlex's own waiver; CC0 §4(c) says the affirmer disclaims responsibility for clearing other persons' rights ([CC0 1.0 legal code](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en)). | `abstract_text`: third-party text; copyright normally stays with the author or publisher | `[VERIFIED]` 2026-12-03 (same notes). 2026-12-04 re-fetch blocked; web search corroborates. Whether a given abstract is lawfully reusable depends on the work's own licence. |
| **OpenAlex work-level licence** (`primary_location.license`) | Reported per work; 126 of 200 sampled works (63.0%) had a non-null value on 2026-12-03 (`docs/academic-datasets.md` §2.2). It is the licence of the publication version, **not** a licence for our copy of an abstract. | Decides whether an abstract is in the "open" tier (§2.3) | `[VERIFIED]` as a field and rate on 2026-12-03 (measurement, n=200). The exact set of string values (for example `cc-by`) is `[UNVERIFIED]`: Curator must list the values actually observed in the snapshot. |
| **ERIC metadata** (id, title, authors, source, year, subjects) | The ERIC FAQ calls the metadata "freely available" and says IES makes it available to the public and to third parties ([ERIC FAQ](https://eric.ed.gov/?faq)). | `metadata`: reuse appears intended; **no explicit licence was found** | `[VERIFIED]` 2026-12-04 (FAQ fetched). The absence of a formal licence is itself `[UNVERIFIED]` as a legal position: treat as "freely available, terms not formalised". |
| **ERIC abstracts** (`description`) | Copyright Policy: authors or publishers keep copyright; ERIC "cannot grant permission to use indexed works under copyright protection"; use beyond fair use needs the copyright owner's written permission; U.S.-government-authored works may be public domain, contractor works are not automatically ([ERIC copyright](https://eric.ed.gov/?copyright)). | `abstract_text`: third-party text. 98.5% of 200 sampled ERIC abstracts were `abstractor = "As Provided"` (publisher/author text), measured 2026-12-03 | `[VERIFIED]` 2026-12-04 (page fetched). The page describes no reuse-request process, so permission requests go to the rights holder, not ERIC. |
| **EDUINTEL derived data** (labels, cue spans, counts, topics, scores) | Our own output. | `derived` | Licence in §2.6. |
| **Crossref, Semantic Scholar, arXiv, PubMed** | Not used in the V1 corpus (ADR-0003). | n/a | If added, update `data/metadata/licences.json` first. |

### 2.2 What fair use and research norms do and do not give us

- **Text mining vs republishing.** Analysing abstracts for research (counting, tagging, topic modelling) is a different act from republishing them. I4OA's summary says text mining of abstracts is permitted in academic use under copyright directives, but republishing is not permitted unless the original licence allows it (`knowledge/research-ethics/copyright-licensing-abstracts-vs-metadata.md`, I4OA FAQ, verified 2026-12-03). That page was not re-fetched on 2026-12-04.
- **Fair use is a defence, not a permission.** ERIC itself points to "fair use" as the boundary of reuse without written permission ([ERIC copyright](https://eric.ed.gov/?copyright), 2026-12-04). U.S. fair use is decided case by case on the statutory factors in 17 U.S.C. § 107 (purpose and character, nature of the work, amount used, market effect). `[UNVERIFIED today]`: § 107 could not be fetched on 2026-12-04 (`law.cornell.edu` does not resolve here). Other jurisdictions (the EU text-and-data-mining exceptions, the UK, and so on) differ. A project cannot "be fair use" by declaring it.
- **Practical reading** `[RECOMMENDATION]`: factors that help us are a non-commercial, scholarly, transformative purpose (a map with derived labels), short displayed amounts, attribution, and a link to the source. Factors that hurt us are republishing the **whole** abstract of **thousands** of works in a machine-readable bulk file, because that can substitute for the source. This is why the decision below limits what leaves the repository's controlled path.
- **GitHub and Netlify** can act on copyright notices. A takedown against the repository would affect the whole project, not one record. `[UNVERIFIED]` here: their current policies were not fetched.

### 2.3 The three options, weighed

| Option | Build/NLP | Repo exposure | Site exposure | Verdict |
|---|---|---|---|---|
| **A. Commit and display full abstracts** (with a rights notice and takedown) | Full text available | About 4,000 third-party abstracts in a public, forkable, scrapable repo; git history keeps them after removal | Same, as JSON shards anyone can scrape | Highest risk. It is effectively a bulk abstract dataset, which CLAUDE.md §7 forbids us to provide. Not recommended. |
| **B. Commit and display only truncated abstracts** | The build sees only truncated text, so sentence tagging, hedging and design cues degrade for every record | Low | Low | Safest for rights, but it breaks the NLP: sentence-level analysis of truncated text is a different (and biased) corpus. Not recommended as the only option. |
| **C. Keep abstracts out of the repo** (private storage) | Netlify would need a private fetch at build time. That adds a secret, network access in `pipeline.build` (forbidden by CLAUDE.md §6) and breaks reproducibility for reviewers | None | Low | Cleanest legally, but conflicts with the fixed architecture and with reproducibility. Not chosen for V1; kept as **Plan B** (§2.5). |

### 2.4 Decision (rights-tiered, segregated storage)

`[RECOMMENDATION]`, to be confirmed by the project lead. It keeps the full abstracts the build needs, but limits what is **redistributed** and keeps the third-party text in one removable place.

1. **Classify each abstract** at acquisition into a rights tier. Curator writes `abstract_rights_tier` on every record.
   * `open`: the work-level licence reported by the source is CC0, CC BY, or public domain. (CC BY-SA, CC BY-NC and ND variants are **not** treated as open, to avoid share-alike, non-commercial and no-derivative questions.)
   * `restricted`: everything else, including every ERIC abstract with `abstractor = "As Provided"` and every record with no licence value. When unsure, `restricted`.
2. **Segregate storage.** Curator writes the abstract text of all records, both tiers, to a **separate file** `data/raw/abstracts-<snapshot-id>.json` (a map from record id to text plus `abstract_rights_tier`, `abstract_source` and the licence string). The main snapshot `data/raw/snapshot-YYYY-MM-DD.json` holds metadata only (CC0 / "freely available" tier) and references abstracts by id. A short `data/raw/NOTICE-third-party-abstracts.md` states that the abstract file is third-party text, not covered by the project licence, and is committed only as a build input. This lets the project lead remove, replace or move all third-party text in one operation (Plan B) without touching the metadata.
3. **The build reads both files** and runs NLP on the full text. This is the only reason the full abstracts are in the repo.
4. **What may reach `site/` (the public publish directory):**
   * `open` tier: the full abstract, with attribution and the licence shown.
   * `restricted` tier: **no full abstract**. The record card shows an **excerpt** and a link to the source. The **display budget** is at most **100 words of restricted abstract text per record across all files in `site/`**, made up of one excerpt (matched sentence or sentences first, otherwise the opening sentences, cut at a sentence boundary, ellipsis if cut) and any sentences quoted in views such as the conflict or evidence panels.
   * The 100-word figure is our own conservative choice (typical abstracts are longer, so the budget is under about half of most of them). It is **not** a legal safe harbour. `[RECOMMENDATION]`
   * Sentence offsets for restricted records are stored relative to the displayed excerpt, not the full abstract, so the shards cannot be used to rebuild the abstract.
5. **Pipeline enforces it.** `pipeline/build.py` fails if any `site/` file contains more than the budget for a `restricted` record, or an `abstract_text` / `abstract` field for one. A unit test in `tests/unit/` checks this against the fixture. (Owner: Pipeline; reviewer: Ethics.)
6. **Plan B, if the project lead does not accept the repository exposure in item 2.** Move `data/raw/abstracts-*.json` out of git (gitignored), keep only hashes, and either (a) build and deploy from a developer machine with `netlify deploy` after the lead's go-ahead, or (b) use a private repository for the data. Both change the "Netlify builds from the public repo" workflow, so they need Architect and Netlify input and a new ADR. We do not choose this now because it breaks reviewer reproducibility.

**Why not just option A?** It is simpler, but it publishes a machine-readable copy of thousands of abstracts, twice (repo and site), and the site copy is what a scraper would take. **Why not B?** It damages the analysis. The chosen design keeps the analysis whole and limits the **public display** of restricted text to short, attributed, linked excerpts.

**Honest residual risk (read this).** Committing `data/raw/abstracts-*.json` to a public repository is still a redistribution of third-party text in bulk. It is justified only as a non-commercial, scholarly build input, segregated, labelled, and removable on request. Removing a file in a later commit does **not** erase git history; erasing it requires a history rewrite and force-push, which the project lead must authorise. This risk is accepted only if the lead confirms it.

**Decided 2026-12-04 (lead decision 1, option c1; ADR-0007).** The abstracts file stays git-ignored and is never committed. The NLP build runs locally, and only the generated `site/data/` is committed. That is exactly what the public site serves: open-tier abstracts in full, and restricted ones as attributed excerpts of at most 100 words. Netlify runs `python -m pipeline.verify`, which refuses to publish if any excerpt exceeds the budget or any `abstract` field appears.

**Cumulative budget test (lead decision 9, decided 2026-12-04).** The repository test that caps restricted text across all of `site/data` uses a **20-word** shared-run window and does not count CC0 title metadata, identified by path. Result on the final build: 0 records over 100 words. For information only, not as a pass/fail rule: with an 8-word window, 350 records exceeded 100 words. Those 8-word matches include stock phrases shared by unrelated abstracts, excerpts of other records and titles (`reports/ethics-review.md`, Phase 10). The threshold was set after the 8-word version failed, and this sentence discloses that.

**Author data in the snapshot** (data minimisation, GDPR Art. 5(1)(c), `knowledge/research-ethics/gdpr-basics.md`): Curator should keep author display names and institution/country (ROR) as needed for citations and ADR-0005 institution counts, and **drop ORCID iDs and OpenAlex author ids** from the committed snapshot unless a feature needs them. `[RECOMMENDATION]`

### 2.5 Attribution format on record cards (exact template)

Every record card renders these three blocks. `{...}` are filled from the record; nothing else is invented. Text in quotation marks is literal.

```text
CITATION
{first_three_authors_as_in_source}{ et al. if more}. ({year}). {title}. {venue}. {doi_url_or_landing_url}

ABSTRACT BLOCK, restricted tier
Excerpt from the abstract (not the full text): "{excerpt}"
© the authors or publisher. Shown for scholarly analysis. See the source for terms.
Read the full abstract at the source: {doi_url_or_landing_url}

ABSTRACT BLOCK, open tier
Abstract: "{abstract}"
© the authors or publisher; licence reported by the source: {licence_label}. Source: {doi_url_or_landing_url}

SOURCE LINE
Source: {source_names}, record {source_ids}. Retrieved {retrieved_at_date}. Metadata CC0 (OpenAlex) / freely available (ERIC). Labels are EDUINTEL's own (NLTK, spaCy, rule-based), not the authors'.
Report a problem with this record: {issue_url_prefilled_with_record_id}
```

Rules:
* Author names appear **only** in the citation line, never as a link to a per-author page, count or ranking (ADR-0005).
* Quoted text is verbatim; never paraphrase inside quotation marks. Ellipsis marks cut text.
* If there is no DOI, use the landing page URL; if neither exists, the record is not displayed with abstract text.
* `{licence_label}` is the source-reported string (for example "CC BY"), never an inferred one.
* Site-wide footer and Resources page text come from `data/metadata/licences.json` (`attribution.*`).

### 2.6 "No bulk abstract export" rule

* **Nothing the site offers for download, and nothing generated for download, may contain `abstract_text`, a reconstructed abstract, or a run of consecutive sentences from one.** This covers CSV, JSON, Excel, BibTeX, RIS and any other format.
* **Downloads may contain:** record id, `source`, `source_id`, DOI, title, year, venue, query id, retrieval date, licence string, `abstract_rights_tier`, EDUINTEL's derived labels (dimension, design, claim role, hedge or causal-wording flags), counts and scores, and bag-of-terms counts without order.
* **Downloads must not contain:** ordered token or lemma sequences that would let someone rebuild text; author names (DOI is enough to look a record up); ORCID or author ids; any per-author aggregate.
* **The `site/data/` shards** are public files and count as downloads for this rule. The display budget in §2.4 item 4 applies to them.
* **Gold and benchmark sets** are published as ids plus labels, no text (`knowledge/research-ethics/copyright-licensing-abstracts-vs-metadata.md`, `docs/ethics-and-responsible-research.md` §2.10).
* **Test:** a unit test in `tests/unit/` walks `site/` and fails if a restricted abstract (or a run of 25 or more consecutive words from it) appears outside the display budget, or if a field named `abstract`/`abstract_text` appears for a restricted record.
* **Repository exception:** `data/raw/abstracts-*.json` is a build input, not a download. It is documented in §2.4 and carries its own notice.

### 2.7 Takedown and correction process

A summary of `knowledge/research-ethics/takedown-notice-policy.md` (a pattern, not a claim of DMCA safe-harbour status).

* **Contact:** open a GitHub issue at https://github.com/powermath801722/NLPFinalExam/issues using the label `takedown` (copyright), `privacy` (personal data) or `correction` (wrong label or metadata). The same link goes in the site footer, the About page and the README. `[UNVERIFIED]`: that Issues are enabled on the repository, and that the project lead wants this account's tracker as the public contact. The lead may add an email address; Ethics will not invent one.
* **Do not post sensitive details** in a public issue. Give the record id or URL, what is wrong, and your relationship to the work. If a private channel is needed, say so in the issue and the maintainers will arrange one.
* **Commitments** (team targets, to be agreed): acknowledge within 5 working days; for copyright and personal-data requests, **hide the text first, then investigate**; decide within 15 working days.
* **Actions:** remove the abstract text but keep the metadata and link; override or remove a label; correct metadata; remove the record entirely.
* **Persistence:** the record id and reason go in `data/metadata/takedowns.json` (no requester details). `pipeline/build.py` reads it and fails if a listed id appears in `site/`, so a refreshed snapshot cannot restore it. Upstream errors are also reported to OpenAlex or ERIC; their fixes arrive only with the next snapshot.
* **Git history:** removal from the working tree does not remove history. For a substantiated copyright request, the project lead decides whether to rewrite history.
* **Public log:** one line per action in `reports/ethics-review.md` or a changelog, without the requester's identity.

### 2.8 Licence for EDUINTEL's own code and derived data

`[RECOMMENDATION]`; **the licence is the project lead's choice**, and a course may impose its own rules. Until chosen, the repository has no licence file, which legally means "all rights reserved" by default (`[UNVERIFIED]` here as a general statement; GitHub's licensing guidance was not fetched).

| Material | Recommended licence | Why |
|---|---|---|
| Code (`pipeline/`, `nlp/`, `site/js`, `site/css`, `scripts/`, `tests/`) | **MIT** | Simple, permissive, widely understood. |
| EDUINTEL derived data (labels, counts, aggregates, `site/data/*.json` without third-party text) and documentation | **CC BY 4.0** | Reuse with credit, matching the project's own attribution practice. |
| Metadata copied from OpenAlex (CC0) | Stays CC0 | We cannot re-licence it; we only attribute it. |
| `data/raw/abstracts-*.json` and any displayed abstract text | **Not covered by any EDUINTEL licence**; rights stay with authors and publishers | We cannot license what we do not own. State this in the licence files. |
| ERIC metadata | Stays under ERIC's terms (freely available, no formal licence found) | Same reason. |

Add a `LICENSE` (MIT), `LICENSE-DATA` (CC BY 4.0) and a README section once the lead confirms. Ethics does not create them without that decision.

**Decided 2026-12-04.** The project lead approved this recommendation (`reports/lead-decisions.md`, item 2). `LICENSE` (MIT, code) and `LICENSE-DATA` (CC BY 4.0 for EDUINTEL's own data and documentation; abstract text explicitly excluded) are in the repository root.

## 3. Technical implications

* Curator must produce a metadata-only snapshot plus a separate abstracts file, with `abstract_rights_tier` on each record (§2.4).
* Pipeline must read both files, enforce the display budget, honour `takedowns.json`, and embed `data/metadata/licences.json` content into `site/data/` (for example in `build_info.json`), not retype it.
* Interface must render the §2.5 templates and the footer, and must never add a download that contains abstract text.
* The record schema needs `abstract_rights_tier`, `abstract_source`, `abstract_provenance` (ERIC `abstractor`) and `license` (source-reported). This extends `docs/academic-datasets.md` §4.4 and must go through Architect.

## 4. Implementation recommendations

1. **Curator** (`dataset-expert`): split abstracts into `data/raw/abstracts-<snapshot-id>.json`; classify tier; record the observed licence strings; drop ORCID and author ids; add `data/raw/NOTICE-third-party-abstracts.md`.
2. **Pipeline** (`pipeline-engineer`): enforce §2.4 item 5 and §2.6; read `data/metadata/takedowns.json`; embed attribution strings.
3. **Interface** (`frontend-engineer`): implement §2.5 exactly; footer and Resources page use `licences.json` strings.
4. **Architect** (`software-architect`): add the schema fields; consider an ADR for this decision (it refines CLAUDE.md §7 and `docs/academic-datasets.md` §4.6 option (b)).
5. **Project lead**: confirm or reject §2.4 (including the residual risk), choose the licences in §2.8, and say whether to add an email contact.
6. **Phase 10**: re-verify every `[UNVERIFIED]` here once `help.openalex.org`, `openalex.org`, `arxiv.org` and `law.cornell.edu` are reachable, and check what licence strings the snapshot really contains.

## 5. Limitations and uncertainties

* **Not legal advice.** No lawyer reviewed this. Copyright and fair-use outcomes depend on jurisdiction and facts.
* **OpenAlex pages could not be re-fetched on 2026-12-04** (hosts do not resolve in this session). OpenAlex facts rest on the 2026-12-03 verification recorded in the project docs and a corroborating web search.
* **The open-tier rule assumes the work's licence covers its abstract.** That is usually, but not always, true. A wrong `license` value in OpenAlex would put a restricted abstract in the open tier. Curator should spot-check a sample of open-tier records against publisher pages.
* **Work-level licence coverage is partial** (63.0% in a 200-record sample), so most records will be `restricted`; the open tier will be a minority and a biased one (open access, often better-resourced venues).
* **The 100-word budget and the 25-word test window are our own thresholds**, not legal rules.
* **Other jurisdictions** (EU TDM exceptions, database rights) are not analysed.
* **Excerpts change what a reader sees**: a reader may judge a paper from a fragment. Excerpts therefore carry the "not the full text" label and the context fields (design, hedges) next to them.

## 6. Sources

- [OpenAlex, Licences](https://help.openalex.org/data/licenses/): CC0 for OpenAlex data. Verified 2026-12-03 via project docs; fetch on 2026-12-04 failed (host not resolvable). `[UNVERIFIED today]`
- [OpenAlex, Works attributes](https://help.openalex.org/data/works/attributes/): "legal reasons" statement. Verified 2026-12-03 via project docs; corroborated by web search 2026-12-04 (excerpts only).
- [ERIC Copyright Policy](https://eric.ed.gov/?copyright): authors and publishers keep copyright; ERIC cannot grant permission; U.S.-government works may be public domain. Verified: 2026-12-04
- [ERIC FAQ](https://eric.ed.gov/?faq): metadata "freely available"; "Changing or Removing Records" heading (body not shown in the fetched page). Verified: 2026-12-04
- [CC0 1.0 Universal legal code](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en): §4(c) disclaimer of other persons' rights. Verified 2026-12-03 via `knowledge/research-ethics/copyright-licensing-abstracts-vs-metadata.md`; not re-fetched.
- [17 U.S.C. § 107](https://www.law.cornell.edu/uscode/text/17/107) and [§ 512](https://www.law.cornell.edu/uscode/text/17/512): fair use factors; notice elements. § 512 verified 2026-12-03 via `knowledge/research-ethics/takedown-notice-policy.md`; § 107 `[UNVERIFIED today]` (fetch failed).
- [I4OA](https://i4oa.org/): abstract copyright and text-mining statement. Verified 2026-12-03 via knowledge note; not re-fetched.
- Project: `docs/academic-datasets.md` §2.2, §2.3, §4.4, §4.6; `docs/ethics-and-responsible-research.md` §2.1, §2.4; ADR-0001, ADR-0003, ADR-0005; `knowledge/research-ethics/` (copyright, takedown, GDPR notes); `.claude/skills/research-ethics-licensing/abstract-display-policy.md`.

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| OpenAlex data is CC0 | `[VERIFIED]` 2026-12-03 | `docs/academic-datasets.md` §2.3; 2026-12-04 re-fetch blocked |
| OpenAlex does not ship plaintext abstracts "for legal reasons" | `[VERIFIED]` 2026-12-03 | same |
| CC0 does not clear other people's rights (§4(c)) | `[VERIFIED]` 2026-12-03 | knowledge note |
| ERIC authors/publishers keep copyright; ERIC cannot grant permission | `[VERIFIED]` 2026-12-04 | eric.ed.gov/?copyright |
| ERIC metadata is "freely available" | `[VERIFIED]` 2026-12-04 | eric.ed.gov/?faq |
| ERIC metadata has no formal open licence | `[UNVERIFIED]` | absence not proven |
| 63.0% of 200 sampled OpenAlex works had `primary_location.license` | `[MEASURED]` 2026-12-03, n=200 | `docs/academic-datasets.md` §2.2 |
| 98.5% of sampled ERIC abstracts were "As Provided" | `[MEASURED]` 2026-12-03 | `docs/academic-datasets.md` §2.3 |
| 17 U.S.C. § 107 factors | `[UNVERIFIED today]` | fetch failed |
| Rights-tiered, segregated storage; 100-word display budget; 25-word test window | `[RECOMMENDATION]` | this document |
| MIT for code, CC BY 4.0 for derived data | `[RECOMMENDATION]`; project lead's choice | this document |
| GitHub Issues as the takedown contact | `[RECOMMENDATION]`; Issues enabled `[UNVERIFIED]` | git remote only |
