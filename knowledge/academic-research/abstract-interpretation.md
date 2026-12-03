# Abstract interpretation: structure, IMRaD, and findings vs interpretations

**Agent:** Scholar (`academic-research`) · **Verified:** 2026-12-03

## Why this matters

EDUINTEL reads only titles and abstracts. Its main validity risk is mistaking what authors *say* their study means for what the study *found*. A careful reader separates the reported result (numbers, direction, comparison) from the authors' interpretation, recommendation and framing.

## IMRaD: the skeleton behind most abstracts

Sollaci & Pereira (2004, *J Med Libr Assoc* 92(3):364–367; PMID 15243643, no DOI) sampled articles from the BMJ, JAMA, The Lancet and NEJM between 1935 and 1985. They found that the Introduction–Methods–Results–Discussion (IMRaD) structure began to be used in the 1940s, reached 80% in the 1970s, and was the only pattern used for original papers in the 1980s. Abstracts usually compress the same order: background/aim, method, result, conclusion. This order is a useful positional prior for a sentence classifier, but it is a convention, not a guarantee. Education and computing venues use it less strictly than medicine.

## Structured vs unstructured abstracts

**Structured abstracts** use labelled headings. Haynes et al. (1990, *Annals of Internal Medicine*, "More informative abstracts revisited") describe them for original studies as disclosing the objective, basic research design, clinical setting, participants, interventions, main outcome measurements, results and conclusions. For reviews they disclose the objective, data sources, study selection, data extraction and synthesis, and conclusions. The authors argue this helps peer review, helps readers find sound and applicable articles, and allows "more precise computerized literature searches".

For trials, **CONSORT for Abstracts** (Hopewell et al., 2008, *PLoS Medicine*) recommends a structured format and lists minimum items: objectives; trial design (e.g. allocation method, blinding); participants, numbers randomized and analysed; interventions and their effect on primary outcomes and harms; conclusions; registration; funding. Its rationale is that readers "often base their assessment of a trial solely on information in the abstract".

**Unstructured abstracts** are one paragraph without headings. They are common in education, social science and AI venues. The roles of sentences must be inferred from wording.

**Consequence for NLP:** structured abstracts make method and result cues easy to find, while unstructured ones hide them. Cue detection rates will therefore differ by venue and discipline, which is a measurement bias and not a difference in research quality (see also `docs/research-methodology.md` §5).

## Sentence roles to distinguish

| Role | Typical wording | What it can support |
|---|---|---|
| Background / motivation | "AI is increasingly used…", "little is known about…" | Nothing empirical |
| Aim / question | "This study investigates…", "We examine whether…" | What was asked, not what was found |
| Method | "A quasi-experimental design with 120 students…", "semi-structured interviews" | Design, sample and setting cues |
| **Finding (result)** | "Scores were higher in the experimental group (d = 0.45)", "No significant difference was found" | The reported result, with its comparison |
| **Interpretation** | "This suggests that…", "These results indicate…", "ChatGPT can enhance…" | The authors' reading; may go beyond the data |
| Implication / recommendation | "Teachers should…", "Policymakers need to…" | Opinion conditioned on the interpretation |
| Limitation | "The small sample limits…", "Future research should…" | Self-reported weaknesses (often incomplete) |

**Cues that separate findings from interpretations:**

- Findings usually carry numbers, statistics (p, d, g, CI, N), past-tense reporting verbs ("showed", "was found", "increased") and an explicit comparison.
- Interpretations usually carry hedges ("suggest", "may", "indicate", "appear"), modal verbs, generalisations to a population beyond the sample, and present-tense general claims ("AI chatbots improve learning").
- Recommendations use deontic modals ("should", "need to", "must").

## Pitfalls

1. **Conclusion stronger than result.** Boutron et al. (2010, *JAMA*) found that in 72 trials with non-significant primary outcomes, abstract conclusions contained "spin" in 58.3% (see `../evidence-expert/causal-language-and-spin.md`). Treat the conclusion sentence as the least reliable sentence.
2. **Outcome switching in the abstract.** The abstract may report a favourable secondary outcome and omit the primary one. Abstract-only reading cannot detect this.
3. **Missing comparison.** "Students improved" without a comparison group describes change over time, not an effect.
4. **Self-reported perceptions presented as outcomes.** "Students found ChatGPT helpful" is a perception finding, not a learning outcome.
5. **No abstract or fragments.** OpenAlex notes that abstract coverage varies by year and that it holds abstracts only as an inverted index. A reconstructed abstract may differ from the publisher's typeset version.

## How this applies to EDUINTEL

- The claim layer (`nlp/classification/` claims and limitations rules) should tag each sentence with a role (background, aim, method, finding, interpretation, recommendation, limitation) **before** any causal or sentiment analysis. Evaluative tone (VADER) must be read only on finding sentences, and even then as exploratory.
- UI copy follows the rule in `docs/research-methodology.md` §4: show "reported finding (author's words)" and attribute interpretations to the authors ("the authors conclude…").
- A positional prior (later sentences are more often findings or conclusions) is acceptable as one feature, but it must be evaluated on the held-out benchmark (60–100 abstracts) and must not decide the label on its own.
- Labelled section headings (for example "Results:" or "Conclusions:") are a high-precision cue. Record whether an abstract is structured as a metadata field so error analysis can be stratified by it.

## Sources

- Sollaci LB, Pereira MG (2004). The introduction, methods, results, and discussion (IMRAD) structure: a fifty-year survey. *J Med Libr Assoc* 92(3):364–367. PMID 15243643; PMC442179. (No DOI; metadata and abstract checked via OpenAlex W2108346833)
- Haynes RB, Mulrow CD, Huth EJ, Altman DG, et al. (1990). More informative abstracts revisited. *Annals of Internal Medicine* 113(1):69–76. https://doi.org/10.7326/0003-4819-113-1-69 (Crossref and OpenAlex abstract checked)
- Hopewell S, Clarke M, Moher D, et al. (2008). CONSORT for reporting randomized controlled trials in journal and conference abstracts: explanation and elaboration. *PLoS Medicine* 5(1):e20. https://doi.org/10.1371/journal.pmed.0050020 (Crossref and OpenAlex abstract checked)
- Boutron I, et al. (2010). Reporting and interpretation of randomized controlled trials with statistically nonsignificant results for primary outcomes. *JAMA* 303(20):2058. https://doi.org/10.1001/jama.2010.651 (Crossref and OpenAlex abstract checked)
- OpenAlex, Works attributes (`abstract_inverted_index`): https://help.openalex.org/data/works/attributes/ (read via Firecrawl)

Verified: 2026-12-03
