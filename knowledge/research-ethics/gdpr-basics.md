# GDPR basics for EDUINTEL: Art. 4(1), Art. 5, Art. 25, Art. 89

Verified: 2026-12-03 (article texts read on gdpr-info.eu via Firecrawl; gdpr-info.eu is a third-party reproduction of Regulation (EU) 2016/679, and the authoritative text is on EUR-Lex). This is a high-level orientation, not legal advice.

## Art. 4(1): personal data

"'personal data' means any information relating to an identified or identifiable natural person ('data subject')". A person is identifiable "directly or indirectly, in particular by reference to an identifier such as a name, an identification number, location data, an online identifier" or other factors.

**Consequences for EDUINTEL:**

- **Author names, ORCIDs and affiliations are personal data,** even though they are published.
- **Pasted text may contain personal data** if it is processed by us. EDUINTEL avoids being in that position by never receiving the text (see `privacy-by-design-browser-csp.md`).

Art. 4(2) defines "processing" broadly. It includes collection, storage, use, "disclosure by transmission, dissemination or otherwise making available".

## Art. 5: principles

Art. 5(1) says personal data shall be:

- **(a) Lawfulness, fairness and transparency.**
- **(b) Purpose limitation.** Collected for specified, explicit and legitimate purposes. Further processing "for … scientific or historical research purposes or statistical purposes" is, under Art. 89(1), not incompatible with the original purposes.
- **(c) Data minimisation.** "adequate, relevant and limited to what is necessary".
- **(d) Accuracy.** Inaccurate data are erased or rectified without delay.
- **(e) Storage limitation.** Longer storage is allowed for research purposes subject to Art. 89(1) safeguards.
- **(f) Integrity and confidentiality.**

Art. 5(2) adds **accountability**: the controller must be able to *demonstrate* compliance.

## Art. 25: data protection by design and by default

- **Art. 25(1):** implement "appropriate technical and organisational measures, such as pseudonymisation", designed to implement principles such as data minimisation.
- **Art. 25(2):** by default, process only the personal data necessary for each purpose. This covers the amount collected, the extent of processing, the storage period and the accessibility.

## Art. 89: research safeguards

- **Art. 89(1):** processing for scientific or historical research or statistical purposes "shall be subject to appropriate safeguards". The safeguards must ensure technical and organisational measures, "in particular in order to ensure respect for the principle of data minimisation". They may include pseudonymisation. Where the purpose can be met without identifying people, "those purposes shall be fulfilled in that manner".
- **Art. 89(2)–(4):** Union or Member State law may provide derogations from certain data-subject rights for research. Those derogations are not automatic.

## Applicability caveat

Whether the GDPR applies depends on territorial scope (Art. 3) and on who the controller is. That was not analysed here. The principles are still a sound design checklist for any public research tool.

## How this applies to EDUINTEL

| Principle | EDUINTEL measure |
|---|---|
| Purpose limitation (5(1)(b)) | Author names are used only inside bibliographic citations, for the stated purpose of mapping the research landscape. |
| Data minimisation (5(1)(c), 25, 89(1)) | Keep only the author fields needed for a citation (name, ORCID, institution ID). **No author profiles, rankings or leaderboards.** (Updated 2026-12-04, ADR-0005: a bibliographic author-name search that returns matching records only, with no per-person counts, is permitted, as in a library catalogue.) Do not build an index of NER-extracted PERSON entities. |
| Accuracy (5(1)(d)) | Provide a corrections/takedown contact. Re-pull fixes into the next snapshot. |
| Storage limitation (5(1)(e)) | Raw API caches stay out of the repo and are deleted when a snapshot is superseded. User-pasted text is never stored. |
| By design and by default (25) | Browser-only analysis with no network transmission of pasted text; no `localStorage` unless the user opts in; CSP enforcement. |
| Transparency and accountability (5(1)(a), 5(2)) | A plain-language privacy notice on the site. This note and `privacy-by-design-browser-csp.md` serve as the record of the design decision. |

## Sources

- GDPR Art. 4: https://gdpr-info.eu/art-4-gdpr/ (Verified: 2026-12-03)
- GDPR Art. 5: https://gdpr-info.eu/art-5-gdpr/ (Verified: 2026-12-03)
- GDPR Art. 25: https://gdpr-info.eu/art-25-gdpr/ (Verified: 2026-12-03)
- GDPR Art. 89: https://gdpr-info.eu/art-89-gdpr/ (Verified: 2026-12-03)
- Authoritative text, Regulation (EU) 2016/679 on EUR-Lex: https://eur-lex.europa.eu/eli/reg/2016/679/oj (link given for reference; **not fetched in this session**)
