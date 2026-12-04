# EDUINTEL ethics review: Phase 1 (risk register)

**Author:** Ethics (`research-ethics`) · **Date:** 2026-12-04 · **Version:** Phase 1. The Phase 10 review will update this file against the built site.
**Scope:** licensing, privacy, misrepresentation, bias. Not legal advice. Policy detail is in [`docs/data-licensing.md`](../docs/data-licensing.md) and [`docs/privacy.md`](../docs/privacy.md); machine-readable notes in `data/metadata/licences.json`.

## 1. Phase 1 position

| Item | Status |
|---|---|
| Abstract policy (rights-tiered, segregated storage, 100-word display budget for restricted records) | Proposed; **needs project lead confirmation** including the residual risk of full abstracts in a public repo |
| Licence for code and derived data (MIT / CC BY 4.0) | Recommended; **project lead's choice**, not yet made |
| Takedown contact (GitHub issues) | Proposed; whether Issues are enabled is `[UNVERIFIED]` |
| OpenAlex terms re-fetch on 2026-12-04 | **Blocked** (hosts not resolvable in this session); relies on 2026-12-03 verification |
| ERIC copyright and FAQ pages | Fetched and read 2026-12-04 |
| Nothing is built yet | No control below is verified as working in running software |

## 2. Risk register

Likelihood and impact are Ethics' qualitative judgement (L/M/H), not measurements. "Phase 10 check" is the check Ethics will run before launch.

### 2.1 Licensing and attribution

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| L1 | Public repo and site redistribute third-party abstracts in bulk (publisher or author copyright; CC0 does not clear it) | M / H | Rights-tiered decision; abstracts segregated in `data/raw/abstracts-*.json` with a notice; restricted abstracts reach `site/` only as excerpts within 100 words per record; no downloads with abstracts; takedown process | Unit test walks `site/` and fails on any restricted abstract field or 25-word run; `grep` of `site/` for `abstract_text`; lead's sign-off recorded |
| L2 | Wrong or missing work-level licence puts a restricted abstract in the open tier | M / M | Tier is `open` only for CC0, CC BY, public domain; unknown means restricted; Curator lists observed licence strings | Spot-check 20 open-tier records against publisher pages (sample size is our choice); report mismatches |
| L3 | Git history keeps removed abstracts after a takedown | H / M | Segregated file makes removal and a history rewrite one operation; `takedowns.json` blocks re-adding; lead decides on a rewrite | Dry run: add a fixture id to `takedowns.json`, build, confirm it is absent from `site/` and the build fails if forced in |
| L4 | Missing or inconsistent attribution on a record card | M / M | Exact template in `docs/data-licensing.md` §2.5; strings from `licences.json` | Browser test: every record card contains a source link, `©` notice and retrieval date; footer and Resources page carry the attribution strings |
| L5 | Project code and derived data have no licence, so reuse terms are unclear | H / L | Lead chooses; recommend MIT and CC BY 4.0, third-party text excluded | `LICENSE`, `LICENSE-DATA` and README section exist, or the lead's decision is recorded |
| L6 | ERIC terms misread: no formal metadata licence was found, and abstracts are mostly publisher or author text | M / M | Treat ERIC abstracts as restricted; acknowledge ERIC; no claim of an ERIC licence | Re-read ERIC copyright and FAQ pages; confirm no site text says "ERIC licence" |
| L7 | Platform notice (GitHub or Netlify) affects the whole project | L / H | Fast hide-first takedown; minimal restricted text on the site | Confirm the takedown contact works and the `takedown` label exists |
| L8 | Terms or licences change after 2026-12-04 | M / M | Dated verification in `licences.json`; re-verify before launch | Re-fetch OpenAlex pages once reachable; update dates |

### 2.2 Privacy

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| P1 | Pasted text leaves the browser (a `fetch`, a logging or analytics script, an error report) | L / H | Browser-only design; no server endpoint; no analytics on the site; CSP `connect-src`; no persistence by default | Playwright canary test; code review for `fetch`, XHR, `sendBeacon`, WebSocket, forms; storage empty after run |
| P2 | CSP is too loose or breaks Pyodide, so the team weakens it | M / M | Report-Only first; test with Pyodide 314.0.8; keep jsDelivr only until self-hosted | Zero violations on `/analyze`; header visible in a headless run; no `connect-src *` |
| P3 | Third-party script or font creeps into a shared template | M / H | No third-party assets except pinned Pyodide on the analyser | `grep` of `site/**/*.html` and CSS for external URLs; review `netlify.toml` |
| P4 | Author names become a profile, ranking or per-author count | M / H | ADR-0005: author names only in citations; author search returns records only; downloads exclude author names; no per-author fields | Schema and unit test: no author aggregate fields in `site/data/`; UI review for any author link, count or sort |
| P5 | NER-extracted person names indexed, or participants re-identified | L / M | No person index; abstracts processed only for the defined entity types | Entity JSON has no `PERSON`-label lists; review |
| P6 | ORCID and author ids committed without need | M / L | Curator drops them from the snapshot | Grep snapshot for `orcid` |
| P7 | Hosts (Netlify, jsDelivr) see IP addresses | H / L | Disclosed in the notice; self-hosting Pyodide is an option | Privacy page wording checked against the hosts' current policies (not yet fetched) |
| P8 | Secrets in the repo or `site/` | L / H | Keys only from the environment; manifest records `api_key_used` only | Secrets scan; `grep -ri "api_key=" data/ site/` returns nothing |

### 2.3 Misrepresentation

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| M1 | VADER tone read as "this works" | H / H | Label "evaluative tone (exploratory)"; no good/bad colour; VADER built for social media (Hutto & Gilbert 2014) | Scan UI copy and chart colours; no sentiment-to-effectiveness wording |
| M2 | Counts read as evidence ("research shows") | H / H | Wording rule "N records in this corpus mention X"; global banner R1; evidence profile | Grep `site/` copy for "shows", "proves", "improves", "works"; banner on every page |
| M3 | Empty gap-matrix cell read as a proven gap | H / H | Label "potential gap in this corpus, requires human verification"; coverage caveats; seeded sample stated | Check caption on every matrix view |
| M4 | Co-occurrence or a dependency relation read as causation | M / H | Caption "mentioned together, not that one affects the other"; click-through to source sentences | Caption present on graph and table views |
| M5 | PRISMA-style diagram read as a systematic review | M / M | Statement "not a PRISMA-compliant systematic review" beside the diagram | Statement present |
| M6 | Citation counts read as validity; retracted work cited | M / M | Counts "as of snapshot"; retracted works excluded and counted in a panel | Retracted panel and count agree with the manifest |
| M7 | Label errors shown as fact; flags read as accusations against authors | H / M | Cue spans, rule id, confidence; "AI-assisted reference labels, not human gold"; per-label accuracy from `site/data/evaluation.json` or "not yet evaluated"; flags worded about text features; "Report a misclassification" link | Each label has cues and a report link; evaluation numbers trace to `evaluation.json` |
| M8 | Excerpts mislead (a fragment judged as the paper) | M / M | "Not the full text" label; design and hedge badges next to the excerpt; link to source | Review of record card |
| M9 | Seeded sample presented as the whole field | M / M | State "seeded sample of indexed literature, not a census" (ADR-0003); report real counts | Sampling statement on Methods and About pages; counts from the manifest |

### 2.4 Bias in coverage

| ID | Risk | L / I | Mitigation | Phase 10 check |
|---|---|---|---|---|
| B1 | English-only inclusion; conclusions about "the field" are about the English-language indexed field | H / M | Limitation statement on About and Methods | Statement present |
| B2 | OpenAlex and ERIC coverage skew (Global North, publisher abstract deposit; ERIC is a U.S. service) | H / M | "As reported in affiliations"; per-source and per-year coverage report shown | `coverage_report.json` rendered; caveats beside geography views |
| B3 | Open-tier abstracts (and so full-text display) skew to open-access, better-resourced venues | H / L | Disclose that display tier is by licence, not quality; tier is never used as a quality signal | Tier not used in any ranking or colour |
| B4 | Lexicon and NER bias (Anglophone academic hedging lexicons; VADER; uneven country and institution recognition) | M / M | Never read tone or hedging differences as differences in rigour; curated global country patterns; report per-class evaluation | Limitation statement; country pattern coverage check by Syntax |
| B5 | Topic framing bias (equity, privacy and bias vocabularies under-retrieved) | M / M | Per-dimension retrieval counts and known-item recall | Counts reported in the dataset report |
| B6 | Publication and sampling bias (positive results over-represented; floor-free sample, partial 2026) | H / M | State it; mark 2026 as partial | Methods page wording |

## 3. Blocking items before any public launch

1. Project lead confirms or rejects the abstract policy in `docs/data-licensing.md` §2.4, including the repository residual risk.
2. Project lead chooses the code and data licences and the takedown contact.
3. CSP verified in a headless browser; canary test passing.
4. Re-verify OpenAlex terms when `help.openalex.org` is reachable.

## 4. Verification record for this phase

| Check | Result |
|---|---|
| ERIC copyright page (`https://eric.ed.gov/?copyright`) | Fetched 2026-12-04 |
| ERIC FAQ (`https://eric.ed.gov/?faq`) | Fetched 2026-12-04; "Changing or Removing Records" body not shown |
| OpenAlex licences and Works attributes pages | Fetch failed 2026-12-04 (host not resolvable); web search excerpts corroborate; project docs verified 2026-12-03 |
| 17 U.S.C. § 107 | Fetch failed 2026-12-04; `[UNVERIFIED today]` |
| `data/metadata/licences.json` parses | Run: see handoff report |

## 5. Sources

- `docs/data-licensing.md`, `docs/privacy.md` (this phase).
- `docs/ethics-and-responsible-research.md` §2.1 to §2.9; `docs/academic-datasets.md` §2.2, §2.3, §4.6; ADR-0001, ADR-0003, ADR-0005.
- `knowledge/research-ethics/` (copyright, takedown, GDPR, browser CSP, misrepresentation, bias notes), verified 2026-12-03.
- [ERIC Copyright Policy](https://eric.ed.gov/?copyright), [ERIC FAQ](https://eric.ed.gov/?faq). Verified: 2026-12-04
