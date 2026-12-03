# Prior AI-in-education reviews and position papers: what each found or argued

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

These works anchor the EDUINTEL taxonomy and the "established syntheses to read first" panel (`docs/research-methodology.md` §2.12, §4.5). Each summary below is based on the work's abstract as retrieved from OpenAlex, Semantic Scholar or the publisher page on 2026-12-03. It reports what the authors say they found or argued and does not add claims from memory. Citation counts are OpenAlex values on that date and change daily.

## Empirical syntheses

**Zawacki-Richter, Marín, Bond & Gouverneur (2019), *IJETHE* 16, Article 39. Systematic review.**
The review covered AI applications in higher education from 2007 to 2018. Of 2,656 initially identified publications, 146 articles were included under explicit criteria. Descriptively, most authors came from Computer Science and STEM, and quantitative methods dominated the empirical studies. The synthesis grouped applications into four areas: (1) profiling and prediction, (2) assessment and evaluation, (3) adaptive systems and personalisation, and (4) intelligent tutoring systems. The conclusions point to an "almost lack of critical reflection of challenges and risks of AIEd", a "weak connection to theoretical pedagogical perspectives", and a need to explore ethical and educational approaches. *Use:* source of four application categories and of the ethics and pedagogy gap framing. Its scope is higher education only, and it predates generative AI. (OpenAlex: 16,314 citations.)

**Kulik & Fletcher (2016), *Review of Educational Research* 86(1):42–78. Meta-analysis.**
This meta-analysis covered 50 controlled evaluations of intelligent tutoring systems (ITS). The median effect raised test scores 0.66 SD over conventional instruction, "from the 50th to the 75th percentile". The improvement depended strongly on whether outcomes were measured with **locally developed or standardized tests**, suggesting that alignment between test and instruction drives results. Ten further evaluations that did not meet all criteria (six with nonconventional control groups, four with flawed ITS implementations) showed small effects. The authors note that control treatments and implementation quality also shape results. *Use:* outcome-measure type and comparison condition are essential context for any tutoring claim. (OpenAlex: 1,644.)

**VanLehn (2011), *Educational Psychologist* 46(4):197–221. Review of experiments.**
The review compared human tutoring, computer tutoring and no tutoring, with computer tutors classified by interaction granularity (answer-based, step-based, substep-based). It tested the common belief that effect sizes against no tutoring are about d = 0.3 (answer-based), 1.0 (ITS) and 2.0 (human tutors). The review "did not confirm these beliefs". Human tutoring came out at d = 0.79 and ITS at d = 0.76, so ITS were "nearly as effective as human tutoring". *Use:* a caution against folklore effect sizes, and granularity as an optional AI_SYSTEM attribute. (OpenAlex: 3,907.)

**Ma, Adesope, Nesbit & Liu (2014), *Journal of Educational Psychology* 106(4):901–918. Meta-analysis.**
The meta-analysis drew 107 effect sizes involving 14,321 participants. ITS use was associated with greater achievement than teacher-led large-group instruction (g = .42), non-ITS computer-based instruction (g = .57) and textbooks or workbooks (g = .35). There was no significant difference compared with individualised human tutoring (g = −.11) or small-group instruction (g = .05). Positive effects held across levels of education, most domains, and whether or not the ITS gave feedback or modelled misconceptions. The authors state that the claim is consistent with their analysis of potential publication bias. *Use:* **the comparison condition changes the answer.** "AI tutoring works" is incomplete without "compared with what". (OpenAlex: 1,352.)

## Position papers, editorials and policy guidance (not evidence of effects)

**Kasneci et al. (2023), *Learning and Individual Differences* 103, Article 102274. Position paper (23 authors).**
The abstract (via Semantic Scholar, because OpenAlex holds none) calls the work "This position paper". It discusses the potential benefits of large language models (creating content, improving engagement and interaction, personalising learning) and the challenges. It argues that teachers and learners need competencies and literacies to understand the technology and its "unexpected brittleness". It calls for a clear strategy and pedagogy focused on critical thinking and fact-checking, and names bias, the need for human oversight and misuse as further challenges. It ends with recommendations for responsible use. *Use:* framing of GenAI risks and opportunities only. It is highly cited (OpenAlex: 16,328) but contains no empirical data. The design classifier must label it conceptual or position, and the UI must not count it as evidence that LLMs improve learning.

**Hwang, Xie, Wah & Gašević (2020), *Computers and Education: Artificial Intelligence* 1, Article 100001. Editorial (OpenAlex type `editorial`).**
This inaugural editorial defines AIED as the use of AI technologies in educational settings "to facilitate teaching, learning, or decision making". It presents roles of AIED from the perspective of educational needs, proposes a framework of implementation considerations, and outlines 10 potential research topics of interest to the journal. *Use:* optional framing of AI roles. Not a review and not evidence. (OpenAlex: 2,711.)

**UNESCO; Miao & Holmes (2023). *Guidance for generative AI in education and research*. Policy guidance.**
Published 7 September 2023 (page last updated 16 January 2026). UNESCO calls it its first global guidance on GenAI in education. It notes that most countries lack GenAI regulation, which leaves user data privacy unprotected and institutions unprepared to validate tools. It proposes regulatory steps "including mandating the protection of data privacy, and setting an age limit" for independent conversations with GenAI platforms, plus a human-agent, age-appropriate approach to ethical validation and pedagogical design. *Use:* POLICY_FRAMEWORK entity and the policy and governance dimension. It is grey literature, not research evidence.

## Cautionary item

**Wang & Fan (2025), doi:10.1057/s41599-025-04787-y. RETRACTED.** The meta-analysis of 51 studies reported large positive ChatGPT effects (e.g. g = 0.867 on learning performance). It was retracted by a Retraction Note (doi:10.1057/s41599-026-07310-z) dated 2026-04-22 in Crossref. OpenAlex marks it `is_retracted: true` and still counts 806 citations. Do not cite it as evidence. See `../evidence-expert/retractions.md`.

## How this applies to EDUINTEL

- `data/metadata/taxonomy.json` can borrow Zawacki-Richter's four application areas as sub-labels, with definitions citing the review.
- The anchor panel must show each work's **type badge** (systematic review, meta-analysis, review of experiments, position paper, editorial, policy guidance). Effect sizes quoted in the panel must carry their comparison condition and outcome type (Kulik & Fletcher, Ma et al.).
- These works double as known items for the search-recall check (`scholarly-search-strategy.md`). VanLehn (2011) and Ma et al. (2014) fall before the 2015 start date of the acquisition queries in `docs/academic-datasets.md`, and the UNESCO guidance is not a journal record, so record which items the corpus query actually retrieves instead of assuming.
- None of these works has been re-appraised by us. The panel presents them as "what the authors report".

## Sources

- Zawacki-Richter O, Marín VI, Bond M, Gouverneur F (2019). https://doi.org/10.1186/s41239-019-0171-0
- Kulik JA, Fletcher JD (2016). https://doi.org/10.3102/0034654315581420
- VanLehn K (2011). https://doi.org/10.1080/00461520.2011.611369
- Ma W, Adesope OO, Nesbit JC, Liu Q (2014). https://doi.org/10.1037/a0037123
- Kasneci E, Sessler K, Küchemann S, et al. (2023). https://doi.org/10.1016/j.lindif.2023.102274 (abstract via api.semanticscholar.org)
- Hwang G-J, Xie H, Wah BW, Gašević D (2020). https://doi.org/10.1016/j.caeai.2020.100001
- Miao F, Holmes W / UNESCO (2023). https://www.unesco.org/en/articles/guidance-generative-ai-education-and-research (via Firecrawl) · English PDF record: https://unesdoc.unesco.org/ark:/48223/pf0000386693_eng
- Wang J, Fan W (2025), retracted. https://doi.org/10.1057/s41599-025-04787-y · Retraction Note https://doi.org/10.1057/s41599-026-07310-z
- All DOIs resolved via api.crossref.org, with abstracts and counts via api.openalex.org, on 2026-12-03.

Verified: 2026-12-03
