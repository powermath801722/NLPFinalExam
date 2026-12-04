# EDUINTEL — Ethics and Responsible Research

**Copyright, attribution, provenance, privacy, misrepresentation, bias, explainability and reproducibility, and the interface requirements that follow from them**
Version 1 design document · sources verified 2026-12-03

---

## 1. Research question

What ethical, legal and epistemic obligations does EDUINTEL take on when it collects, processes and publicly displays about 2,500 research abstracts and their metadata about AI in education, and turns them into NLP-derived dashboards? Which concrete design and interface requirements follow from those obligations?

---

## 2. Detailed findings

### 2.1 Copyright and licensing

**What the sources say (verified):**

- **OpenAlex** states that "all OpenAlex data is released under a CC0 public-domain license" (openalex.org/transparency; help.openalex.org pricing/licences pages). It also states that it "does not ship plaintext abstracts for legal reasons". Abstracts are delivered only as an `abstract_inverted_index` that the user reconstructs (OpenAlex Works attributes documentation).
  - **Implication:** the CC0 metadata licence does **not** mean the abstract text is free of third-party copyright. The inverted index is a legal precaution, not a waiver by the publisher. Reconstructing the abstract recreates the publisher's or author's text.
- **ERIC** (Copyright Policy page): "The authors or publishers retain copyright to these works, which are used by ERIC with permission … ERIC does not retain copyright to the works indexed in the database and cannot grant permission to use indexed works under copyright protection." Works authored by the U.S. government are in the public domain. Works by contractors are not necessarily.
- **The Initiative for Open Abstracts (I4OA)** calls on scholarly publishers to make abstracts openly available via Crossref. Its existence shows that open abstract reuse is *not* the default across publishers.

**Position for EDUINTEL** (a design stance, not legal advice):

1. Store and display abstracts **only for non-commercial research and educational analysis**, each with **full attribution** (authors, title, venue, year), the **DOI or landing-page link**, the **source database** and the **retrieval date**.
2. Prefer **excerpts** in the interface: show the matched sentence(s) with a "Read the full abstract at the publisher / ERIC / OpenAlex" link. A full abstract shown on a record card must be accompanied by the source link and a copyright notice ("© the authors/publisher; displayed for scholarly analysis; see source for terms").
3. **Do not redistribute a bulk abstract dataset** (for example a downloadable `abstracts.csv`). Downloadable exports contain CC0 metadata, IDs, derived labels and NLP features, but **not** full abstract text. Users can re-fetch the abstracts from OpenAlex or ERIC with the published script.
4. Provide a **takedown contact** and honour removal requests promptly.
5. Respect API terms: use the OpenAlex "polite" practices (identify the client, rate-limit) and the ERIC API documentation, and cache responses rather than re-querying on every build.

### 2.2 Academic attribution

- Every displayed claim, sentence or statistic derived from a paper must be **attributed to that paper** with a working link. EDUINTEL never paraphrases a finding without its citation.
- Distinguish **the authors' words** (quoted sentence, shown in quotation styling) from **EDUINTEL's labels** (badge: "tagged as: interpretation · hedged · causal wording").
- Cite the infrastructure: OpenAlex, ERIC, NLTK, spaCy, VADER (Hutto & Gilbert 2014) and scikit-learn, with versions. Cite the prior reviews used to build the taxonomy (see `research-methodology.md` §2.12).
- The ACM Code of Ethics principle **1.5** ("Respect the work required to produce new ideas, inventions, creative works, and computing artifacts") supports this. So does principle **1.3** ("Be honest and trustworthy"), including being honest "about any limitations in their competence to complete a task".

### 2.3 Dataset provenance and the FAIR principles

The FAIR Guiding Principles (Wilkinson et al., 2016, *Scientific Data*, doi:10.1038/sdata.2016.18) say research data should be **Findable, Accessible, Interoperable, Reusable**. For EDUINTEL this means:

- **Findable:** persistent IDs for every record (DOI, OpenAlex W-ID, ERIC EJ/ED number). The derived dataset gets a version tag and, ideally, a release DOI (for example via a repository archive service), if the team chooses to publish it.
- **Accessible:** static JSON plus documented schemas. Metadata remains available even where abstracts are not redistributed.
- **Interoperable:** standard identifiers and ISO dates. Labels from documented vocabularies (the design taxonomy and the 18 taxonomy categories).
- **Reusable:** an explicit licence for EDUINTEL's own derived data and code, kept separate from the third-party abstract rights. Detailed provenance: query strings, snapshot dates, pipeline version, library versions, rule-lexicon versions.

**Provenance record per item** (minimum): `source`, `source_id`, `doi`, `retrieved_at`, `query_id`, `pipeline_version`, `inclusion_status`, `exclusion_reason`, `merged_from[]`, `is_retracted` (at snapshot).

### 2.4 Privacy

- **Author names are personal data.** Under the GDPR, "'personal data' means any information relating to an identified or identifiable natural person … in particular by reference to an identifier such as a name" (Art. 4(1)). Processing published author names for scholarly purposes is common and generally low-risk. Still, the GDPR principles of purpose limitation and data minimisation apply where the GDPR applies. Article 14 (data not obtained from the data subject) provides an exemption from individual notification where it "would involve a disproportionate effort, in particular for … scientific or historical research purposes or statistical purposes" subject to Article 89(1) safeguards, "including making the information publicly available". *This is a high-level orientation, not legal advice.*
  - **EDUINTEL measures:**
    - display author names **only as part of the bibliographic citation**;
    - **no author profiles**, no author rankings, no "most prolific researchers" leaderboards, no affiliation-based scoring of individuals;
    - do not run NER-extracted person names into a searchable people index;
    - publish a short privacy notice explaining the source, the purpose and a contact for corrections.
  - This also follows ACM principle **1.6** ("Only the minimum amount of personal information necessary should be collected").
- **User-pasted text ("Analyze your own research").** Users may paste unpublished manuscripts, student work or confidential reports.
  - **Requirement:** processing happens **entirely in the browser** (Pyodide + NLTK + exported rule lexicons).
  - **No network transmission** of the text: no analytics events containing text, and no third-party fonts or scripts that could exfiltrate it. A Content-Security-Policy restricts `connect-src` on that page.
  - **No persistence by default:** no `localStorage` unless the user opts in.
  - This must be stated in plain language next to the input box and should be verifiable (an open-source page and a CSP header).
- **Learner data in the literature.** Many indexed papers analyse student data. EDUINTEL processes only the published abstracts, never underlying datasets, and must not attempt to re-identify study participants or institutions described in abstracts.

### 2.5 Research misrepresentation risks

This is the largest ethical risk for EDUINTEL, because a polished dashboard lends **unearned authority**.

| Risk | Example | Mitigation |
|---|---|---|
| Counting as evidence | "412 papers mention improved engagement" read as "AI improves engagement" | Wording rule: "N records **mention** X", never "show"; an evidence-profile card with designs and N bands; a fixed caption |
| Tone as effect | High VADER positivity read as "positive results" | Label "evaluative tone (exploratory)"; never colour-code dimensions by sentiment as good or bad; explain why tone ≠ outcome (`research-methodology.md` §2.11) |
| Attention as validity | Highly cited = trustworthy | Show the citation count with its date; flag retractions. The retracted ChatGPT meta-analysis (doi:10.1057/s41599-025-04787-y) had 806 OpenAlex citations on 2026-12-03 |
| False balance or false consensus | A conflict hidden by aggregation | A side-by-side conflict view (no netting) |
| Gap = proof of absence | An empty cell read as "never studied" | Label "apparent gaps in this corpus" plus coverage caveats |
| Co-occurrence = causation | An entity graph edge "ChatGPT — critical thinking" | A caption and click-through to the source sentences |
| Pseudo-rigour | PRISMA-style diagram read as "systematic review" | An honesty statement next to the diagram |
| Cherry-picking quotes | One striking sentence shown as "the finding" | Show the sentence's rhetorical role, hedges and the study design next to it |

These mitigations follow ACM **1.3** (no "false or misleading claims") and **2.5** (give "comprehensive and thorough evaluations of computer systems and their impacts, including analysis of possible risks").

### 2.6 Automated classification errors

- Rule-based tags (dimension, design, claim role, hedging, causal wording, population) **will be wrong** on a share of records. The error rate is unknown until measured.
- **Requirements:**
  - publish the per-class precision, recall and confusion matrices from the hand-labelled gold sample;
  - show a **confidence level** for each label, with abstention ("unclassified") as a legitimate output;
  - show **why**: the matched cue phrases, highlighted in the passage;
  - provide a **"Report a misclassification"** link (a mailto or issue-tracker link, so no user text is collected by the site);
  - never use labels to **rank papers or authors by quality**.
- Errors are not neutral. A causal-wording flag wrongly applied to a paper is a public implication that its authors over-claimed. Flags are therefore phrased about *text features* ("causal verb detected in a sentence; design cues suggest non-experimental"), not about people's conduct.

### 2.7 Bias and fairness

- **Language bias:** the English-only inclusion criterion excludes substantial research published in other languages (for example Chinese, Spanish, Portuguese, German, Korean). Conclusions about "the field" are conclusions about the English-language, indexed field.
- **Indexing and coverage bias:** bibliographic databases differ in coverage by discipline, document type and region (Mongeon & Paul-Hus 2016, doi:10.1007/s11192-015-1765-5; Visser, van Eck & Waltman 2021, doi:10.1162/qss_a_00112). ERIC is a U.S. Department of Education (IES) service. Abstract availability in OpenAlex depends on publisher deposit practices (see I4OA). The corpus will plausibly over-represent Global North journals and well-resourced publishers. Geography facets should be labelled "as reported in abstracts / affiliations", with this caveat.
- **Publication bias:** positive results are over-represented (see `research-methodology.md` §2.11).
- **NER bias:** Mishra, He & Belli (2020, arXiv:2008.03415) found that English NER systems "perform better at identifying names from specific demographic groups". EDUINTEL does not rely on person-name extraction for any analysis. GPE/ORG extraction for countries and institutions may also be uneven for non-Western names and transliterations. EntityRuler patterns for countries and regions should be **curated for global coverage** (all UN member state names plus common variants), and their recall should be checked on a sample of non-Western contexts.
- **Lexicon bias:** hedging and booster lexicons derive mainly from Anglophone academic writing (Hyland 1998, doi:10.1075/pbns.54). Authors writing in English as an additional language may hedge differently, and VADER was built for social-media text (Hutto & Gilbert 2014, doi:10.1609/icwsm.v8i1.14550), not scholarly prose. Tone and hedging differences between regions must not be interpreted as differences in rigour.
- **Topic framing bias:** the taxonomy categories (18 in v1.0) reflect the project's framing. Equity, privacy and bias dimensions may be under-retrieved if their vocabulary differs. Report per-dimension retrieval counts and known-item recall.
- The UNESCO **Recommendation on the Ethics of Artificial Intelligence** was adopted by the General Conference at its 41st session on 23 November 2021. It highlights concerns that AI may "embed and exacerbate" biases and "deepen existing divides and inequalities". It also stresses the need for "transparency and understandability of the workings of algorithms". These are the same concerns EDUINTEL maps in the literature, and they apply to EDUINTEL's own tooling.

### 2.8 Explainability

Every NLP-derived output must be **inspectable down to text**:

- **Labels:** show the matched cue spans (highlighted) and the rule that fired (for example `DESIGN_RCT_EXPLICIT: "randomly assigned"`).
- **Topics (NMF):** top terms plus the most representative abstracts, with a note that topics are statistical word groupings named by the team.
- **Distinctive terms (TF-IDF):** a tooltip with the term's frequency in the group vs the corpus.
- **Tone:** the VADER compound score plus the words that drove it.
- **Aggregates:** every count is clickable and lists the underlying records.

This follows the UNESCO 2021 emphasis on transparency and explainability, and ACM 1.3.

### 2.9 Source traceability

- Every record card shows the DOI/landing link, source database(s), retrieval date, inclusion reason and pipeline version.
- Every sentence-level tag stores the record ID plus character offsets, so the exact passage can be shown.
- Merged duplicates list all contributing source IDs.
- Retracted records are listed (title + DOI + "retracted per OpenAlex at snapshot") but excluded from analysis.

### 2.10 Reproducibility

- **Pinned environment:** `requirements.txt` or a lock file with exact versions of NLTK, spaCy, `en_core_web_sm`, scikit-learn and scipy. Record the Python version. Pin the NLTK data packages (punkt_tab, stopwords, vader_lexicon) by version or checksum.
- **Snapshot data:** raw API responses cached in a dated snapshot (`data/raw/snapshot-YYYY-MM-DD.json`, ADR-0001), with a hash manifest in `data/metadata/manifest.json`. The build runs from the snapshot, not from live APIs, so the site is reproducible. Snapshot refreshes are deliberate, versioned events.
- **Pipeline versioning:** semantic version for the pipeline and the rule lexicons (`design_rules v1.2`). Change logs. `pipeline_manifest.json` stored with outputs and shown in the site footer ("Data snapshot 2026-12-03 · pipeline 1.0.0").
- **Determinism:** fixed seeds, sorted inputs, and a test that rebuilding from the same snapshot produces byte-identical JSON (or identical hashes).
- **Openness:** code and rule lexicons are public. Evaluation gold sets are published (IDs + labels; abstract text omitted for copyright reasons, see §2.1).

### 2.11 Frameworks referenced

- **FAIR Guiding Principles** (Wilkinson et al. 2016): provenance, identifiers, reuse.
- **ACM Code of Ethics and Professional Conduct** (acm.org): 1.2 Avoid harm; 1.3 Be honest and trustworthy; 1.5 Respect the work required to produce new ideas; 1.6 Respect privacy; 2.5 Give comprehensive and thorough evaluations … including analysis of possible risks.
- **UNESCO Recommendation on the Ethics of AI** (2021): transparency, fairness, non-discrimination, human oversight.
- **UNESCO Guidance for generative AI in education and research** (Miao & Holmes, 2023): the domain context for privacy, age limits and validation in educational AI.
- **GDPR** (Regulation (EU) 2016/679), Arts. 4(1), 14(5)(b), 89(1): personal data and research processing (high level only).

---

## 3. Technical implications

1. **The data model splits rights tiers:** `metadata` (CC0 / public), `abstract_text` (third-party rights; shown with attribution, not in bulk exports), and `derived` (EDUINTEL's labels, licensed by the team).
2. **The export builder** strips `abstract_text`, and a unit test asserts that no export file contains it.
3. **The provenance fields** of §2.3 are required in the schema. The build fails if any included record lacks `source_id`, `retrieved_at` or `pipeline_version`.
4. **The retraction filter** is a mandatory build step (OpenAlex `is_retracted`).
5. **The in-browser analyser page** ships a strict CSP (`connect-src 'self'` and only the Pyodide/CDN origins actually needed, or self-hosted Pyodide), no analytics on that route, and no persistence by default.
6. **Each sentence-level annotation** stores offsets and the rule ID, so explanations are generated from data, not hand-written.
7. **Gold-set evaluation outputs** (`eval_*.json`) are build artefacts rendered on the methodology page. If they are missing, the site shows "Accuracy not yet evaluated" next to every automated label.
8. **No author-centric indices** in the data model (no per-author aggregates are computed or shipped).

---

## 4. Implementation recommendations: ethics-driven interface requirements

**R1. Global "research map, not verdict" banner** on every dashboard page (compact and dismissible per session, but present on first view):
> *EDUINTEL describes what published abstracts say. It does not test whether AI interventions work. Counts, tone and topics are exploratory and are not evidence of effectiveness.*

**R2. "Exploratory" badges** on tone (VADER), NMF topics, entity co-occurrence, gap matrix and trend charts. Use a consistent visual marker (outline badge + tooltip) and a link to "Why exploratory?".

**R3. Wording rules (copy checklist):**
- "mention" or "discuss", never "show" or "prove";
- "apparent gap in this corpus";
- "design cues detected", not "quality";
- "evaluative tone", not "sentiment about AI";
- "co-occur", not "linked to".

**R4. Provenance panel on every record card:** source database(s) with IDs, DOI/landing link, retrieval date, inclusion reason, merged duplicates, retraction status, citation count "as of snapshot", and pipeline and lexicon versions.

**R5. "Why this label?" explainer** on every automated tag: highlighted cue spans, the rule name, the confidence level, and a "Report an error" link.

**R6. Evidence-profile card** in place of any "score": counts by design (including "unclassified"), N bands, paradigm and reported direction, with the caption "Descriptive counts. Not a quality or certainty rating." No traffic-light colours for "evidence strength".

**R7. Conflict view:** opposite-direction claim sentences side by side with their design and N. No net totals.

**R8. Copyright and attribution:** record cards show the citation, the link and the "© authors/publisher; displayed for scholarly analysis" notice. Prefer excerpts. No bulk abstract downloads. A takedown contact is in the footer.

**R9. Privacy:**
- no author leaderboards or profiles;
- the in-browser analyser shows: "Your text is processed in your browser and never leaves this device";
- CSP-enforced on that page; no analytics on that page;
- a short privacy notice page.

**R10. Coverage and bias notice** on the methodology page and in a collapsible "About this data" box on each dashboard: English-only, OpenAlex/ERIC coverage, abstract availability, publication bias, snapshot date and record counts per source.

**R11. PRISMA-style flow diagram with an honesty statement** (see `research-methodology.md` §2.2), linked from the "About this data" box.

**R12. Retracted-records panel**, listing retracted works excluded from the analysis.

**R13. Reproducibility footer:** "Data snapshot YYYY-MM-DD · pipeline vX.Y.Z · lexicons vA.B" linked to the manifest and repository.

**R14. Classifier accuracy disclosure:** per-label precision and recall from the gold sample, or "not yet evaluated", shown on the methodology page and in each "Why this label?" tooltip.

**R15. Accessibility:** charts have text alternatives and data tables, and do not use colour alone to encode categories. This follows ACM 1.4: "Failure to design for inclusiveness and accessibility may constitute unfair discrimination."

---

## 5. Limitations and uncertainties

- **Legal status of displaying reconstructed abstracts** varies by jurisdiction and publisher terms. The OpenAlex and ERIC statements make clear that publishers or authors may hold copyright, but they do not settle what reuse is permitted. The recommendations above are a cautious design stance, **not legal advice**. If the site is made public beyond a course submission, the team should check with their institution.
- **GDPR applicability** depends on the controller's establishment and the audience. The analysis here is deliberately high-level.
- **Bias magnitudes** (how English-only and index coverage skew this corpus) are not measured here. They could be estimated in future by comparing language and country distributions against OpenAlex totals for the same query without the language filter.
- **NER bias evidence** (Mishra et al. 2020) comes from an arXiv workshop paper using synthetic corpora and named NER systems. Its findings indicate a risk class and do not quantify the error of `en_core_web_sm` on this corpus.
- **The effectiveness of disclaimers** in changing how readers interpret dashboards is not established here. Banners can be ignored, which is why EDUINTEL relies on structural safeguards (wording rules, evidence profiles, click-through to sources) as well as text warnings.
- The ACM and UNESCO texts are professional and normative guidance, not binding law for a student project.

---

## 6. Sources (verified 2026-12-03)

**Licensing and data sources**
- OpenAlex, Transparency / open data (CC0): https://openalex.org/transparency · Licences page: https://help.openalex.org/data/licenses/ · Pricing (CC0, free data): https://help.openalex.org/access/pricing/
- OpenAlex Works attributes ("does not ship plaintext abstracts for legal reasons"): https://help.openalex.org/data/works/attributes/
- ERIC Copyright Policy: https://eric.ed.gov/?copyright · ERIC API documentation: https://eric.ed.gov/?api
- Initiative for Open Abstracts (I4OA): https://i4oa.org/ · Crossref on I4OA: https://www.crossref.org/categories/i4oa

**Ethics frameworks**
- Wilkinson MD, et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data* 3:160018. https://doi.org/10.1038/sdata.2016.18
- ACM Code of Ethics and Professional Conduct (2018): https://www.acm.org/code-of-ethics
- UNESCO (2021). Recommendation on the Ethics of Artificial Intelligence (adopted 23 Nov 2021, 41st General Conference): https://unesdoc.unesco.org/ark:/48223/pf0000380455 · overview: https://www.unesco.org/en/artificial-intelligence/recommendation-ethics
- Miao F, Holmes W / UNESCO (2023). Guidance for generative AI in education and research: https://www.unesco.org/en/articles/guidance-generative-ai-education-and-research

**Privacy law (high level)**
- GDPR Art. 4 (definitions): https://gdpr-info.eu/art-4-gdpr/ · Art. 14: https://gdpr.eu/article-14-personal-data-not-obtained-from-data-subject/ · Art. 89: https://gdpr-info.eu/art-89-gdpr/

**Bias and measurement**
- Mishra S, He S, Belli L (2020). Assessing Demographic Bias in Named Entity Recognition. arXiv:2008.03415. https://arxiv.org/abs/2008.03415
- Mongeon P, Paul-Hus A (2016). The journal coverage of Web of Science and Scopus: a comparative analysis. *Scientometrics*. https://doi.org/10.1007/s11192-015-1765-5
- Visser M, van Eck NJ, Waltman L (2021). Large-scale comparison of bibliographic data sources. *Quantitative Science Studies*. https://doi.org/10.1162/qss_a_00112
- Hyland K (1998). *Hedging in Scientific Research Articles*. https://doi.org/10.1075/pbns.54
- Hutto CJ, Gilbert E (2014). VADER. *Proc. ICWSM*. https://doi.org/10.1609/icwsm.v8i1.14550
- Retraction example: Wang J, Fan W (2025). https://doi.org/10.1057/s41599-025-04787-y (Crossref "RETRACTED ARTICLE"; OpenAlex `is_retracted: true`)

---

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| OpenAlex data is released under CC0 | **Verified fact** | openalex.org, help.openalex.org |
| OpenAlex does not ship plaintext abstracts "for legal reasons" (inverted index only) | **Verified fact** | OpenAlex Works attributes doc |
| ERIC: authors or publishers retain copyright; ERIC cannot grant permission; U.S. government works are public domain | **Verified fact** | eric.ed.gov/?copyright |
| I4OA calls on publishers to make abstracts openly available via Crossref | **Verified fact** | i4oa.org, crossref.org |
| GDPR Art. 4(1) defines personal data to include identification by name; Art. 14 has a research/disproportionate-effort exemption subject to Art. 89(1) safeguards | **Verified fact** (text of the regulation) | gdpr-info.eu, gdpr.eu |
| FAIR principles (Wilkinson et al. 2016, Scientific Data) | **Verified fact** | Crossref DOI |
| ACM Code principles 1.3, 1.4 (accessibility), 1.5, 1.6 (minimum personal information) | **Verified fact** | acm.org Code text |
| UNESCO Recommendation on the Ethics of AI adopted 23 Nov 2021 at the 41st General Conference | **Verified fact** | UNESDOC, UN Digital Library |
| English NER systems perform unevenly across name demographics (synthetic-corpus study) | **Verified fact** (as reported by Mishra et al. 2020) | arXiv abstract |
| A retracted 2025 ChatGPT meta-analysis still had 806 OpenAlex citations | **Verified fact** (snapshot 2026-12-03) | OpenAlex API |
| Display abstracts with attribution, prefer excerpts, no bulk abstract export, takedown contact | **Recommendation** (cautious stance; not legal advice) | §2.1 |
| No author profiles or leaderboards; browser-only processing with CSP for pasted text | **Recommendation** | §2.4 |
| UI requirements R1–R15 | **Recommendation** | §4 |
| The corpus likely over-represents Global North / English-language journals | **Reasoned expectation**, supported by coverage literature; not measured on this corpus | §2.7, §5 |
