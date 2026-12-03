# EDUINTEL — Advanced NLP Methods: Assessment and Version 1 Selection

**Which methods beyond the core NLTK + spaCy pipeline are worth building, and which should wait**
Version 1 design document · sources verified 2026-12-03

---

## 1. Research question

Which advanced text-analysis methods add real, defensible value to a **descriptive research map** of about 2,500 AI-in-education abstracts? Which can run inside a **Netlify static-site build** next to NLTK and spaCy? Which belong to a future version?

The methods assessed are: TF-IDF, topic modelling (LDA, NMF), clustering, keyword extraction (RAKE, YAKE vs TF-IDF), text similarity and near-duplicate detection, temporal trend analysis, citation networks, knowledge graphs, research-gap mapping, claim and evidence extraction, and research-method classification.

Each method is judged on five criteria:

- **(a)** what it is;
- **(b)** its value for EDUINTEL;
- **(c)** cost and complexity;
- **(d)** Netlify build feasibility;
- **(e)** verdict: V1 or Future.

---

## 2. Detailed findings

### 2.0 Build-environment baseline (measured, not assumed)

- The project virtual environment already contains **numpy 2.5.5** (a spaCy dependency) plus **spaCy** (about 122 MB on disk), **en_core_web_sm** (about 15 MB) and **NLTK** (about 11 MB).
- **scikit-learn 1.9.1** (BSD-3-Clause; PyPI, 2026-12-03) is about a 9.2 MB wheel for CPython 3.12 manylinux x86-64. It depends on numpy, **scipy** (35.3 MB wheel), joblib, threadpoolctl and narwhals.
- Measured install in a clean Python 3.13 virtual environment (2026-12-03): `sklearn` 32 MB + `scipy` 81 MB + `scipy.libs` 30 MB + small dependencies. **The incremental cost on top of the existing spaCy stack is roughly 145 MB on disk, mostly scipy.** This is build-time only, because nothing from it ships to the browser.
- **Measured runtime** on this 4-core container: 2,500 synthetic 200-word documents, scikit-learn 1.9.1, worst-case unstructured random vocabulary of 6,000 terms.

  | Step | Time |
  |---|---|
  | `TfidfVectorizer` (uni+bigrams, min_df=3) | 1.1 s |
  | All-pairs sparse cosine | 0.3 s |
  | NMF, k = 15 | 2.5 s |
  | KMeans, k = 15 | 0.8 s |
  | LDA (batch, 20 iterations, k = 15) | 19.5 s |

  Real abstracts will differ, but the order of magnitude is clear: **everything except LDA takes seconds, and LDA takes tens of seconds.**
- Netlify community and support posts state a **default build-command timeout of 15 minutes**, which can be raised on request (Netlify Support Forums 2019 and 2022). This is not an official docs page, and the limit should be re-checked on the current plan. spaCy parsing of 2,500 abstracts with `en_core_web_sm` is the dominant cost, not scikit-learn.
- **Alternatives considered:**
  - **gensim 4.4.0**: 27.9 MB wheel, **LGPL-2.1**, needs scipy as well. It duplicates what scikit-learn offers for LDA and NMF.
  - **yake 0.7.3**: LGPLv3; pulls in networkx, jellyfish, segtok and tabulate.
  - **rake-nltk 1.0.6**: MIT, tiny; depends only on NLTK.
  - **networkx 3.7**: BSD-3-Clause, about a 2.1 MB pure-Python wheel.

**Architecture recommendation:** run all heavy computation at build time (or locally, committing the versioned JSON outputs, with Netlify only rebuilding the site). Ship **only precomputed JSON** to the browser. The in-browser Pyodide "Analyze your own research" tool stays NLTK-only plus exported rule patterns. It must not load scikit-learn.

### 2.1 TF-IDF

- **What it is:** term weight = term frequency × log inverse document frequency. It highlights words frequent in one document or group but rare across the corpus.
- **Value:** high. It is the foundation for distinctive terms per dimension, per year and per design ("what vocabulary distinguishes integrity papers?"), for similarity, for NMF and for clustering. It is easy to explain to a reader.
- **Cost:** very low. `TfidfVectorizer(sublinear_tf=True, min_df=3, max_df=0.8, ngram_range=(1,2))` with the project's NLTK stopwords plus the domain stopword list. Alternatively, hand-roll it from NLTK `FreqDist` in about 30 lines (useful pedagogically and zero-dependency).
- **Netlify:** trivial.
- **Verdict: V1.** Use the lemmatised tokens from spaCy so that TF-IDF and the NLTK frequencies share one vocabulary.

### 2.2 Topic modelling: LDA and NMF

- **What it is:**
  - **LDA** (Blei, Ng & Jordan 2003, JMLR) is a probabilistic generative model. Each document is a mixture of topics, and each topic is a distribution over words. It is fitted on raw counts.
  - **NMF** (Lee & Seung 1999, Nature, doi:10.1038/44565) factorises the non-negative TF-IDF matrix into document–topic and topic–term matrices.
- **Value:** medium. It can reveal emergent themes that the 12 fixed dimensions miss ("prompt engineering", "medical education chatbots"), which is useful for gap-spotting. **Risks:** topics are unstable across random seeds and choices of k. Labelling them is subjective. Readers may mistake topics for real categories.
- **Cost:** low to medium. NMF is fast and deterministic with `init="nndsvda", random_state` fixed, and gives sharper topics on short texts. LDA is slower (about 20 s measured) and sensitive to hyperparameters. Choosing k requires coherence or stability checks.
- **Netlify:** feasible with scikit-learn. gensim is not needed.
- **Verdict: V1 (NMF only, one fixed k, exploratory panel).** Report a stability check, for example the Jaccard overlap of top-10 terms across 5 seeds. Show the top terms and the 3 most representative abstracts per topic. **LDA → Future** (as a comparison or robustness check).

### 2.3 Clustering

- **What it is:** grouping documents by vector similarity, for example KMeans on TF-IDF or NMF vectors, or agglomerative clustering on cosine distance.
- **Value:** low to medium for V1. It largely duplicates NMF topics (each document's argmax topic is already a hard clustering) and the 12 rule-based dimensions. A 2-D projection "map of papers" is visually attractive but invites over-interpretation of distances.
- **Cost:** low computationally (0.8 s). The cost is in interpretation and in choosing k.
- **Netlify:** trivial.
- **Verdict: Future.** In V1, use NMF argmax as the only data-driven grouping.

### 2.4 Keyword extraction: RAKE, YAKE vs TF-IDF

- **What it is:**
  - **RAKE** (Rose et al. 2010, doi:10.1002/9780470689646.ch1) splits text on stopwords and punctuation into candidate phrases and scores them by word degree and frequency.
  - **YAKE** (Campos et al. 2020, Information Sciences, doi:10.1016/j.ins.2019.09.013) is unsupervised and single-document, and uses local statistical features (casing, position, frequency, context dispersion).
  - **TF-IDF top terms** are corpus-relative.
- **Value:** EDUINTEL already has **spaCy noun chunks** and **NLTK collocations (PMI / likelihood ratio)**. These produce multi-word research concepts and are explainable. Per-document keyphrases add some value on record cards. Corpus-level "distinctive terms" come better from TF-IDF.
- **Cost / licence:** rake-nltk is MIT and NLTK-only. yake is LGPLv3 with extra dependencies. A noun-chunk + TF-IDF ranking ("the noun chunks of this abstract, ranked by their corpus IDF") is about 20 lines, needs no new dependency, and yields grammatical phrases.
- **Verdict: V1 = noun-chunk × TF-IDF keyphrases** (no new dependency). **RAKE/YAKE → Future**, only if an evaluation shows a gain.

### 2.5 Text similarity and near-duplicate detection

- **What it is:** cosine similarity of TF-IDF vectors (title + abstract), optionally character n-grams for robustness to typos.
- **Value:** high. (1) **De-duplication** across OpenAlex and ERIC and of preprint vs published versions (see the de-duplication pipeline in `research-methodology.md` §2.5). (2) A **"related records"** list on each record card (top 5 neighbours), which helps exploration without asserting anything causal.
- **Cost:** very low. 2,500² sparse cosine took about 0.3 s. Store only the top-k neighbours per record above a floor (for example 0.2) to keep the JSON small (2,500 × 5 pairs).
- **Netlify:** trivial.
- **Verdict: V1** (de-duplication and related records). Label near-duplicate pairs above 0.9 for review. Never auto-merge without a DOI match or a title + year + author check.

### 2.6 Temporal trend analysis

- **What it is:** counts and shares over publication year, by dimension, design, entity (for example "ChatGPT") and term. NLTK `ConditionalFreqDist` keyed by year is already planned.
- **Value:** high and easy to understand, for example the post-2023 shift towards generative AI. **Key pitfall:** raw counts grow with total publishing volume, and the latest year is always incomplete (indexing lag). Show **shares** (proportion of that year's corpus) as well as counts. Shade the current or partial year. Never extrapolate.
- **Cost:** very low (pandas-free Python or numpy).
- **Verdict: V1**, with normalised shares, a partial-year marker, and minimum-N suppression (do not plot a share when the year has fewer than about 20 records).

### 2.7 Citation networks (OpenAlex)

- **What it is:** OpenAlex work records include `referenced_works` (a list of OpenAlex IDs), `referenced_works_count`, `cited_by_count` and `counts_by_year` (all confirmed on live API records 2026-12-03). Edges *within the corpus* form a directed citation graph. Co-citation and bibliographic coupling are derived graphs.
- **Value:** medium. In-corpus "most cited by other EDUINTEL records" surfaces foundational works (for example ITS meta-analyses). Bibliographic coupling can find intellectual clusters. **Caveats:** citation counts measure attention, not validity. The retracted ChatGPT meta-analysis (doi:10.1057/s41599-025-04787-y) still showed 806 OpenAlex citations on 2026-12-03. Counts also differ across databases (Visser et al. 2021). ERIC records lack reference lists, so the graph is OpenAlex-only and incomplete.
- **Cost:** low for in-corpus edges, because `referenced_works` is already in the fetched records. Fetching external nodes multiplies API calls. Graph layout for display needs a JS library (for example a force layout), which adds front-end complexity.
- **Netlify:** feasible (networkx is pure Python, BSD).
- **Verdict:** **V1 = `cited_by_count` shown as metadata (with "as of snapshot date") plus an "in-corpus citations" count per record.** **Interactive citation graph → Future.**

### 2.8 Knowledge graphs (entity co-occurrence)

- **What it is:** nodes = entities from spaCy NER + EntityRuler (AI systems, outcomes, populations, policy bodies). Edges = co-occurrence in the same sentence or abstract, weighted by count or PMI. Edges can optionally be typed by dependency relations ("ChatGPT → improve → writing").
- **Value:** medium. It is good for navigation ("what outcomes are discussed with chatbots?"). **Serious risk:** a co-occurrence edge looks like a relationship, and readers infer "X affects Y". An edge "ChatGPT — critical thinking" can come equally from "ChatGPT improved critical thinking", "ChatGPT may undermine critical thinking", and "we did not measure critical thinking".
- **Cost:** medium. Entity normalisation (ChatGPT / GPT-4 / "the chatbot") and a layout UI.
- **Verdict:** **V1 = a tabular "entity co-occurrence explorer"** (pairs, counts, click-through to the source sentences). It carries a fixed caption: *"Co-occurrence means mentioned together, not that one affects the other."* **Graph visualisation and typed relations → Future.** Typed relations should be shown only as quoted sentences with polarity, hedging and negation tags.

### 2.9 Research-gap mapping

- **What it is:** a cross-tabulation such as **dimension × population (K-12 / higher ed / teachers / adult & vocational) × design (experimental / non-experimental / qualitative / review / non-empirical)**. Each cell gives the record count. Low or zero cells indicate *under-studied in this corpus*. "Future research should…" sentences are collected per cell.
- **Value:** high. This is EDUINTEL's most distinctive contribution, and it uses data already produced by the core pipeline.
- **Cost:** low. It depends on the quality of the population and design classifiers.
- **Pitfalls:** a low count can be a **retrieval artefact** (search-string coverage, English-only, abstract availability) or a **classifier miss**, not a true gap. Cells should show counts with the classifier confidence mix and link to the records.
- **Verdict: V1.** Label it "**Apparent gaps in this corpus**", not "research gaps". Suppress colour intensity for cells whose classification confidence is mostly low.

### 2.10 Claim and evidence extraction

- **What it is:** sentence-level rule-based tagging using cue phrases:
  - *finding* cues: "results show/indicate/revealed", "we found", "was significantly", "outperformed";
  - *interpretation* cues: "suggest", "imply", "may", "could", "indicate that … can";
  - *limitation* cues: "limitation", "small sample", "generalizab*", "caution";
  - *future work* cues: "future research", "further studies";
  - *hedging* lexicon (Hyland 1998, *Hedging in Scientific Research Articles*, doi:10.1075/pbns.54): may, might, could, suggest, appear, possibly, likely;
  - *boosters*: clearly, demonstrate, prove, significantly;
  - *negation*: spaCy `neg` dependency plus the NLTK negation list;
  - *verb class*: causal vs associational (see `research-methodology.md` §2.9).

  Structured abstracts (with RESULTS: or CONCLUSIONS: headings) give strong positional cues.
- **Value:** very high. It is the core of EDUINTEL's "finding vs interpretation vs limitation" principle.
- **Cost:** medium (lexicon curation and evaluation). Compute is trivial.
- **Verdict: V1**, rule-based, with every tag showing its matched cue. It must be evaluated on a hand-labelled sentence sample (for example 300 sentences), with per-class precision and recall published.

### 2.11 Research-method (study design) classification

- **Rule-based with confidence** (`research-methodology.md` §2.7): uses explicit design terms plus indirect cues, a precedence order, negation and "future" scope handling, and outputs high / medium / low / unclassified. It is transparent (shows the matched cues), needs no training data, and is reproducible.
- **Supervised** (for example logistic regression on TF-IDF features): needs a few hundred labelled abstracts per class for the rare classes (RCT, DBR, meta-analysis). Labelling is the bottleneck. It is less explainable and may learn topical shortcuts (for example "ChatGPT" → survey) instead of design cues.
- **Verdict: V1 = rule-based with confidence and abstention**, evaluated on the gold sample. **Supervised → Future.** Once the gold set exists, a TF-IDF + logistic regression baseline can be compared with the rules, and the comparison is a good report section. Its outputs must not replace the rule cues in the interface unless they can show evidence passages.

### 2.12 Summary matrix

| Method | Value | Cost | New dependency | Netlify | Verdict |
|---|---|---|---|---|---|
| TF-IDF | High | Very low | scikit-learn (or none if hand-rolled) | Yes | **V1** |
| NMF topics | Medium | Low | scikit-learn | Yes (about 2.5 s) | **V1 (exploratory)** |
| LDA topics | Medium | Medium | scikit-learn | Yes (about 20 s) | Future |
| Clustering / 2-D map | Low–medium | Low | scikit-learn | Yes | Future |
| Keyphrases: noun-chunk × IDF | Medium | Very low | none | Yes | **V1** |
| RAKE / YAKE | Low–medium | Low | rake-nltk (MIT) / yake (LGPLv3) | Yes | Future |
| Cosine similarity / near-duplicates / related records | High | Very low | scikit-learn | Yes (about 0.3 s) | **V1** |
| Temporal trends (normalised) | High | Very low | none | Yes | **V1** |
| Citation metadata + in-corpus citation count | Medium | Low | none | Yes | **V1** |
| Interactive citation network | Medium | Medium–high | networkx + JS graph lib | Yes | Future |
| Entity co-occurrence table | Medium | Low–medium | none | Yes | **V1 (table, with caveat)** |
| Knowledge-graph visualisation / typed relations | Medium | High | JS graph lib | Yes | Future |
| Gap matrix (dimension × population × design) | High | Low | none | Yes | **V1** |
| Claim / hedging / limitation extraction (rules) | Very high | Medium | none | Yes | **V1** |
| Design classification (rules + confidence) | High | Medium | none | Yes | **V1** |
| Design classification (supervised) | Medium | High (labelling) | scikit-learn | Yes | Future |

---

## 3. Technical implications

1. **One new build dependency at most: scikit-learn**, pinned (`scikit-learn==1.9.1` at the time of writing, with its scipy pulled transitively and pinned via a lock file). Everything else uses NLTK, spaCy and the standard library. gensim, yake and networkx are not needed for V1.
2. **Shared preprocessing:** spaCy lemmas → filtered tokens are computed once and cached to `build/tokens.jsonl`. TF-IDF, NMF, keyphrases and trends all read the cache, so the expensive spaCy pass runs once.
3. **Determinism:** fix `random_state` for NMF. Sort documents by ID before vectorising. Record the library versions and parameters in `data/pipeline_manifest.json`.
4. **Output size budget:** do not ship full matrices. Ship the top-N terms per group, the top-5 neighbours per record, document–topic weights rounded to 2 decimals, and only the non-zero cells of the gap matrix. Target under about 5 MB of JSON in total for 2,500 records.
5. **Evidence-linked outputs:** every derived artefact (topic, keyphrase, claim tag, design label, co-occurrence pair) links back to record IDs and, where sentence-level, to character offsets, so the interface can show the source passage.
6. **The browser stays light.** No scikit-learn or spaCy in Pyodide. The in-browser analyser uses NLTK plus the exported JSON rule lexicons (design cues, hedges, claim cues) so that its behaviour matches the build-time rules.
7. **Build time:** spaCy dominates. Use `nlp.pipe(batch_size=64)` and disable unneeded components per pass. If the 15-minute default build timeout becomes tight, precompute locally and commit the versioned outputs, and let Netlify only render the site.

---

## 4. Implementation recommendations: the minimal, defensible V1 set

**V1 (build now):**

1. **TF-IDF distinctive terms** per dimension, year band and design (scikit-learn `TfidfVectorizer`, or hand-rolled as a teaching variant).
2. **Cosine similarity** for (a) near-duplicate flagging in the de-duplication step and (b) "related records" on each record card.
3. **Noun-chunk × IDF keyphrases** per record (no new dependency).
4. **Normalised temporal trends** (counts + shares, partial-year marker, minimum-N suppression).
5. **Rule-based claim / hedging / limitation / causal-vs-associational tagging** with matched cues shown, evaluated on a labelled sentence sample.
6. **Rule-based study-design classification with confidence and abstention**, evaluated on a labelled abstract sample.
7. **Gap matrix** (dimension × population × design) labelled "apparent gaps in this corpus".
8. **NMF topics (one fixed k, seed-stability reported)** as an "Exploratory themes" panel.
9. **Citation metadata** (`cited_by_count` with snapshot date, in-corpus citation count, retraction flag) and an **entity co-occurrence table** with the "not causation" caption.

**Future enhancements (documented, not built):** LDA comparison; clustering and 2-D maps; RAKE/YAKE evaluation; interactive citation and co-citation networks; knowledge-graph visualisation with typed relations; a supervised design classifier compared with the rules; embedding-based similarity (sentence-transformers, too heavy for the build and not needed at this scale); full-text analysis.

**Why this set is defensible:** each V1 method (a) is explainable to a non-specialist, (b) produces outputs traceable to source sentences, (c) has a stated evaluation or stability check, and (d) adds at most one well-established BSD-licensed build dependency. Methods that mainly produce attractive but easily over-read visuals (2-D maps, force graphs) are deferred.

---

## 5. Limitations and uncertainties

- **Runtime figures come from synthetic random text** on a 4-core container. Real abstracts have more structure (NMF and LDA usually converge differently) and the Netlify build machine may be slower. Treat the figures as order-of-magnitude only.
- **The 15-minute build timeout** comes from Netlify support-forum posts (2019, 2022), not from current official documentation. Check it against the current plan.
- **Package versions and sizes** are PyPI values on 2026-12-03 and will change. Pin and record them.
- **Topic models are unstable and interpretively loaded.** Labels assigned by the team are judgements.
- **Rule-based extractors** have unknown precision and recall until evaluated. Hedging is genre-dependent: "may" in a methods sentence is not a hedge on a claim.
- **Abstract-only text** limits every method. Claim extraction captures what authors *chose to report*, not what the study found in full.
- **Citation data** (OpenAlex) are incomplete for some publishers, absent for ERIC-only records, and change over time.
- **The English-only corpus** limits all lexicons and models (see `ethics-and-responsible-research.md`).

---

## 6. Sources (verified 2026-12-03)

- scikit-learn on PyPI (version 1.9.1, BSD-3-Clause, dependencies, wheel size): https://pypi.org/project/scikit-learn/
- scipy on PyPI (1.18.1, wheel size): https://pypi.org/project/scipy/ · gensim (4.4.0, LGPL-2.1): https://pypi.org/project/gensim/ · yake (0.7.3, LGPLv3): https://pypi.org/project/yake/ · rake-nltk (1.0.6, MIT): https://pypi.org/project/rake-nltk/ · networkx (3.7, BSD-3-Clause): https://pypi.org/project/networkx/
- scikit-learn documentation, TfidfVectorizer / NMF / LatentDirichletAllocation: https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting · https://scikit-learn.org/stable/modules/decomposition.html
- Blei DM, Ng AY, Jordan MI (2003). Latent Dirichlet Allocation. *Journal of Machine Learning Research* 3:993–1022. https://www.jmlr.org/papers/v3/blei03a.html
- Lee DD, Seung HS (1999). Learning the parts of objects by non-negative matrix factorization. *Nature*. https://doi.org/10.1038/44565
- Rose S, Engel D, Cramer N, Cowley W (2010). Automatic Keyword Extraction from Individual Documents. In *Text Mining: Applications and Theory*. Wiley. https://doi.org/10.1002/9780470689646.ch1
- Campos R, et al. (2020). YAKE! Keyword extraction from single documents using multiple local features. *Information Sciences*. https://doi.org/10.1016/j.ins.2019.09.013
- Hutto CJ, Gilbert E (2014). VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text. *Proc. ICWSM*. https://doi.org/10.1609/icwsm.v8i1.14550
- Hyland K (1998). *Hedging in Scientific Research Articles*. John Benjamins. https://doi.org/10.1075/pbns.54
- OpenAlex Works attributes (referenced_works, cited_by_count, abstract_inverted_index): https://help.openalex.org/data/works/attributes/ (fields also confirmed on live API records, e.g. https://api.openalex.org/works/doi:10.3102/0034654315581420)
- Visser M, van Eck NJ, Waltman L (2021). Large-scale comparison of bibliographic data sources. *Quantitative Science Studies*. https://doi.org/10.1162/qss_a_00112
- Retracted example: Wang J, Fan W (2025). https://doi.org/10.1057/s41599-025-04787-y (Crossref title prefix "RETRACTED ARTICLE"; OpenAlex `is_retracted: true`)
- Netlify build timeout (community/support guidance): https://answers.netlify.com/t/support-guide-how-long-should-netlify-builds-take/151 · https://answers.netlify.com/t/build-timeout-and-node-settings/52546 · Build configuration docs: https://docs.netlify.com/build/configure-builds/overview/

---

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| scikit-learn 1.9.1 is BSD-3-Clause, about a 9.2 MB wheel, and depends on numpy, scipy, joblib, threadpoolctl and narwhals | **Verified fact** (2026-12-03) | PyPI JSON API |
| scikit-learn + scipy add about 145 MB installed on top of numpy | **Measured** (clean venv, Python 3.13) | Local install |
| TF-IDF about 1 s, NMF about 2.5 s, cosine about 0.3 s, KMeans about 0.8 s, LDA about 20 s for 2,500 × 200-word docs | **Measured on synthetic data** (indicative only) | Local benchmark |
| gensim is LGPL-2.1, yake is LGPLv3, rake-nltk is MIT, networkx is BSD-3-Clause | **Verified fact** | PyPI |
| OpenAlex exposes `referenced_works`, `cited_by_count`, `counts_by_year` and `is_retracted` | **Verified fact** | Live OpenAlex API responses |
| Netlify default build timeout is 15 minutes | **Reported by Netlify staff on the support forum**; not confirmed in current official docs | Forum posts |
| A retracted 2025 ChatGPT meta-analysis still had 806 OpenAlex citations | **Verified fact** (snapshot 2026-12-03) | OpenAlex |
| The V1 set (TF-IDF, cosine, noun-chunk keyphrases, normalised trends, rule-based claim and design tagging, gap matrix, NMF, citation metadata, co-occurrence table) | **Recommendation** | §4 |
| Defer LDA, clustering maps, RAKE/YAKE, graph visualisations and supervised classification | **Recommendation** | §2.12 |
| Ship only precomputed JSON (under about 5 MB) and no scikit-learn in the browser | **Recommendation** | §3 |
| Evaluation sample sizes (about 300 sentences, about 150–200 abstracts) | **Recommendation** (pragmatic, not statistically derived) | §2.10–2.11 |
