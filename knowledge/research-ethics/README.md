# Knowledge base: `research-ethics` (Ethics, Responsible Research Expert)

Reference notes for licensing, attribution, privacy, bias and research integrity in EDUINTEL. All notes were verified against their sources on **2026-12-03**. They extend `docs/ethics-and-responsible-research.md`. Nothing here is legal advice.

| Note | One line |
|---|---|
| [copyright-licensing-abstracts-vs-metadata.md](copyright-licensing-abstracts-vs-metadata.md) | The CC0 legal code summarised (incl. §4(c) third-party rights), why metadata is reusable but abstracts are third-party copyright, and the display policy. |
| [attribution-and-dataset-provenance.md](attribution-and-dataset-provenance.md) | Crediting authors, data sources (S2 attribution is required) and software; per-record provenance fields; FAIR R1.2 and PROV-O. |
| [gdpr-basics.md](gdpr-basics.md) | Art. 4(1) personal data, Art. 5 principles, Art. 25 by design/default, Art. 89 research safeguards, mapped to EDUINTEL measures. |
| [privacy-by-design-browser-csp.md](privacy-by-design-browser-csp.md) | Browser-only processing rules and a CSP draft (`connect-src`, `worker-src`, `'wasm-unsafe-eval'`), to be tested Report-Only first. |
| [dashboard-misrepresentation-risks.md](dashboard-misrepresentation-risks.md) | Catalogue of ways a dashboard misleads (counting as evidence, hidden retractions …) and structural safeguards. |
| [classification-errors-and-explainability.md](classification-errors-and-explainability.md) | Communicating classifier errors (metrics, abstention, redress) and explaining every label down to text. |
| [bias-and-fairness.md](bias-and-fairness.md) | Index coverage and English-language bias, NER name bias, with verified studies only and measurement plans. |
| [ethics-frameworks-fair-unesco-acm.md](ethics-frameworks-fair-unesco-acm.md) | FAIR (2016), UNESCO Recommendation on the Ethics of AI (2021) and ACM Code (2018), mapped to concrete artefacts. |
| [takedown-notice-policy.md](takedown-notice-policy.md) | Notice-and-correction pattern using the 17 U.S.C. § 512(c)(3) checklist, persisted through snapshots. |

## Changes since `docs/ethics-and-responsible-research.md`

- **Retracted works disappear from default OpenAlex queries.** Since 19 Nov 2026, OpenAlex hides pulled works, including retracted ones, so they must be queried explicitly before they can be listed.
- **New bias source.** Simard et al. (2025, *QSS*) adds OpenAlex-specific evidence on linguistic and geographic coverage.
- **UNESCO full-text link changed.** The overview page now links the full text as `pf0000381137`.
