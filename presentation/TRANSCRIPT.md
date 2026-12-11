# EDUINTEL — presenter transcript

**Jacob Ignatius Lain** · NLP Final Project · December 11, 2026

Slide-by-slide script for `presentation/EDUINTEL.pptx` (also in each slide's speaker notes). Target length about 26 minutes; times are guides. Every number is generated from the project's built data (snapshot 2026-12-04), so it matches the slides exactly.

## Slide 1 — EDUINTEL (title)

*About 0:45 · cumulative 0:45*

Good morning. My name is Jacob Ignatius Lain, and today I am presenting EDUINTEL, the AI in Education Research, Evidence, Impact and Ethics Intelligence Platform.

EDUINTEL is a natural-language-processing system that reads 3,555 research abstracts about artificial intelligence in education and turns them into a public, interactive research map. It is live at nlpfinal-eduintel.netlify.app.

One convention before I begin: every slide carries the same coloured tags that the application puts on its own panels — NLTK, spaCy, rule-based, measured, or caution — so you always know which method produced a number, and how much weight it can bear.

## Slide 2 — Executive summary

*About 1:15 · cumulative 2:00*

Here is the whole talk in four points.

What: a descriptive map of 3,555 abstracts from OpenAlex and ERIC, organised into 18 research categories.

How: spaCy, with 818 custom entity patterns, and NLTK run at build time; NLTK also runs privately inside the visitor's browser.

What we found: surveys outnumber randomised controlled trials 615 to 15; 42.1 percent of abstracts never state who was studied; and 61.1 percent contain no detectable result sentence.

And how confident we are: accuracy is measured on a frozen benchmark, it is modest — entity F1 of 0.587 — and every figure is published with that uncertainty attached.

## Slide 3 — A research map, not a verdict

*About 1:00 · cumulative 3:00*

The most important design decision in this project is what EDUINTEL does not claim.

It shows what the literature studies, how it studies it, what authors report in their own words, and where evidence looks thin or conflicting. It never claims that an AI intervention works, it is not a systematic review or a meta-analysis, it never treats co-occurrence as causation, and it never calls an empty cell a proven gap.

That discipline is enforced in the language of the site itself: we write "N records in this corpus mention X", never "research shows X", and an independent audit scanned every page for overclaiming.

## Slide 4 — The corpus in five numbers

*About 1:00 · cumulative 4:00*

The corpus in five numbers. We identified 4,000 records — 3,000 from OpenAlex out of 28,725 reported matches, and 1,000 from ERIC out of 11,549. So this is a sample, not a census, and I will return to that.

After screening, 3,555 records remain. spaCy segmented them into 30,072 sentences and extracted 51,131 entity mentions, which the classifiers organise into 18 research categories. 6 retracted works were excluded and are listed openly on the site.

## Slide 5 — From 4,000 records to the map

*About 1:15 · cumulative 5:15*

This is the record flow, laid out like a PRISMA 2020 diagram — though, to be clear, EDUINTEL is not a PRISMA-compliant review.

31 records were duplicates or retracted. 167 failed the acquisition rules: abstracts that were too short, the wrong document type, or non-English metadata. 164 ERIC records mentioned AI only in passing.

The 83 language exclusions deserve a comment, because they came from the NLP itself. An exploratory topic model produced a topic made entirely of Indonesian function words. Investigating it showed that 83 abstracts labelled English by the source were in fact Korean, Arabic, Russian, Indonesian and other languages. We added two explicit build-time rules, and every exclusion is counted in the published flow.

## Slide 6 — Where Python actually runs: three environments

*About 1:15 · cumulative 6:30*

A common mistake with Python on static hosting is to assume it runs everywhere. In EDUINTEL there are three distinct environments.

First, a local build: Python 3.13 with NLTK, spaCy and scikit-learn processes the full abstracts and writes 94 JSON files.

Second, Netlify: it runs no NLP and no server. It runs an offline verification of the committed data, then serves static files only.

Third, the visitor's browser, where Pyodide — Python compiled to WebAssembly — runs NLTK in a background worker. spaCy cannot run there, so the browser applies our spaCy patterns through a small, clearly labelled JavaScript matcher.

Each environment was verified separately.

## Slide 7 — NLTK: tone is measured per sentence, never per paper

*About 1:30 · cumulative 8:00*

NLTK provides the lexical layer: tokenisation, a stop-word list that deliberately keeps negations like "not" and "no", collocations ranked by likelihood ratio — the top pair is "artificial intelligence" — hedging and negation cues, and lexical diversity.

The two numbers on the right explain a key methodological choice. If you score whole abstracts with VADER, the median is 0.959: almost everything looks strongly positive, because abstracts are written to sound positive. Scored sentence by sentence, the median is 0.34, with a real distribution.

So EDUINTEL measures tone only per sentence, labels it exploratory everywhere, and never treats positive tone as evidence that anything works.

## Slide 8 — spaCy: custom entities for an education vocabulary

*About 1:15 · cumulative 9:15*

spaCy provides the structural layer. Off-the-shelf models know people and organisations, not "quasi-experiment" or "K-12 students". So we wrote 818 EntityRuler patterns across seven custom labels — AI systems, education technologies, research methods, learning outcomes, populations, policy frameworks and datasets — and placed them before the statistical recogniser.

The result: 81.5 percent of all emitted entities come from our patterns. spaCy also extracts 1,063 subject–verb–object claim phrasings from 656 records, and draws dependency parses with lemmas on the methodology page.

Two safeguards: extracted claims are labelled as wording, not evidence, and personal names are never published.

## Slide 9 — What the research covers: 18 categories

*About 1:00 · cumulative 10:15*

Here is what the research covers. The largest categories are personalised learning with 673 records, institutional governance with 552, and learning achievement with 549.

At the other end, knowledge retention has only 14 records and teacher workload 33; the site marks both as a thin evidence base.

Note that 1,004 records, 28.2 percent, receive no category. The classifier abstains rather than guess, and its categories reach a micro-F1 of 0.56, so these bars are approximate.

## Slide 10 — Who is studied: universities dominate

*About 1:00 · cumulative 11:15*

Who is being studied? Higher education dominates with 1,148 records, followed by teachers with 926. K-12 learners appear in 343 records, and special-needs and adult learners far less.

The red bar is, to me, one of the most important findings: 1,497 abstracts — 42.1 percent — never say who was studied. That is a reporting gap in the literature itself, and it limits what any synthesis can conclude about which learners a result applies to.

## Slide 11 — How the research is done: surveys far outnumber trials

*About 1:15 · cumulative 12:30*

How is the research done? Surveys lead with 615 records, followed by qualitative studies with 413 and systematic reviews with 234.

Randomised controlled trials: 15. Quasi-experiments add 169.

This matters because causal claims about whether AI improves learning need experimental designs, and in this sample they are rare. The design classifier reaches 0.563 accuracy on our benchmark, which is why the slide reminds you that the bars are approximate.

## Slide 12 — When it was published: a field that exploded after 2022

*About 0:45 · cumulative 13:15*

Publication years show a field that exploded after 2022: 1,056 records from 2025 and 1,436 from the still-incomplete 2026, against single digits before 2018.

Read this with care. Part of the growth is real, following generative AI; part comes from how the sample was drawn, because sampling fractions differ by year. The site labels the corpus a seeded sample, not a census, and suppresses yearly shares where there are too few records.

## Slide 13 — Themes and connections: topics and the entity graph

*About 1:00 · cumulative 14:15*

On the left are ten exploratory topics from non-negative matrix factorisation, chosen for stability. They read as recognisable themes — generative AI in higher education, language learning, teacher professional development, technology-acceptance surveys — but they are word lists, not findings.

On the right, the knowledge graph links 104 entities through 1,119 co-occurrence relationships. Surveys, higher education and ChatGPT are the most connected. Every link can be traced to the records behind it, and the site states plainly that co-occurrence is not causation.

## Slide 14 — What authors report, and where evidence is thin

*About 1:15 · cumulative 15:30*

What do authors report? Among result sentences the classifier could read, 491 records report a positive direction, 79 a null result and 52 a negative one, while 661 are unclear. 2,173 records have no detectable result sentence at all.

These are not votes: positive wording is shaped by publication bias, and direction detection is not yet benchmarked — the site says so.

The site also surfaces 26 groups of findings worded in opposite directions, 305 future-work sentences, and a gap matrix. That matrix flags zero cells: only 4 met the low-count rule, and all were low-confidence. That is a property of this sample and these thresholds, not a claim about the literature.

## Slide 15 — Analyze your own research, privately

*About 1:00 · cumulative 16:30*

Visitors can also analyse their own text. You paste an abstract, and NLTK runs inside your browser: it tokenises the text, scores the tone of each sentence, and marks hedges and negation.

Three measured facts: the first visit loads in about 5.2 seconds and downloads 7.63 mebibytes, once. The results are identical to the build-time Python, field for field. And a privacy test that pastes a unique marker string found it in zero network requests — the text never leaves the page.

## Slide 16 — How accuracy was measured

*About 1:15 · cumulative 17:45*

Now to the question a careful reviewer should ask first: how good is the NLP?

We drew 80 abstracts from a held-out split that never overlaps development data, and froze them before any scoring. Two independent annotation passes labelled them against written guidelines; their agreement, on the chart, ranges from a kappa of 0.764 for categories to 0.924 for sentence roles, with an entity span F1 of 0.904. Six hundred and seventy disagreements were adjudicated by written rules, and there were 3 scoring runs, every one counted and none used for tuning.

The honest limit: these are AI-assisted reference labels, not human gold. A blinded re-adjudication of 60 decisions by an independent person is prepared to measure adjudicator bias.

## Slide 17 — Measured accuracy: modest, and reported as it is

*About 1:15 · cumulative 19:00*

And here are the results, reported as they are. Entity extraction reaches an F1 of 0.587, with precision 0.722 and recall 0.494: what it finds is usually right, but it misses about half. Study design accuracy is 0.563, categories 0.56, sentence roles 0.443, hedges 0.612 and negation 0.647.

These are modest numbers on difficult academic text. The value of the project is that they are measured, published next to every chart, and not hidden behind a polished interface. The main errors — missed group nouns and acronyms, and sentences defaulting to background — point directly at the next round of improvements.

## Slide 18 — Built by an 18-agent team, checked like a product

*About 1:00 · cumulative 20:00*

The project was organised as an 18-role specialist team, as the assignment brief required, with dedicated NLTK and spaCy experts, 39 shared skills and 146 sourced knowledge notes. Every task ended with a written handoff, and work went through paired peer reviews and an independent whole-project audit.

Quality is measured, not asserted: 844 automated Python tests pass with none failing, the site tests pass 137 of 137, the chart tests 543 of 543, and an accessibility scan found zero violations. On the live site, 29 of 32 checklist items pass, with no failures.

## Slide 19 — From local build to a live, verified site

*About 1:00 · cumulative 21:00*

Deployment follows from a licensing constraint. The full abstracts may be copyrighted, so they never enter the public repository. The NLP build therefore runs locally; only its output — the same excerpts the site shows — is committed.

Netlify then runs an offline verification before publishing. It refuses to deploy if any file is missing, hand-edited or out of schema, or if any excerpt exceeds 100 words. The production site was confirmed through the Netlify API, with strict security headers and zero console errors across 48 live page loads.

## Slide 20 — Ethics by design

*About 1:00 · cumulative 22:00*

Ethics was designed in, not added at the end. Copyrighted abstracts appear only as excerpts of at most 100 words, always attributed and linked, with no bulk export. A takedown list removes any record on request. Author names appear only inside citations — alphabetical, with no counts, rankings or profiles. And text that visitors analyse stays in their browser: there are no analytics and no cookies.

## Slide 21 — What EDUINTEL cannot establish

*About 1:15 · cumulative 23:15*

A sophisticated dashboard can make weak evidence look convincing, so I want to be explicit about what EDUINTEL cannot establish.

Coverage: this is a sampled, English-only, two-source corpus; absence from the map is not absence from the literature.

Model errors: with entity recall of 0.494 and design accuracy of 0.563, any single record should be checked against its source.

Uncertainty: 28.2 percent of records have no category, and the reference labels are AI-assisted.

Publication bias: positive wording is over-represented, so counts are never votes on effectiveness.

And it is not a review: there is no protocol, no risk-of-bias assessment and no GRADE rating. EDUINTEL helps plan a systematic review; it does not replace one.

## Slide 22 — What comes next

*About 0:45 · cumulative 24:00*

Four next steps. First, validate: complete the independent re-adjudication, then build human-labelled gold. Second, measure: benchmark finding direction, causal wording and boosters, which are not yet evaluated. Third, deepen: group conflicting findings by the outcome actually measured, and link every count to its records. And fourth, widen: multilingual coverage and full-population acquisition.

## Slide 23 — Conclusion: three takeaways

*About 1:00 · cumulative 25:00*

To conclude, three takeaways.

First, the field is large, recent and mostly non-experimental: 615 surveys and 413 qualitative studies against 15 randomised trials, and most records are from the last two years.

Second, reporting gaps are findings in their own right: 42.1 percent of abstracts never state who was studied, and 61.1 percent contain no detectable result.

Third, NLP makes a map like this possible, but uncertainty must travel with every number. That is the principle EDUINTEL is built on.

## Slide 24 — Sources

*About 0:15 · cumulative 25:15*

The sources are listed here: the data providers OpenAlex and ERIC; NLTK, spaCy, Pyodide and Netlify; and the methodological references for VADER, PRISMA 2020 and Cohen's kappa. Every DOI was verified, and every figure in this presentation is read directly from the project's built data.

## Slide 25 — Thank you

*About 0:30 · cumulative 25:45*

Thank you. The live site, the full repository and the final report are linked here, and I would welcome your questions and your review.

## Appendix — anticipated questions from reviewers

**Q: Why not simply use a large language model to classify the abstracts?**

The assignment centres on NLTK and spaCy, and the design goal was transparent, reproducible and auditable methods: every rule can be inspected, the build is byte-for-byte deterministic, and the same code runs at build time and in the browser. A language-model classifier would be a reasonable comparison system for future work, evaluated on the same frozen benchmark.

**Q: Your entity recall is ${r3(e.overall.r)}. Why should we trust any count?**

You should trust counts as approximate, which is how the site presents them. Precision is 0.722, so what is found is usually right; the misses are concentrated in bare group nouns and acronyms, which the error analysis identifies. Every chart carries its method and the measured accuracy, and no single record's label is presented as authoritative.

**Q: Are AI-assisted reference labels circular?**

They could be if the system had been tuned on them. It was not: the benchmark was drawn from a split that never overlaps development data, frozen before scoring, and every scoring run is counted with none used for tuning. Agreement between the two passes was high, but both are AI-assisted, so we disclose that the labels are not human gold and have prepared a blinded, 60-item independent re-adjudication.

**Q: Is the corpus representative of the field?**

No, and we do not claim it is. It is a seeded, English-only sample of 4,000 records drawn from about 40,274 reported matches across two sources, with year-dependent sampling fractions. The site labels it a sample, not a census, and treats every gap as a potential gap requiring human verification.

**Q: How do you handle copyright on the abstracts?**

The full abstracts never enter the public repository. The site shows openly licensed abstracts in full and all others only as attributed excerpts of at most 100 words, with a link to the source, and there is no bulk export. Automated tests and Netlify's pre-publish verification enforce these limits, and a takedown route exists.

**Q: Why not run spaCy in the browser too?**

spaCy depends on compiled components that are not available in Pyodide's WebAssembly environment. The browser therefore runs NLTK through Pyodide and applies our exported spaCy EntityRuler patterns through a small JavaScript matcher, which the interface labels as such.

**Q: What would most improve the evidence value?**

Three things: human-labelled gold for the benchmark; grouping conflicting findings by the outcome actually measured; and full-population, multilingual acquisition. Each is listed as next work.

