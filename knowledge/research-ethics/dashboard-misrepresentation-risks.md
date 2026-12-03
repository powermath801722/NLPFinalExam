# Research misrepresentation risks in dashboards

Verified: 2026-12-03 (ACM Code 1.2, 1.3 and 2.5 text; OpenAlex retraction and search behaviour; UNESCO 2021 principles page)

## Why this is EDUINTEL's largest ethical risk

A polished dashboard lends **unearned authority**. EDUINTEL is a descriptive research map built from titles and abstracts by rule-based and statistical NLP. It is not a systematic review or meta-analysis. Every visual must stop readers from inferring more than the data support.

**Normative anchors (ACM Code, 2018):**

- **1.3** asks for "full disclosure of all pertinent system capabilities, limitations, and potential problems", and calls "deliberately false or misleading claims" a violation.
- **2.5** asks for "objective, credible evaluations" and says "Extraordinary care should be taken to identify and mitigate potential risks in machine learning systems."
- **1.2** asks that "the consequences of data aggregation and emergent properties of systems should be carefully analyzed".

## Risk catalogue

| Misreading | How it arises | Mitigation |
|---|---|---|
| **Counting = evidence** | "412 papers mention engagement gains" is read as "AI improves engagement". | Wording rule: N records *mention* X, never *show*. No single evidence score (project rule). Evidence-profile cards list designs and sample-size bands. |
| **Tone = effect** | VADER positivity is read as positive results. | Label it "evaluative tone (exploratory, sentence-level)". Never colour dimensions good/bad by sentiment. |
| **Co-occurrence = causation** | A graph edge "ChatGPT — critical thinking". | Caption "appear together in N abstracts". Click-through to the sentences. |
| **Gap = absence** | An empty cell is read as "never studied". | Label "potential gaps requiring human verification", with coverage caveats (English-only, indexed sources). |
| **Trend artefacts** | Recent years look like booms or busts. | Note indexing lag and the incomplete current year (the corpus is heavily post-2023). Show counts, not just shares. |
| **Popularity = validity** | High citations are read as trustworthy. | Show citations "as of" the snapshot date. Flag retractions. |
| **Hidden retractions** | Retracted works vanish silently from counts. | Since 19 Nov 2026 OpenAlex hides pulled (incl. retracted) works unless `include_pulled=true`. Query them explicitly and list them as "retracted; excluded from analysis". |
| **Pseudo-rigour** | A PRISMA-style diagram is read as a systematic review. | An honesty statement beside the diagram. |
| **Cherry-picked quotes** | One striking sentence becomes "the finding". | Show the sentence's rhetorical role, hedges and the study design next to it. |
| **Precision theatre** | "37.4% of studies are RCTs" from an unvalidated classifier. | Round, show the measured classifier precision/recall, and report uncertainty bands. |
| **Unstable numbers** | A live API count is cited. | Cite only snapshot counts. OpenAlex warns that timed-out searches give counts that vary between runs. |

## Structural safeguards beat banners

Disclaimers can be ignored. Safeguards built into the interface work better:

1. **Wording rules in code.** Templates for captions and tooltips are centralised in `site/js/` and reviewed by Ethics and Methodology. Free-text labels written per chart are avoided.
2. **Every number is clickable** down to its records and sentences.
3. **Denominators everywhere:**
   - "N of M records (abstract available)";
   - the coverage report is linked from every chart.
4. **Uncertainty shown,** not hidden: classifier P/R/F1 next to the labels it produced.
5. **Snapshot stamp** on every view: "Snapshot 2026-12-03 · pipeline vX.Y".

UNESCO's 2021 Recommendation stresses "Transparency and explainability" and "Human oversight and determination". The safeguards above are how a dashboard puts those principles into practice.

## How this applies to EDUINTEL

- **Review checklist:** the Ethics agent reviews every chart spec in `site/` against the table above before release.
- **Visualization:**
  - the visualization-expert uses only approved caption templates;
  - "trend" views show raw counts with an incomplete-year marker.
- **Data:**
  - `site/data/aggregates.json` must carry denominators and the snapshot date;
  - `build_info` must be visible in the UI.
- **Retractions:** the dataset-expert pulls retracted works explicitly so the "excluded: retracted" count is real (see `../dataset-expert/openalex-abstracts-topics-retractions.md`).

## Sources

- ACM Code of Ethics and Professional Conduct (2018): https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
- OpenAlex, Works attributes (is_retracted, is_pulled): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- OpenAlex, Filter (pulled works hidden since 19 Nov 2026): https://help.openalex.org/api/filtering/ (Verified: 2026-12-03)
- OpenAlex, Search (timed_out counts vary): https://help.openalex.org/api/searching/ (Verified: 2026-12-03)
- UNESCO, Recommendation on the Ethics of AI (overview page): https://www.unesco.org/en/artificial-intelligence/recommendation-ethics (Verified: 2026-12-03)
