# Research limitations: what they are, how abstracts report them, how to read them

**Agent:** Evidence (`evidence-expert`) · **Verified:** 2026-12-03

## Definition and good practice

Ross & Zaidi (2019, *Perspectives on Medical Education* 8(4):261–264, "Limited by our limitations") define study limitations as "weaknesses within a research design that may influence outcomes and conclusions of the research". They note that authors "too often" use generic descriptions. A meaningful limitation statement should:

1. describe the potential limitation;
2. explain its implication for the findings;
3. give possible alternative approaches;
4. describe the steps taken to mitigate it.

They add that this context keeps readers from over- or under-emphasising findings.

PRISMA 2020 makes the same distinction for reviews. Item 23 asks authors to discuss the limitations **of the evidence** (23b) separately from the limitations **of the review processes** (23c).

## Where limitations appear and what abstracts omit

- In full texts, limitations sit in the Discussion. Abstracts often leave them out. CONSORT for Abstracts (Hopewell et al., 2008) lists design, participant, outcome, harms, registration and funding items, but no general "limitations" item.
- Boutron et al. (2010, *JAMA*) found that abstract conclusions of trials with non-significant primary outcomes frequently emphasised benefit (spin), the opposite of acknowledging limitations.
- **Absence of a limitation sentence in an abstract is not evidence that a study has few limitations.** It is at least as likely to reflect word limits or favourable framing.

## A working taxonomy of limitations (for tagging sentences)

| Type | Typical wording | Threat |
|---|---|---|
| Sample size / power | "small sample", "limited number of participants" | Imprecision; inflated effects (Cheung & Slavin 2016) |
| Sampling / generalisability | "single institution", "convenience sample", "one course", "in China/the US" | External validity |
| Design | "no control group", "non-randomized", "cross-sectional" | Internal validity (causal claims) |
| Measurement | "self-reported", "researcher-developed instrument", "perceptions" | Measurement bias; inflated effects with experimenter-made measures |
| Duration | "short intervention", "novelty effect", "long-term effects unknown" | Durability |
| Implementation / context | "teacher effects", "specific tool version" | Transferability; fast-changing GenAI tools |
| Analysis | "did not control for", "multiple comparisons" | Confounding; false positives |
| Future-work phrasing | "future research should…", "further studies are needed" | Often an implicit limitation statement |

## Reading limitations critically

- **Generic vs specific.** "This study has limitations" is uninformative. "Students self-selected into the ChatGPT condition" is informative and points to confounding.
- **Proportionality.** A limitation that undermines the main claim (no comparison group behind a causal conclusion) matters more than routine ones ("a larger sample would be desirable").
- **Consistency.** If an abstract states "small sample" and then generalises to "students", note the tension.
- **Limitations of reviews.** A review inherits the limitations of its included studies (23b) and adds its own (23c: search, language, selection).

## Limitations of EDUINTEL itself (to state on the methodology page)

- Abstract-only and English-only analysis; two sources; capped sampling.
- Rule-based NLP with error rates known only on a 60–100 abstract benchmark.
- No full-text, risk-of-bias, effect-size or certainty assessment.
- Citation counts and retraction status are fixed at the snapshot date.
- AI-assisted labels, where used, are disclosed and never called human gold.

## How this applies to EDUINTEL

- `nlp/classification/` claims rules should tag **limitation** sentences (explicit cues: "limitation", "limited by", "small sample", "should be interpreted with caution", "future research"), plus subtype cues from the table, with negation handling ("no limitations were…" is rare but possible).
- Present "limitation sentence detected: yes/no" as a **reporting cue** next to design cues. Never use it as a quality score, and never let "no" read as "strong".
- In the evidence profile, show the share of records that state a sample-size or design limitation **by design type**, as a descriptive statistic about reporting practice.
- The project's own limitations box follows Ross & Zaidi's four elements: limitation, implication, alternative, mitigation.

## Sources

- Ross PT, Zaidi NLB (2019). Limited by our limitations. *Perspectives on Medical Education* 8(4):261–264. https://doi.org/10.1007/s40037-019-00530-x (Crossref and OpenAlex abstract checked)
- Page MJ, et al. (2021). PRISMA 2020 statement, Table 1, items 23a–23d. *BMJ* 372:n71. https://doi.org/10.1136/bmj.n71 · https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/ (via Firecrawl)
- Hopewell S, et al. (2008). CONSORT for abstracts. *PLoS Medicine* 5(1):e20. https://doi.org/10.1371/journal.pmed.0050020
- Boutron I, et al. (2010). *JAMA* 303(20):2058. https://doi.org/10.1001/jama.2010.651
- Cheung ACK, Slavin RE (2016). *Educational Researcher* 45(5):283–292. https://doi.org/10.3102/0013189X16656615

Verified: 2026-12-03
