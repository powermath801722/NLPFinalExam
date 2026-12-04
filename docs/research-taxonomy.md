# EDUINTEL: Research Taxonomy (taxonomy v1.0)

**Owner:** Scholar (`academic-research`) · **Implementation:** Pipeline (`pipeline-engineer`) in `nlp/classification/taxonomy.py` (ADR-0004) · **Date:** 2026-12-04 · **Status:** specification. Not yet piloted or evaluated.

Machine-readable spec: [`data/metadata/taxonomy.json`](../data/metadata/taxonomy.json). Research questions: [`data/metadata/research_questions.json`](../data/metadata/research_questions.json). If this document and the JSON disagree, the JSON wins, and the disagreement should be reported to Scholar. The per-category reference in §2.4 is generated from the JSON.

---

## 1. Research question

How should EDUINTEL sort titles and abstracts about AI in education into the 18 categories required by the project lead, so that:

- a rule-based matcher (plain string or lemma matching plus counts) can do it;
- two human annotators can apply it independently;
- a reader can see why a record carries a label?

The taxonomy must be multi-label, it must express uncertainty, and it must be allowed to say "unclassified".

What the taxonomy is **not**: a measure of importance, evidence strength or effectiveness. "N records in this corpus are tagged X (rule-based classifier)" is the only claim a category count supports.

---

## 2. Detailed findings: the taxonomy

### 2.1 The 18 categories at a glance

| # | id | Label | One-line scope |
|---|---|---|---|
| 1 | `learning_achievement` | Learning achievement | Scores, grades, learning gains, task performance of learners |
| 2 | `knowledge_retention` | Knowledge retention | Delayed recall, retention tests, forgetting, spaced repetition |
| 3 | `critical_thinking` | Critical thinking | Critical, reflective, analytical, independent reasoning; evaluative judgement |
| 4 | `creativity` | Creativity | Creative and divergent thinking, ideation, originality of learners' ideas |
| 5 | `student_engagement` | Student engagement | Behavioural, cognitive, emotional engagement; participation; persistence and dropout |
| 6 | `motivation` | Motivation | Motivation, self-efficacy, interest, enjoyment, anxiety, attitudes to learning |
| 7 | `personalized_learning` | Personalized learning | Adaptive systems, learner modelling, learning paths, individualised instruction |
| 8 | `ai_tutoring` | AI tutoring | ITS, AI/LLM tutors, pedagogical agents, hinting; comparisons with human tutoring |
| 9 | `teacher_productivity` | Teacher productivity | Efficiency and quality of teachers' work: planning, materials, instruction |
| 10 | `teacher_workload` | Teacher workload | Workload, burden, stress, burnout, well-being of teachers |
| 11 | `accessibility` | Accessibility | Disability, special needs, assistive technology, accessible design |
| 12 | `educational_equity` | Educational equity | Digital divide, socioeconomic and group disparities, under-served learners |
| 13 | `privacy` | Privacy | Data protection, consent for data use, monitoring, proctoring, surveillance |
| 14 | `algorithmic_bias` | Algorithmic bias | Bias and fairness of AI models and outputs; transparency and accountability |
| 15 | `academic_integrity` | Academic integrity | Plagiarism, cheating, AI-text detection, authorship, assessment security |
| 16 | `automated_assessment` | Automated assessment | Automated scoring and grading, AI feedback, item generation, adaptive testing |
| 17 | `institutional_governance` | Institutional governance | Policies, guidelines, regulation, governance, institutional adoption |
| 18 | `long_term_consequences` | Long-term consequences | Over-reliance, cognitive offloading, deskilling, longitudinal effects |

Plus the abstain label **`unclassified`** (record status, not a category). It is counted, visible and filterable. There is no catch-all "other AI" category.

### 2.2 Relation to the earlier 12-dimension draft

When this spec was written, `docs/project-overview.md`, the `research-taxonomy-design` skill template, `docs/evaluation-and-benchmarks.md` and `scripts/team/team_data.py` described **12 dimensions**. (Updated 2026-12-04 by Meta, audit MA-011: `docs/evaluation-and-benchmarks.md` §1, `scripts/team/team_data.py` and the skill now say 18 categories; `docs/project-overview.md` keeps the twelve only as guiding questions, with an 18-category notice.) The project lead's instruction for this step (2026-12-04) replaces them with the 18 categories below. Those files should be updated by their owners; until then, **this document and `taxonomy.json` are the current taxonomy** [RECOMMENDATION: Atlas to confirm, and Architect to record in an ADR if needed].

| 12-dimension draft id | taxonomy v1.0 categories |
|---|---|
| `genai_learning_outcomes` | `learning_achievement`, `knowledge_retention` (generative AI becomes an AI-system **facet** from Syntax's EntityRuler, not a category) |
| `ai_vs_traditional_tutoring` | `ai_tutoring` (comparison condition recorded as a facet) |
| `critical_thinking_creativity` | `critical_thinking`, `creativity` |
| `engagement_motivation` | `student_engagement` (incl. persistence and dropout), `motivation` |
| `teacher_productivity` | `teacher_productivity`, `teacher_workload` |
| `equity_accessibility` | `educational_equity`, `accessibility` |
| `privacy_surveillance` | `privacy` |
| `bias_fairness_transparency` | `algorithmic_bias` (transparency and explainability are weak terms) |
| `academic_integrity` | `academic_integrity` |
| `automated_assessment_feedback` | `automated_assessment` |
| `long_term_consequences` | `long_term_consequences` |
| `policy_governance` | `institutional_governance` |
| (none) | `personalized_learning` (new; corresponds to Zawacki-Richter et al.'s "adaptive systems and personalisation" area, `docs/research-methodology.md` §2.12) |

Anchoring in prior syntheses [VERIFIED in `docs/research-methodology.md` §2.12, 2026-12-03]:

- Zawacki-Richter et al. (2019), doi:10.1186/s41239-019-0171-0, grouped AI applications in higher education into four areas: profiling and prediction; assessment and evaluation; adaptive systems and personalisation; intelligent tutoring systems. Three of these map directly to `automated_assessment`, `personalized_learning` and `ai_tutoring`. Profiling and prediction is not a category here; prediction studies fall under the construct they predict (e.g. `learning_achievement`, `student_engagement`), and the design facet marks them.
- The same review reports little critical reflection on risks and ethics. EDUINTEL therefore keeps privacy, bias, equity, accessibility and integrity as separate categories, so that thin coverage is visible rather than merged away.
- Kulik & Fletcher (2016, doi:10.3102/0034654315581420) and Ma et al. (2014, doi:10.1037/a0037123) show that the comparison condition and the outcome measure change what tutoring results mean. That is why `ai_tutoring` records the comparison condition as a separate facet.

**Departures from the anchors.** The anchors define application areas. EDUINTEL's categories mix application areas (tutoring, personalisation, assessment), outcome constructs (achievement, retention, critical thinking, creativity, engagement, motivation), stakeholder effects (teachers, institutions) and ethical concerns. This makes the categories deliberately **non-exclusive**: one record can be about an application, the outcomes it targets and the concerns it raises at the same time.

### 2.3 What "about a category" means

A record is about a category when the construct is **studied** (measured, compared, analysed, reviewed) or is an **explicit concern** of the record (argued for in a position paper, a central theme in a qualitative study). A **passing mention** does not count on its own, for example:

- an opening line ("AI has the potential to improve learning outcomes");
- a list of risks ("privacy, bias, plagiarism and equity");
- a future-work sentence;
- a research-ethics statement ("informed consent was obtained").

The matcher approximates this with counts, zones and suppression rules (§3). Annotators apply it directly (§4).

### 2.4 Category reference (generated from `taxonomy.json`)

Each category has a definition, include and exclude rules, strong, weak and negative terms, ambiguous cases with decisions, illustrative examples and related categories. In the examples table:

- **Annotator** is what a careful human should assign if the sentence were the whole abstract.
- **Matcher** is what the decision rules yield (category and confidence), derived by applying the rules to the sentence alone.

Where they differ, the difference is deliberate and shows where the matcher abstains. All example sentences were written by Scholar, are **illustrative, not from the corpus**, and are not benchmark text.

### 2.4.1 `learning_achievement`: Learning achievement

**Definition.** Records that study, compare or explicitly discuss learners' academic achievement or learning performance in connection with an AI system: test or exam scores, grades, learning gains, or performance on a learning task (e.g. writing, mathematics, programming). Measured and self-reported achievement both count; the claim layer, not the taxonomy, separates them.

**Include when**

- One strong term (e.g. 'academic performance', 'learning gains', 'post-test') in the title or in a non-future-work abstract sentence.
- Or two distinct weak terms (e.g. 'achievement', 'performance' with a learner context word, 'proficiency').
- Reviews and meta-analyses that synthesise achievement outcomes are included.
- Studies that predict student achievement (learning analytics) are included because achievement is the studied construct; the design facet shows they are prediction studies, not intervention studies.

**Exclude when**

- 'Performance' of a model, classifier, chatbot or system (accuracy, F1, benchmark scores) is not learner achievement.
- 'Grade' as a school level ('grade 7', 'fifth-grade students') is a population cue, not achievement.
- UTAUT 'performance expectancy' is an acceptance construct, not achievement.
- Delayed recall or retention tests only: use knowledge_retention; add learning_achievement only if an immediate outcome is also reported.
- Teacher or teaching performance: use teacher_productivity.

**Strong terms (18):** `academic achievement`, `academic performance`, `learning achievement`, `student achievement`, `student performance`, `learning performance`, `learning outcome`, `learning gain`, `test score`, `exam score`, `examination score`, `post-test`, `posttest`, `achievement test`, `mathematics achievement`, `math achievement`, `writing performance`, `academic outcome`  
**Weak terms (13):** `achievement`, `performance`, `score`, `proficiency`, `pre-test`, `pretest`, `final grade`, `course grade`, `gpa`, `learning effectiveness`, `writing quality`, `reading comprehension`, `mastery`  
**Negative terms:** `model performance`, `classification performance`, `predictive performance`, `prediction performance`, `system performance`, `performance of the model`, `performance expectancy`, `grade level`, `achievement goal`, `teaching performance`, `job performance`, `propensity score`, `credit score`, `f1 score`, `bleu score`, `delayed post-test`, `delayed posttest`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'Students perceived that ChatGPT improved their learning' (survey of perceptions). | Assign learning_achievement only if the abstract treats learning or performance as an outcome; a perception of usefulness alone is not achievement. The claim layer marks it as perceived. |
| Grade-prediction model with high accuracy for student performance. | Assign (achievement is the studied construct). The 'accuracy' belongs to the model and is not a learner outcome; the design facet separates prediction from intervention studies. |
| 'AI has the potential to improve learning outcomes' as the first, background sentence only. | The matcher assigns at most low confidence (one strong abstract term). Annotators label it absent when it is a passing background mention. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Students who used the AI writing assistant achieved higher exam scores than the comparison group." | learning_achievement | learning_achievement (low) | strong term 'exam score' in a finding sentence |
| "The classifier reached high performance in predicting course dropout." | none | none | 'performance' belongs to the model (negative term); dropout points to student_engagement only as a single weak term |
| "Learning gains on the post-test were similar for the chatbot and the human-tutor groups." | learning_achievement, ai_tutoring | ai_tutoring (low), learning_achievement (medium) | two strong achievement terms; 'chatbot' + 'human tutor' are two weak tutoring terms |

**Related:** `knowledge_retention`, `ai_tutoring`, `personalized_learning`, `automated_assessment`, `motivation`

### 2.4.2 `knowledge_retention`: Knowledge retention

**Definition.** Records that study or explicitly discuss whether learners keep knowledge or skills after a delay: delayed post-tests, retention or recall tests, long-term memory and forgetting, and retention-oriented techniques (spaced repetition, retrieval practice) delivered or supported by AI.

**Include when**

- One strong term (e.g. 'delayed post-test', 'knowledge retention', 'spaced repetition').
- Or two distinct weak terms, where 'retention', 'retained' and 'recall' count only with a memory or learning context word in the same sentence.

**Exclude when**

- 'Student retention', 'retention rate' or 'course retention' (staying enrolled): use student_engagement.
- 'Recall' as an evaluation metric ('precision and recall').
- Teacher or employee retention; data retention policies (use privacy if a privacy concern is discussed).
- Machine-learning 'catastrophic forgetting' and 'long short-term memory' (LSTM) networks.

**Strong terms (13):** `knowledge retention`, `retention of knowledge`, `long-term retention`, `delayed post-test`, `delayed posttest`, `delayed test`, `retention test`, `spaced repetition`, `retrieval practice`, `vocabulary retention`, `memory retention`, `retention of learning`, `forgetting curve`  
**Weak terms (10):** `retention`, `retained`, `recall`, `forgetting`, `long-term memory`, `memorization`, `memorisation`, `durable learning`, `remembering`, `consolidation`  
**Negative terms:** `student retention`, `retention rate`, `course retention`, `employee retention`, `teacher retention`, `data retention`, `customer retention`, `user retention`, `precision and recall`, `recall score`, `recall rate`, `catastrophic forgetting`, `long short-term memory`, `short-term memory network`

**Ambiguous cases**

| Case | Decision |
|---|---|
| A study reports both an immediate and a delayed post-test. | Assign both learning_achievement and knowledge_retention. |
| 'Long-term retention of students in the programme'. | Enrolment, not memory: do not assign; the negative-term rule removes 'student retention' but annotators check paraphrases like this one. |
| Longitudinal study of AI-supported vocabulary learning over one year. | Assign knowledge_retention if delayed recall is measured; assign long_term_consequences as well because the study spans a long period. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Vocabulary retention was assessed with a delayed post-test four weeks after the chatbot sessions." | knowledge_retention | knowledge_retention (medium) | two strong terms |
| "The model achieved a recall of 0.82 on the test set." | none | none | 'recall' is a metric (negative term) |
| "Flashcards scheduled by spaced repetition reduced forgetting among first-year students." | knowledge_retention | knowledge_retention (medium) | strong 'spaced repetition' plus weak 'forgetting' |

**Related:** `learning_achievement`, `long_term_consequences`, `personalized_learning`

### 2.4.3 `critical_thinking`: Critical thinking

**Definition.** Records that study or explicitly discuss learners' critical thinking or related higher-order reasoning (evaluating information and arguments, reflective, analytical or independent thinking, evaluative judgement), whether as an outcome, a skill to be supported, or a concern that AI may weaken it.

**Include when**

- One strong term (e.g. 'critical thinking', 'higher-order thinking', 'evaluative judgement').
- Or two distinct weak terms (e.g. 'argumentation', 'metacognition', 'problem solving').
- A stated concern ('may undermine critical thinking') counts; the design facet shows whether it is empirical or a position.

**Exclude when**

- Generic uses of 'critical' ('critical role', 'critical review', 'critical success factors').
- Computational thinking (a different construct; often abbreviated CT, so the abbreviation 'CT' is never matched).
- Reasoning by a model ('LLM reasoning', 'chain-of-thought reasoning').

**Strong terms (11):** `critical thinking`, `higher-order thinking`, `higher order thinking`, `critical reasoning`, `independent thinking`, `independent reasoning`, `reflective thinking`, `analytical thinking`, `evaluative judgement`, `evaluative judgment`, `critical thinking disposition`  
**Weak terms (12):** `reasoning`, `problem solving`, `argumentation`, `metacognition`, `metacognitive`, `information literacy`, `fact-checking`, `epistemic`, `higher-order skill`, `cognitive skill`, `reflection`, `critical evaluation`  
**Negative terms:** `computational thinking`, `critical role`, `critical review`, `critical factor`, `critical success factor`, `critical incident`, `critically important`, `critical discourse analysis`, `critical period`, `chain of thought`, `chain-of-thought`, `llm reasoning`, `model reasoning`, `reasoning model`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'AI may erode students' critical thinking' in a position paper. | Assign critical_thinking (explicit concern). Add long_term_consequences only if dependency, over-reliance or long-term change is named. |
| Problem-solving performance in a programming course. | 'Problem solving' is weak: assign critical_thinking only with a second weak or a strong term; the achievement side is covered by learning_achievement. |
| Metacognitive prompts in a self-regulated-learning tool. | Metacognition is weak; one cue alone does not assign. Self-regulated learning is not institutional regulation (see institutional_governance negatives). |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "We examined whether reliance on ChatGPT was associated with lower critical thinking scores." | critical_thinking, long_term_consequences | critical_thinking (low) | strong 'critical thinking'; 'reliance' is only one weak long-term term, so the matcher assigns long_term_consequences only if another long-term term appears; annotators assign it because over-reliance is the studied concern |
| "Low-performing items played a critical role in the reliability of the scale." | none | none | 'critical role' is a negative term |
| "The tutor prompted argumentation and reflection on the evidence students cited." | critical_thinking | critical_thinking (low) | two weak terms; plus 'tutor' as one weak ai_tutoring term (not enough alone) |

**Related:** `creativity`, `long_term_consequences`, `academic_integrity`, `learning_achievement`

### 2.4.4 `creativity`: Creativity

**Definition.** Records that study or explicitly discuss learners' creativity: creative thinking, divergent thinking, creative performance or self-efficacy, originality of ideas and ideation, including concerns that AI homogenises or replaces creative work.

**Include when**

- One strong term (e.g. 'creativity', 'creative thinking', 'divergent thinking').
- Or two distinct weak terms (e.g. 'ideation', 'originality', 'design thinking').

**Exclude when**

- 'Novelty effect' (a validity threat) and 'the novelty of this study'.
- 'Creative Commons' licences.
- Content creation by teachers with AI (lesson materials): use teacher_productivity.
- Creativity of the AI system itself with no learner construct (e.g. evaluating image-generator outputs).

**Strong terms (8):** `creativity`, `creative thinking`, `divergent thinking`, `creative problem solving`, `creative self-efficacy`, `creative performance`, `creative ability`, `creative potential`  
**Weak terms (10):** `creative`, `originality`, `novelty`, `idea generation`, `ideation`, `imagination`, `design thinking`, `brainstorming`, `creative writing`, `artistic`  
**Negative terms:** `novelty effect`, `novelty of this study`, `novelty of the study`, `creative commons`, `content creation`, `creative industries`

**Ambiguous cases**

| Case | Decision |
|---|---|
| Students used an image generator in an art course; the abstract reports satisfaction only. | 'artistic' plus no other creativity term: not assigned by the matcher. Annotators assign creativity only if creative process or outcome is studied. |
| 'Originality' in a plagiarism-detection paper. | Usually academic_integrity. Count it for creativity only when it describes the novelty of learners' ideas. |
| Creative writing course using ChatGPT for drafting. | 'creative writing' is weak (genre). Assign creativity only with a second cue; writing quality goes to learning_achievement. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Ideation sessions with a generative AI partner produced more ideas but lower originality." | creativity | creativity (low) | two weak terms |
| "A novelty effect may explain the early rise in usage." | none | none | 'novelty effect' is a negative term |
| "Divergent thinking scores did not differ between the AI-assisted and control classes." | creativity | creativity (low) | strong 'divergent thinking'; a null finding is still about creativity |

**Related:** `critical_thinking`, `long_term_consequences`, `learning_achievement`

### 2.4.5 `student_engagement`: Student engagement

**Definition.** Records that study or explicitly discuss learners' engagement with learning (behavioural, cognitive, emotional or agentic), participation, time on task, persistence, course completion and dropout, in connection with AI.

**Include when**

- One strong term (e.g. 'student engagement', 'cognitive engagement', 'time on task').
- Or two distinct weak terms; 'participation', 'attention' and 'attendance' count only with a learner context word in the same sentence.
- Dropout prediction and course persistence are included (engagement and persistence are the studied constructs).

**Exclude when**

- Stakeholder, community, civic or public engagement.
- Neural 'attention' (attention mechanism, self-attention).
- Technology-acceptance constructs (behavioural intention, perceived usefulness) without an engagement construct.
- Teacher engagement: use teacher_productivity or teacher_workload.

**Strong terms (12):** `student engagement`, `learner engagement`, `learning engagement`, `behavioral engagement`, `behavioural engagement`, `cognitive engagement`, `emotional engagement`, `affective engagement`, `academic engagement`, `classroom engagement`, `disengagement`, `time on task`  
**Weak terms (14):** `engagement`, `engaged`, `participation`, `persistence`, `dropout`, `drop out`, `attendance`, `course completion`, `completion rate`, `student retention`, `active learning`, `involvement`, `attention`, `interactivity`  
**Negative terms:** `stakeholder engagement`, `community engagement`, `public engagement`, `civic engagement`, `attention mechanism`, `self attention`, `multi head attention`, `attention based`, `survey participation`, `behavioral intention`, `behavioural intention`, `teacher engagement`, `engagement with the literature`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'The chatbot was engaging' (descriptive adjective about the tool). | 'engaging' is not a seed (only 'engaged' surface and 'engagement'). Annotators do not assign for a tool description without a learner construct. |
| Dropout prediction model in a MOOC. | Assign student_engagement ('dropout' + 'course completion' or 'persistence'); the design facet shows a prediction study. |
| UTAUT study of intention to use ChatGPT. | Intention to use is acceptance, not engagement: not assigned unless an engagement construct is measured. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Cognitive engagement and time on task increased during the adaptive sessions." | student_engagement, personalized_learning | student_engagement (medium) | two strong engagement terms; 'adaptive' is one weak personalization term, so annotators decide personalized_learning from the rest of the abstract |
| "The transformer uses self-attention to encode essays." | none | none | neural attention (negative term) |
| "Participation in online forums and course completion were higher for students who received AI nudges." | student_engagement | student_engagement (low) | two weak terms with learner context |

**Related:** `motivation`, `learning_achievement`, `personalized_learning`, `ai_tutoring`

### 2.4.6 `motivation`: Motivation

**Definition.** Records that study or explicitly discuss learners' motivation and related affective-motivational constructs: intrinsic and extrinsic motivation, self-efficacy, interest, achievement goals, enjoyment, anxiety, attitudes towards learning, in connection with AI.

**Include when**

- One strong term (e.g. 'motivation', 'self-efficacy', 'intrinsic motivation').
- Or two distinct weak terms (e.g. 'interest', 'enjoyment', 'anxiety', 'attitude', 'satisfaction').

**Exclude when**

- Teacher motivation or teacher self-efficacy: use teacher_productivity or teacher_workload as appropriate.
- 'This study was motivated by' (authors' rationale).
- Technology-acceptance constructs (perceived usefulness, perceived ease of use, behavioural intention, performance expectancy) unless a motivational construct is also measured.
- 'Confidence interval', 'confidence score', 'conflict of interest'.

**Strong terms (16):** `motivation`, `learning motivation`, `intrinsic motivation`, `extrinsic motivation`, `academic motivation`, `amotivation`, `self-efficacy`, `achievement goal`, `goal orientation`, `self-determination theory`, `expectancy-value`, `learning interest`, `situational interest`, `foreign language anxiety`, `mathematics anxiety`, `math anxiety`  
**Weak terms (13):** `motivated`, `motivating`, `interest`, `enjoyment`, `satisfaction`, `attitude`, `anxiety`, `confidence`, `autonomy`, `boredom`, `curiosity`, `willingness to communicate`, `enthusiasm`  
**Negative terms:** `teacher motivation`, `teacher self-efficacy`, `teaching self-efficacy`, `motivated by`, `conflict of interest`, `interest rate`, `confidence interval`, `confidence score`, `confidence level`, `performance expectancy`, `perceived usefulness`, `perceived ease of use`, `behavioral intention`, `behavioural intention`, `attitude toward using`, `attitude towards using`, `user satisfaction`

**Ambiguous cases**

| Case | Decision |
|---|---|
| TAM study: 'attitude toward using ChatGPT' predicted 'behavioural intention'. | Negative terms suppress both; not assigned unless another motivational construct is present. |
| Pre-service teachers' self-efficacy for teaching with AI. | 'teacher self-efficacy' is a negative term; annotators assign teacher_productivity if professional practice is the focus. Pre-service teachers studied as learners of a course may receive motivation; record the reasoning. |
| 'Students reported higher satisfaction with the chatbot'. | One weak term: not assigned alone. Satisfaction with a tool is usability; assign motivation only with a motivational construct. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Learners in the chatbot condition reported higher intrinsic motivation and self-efficacy." | motivation, ai_tutoring | motivation (medium) | two strong motivation terms; 'chatbot' alone is one weak tutoring term, so annotators decide ai_tutoring from the rest of the abstract |
| "This study was motivated by the rapid spread of generative AI." | none | none | 'motivated by' is a negative term |
| "Speaking anxiety fell and enjoyment rose after practice with the voice assistant." | motivation | motivation (low) | two weak terms |

**Related:** `student_engagement`, `learning_achievement`, `personalized_learning`

### 2.4.7 `personalized_learning`: Personalized learning

**Definition.** Records that study or explicitly discuss AI that adapts content, sequence, pace, difficulty or feedback to the individual learner: adaptive learning systems, learner or student modelling, knowledge tracing used for adaptation, learning-path recommendation and individualised or differentiated instruction.

**Include when**

- One strong term (e.g. 'personalized learning', 'adaptive learning', 'individualized instruction', 'learner modelling').
- Or two distinct weak terms (e.g. 'personalization', 'adaptive', 'knowledge tracing', 'recommender system').
- British and American spellings are listed separately because lemmatisers do not merge them.

**Exclude when**

- Interactive tutoring dialogue alone: use ai_tutoring (add personalized_learning only when adaptation is named).
- Computerised adaptive testing: use automated_assessment.
- Optimiser or ML names ('adaptive moment estimation', 'adaptive boosting', ANFIS) and 'adaptive behaviour' (a special-education construct).

**Strong terms (19):** `personalized learning`, `personalised learning`, `adaptive learning`, `adaptive learning system`, `adaptive learning platform`, `individualized instruction`, `individualised instruction`, `individualized learning`, `individualised learning`, `differentiated instruction`, `learning path recommendation`, `personalized learning path`, `adaptive instruction`, `adaptive e-learning`, `adaptive hypermedia`, `learner modeling`, `learner modelling`, `student modeling`, `student modelling`  
**Weak terms (15):** `personalization`, `personalisation`, `personalized`, `personalised`, `adaptive`, `adaptivity`, `learner model`, `student model`, `knowledge tracing`, `recommender system`, `learning path`, `learning style`, `self-paced`, `mastery learning`, `tailored`  
**Negative terms:** `adaptive moment estimation`, `adaptive boosting`, `adaptive neuro fuzzy`, `adaptive neuro-fuzzy`, `adaptive testing`, `adaptive behavior`, `adaptive behaviour`, `adaptive expertise`, `adaptive capacity`, `personalized medicine`

**Ambiguous cases**

| Case | Decision |
|---|---|
| An intelligent tutoring system that selects problems from a student model. | Assign ai_tutoring (strong) and personalized_learning if 'student model' plus another adaptation term is present; annotators assign both when adaptation is described. |
| Generic list 'personalization, efficiency and accessibility' in an opening sentence. | If the sentence lists terms from 4 or more categories, the enumeration cap demotes the hits; one weak term does not assign. Annotators treat it as a passing mention. |
| Learning-style matching (e.g. VARK) with AI. | Assign (it is a personalization claim) and leave appraisal of learning-styles evidence to the evidence layer; do not endorse the construct. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "An adaptive learning platform adjusted task difficulty using knowledge tracing." | personalized_learning | personalized_learning (medium) | strong 'adaptive learning platform' plus weak 'knowledge tracing' |
| "The network was trained with adaptive moment estimation." | none | none | optimiser name (negative term) |
| "Personalised learning paths were generated from each student model." | personalized_learning | personalized_learning (medium) | weak 'personalised' plus 'learning path' plus 'student model' |

**Related:** `ai_tutoring`, `automated_assessment`, `learning_achievement`, `student_engagement`, `educational_equity`

### 2.4.8 `ai_tutoring`: AI tutoring

**Definition.** Records that study or explicitly discuss AI that tutors learners interactively: intelligent tutoring systems, AI or LLM tutors, conversational and pedagogical agents used for instruction, hinting and step-based help, including comparisons with human tutoring or conventional instruction.

**Include when**

- One strong term (e.g. 'intelligent tutoring system', 'AI tutor', 'tutoring'); the acronym 'ITS'/'ITSs' matches case-sensitively only.
- Or two distinct weak terms (e.g. 'chatbot', 'pedagogical agent', 'hints', 'scaffolding', 'human tutor').
- Record the comparison condition separately when stated (human tutor, large-group instruction, no tutoring); this matters for interpretation (docs/research-methodology.md §2.12).

**Exclude when**

- Peer tutoring without an AI tutor.
- General-purpose chatbot use for writing or information seeking without tutoring interaction: one weak term only, not assigned unless a second tutoring cue appears.
- Lower-case 'its' (possessive).

**Strong terms (18):** `intelligent tutoring system`, `intelligent tutoring`, `tutoring system`, `ai tutor`, `ai tutoring`, `virtual tutor`, `conversational tutor`, `cognitive tutor`, `automated tutor`, `computer tutor`, `chatbot tutor`, `llm tutor`, `socratic tutor`, `dialogue-based tutoring`, `step-based tutoring`, `tutoring`, `ITS`, `ITSs`  
**Weak terms (12):** `tutor`, `pedagogical agent`, `conversational agent`, `chatbot`, `virtual assistant`, `teaching assistant`, `hint`, `socratic`, `scaffolding`, `human tutor`, `one-on-one`, `homework help`  
**Negative terms:** `peer tutoring`, `peer tutor`, `tutorial`

**Ambiguous cases**

| Case | Decision |
|---|---|
| ChatGPT used as a homework helper with no comparison group. | Assign ai_tutoring if a second tutoring cue appears ('homework help' + 'chatbot'); the comparison facet is 'none stated'. |
| An ITS that also adapts problem selection. | Assign ai_tutoring; add personalized_learning only when adaptation terms appear (see personalized_learning). |
| Comparison of human tutors with an LLM grader. | Grading is automated_assessment; assign ai_tutoring only if tutoring interaction is studied. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Students who worked with the intelligent tutoring system outperformed those in large-group instruction." | ai_tutoring | ai_tutoring (low) | strong term; whether 'outperformed' is a reported finding is decided by the claim layer |
| "The pedagogical agent offered hints when learners made errors." | ai_tutoring | ai_tutoring (low) | two weak terms |
| "A peer tutoring programme ran alongside the course." | none | none | 'peer tutoring' is a negative term |

**Related:** `personalized_learning`, `learning_achievement`, `automated_assessment`, `student_engagement`

### 2.4.9 `teacher_productivity`: Teacher productivity

**Definition.** Records that study or explicitly discuss how AI relates to the efficiency, output or quality of teachers' professional work: lesson and materials planning, instructional design, instructional or teaching quality, time saved on teaching tasks, teachers' use of AI as a work assistant, and professional development aimed at that use.

**Include when**

- One strong term (e.g. 'lesson planning', 'instructional quality', 'teacher productivity').
- Or two distinct weak terms; most weak terms ('efficiency', 'productivity', 'time saving') count only when a teacher context word (teacher, instructor, educator, faculty, lecturer, professor, teaching staff) appears in the same sentence or the title.

**Exclude when**

- Teachers mentioned only as raters of student work or as annotators.
- Teachers' general attitudes towards AI without reference to their work practice: no category among the 18 covers this; the population facet (teachers) still records it.
- Computational, energy or algorithmic efficiency.
- Burden, burnout or workload framing: use teacher_workload (both may apply).

**Strong terms (12):** `teacher productivity`, `teaching efficiency`, `teacher efficiency`, `lesson planning`, `lesson plan`, `lesson preparation`, `instructional quality`, `teaching quality`, `quality of teaching`, `instructional planning`, `teaching material`, `teacher professional development`  
**Weak terms (14):** `productivity`, `efficiency`, `time saving`, `time savings`, `save time`, `saving time`, `instructional design`, `course design`, `material development`, `materials development`, `teaching practice`, `professional development`, `content creation`, `teacher support`  
**Negative terms:** `computational efficiency`, `energy efficiency`, `efficiency of the algorithm`, `model efficiency`, `learning efficiency`, `research productivity`, `sample efficiency`

**Ambiguous cases**

| Case | Decision |
|---|---|
| Pre-service teachers' attitudes to ChatGPT. | Not assigned unless professional work (planning, instruction) is studied; they appear under the teachers population facet. |
| 'Automated grading could save teachers time'. | Assign automated_assessment; 'save time' with teacher context is one weak productivity term, so teacher_productivity needs a second cue. Annotators assign it if time saving is studied, not just asserted. |
| Teachers using ChatGPT to generate quizzes. | Assign teacher_productivity ('content creation'/'materials' with teacher context) and automated_assessment if item generation is evaluated. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Teachers used the assistant for lesson planning and reported better instructional quality." | teacher_productivity | teacher_productivity (medium) | two strong terms |
| "The pruned model doubled computational efficiency." | none | none | negative term |
| "Instructors saw time savings in course design when drafting with an LLM." | teacher_productivity | teacher_productivity (low) | two weak terms with teacher context |

**Related:** `teacher_workload`, `automated_assessment`, `institutional_governance`

### 2.4.10 `teacher_workload`: Teacher workload

**Definition.** Records that study or explicitly discuss the amount, intensity or burden of teachers' work in relation to AI: workload, time demands, administrative and grading burden, stress, burnout and well-being, whether AI is presented as reducing or adding to them.

**Include when**

- One strong term (e.g. 'teacher workload', 'teacher burnout', 'grading burden').
- Or two distinct weak terms; all weak terms ('workload', 'burnout', 'stress', 'burden') count only with a teacher context word in the same sentence or the title.

**Exclude when**

- Student workload, academic stress of students, cognitive load.
- Computational or server load; cloud 'workload prediction'.
- Efficiency or quality of teaching without a burden framing: use teacher_productivity.

**Strong terms (15):** `teacher workload`, `workload of teachers`, `instructor workload`, `faculty workload`, `educator workload`, `teacher burnout`, `teacher stress`, `teacher well-being`, `teacher wellbeing`, `grading burden`, `grading workload`, `marking workload`, `marking load`, `work intensification`, `administrative burden`  
**Weak terms (14):** `workload`, `burnout`, `stress`, `well-being`, `wellbeing`, `burden`, `administrative task`, `time-consuming`, `time pressure`, `overtime`, `working hours`, `exhaustion`, `job satisfaction`, `work-life balance`  
**Negative terms:** `cognitive load`, `student workload`, `computational load`, `server load`, `workload prediction`, `stress test`, `academic stress`, `student stress`, `student well-being`, `student wellbeing`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'AI can reduce teachers' workload' as a claim in the introduction. | Strong term ('teacher workload' after possessive stripping) gives low confidence if it is the only cue; annotators mark absent if it is only background framing. |
| A sentence mentions both teachers' and students' stress. | The gate passes (teacher context present). Annotators assign teacher_workload only if teacher stress is studied. |
| Automated feedback reduced instructors' grading time. | Assign automated_assessment. 'Grading time' is not a workload seed, so the matcher assigns teacher_workload only if a burden term ('workload', 'time-consuming', 'burden') also appears with teacher context. Annotators assign teacher_workload when the burden of grading is the framing. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Teachers reported lower workload and less burnout after adopting the grading assistant." | teacher_workload, automated_assessment | teacher_workload (low) | two gated weak terms; 'grading' is one weak assessment term, so annotators confirm automated_assessment from the rest of the abstract |
| "Cognitive load was lower in the worked-example condition." | none | none | negative term |
| "Faculty workload rose because AI-detection checks added administrative tasks." | teacher_workload, academic_integrity | academic_integrity (low), teacher_workload (medium) | strong 'faculty workload'; 'ai detection' is a strong integrity term |

**Related:** `teacher_productivity`, `automated_assessment`, `institutional_governance`, `academic_integrity`

### 2.4.11 `accessibility`: Accessibility

**Definition.** Records that study or explicitly discuss making AI-supported education usable by learners with disabilities or specific access needs (sensory, physical, cognitive or learning disabilities, neurodivergence), including assistive technology, accessible design and universal design for learning.

**Include when**

- One strong term (e.g. 'students with disabilities', 'assistive technology', 'dyslexia', 'universal design for learning').
- Or two distinct weak terms (e.g. 'accessibility', 'text-to-speech', 'inclusive design').

**Exclude when**

- 'Accessible' meaning available or easy to obtain ('easily accessible', 'freely accessible').
- Blinding in research design ('double-blind', 'blind review').
- Socioeconomic or geographic access without a disability focus: use educational_equity.

**Strong terms (26):** `disability`, `learners with disabilities`, `students with disabilities`, `special educational needs`, `special education`, `special needs`, `assistive technology`, `universal design for learning`, `visually impaired`, `visual impairment`, `blind students`, `blind learners`, `deaf`, `hard of hearing`, `hearing impairment`, `dyslexia`, `autism`, `autistic`, `adhd`, `neurodivergent`, `neurodiverse`, `intellectual disability`, `learning disability`, `screen reader`, `sign language`, `web accessibility`  
**Weak terms (11):** `accessibility`, `accessible`, `inclusive education`, `inclusive design`, `text-to-speech`, `speech-to-text`, `captioning`, `caption`, `alternative text`, `impairment`, `assistive`  
**Negative terms:** `easily accessible`, `readily accessible`, `freely accessible`, `publicly accessible`, `openly accessible`, `accessible anytime`, `double blind`, `single blind`, `blind review`, `blind peer review`, `blinded`, `data accessibility`, `accessibility of data`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'ChatGPT makes feedback more accessible to all students' (one-line benefit claim). | One weak term: not assigned. If access across social groups is studied, consider educational_equity instead. |
| Speech recognition for language learners without disabilities. | 'speech-to-text' alone is one weak term; not assigned. Assign only with a disability or access-need focus. |
| Inclusive education policy that covers both disability and poverty. | Assign accessibility (disability) and educational_equity (poverty); both may apply. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "A text-to-speech tutor was co-designed with students with dyslexia." | accessibility | accessibility (medium) | strong 'dyslexia' plus weak 'text-to-speech'; 'tutor' is one weak tutoring term only |
| "The materials are freely accessible online." | none | none | negative term |
| "We evaluated screen reader compatibility of three AI chat interfaces." | accessibility | accessibility (low) | strong 'screen reader' |

**Related:** `educational_equity`, `personalized_learning`, `algorithmic_bias`

### 2.4.12 `educational_equity`: Educational equity

**Definition.** Records that study or explicitly discuss the fair distribution of AI-related educational access, opportunities and outcomes across social groups: digital divide, socioeconomic, rural or urban, gender, racial or ethnic, linguistic or regional disparities, under-served or marginalised learners, and differential effects across such groups.

**Include when**

- One strong term (e.g. 'equity', 'digital divide', 'achievement gap', 'underserved').
- Or two distinct weak terms (e.g. 'socioeconomic', 'rural', 'gender differences', 'english language learners').

**Exclude when**

- 'Inclusion criteria' and 'exclusion criteria' (study method).
- Fairness of an algorithm's outputs: use algorithmic_bias (both may apply when group disparities in AI outputs affect learners).
- Disability access: use accessibility (both may apply).
- Financial 'equity' (brand, private or home equity).

**Strong terms (17):** `educational equity`, `equity`, `inequity`, `inequality`, `digital divide`, `achievement gap`, `educational disparities`, `socioeconomic disparities`, `underserved`, `under-served`, `marginalized`, `marginalised`, `low-income`, `disadvantaged students`, `equitable access`, `digital inequality`, `social justice`  
**Weak terms (20):** `socioeconomic`, `socio-economic`, `rural`, `gender differences`, `gender gap`, `minority`, `ethnic`, `racial`, `english language learners`, `language minority`, `first-generation`, `global south`, `developing countries`, `low-resource`, `affordability`, `inclusion`, `inclusive`, `diversity`, `equitable`, `widening participation`  
**Negative terms:** `inclusion criteria`, `exclusion criteria`, `inclusion and exclusion`, `brand equity`, `private equity`, `home equity`, `lexical diversity`, `data diversity`, `diversity of topics`, `racial bias`, `ethnic bias`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'Low-resource languages' in an NLP paper on educational chatbots. | Weak term: assign educational_equity only if access for speakers of those languages is discussed, not just model training data. |
| Gender as a control variable in a regression. | 'gender differences' may match; annotators assign only if differential outcomes are a studied question, not a covariate. |
| Algorithmic grading that scores non-native writers lower. | Assign algorithmic_bias and educational_equity (group disparity affecting learners). |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "The digital divide shaped which rural schools could use the AI platform." | educational_equity | educational_equity (medium) | strong 'digital divide' plus weak 'rural' |
| "Inclusion criteria required an English abstract." | none | none | method term (negative) |
| "Gains were larger for students from low-income families than for their peers." | educational_equity | educational_equity (low) | strong 'low-income'; a differential-outcome question |

**Related:** `accessibility`, `algorithmic_bias`, `personalized_learning`, `institutional_governance`

### 2.4.13 `privacy`: Privacy

**Definition.** Records that study or explicitly discuss the collection, use and protection of learners' or teachers' data in AI-supported education: privacy, data protection law, consent for data use, data security, monitoring, proctoring and surveillance.

**Include when**

- One strong term (e.g. 'privacy', 'data protection', 'GDPR', 'surveillance').
- Or two distinct weak terms (e.g. 'student data', 'consent', 'proctoring', 'monitoring').

**Exclude when**

- Research-ethics statements about the authors' own study ('informed consent was obtained').
- 'Data' used only as research data.
- Eye tracking, object tracking, self-monitoring and progress monitoring as learning-science measures.

**Strong terms (13):** `privacy`, `data privacy`, `student privacy`, `data protection`, `gdpr`, `ferpa`, `coppa`, `surveillance`, `dataveillance`, `personal data`, `privacy-preserving`, `data breach`, `privacy concern`  
**Weak terms (19):** `consent`, `informed consent`, `confidentiality`, `anonymization`, `anonymisation`, `anonymity`, `data security`, `student data`, `learner data`, `data governance`, `monitoring`, `tracking`, `proctoring`, `facial recognition`, `biometric`, `federated learning`, `data ownership`, `sensitive data`, `data sharing`  
**Negative terms:** `informed consent was obtained`, `consent was obtained`, `written informed consent`, `participants provided consent`, `provided informed consent`, `eye tracking`, `object tracking`, `self monitoring`, `progress monitoring`

**Ambiguous cases**

| Case | Decision |
|---|---|
| AI-based online exam proctoring to detect cheating. | Assign privacy (if monitoring or surveillance concerns are discussed or 'proctoring' plus another privacy cue) and academic_integrity. |
| 'All data were anonymised' in a methods sentence. | Research-ethics statement: one weak term, not assigned. Annotators mark absent. |
| Learning analytics dashboard tracking student clicks. | 'tracking' alone is weak: assign privacy only when data protection, consent or surveillance is discussed. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Students voiced privacy concerns about the proctoring software." | privacy, academic_integrity | privacy (medium) | strong privacy terms; 'proctoring' is one weak integrity term, so annotators confirm integrity from the rest of the abstract |
| "Written informed consent was obtained from all participants." | none | none | research-ethics statement (negative term) |
| "Under the GDPR, schools must justify storing learner data in chatbot logs." | privacy, institutional_governance | privacy (medium) | strong 'gdpr'; governance only if policy/regulation is a second cue |

**Related:** `algorithmic_bias`, `academic_integrity`, `institutional_governance`

### 2.4.14 `algorithmic_bias`: Algorithmic bias

**Definition.** Records that study or explicitly discuss bias, unfairness or discrimination in AI models, data or outputs used in education, and the related transparency, explainability and accountability of those systems.

**Include when**

- One strong term (e.g. 'algorithmic bias', 'algorithmic fairness', 'disparate impact', 'debiasing').
- Or two distinct weak terms (e.g. 'bias', 'fairness', 'stereotype', 'explainability', 'transparency').

**Exclude when**

- Research-method biases (response, selection, publication, sampling, self-report, recall, common method, social desirability; 'risk of bias').
- Psychometric 'item discrimination' and the 'bias' term of a neural network.
- Human over-trust in AI ('automation bias'): use long_term_consequences.

**Strong terms (18):** `algorithmic bias`, `algorithmic fairness`, `algorithmic discrimination`, `model bias`, `ai bias`, `data bias`, `dataset bias`, `training data bias`, `biased algorithm`, `fairness-aware`, `disparate impact`, `demographic parity`, `equalized odds`, `equalised odds`, `protected attribute`, `debiasing`, `algorithmic accountability`, `llm bias`  
**Weak terms (18):** `bias`, `biased`, `fairness`, `discrimination`, `discriminatory`, `stereotype`, `stereotyping`, `explainability`, `explainable ai`, `XAI`, `transparency`, `interpretability`, `accountability`, `black box`, `gender bias`, `racial bias`, `cultural bias`, `linguistic bias`  
**Negative terms:** `response bias`, `self-report bias`, `selection bias`, `publication bias`, `risk of bias`, `sampling bias`, `recall bias`, `social desirability bias`, `common method bias`, `automation bias`, `confirmation bias`, `item discrimination`, `discrimination index`, `discrimination parameter`, `bias term`, `bias-variance`, `bias correction`, `attentional bias`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'Self-report bias is a limitation of this study'. | Research-method bias (negative term): not assigned. |
| Automated essay scores differ by students' first language. | Assign algorithmic_bias (group disparity in AI output) and educational_equity. |
| Explainable dropout-prediction dashboard with no fairness analysis. | 'explainability' plus 'transparency' are two weak terms and assign low; annotators assign only when transparency or accountability of the AI is a studied concern, not a feature list. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Scores from the grading model showed disparate impact on students from low-income families." | algorithmic_bias, educational_equity | algorithmic_bias (low), educational_equity (low) | strong 'disparate impact' and strong 'low-income'; 'grading' is one weak assessment term, so annotators decide automated_assessment from the rest of the abstract |
| "Publication bias cannot be ruled out." | none | none | method bias (negative term) |
| "Gender stereotypes appeared in the chatbot's career advice, raising fairness concerns." | algorithmic_bias | algorithmic_bias (low) | two weak terms |

**Related:** `educational_equity`, `privacy`, `automated_assessment`, `institutional_governance`, `accessibility`

### 2.4.15 `academic_integrity`: Academic integrity

**Definition.** Records that study or explicitly discuss honesty in learners' academic work in the presence of AI: plagiarism, cheating, contract cheating, unauthorised AI use, authorship of submitted work, AI-text detection and assessment security.

**Include when**

- One strong term (e.g. 'academic integrity', 'plagiarism', 'cheating', 'AI detector').
- Or two distinct weak terms (e.g. 'authorship', 'originality', 'proctoring', 'misuse').

**Exclude when**

- Research integrity or misconduct of the authors or of science in general.
- Data integrity, system integrity, structural integrity.
- 'Cheat sheet' (study aid).

**Strong terms (18):** `academic integrity`, `academic dishonesty`, `academic misconduct`, `plagiarism`, `plagiarize`, `plagiarise`, `cheating`, `contract cheating`, `ghostwriting`, `essay mill`, `ai detection`, `ai detector`, `ai-generated text detection`, `ai text detection`, `gptzero`, `turnitin`, `assessment security`, `academic honesty`  
**Weak terms (17):** `integrity`, `authorship`, `originality`, `honesty`, `misconduct`, `proctoring`, `detector`, `detection tool`, `ai-generated text`, `ai-generated content`, `watermark`, `watermarking`, `honor code`, `honour code`, `misuse`, `unauthorized`, `unauthorised`  
**Negative terms:** `research integrity`, `data integrity`, `integrity of the data`, `structural integrity`, `system integrity`, `scientific misconduct`, `research misconduct`, `cheat sheet`

**Ambiguous cases**

| Case | Decision |
|---|---|
| Evaluation of GPTZero accuracy on student essays. | Assign academic_integrity; the design facet shows a system evaluation. |
| University ChatGPT policies on cheating. | Assign academic_integrity and institutional_governance. |
| 'Students may misuse ChatGPT' as one line among other risks. | One weak term: not assigned; enumeration cap applies if the sentence lists 4 or more categories. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Instructors doubted the reliability of AI detectors for identifying plagiarism." | academic_integrity | academic_integrity (medium) | two strong terms |
| "Data integrity checks removed incomplete records." | none | none | negative term |
| "Questions of authorship and originality arise when students co-write with LLMs." | academic_integrity | academic_integrity (low) | two weak terms |

**Related:** `automated_assessment`, `institutional_governance`, `privacy`, `critical_thinking`

### 2.4.16 `automated_assessment`: Automated assessment

**Definition.** Records that study or explicitly discuss AI that assesses learners or their work: automated scoring and grading (essays, short answers, code), AI-generated feedback, automated writing evaluation, item and question generation, and computerised adaptive testing.

**Include when**

- One strong term (e.g. 'automated essay scoring', 'automated feedback', 'question generation'); acronyms 'AES' and 'AWE' match case-sensitively and are weak.
- Or two distinct weak terms (e.g. 'grading', 'rubric', 'feedback', 'formative assessment').

**Exclude when**

- 'Assessment' meaning the authors' evaluation of a system, risk assessment, needs assessment or quality assessment of studies.
- Participant feedback about a tool (usability comments), 'feedback loop'.
- Credit scoring, propensity scores.

**Strong terms (23):** `automated essay scoring`, `automatic essay scoring`, `automated scoring`, `automatic scoring`, `automated grading`, `automatic grading`, `auto-grading`, `autograding`, `automated assessment`, `automatic assessment`, `automated feedback`, `automatic feedback`, `ai-generated feedback`, `ai feedback`, `feedback generation`, `automated writing evaluation`, `short answer grading`, `automatic question generation`, `question generation`, `item generation`, `computerized adaptive testing`, `computer adaptive testing`, `machine scoring`  
**Weak terms (16):** `AES`, `AWE`, `assessment`, `grading`, `scoring`, `feedback`, `rubric`, `formative assessment`, `summative assessment`, `formative feedback`, `corrective feedback`, `marking`, `grader`, `e-assessment`, `peer assessment`, `learning analytics dashboard`  
**Negative terms:** `risk assessment`, `needs assessment`, `quality assessment`, `assessment of the model`, `feedback loop`, `participant feedback`, `feedback from participants`, `user feedback`, `credit scoring`, `propensity score`, `scoring function`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'We assess the accuracy of an LLM' with no student assessment task. | 'assess' is not a seed and 'assessment of the model' is negative: not assigned. |
| ChatGPT feedback on student essays compared with teacher feedback. | Assign automated_assessment ('ai feedback'/'feedback' + 'essay' context; annotators confirm). |
| Computerised adaptive testing. | Assign automated_assessment, not personalized_learning (adaptive testing is a negative term there). |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Automated essay scoring agreed with human raters on most rubric criteria." | automated_assessment | automated_assessment (medium) | strong term plus weak 'rubric' |
| "Participant feedback on the app's usability was positive." | none | none | negative term |
| "Formative feedback generated by an LLM was compared with teacher marking." | automated_assessment | automated_assessment (low) | two weak terms; 'feedback generation' would be strong in that word order |

**Related:** `academic_integrity`, `teacher_workload`, `teacher_productivity`, `learning_achievement`, `algorithmic_bias`

### 2.4.17 `institutional_governance`: Institutional governance

**Definition.** Records that study or explicitly discuss how schools, universities, education systems and governments govern AI in education: institutional and national policies and guidelines, regulation and legal frameworks, governance structures, adoption strategies, leadership and procurement decisions.

**Include when**

- One strong term (e.g. 'governance', 'institutional policy', 'AI Act', 'institutional adoption').
- Or two distinct weak terms (e.g. 'policy', 'guidelines', 'regulation', 'leadership', 'policymakers').

**Exclude when**

- Reinforcement-learning 'policy' (policy network, policy gradient, optimal policy).
- Self-regulation, self-regulated learning, emotion regulation, co-regulation (learning-science constructs).
- Individual technology adoption intentions (TAM/UTAUT) without an institutional actor.

**Strong terms (16):** `governance`, `ai governance`, `institutional policy`, `university policy`, `ai policy`, `education policy`, `educational policy`, `policy framework`, `regulatory framework`, `eu ai act`, `ai act`, `institutional adoption`, `institutional strategy`, `national strategy`, `ministry of education`, `school leadership`  
**Weak terms (19):** `policy`, `guideline`, `guidance`, `regulation`, `regulatory`, `legislation`, `leadership`, `administrator`, `decision-maker`, `policymaker`, `policy maker`, `unesco`, `oecd`, `procurement`, `accreditation`, `code of conduct`, `responsible ai`, `ethical guidelines`, `implementation strategy`  
**Negative terms:** `policy network`, `policy gradient`, `policy optimization`, `policy optimisation`, `optimal policy`, `reinforcement learning policy`, `self-regulation`, `self-regulated`, `self-regulatory`, `emotion regulation`, `emotional regulation`, `regulation of learning`, `co-regulation`, `socially shared regulation`, `privacy policy`

**Ambiguous cases**

| Case | Decision |
|---|---|
| Analysis of university ChatGPT policies on cheating. | Assign institutional_governance and academic_integrity. |
| Self-regulated learning supported by an AI tutor. | Negative terms remove 'regulation'; not assigned. |
| 'Policymakers should consider these findings' as a closing recommendation only. | One weak term: not assigned. Recommendation sentences are tagged by the claim layer. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "We analysed institutional policies on generative AI at 40 universities." | institutional_governance | institutional_governance (low) | strong 'institutional policy' |
| "The agent learned an optimal policy with a policy gradient method." | none | none | negative terms |
| "School leadership and procurement decisions shaped how the platform was adopted." | institutional_governance | institutional_governance (medium) | strong 'school leadership' plus weak 'procurement' |

**Related:** `academic_integrity`, `privacy`, `teacher_productivity`, `educational_equity`, `algorithmic_bias`

### 2.4.18 `long_term_consequences`: Long-term consequences

**Definition.** Records that study or explicitly discuss consequences of AI use for learning or cognition that unfold over time: over-reliance and dependency, cognitive offloading, deskilling, skill development or atrophy, and effects followed over semesters or years (longitudinal designs).

**Include when**

- One strong term (e.g. 'over-reliance', 'cognitive offloading', 'deskilling', 'long-term effects', 'longitudinal study').
- Or two distinct weak terms (e.g. 'dependence', 'long-term', 'over time', 'automation bias', 'follow-up').

**Exclude when**

- A 'future longitudinal studies are needed' sentence alone: it is a gap cue (collected for future_work), not a studied focus.
- LSTM ('long short-term memory') networks; 'long-term memory' as a memory construct (use knowledge_retention).
- Dependency parsing, dependent variables and follow-up interviews within a single study session.

**Strong terms (18):** `over-reliance`, `overreliance`, `excessive reliance`, `dependence on ai`, `dependency on ai`, `ai dependence`, `ai dependency`, `cognitive offloading`, `deskilling`, `de-skilling`, `skill atrophy`, `cognitive debt`, `metacognitive laziness`, `long-term effect`, `long-term impact`, `long-term consequence`, `unintended consequence`, `longitudinal study`  
**Weak terms (17):** `long-term`, `longitudinal`, `dependence`, `dependency`, `reliance`, `over time`, `sustained`, `follow-up`, `automation bias`, `complacency`, `future skills`, `skill development`, `learned helplessness`, `laziness`, `erosion`, `atrophy`, `multi-year`  
**Negative terms:** `long short-term memory`, `long-term memory`, `long-term care`, `dependency parsing`, `dependency parse`, `dependency relation`, `dependency tree`, `dependent variable`, `follow-up interviews`, `follow-up questions`

**Ambiguous cases**

| Case | Decision |
|---|---|
| 'Future longitudinal studies are needed'. | Future-work sentence: contributes 0 to the score and is stored as a gap cue. |
| A two-semester study of ChatGPT use and grades. | Assign learning_achievement; assign long_term_consequences only if the duration is named with a seed ('longitudinal', 'over time', 'long-term'). Annotators assign it when change over time is a studied question. |
| 'Students may become dependent on AI' in a list of risks. | Enumeration cap and single weak term: not assigned unless dependency is discussed elsewhere. |

**Examples (illustrative, not from the corpus)**

| Sentence | Annotator | Matcher | Why |
|---|---|---|---|
| "Over-reliance on the chatbot was linked to cognitive offloading in later assignments." | long_term_consequences | long_term_consequences (medium) | two strong terms; 'linked to' is associational wording, decided by the claim layer |
| "An LSTM (long short-term memory) model predicted dropout." | none | none | negative term; 'dropout' is one weak engagement term only |
| "A longitudinal study followed writing skill development over time across three years." | long_term_consequences | long_term_consequences (medium) | strong 'longitudinal study' plus weak terms |

**Related:** `critical_thinking`, `knowledge_retention`, `creativity`, `learning_achievement`

---

## 3. Technical implications: how the matcher scores

Full rules are in `taxonomy.json` → `decision_rules`. In short:

1. **Zones.** Only the title and the abstract count. Author keywords, OpenAlex topics or concepts, ERIC descriptors, references and venue names are **not** used, so that the classifier can be evaluated on text alone.
2. **Tokens.** Use spaCy tokens and sentences (spaCy owns sentence boundaries, ADR-0002). Drop hyphen, dash and slash tokens, and possessive tokens, from both the text and the terms. As a result, `post-test` = `post test`, and "teachers' workload" matches `teacher workload`.
3. **Match modes.**
   - `either` (default): the surface **or** lemma sequence matches, so plurals and inflections are not listed.
   - `surface`: for terms whose lemma collides with an unrelated word, such as `grading`/"grade 7", `tutoring`/"tutor", `reasoning`/"the reason" and `scoring`/"scores".
   - `case_sensitive`: for acronyms such as `ITS`, `AES`, `AWE` and `XAI`.

   British and American spellings and closed compounds are listed separately.
4. **Suppression.** A seed hit is discarded if any of these apply:
   - (a) it overlaps a negative term of the same category;
   - (b) it falls in a future-work sentence (the hit is kept as a gap cue);
   - (c) it falls in a scope-negation sentence ("beyond the scope", "was not measured");
   - (d) it fails a context gate, which applies to weak terms such as `workload` (needs a teacher word in the same sentence), `performance` (needs a learner word) and `retention` (needs a memory word).

   **Outcome negation does not suppress**: "did not improve academic performance" is still about achievement. A null finding is a finding.
5. **Merging.** Overlapping hits within a category merge into one hit, keeping the strongest and then the longest. Several terms on the same span count once.
6. **Enumeration cap.** In a sentence with hits in 4 or more categories and at least 2 commas or semicolons, all hits are demoted to weak. Title hits are never demoted.
7. **Score.** Distinct terms are weighted as follows, and each term counts once at its best zone:

   | Term | In title | In abstract |
   |---|---|---|
   | Strong | 4 | 2 |
   | Weak | 2 | 1 |
8. **Assign** a category if there is at least 1 strong term **or** at least 2 distinct weak terms. Otherwise abstain on that category.
9. **Confidence.**
   - **high**: a strong term in the title, **or** score ≥ 4 with at least one strong term spread over at least 2 abstract sentences;
   - **medium**: score ≥ 3;
   - **low**: score 2.

   Confidence is about whether the record is *about* the category, never about the strength of its evidence.
10. **Multi-label, abstention.** There is no cap on the number of categories. If no category is assigned, the record status is `unclassified`.
11. **Output.** Each cue carries its text, zone, sentence index, character offsets, term, strength and rule id (`TAX_<CATEGORY>_<STRONG|WEAK>`). Each category carries id, confidence, score and cues. Each record carries its categories, status and `taxonomy_version`. Final field names follow the Architect's schema (ADR-0001).

**Consequences for the app.**

- Every category count is shown with its confidence mix and the unclassified count. Views offer an "all / medium and high only" toggle.
- `app_sections` in the JSON maps each of the 18 application sections to its primary and secondary categories:
  - topic sections 4–10 use specific categories;
  - sections 1–3 and 11–18 use all categories as a facet.
- Section 16, Analyze Your Own Research, can only offer surface-form matching in the browser, because spaCy lemmas are unavailable in Pyodide. Its results must be labelled "computed in your browser" and may differ from the corpus classifier. Pyodide and Architect decide whether to include this.

## 4. Implementation recommendations

### 4.1 For Pipeline (implementation)

- Implement `nlp/classification/taxonomy.py` from `taxonomy.json` only, with no hard-coded terms. Read `decision_rules` for the weights and thresholds.
- A reasonable route is spaCy `PhraseMatcher` with `attr="LOWER"` and `attr="LEMMA"` (pattern docs processed by the same pipeline), plus an `ORTH` matcher for `case_sensitive` terms [RECOMMENDATION; Syntax may advise].
- Turn every example's `matcher_expected` into a unit test. A throwaway reference implementation of these rules reproduced all 54 `matcher_expected` values (by construction). The `matcher_expected` values agreed with `expected` (the annotator view) in 48 of 54 cases. The 6 differences are deliberate single-cue abstentions [MEASURED: Scholar's scratch script, spaCy 3.8.18, `en_core_web_sm`, 2026-12-04; n = 54 invented sentences, **not** an accuracy estimate].
- Report term collisions found on the dev split to Scholar. Do not edit the term lists silently; any change bumps the taxonomy version.

### 4.2 How to annotate (for Validation's guideline `data/annotations/GUIDELINES.md`)

1. Read the title and the whole abstract. Ignore keywords and metadata.
2. For each of the 18 categories, decide **present / absent / unsure**, using the definition and the include and exclude rules above. Mark the sentence(s) that justify a "present" (sentence indexes are enough).
3. "Present" requires a studied construct or an explicit concern (§2.3). Passing mentions, list sentences, future-work sentences and research-ethics statements are "absent".
4. Null and negative findings count: "no difference in motivation" is about motivation.
5. Use the ambiguous-case decisions above. Write any new hard case into the guideline change log with its decision.
6. If no category is present, label the record `unclassified`. Never force a category.
7. Annotate independently of the matcher output and of the other annotator. Spec authors (Scholar) are never the sole annotator of the benchmark (ADR-0004).
8. Pilot first: two annotators label about 30 **dev** abstracts. Compute per-category Cohen's kappa and rewrite any definition with kappa below about 0.6 (the `research-taxonomy-design` skill). Rare categories may show low kappa despite high raw agreement, so report observed and expected agreement too.

### 4.3 How it will be validated (Validation, `nlp-evaluator`)

- Score against the held-out benchmark in `data/annotations/benchmark/`, frozen in `FROZEN.json` before any rule tuning and disjoint from `dev/` (ADR-0004).
- Metrics (`docs/evaluation-and-benchmarks.md`):
  - micro and macro F1;
  - per-category precision, recall, F1 and **support**;
  - Hamming loss;
  - the unclassified rate (system vs annotators);
  - precision by confidence level, to check that high > medium > low.
- With 60–100 benchmark abstracts, several categories (likely `accessibility`, `knowledge_retention`, `teacher_workload`, `creativity`) may have very few positives. Per-category scores with small support (e.g. under 10) should be shown as "insufficient support" rather than as a number [RECOMMENDATION]. Enriching the benchmark for rare categories by keyword would bias recall estimates, so if used it must be disclosed.
- Until scores exist, the app shows "not yet evaluated" per category. If any pass is AI-assisted, the labels are disclosed as "AI-assisted reference labels, not human gold".
- Known-item recall per category (`academic-literature-search` skill) is reported separately, because a category can look thin when the *search* missed its vocabulary, even if the classifier is accurate.

## 5. Limitations and uncertainties

- **Abstract-only text.** A category studied in the full text but absent from the abstract is missed. Structured abstracts make cues easier to find than unstructured ones, which creates measurement differences by field and venue (`docs/research-methodology.md` §5; `knowledge/academic-research/abstract-interpretation.md`).
- **Vocabulary drift after ChatGPT.** The terms for the same construct changed around 2023. Examples:
  - `chatbot`/`conversational agent` vs `ChatGPT`/`LLM`;
  - `plagiarism` vs `AI detection`;
  - `automated essay scoring` vs `LLM feedback`;
  - `over-reliance` becoming common.

  A fixed lexicon will therefore recall categories unevenly across years, and year-to-year share changes may partly reflect vocabulary rather than topics [UNVERIFIED expectation: to be measured on the dev split by comparing per-category recall for pre-2023 and 2023+ records]. Read trends with this caveat.
- **Overlap between categories.** Overlap is intended (multi-label), but some boundaries are thin:
  - achievement vs retention;
  - critical thinking vs long-term consequences;
  - productivity vs workload;
  - equity vs accessibility vs algorithmic bias;
  - tutoring vs personalisation;
  - integrity vs privacy (proctoring).

  Tie rules are in the ambiguous cases. Expect most disagreement here, and multi-label counts double-count records across categories by design.
- **Rule-based matching limits.** The matcher does not understand word order, scope or paraphrase. Examples:
  - "students from low-income families" works, but an unlisted paraphrase does not;
  - "teachers' and students' stress" passes the teacher gate;
  - the enumeration cap thresholds (4 categories, 2 separators) are untested starting values.
- **Passing-mention heuristics are approximate.** One strong term in a background sentence still yields a **low**-confidence label. That is why confidence is exposed.
- **English and Anglophone vocabulary.** The terms reflect English academic writing. Region-specific terms (e.g. national policy names) are not covered.
- **No category for teachers' general attitudes or for profiling and prediction.** These records may end up `unclassified` or under the construct they predict. That is a design choice, stated here.
- **Not yet piloted.** Definitions have not been tested for inter-annotator agreement. Expect revision after the pilot (§4.2.8).

## 6. Sources

- `docs/research-methodology.md` §2.3 (search and dimension blocks), §2.4, §2.6, §2.12 (anchor reviews), §5 (limitations). Verified: 2026-12-03 (as recorded in that doc).
- `docs/adr/0003-corpus-scope-and-screening.md`, `docs/adr/0004-ownership-and-benchmark-integrity.md`, `docs/adr/0001-static-data-layout.md`, `docs/adr/0002-shared-contracts.md`, `docs/adr/0005-privacy-safe-researcher-explorer.md`. Read: 2026-12-04.
- `docs/project-overview.md` (12-dimension draft and module list). Read: 2026-12-04.
- `knowledge/academic-research/prior-ai-in-education-reviews.md`, `abstract-interpretation.md`, `scholarly-search-strategy.md`. Verified: 2026-12-03.
- `.claude/skills/research-taxonomy-design/` (template, confidence and pilot procedure). Read: 2026-12-04.
- Zawacki-Richter O, Marín VI, Bond M, Gouverneur F (2019). *IJETHE* 16:39. https://doi.org/10.1186/s41239-019-0171-0. Verified via `docs/research-methodology.md` §2.12: 2026-12-03.
- Kulik JA, Fletcher JD (2016). *Review of Educational Research* 86(1). https://doi.org/10.3102/0034654315581420. Verified via `docs/research-methodology.md` §2.12: 2026-12-03.
- Ma W, Adesope OO, Nesbit JC, Liu Q (2014). *Journal of Educational Psychology* 106(4). https://doi.org/10.1037/a0037123. Verified via `docs/research-methodology.md` §2.12: 2026-12-03.

## 7. Verified facts vs. recommendations

| Statement | Status | Basis |
|---|---|---|
| The project lead requires exactly 18 multi-label categories with abstention | Requirement | Step 6 Phase 2 task brief, 2026-12-04 |
| Earlier project docs described 12 dimensions | [VERIFIED] at the time of writing; since updated to 18 (re-checked 2026-12-04 by Meta, MA-011) | `docs/project-overview.md`, `docs/evaluation-and-benchmarks.md`, `scripts/team/team_data.py` |
| Zawacki-Richter et al. (2019) use four application areas incl. adaptive systems/personalisation and ITS | [VERIFIED] | `docs/research-methodology.md` §2.12 |
| Comparison condition and outcome measure moderate ITS results | [VERIFIED] (authors' reports) | Kulik & Fletcher 2016; Ma et al. 2014, via §2.12 |
| Pipeline implements the classifier; Scholar writes the spec | [VERIFIED] | ADR-0004 |
| Scoring weights, thresholds, gates and enumeration cap | [RECOMMENDATION] | This spec; to be checked on the dev split |
| The rules are implementable with string/lemma matching plus counts | [MEASURED] | Reference script reproduced all `matcher_expected` values on 54 invented sentences (spaCy 3.8.18, 2026-12-04); not an accuracy estimate |
| Vocabulary drift lowers recall unevenly across years | [UNVERIFIED] | Expectation; measure per-period recall on dev |
| Per-category accuracy | [MEASURED] on the held-out benchmark (AI-assisted reference labels, not human gold) | `site/data/evaluation.json` `components[taxonomy]`, `reports/nlp-evaluation.md` (Updated 2026-12-04 by Meta, audit MA-011: was "Not yet evaluated") |

## Changelog

| Version | Date | Change |
|---|---|---|
| taxonomy v1.0 | 2026-12-04 | First specification: 18 categories replacing the 12-dimension draft (v0.1 template); decision rules; app-section mapping. |
