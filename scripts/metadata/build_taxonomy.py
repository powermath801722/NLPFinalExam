"""Generate data/metadata/taxonomy.json (Scholar spec, taxonomy v1.0). Scratch helper, not shipped."""
import json
import sys

ILL = "illustrative, not from the corpus"


def S(term, match="either"):
    return {"term": term, "strength": "strong", "match": match}


def W(term, match="either"):
    return {"term": term, "strength": "weak", "match": match}


def ex(text, expected, why):
    return {"text": text, "expected": expected, "matcher_expected": None, "why": why, "status": ILL}


def amb(case, decision):
    return {"case": case, "decision": decision}


C = []

C.append(dict(
    id="learning_achievement", label="Learning achievement",
    definition="Records that study, compare or explicitly discuss learners' academic achievement or learning performance in connection with an AI system: test or exam scores, grades, learning gains, or performance on a learning task (e.g. writing, mathematics, programming). Measured and self-reported achievement both count; the claim layer, not the taxonomy, separates them.",
    include_rules=[
        "One strong term (e.g. 'academic performance', 'learning gains', 'post-test') in the title or in a non-future-work abstract sentence.",
        "Or two distinct weak terms (e.g. 'achievement', 'performance' with a learner context word, 'proficiency').",
        "Reviews and meta-analyses that synthesise achievement outcomes are included.",
        "Studies that predict student achievement (learning analytics) are included because achievement is the studied construct; the design facet shows they are prediction studies, not intervention studies."],
    exclude_rules=[
        "'Performance' of a model, classifier, chatbot or system (accuracy, F1, benchmark scores) is not learner achievement.",
        "'Grade' as a school level ('grade 7', 'fifth-grade students') is a population cue, not achievement.",
        "UTAUT 'performance expectancy' is an acceptance construct, not achievement.",
        "Delayed recall or retention tests only: use knowledge_retention; add learning_achievement only if an immediate outcome is also reported.",
        "Teacher or teaching performance: use teacher_productivity."],
    seed_terms=[S("academic achievement"), S("academic performance"), S("learning achievement"), S("student achievement"),
                S("student performance"), S("learning performance"), S("learning outcome"), S("learning gain"),
                S("test score"), S("exam score"), S("examination score"), S("post-test"), S("posttest"),
                S("achievement test"), S("mathematics achievement"), S("math achievement"), S("writing performance"),
                S("academic outcome"),
                W("achievement"), W("performance"), W("score"), W("proficiency"), W("pre-test"), W("pretest"),
                W("final grade", "surface"), W("course grade", "surface"), W("gpa"), W("learning effectiveness"),
                W("writing quality"), W("reading comprehension"), W("mastery")],
    negative_terms=["model performance", "classification performance", "predictive performance", "prediction performance",
                    "system performance", "performance of the model", "performance expectancy", "grade level",
                    "achievement goal", "teaching performance", "job performance", "propensity score", "credit score",
                    "f1 score", "bleu score", "delayed post-test", "delayed posttest"],
    ambiguous_cases=[
        amb("'Students perceived that ChatGPT improved their learning' (survey of perceptions).",
            "Assign learning_achievement only if the abstract treats learning or performance as an outcome; a perception of usefulness alone is not achievement. The claim layer marks it as perceived."),
        amb("Grade-prediction model with high accuracy for student performance.",
            "Assign (achievement is the studied construct). The 'accuracy' belongs to the model and is not a learner outcome; the design facet separates prediction from intervention studies."),
        amb("'AI has the potential to improve learning outcomes' as the first, background sentence only.",
            "The matcher assigns at most low confidence (one strong abstract term). Annotators label it absent when it is a passing background mention.")],
    examples=[
        ex("Students who used the AI writing assistant achieved higher exam scores than the comparison group.", ["learning_achievement"], "strong term 'exam score' in a finding sentence"),
        ex("The classifier reached high performance in predicting course dropout.", [], "'performance' belongs to the model (negative term); dropout points to student_engagement only as a single weak term"),
        ex("Learning gains on the post-test were similar for the chatbot and the human-tutor groups.", ["learning_achievement", "ai_tutoring"], "two strong achievement terms; 'chatbot' + 'human tutor' are two weak tutoring terms")],
    related_categories=["knowledge_retention", "ai_tutoring", "personalized_learning", "automated_assessment", "motivation"]))

C.append(dict(
    id="knowledge_retention", label="Knowledge retention",
    definition="Records that study or explicitly discuss whether learners keep knowledge or skills after a delay: delayed post-tests, retention or recall tests, long-term memory and forgetting, and retention-oriented techniques (spaced repetition, retrieval practice) delivered or supported by AI.",
    include_rules=[
        "One strong term (e.g. 'delayed post-test', 'knowledge retention', 'spaced repetition').",
        "Or two distinct weak terms, where 'retention', 'retained' and 'recall' count only with a memory or learning context word in the same sentence."],
    exclude_rules=[
        "'Student retention', 'retention rate' or 'course retention' (staying enrolled): use student_engagement.",
        "'Recall' as an evaluation metric ('precision and recall').",
        "Teacher or employee retention; data retention policies (use privacy if a privacy concern is discussed).",
        "Machine-learning 'catastrophic forgetting' and 'long short-term memory' (LSTM) networks."],
    seed_terms=[S("knowledge retention"), S("retention of knowledge"), S("long-term retention"), S("delayed post-test"),
                S("delayed posttest"), S("delayed test"), S("retention test"), S("spaced repetition"), S("retrieval practice"),
                S("vocabulary retention"), S("memory retention"), S("retention of learning"), S("forgetting curve"),
                W("retention"), W("retained", "surface"), W("recall"), W("forgetting"), W("long-term memory"),
                W("memorization"), W("memorisation"), W("durable learning"), W("remembering", "surface"), W("consolidation")],
    negative_terms=["student retention", "retention rate", "course retention", "employee retention", "teacher retention",
                    "data retention", "customer retention", "user retention", "precision and recall", "recall score",
                    "recall rate", "catastrophic forgetting", "long short-term memory", "short-term memory network"],
    ambiguous_cases=[
        amb("A study reports both an immediate and a delayed post-test.", "Assign both learning_achievement and knowledge_retention."),
        amb("'Long-term retention of students in the programme'.", "Enrolment, not memory: do not assign; the negative-term rule removes 'student retention' but annotators check paraphrases like this one."),
        amb("Longitudinal study of AI-supported vocabulary learning over one year.", "Assign knowledge_retention if delayed recall is measured; assign long_term_consequences as well because the study spans a long period.")],
    examples=[
        ex("Vocabulary retention was assessed with a delayed post-test four weeks after the chatbot sessions.", ["knowledge_retention"], "two strong terms"),
        ex("The model achieved a recall of 0.82 on the test set.", [], "'recall' is a metric (negative term)"),
        ex("Flashcards scheduled by spaced repetition reduced forgetting among first-year students.", ["knowledge_retention"], "strong 'spaced repetition' plus weak 'forgetting'")],
    related_categories=["learning_achievement", "long_term_consequences", "personalized_learning"]))

C.append(dict(
    id="critical_thinking", label="Critical thinking",
    definition="Records that study or explicitly discuss learners' critical thinking or related higher-order reasoning (evaluating information and arguments, reflective, analytical or independent thinking, evaluative judgement), whether as an outcome, a skill to be supported, or a concern that AI may weaken it.",
    include_rules=[
        "One strong term (e.g. 'critical thinking', 'higher-order thinking', 'evaluative judgement').",
        "Or two distinct weak terms (e.g. 'argumentation', 'metacognition', 'problem solving').",
        "A stated concern ('may undermine critical thinking') counts; the design facet shows whether it is empirical or a position."],
    exclude_rules=[
        "Generic uses of 'critical' ('critical role', 'critical review', 'critical success factors').",
        "Computational thinking (a different construct; often abbreviated CT, so the abbreviation 'CT' is never matched).",
        "Reasoning by a model ('LLM reasoning', 'chain-of-thought reasoning')."],
    seed_terms=[S("critical thinking"), S("higher-order thinking"), S("higher order thinking"), S("critical reasoning"),
                S("independent thinking"), S("independent reasoning"), S("reflective thinking"), S("analytical thinking"),
                S("evaluative judgement"), S("evaluative judgment"), S("critical thinking disposition"),
                W("reasoning", "surface"), W("problem solving"), W("argumentation"), W("metacognition"), W("metacognitive"),
                W("information literacy"), W("fact-checking"), W("epistemic"), W("higher-order skill"),
                W("cognitive skill"), W("reflection"), W("critical evaluation")],
    negative_terms=["computational thinking", "critical role", "critical review", "critical factor", "critical success factor",
                    "critical incident", "critically important", "critical discourse analysis", "critical period",
                    "chain of thought", "chain-of-thought", "llm reasoning", "model reasoning", "reasoning model"],
    ambiguous_cases=[
        amb("'AI may erode students' critical thinking' in a position paper.", "Assign critical_thinking (explicit concern). Add long_term_consequences only if dependency, over-reliance or long-term change is named."),
        amb("Problem-solving performance in a programming course.", "'Problem solving' is weak: assign critical_thinking only with a second weak or a strong term; the achievement side is covered by learning_achievement."),
        amb("Metacognitive prompts in a self-regulated-learning tool.", "Metacognition is weak; one cue alone does not assign. Self-regulated learning is not institutional regulation (see institutional_governance negatives).")],
    examples=[
        ex("We examined whether reliance on ChatGPT was associated with lower critical thinking scores.", ["critical_thinking", "long_term_consequences"], "strong 'critical thinking'; 'reliance' is only one weak long-term term, so the matcher assigns long_term_consequences only if another long-term term appears; annotators assign it because over-reliance is the studied concern"),
        ex("Low-performing items played a critical role in the reliability of the scale.", [], "'critical role' is a negative term"),
        ex("The tutor prompted argumentation and reflection on the evidence students cited.", ["critical_thinking"], "two weak terms; plus 'tutor' as one weak ai_tutoring term (not enough alone)")],
    related_categories=["creativity", "long_term_consequences", "academic_integrity", "learning_achievement"]))

C.append(dict(
    id="creativity", label="Creativity",
    definition="Records that study or explicitly discuss learners' creativity: creative thinking, divergent thinking, creative performance or self-efficacy, originality of ideas and ideation, including concerns that AI homogenises or replaces creative work.",
    include_rules=[
        "One strong term (e.g. 'creativity', 'creative thinking', 'divergent thinking').",
        "Or two distinct weak terms (e.g. 'ideation', 'originality', 'design thinking')."],
    exclude_rules=[
        "'Novelty effect' (a validity threat) and 'the novelty of this study'.",
        "'Creative Commons' licences.",
        "Content creation by teachers with AI (lesson materials): use teacher_productivity.",
        "Creativity of the AI system itself with no learner construct (e.g. evaluating image-generator outputs)."],
    seed_terms=[S("creativity"), S("creative thinking"), S("divergent thinking"), S("creative problem solving"),
                S("creative self-efficacy"), S("creative performance"), S("creative ability"), S("creative potential"),
                W("creative"), W("originality"), W("novelty"), W("idea generation"), W("ideation"), W("imagination"),
                W("design thinking"), W("brainstorming"), W("creative writing"), W("artistic")],
    negative_terms=["novelty effect", "novelty of this study", "novelty of the study", "creative commons",
                    "content creation", "creative industries"],
    ambiguous_cases=[
        amb("Students used an image generator in an art course; the abstract reports satisfaction only.", "'artistic' plus no other creativity term: not assigned by the matcher. Annotators assign creativity only if creative process or outcome is studied."),
        amb("'Originality' in a plagiarism-detection paper.", "Usually academic_integrity. Count it for creativity only when it describes the novelty of learners' ideas."),
        amb("Creative writing course using ChatGPT for drafting.", "'creative writing' is weak (genre). Assign creativity only with a second cue; writing quality goes to learning_achievement.")],
    examples=[
        ex("Ideation sessions with a generative AI partner produced more ideas but lower originality.", ["creativity"], "two weak terms"),
        ex("A novelty effect may explain the early rise in usage.", [], "'novelty effect' is a negative term"),
        ex("Divergent thinking scores did not differ between the AI-assisted and control classes.", ["creativity"], "strong 'divergent thinking'; a null finding is still about creativity")],
    related_categories=["critical_thinking", "long_term_consequences", "learning_achievement"]))

C.append(dict(
    id="student_engagement", label="Student engagement",
    definition="Records that study or explicitly discuss learners' engagement with learning (behavioural, cognitive, emotional or agentic), participation, time on task, persistence, course completion and dropout, in connection with AI.",
    include_rules=[
        "One strong term (e.g. 'student engagement', 'cognitive engagement', 'time on task').",
        "Or two distinct weak terms; 'participation', 'attention' and 'attendance' count only with a learner context word in the same sentence.",
        "Dropout prediction and course persistence are included (engagement and persistence are the studied constructs)."],
    exclude_rules=[
        "Stakeholder, community, civic or public engagement.",
        "Neural 'attention' (attention mechanism, self-attention).",
        "Technology-acceptance constructs (behavioural intention, perceived usefulness) without an engagement construct.",
        "Teacher engagement: use teacher_productivity or teacher_workload."],
    seed_terms=[S("student engagement"), S("learner engagement"), S("learning engagement"), S("behavioral engagement"),
                S("behavioural engagement"), S("cognitive engagement"), S("emotional engagement"), S("affective engagement"),
                S("academic engagement"), S("classroom engagement"), S("disengagement"), S("time on task"),
                W("engagement"), W("engaged", "surface"), W("participation"), W("persistence"), W("dropout"),
                W("drop out"), W("attendance"), W("course completion"), W("completion rate"), W("student retention"),
                W("active learning"), W("involvement"), W("attention"), W("interactivity")],
    negative_terms=["stakeholder engagement", "community engagement", "public engagement", "civic engagement",
                    "attention mechanism", "self attention", "multi head attention", "attention based",
                    "survey participation", "behavioral intention", "behavioural intention", "teacher engagement",
                    "engagement with the literature"],
    ambiguous_cases=[
        amb("'The chatbot was engaging' (descriptive adjective about the tool).", "'engaging' is not a seed (only 'engaged' surface and 'engagement'). Annotators do not assign for a tool description without a learner construct."),
        amb("Dropout prediction model in a MOOC.", "Assign student_engagement ('dropout' + 'course completion' or 'persistence'); the design facet shows a prediction study."),
        amb("UTAUT study of intention to use ChatGPT.", "Intention to use is acceptance, not engagement: not assigned unless an engagement construct is measured.")],
    examples=[
        ex("Cognitive engagement and time on task increased during the adaptive sessions.", ["student_engagement", "personalized_learning"], "two strong engagement terms; 'adaptive' is one weak personalization term, so annotators decide personalized_learning from the rest of the abstract"),
        ex("The transformer uses self-attention to encode essays.", [], "neural attention (negative term)"),
        ex("Participation in online forums and course completion were higher for students who received AI nudges.", ["student_engagement"], "two weak terms with learner context")],
    related_categories=["motivation", "learning_achievement", "personalized_learning", "ai_tutoring"]))

C.append(dict(
    id="motivation", label="Motivation",
    definition="Records that study or explicitly discuss learners' motivation and related affective-motivational constructs: intrinsic and extrinsic motivation, self-efficacy, interest, achievement goals, enjoyment, anxiety, attitudes towards learning, in connection with AI.",
    include_rules=[
        "One strong term (e.g. 'motivation', 'self-efficacy', 'intrinsic motivation').",
        "Or two distinct weak terms (e.g. 'interest', 'enjoyment', 'anxiety', 'attitude', 'satisfaction')."],
    exclude_rules=[
        "Teacher motivation or teacher self-efficacy: use teacher_productivity or teacher_workload as appropriate.",
        "'This study was motivated by' (authors' rationale).",
        "Technology-acceptance constructs (perceived usefulness, perceived ease of use, behavioural intention, performance expectancy) unless a motivational construct is also measured.",
        "'Confidence interval', 'confidence score', 'conflict of interest'."],
    seed_terms=[S("motivation"), S("learning motivation"), S("intrinsic motivation"), S("extrinsic motivation"),
                S("academic motivation"), S("amotivation"), S("self-efficacy"), S("achievement goal"), S("goal orientation"),
                S("self-determination theory"), S("expectancy-value"), S("learning interest"), S("situational interest"),
                S("foreign language anxiety"), S("mathematics anxiety"), S("math anxiety"),
                W("motivated", "surface"), W("motivating", "surface"), W("interest"), W("enjoyment"), W("satisfaction"),
                W("attitude"), W("anxiety"), W("confidence"), W("autonomy"), W("boredom"), W("curiosity"),
                W("willingness to communicate"), W("enthusiasm")],
    negative_terms=["teacher motivation", "teacher self-efficacy", "teaching self-efficacy", "motivated by",
                    "conflict of interest", "interest rate", "confidence interval", "confidence score", "confidence level",
                    "performance expectancy", "perceived usefulness", "perceived ease of use", "behavioral intention",
                    "behavioural intention", "attitude toward using", "attitude towards using", "user satisfaction"],
    ambiguous_cases=[
        amb("TAM study: 'attitude toward using ChatGPT' predicted 'behavioural intention'.", "Negative terms suppress both; not assigned unless another motivational construct is present."),
        amb("Pre-service teachers' self-efficacy for teaching with AI.", "'teacher self-efficacy' is a negative term; annotators assign teacher_productivity if professional practice is the focus. Pre-service teachers studied as learners of a course may receive motivation; record the reasoning."),
        amb("'Students reported higher satisfaction with the chatbot'.", "One weak term: not assigned alone. Satisfaction with a tool is usability; assign motivation only with a motivational construct.")],
    examples=[
        ex("Learners in the chatbot condition reported higher intrinsic motivation and self-efficacy.", ["motivation", "ai_tutoring"], "two strong motivation terms; 'chatbot' alone is one weak tutoring term, so annotators decide ai_tutoring from the rest of the abstract"),
        ex("This study was motivated by the rapid spread of generative AI.", [], "'motivated by' is a negative term"),
        ex("Speaking anxiety fell and enjoyment rose after practice with the voice assistant.", ["motivation"], "two weak terms")],
    related_categories=["student_engagement", "learning_achievement", "personalized_learning"]))

C.append(dict(
    id="personalized_learning", label="Personalized learning",
    definition="Records that study or explicitly discuss AI that adapts content, sequence, pace, difficulty or feedback to the individual learner: adaptive learning systems, learner or student modelling, knowledge tracing used for adaptation, learning-path recommendation and individualised or differentiated instruction.",
    include_rules=[
        "One strong term (e.g. 'personalized learning', 'adaptive learning', 'individualized instruction', 'learner modelling').",
        "Or two distinct weak terms (e.g. 'personalization', 'adaptive', 'knowledge tracing', 'recommender system').",
        "British and American spellings are listed separately because lemmatisers do not merge them."],
    exclude_rules=[
        "Interactive tutoring dialogue alone: use ai_tutoring (add personalized_learning only when adaptation is named).",
        "Computerised adaptive testing: use automated_assessment.",
        "Optimiser or ML names ('adaptive moment estimation', 'adaptive boosting', ANFIS) and 'adaptive behaviour' (a special-education construct)."],
    seed_terms=[S("personalized learning"), S("personalised learning"), S("adaptive learning"), S("adaptive learning system"),
                S("adaptive learning platform"), S("individualized instruction"), S("individualised instruction"),
                S("individualized learning"), S("individualised learning"), S("differentiated instruction"),
                S("learning path recommendation"), S("personalized learning path"), S("adaptive instruction"),
                S("adaptive e-learning"), S("adaptive hypermedia"), S("learner modeling"), S("learner modelling"),
                S("student modeling"), S("student modelling"),
                W("personalization"), W("personalisation"), W("personalized", "surface"), W("personalised", "surface"),
                W("adaptive"), W("adaptivity"), W("learner model"), W("student model"), W("knowledge tracing"),
                W("recommender system"), W("learning path"), W("learning style"), W("self-paced"), W("mastery learning"),
                W("tailored", "surface")],
    negative_terms=["adaptive moment estimation", "adaptive boosting", "adaptive neuro fuzzy", "adaptive neuro-fuzzy",
                    "adaptive testing", "adaptive behavior", "adaptive behaviour", "adaptive expertise", "adaptive capacity",
                    "personalized medicine"],
    ambiguous_cases=[
        amb("An intelligent tutoring system that selects problems from a student model.", "Assign ai_tutoring (strong) and personalized_learning if 'student model' plus another adaptation term is present; annotators assign both when adaptation is described."),
        amb("Generic list 'personalization, efficiency and accessibility' in an opening sentence.", "If the sentence lists terms from 4 or more categories, the enumeration cap demotes the hits; one weak term does not assign. Annotators treat it as a passing mention."),
        amb("Learning-style matching (e.g. VARK) with AI.", "Assign (it is a personalization claim) and leave appraisal of learning-styles evidence to the evidence layer; do not endorse the construct.")],
    examples=[
        ex("An adaptive learning platform adjusted task difficulty using knowledge tracing.", ["personalized_learning"], "strong 'adaptive learning platform' plus weak 'knowledge tracing'"),
        ex("The network was trained with adaptive moment estimation.", [], "optimiser name (negative term)"),
        ex("Personalised learning paths were generated from each student model.", ["personalized_learning"], "weak 'personalised' plus 'learning path' plus 'student model'")],
    related_categories=["ai_tutoring", "automated_assessment", "learning_achievement", "student_engagement", "educational_equity"]))

C.append(dict(
    id="ai_tutoring", label="AI tutoring",
    definition="Records that study or explicitly discuss AI that tutors learners interactively: intelligent tutoring systems, AI or LLM tutors, conversational and pedagogical agents used for instruction, hinting and step-based help, including comparisons with human tutoring or conventional instruction.",
    include_rules=[
        "One strong term (e.g. 'intelligent tutoring system', 'AI tutor', 'tutoring'); the acronym 'ITS'/'ITSs' matches case-sensitively only.",
        "Or two distinct weak terms (e.g. 'chatbot', 'pedagogical agent', 'hints', 'scaffolding', 'human tutor').",
        "Record the comparison condition separately when stated (human tutor, large-group instruction, no tutoring); this matters for interpretation (docs/research-methodology.md §2.12)."],
    exclude_rules=[
        "Peer tutoring without an AI tutor.",
        "General-purpose chatbot use for writing or information seeking without tutoring interaction: one weak term only, not assigned unless a second tutoring cue appears.",
        "Lower-case 'its' (possessive)."],
    seed_terms=[S("intelligent tutoring system"), S("intelligent tutoring"), S("tutoring system"), S("ai tutor"),
                S("ai tutoring"), S("virtual tutor"), S("conversational tutor"), S("cognitive tutor"), S("automated tutor"),
                S("computer tutor"), S("chatbot tutor"), S("llm tutor"), S("socratic tutor"), S("dialogue-based tutoring"),
                S("step-based tutoring"), S("tutoring", "surface"), S("ITS", "case_sensitive"), S("ITSs", "case_sensitive"),
                W("tutor"), W("pedagogical agent"), W("conversational agent"), W("chatbot"), W("virtual assistant"),
                W("teaching assistant"), W("hint"), W("socratic"), W("scaffolding"), W("human tutor"), W("one-on-one"),
                W("homework help")],
    negative_terms=["peer tutoring", "peer tutor", "tutorial"],
    ambiguous_cases=[
        amb("ChatGPT used as a homework helper with no comparison group.", "Assign ai_tutoring if a second tutoring cue appears ('homework help' + 'chatbot'); the comparison facet is 'none stated'."),
        amb("An ITS that also adapts problem selection.", "Assign ai_tutoring; add personalized_learning only when adaptation terms appear (see personalized_learning)."),
        amb("Comparison of human tutors with an LLM grader.", "Grading is automated_assessment; assign ai_tutoring only if tutoring interaction is studied.")],
    examples=[
        ex("Students who worked with the intelligent tutoring system outperformed those in large-group instruction.", ["ai_tutoring"], "strong term; whether 'outperformed' is a reported finding is decided by the claim layer"),
        ex("The pedagogical agent offered hints when learners made errors.", ["ai_tutoring"], "two weak terms"),
        ex("A peer tutoring programme ran alongside the course.", [], "'peer tutoring' is a negative term")],
    related_categories=["personalized_learning", "learning_achievement", "automated_assessment", "student_engagement"]))

C.append(dict(
    id="teacher_productivity", label="Teacher productivity",
    definition="Records that study or explicitly discuss how AI relates to the efficiency, output or quality of teachers' professional work: lesson and materials planning, instructional design, instructional or teaching quality, time saved on teaching tasks, teachers' use of AI as a work assistant, and professional development aimed at that use.",
    include_rules=[
        "One strong term (e.g. 'lesson planning', 'instructional quality', 'teacher productivity').",
        "Or two distinct weak terms; most weak terms ('efficiency', 'productivity', 'time saving') count only when a teacher context word (teacher, instructor, educator, faculty, lecturer, professor, teaching staff) appears in the same sentence or the title."],
    exclude_rules=[
        "Teachers mentioned only as raters of student work or as annotators.",
        "Teachers' general attitudes towards AI without reference to their work practice: no category among the 18 covers this; the population facet (teachers) still records it.",
        "Computational, energy or algorithmic efficiency.",
        "Burden, burnout or workload framing: use teacher_workload (both may apply)."],
    seed_terms=[S("teacher productivity"), S("teaching efficiency"), S("teacher efficiency"), S("lesson planning"),
                S("lesson plan"), S("lesson preparation"), S("instructional quality"), S("teaching quality"),
                S("quality of teaching"), S("instructional planning"), S("teaching material"),
                S("teacher professional development"),
                W("productivity"), W("efficiency"), W("time saving"), W("time savings"), W("save time"), W("saving time"),
                W("instructional design"), W("course design"), W("material development"), W("materials development"),
                W("teaching practice"), W("professional development"), W("content creation"), W("teacher support")],
    negative_terms=["computational efficiency", "energy efficiency", "efficiency of the algorithm", "model efficiency",
                    "learning efficiency", "research productivity", "sample efficiency"],
    ambiguous_cases=[
        amb("Pre-service teachers' attitudes to ChatGPT.", "Not assigned unless professional work (planning, instruction) is studied; they appear under the teachers population facet."),
        amb("'Automated grading could save teachers time'.", "Assign automated_assessment; 'save time' with teacher context is one weak productivity term, so teacher_productivity needs a second cue. Annotators assign it if time saving is studied, not just asserted."),
        amb("Teachers using ChatGPT to generate quizzes.", "Assign teacher_productivity ('content creation'/'materials' with teacher context) and automated_assessment if item generation is evaluated.")],
    examples=[
        ex("Teachers used the assistant for lesson planning and reported better instructional quality.", ["teacher_productivity"], "two strong terms"),
        ex("The pruned model doubled computational efficiency.", [], "negative term"),
        ex("Instructors saw time savings in course design when drafting with an LLM.", ["teacher_productivity"], "two weak terms with teacher context")],
    related_categories=["teacher_workload", "automated_assessment", "institutional_governance"]))

C.append(dict(
    id="teacher_workload", label="Teacher workload",
    definition="Records that study or explicitly discuss the amount, intensity or burden of teachers' work in relation to AI: workload, time demands, administrative and grading burden, stress, burnout and well-being, whether AI is presented as reducing or adding to them.",
    include_rules=[
        "One strong term (e.g. 'teacher workload', 'teacher burnout', 'grading burden').",
        "Or two distinct weak terms; all weak terms ('workload', 'burnout', 'stress', 'burden') count only with a teacher context word in the same sentence or the title."],
    exclude_rules=[
        "Student workload, academic stress of students, cognitive load.",
        "Computational or server load; cloud 'workload prediction'.",
        "Efficiency or quality of teaching without a burden framing: use teacher_productivity."],
    seed_terms=[S("teacher workload"), S("workload of teachers"), S("instructor workload"), S("faculty workload"),
                S("educator workload"), S("teacher burnout"), S("teacher stress"), S("teacher well-being"),
                S("teacher wellbeing"), S("grading burden"), S("grading workload"), S("marking workload"), S("marking load"),
                S("work intensification"), S("administrative burden"),
                W("workload"), W("burnout"), W("stress"), W("well-being"), W("wellbeing"), W("burden"),
                W("administrative task"), W("time-consuming"), W("time pressure"), W("overtime"), W("working hours"),
                W("exhaustion"), W("job satisfaction"), W("work-life balance")],
    negative_terms=["cognitive load", "student workload", "computational load", "server load", "workload prediction",
                    "stress test", "academic stress", "student stress", "student well-being", "student wellbeing"],
    ambiguous_cases=[
        amb("'AI can reduce teachers' workload' as a claim in the introduction.", "Strong term ('teacher workload' after possessive stripping) gives low confidence if it is the only cue; annotators mark absent if it is only background framing."),
        amb("A sentence mentions both teachers' and students' stress.", "The gate passes (teacher context present). Annotators assign teacher_workload only if teacher stress is studied."),
        amb("Automated feedback reduced instructors' grading time.", "Assign automated_assessment. 'Grading time' is not a workload seed, so the matcher assigns teacher_workload only if a burden term ('workload', 'time-consuming', 'burden') also appears with teacher context. Annotators assign teacher_workload when the burden of grading is the framing.")],
    examples=[
        ex("Teachers reported lower workload and less burnout after adopting the grading assistant.", ["teacher_workload", "automated_assessment"], "two gated weak terms; 'grading' is one weak assessment term, so annotators confirm automated_assessment from the rest of the abstract"),
        ex("Cognitive load was lower in the worked-example condition.", [], "negative term"),
        ex("Faculty workload rose because AI-detection checks added administrative tasks.", ["teacher_workload", "academic_integrity"], "strong 'faculty workload'; 'ai detection' is a strong integrity term")],
    related_categories=["teacher_productivity", "automated_assessment", "institutional_governance", "academic_integrity"]))

C.append(dict(
    id="accessibility", label="Accessibility",
    definition="Records that study or explicitly discuss making AI-supported education usable by learners with disabilities or specific access needs (sensory, physical, cognitive or learning disabilities, neurodivergence), including assistive technology, accessible design and universal design for learning.",
    include_rules=[
        "One strong term (e.g. 'students with disabilities', 'assistive technology', 'dyslexia', 'universal design for learning').",
        "Or two distinct weak terms (e.g. 'accessibility', 'text-to-speech', 'inclusive design')."],
    exclude_rules=[
        "'Accessible' meaning available or easy to obtain ('easily accessible', 'freely accessible').",
        "Blinding in research design ('double-blind', 'blind review').",
        "Socioeconomic or geographic access without a disability focus: use educational_equity."],
    seed_terms=[S("disability"), S("learners with disabilities"), S("students with disabilities"),
                S("special educational needs"), S("special education"), S("special needs"), S("assistive technology"),
                S("universal design for learning"), S("visually impaired"), S("visual impairment"), S("blind students"),
                S("blind learners"), S("deaf"), S("hard of hearing"), S("hearing impairment"), S("dyslexia"), S("autism"),
                S("autistic"), S("adhd"), S("neurodivergent"), S("neurodiverse"), S("intellectual disability"),
                S("learning disability"), S("screen reader"), S("sign language"), S("web accessibility"),
                W("accessibility"), W("accessible"), W("inclusive education"), W("inclusive design"), W("text-to-speech"),
                W("speech-to-text"), W("captioning"), W("caption"), W("alternative text"), W("impairment"), W("assistive")],
    negative_terms=["easily accessible", "readily accessible", "freely accessible", "publicly accessible", "openly accessible",
                    "accessible anytime", "double blind", "single blind", "blind review", "blind peer review", "blinded",
                    "data accessibility", "accessibility of data"],
    ambiguous_cases=[
        amb("'ChatGPT makes feedback more accessible to all students' (one-line benefit claim).", "One weak term: not assigned. If access across social groups is studied, consider educational_equity instead."),
        amb("Speech recognition for language learners without disabilities.", "'speech-to-text' alone is one weak term; not assigned. Assign only with a disability or access-need focus."),
        amb("Inclusive education policy that covers both disability and poverty.", "Assign accessibility (disability) and educational_equity (poverty); both may apply.")],
    examples=[
        ex("A text-to-speech tutor was co-designed with students with dyslexia.", ["accessibility"], "strong 'dyslexia' plus weak 'text-to-speech'; 'tutor' is one weak tutoring term only"),
        ex("The materials are freely accessible online.", [], "negative term"),
        ex("We evaluated screen reader compatibility of three AI chat interfaces.", ["accessibility"], "strong 'screen reader'")],
    related_categories=["educational_equity", "personalized_learning", "algorithmic_bias"]))

C.append(dict(
    id="educational_equity", label="Educational equity",
    definition="Records that study or explicitly discuss the fair distribution of AI-related educational access, opportunities and outcomes across social groups: digital divide, socioeconomic, rural or urban, gender, racial or ethnic, linguistic or regional disparities, under-served or marginalised learners, and differential effects across such groups.",
    include_rules=[
        "One strong term (e.g. 'equity', 'digital divide', 'achievement gap', 'underserved').",
        "Or two distinct weak terms (e.g. 'socioeconomic', 'rural', 'gender differences', 'english language learners')."],
    exclude_rules=[
        "'Inclusion criteria' and 'exclusion criteria' (study method).",
        "Fairness of an algorithm's outputs: use algorithmic_bias (both may apply when group disparities in AI outputs affect learners).",
        "Disability access: use accessibility (both may apply).",
        "Financial 'equity' (brand, private or home equity)."],
    seed_terms=[S("educational equity"), S("equity"), S("inequity"), S("inequality"), S("digital divide"), S("achievement gap"),
                S("educational disparities"), S("socioeconomic disparities"), S("underserved"), S("under-served"),
                S("marginalized"), S("marginalised"), S("low-income"), S("disadvantaged students"), S("equitable access"),
                S("digital inequality"), S("social justice"),
                W("socioeconomic"), W("socio-economic"), W("rural"), W("gender differences"), W("gender gap"),
                W("minority"), W("ethnic"), W("racial"), W("english language learners"), W("language minority"),
                W("first-generation"), W("global south"), W("developing countries"), W("low-resource"),
                W("affordability"), W("inclusion"), W("inclusive"), W("diversity"), W("equitable"),
                W("widening participation")],
    negative_terms=["inclusion criteria", "exclusion criteria", "inclusion and exclusion", "brand equity", "private equity",
                    "home equity", "lexical diversity", "data diversity", "diversity of topics", "racial bias",
                    "ethnic bias"],
    ambiguous_cases=[
        amb("'Low-resource languages' in an NLP paper on educational chatbots.", "Weak term: assign educational_equity only if access for speakers of those languages is discussed, not just model training data."),
        amb("Gender as a control variable in a regression.", "'gender differences' may match; annotators assign only if differential outcomes are a studied question, not a covariate."),
        amb("Algorithmic grading that scores non-native writers lower.", "Assign algorithmic_bias and educational_equity (group disparity affecting learners).")],
    examples=[
        ex("The digital divide shaped which rural schools could use the AI platform.", ["educational_equity"], "strong 'digital divide' plus weak 'rural'"),
        ex("Inclusion criteria required an English abstract.", [], "method term (negative)"),
        ex("Gains were larger for students from low-income families than for their peers.", ["educational_equity"], "strong 'low-income'; a differential-outcome question")],
    related_categories=["accessibility", "algorithmic_bias", "personalized_learning", "institutional_governance"]))

C.append(dict(
    id="privacy", label="Privacy",
    definition="Records that study or explicitly discuss the collection, use and protection of learners' or teachers' data in AI-supported education: privacy, data protection law, consent for data use, data security, monitoring, proctoring and surveillance.",
    include_rules=[
        "One strong term (e.g. 'privacy', 'data protection', 'GDPR', 'surveillance').",
        "Or two distinct weak terms (e.g. 'student data', 'consent', 'proctoring', 'monitoring')."],
    exclude_rules=[
        "Research-ethics statements about the authors' own study ('informed consent was obtained').",
        "'Data' used only as research data.",
        "Eye tracking, object tracking, self-monitoring and progress monitoring as learning-science measures."],
    seed_terms=[S("privacy"), S("data privacy"), S("student privacy"), S("data protection"), S("gdpr"), S("ferpa"), S("coppa"),
                S("surveillance"), S("dataveillance"), S("personal data"), S("privacy-preserving"), S("data breach"),
                S("privacy concern"),
                W("consent"), W("informed consent"), W("confidentiality"), W("anonymization"), W("anonymisation"),
                W("anonymity"), W("data security"), W("student data"), W("learner data"), W("data governance"),
                W("monitoring", "surface"), W("tracking", "surface"), W("proctoring"), W("facial recognition"), W("biometric"),
                W("federated learning"), W("data ownership"), W("sensitive data"), W("data sharing")],
    negative_terms=["informed consent was obtained", "consent was obtained", "written informed consent",
                    "participants provided consent", "provided informed consent", "eye tracking", "object tracking",
                    "self monitoring", "progress monitoring"],
    ambiguous_cases=[
        amb("AI-based online exam proctoring to detect cheating.", "Assign privacy (if monitoring or surveillance concerns are discussed or 'proctoring' plus another privacy cue) and academic_integrity."),
        amb("'All data were anonymised' in a methods sentence.", "Research-ethics statement: one weak term, not assigned. Annotators mark absent."),
        amb("Learning analytics dashboard tracking student clicks.", "'tracking' alone is weak: assign privacy only when data protection, consent or surveillance is discussed.")],
    examples=[
        ex("Students voiced privacy concerns about the proctoring software.", ["privacy", "academic_integrity"], "strong privacy terms; 'proctoring' is one weak integrity term, so annotators confirm integrity from the rest of the abstract"),
        ex("Written informed consent was obtained from all participants.", [], "research-ethics statement (negative term)"),
        ex("Under the GDPR, schools must justify storing learner data in chatbot logs.", ["privacy", "institutional_governance"], "strong 'gdpr'; governance only if policy/regulation is a second cue")],
    related_categories=["algorithmic_bias", "academic_integrity", "institutional_governance"]))

C.append(dict(
    id="algorithmic_bias", label="Algorithmic bias",
    definition="Records that study or explicitly discuss bias, unfairness or discrimination in AI models, data or outputs used in education, and the related transparency, explainability and accountability of those systems.",
    include_rules=[
        "One strong term (e.g. 'algorithmic bias', 'algorithmic fairness', 'disparate impact', 'debiasing').",
        "Or two distinct weak terms (e.g. 'bias', 'fairness', 'stereotype', 'explainability', 'transparency')."],
    exclude_rules=[
        "Research-method biases (response, selection, publication, sampling, self-report, recall, common method, social desirability; 'risk of bias').",
        "Psychometric 'item discrimination' and the 'bias' term of a neural network.",
        "Human over-trust in AI ('automation bias'): use long_term_consequences."],
    seed_terms=[S("algorithmic bias"), S("algorithmic fairness"), S("algorithmic discrimination"), S("model bias"), S("ai bias"),
                S("data bias"), S("dataset bias"), S("training data bias"), S("biased algorithm"), S("fairness-aware"),
                S("disparate impact"), S("demographic parity"), S("equalized odds"), S("equalised odds"),
                S("protected attribute"), S("debiasing"), S("algorithmic accountability"), S("llm bias"),
                W("bias"), W("biased"), W("fairness"), W("discrimination"), W("discriminatory"), W("stereotype"),
                W("stereotyping"), W("explainability"), W("explainable ai"), W("XAI", "case_sensitive"), W("transparency"),
                W("interpretability"), W("accountability"), W("black box"), W("gender bias"), W("racial bias"),
                W("cultural bias"), W("linguistic bias")],
    negative_terms=["response bias", "self-report bias", "selection bias", "publication bias", "risk of bias", "sampling bias",
                    "recall bias", "social desirability bias", "common method bias", "automation bias", "confirmation bias",
                    "item discrimination", "discrimination index", "discrimination parameter", "bias term",
                    "bias-variance", "bias correction", "attentional bias"],
    ambiguous_cases=[
        amb("'Self-report bias is a limitation of this study'.", "Research-method bias (negative term): not assigned."),
        amb("Automated essay scores differ by students' first language.", "Assign algorithmic_bias (group disparity in AI output) and educational_equity."),
        amb("Explainable dropout-prediction dashboard with no fairness analysis.", "'explainability' plus 'transparency' are two weak terms and assign low; annotators assign only when transparency or accountability of the AI is a studied concern, not a feature list.")],
    examples=[
        ex("Scores from the grading model showed disparate impact on students from low-income families.", ["algorithmic_bias", "educational_equity"], "strong 'disparate impact' and strong 'low-income'; 'grading' is one weak assessment term, so annotators decide automated_assessment from the rest of the abstract"),
        ex("Publication bias cannot be ruled out.", [], "method bias (negative term)"),
        ex("Gender stereotypes appeared in the chatbot's career advice, raising fairness concerns.", ["algorithmic_bias"], "two weak terms")],
    related_categories=["educational_equity", "privacy", "automated_assessment", "institutional_governance", "accessibility"]))

C.append(dict(
    id="academic_integrity", label="Academic integrity",
    definition="Records that study or explicitly discuss honesty in learners' academic work in the presence of AI: plagiarism, cheating, contract cheating, unauthorised AI use, authorship of submitted work, AI-text detection and assessment security.",
    include_rules=[
        "One strong term (e.g. 'academic integrity', 'plagiarism', 'cheating', 'AI detector').",
        "Or two distinct weak terms (e.g. 'authorship', 'originality', 'proctoring', 'misuse')."],
    exclude_rules=[
        "Research integrity or misconduct of the authors or of science in general.",
        "Data integrity, system integrity, structural integrity.",
        "'Cheat sheet' (study aid)."],
    seed_terms=[S("academic integrity"), S("academic dishonesty"), S("academic misconduct"), S("plagiarism"), S("plagiarize"),
                S("plagiarise"), S("cheating"), S("contract cheating"), S("ghostwriting"), S("essay mill"),
                S("ai detection"), S("ai detector"), S("ai-generated text detection"), S("ai text detection"),
                S("gptzero"), S("turnitin"), S("assessment security"), S("academic honesty"),
                W("integrity"), W("authorship"), W("originality"), W("honesty"), W("misconduct"), W("proctoring"),
                W("detector"), W("detection tool"), W("ai-generated text"), W("ai-generated content"), W("watermark"),
                W("watermarking"), W("honor code"), W("honour code"), W("misuse"), W("unauthorized"), W("unauthorised")],
    negative_terms=["research integrity", "data integrity", "integrity of the data", "structural integrity", "system integrity",
                    "scientific misconduct", "research misconduct", "cheat sheet"],
    ambiguous_cases=[
        amb("Evaluation of GPTZero accuracy on student essays.", "Assign academic_integrity; the design facet shows a system evaluation."),
        amb("University ChatGPT policies on cheating.", "Assign academic_integrity and institutional_governance."),
        amb("'Students may misuse ChatGPT' as one line among other risks.", "One weak term: not assigned; enumeration cap applies if the sentence lists 4 or more categories.")],
    examples=[
        ex("Instructors doubted the reliability of AI detectors for identifying plagiarism.", ["academic_integrity"], "two strong terms"),
        ex("Data integrity checks removed incomplete records.", [], "negative term"),
        ex("Questions of authorship and originality arise when students co-write with LLMs.", ["academic_integrity"], "two weak terms")],
    related_categories=["automated_assessment", "institutional_governance", "privacy", "critical_thinking"]))

C.append(dict(
    id="automated_assessment", label="Automated assessment",
    definition="Records that study or explicitly discuss AI that assesses learners or their work: automated scoring and grading (essays, short answers, code), AI-generated feedback, automated writing evaluation, item and question generation, and computerised adaptive testing.",
    include_rules=[
        "One strong term (e.g. 'automated essay scoring', 'automated feedback', 'question generation'); acronyms 'AES' and 'AWE' match case-sensitively and are weak.",
        "Or two distinct weak terms (e.g. 'grading', 'rubric', 'feedback', 'formative assessment')."],
    exclude_rules=[
        "'Assessment' meaning the authors' evaluation of a system, risk assessment, needs assessment or quality assessment of studies.",
        "Participant feedback about a tool (usability comments), 'feedback loop'.",
        "Credit scoring, propensity scores."],
    seed_terms=[S("automated essay scoring"), S("automatic essay scoring"), S("automated scoring"), S("automatic scoring"),
                S("automated grading"), S("automatic grading"), S("auto-grading"), S("autograding"), S("automated assessment"),
                S("automatic assessment"), S("automated feedback"), S("automatic feedback"), S("ai-generated feedback"),
                S("ai feedback"), S("feedback generation"), S("automated writing evaluation"), S("short answer grading"),
                S("automatic question generation"), S("question generation"), S("item generation"),
                S("computerized adaptive testing"), S("computer adaptive testing"), S("machine scoring"),
                W("AES", "case_sensitive"), W("AWE", "case_sensitive"), W("assessment"), W("grading", "surface"), W("scoring", "surface"),
                W("feedback"), W("rubric"), W("formative assessment"), W("summative assessment"), W("formative feedback"),
                W("corrective feedback"), W("marking", "surface"), W("grader"), W("e-assessment"), W("peer assessment"),
                W("learning analytics dashboard")],
    negative_terms=["risk assessment", "needs assessment", "quality assessment", "assessment of the model", "feedback loop",
                    "participant feedback", "feedback from participants", "user feedback", "credit scoring",
                    "propensity score", "scoring function"],
    ambiguous_cases=[
        amb("'We assess the accuracy of an LLM' with no student assessment task.", "'assess' is not a seed and 'assessment of the model' is negative: not assigned."),
        amb("ChatGPT feedback on student essays compared with teacher feedback.", "Assign automated_assessment ('ai feedback'/'feedback' + 'essay' context; annotators confirm)."),
        amb("Computerised adaptive testing.", "Assign automated_assessment, not personalized_learning (adaptive testing is a negative term there).")],
    examples=[
        ex("Automated essay scoring agreed with human raters on most rubric criteria.", ["automated_assessment"], "strong term plus weak 'rubric'"),
        ex("Participant feedback on the app's usability was positive.", [], "negative term"),
        ex("Formative feedback generated by an LLM was compared with teacher marking.", ["automated_assessment"], "two weak terms; 'feedback generation' would be strong in that word order")],
    related_categories=["academic_integrity", "teacher_workload", "teacher_productivity", "learning_achievement", "algorithmic_bias"]))

C.append(dict(
    id="institutional_governance", label="Institutional governance",
    definition="Records that study or explicitly discuss how schools, universities, education systems and governments govern AI in education: institutional and national policies and guidelines, regulation and legal frameworks, governance structures, adoption strategies, leadership and procurement decisions.",
    include_rules=[
        "One strong term (e.g. 'governance', 'institutional policy', 'AI Act', 'institutional adoption').",
        "Or two distinct weak terms (e.g. 'policy', 'guidelines', 'regulation', 'leadership', 'policymakers')."],
    exclude_rules=[
        "Reinforcement-learning 'policy' (policy network, policy gradient, optimal policy).",
        "Self-regulation, self-regulated learning, emotion regulation, co-regulation (learning-science constructs).",
        "Individual technology adoption intentions (TAM/UTAUT) without an institutional actor."],
    seed_terms=[S("governance"), S("ai governance"), S("institutional policy"), S("university policy"), S("ai policy"),
                S("education policy"), S("educational policy"), S("policy framework"), S("regulatory framework"),
                S("eu ai act"), S("ai act"), S("institutional adoption"), S("institutional strategy"), S("national strategy"),
                S("ministry of education"), S("school leadership"),
                W("policy"), W("guideline"), W("guidance"), W("regulation"), W("regulatory"), W("legislation"),
                W("leadership"), W("administrator"), W("decision-maker"), W("policymaker"), W("policy maker"),
                W("unesco"), W("oecd"), W("procurement"), W("accreditation"), W("code of conduct"), W("responsible ai"),
                W("ethical guidelines"), W("implementation strategy")],
    negative_terms=["policy network", "policy gradient", "policy optimization", "policy optimisation", "optimal policy",
                    "reinforcement learning policy", "self-regulation", "self-regulated", "self-regulatory",
                    "emotion regulation", "emotional regulation", "regulation of learning", "co-regulation",
                    "socially shared regulation", "privacy policy"],
    ambiguous_cases=[
        amb("Analysis of university ChatGPT policies on cheating.", "Assign institutional_governance and academic_integrity."),
        amb("Self-regulated learning supported by an AI tutor.", "Negative terms remove 'regulation'; not assigned."),
        amb("'Policymakers should consider these findings' as a closing recommendation only.", "One weak term: not assigned. Recommendation sentences are tagged by the claim layer.")],
    examples=[
        ex("We analysed institutional policies on generative AI at 40 universities.", ["institutional_governance"], "strong 'institutional policy'"),
        ex("The agent learned an optimal policy with a policy gradient method.", [], "negative terms"),
        ex("School leadership and procurement decisions shaped how the platform was adopted.", ["institutional_governance"], "strong 'school leadership' plus weak 'procurement'")],
    related_categories=["academic_integrity", "privacy", "teacher_productivity", "educational_equity", "algorithmic_bias"]))

C.append(dict(
    id="long_term_consequences", label="Long-term consequences",
    definition="Records that study or explicitly discuss consequences of AI use for learning or cognition that unfold over time: over-reliance and dependency, cognitive offloading, deskilling, skill development or atrophy, and effects followed over semesters or years (longitudinal designs).",
    include_rules=[
        "One strong term (e.g. 'over-reliance', 'cognitive offloading', 'deskilling', 'long-term effects', 'longitudinal study').",
        "Or two distinct weak terms (e.g. 'dependence', 'long-term', 'over time', 'automation bias', 'follow-up')."],
    exclude_rules=[
        "A 'future longitudinal studies are needed' sentence alone: it is a gap cue (collected for future_work), not a studied focus.",
        "LSTM ('long short-term memory') networks; 'long-term memory' as a memory construct (use knowledge_retention).",
        "Dependency parsing, dependent variables and follow-up interviews within a single study session."],
    seed_terms=[S("over-reliance"), S("overreliance"), S("excessive reliance"), S("dependence on ai"), S("dependency on ai"),
                S("ai dependence"), S("ai dependency"), S("cognitive offloading"), S("deskilling"), S("de-skilling"),
                S("skill atrophy"), S("cognitive debt"), S("metacognitive laziness"), S("long-term effect"),
                S("long-term impact"), S("long-term consequence"), S("unintended consequence"), S("longitudinal study"),
                W("long-term"), W("longitudinal"), W("dependence"), W("dependency"), W("reliance"), W("over time"),
                W("sustained", "surface"), W("follow-up"), W("automation bias"), W("complacency"), W("future skills"),
                W("skill development"), W("learned helplessness"), W("laziness"), W("erosion"), W("atrophy"),
                W("multi-year")],
    negative_terms=["long short-term memory", "long-term memory", "long-term care", "dependency parsing", "dependency parse",
                    "dependency relation", "dependency tree", "dependent variable", "follow-up interviews",
                    "follow-up questions"],
    ambiguous_cases=[
        amb("'Future longitudinal studies are needed'.", "Future-work sentence: contributes 0 to the score and is stored as a gap cue."),
        amb("A two-semester study of ChatGPT use and grades.", "Assign learning_achievement; assign long_term_consequences only if the duration is named with a seed ('longitudinal', 'over time', 'long-term'). Annotators assign it when change over time is a studied question."),
        amb("'Students may become dependent on AI' in a list of risks.", "Enumeration cap and single weak term: not assigned unless dependency is discussed elsewhere.")],
    examples=[
        ex("Over-reliance on the chatbot was linked to cognitive offloading in later assignments.", ["long_term_consequences"], "two strong terms; 'linked to' is associational wording, decided by the claim layer"),
        ex("An LSTM (long short-term memory) model predicted dropout.", [], "negative term; 'dropout' is one weak engagement term only"),
        ex("A longitudinal study followed writing skill development over time across three years.", ["long_term_consequences"], "strong 'longitudinal study' plus weak terms")],
    related_categories=["critical_thinking", "knowledge_retention", "creativity", "learning_achievement"]))

assert len(C) == 18, len(C)
ids = [c["id"] for c in C]
assert len(set(ids)) == 18
for c in C:
    for r in c["related_categories"]:
        assert r in ids, (c["id"], r)
    for e in c["examples"]:
        for x in e["expected"]:
            assert x in ids, (c["id"], x)
    n = len(c["seed_terms"])
    assert 10 <= n <= 40, (c["id"], n)
    assert any(t["strength"] == "strong" for t in c["seed_terms"])
    assert any(t["strength"] == "weak" for t in c["seed_terms"])
    for t in c["seed_terms"]:
        if t["match"] != "case_sensitive":
            assert t["term"] == t["term"].lower(), t

TEACHER = ["teacher", "instructor", "educator", "faculty", "lecturer", "professor", "teaching staff", "academic staff"]
LEARNER = ["student", "learner", "pupil", "undergraduate", "child", "children", "class", "classroom", "course"]

decision_rules = {
    "summary": "Rule-based, multi-label, abstaining matcher. Each category is scored independently from distinct seed-term hits in the title and abstract after removing hits that overlap a negative term, fall in a future-work or scope-negation sentence, or fail a context gate. Assign a category with at least 1 strong or at least 2 distinct weak terms; confidence comes from the score, zone and sentence spread. A record with no category is 'unclassified' and is counted and shown.",
    "multi_label": True,
    "max_categories_per_record": None,
    "abstain_label": "unclassified",
    "text_zones": {
        "counted": ["title", "abstract"],
        "not_counted": ["author keywords", "OpenAlex topics/concepts/keywords", "ERIC subject descriptors", "references", "venue name"],
        "note": "Metadata fields are not used to assign categories so that the classifier can be evaluated on text alone; they may be compared with it in error analysis."
    },
    "matching": {
        "case": "Lower-case everything except seed terms with match = 'case_sensitive', which match the exact surface token (e.g. 'ITS', 'AES', 'AWE', 'XAI').",
        "tokenisation": "Use the spaCy tokens of the record (spaCy owns sentence boundaries, ADR-0002). For matching, drop tokens that consist only of hyphens, en/em dashes or slashes, and drop possessive tokens (\"'s\", \"'\", \"’s\", \"’\"). Seed and negative terms are normalised the same way, so 'post-test' matches 'post test' and 'post-test', and \"teachers' workload\" matches 'teacher workload' via lemmas.",
        "match_modes": {
            "either": "Default. A term matches a contiguous token span if its lower-cased surface token sequence OR its lemma sequence equals the span's surface or lemma sequence. Term lemmas are computed once with the same spaCy pipeline (e.g. PhraseMatcher with attr LOWER and attr LEMMA). Lemma matching is expected: plural and inflected forms ('learning gains', 'plagiarized', 'tutors') are therefore not listed separately.",
            "surface": "Lower-cased surface sequence only (used where the lemma would over-match, e.g. 'engaged' vs the verb 'engage', 'final grade').",
            "case_sensitive": "Exact surface token sequence including case."
        },
        "spelling_variants": "British and American spellings and closed compounds ('posttest', 'overreliance') are listed as separate terms because lemmatisers do not merge them.",
        "overlap": "Within a category, hits whose token spans overlap are merged into one hit that keeps the strongest strength, then the longest term (e.g. 'personalised learning paths' yields one hit, not 'personalised learning' plus 'learning path'). The same text span may count for several different categories.",
        "lemma_overmatch": "Terms whose lemma collides with a common unrelated word are marked match = 'surface' (e.g. 'grading' vs 'grade 7', 'scoring' vs 'scores', 'tutoring' vs 'tutor', 'reasoning' vs 'the reason', 'marking' vs 'marked', 'tracking' vs 'on track'). Pipeline should flag any further collisions found on the dev split to Scholar rather than editing terms silently.",
        "distinctness": "Scores count distinct terms, not repeated mentions. After the overlap merge, two hits are distinct terms if their matched seed terms differ AND they cover different text spans; several seed terms matching the same span count once."
    },
    "suppression": {
        "negative_terms": "Match negative terms with the same rules. Discard any seed hit of category C whose span overlaps a negative-term span of C.",
        "future_work_sentences": {
            "rule": "Discard hits in an abstract sentence that contains a future-work cue; store them as gap cues (input to future_work.json, owned by Evidence/Pipeline).",
            "cues": ["future research", "future studies", "future study", "future work", "further research", "further studies", "further investigation", "should be explored", "should be investigated", "needs to be investigated", "need to be investigated", "warrant further", "remains to be"]
        },
        "scope_negation": {
            "rule": "Discard hits in a sentence that says the topic was not studied. Outcome negation ('did not improve achievement', 'no difference in motivation') does NOT remove a hit: a null finding is still about the category.",
            "cues": ["not the focus", "beyond the scope", "outside the scope", "was not measured", "were not measured", "did not examine", "did not address", "was not addressed", "were not addressed", "not investigated", "not considered"]
        },
        "enumeration_cap": "If one abstract sentence produces valid hits for 4 or more distinct categories AND contains at least 2 list separators (commas or semicolons), every hit from that sentence is treated as weak (strong hits are demoted). This stops a list of risks or benefits ('privacy, bias, plagiarism and equity') from assigning each category on its own, while a single claim that happens to touch several categories keeps its strengths. Title hits are never demoted. The thresholds (4 categories, 2 separators) are starting values to be checked on the dev split."
    },
    "context_lists": {"teacher": TEACHER, "learner": LEARNER,
                      "memory": ["knowledge", "memory", "vocabulary", "concept", "delayed", "test", "post-test", "posttest", "learning", "learned", "remember", "week", "month"]},
    "context_gates": {
        "rule": "A gated weak term counts only if a term from the named context list appears in the same abstract sentence or in the title. Strong terms are never gated.",
        "gates": {
            "learning_achievement": {"terms": ["performance", "score", "proficiency"], "context": "learner"},
            "knowledge_retention": {"terms": ["retention", "retained", "recall", "consolidation"], "context": "memory"},
            "student_engagement": {"terms": ["participation", "attention", "attendance", "involvement"], "context": "learner"},
            "teacher_productivity": {"terms": ["productivity", "efficiency", "time saving", "time savings", "save time", "saving time", "content creation", "professional development", "teaching practice", "course design", "instructional design"], "context": "teacher"},
            "teacher_workload": {"terms": ["workload", "burnout", "stress", "well-being", "wellbeing", "burden", "administrative task", "time-consuming", "time pressure", "overtime", "working hours", "exhaustion", "job satisfaction", "work-life balance"], "context": "teacher"}
        }
    },
    "scoring": {
        "weights": {"strong_in_title": 4, "strong_in_abstract": 2, "weak_in_title": 2, "weak_in_abstract": 1},
        "term_weight": "Each distinct valid term contributes the highest weight among its valid occurrences (title beats abstract). Repeats add nothing.",
        "score": "score(C) = sum of term weights for category C.",
        "n_sentences": "Number of distinct abstract sentences with at least one valid hit for C (the title counts as one extra unit)."
    },
    "assignment_threshold": "Assign C if n_strong(C) >= 1 OR n_weak_distinct(C) >= 2. Otherwise abstain on C (optionally store the sub-threshold cues as 'near_miss' for dev-set error analysis only; never shown as a label).",
    "confidence": {
        "high": "At least one strong term in the title, OR (score >= 4 AND n_strong >= 1 AND n_sentences >= 2).",
        "medium": "Assigned, not high, and score >= 3 (e.g. strong + weak in the abstract; 3 distinct weak terms; two strong terms in one sentence).",
        "low": "Assigned with score 2 (a single strong term in one abstract sentence, or exactly two distinct weak terms in the abstract).",
        "order": "Evaluate high, then medium, then low; the first rule that holds wins.",
        "meaning": "Confidence describes how much textual evidence the matcher found that the record is ABOUT the category. It says nothing about the strength of the record's evidence or findings."
    },
    "record_status": {
        "classified": "At least one category assigned.",
        "unclassified": "No category assigned. Counted, visible in every view and filterable; never hidden or forced into a catch-all."
    },
    "cue_output": {
        "per_cue_fields": ["text", "zone (title|abstract)", "sent (abstract sentence index; null for title)", "start", "end", "term", "strength", "rule"],
        "rule_id_format": "TAX_<CATEGORY_ID_UPPER>_<STRONG|WEAK> (e.g. TAX_ACADEMIC_INTEGRITY_STRONG)",
        "per_category_fields": ["id", "confidence", "score", "cues"],
        "record_fields": ["categories", "categories_status (classified|unclassified)", "taxonomy_version"],
        "note": "Field names are a recommendation; the binding shape is the Architect's schema in schemas/ (ADR-0001). The skill example uses 'dimensions'/'dimensions_status'; Architect decides the final key."
    },
    "versioning": "Stamp 'taxonomy v1.0' in outputs and build_info.json. Any change to terms or rules after benchmark labels exist bumps the version and requires re-scoring; changes are logged in docs/research-taxonomy.md (changelog).",
    "wording_rules": "Category counts are reported as 'N records in this corpus are tagged X (rule-based classifier)', never as evidence that X matters, works or is harmful."
}

ALL = ids
sections = [
    (1, "executive_research_dashboard", "Executive Research Dashboard", ALL, [], "Headline counts per category with confidence mix and the unclassified count; no effectiveness verdicts."),
    (2, "research_explorer", "Research Explorer", ALL, [], "Category filter facet (multi-select, with a confidence filter) and per-record category badges with cue spans."),
    (3, "evidence_landscape", "Evidence Landscape", ALL, [], "Category x study design x population counts and per-category evidence profiles (descriptive, not quality ratings)."),
    (4, "learning_outcomes_observatory", "Learning Outcomes Observatory",
     ["learning_achievement", "knowledge_retention", "student_engagement", "motivation", "creativity"], ["critical_thinking"],
     "Learner outcome categories: what is studied, how, and which directions authors report (finding sentences only)."),
    (5, "ai_tutoring_personalized_learning", "AI Tutoring & Personalized Learning",
     ["ai_tutoring", "personalized_learning"], ["learning_achievement", "automated_assessment", "student_engagement"],
     "Tutoring and adaptation records, with comparison condition where stated."),
    (6, "critical_thinking_cognitive_outcomes", "Critical Thinking & Cognitive Outcomes",
     ["critical_thinking", "creativity", "long_term_consequences"], ["knowledge_retention"],
     "Higher-order thinking, creativity and over-reliance or offloading concerns."),
    (7, "teachers_institutional_impact", "Teachers & Institutional Impact",
     ["teacher_productivity", "teacher_workload", "institutional_governance"], ["automated_assessment"],
     "Teachers' work and institutional decisions about AI."),
    (8, "educational_equity_accessibility", "Educational Equity & Accessibility",
     ["educational_equity", "accessibility"], ["algorithmic_bias", "personalized_learning"],
     "Access and disparities across groups, and disability access."),
    (9, "ethics_privacy_algorithmic_bias", "Ethics, Privacy & Algorithmic Bias",
     ["privacy", "algorithmic_bias"], ["institutional_governance", "educational_equity", "academic_integrity"],
     "Data protection, surveillance, bias and transparency of educational AI."),
    (10, "academic_integrity", "Academic Integrity",
     ["academic_integrity"], ["automated_assessment", "privacy", "institutional_governance"],
     "Plagiarism, AI detection, assessment security and integrity policies."),
    (11, "research_methodology_explorer", "Research Methodology Explorer", ALL, [],
     "Study-design and population facets (Method's classifier) cross-tabulated with categories."),
    (12, "temporal_research_trends", "Temporal Research Trends", ALL, [],
     "Counts and shares of each category by year (2026 partial; vocabulary drift caveat)."),
    (13, "researcher_institution_explorer", "Researcher & Institution Explorer", ALL, [],
     "Category filter on institution/country aggregates only (ADR-0005); no per-person counts."),
    (14, "entity_relationship_knowledge_graph", "Entity & Relationship Knowledge Graph", ALL, [],
     "Category as a node attribute or filter for co-occurrence tables; co-occurrence is not causation."),
    (15, "research_gap_observatory", "Research Gap Observatory", ALL, [],
     "Category x population x design cube; potential gaps requiring human verification; future-work cues."),
    (16, "analyze_your_own_research", "Analyze Your Own Research", ALL, [],
     "Optional: surface-form seed-term matching in the browser, labelled 'computed in your browser'; no spaCy lemmas there, so results differ from the corpus classifier (decision for Pyodide/Architect)."),
    (17, "nlp_methodology_validation", "NLP Methodology & Validation", ALL, [],
     "Category definitions and rules, per-category P/R/F1 from evaluation.json, unclassified rate."),
    (18, "research_sources_resources", "Research Sources & Resources", ALL, [],
     "Anchor syntheses mapped to the categories they relate to (docs/research-methodology.md §2.12)."),
]
app_sections = {}
for num, sid, title, prim, sec, use in sections:
    app_sections[sid] = {
        "order": num, "title": title,
        "primary_categories": prim, "secondary_categories": sec,
        "role": "facet_all" if prim is ALL else "topic_section",
        "use": use}
    for x in prim + sec:
        assert x in ids, (sid, x)

doc = {
    "version": "taxonomy v1.0",
    "date": "2026-12-04",
    "owner": "academic-research (Scholar); implemented by pipeline-engineer in nlp/classification/taxonomy.py (ADR-0004)",
    "status": "Specification. Not yet piloted or evaluated; per-category accuracy is 'not yet evaluated' until Validation scores it on the held-out benchmark.",
    "human_readable_doc": "docs/research-taxonomy.md",
    "categories": C,
    "decision_rules": decision_rules,
    "app_sections": app_sections,
}
out = sys.argv[1]
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("categories", len(C), "seed terms", sum(len(c["seed_terms"]) for c in C))
for c in C:
    s = sum(t["strength"] == "strong" for t in c["seed_terms"])
    print(f'{c["id"]:28s} strong={s:2d} weak={len(c["seed_terms"])-s:2d} neg={len(c["negative_terms"])}')
