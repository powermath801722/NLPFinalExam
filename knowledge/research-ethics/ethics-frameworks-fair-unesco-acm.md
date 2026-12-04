# Ethics frameworks: FAIR (2016), UNESCO Recommendation on the Ethics of AI (2021), ACM Code (2018)

Verified: 2026-12-03 (GO FAIR and Crossref for FAIR; UNESCO overview page; ACM Code full text, all via Firecrawl or the Crossref API)

## FAIR Guiding Principles (Wilkinson et al. 2016)

**Citation:** Wilkinson MD, Dumontier M, Aalbersberg IJ, et al. (53 authors). "The FAIR Guiding Principles for scientific data management and stewardship." *Scientific Data* 3:160018, published 15 March 2016. doi:10.1038/sdata.2016.18. The article is licensed CC BY 4.0 (per Crossref).

**The 15 principles, paraphrased from the GO FAIR list:**

- **Findable:**
  - F1 globally unique, persistent IDs;
  - F2 rich metadata;
  - F3 metadata include the data's ID;
  - F4 indexed in a searchable resource.
- **Accessible:**
  - A1 retrievable by ID over a standard protocol (A1.1 open, free and universally implementable; A1.2 allows authentication where necessary);
  - A2 metadata stay accessible even when the data no longer are.
- **Interoperable:**
  - I1 a formal, accessible, shared knowledge-representation language;
  - I2 FAIR vocabularies;
  - I3 qualified references to other (meta)data.
- **Reusable:**
  - R1 rich, accurate attributes;
  - R1.1 a clear, accessible usage licence;
  - R1.2 detailed provenance;
  - R1.3 domain community standards.

**FAIR does not mean "open".** A1.2 allows authentication. EDUINTEL can be FAIR about metadata while restricting the redistribution of abstract text.

## UNESCO Recommendation on the Ethics of Artificial Intelligence (2021)

**Adoption.** Per UNESCO's overview page: "In November 2021, UNESCO's 193 Member States adopted the first global standard on AI ethics." Earlier project research recorded the adoption date as 23 Nov 2021 at the 41st General Conference; the overview page read today gives only the month. The full text is linked from that page at `unesdoc.unesco.org/ark:/48223/pf0000381137`.

**Four core values:**

1. human rights and human dignity;
2. just, peaceful and interconnected societies;
3. diversity and inclusiveness;
4. flourishing environment and ecosystems.

**Ten principles:**

1. proportionality and do no harm;
2. safety and security;
3. right to privacy and data protection;
4. multi-stakeholder and adaptive governance;
5. responsibility and accountability ("auditable and traceable");
6. transparency and explainability;
7. human oversight and determination;
8. sustainability;
9. awareness and literacy;
10. fairness and non-discrimination.

The Recommendation is normative guidance for Member States, not law binding on this project.

## ACM Code of Ethics and Professional Conduct (2018)

Adopted by the ACM Council on 22 June 2018. The Code may be republished unchanged with its copyright notice. Principles most relevant to EDUINTEL:

| Principle | Key requirement (short quote or paraphrase) |
|---|---|
| 1.2 Avoid harm | Analyse "the consequences of data aggregation and emergent properties of systems". |
| 1.3 Be honest and trustworthy | "full disclosure of all pertinent system capabilities, limitations, and potential problems"; no false or misleading claims; honesty about the limits of one's competence. |
| 1.4 Be fair and take action not to discriminate | Provide "some avenue for redress of grievances"; technology may "enhance existing" inequities. |
| 1.5 Respect the work required to produce new ideas … | Credit creators; respect copyrights and licence agreements. |
| 1.6 Respect privacy | Understand data "provenance"; collect only the minimum personal information; take special care when merging data collections. |
| 2.5 Give comprehensive and thorough evaluations … | "Extraordinary care" for ML risks; systems whose future risks cannot be reliably predicted need frequent reassessment. |
| 2.9 Design and implement systems that are robustly and usably secure | (Title only re-read.) Relevant to the CSP and to never committing API keys. |

## How this applies to EDUINTEL

| Framework item | Concrete artefact |
|---|---|
| FAIR F1/F3, R1.2 | Persistent IDs on every record; `data/metadata/manifest.json`; `build_info` in `site/data/`. |
| FAIR R1.1 | An explicit licence for EDUINTEL code and derived data, kept separate from third-party abstract rights. |
| UNESCO 3, ACM 1.6 | Browser-only analysis, CSP, no author profiles. |
| UNESCO 5, 6; ACM 1.3 | Evidence spans for every label; published P/R/F1; snapshot stamp. |
| UNESCO 7 | "Potential gaps requiring human verification"; no automated verdicts on research quality. |
| UNESCO 10; ACM 1.4 | Bias statement; country-pattern recall check; misclassification report link. |
| ACM 1.5 | Citation and link for every quoted sentence; data-source attributions. |
| ACM 2.5 | Held-out benchmark before release; risk table in `dashboard-misrepresentation-risks.md`. |

## Sources

- GO FAIR Foundation, FAIR Principles: https://www.gofair.foundation/fair-principles (Verified: 2026-12-03)
- Wilkinson et al. 2016: https://doi.org/10.1038/sdata.2016.18 (metadata via https://api.crossref.org/works/10.1038/sdata.2016.18) (Verified: 2026-12-03)
- UNESCO, Recommendation on the Ethics of AI (overview): https://www.unesco.org/en/artificial-intelligence/recommendation-ethics (Verified: 2026-12-03); full text: https://unesdoc.unesco.org/ark:/48223/pf0000381137 (link from the overview page; PDF not fetched)
- ACM Code of Ethics and Professional Conduct: https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
