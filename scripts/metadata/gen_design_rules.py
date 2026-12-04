"""Generate data/metadata/design_rules.json (Method's spec). Run: python3 gen_design_rules.py OUT_PATH."""
from __future__ import annotations

import json
import sys

NUM = r"(\d{1,3}(?:,\d{3})+|\d+)"


def P(pid: str, regex: str, group: str | None = None, flags: str = "i", note: str | None = None, **extra) -> dict:
    d = {"id": pid, "regex": regex, "flags": flags}
    if group:
        d["group"] = group
    if note:
        d["note"] = note
    d.update(extra)
    return d


def C(pid: str, regex: str, effect: str = "overlap", flags: str = "i", note: str | None = None) -> dict:
    d = {"id": pid, "regex": regex, "flags": flags, "effect": effect}
    if note:
        d["note"] = note
    return d


labels: dict[str, dict] = {}

labels["randomized_controlled_trial"] = {
    "display": "Randomised controlled trial (RCT)",
    "definition": "A primary study in which the researchers assign participants or clusters (classes, schools) to intervention and comparison conditions by a random process before the intervention begins (WWC Handbook v5.0 definition of an RCT). Includes cluster-randomised, randomised crossover and randomised lab experiments with two or more conditions.",
    "experimental": True, "design_group": "experimental", "paradigm": "quantitative",
    "legacy_ids": ["rct"],
    "explicit": [
        P("RCT_TRIAL", r"\brandomi[sz]ed\s+(?:controlled|control|clinical|field|pragmatic|cluster)?\s*(?:trial|experiment)\b"),
        P("RCT_CLUSTER", r"\bcluster[- ]?randomi[sz]ed\b"),
        P("RCT_ASSIGNED", r"\brandomly\s+(?:assigned|allocated|divided|distributed)\b"),
        P("RCT_ASSIGNMENT", r"\brandom\s+(?:assignment|allocation)\b"),
        P("RCT_RANDOMISED_TO", r"\b(?:were|was)\s+randomi[sz]ed\s+(?:to|into|between|across)\b"),
        P("RCT_ABBREV", r"\bRCT\b", flags="", note="case-sensitive; singular only, so 'RCTs' (other studies) never matches"),
        P("RCT_DESIGN", r"\brandomi[sz]ed\s+(?:pre-?test[- ]post-?test\s+|between-subjects?\s+|crossover\s+|factorial\s+)?(?:design|study)\b"),
    ],
    "indirect": [
        P("RCT_RANDOMISATION", r"\b(?:block|stratified|simple)?\s*randomi[sz]ation\b", group="randomisation_procedure"),
        P("RCT_ITT", r"\bintention[- ]to[- ]treat\b", group="trial_reporting"),
        P("RCT_CONSORT", r"\bCONSORT\b", group="trial_reporting", flags=""),
        P("RCT_PREREG", r"\bpre-?registered\s+(?:trial|experiment|study)\b", group="trial_reporting"),
        P("RCT_CONCEAL", r"\ballocation\s+concealment\b", group="randomisation_procedure"),
    ],
    "counter_cues": [
        C("RCT_X_RANDOM_SAMPLE", r"\brandom(?:ly)?\s+(?:sample[ds]?|sampling|selected|chosen|drawn)\b", "sentence",
          note="sampling cue, not assignment; cancels RCT cues in the same sentence unless an RCT_ASSIGNED/RCT_ASSIGNMENT cue is also present"),
        C("RCT_X_NONRANDOM", r"\bnon-?randomi[sz]ed\b|\bnot\s+randomi[sz]ed\b|\bwithout\s+random(?:isation|ization|\s+assignment)\b", "sentence"),
        C("RCT_X_ITEM_ORDER", r"\brandomi[sz]ed\s+(?:order|item|items|questions|presentation|sequence)\b|\b(?:order|items|questions)\s+(?:was|were)\s+randomi[sz]ed\b", "overlap"),
        C("RCT_X_RCT_PROTOCOL", r"\b(?:study\s+)?protocol\s+(?:for|of)\s+(?:a|an)\s+(?:cluster[- ])?randomi[sz]ed\b", "overlap",
          note="a trial protocol reports no results; labelled RCT only if results are reported elsewhere in the abstract"),
    ],
    "confusions": "'random sample', 'randomly selected schools' (sampling, not assignment); 'randomised order of items'; plural 'RCTs' or 'randomized controlled trials' refer to other work and never match.",
    "ambiguous_example": {
        "text": "Two schools were randomly selected and their intact classes formed the experimental and control groups.",
        "constructed": True,
        "expected_labels": ["quasi_experimental"],
        "why": "'randomly selected' is random sampling of schools; assignment of intact classes is not random, so RCT cues are cancelled by RCT_X_RANDOM_SAMPLE and the comparison cues point to quasi-experimental.",
    },
}

labels["quasi_experimental"] = {
    "display": "Quasi-experimental / non-randomised comparison",
    "definition": "A primary study that compares an intervention condition with a comparison condition (or with a pre-test baseline) where assignment is not random: intact classes, self-selection, matching, regression discontinuity, difference-in-differences, propensity scores, interrupted time series. A one-group pre-test/post-test design is included but capped at low confidence because it has no comparison group.",
    "experimental": True, "design_group": "experimental", "paradigm": "quantitative",
    "legacy_ids": ["quasi_experimental"],
    "explicit": [
        P("QE_QUASI", r"\bquasi[- ]?experiment(?:al|s)?\b"),
        P("QE_NONEQUIV", r"\bnon-?equivalent\s+(?:control|comparison)?\s*groups?\b"),
        P("QE_NONRANDOM_TRIAL", r"\bnon-?randomi[sz]ed\s+(?:controlled\s+)?(?:trial|experiment|study|design|comparison|control)\b"),
        P("QE_DID", r"\bdifference[- ]in[- ]differences?\b"),
        P("QE_RDD", r"\bregression[- ]discontinuity\b"),
        P("QE_PSM", r"\bpropensity[- ]score\b"),
        P("QE_ITS", r"\binterrupted\s+time[- ]series\b"),
        P("QE_NATURAL", r"\bnatural\s+experiment\b"),
        P("QE_ONE_GROUP", r"\b(?:one|single)[- ]group\s+pre-?test[- /]*(?:and\s+)?post-?test\b", caps_label_at="low",
          note="one-group pre/post: explicit about the design, but the design has no comparison group, so the label confidence is capped at low"),
    ],
    "indirect": [
        P("QE_GROUPS", r"\b(?:experimental|treatment|intervention|control|comparison)\s+(?:and\s+(?:a\s+)?(?:experimental|treatment|intervention|control|comparison)\s+)?(?:groups?|conditions?|class(?:es)?|arms?)\b", group="comparison_group"),
        P("QE_PREPOST", r"\bpre-?tests?\b[\s\S]{0,40}?\bpost-?tests?\b|\bpre-?test[- /]post-?test\b|\bpre-?\s*(?:and|/)\s*post-?(?:intervention|tests?|surveys?)\b|\bpre[- ]post\b", group="pre_post"),
        P("QE_INTACT", r"\bintact\s+(?:classes|classrooms|groups|sections|cohorts)\b", group="assignment_not_random"),
        P("QE_MATCHED", r"\bmatched\s+(?:groups?|comparison|samples?|pairs?)\b", group="assignment_not_random"),
        P("QE_EXPERIMENT", r"\b(?:an?|the|this|our)\s+(?:\w+\s+){0,2}?experiment(?:al)?\b(?!\s+(?:groups?|conditions?|class(?:es)?|arms?|results|and\s+control))(?:\s+(?:study|design|research))?", group="generic_experiment",
          note="the word 'experiment' alone: education authors often use it for non-randomised comparisons; counts as one indirect cue only"),
        P("QE_TAUGHT", r"\b(?:was|were)\s+taught\s+(?:with|using|through|via|by)\b", group="intervention_delivery"),
    ],
    "counter_cues": [
        C("QE_X_EXPERIMENTAL_RESULTS", r"\bexperiment(?:al)?\s+results\b|\bexperiments?\s+(?:on|with|using)\s+(?:\w+\s+){0,2}(?:datasets?|benchmarks?|corpora|corpus)\b", "sentence",
          note="machine-learning 'experiments' on datasets are technical evaluations"),
        C("QE_X_PRETESTED_INSTRUMENT", r"\bpre-?tested\s+(?:the\s+)?(?:questionnaire|instrument|survey|items|scale)\b|\bpilot[- ]tested\b", "overlap"),
        C("QE_X_LOCUS", r"\blocus\s+of\s+control\b|\bcontrol\s+(?:variables?|for)\b|\bquality\s+control\b|\bself[- ]control\b", "overlap"),
        C("QE_X_EXPERIMENTAL_FEATURE", r"\bexperimental\s+(?:features?|version|feature|mode|tools?)\b", "overlap"),
    ],
    "confusions": "Authors call a non-randomised comparison an 'experiment'; 'experimental results' in ML papers; one-group pre/post designs; 'pre-tested the questionnaire' is instrument piloting.",
    "ambiguous_example": {
        "text": "An experiment was conducted with 64 undergraduates who completed a pre-test and a post-test.",
        "constructed": True,
        "expected_labels": ["quasi_experimental"],
        "expected_confidence": "medium",
        "why": "Two distinct indirect groups (generic_experiment, pre_post) give medium; no comparison group or randomisation is stated, so the label is not RCT and not high.",
    },
}

labels["observational"] = {
    "display": "Observational / correlational (incl. cohort)",
    "definition": "A primary quantitative study that analyses naturally occurring variation without the researchers assigning an intervention: correlational and predictive analyses, cohort and longitudinal panels, secondary analyses of log, learning-analytics or administrative data.",
    "experimental": False, "design_group": "non_experimental", "paradigm": "quantitative",
    "legacy_ids": ["observational_correlational"],
    "explicit": [
        P("OBS_CORRELATIONAL", r"\bcorrelational\s+(?:study|design|research|analysis|approach)\b"),
        P("OBS_COHORT", r"\b(?:prospective|retrospective)?\s*cohort\s+(?:study|design)\b"),
        P("OBS_OBSERVATIONAL", r"\bobservational\s+(?:study|design|data|research|cohort)\b"),
        P("OBS_CROSS_SECTIONAL_STUDY", r"\bcross[- ]sectional\s+(?:study|design|analysis|data)\b"),
        P("OBS_LONGITUDINAL_STUDY", r"\blongitudinal\s+(?:panel|cohort|observational)\s+(?:study|design|data)?\b"),
        P("OBS_SECONDARY", r"\bsecondary\s+(?:data\s+)?analysis\b"),
    ],
    "indirect": [
        P("OBS_CORRELATED", r"\bcorrelat(?:ed|ion|ions|es)\s+(?:with|between|among)\b|\bcorrelation\s+analysis\b", group="association"),
        P("OBS_ASSOCIATED", r"\bassociat(?:ed|ion|ions)\s+(?:with|between)\b", group="association"),
        P("OBS_PREDICTED", r"\b(?:significantly\s+)?predict(?:ed|s|ors?)\b", group="prediction"),
        P("OBS_REGRESSION", r"\b(?:multiple|linear|logistic|hierarchical|multilevel)?\s*regression\s+(?:analysis|analyses|models?)\b", group="regression_model"),
        P("OBS_SEM", r"\bstructural\s+equation\s+model(?:l?ing|s)?\b|\bPLS-SEM\b|\bpath\s+analysis\b", group="structural_model"),
        P("OBS_LOGS", r"\b(?:log|clickstream|trace|interaction|learning[- ]analytics|administrative|institutional)\s+data\b", group="existing_data"),
        P("OBS_LONGITUDINAL", r"\blongitudinal(?:ly)?\b|\bover\s+(?:two|three|four|five|several|\d+)\s+(?:semesters|years|terms)\b", group="time"),
    ],
    "counter_cues": [
        C("OBS_X_PREDICTION_MODEL", r"\b(?:accuracy|F1|AUC|precision|recall|RMSE)\b", "sentence",
          note="'predict' in a sentence reporting model performance belongs to system_evaluation; cancels OBS cues in that sentence"),
    ],
    "confusions": "SEM/PLS-SEM papers use causal verbs ('influences', 'affects') on cross-sectional survey data: keep the design label and let the claims layer raise the causal-wording flag. 'Predict' in machine-learning papers is a system evaluation.",
    "ambiguous_example": {
        "text": "Using log data from 1,200 learners, we found that time on task was associated with final grades.",
        "constructed": True,
        "expected_labels": ["observational"],
        "expected_confidence": "medium",
        "why": "Two indirect groups (existing_data, association) and no explicit design term; it is not a survey because no questionnaire was used.",
    },
}

labels["survey"] = {
    "display": "Survey (questionnaire)",
    "definition": "A primary study that collects self-reported data by questionnaire from a sample of respondents (cross-sectional or repeated) and analyses them quantitatively, descriptively or inferentially (including TAM/UTAUT acceptance models).",
    "experimental": False, "design_group": "non_experimental", "paradigm": "quantitative",
    "legacy_ids": ["survey"],
    "explicit": [
        P("SUR_DESIGN", r"\bsurvey\s+(?:study|research|design|method(?:ology)?|approach)\b"),
        P("SUR_TYPED", r"\b(?:online|web-based|cross-sectional|national|nationwide|large-scale|questionnaire[- ]based|descriptive)\s+survey\b"),
        P("SUR_QUESTIONNAIRE_SURVEY", r"\bquestionnaire\s+survey\b"),
        P("SUR_TYPED_QUESTIONNAIRE", r"\b(?:online|web-based|paper-based|self-administered|structured|electronic)\s+questionnaires?\b"),
        P("SUR_SURVEYED", r"\b(?:we\s+surveyed|were\s+surveyed|was\s+surveyed)\b"),
        P("SUR_ADMINISTERED", r"\b(?:survey|questionnaire)\s+(?:was|were)\s+(?:administered|distributed|conducted|completed|sent)\b"),
    ],
    "indirect": [
        P("SUR_QUESTIONNAIRE", r"\bquestionnaires?\b", group="instrument"),
        P("SUR_LIKERT", r"\bLikert\b", group="instrument"),
        P("SUR_SELF_REPORT", r"\bself-?report(?:ed|s)?\b", group="self_report"),
        P("SUR_RESPONDENTS", r"\brespondents?\b", group="respondents"),
        P("SUR_ACCEPTANCE_MODEL", r"\b(?:technology\s+acceptance\s+model|unified\s+theory\s+of\s+acceptance\s+and\s+use\s+of\s+technology)\b", group="acceptance_model"),
        P("SUR_ACCEPTANCE_ABBREV", r"\bTAM\b|\bUTAUT2?\b", group="acceptance_model", flags="", note="case-sensitive abbreviations"),
        P("SUR_SURVEY", r"\bsurveys?\b", group="survey_word"),
    ],
    "counter_cues": [
        C("SUR_X_LITERATURE_SURVEY", r"\b(?:literature|systematic)\s+survey\b|\bsurvey\s+of\s+(?:the\s+)?(?:literature|research|studies|existing|recent|current|state)\b|\bsurvey\s+(?:paper|article)\b", "overlap",
          note="in computing venues 'a survey of X' is a literature review"),
        C("SUR_X_SURVEY_DATA_SOURCE", r"\b(?:PISA|TIMSS|PIRLS|NAEP)\b", "sentence", flags="",
          note="large-scale assessment datasets: a secondary analysis, label observational via OBS_SECONDARY if stated"),
    ],
    "confusions": "Overlaps with observational (SEM on survey data: both labels are stored; survey ranks higher). 'A survey of the literature' is a review. Open-ended survey items do not make a study qualitative.",
    "ambiguous_example": {
        "text": "This survey of recent advances in AI for education covers adaptive learning and chatbots.",
        "constructed": True,
        "expected_labels": ["literature_review"],
        "why": "'survey of recent advances' is a review in computing usage; SUR_X_LITERATURE_SURVEY cancels the survey cue and LR_SURVEY_OF fires.",
    },
}

labels["qualitative"] = {
    "display": "Qualitative",
    "definition": "A primary study that collects non-numerical data (interviews, focus groups, observations, documents, open text) and analyses them interpretively (thematic, grounded theory, phenomenological, ethnographic, content or discourse analysis).",
    "experimental": False, "design_group": "qualitative", "paradigm": "qualitative",
    "legacy_ids": ["qualitative"],
    "explicit": [
        P("QUAL_STUDY", r"\bqualitative\s+(?:study|research|design|approach|inquiry|methodology|methods?|analysis|case\s+study|interview\s+study|descriptive)\b"),
        P("QUAL_THEMATIC", r"\b(?:reflexive\s+)?thematic(?:ally)?\s+(?:analysis|analy[sz]ed|coding)\b"),
        P("QUAL_GROUNDED", r"\bgrounded\s+theory\b"),
        P("QUAL_PHENOMENOLOGY", r"\bphenomenolog(?:y|ical)\b|\binterpretative\s+phenomenological\s+analysis\b"),
        P("QUAL_ETHNOGRAPHY", r"\bethnograph(?:y|ic|ically)\b"),
        P("QUAL_NARRATIVE_INQUIRY", r"\bnarrative\s+inquiry\b"),
    ],
    "indirect": [
        P("QUAL_INTERVIEWS", r"\b(?:semi-?structured|in-?depth|individual|follow-?up)?\s*interview(?:s|ed)\b", group="interviews"),
        P("QUAL_FOCUS_GROUPS", r"\bfocus\s+groups?\b", group="focus_groups"),
        P("QUAL_OBSERVATION", r"\b(?:classroom|participant|non-participant)\s+observations?\b", group="observation"),
        P("QUAL_CONTENT_ANALYSIS", r"\b(?:qualitative\s+)?(?:content|discourse|document)\s+analysis\b", group="text_analysis"),
        P("QUAL_THEMES", r"\bthemes?\s+(?:emerged|were\s+identified|were\s+generated)\b|\b(?:inductive|deductive)(?:ly)?\s+coded?\b", group="coding"),
        P("QUAL_LIVED", r"\blived\s+experiences?\b", group="experience"),
    ],
    "counter_cues": [
        C("QUAL_X_FEEDBACK", r"\bqualitative\s+(?:feedback|comments|evaluation\s+of\s+(?:the\s+)?(?:model|system|outputs?)|comparison|examples?|results\s+of\s+(?:the\s+)?(?:model|system))\b", "overlap"),
        C("QUAL_X_MIXED", r"\bqualitative\s+and\s+quantitative\b|\bquantitative\s+and\s+qualitative\b", "overlap",
          note="handled by mixed_methods MM_BOTH; not a qualitative design cue on its own"),
        C("QUAL_X_MOCK_INTERVIEW", r"\b(?:mock|job|simulated|virtual|chatbot|AI)\s+interviews?\b|\binterview\s+(?:simulation|practice|training)\b", "overlap"),
    ],
    "confusions": "'Qualitative feedback' or a 'qualitative evaluation of model outputs' inside a quantitative or technical paper; mock-interview chatbots; open-ended survey items.",
    "ambiguous_example": {
        "text": "Students' qualitative feedback on the chatbot was collected through the questionnaire.",
        "constructed": True,
        "expected_labels": ["survey"],
        "expected_confidence": "low",
        "why": "QUAL_X_FEEDBACK cancels the qualitative cue; only one survey indirect cue (questionnaire) remains, so survey is low confidence.",
    },
}

labels["mixed_methods"] = {
    "display": "Mixed methods",
    "definition": "A primary study that, by design, collects and integrates both quantitative and qualitative data (convergent, explanatory-sequential or exploratory-sequential designs). The label needs an explicit cue or two distinct indirect cues; a quantitative study quoting one interview is not mixed methods.",
    "experimental": False, "design_group": "qualitative", "paradigm": "mixed",
    "legacy_ids": ["mixed_methods"],
    "explicit": [
        P("MM_MIXED", r"\bmixed[- ]?methods?\b|\bmixed[- ]method(?:ological)?\s+(?:design|approach|study)\b|\bmulti-?method\s+(?:design|approach|study)\b"),
        P("MM_SEQUENTIAL", r"\b(?:explanatory|exploratory)\s+sequential\b"),
        P("MM_CONVERGENT", r"\bconvergent\s+(?:parallel\s+)?(?:mixed\s+)?design\b"),
    ],
    "indirect": [
        P("MM_BOTH", r"\b(?:both\s+)?(?:quantitative\s+and\s+qualitative|qualitative\s+and\s+quantitative)\s+(?:data|methods?|analys[ie]s|approaches|evidence|instruments)\b", group="both_data_types"),
        P("MM_SURVEY_AND_INTERVIEWS", r"\b(?:surveys?|questionnaires?)\s+and\s+(?:(?:semi-?structured|follow-?up|in-?depth)\s+)?(?:interviews|focus\s+groups)\b|\b(?:interviews|focus\s+groups)\s+and\s+(?:surveys?|questionnaires?)\b", group="combined_instruments"),
        P("MM_TRIANGULATION", r"\btriangulat(?:ed|ion|ing)\b", group="integration"),
    ],
    "counter_cues": [
        C("MM_X_TECHNICAL", r"\b(?:qualitative\s+and\s+quantitative|quantitative\s+and\s+qualitative)\s+(?:evaluation|metrics|results|experiments|analysis)\s+(?:of|on)\s+(?:the\s+)?(?:model|system|algorithm|outputs?)\b", "overlap"),
    ],
    "confusions": "Technical papers with 'quantitative and qualitative evaluation of the model'; a survey with one open item. Do not infer the label from survey + interview labels being present separately (the paradigm facet records 'mixed' instead).",
    "ambiguous_example": {
        "text": "Data were collected through a questionnaire and semi-structured interviews with 18 teachers.",
        "constructed": True,
        "expected_labels": ["mixed_methods"],
        "expected_confidence": "low",
        "why": "MM_SURVEY_AND_INTERVIEWS is one indirect group, so mixed_methods is only low; the questionnaire and interview matches lie inside the mixed-methods span and are absorbed (overlap_between_labels). An explicit 'mixed-methods design' would be needed for high.",
    },
}

labels["case_study"] = {
    "display": "Case study",
    "definition": "An in-depth study of one or a few bounded cases (a course, programme, institution or implementation) in their real-world context, usually drawing on several data sources. 'Case study' used for a technical demonstration of a system is not a case-study design.",
    "experimental": False, "design_group": "non_experimental", "paradigm": "varies",
    "legacy_ids": ["case_study"],
    "explicit": [
        P("CASE_STUDY", r"\b(?:an?|this|our|the\s+present|single|exploratory|descriptive|explanatory|instrumental|intrinsic|qualitative|comparative|longitudinal|embedded|holistic|in-?depth|ethnographic)\s+(?:\w+\s+)?case[- ]study\b"),
        P("CASE_STUDIES_MULTI", r"\b(?:multiple|two|three|four|five|several|comparative|collective)\s+(?:\w+\s+)?case[- ]studies\b"),
        P("CASE_APPROACH", r"\bcase[- ]study\s+(?:approach|design|method(?:ology)?|research|strategy)\b"),
    ],
    "indirect": [
        P("CASE_SINGLE_SITE", r"\b(?:a\s+single|one)\s+(?:\w+\s+)?(?:institution|university|school|college|course|classroom|programme|program|district)\b", group="single_site"),
        P("CASE_IMPLEMENTATION", r"\b(?:we|this\s+(?:paper|article|study))\s+(?:describes?|reports?\s+on|documents?)\s+(?:the|our|an?)\s+(?:\w+\s+){0,2}(?:implementation|experience|adoption|integration|rollout)\b", group="implementation_account"),
        P("CASE_LESSONS", r"\blessons\s+learn(?:ed|t)\b", group="lessons_learned"),
        P("CASE_WORD", r"\bcase\b", group="case_word", note="the bare word 'case' is the weakest cue and alone never exceeds low"),
    ],
    "counter_cues": [
        C("CASE_X_LOOSE", r"\buse[- ]cases?\b|\bin\s+(?:the|this|that|each|either|any|some|most|many)\s+case\b|\bcase[- ]based\b|\bcases?\s+of\s+(?:plagiarism|misconduct|cheating|academic\s+dishonesty)\b|\bworst[- ]case\b|\bbest[- ]case\b|\blower[- ]?case\b|\bupper[- ]?case\b|\bcase\s+law\b|\bedge\s+cases?\b|\bjust\s+in\s+case\b", "overlap"),
        C("CASE_X_SYSTEM_DEMO", r"\b(?:as\s+a\s+)?case\s+study\s+(?:to\s+)?(?:demonstrat|illustrat|show)", "overlap",
          note="'a case study to demonstrate the system' is a technical demonstration"),
    ],
    "confusions": "'Case' used loosely ('in this case', 'use case', 'case-based learning'); technical demonstrations called case studies; institutional reports.",
    "ambiguous_example": {
        "text": "We present a case study to demonstrate how the proposed tutoring system generates hints.",
        "constructed": True,
        "expected_labels": ["system_evaluation"],
        "why": "CASE_X_SYSTEM_DEMO cancels the case-study cue; 'we present ... the proposed tutoring system' is a system contribution.",
    },
}

labels["design_based_research"] = {
    "display": "Design-based / action research",
    "definition": "Research that iteratively designs, implements, analyses and redesigns an intervention in real educational settings, usually with practitioners, to refine both the intervention and design principles. Educational design research and (participatory) action research are grouped here because both are iterative, practice-embedded cycles; the subtype is stored from the matched cue.",
    "experimental": False, "design_group": "non_experimental", "paradigm": "varies",
    "legacy_ids": ["design_based_research"],
    "explicit": [
        P("DBR_DBR", r"\bdesign[- ]based\s+(?:implementation\s+)?research\b|\beducational\s+design\s+research\b|\bDBR\b", note="'DBR' is matched case-insensitively here; Pipeline should require upper-case in the original text"),
        P("DBR_ACTION_RESEARCH", r"\b(?:participatory\s+|collaborative\s+|classroom\s+)?action\s+research\b", subtype="action_research"),
    ],
    "indirect": [
        P("DBR_CYCLES", r"\b(?:iterative|successive|multiple|two|three|four)\s+(?:design\s+)?(?:cycles|iterations|rounds\s+of\s+(?:design|refinement))\b|\biterative(?:ly)?\s+(?:design|redesign|refine)(?:ed)?\b", group="iteration"),
        P("DBR_PRINCIPLES", r"\bdesign\s+(?:principles|conjectures)\b", group="design_principles"),
        P("DBR_CODESIGN", r"\bco-?design(?:ed)?\s+(?:with|by|together)\b|\bco-?design\s+(?:process|workshops?|sessions?)\b", group="co_design"),
        P("DBR_DESIGN_EXPERIMENT", r"\bdesign\s+experiments?\b", group="design_experiment"),
    ],
    "counter_cues": [
        C("DBR_X_ML_ITERATION", r"\biterative\s+(?:training|optimi[sz]ation|algorithm|prompting|refinement\s+of\s+(?:the\s+)?(?:model|prompts?))\b|\b(?:training|optimi[sz]ation)\s+iterations\b", "overlap"),
    ],
    "confusions": "System-building papers with a small usability test belong to system_evaluation; 'iterations' in model training.",
    "ambiguous_example": {
        "text": "The chatbot was co-designed with teachers and refined over three iterations in two schools.",
        "constructed": True,
        "expected_labels": ["design_based_research"],
        "expected_confidence": "medium",
        "why": "Two indirect groups (co_design, iteration) but no explicit DBR term, so medium, not high.",
    },
}

labels["system_evaluation"] = {
    "display": "System development / technical evaluation",
    "definition": "A paper whose main contribution is a system, model, algorithm or tool, evaluated on technical performance (accuracy, F1, agreement with human raters, error rates, usability scores). Technical performance is not a learning outcome and is never evidence that an educational intervention works.",
    "experimental": False, "design_group": "technical", "paradigm": "technical",
    "legacy_ids": ["system_development_evaluation"],
    "explicit": [
        P("SYS_PROPOSE", r"\b(?:we|this\s+(?:paper|study|article|work))\s+(?:propose|proposes|present|presents|develop|develops|introduce|introduces|design|designs|build|builds|implement|implements)\s+(?:a|an|the|our|novel|new)\s+(?:\w+[- ]?){0,4}?(?:model|system|algorithm|architecture|tool|platform|chatbot|prototype|pipeline|classifier|network|agent|application|app)\b"),
        P("SYS_OUTPERFORM", r"\boutperform(?:s|ed|ing)?\s+(?:the\s+)?(?:\w+\s+){0,3}?(?:baselines?|state[- ]of[- ]the[- ]art|existing\s+(?:models|methods|approaches)|benchmarks?)\b"),
        P("SYS_PROPOSED", r"\bthe\s+proposed\s+(?:\w+[- ]?){0,3}?(?:model|system|method|approach|algorithm|framework|architecture|tool)\b"),
    ],
    "indirect": [
        P("SYS_METRICS", r"\b(?:accuracy|F1(?:[- ]score)?|AUC|RMSE|MAE|BLEU|ROUGE|precision\s+and\s+recall|quadratic\s+weighted\s+kappa|QWK)\b", group="performance_metric"),
        P("SYS_BASELINE", r"\bbaselines?\b", group="baseline"),
        P("SYS_DATASET", r"\b(?:benchmark|public|training|test|annotated)\s+datasets?\b|\bdatasets?\b", group="dataset"),
        P("SYS_ML", r"\b(?:deep\s+learning|neural\s+networks?|transformer|BERT|fine-?tun(?:ed|ing)|machine\s+learning\s+(?:model|algorithm|classifier)s?|large\s+language\s+models?\s+(?:were|was)\s+(?:prompted|fine-?tuned))\b", group="ml_method"),
        P("SYS_USABILITY", r"\busability\s+(?:test(?:ing)?|evaluation|study)\b|\bSystem\s+Usability\s+Scale\b|\bprototype\b", group="usability"),
        P("SYS_HUMAN_AGREEMENT", r"\bagreement\s+with\s+(?:human|expert|teacher)\s+(?:raters|graders|scores|ratings)\b", group="rater_agreement"),
    ],
    "counter_cues": [
        C("SYS_X_STUDENT_ACCURACY", r"\b(?:students'?|learners'?|participants'?)\s+(?:\w+\s+)?accuracy\b|\baccuracy\s+of\s+(?:students|learners|participants)\b", "overlap",
          note="learners' answer accuracy is a learning measure, not system performance"),
        C("SYS_X_BASELINE_MEASURE", r"\bbaseline\s+(?:survey|assessment|measures?|scores?|test|data\s+collection)\b", "overlap"),
    ],
    "confusions": "Evaluates an algorithm, not a learning outcome. System papers with a classroom comparison also receive quasi_experimental or randomized_controlled_trial, which rank higher for display.",
    "ambiguous_example": {
        "text": "We develop a feedback chatbot and report its accuracy against teacher ratings and students' satisfaction.",
        "constructed": True,
        "expected_labels": ["system_evaluation"],
        "why": "A system contribution with technical evaluation; 'students' satisfaction' alone is not a design cue. It is not evidence of a learning effect.",
    },
}

labels["literature_review"] = {
    "display": "Literature review (narrative)",
    "definition": "A secondary paper that reviews existing literature without reporting a systematic search, selection and appraisal protocol (narrative, integrative, critical or state-of-the-art reviews, and computing-style 'surveys of the literature'). A literature review section inside an empirical paper is not this design.",
    "experimental": False, "design_group": "review", "paradigm": "secondary",
    "legacy_ids": [],
    "explicit": [
        P("LR_TYPED", r"\b(?:narrative|integrative|critical|state-of-the-art|selective|comprehensive)\s+(?:literature\s+)?review\b"),
        P("LR_THIS_REVIEW", r"\bthis\s+(?:literature\s+)?review\b|\b(?:this|the\s+present)\s+(?:paper|article|chapter)\s+(?:reviews|provides\s+an?\s+(?:\w+\s+)?(?:review|overview)|presents\s+an?\s+(?:\w+\s+)?(?:review|overview))\b"),
        P("LR_SURVEY_OF", r"\b(?:a|this)\s+(?:comprehensive\s+|brief\s+)?survey\s+of\s+(?:the\s+)?(?:literature|research|recent|existing|current|state)\b"),
        P("LR_REVIEW_OF_LITERATURE", r"\b(?:a|an|this)\s+(?:\w+\s+)?review\s+of\s+(?:the\s+)?(?:literature|research|recent\s+(?:studies|research|advances|developments)|existing\s+(?:studies|research|literature))\b"),
    ],
    "indirect": [
        P("LR_WE_REVIEW", r"\bwe\s+(?:review|summari[sz]e|synthesi[sz]e|overview)\s+(?:the\s+)?(?:literature|research|recent|existing|current|key)\b", group="we_review"),
        P("LR_OVERVIEW", r"\b(?:an|this)\s+overview\s+of\b", group="overview"),
        P("LR_LITERATURE_REVIEW", r"\bliterature\s+review\b", group="literature_review_word"),
    ],
    "counter_cues": [
        C("LR_X_GROUNDING", r"\b(?:based\s+on|drawing\s+on|informed\s+by|after|following|through|from)\s+(?:a|an|the)?\s*(?:\w+\s+)?(?:review\s+of\s+(?:the\s+)?literature|literature\s+review)\b|\bliterature\s+review\s+(?:and|was\s+used|informed|to\s+(?:develop|identify|design|inform))\b", "sentence",
          note="a literature review used to build an instrument or framework inside an empirical paper"),
        C("LR_X_SYSTEMATIC", r"\bsystematic\s+literature\s+review\b|\bscoping\s+literature\s+review\b", "overlap",
          note="the longer span belongs to systematic_review / scoping_review"),
    ],
    "demotion_rule": "literature_review is not eligible as design_primary when any empirical label (design_group experimental, non_experimental, qualitative or technical) reaches medium or high, unless literature_review itself is high via LR_THIS_REVIEW. It stays in design_labels with 'demoted': true.",
    "confusions": "'We review the literature' inside an empirical paper; reviews that call themselves systematic (they get systematic_review if a systematic cue is present).",
    "ambiguous_example": {
        "text": "Based on a review of the literature, we developed a questionnaire that was completed by 312 students.",
        "constructed": True,
        "expected_labels": ["survey"],
        "why": "LR_X_GROUNDING cancels the review cue; the sentence describes an empirical survey (questionnaire + respondents count).",
    },
}

labels["systematic_review"] = {
    "display": "Systematic review",
    "definition": "A secondary study that reports a systematic search of named sources, explicit eligibility criteria and a selection process, and synthesises the included studies narratively or thematically (including umbrella reviews, rapid reviews and qualitative evidence syntheses). Whether the review was conducted well cannot be judged from the abstract.",
    "experimental": False, "design_group": "review", "paradigm": "secondary",
    "legacy_ids": ["systematic_review"],
    "explicit": [
        P("SR_SYSTEMATIC", r"\bsystematic\s+(?:literature\s+|mapping\s+and\s+)?review\b"),
        P("SR_UMBRELLA", r"\bumbrella\s+review\b|\breview\s+of\s+(?:systematic\s+)?reviews\b|\btertiary\s+(?:study|review)\b"),
        P("SR_RAPID", r"\brapid\s+(?:evidence\s+)?review\b"),
        P("SR_QES", r"\bmeta-?synthesis\b|\bqualitative\s+evidence\s+synthesis\b|\bbest[- ]evidence\s+synthesis\b"),
        P("SR_SYSTEMATICALLY", r"\b(?:we\s+)?systematically\s+(?:reviewed|searched|identified|analy[sz]ed\s+(?:\d+|the)\s+(?:studies|articles|papers))\b"),
    ],
    "indirect": [
        P("SR_PRISMA", r"\bPRISMA\b(?!-?\s?ScR)", group="reporting_guideline", flags="",
          note="PRISMA is a reporting guideline used by several review types; an indirect cue only"),
        P("SR_SEARCHED", r"\b(?:databases?|Scopus|Web\s+of\s+Science|ERIC|PubMed|IEEE\s+Xplore|ACM\s+Digital\s+Library|Google\s+Scholar|ScienceDirect|PsycINFO|EBSCO)\b[\s\S]{0,60}?\bsearched\b|\bsearched\s+(?:\w+\s+){0,3}?(?:databases?|Scopus|Web\s+of\s+Science|ERIC|PubMed)\b", group="search"),
        P("SR_CRITERIA", r"\b(?:inclusion|exclusion|eligibility)\s+criteria\b", group="eligibility"),
        P("SR_INCLUDED", NUM + r"\s+(?:\w+\s+){0,3}?(?:studies|articles|papers|publications|records)\s+(?:were|met|was)\s+(?:included|selected|identified|retained|reviewed|analy[sz]ed|the\s+inclusion)\b", group="included_count"),
        P("SR_APPRAISAL", r"\b(?:risk\s+of\s+bias|quality\s+appraisal|quality\s+assessment|CASP|MMAT)\b", group="appraisal"),
    ],
    "counter_cues": [
        C("SR_X_PARTICIPANT_CRITERIA", r"\b(?:participants|students|teachers|patients|respondents)\s+(?:who\s+)?(?:met|meeting|fulfilling|fulfilled)\s+(?:the\s+)?inclusion\s+criteria\b", "overlap"),
        C("SR_X_GROUNDING", r"\b(?:based\s+on|drawing\s+on|informed\s+by|following)\s+(?:a|an|the)?\s*(?:recent\s+)?systematic\s+review\b", "sentence"),
        C("SR_X_PRISMA_SCR", r"\bPRISMA[- ]?ScR\b|\bPRISMA\s+(?:extension\s+)?for\s+scoping\s+reviews\b", "overlap", flags="i"),
    ],
    "confusions": "Narrative reviews that call themselves systematic; scoping reviews that cite PRISMA; primary studies with participant inclusion criteria.",
    "ambiguous_example": {
        "text": "Following PRISMA guidelines, we searched Scopus and Web of Science and mapped 87 studies by country and method.",
        "constructed": True,
        "expected_labels": ["systematic_review"],
        "expected_confidence": "medium",
        "why": "Two indirect groups (reporting_guideline, search) but no explicit 'systematic review'; 'mapped' alone is not a scoping cue. A human could reasonably call this a mapping review, which is why the label is medium, not high.",
    },
}

labels["scoping_review"] = {
    "display": "Scoping / mapping / bibliometric review",
    "definition": "A secondary study that maps the extent, range and nature of a literature (scoping reviews, systematic maps, evidence-gap maps) or analyses publication and citation patterns (bibliometric and scientometric analyses). It does not usually appraise study quality. The subtype ('scoping', 'mapping', 'bibliometric') is stored from the matched cue.",
    "experimental": False, "design_group": "review", "paradigm": "secondary",
    "legacy_ids": ["scoping_bibliometric_review"],
    "explicit": [
        P("SCR_SCOPING", r"\b(?:systematic\s+)?scoping\s+(?:literature\s+)?(?:review|study)\b|\bPRISMA[- ]?ScR\b", subtype="scoping"),
        P("SCR_MAPPING", r"\bsystematic\s+map(?:ping)?(?:\s+(?:study|review))?\b|\bmapping\s+(?:study|review)\b|\bevidence(?:\s+gap)?\s+map\b", subtype="mapping"),
        P("SCR_BIBLIOMETRIC", r"\bbibliometric(?:s)?\s*(?:analysis|study|review|mapping|approach|methods?)?\b|\bscientometric\b", subtype="bibliometric"),
    ],
    "indirect": [
        P("SCR_TOOLS", r"\bVOSviewer\b|\bCiteSpace\b|\bBibliometrix\b|\bbiblioshiny\b", group="bibliometric_tool"),
        P("SCR_COCITATION", r"\bco-?citation\b|\bco-?word\s+analysis\b|\bkeyword\s+co-?occurrence\b|\bcitation\s+(?:analysis|network)\b|\bco-?authorship\s+(?:analysis|network)\b", group="citation_analysis"),
        P("SCR_TRENDS", r"\bpublication\s+trends?\b|\bmost\s+(?:productive|cited|influential)\s+(?:authors|countries|journals|institutions)\b", group="publication_patterns"),
        P("SCR_FRAMEWORK", r"\bArksey\s+and\s+O'?Malley\b|\bJBI\s+(?:methodology|guidance|manual)\b", group="scoping_method"),
    ],
    "counter_cues": [
        C("SCR_X_CONCEPT_MAP", r"\b(?:concept|mind|knowledge|curriculum|cognitive|story|course|competency|heat|journey|argument)\s+map(?:s|ping)?\b", "overlap",
          note="instructional or analytic mapping techniques, not a mapping review"),
        C("SCR_X_STUDENT_CITATION", r"\b(?:students'?|learners'?|writers'?)\s+(?:\w+\s+)?citations?\b|\bcitation\s+(?:practices|behaviou?r|errors|accuracy)\b", "overlap",
          note="students' citation behaviour (e.g. with ChatGPT) is a topic, not a bibliometric method"),
    ],
    "confusions": "Overlaps with systematic review (precedence displays systematic_review when both are equally confident); bibliometric studies are grouped here although they analyse metadata, not findings.",
    "ambiguous_example": {
        "text": "This systematic scoping review followed the PRISMA-ScR checklist.",
        "constructed": True,
        "expected_labels": ["scoping_review"],
        "expected_confidence": "high",
        "why": "'systematic scoping review' does not match SR_SYSTEMATIC, and SR_X_PRISMA_SCR cancels the PRISMA cue, so scoping_review is the only label.",
    },
}

labels["meta_analysis"] = {
    "display": "Meta-analysis",
    "definition": "A secondary study that statistically pools effect sizes from several studies (fixed- or random-effects models, meta-regression, network meta-analysis). EDUINTEL reports that a meta-analysis exists; it does not re-use or re-pool its effect sizes.",
    "experimental": False, "design_group": "review", "paradigm": "secondary",
    "legacy_ids": ["meta_analysis"],
    "explicit": [
        P("MA_META", r"\bmeta-?analy(?:sis|tic)\b|\bmeta\s+analysis\b", note="singular and adjective only; plural 'meta-analyses' refers to other work"),
        P("MA_META_REGRESSION", r"\bmeta-?regression\b"),
    ],
    "indirect": [
        P("MA_MODEL", r"\b(?:random|fixed)[- ]effects?\s+(?:model|meta|analysis)\b", group="pooling_model"),
        P("MA_POOLED", r"\bpooled\s+(?:effect|estimate|mean|standardi[sz]ed)\b|\b(?:overall|mean|average|weighted|summary)\s+effect\s+sizes?\b", group="pooled_effect"),
        P("MA_HEDGES", r"\bHedges'?\s*g\b", group="effect_metric"),
        P("MA_HETEROGENEITY", r"\bheterogeneity\b|\bI\s?2\s*=|\bI²", group="heterogeneity"),
        P("MA_PUB_BIAS", r"\bpublication\s+bias\b|\bfunnel\s+plot\b|\bEgger'?s\s+test\b", group="publication_bias"),
        P("MA_MODERATOR", r"\bmoderator\s+analys[ie]s\b", group="moderators"),
        P("MA_EFFECT_SIZES", r"\beffect\s+sizes\s+(?:were|was)\s+(?:calculated|computed|extracted|synthesi[sz]ed|pooled)\b|" + NUM + r"\s+effect\s+sizes\b", group="effect_sizes"),
    ],
    "counter_cues": [
        C("MA_X_MIXED_MODEL", r"\bmixed[- ]effects?\b|\brandom\s+(?:intercepts?|slopes?)\b|\brandom\s+effects?\s+(?:for|of)\s+(?:students|schools|classes|participants|items|teachers)\b", "overlap"),
        C("MA_X_POPULATION_HETEROGENEITY", r"\b(?:student|learner|population|classroom|individual)\s+heterogeneity\b|\bheterogeneity\s+(?:of|among|in|across)\s+(?:students|learners|classes|participants|abilities)\b", "overlap"),
    ],
    "confusions": "Primary studies that report an effect size (Cohen's d) or use mixed-effects models; 'heterogeneity of learners'.",
    "ambiguous_example": {
        "text": "A multilevel model with random effects for schools showed heterogeneity among students.",
        "constructed": True,
        "expected_labels": [],
        "why": "MA_X_MIXED_MODEL and MA_X_POPULATION_HETEROGENEITY cancel both meta-analysis cues; this is a primary study (the regression cue alone would need another sentence).",
    },
}

labels["conceptual_theoretical"] = {
    "display": "Conceptual / theoretical",
    "definition": "A paper that develops or analyses concepts, theory or a framework by argument, without new empirical data. A theoretical framework that guides an empirical study does not make the paper conceptual.",
    "experimental": False, "design_group": "non_empirical", "paradigm": "non_empirical",
    "legacy_ids": ["conceptual_theoretical"],
    "explicit": [
        P("CON_PAPER", r"\b(?:conceptual|theoretical|philosophical)\s+(?:paper|article|essay|analysis|contribution|inquiry|study|review\s+and\s+framework)\b"),
        P("CON_PROPOSES_FRAMEWORK", r"\b(?:this|the\s+present)\s+(?:paper|article|essay|chapter)\s+(?:proposes|develops|presents|offers|introduces|advances)\s+(?:a|an)\s+(?:\w+\s+)?(?:conceptual|theoretical)\s+(?:framework|model|lens|account)\b"),
    ],
    "indirect": [
        P("CON_ARGUE", r"\b(?:we|this\s+(?:paper|article|essay|chapter))\s+(?:argues?|contends?|theori[sz]es?|conceptuali[sz]es?)\b", group="argument"),
        P("CON_CONCEPTUAL", r"\bconceptual(?:ly)?\b|\btheoretical(?:ly)?\b", group="conceptual_word"),
        P("CON_FRAMEWORK", r"\bframeworks?\b", group="framework_word"),
        P("CON_DRAWING_ON", r"\bdrawing\s+on\s+(?:the\s+)?(?:\w+\s+){0,3}?(?:theory|theories|philosophy|scholarship|work\s+of)\b", group="theory_source"),
    ],
    "counter_cues": [
        C("CON_X_GUIDED", r"\b(?:theoretical|conceptual|research)\s+(?:framework|model)\s+(?:guided|informed|underpinned|was\s+(?:used|adopted|employed|tested|validated)|were\s+(?:used|tested))\b|\b(?:guided|informed|grounded|underpinned)\s+by\s+(?:the\s+)?(?:\w+\s+){0,3}?(?:theory|framework|model)\b|\bbased\s+on\s+(?:the\s+)?(?:\w+\s+){0,3}?(?:theory|framework|model)\b", "sentence"),
        C("CON_X_SOFTWARE_FRAMEWORK", r"\b(?:software|deep\s+learning|neural|evaluation|assessment\s+rubric)\s+framework\b", "overlap"),
    ],
    "requires_no_empirical_cues": "Indirect cues for this label count only when no label in design_group experimental, non_experimental, qualitative, technical or review has a surviving cue in the record. Explicit cues are not restricted.",
    "scope_exempt": ["future_or_normative"],
    "confusions": "'Framework' in empirical papers ('a theoretical framework guided the survey'); 'the proposed framework' in system papers.",
    "ambiguous_example": {
        "text": "Grounded in self-determination theory, the conceptual framework was tested with survey data from 410 students.",
        "constructed": True,
        "expected_labels": ["survey"],
        "why": "CON_X_GUIDED cancels the conceptual cues in the sentence; the empirical survey cue survives, and requires_no_empirical_cues would block conceptual indirect cues anyway.",
    },
}

labels["position_editorial"] = {
    "display": "Position paper / commentary / editorial",
    "definition": "A paper that states and argues a position, comments on developments, or introduces an issue (position papers, commentaries, editorials, viewpoints, perspectives, opinion pieces, special-issue introductions). It contains no new empirical data. Highly cited examples exist (Kasneci et al. 2023 describes itself as a position paper); citations are not evidence.",
    "experimental": False, "design_group": "non_empirical", "paradigm": "non_empirical",
    "legacy_ids": ["position_commentary"],
    "explicit": [
        P("POS_POSITION", r"\bposition\s+(?:paper|statement|piece|article)\b"),
        P("POS_COMMENTARY", r"\b(?:this|our|the\s+present|an?|invited)\s+(?:\w+\s+)?(?:commentary|editorial|viewpoint|opinion\s+(?:piece|paper|article)|perspective\s+(?:article|paper|piece)|essay)\b",
          note="'essay' only after a determiner and only when the essay counter-cues do not fire"),
        P("POS_SPECIAL_ISSUE", r"\b(?:introduction|introduces|introducing)\s+(?:to\s+)?(?:this|the)\s+special\s+(?:issue|section)\b|\bguest\s+editorial\b|\bletter\s+to\s+the\s+editor\b"),
    ],
    "indirect": [
        P("POS_CALL", r"\bwe\s+call\s+(?:for|on)\b|\bcalls?\s+(?:on|upon)\s+(?:educators|policymakers|policy\s+makers|researchers|institutions|teachers)\b", group="call"),
        P("POS_OPPORTUNITIES", r"\bopportunities\s+and\s+(?:challenges|risks|threats|concerns)\b|\b(?:promises?|potential)\s+and\s+(?:pitfalls|perils|risks)\b", group="opportunities_challenges"),
        P("POS_DISCUSS", r"\b(?:this\s+(?:paper|article|essay|commentary)|we)\s+(?:discuss(?:es)?|reflect(?:s)?\s+on|consider(?:s)?|explore(?:s)?\s+the\s+implications)\b", group="discussion"),
        P("POS_ADVOCATE", r"\bwe\s+(?:advocate|caution|urge|contend|posit)\b", group="advocacy"),
        P("POS_PERSPECTIVE", r"\b(?:perspective|opinion|viewpoint)\b", group="perspective_word"),
    ],
    "counter_cues": [
        C("POS_X_ESSAY", r"\b(?:student|students'|learner|learners'|argumentative|written|persuasive|EFL|L2)\s+essays?\b|\bessays?\s+(?:scoring|grading|writing|feedback|were|was)\b|\bautomated\s+essay\b", "overlap"),
        C("POS_X_PERSPECTIVE_OF", r"\b(?:students'|teachers'|learners'|participants'|stakeholders')\s+perspectives?\b|\bperspectives?\s+of\s+(?:students|teachers|learners|participants|stakeholders|educators)\b", "overlap",
          note="'teachers' perspectives' is a topic of empirical studies, not a perspective article"),
        C("POS_X_EDITORIAL_BOARD", r"\beditorial\s+(?:board|team|policy|process|decisions?)\b", "overlap"),
    ],
    "requires_no_empirical_cues": "Indirect cues for this label count only when no empirical or review label has a surviving cue in the record. Explicit cues are not restricted.",
    "scope_exempt": ["future_or_normative"],
    "confusions": "'Teachers' perspectives' studies; 'student essays'; empirical papers that also 'discuss opportunities and challenges'.",
    "ambiguous_example": {
        "text": "This paper discusses the opportunities and challenges of ChatGPT for higher education.",
        "constructed": True,
        "expected_labels": ["position_editorial"],
        "expected_confidence": "medium",
        "why": "Two indirect groups (discussion, opportunities_challenges) and no empirical cue; without an explicit 'position paper' or 'commentary' the label is medium. If the abstract also reported a survey, these indirect cues would not count.",
    },
}

precedence = [
    "meta_analysis", "systematic_review", "scoping_review", "literature_review",
    "randomized_controlled_trial", "quasi_experimental", "mixed_methods", "survey", "observational",
    "qualitative", "case_study", "design_based_research", "system_evaluation",
    "conceptual_theoretical", "position_editorial",
]
assert sorted(precedence) == sorted(labels), "precedence must cover every label exactly once"

spec = {
    "spec": "eduintel/design_rules",
    "version": "design_rules v1.0",
    "schema_version": "1.0.0",
    "status": "Specification v1.0, UNVALIDATED. Precision and recall are unknown until nlp-evaluator scores the implementation on the held-out benchmark (component 'study_design' in site/data/evaluation.json). Until then the UI shows 'Accuracy not yet evaluated'.",
    "owner": "methodology-expert (specification)",
    "implementer": "pipeline-engineer (nlp/classification/study_design.py; JS port for the in-browser analyser reads site/data copy of this file)",
    "adr": ["docs/adr/0002-shared-contracts.md (sentence offsets: spaCy owns sentence boundaries)", "docs/adr/0004-ownership-and-benchmark-integrity.md (Method specifies, Pipeline implements, Validation evaluates)"],
    "derived_from": [
        ".claude/skills/study-design-classification/design-cues.json (design_rules v0.1 draft)",
        "docs/research-methodology.md §2.7-2.10",
        "knowledge/methodology-expert/study-designs-and-textual-cues.md (WWC Handbook v5.0 design definitions; Cochrane MECIR C9: classify by features, not labels)",
    ],
    "benchmark_integrity": "All example sentences in this file are constructed by Method for illustration and testing. None is taken from the corpus, the development sample or the held-out benchmark (ADR-0004).",
    "changelog": [
        {"version": "design_rules v1.0", "date": "2026-12-04", "author": "methodology-expert", "changes": [
            "Label ids renamed to the project lead's list: rct -> randomized_controlled_trial, observational_correlational -> observational, scoping_bibliometric_review -> scoping_review, system_development_evaluation -> system_evaluation, position_commentary -> position_editorial (old ids kept in legacy_ids).",
            "Added literature_review (narrative) with a demotion rule against 'we review the literature' inside empirical papers.",
            "Removed comparison-group and pre/post cues from the RCT indirect list (in v0.1 they gave any quasi-experiment a medium RCT label); RCT indirect cues are now randomisation and trial-reporting cues only.",
            "Indirect cues carry a 'group'; medium confidence needs two distinct groups, not two synonyms.",
            "High confidence now requires an explicit cue in a method-like sentence or the title; explicit cues elsewhere give medium.",
            "Primary label = highest confidence tier first, then precedence (v0.1 used precedence only, so one weak meta-analysis cue outranked an explicit RCT).",
            "PRISMA demoted from explicit to indirect (scoping reviews cite it too).",
            "Added clause-level scope rules, review-context rule, enumeration rule, conflict abstention, evidence-passage rule and extraction specs.",
            "Survey now ranks above observational (data-collection mode first; both are non-experimental).",
        ]},
    ],
    "matching": {
        "unit": "Cues are matched per sentence of the cleaned abstract, using spaCy sentence boundaries ([start, end) character offsets, ADR-0002). The title is matched as its own unit(s): split the title at '?' and ':' into segments; a segment ending in '?' is interrogative and its cues are cancelled.",
        "regex_flavour": "Every 'regex' is written in the common subset of Python 're' and ECMAScript RegExp: no lookbehind, no named groups, no inline flags, no atomic or possessive groups. Lookahead is used once (SR_PRISMA). Compile with re.IGNORECASE when 'flags' contains 'i' (JS: new RegExp(regex, 'gi')).",
        "text_normalisation": "Before matching, make a matching copy of the text with 1:1 character substitutions only, so that offsets are unchanged: U+2010-U+2015 and U+2212 -> '-', U+2018/U+2019 -> \"'\", U+201C/U+201D -> '\"', U+00A0 -> ' '. Never delete or insert characters in the matching copy.",
        "phrase_alternative": "Pipeline may implement simple cues with spaCy PhraseMatcher(attr='LOWER') or Matcher on lemmas, provided every pattern below is covered and the unit tests in test_cases pass. The regexes are the reference.",
        "cue_identity": "A cue match is (label, pattern id, group, unit, start, end, matched text). 'Distinct indirect cues' means distinct 'group' values, not distinct matches.",
        "overlap_within_label": "Overlapping matches of the same label are merged into one cue: an explicit match always wins over an overlapping indirect match; between matches of the same kind keep the longest. The merged cue keeps the winner's rule and group.",
        "overlap_between_labels": "When a match of one label lies strictly inside a match of another label, drop the shorter match, unless the pair is listed in allowed_overlaps.",
        "allowed_overlaps": [["qualitative", "case_study"], ["mixed_methods", "case_study"], ["survey", "observational"], ["quasi_experimental", "randomized_controlled_trial"]],
    },
    "sentence_context": {
        "self_reference": P("CTX_SELF", r"\b(?:this|the\s+present|the\s+current|our)\s+(?:[\w-]+\s+){0,3}?(?:study|research|paper|article|review|analysis|investigation|project|work|trial|experiment|survey|synthesis|essay|commentary|editorial|chapter|meta-?analysis)\b|\bwe\b|\bhere\b"),
        "method_like": {
            "definition": "A unit is method-like if it is the title, or follows a structured methods heading, or matches any pattern below, or contains a surviving human_participants sample-size match (extraction.sample_size). 'High' confidence requires an explicit cue in a method-like unit.",
            "patterns": [
                P("CTX_SELF_DESIGN_NOUN", r"\b(?:this|the\s+present|the\s+current|our)\s+(?:[\w-]+\s+){0,3}?(?:study|research|paper|article|review|analysis|investigation|trial|experiment|survey|synthesis|essay|commentary|editorial|meta-?analysis|design)\b"),
                P("CTX_WE_METHOD_VERB", r"\bwe\s+(?:\w+\s+)?(?:conduct(?:ed)?|carr(?:y|ied)\s+out|perform(?:ed)?|employ(?:ed)?|use[ds]?|adopt(?:ed)?|appl(?:y|ied)|utili[sz]e[ds]?|design(?:ed)?|implement(?:ed)?|administer(?:ed)?|survey(?:ed)?|interview(?:ed)?|recruit(?:ed)?|assign(?:ed)?|allocate[ds]?|search(?:ed)?|review(?:ed)?|analy[sz]e[ds]?|synthesi[sz]e[ds]?|follow(?:ed)?|develop(?:ed)?|propose[ds]?|present(?:ed)?|collect(?:ed)?|compare[ds]?|examine[ds]?|investigate[ds]?|report(?:ed)?)\b"),
                P("CTX_PARTICIPANT_VERB", r"\b(?:students|participants|teachers|respondents|learners|pupils|undergraduates|instructors|educators)\s+(?:\w+\s+){0,2}?(?:completed|participated|took\s+part|responded|answered|were\s+recruited|were\s+assigned|were\s+randomi[sz]ed)\b"),
                P("CTX_PASSIVE_METHOD", r"\b(?:was|were)\s+(?:\w+\s+)?(?:conducted|carried\s+out|performed|employed|used|adopted|applied|utili[sz]ed|administered|implemented|recruited|interviewed|surveyed|assigned|allocated|randomi[sz]ed|searched|included|collected|analy[sz]ed|designed|followed)\b"),
                P("CTX_USING_A_DESIGN", r"\b(?:using|adopting|employing|following|through|via|with|in)\s+(?:a|an)\s+(?:[\w-]+\s+){0,4}?(?:design|approach|method|methodology|study|review|analysis|survey|trial|experiment)\b"),
            ],
            "structured_headings": P("CTX_HEADING", r"^\s*(?:background|introduction|context|purpose|aims?|objectives?|methods?|methodology|design|design/methodology/approach|materials\s+and\s+methods|participants|setting|approach|procedure|results?|findings|conclusions?|implications|practical\s+implications|research\s+limitations(?:/implications)?|limitations|discussion|originality(?:/value)?)\s*[:.-]\s*"),
            "method_headings": ["methods", "method", "methodology", "design", "design/methodology/approach", "materials and methods", "participants", "setting", "approach", "procedure"],
        },
    },
    "scope_rules": {
        "description": "A cue that falls inside a scope below is cancelled (it does not count for any confidence level). Scope rules apply to explicit and indirect cues of every label except where the label lists the rule in 'scope_exempt'. They do not apply to extraction patterns unless stated.",
        "clause_boundaries": P("SCOPE_CLAUSE_BOUNDARY", r"[,;:()]|\s-\s|\b(?:but|whereas|while|although|though|however|yet)\b"),
        "clause_rule": "If the sentence contains a self-reference (sentence_context.self_reference), only cues inside the clause that contains the scope marker are cancelled; otherwise every cue in the sentence is cancelled. A clause runs from the previous clause boundary (or sentence start) to the next clause boundary (or sentence end).",
        "rules": [
            {"id": "negation", "description": "A negator within 3 tokens before the cue, or a negated predicate within 3 tokens after it, in the same clause. spaCy 'neg' children of the cue head or its governing verb also cancel (build only; the JS matcher uses the token windows).",
             "before": P("SCOPE_NEG_BEFORE", r"\b(?:no|not|without|neither|nor|never|lack(?:ed|s|ing)?(?:\s+of)?|absence\s+of|instead\s+of|rather\s+than|non)\b"),
             "after": P("SCOPE_NEG_AFTER", r"^\W*(?:\w+\W+){0,2}?(?:was|were|is|are|could|can|did)\s+(?:not|n't|impossible|infeasible|unfeasible)\b|^\W*(?:\w+\W+){0,2}?(?:was|were|is)\s+not\s+(?:possible|feasible|used)\b"),
             "window_tokens": 3, "level": "window"},
            {"id": "future_or_normative", "description": "Cues inside future-work or normative statements ('future randomized trials are needed', 'more RCTs should be conducted').",
             "marker": P("SCOPE_FUTURE", r"\b(?:future|further|additional|more)\s+(?:[\w-]+\s+){0,2}?(?:research|studies|study|work|trials?|investigations?|reviews?|RCTs?|experiments?|evaluations?)\b|\b(?:should|must|ought\s+to|need(?:s|ed)?\s+to|are\s+needed|is\s+needed|are\s+required|is\s+required|warrants?|would\s+benefit)\b"),
             "level": "clause"},
            {"id": "previous_work", "description": "Cues that describe other studies ('unlike previous RCTs', 'prior meta-analyses found', '(Smith et al., 2020)').",
             "marker": P("SCOPE_PREVIOUS", r"\b(?:previous|prior|earlier|existing|past|other|many|most|several|few|recent)\s+(?:[\w-]+\s+){0,2}?(?:studies|research|work|literature|trials|RCTs|reviews|meta-?analyses|experiments|evidence|investigations|scholars|researchers)\b|\bunlike\b|\bin\s+contrast\s+(?:to|with)\b|\b(?:studies|research|scholars|researchers|literature)\s+(?:have|has)\s+(?:\w+\s+)?(?:shown|found|reported|used|suggested|demonstrated|argued|focused)\b|\bet\s+al\b|\(\s*[A-Z][^()]{0,60}?\b(?:19|20)\d\d[a-z]?\s*\)"),
             "level": "clause"},
            {"id": "enumeration", "description": "A cue inside a list of designs introduced by 'such as', 'including', 'e.g.' or 'for example', in a sentence without self-reference (typical of reviews describing included studies).",
             "marker": P("SCOPE_ENUM", r"\b(?:such\s+as|including|e\.g\.|for\s+example|for\s+instance|ranging\s+from)\b"),
             "window_tokens": 6, "level": "window", "requires_no_self_reference": True},
            {"id": "review_context", "description": "Sentences that describe the studies included in a review ('Of the 40 included studies, 12 were RCTs', 'most studies used surveys'). Cancels cues of every label whose design_group is not 'review'.",
             "marker": P("SCOPE_REVIEW_CONTEXT", r"\b(?:\d+|several|many|most|few|the|of\s+the|these|all)\s+(?:[\w-]+\s+){0,3}?(?:studies|articles|papers|publications|trials|RCTs|experiments|records|sources)\b[\s\S]{0,80}?\b(?:included|reviewed|selected|identified|retrieved|synthesi[sz]ed|analy[sz]ed|met|used|employed|adopted|were)\b|\b(?:included|reviewed|selected|primary)\s+(?:studies|articles|papers|trials)\b"),
             "level": "sentence", "applies_to_design_groups": ["experimental", "non_experimental", "qualitative", "technical", "non_empirical"]},
            {"id": "interrogative", "description": "A title segment or sentence ending with '?' (for example 'Do we need more RCTs?').", "level": "unit"},
        ],
    },
    "confidence_rules": {
        "levels": ["high", "medium", "low", "unclassified"],
        "per_label": {
            "high": "At least one surviving explicit cue in a method-like unit (title segment, sentence under a methods heading, or a sentence matching sentence_context.method_like.patterns).",
            "medium": "A surviving explicit cue outside a method-like unit, OR surviving indirect cues from at least two distinct groups.",
            "low": "Surviving indirect cues from exactly one group (one keyword, however often repeated). A single indirect keyword ('framework', 'experiment', 'survey', 'accuracy') never gives more than low.",
            "none": "No surviving cue: the label is not assigned.",
        },
        "caps": "A surviving cue with 'caps_label_at' caps that label's confidence (QE_ONE_GROUP -> low).",
        "record_level": {
            "design_confidence": "The confidence of design_primary, or 'unclassified' when the classifier abstains.",
            "abstain_no_cues": "No label survives: design_primary = 'unclassified', design_confidence = 'unclassified', design_status = 'abstained_no_cues'.",
            "abstain_conflict": "Two labels from a conflict pair are both at the top confidence tier and that tier is high or medium: design_primary = 'unclassified', design_confidence = 'unclassified', design_status = 'abstained_conflict'. design_labels still lists both, with their cues, so a reader can see why.",
            "conflict_pairs": [
                ["randomized_controlled_trial", "quasi_experimental"],
                ["conceptual_theoretical", "randomized_controlled_trial"], ["conceptual_theoretical", "quasi_experimental"],
                ["conceptual_theoretical", "survey"], ["conceptual_theoretical", "qualitative"], ["conceptual_theoretical", "observational"],
                ["position_editorial", "randomized_controlled_trial"], ["position_editorial", "quasi_experimental"],
                ["position_editorial", "survey"], ["position_editorial", "qualitative"], ["position_editorial", "observational"],
                ["position_editorial", "meta_analysis"], ["position_editorial", "systematic_review"],
            ],
            "never_guess": "Topic words ('ChatGPT', 'perceptions', 'students') are never design cues. Source metadata (OpenAlex study_designs, ERIC publicationtype) is stored separately as study_designs_source / publication_types and is never used as or mixed into EDUINTEL's label.",
        },
    },
    "resolution_rules": {
        "order": [
            "1. Match all cues per unit; apply counter-cues (effect 'overlap': cancel cues of the same label overlapping the counter match; effect 'sentence': cancel all cues of the same label in that unit).",
            "2. Exception to RCT_X_RANDOM_SAMPLE: if RCT_ASSIGNED or RCT_ASSIGNMENT also matches in the same unit, keep those two cues.",
            "3. Apply scope rules (negation, future_or_normative, previous_work, enumeration, review_context, interrogative) honouring scope_exempt.",
            "4. Drop shorter cross-label matches contained in longer ones (matching.overlap_between_labels).",
            "5. Apply requires_no_empirical_cues (conceptual_theoretical, position_editorial indirect cues).",
            "6. Suppressions: (a) if randomized_controlled_trial is medium or high, quasi_experimental indirect cues in groups comparison_group, pre_post and generic_experiment are absorbed into the RCT (removed from quasi_experimental); if quasi_experimental then has no cue it is not assigned. (b) if system_evaluation is medium or high, observational cues in group 'prediction' are removed.",
            "7. Score each label (confidence_rules.per_label), then apply caps.",
            "8. Apply literature_review.demotion_rule.",
            "9. Abstain on conflicts (confidence_rules.record_level.abstain_conflict).",
            "10. design_primary = among labels at the highest confidence tier, the one earliest in 'precedence'. Precedence is for display only; all labels are stored.",
        ],
        "precedence_note": "Precedence decides which label is displayed when labels tie on confidence. It is not a quality ranking: reviews rank first because review abstracts mention primary designs of included studies; experimental designs rank above others because their cues are the most specific.",
    },
    "precedence": precedence,
    "legacy_id_map": {
        "note": "Mapping from the v0.1 skill ids (used by data/metadata/claim_cues.json flags.design_groups_used and by the evidence-appraisal skill examples) to v1.0 ids. Consumers should switch to the v1.0 ids; Evidence re-approves its design-group mapping.",
        "map": {"rct": "randomized_controlled_trial", "observational_correlational": "observational", "scoping_bibliometric_review": "scoping_review",
                "system_development_evaluation": "system_evaluation", "position_commentary": "position_editorial"},
        "new_in_v1_0": ["literature_review"],
    },
    "paradigm_rules": {
        "from_label": {k: v["paradigm"] for k, v in labels.items()},
        "mixed_inference": "design_paradigm = 'mixed' if design_labels contains a label with paradigm 'quantitative' and a label with paradigm 'qualitative', both at medium or high, even without a mixed_methods cue. Otherwise the paradigm of design_primary; 'unclassified' when abstaining.",
        "values": ["quantitative", "qualitative", "mixed", "secondary", "technical", "non_empirical", "varies", "unclassified"],
    },
    "design_groups": {
        "experimental": [k for k, v in labels.items() if v["design_group"] == "experimental"],
        "non_experimental": [k for k, v in labels.items() if v["design_group"] == "non_experimental"],
        "qualitative": [k for k, v in labels.items() if v["design_group"] == "qualitative"],
        "review": [k for k, v in labels.items() if v["design_group"] == "review"],
        "non_empirical": [k for k, v in labels.items() if v["design_group"] == "non_empirical"],
        "technical": [k for k, v in labels.items() if v["design_group"] == "technical"],
        "unclassified": ["unclassified"],
        "note": "Used by the gap matrix (research-gap-analysis skill). 'experimental' means the authors' design involves researcher-assigned conditions; it is not a quality mark.",
    },
    "evidence_passage": {
        "what_to_store": "For design_primary, store the unit containing the deciding cue: {'field': 'title'|'abstract', 'sent': <sentence index or null for title>, 'start': <int>, 'end': <int>} as character offsets into the cleaned abstract (ADR-0002) or the title. Store offsets only; the UI reads the text from the record (abstract licensing: no second copy).",
        "deciding_cue": "The surviving cue of design_primary chosen by: explicit before indirect; method-like unit before other units; title before abstract; then the earliest unit; then the earliest offset.",
        "all_cues": "design_cues lists every surviving cue of every stored label with label, rule (pattern id), group, field, sent, start, end and text. Cancelled cues are listed in design_cues_cancelled with the cancelling rule id (for the 'Why this label?' explainer and error analysis).",
        "on_abstain": "design_evidence = null; design_cues_cancelled is still stored.",
    },
    "output_contract": {
        "fields": {
            "design_labels": "list of {label, confidence, demoted (bool)}; sorted by precedence",
            "design_primary": "label id or 'unclassified'",
            "design_confidence": "'high' | 'medium' | 'low' | 'unclassified'",
            "design_status": "'classified' | 'abstained_no_cues' | 'abstained_conflict'",
            "design_experimental": "bool from labels[design_primary].experimental; null when unclassified",
            "design_group": "from design_groups; 'unclassified' when abstaining",
            "design_paradigm": "see paradigm_rules",
            "design_subtype": "subtype of the deciding cue if any (action_research, scoping, mapping, bibliometric) else null",
            "design_evidence": "see evidence_passage",
            "design_cues": "see evidence_passage.all_cues",
            "design_cues_cancelled": "see evidence_passage.all_cues",
            "design_rules_version": "the 'version' string of this file",
        },
        "prohibited_fields": ["quality_score", "risk_of_bias", "certainty", "effect_size", "evidence_score", "works"],
        "site_data_mapping": {
            "basis": "ADR-0006 (Proposed) and schemas/records_index.schema.json, records_shard.schema.json, taxonomy.schema.json, lexicons.schema.json as read on 2026-12-04",
            "records_index": "design = design_primary (or 'unclassified'); design_confidence = 'high'|'medium'|'low', or null when design is 'unclassified' (the exported confidence enum has no 'unclassified' value).",
            "records_shard": "design_labels = list of label ids (all stored labels, incl. demoted literature_review); design_paradigm = paradigm or null; design evidence and every surviving cue = rows in the shard 'cues' table with kind = 'design', label = label id, rule = pattern id, sent/start/end offsets.",
            "not_yet_in_schema": "design_status (abstained_no_cues | abstained_conflict) and per-label confidence are needed for the 'unclassified' reason text and low-confidence outline badges. Requested from software-architect; until added, keep them in data/processed/ and do not invent fields in site/data.",
            "build_only": "design_cues_cancelled stays in data/processed/ for error analysis (dev split only); it is not exported.",
            "taxonomy_json": "Display names, definitions and design_groups for the design ids are exported from this file's labels, unclassified and design_groups; design_rules_version is copied verbatim.",
            "lexicons_json": "This whole file is exported under lexicons.json -> design_rules for the in-browser JS matcher (labelled rule matching, not the spaCy model). test_cases may be omitted from the export to save bytes.",
        },
        "display": "High and medium render as filled badges, low as outline badges, unclassified is shown (never hidden) with its reason. Label: 'rule-based classifier'.",
    },
    "labels": labels,
    "unclassified": {
        "display": "Design not classified",
        "definition": "The classifier abstained: either no design cue survived the counter-cue and scope checks ('abstained_no_cues'), or two incompatible designs were equally supported ('abstained_conflict'). It is a displayed, counted outcome, not an error to be minimised by loosening rules, and it says nothing about the study's quality.",
        "experimental": None, "design_group": "unclassified", "paradigm": "unclassified",
        "ui_reason_text": {"abstained_no_cues": "No design statement was detected in the title or abstract.", "abstained_conflict": "The abstract contains cues for incompatible designs; see the cues listed."},
    },
}

# ------------------------------------------------------------------ extraction specs
human_units = ["students", "participants", "teachers", "undergraduates", "undergraduate students", "pupils", "learners", "respondents",
               "instructors", "educators", "children", "adolescents", "graduates", "postgraduates", "parents", "interviewees",
               "faculty", "faculty members", "lecturers", "principals", "administrators", "tutors", "adults", "employees", "nurses", "trainees"]
group_units = ["schools", "classes", "classrooms", "courses", "universities", "institutions", "colleges", "districts", "sections"]
artefact_units = ["essays", "assignments", "submissions", "responses", "posts", "messages", "transcripts", "dialogues", "conversations", "programs", "questions", "answers"]
study_units = ["studies", "articles", "papers", "publications", "records", "trials", "RCTs", "effect sizes"]


def alt(words: list[str]) -> str:
    return "(?:" + "|".join(sorted((w.replace(" ", r"\s+") for w in words), key=len, reverse=True)) + ")"


NUMWORD = r"(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|(?:one\s+|a\s+)?hundred)(?:[- ](?:one|two|three|four|five|six|seven|eight|nine))?"
MODS = r"(?:[A-Za-z][\w'-]*\s+){0,3}?"

spec["extraction"] = {
    "description": "Cue phrases per extraction role so that Pipeline can tag sentences for the record card (participants, sample size, intervention, comparison, objective, limitation, recommendation, future work). Output: design_extraction_tags per sentence (multi-valued), separate from the single rhetorical role per sentence in Evidence's claims layer.",
    "authority": {
        "authoritative_here": ["sample_size", "participants", "intervention", "comparison.condition_type"],
        "authoritative_in_claim_cues": ["objective", "limitation", "recommendation", "future_work"],
        "rule": "data/metadata/claim_cues.json (owner: evidence-expert) defines the single sentence role per sentence, including objective, limitation, recommendation and future_work. Pipeline implements those roles once, from claim_cues.json, and must not build a second tagger from the lists below. The objective/limitation/recommendation/future_work lists here are Method's proposed additions for Evidence to merge (for example the gap-statement counter-cue LIM_X_GAP_STATEMENT). claim_cues.json states that sample-size extraction defined here wins over its fallback; this file therefore owns sample size and its units, while the N banding rule stays in Evidence's evidence_profile_spec.json if it differs from n_band below.",
    },
    "sample_size": {
        "patterns": [
            P("SS_N_EQUALS", r"\b[Nn]\s*=\s*" + NUM + r"\b", flags="", capture="number in group 1; unit is 'unspecified' unless a unit word follows within 3 tokens or precedes within 3 tokens"),
            P("SS_COUNT_HUMAN", r"\b" + NUM + r"\s+" + MODS + alt(human_units) + r"\b", unit_family="human_participants"),
            P("SS_WORD_HUMAN", r"\b(" + NUMWORD + r")\s+" + MODS + alt(human_units) + r"\b", unit_family="human_participants", note="number words are converted with a fixed table (two=2 ... ninety-nine=99, hundred=100)"),
            P("SS_COUNT_GROUP", r"\b" + NUM + r"\s+" + MODS + alt(group_units) + r"\b", unit_family="groups_or_institutions"),
            P("SS_COUNT_ARTEFACT", r"\b" + NUM + r"\s+" + MODS + alt(artefact_units) + r"\b", unit_family="artefacts"),
            P("SS_SAMPLE_OF", r"\b(?:sample|cohort|total)\s+(?:size\s+)?(?:of|was|comprised|consisted\s+of|included)\s+" + NUM + r"\b", unit_family="look_ahead_for_unit"),
            P("SS_COUNT_STUDIES", r"\b" + NUM + r"\s+" + MODS + alt(study_units) + r"\b", unit_family="studies", flags="i",
              note="number of studies in a review; never banded as participants"),
        ],
        "guards": [
            "Reject a match whose number is 1900-2099 without a thousands comma and not after 'N =' (a year).",
            "Reject a match followed by '%' or 'percent' within 2 characters/1 token.",
            "Reject a match preceded within 1 token by grade|grades|year|years|level|form|aged|age|ages|week|weeks|day|days|chapter|section|table|figure.",
            "Mark 'approximate': true when preceded by over|more than|about|approximately|around|nearly|almost|up to.",
            "Cancel matches in sentences under scope rules previous_work, future_or_normative and review_context (these describe other studies or wishes), except SS_COUNT_STUDIES which is meant for review sentences.",
        ],
        "selection": [
            "Store every surviving match as {value, unit (matched unit word, lower-cased), unit_family, rule, sent, start, end, approximate}.",
            "n_primary = the first human_participants match in a method-like sentence (or under a methods/participants heading); else the first SS_N_EQUALS match; else the first human_participants match anywhere; else null.",
            "n_multiple_values = true when two or more distinct human_participants values survive (e.g. total and subgroup sizes).",
            "Never sum or average numbers, within or across records. Units are never converted (35 teachers and 12 schools are different units).",
        ],
        "n_band": {"field": "n_band", "basis": "n_primary.value when unit_family = human_participants", "bands": {"lt30": "< 30", "30_99": "30-99", "100_499": "100-499", "ge500": ">= 500", "not_stated": "no human_participants match"}},
        "test_examples": [
            {"text": "A quasi-experiment with 120 undergraduate students (N = 120) was conducted.", "constructed": True, "expected": [{"value": 120, "unit": "undergraduate students", "rule": "SS_COUNT_HUMAN"}, {"value": 120, "rule": "SS_N_EQUALS"}]},
            {"text": "In 2023 students increasingly used ChatGPT.", "constructed": True, "expected": []},
            {"text": "Thirty-two teachers from 12 schools took part.", "constructed": True, "expected": [{"value": 32, "unit": "teachers", "rule": "SS_WORD_HUMAN"}, {"value": 12, "unit": "schools", "rule": "SS_COUNT_GROUP"}]},
            {"text": "We included 45 studies published between 2015 and 2024.", "constructed": True, "expected": [{"value": 45, "unit": "studies", "rule": "SS_COUNT_STUDIES"}]},
        ],
    },
    "participants": {
        "tag": "participants",
        "patterns": [
            P("PART_COUNT", r"(?:see sample_size SS_COUNT_HUMAN / SS_WORD_HUMAN / SS_N_EQUALS)", flags="", note="a sentence with a surviving human_participants sample match is tagged participants"),
            P("PART_RECRUITED", r"\b(?:participants|respondents|the\s+sample|the\s+cohort|students|teachers)\s+(?:were|was)\s+(?:recruited|drawn|selected|enrolled|invited)\b|\brecruited\s+from\b"),
            P("PART_COMPRISED", r"\b(?:participants|respondents|the\s+sample|the\s+cohort)\s+(?:included|comprised|consisted\s+of|were)\b"),
            P("PART_SETTING", r"\b(?:enrolled\s+in|from|at)\s+(?:a|an|one|two|three|four|five|\d+)\s+(?:[\w-]+\s+){0,2}?(?:university|universities|school|schools|college|colleges|course|courses)\b"),
        ],
        "population_facet": "The population facet (k12 / higher_ed / teachers / adult_vocational / not_stated) comes from Syntax's POPULATION entities, not from this tag.",
    },
    "intervention": {
        "tag": "intervention",
        "patterns": [
            P("INT_GROUP_RECEIVED", r"\b(?:experimental|treatment|intervention)\s+(?:group|condition|class(?:es)?|arm)\s+(?:\w+\s+){0,2}?(?:used|received|was\s+taught|were\s+taught|interacted|learned|practi[sc]ed|was\s+exposed|were\s+exposed|engaged|worked)\b"),
            P("INT_TAUGHT_WITH", r"\b(?:was|were)\s+(?:taught|tutored|supported|trained|provided|given\s+access)\s+(?:with|by|using|via|to)\b"),
            P("INT_THE_INTERVENTION", r"\b(?:the|an|this)\s+(?:\w+[- ]?){0,3}?intervention\b"),
            P("INT_USED_TOOL", r"\b(?:students|participants|learners|pupils)\s+(?:used|interacted\s+with|practi[sc]ed\s+with|received\s+feedback\s+from|wrote\s+with|chatted\s+with)\b"),
            P("INT_INTEGRATED", r"\b(?:implemented|integrated|introduced|deployed|embedded)\s+(?:\w+\s+){0,4}?(?:in|into)\s+(?:the|a|an|their|one|two)?\s*(?:\w+\s+){0,2}?(?:course|class|classroom|curriculum|lesson|module|programme|program)s?\b"),
        ],
        "span": "The intervention text is the AI_SYSTEM or EDU_TECH entities (Syntax) found in a tagged sentence. If none is found, store the tag and sentence offsets only; never guess the intervention from topic words.",
    },
    "comparison": {
        "tag": "comparison",
        "patterns": [
            P("CMP_GROUP", r"\b(?:control|comparison)\s+(?:group|condition|class(?:es)?|arm)s?\b"),
            P("CMP_COMPARED", r"\bcompared\s+(?:with|to)\b|\bversus\b|\bvs\.?(?=\s)|\brelative\s+to\b|\bas\s+opposed\s+to\b"),
        ],
        "condition_type": {
            "description": "Classify the comparison condition in a comparison-tagged sentence (first match wins in this order). The comparison condition strongly changes effect sizes (Ma et al. 2014), so 'unspecified' is shown rather than guessed. Scope rule 'negation' does NOT apply here: 'did not use' is the point.",
            "types": [
                P("CMP_NO_TREATMENT", r"\bno[- ](?:treatment|intervention|instruction)\b|\bwait[- ]?list(?:ed)?\b|\bdid\s+not\s+(?:use|receive|have\s+access)\b|\bwithout\s+(?:the\s+)?(?:AI|chatbot|tool|system|ChatGPT|intervention)\b", type="no_treatment"),
                P("CMP_HUMAN", r"\bhuman\s+tutor(?:s|ing)?\b|\b(?:one-on-one|one-to-one|individual)\s+tutoring\b|\b(?:teacher|instructor|peer|human|expert)\s+(?:feedback|grading|scoring|ratings?)\b", type="human_tutoring_or_feedback"),
                P("CMP_BAU", r"\bbusiness[- ]as[- ]usual\b|\b(?:traditional|conventional|regular|usual|face-to-face|lecture-based|teacher-led|teacher-centred|teacher-centered)\s+(?:instruction|teaching|methods?|approach|lectures?|classes|classroom|practice|learning)\b", type="business_as_usual"),
                P("CMP_ALT_TECH", r"\bnon-?(?:AI|adaptive|personali[sz]ed)\b|\b(?:static|conventional)\s+(?:online|e-learning|computer-based|digital)\b|\bsearch\s+engines?\b|\b(?:standard|basic)\s+version\b", type="alternative_technology"),
            ],
            "fallback": "unspecified",
        },
    },
    "objective": {
        "tag": "objective",
        "patterns": [
            P("OBJ_AIM", r"\b(?:this|the\s+present|the\s+current|our)\s+(?:[\w-]+\s+){0,2}?(?:study|paper|article|research|review|work|project)\s+(?:aims?|aimed|seeks?|sought|examines?|examined|investigates?|investigated|explores?|explored|assesses?|evaluates?|analy[sz]es|addresses|reports)\b"),
            P("OBJ_PURPOSE", r"\bthe\s+(?:main\s+|primary\s+)?(?:aim|purpose|objective|goal)s?\s+of\s+(?:this|the\s+present|the\s+current|our)\b"),
            P("OBJ_WE", r"\bwe\s+(?:aim(?:ed)?\s+to|sought\s+to|set\s+out\s+to|examine|examined|investigate|investigated|explore|explored|ask|asked)\b"),
            P("OBJ_TO_WHETHER", r"\bto\s+(?:examine|investigate|explore|assess|evaluate|determine|test|understand)\s+(?:whether|how|the\s+(?:effect|impact|influence|role|relationship))\b"),
        ],
        "research_question": P("OBJ_RQ", r"\bresearch\s+questions?\b|\bRQ\s?\d\b", flags="i"),
        "hypothesis": P("OBJ_HYPOTHESIS", r"\bhypothes(?:is|es|i[sz]ed|i[sz]e)\b|\b(?:we|it\s+was)\s+(?:predicted|expected)\s+that\b|\bH\d[ab]?\b", flags="i"),
    },
    "limitation": {
        "tag": "limitation",
        "patterns": [
            P("LIM_WORD", r"\blimitations?\b|\blimited\s+by\b|\b(?:is|was|are|were)\s+limited\s+(?:to|in|by)\b"),
            P("LIM_SAMPLE", r"\bsmall\s+(?:sample|number\s+of\s+participants)\b|\bsample\s+(?:size\s+)?was\s+(?:small|limited|modest)\b|\bconvenience\s+sampl(?:e|ing)\b"),
            P("LIM_CAUTION", r"\b(?:interpreted|generali[sz]ed|read)\s+with\s+caution\b|\bcaution\s+(?:is|should\s+be)\s+(?:warranted|exercised|taken)\b"),
            P("LIM_GENERALISE", r"\bgenerali[sz]ab(?:le|ility)\b|\bmay\s+not\s+generali[sz]e\b|\b(?:limits|limited|limit)\s+(?:the\s+)?generali[sz]ation\b"),
            P("LIM_DESIGN", r"\b(?:short|brief)\s+(?:duration|intervention|period|time\s+frame)\b|\bsingle\s+(?:institution|site|university|school|course)\b[\s\S]{0,60}?\b(?:limit|generali)|\bself-?report(?:ed)?\s+(?:data|measures)\b[\s\S]{0,60}?\b(?:may|might|limit|bias)"),
        ],
        "counter_cues": [
            C("LIM_X_GAP_STATEMENT", r"\blimited\s+(?:research|studies|evidence|attention|literature|understanding|knowledge|work|empirical)\b|\b(?:research|evidence|studies)\s+(?:is|are|remains?)\s+limited\b", "overlap",
              note="a statement about gaps in prior research (background), not a limitation of this study"),
            C("LIM_X_LIMITED_ACCESS", r"\blimited\s+(?:access|resources|time|English|proficiency|bandwidth|connectivity)\b", "overlap",
              note="describes participants or context, not a limitation of the study"),
        ],
        "note": "Absence of a limitation sentence is a reporting cue ('no limitation sentence detected'), never evidence of a sound study (knowledge/evidence-expert/research-limitations.md).",
    },
    "recommendation": {
        "tag": "recommendation",
        "patterns": [
            P("REC_ACTOR_SHOULD", r"\b(?:teachers|educators|instructors|institutions|universities|schools|policymakers|policy\s+makers|administrators|developers|designers|practitioners|stakeholders|governments|leaders|curriculum\s+designers)\s+(?:should|must|need\s+to|are\s+advised\s+to|are\s+encouraged\s+to|ought\s+to)\b"),
            P("REC_WE_RECOMMEND", r"\bwe\s+(?:recommend|suggest\s+that|propose\s+that|urge)\b|\b(?:it\s+is|is|are)\s+recommended\b|\brecommendations?\s+(?:for|are|include)\b"),
            P("REC_IMPLICATIONS", r"\bimplications\s+for\s+(?:practice|policy|teaching|teachers|educators|instruction|design|institutions)\b|\bpractical\s+implications\b"),
        ],
    },
    "future_work": {
        "tag": "future_work",
        "patterns": [
            P("FUT_FUTURE", r"\b(?:future|further|additional|more)\s+(?:[\w-]+\s+){0,2}?(?:research|studies|work|investigation|trials|experiments)\b[\s\S]{0,40}?\b(?:should|could|may|might|is\s+needed|are\s+needed|needs?|warranted|required)\b|\bmore\s+research\s+is\s+needed\b"),
            P("FUT_OPEN", r"\bremains?\s+(?:unclear|unknown|underexplored|to\s+be\s+(?:explored|investigated|examined|determined))\b|\bwarrants?\s+further\b"),
        ],
        "note": "Future-work sentences feed the gap view as authors' own statements, quoted verbatim with citation; they are not evidence that nothing exists.",
    },
}

# ------------------------------------------------------------------ test cases (constructed, not corpus text)
spec["test_cases"] = {
    "description": "Constructed sentences (not corpus, dev or benchmark text) that the implementation must reproduce. Each case is a mini-record with an optional title and an abstract; expected values are design_primary, design_confidence and, where given, the full label set. Pipeline turns these into tests/unit/test_study_design.py.",
    "cases": [
        {"id": "T01_rct_explicit", "title": "", "abstract": "We conducted a cluster-randomized controlled trial in 24 schools. Students were randomly assigned to an AI tutor or business-as-usual instruction.", "expected_primary": "randomized_controlled_trial", "expected_confidence": "high"},
        {"id": "T02_future_rct", "title": "", "abstract": "Students reported positive attitudes towards the chatbot in a questionnaire. Future randomized controlled trials are needed to test effects on learning.", "expected_primary": "survey", "expected_confidence": "low", "expected_absent": ["randomized_controlled_trial"]},
        {"id": "T03_random_sample", "title": "", "abstract": "A random sample of 300 students completed an online survey about ChatGPT use.", "expected_primary": "survey", "expected_confidence": "high", "expected_absent": ["randomized_controlled_trial"]},
        {"id": "T04_no_control_group", "title": "", "abstract": "The study had no control group. Students completed a pre-test and a post-test.", "expected_primary": "quasi_experimental", "expected_confidence": "low"},
        {"id": "T05_unlike_previous_rcts", "title": "", "abstract": "Unlike previous randomized controlled trials, this study used a quasi-experimental design with intact classes.", "expected_primary": "quasi_experimental", "expected_confidence": "high", "expected_absent": ["randomized_controlled_trial"]},
        {"id": "T06_review_of_rcts", "title": "", "abstract": "This systematic review followed PRISMA. Of the 40 included studies, 12 were RCTs and 9 used a quasi-experimental design.", "expected_primary": "systematic_review", "expected_confidence": "high", "expected_absent": ["quasi_experimental", "randomized_controlled_trial"]},
        {"id": "T07_meta", "title": "Intelligent tutoring and achievement: a meta-analysis", "abstract": "A random-effects model pooled 107 effect sizes. Heterogeneity was substantial.", "expected_primary": "meta_analysis", "expected_confidence": "high"},
        {"id": "T08_lit_review_in_empirical", "title": "", "abstract": "Based on a review of the literature, we developed a questionnaire. The questionnaire survey was administered to 412 teachers.", "expected_primary": "survey", "expected_confidence": "high", "expected_absent": ["literature_review"]},
        {"id": "T09_framework_guided", "title": "", "abstract": "Guided by the technology acceptance model framework, a cross-sectional survey of 520 students was conducted.", "expected_primary": "survey", "expected_confidence": "high", "expected_absent": ["conceptual_theoretical"]},
        {"id": "T10_position", "title": "", "abstract": "This position paper discusses the opportunities and challenges of large language models for education. We argue that teachers should adapt assessment.", "expected_primary": "position_editorial", "expected_confidence": "high"},
        {"id": "T11_system", "title": "", "abstract": "We propose a transformer model for automated essay scoring. The model outperforms strong baselines with a quadratic weighted kappa of 0.79 on a public dataset.", "expected_primary": "system_evaluation", "expected_confidence": "high", "expected_absent": ["position_editorial"]},
        {"id": "T12_topic_only", "title": "", "abstract": "ChatGPT is changing how students write. Its role in higher education is widely debated.", "expected_primary": "unclassified", "expected_confidence": "unclassified"},
        {"id": "T13_conflict", "title": "", "abstract": "This quasi-experimental study randomly assigned 80 students to two conditions.", "expected_primary": "unclassified", "expected_confidence": "unclassified", "expected_status": "abstained_conflict"},
        {"id": "T14_qual_feedback", "title": "", "abstract": "Students' qualitative feedback on the chatbot was collected through the questionnaire.", "expected_primary": "survey", "expected_confidence": "low", "expected_absent": ["qualitative"]},
        {"id": "T15_scoping", "title": "", "abstract": "This systematic scoping review followed the PRISMA-ScR checklist.", "expected_primary": "scoping_review", "expected_confidence": "high", "expected_absent": ["systematic_review"]},
        {"id": "T16_mixed", "title": "", "abstract": "Using a mixed-methods design, we collected questionnaire data and conducted semi-structured interviews with 18 teachers.", "expected_primary": "mixed_methods", "expected_confidence": "high"},
        {"id": "T17_question_title", "title": "Do we need more randomized controlled trials in AI in education?", "abstract": "This commentary reflects on evidence standards.", "expected_primary": "position_editorial", "expected_confidence": "high", "expected_absent": ["randomized_controlled_trial"]},
        {"id": "T18_case_loose", "title": "", "abstract": "In this case, the use case of the chatbot was limited to case-based learning tasks.", "expected_primary": "unclassified", "expected_confidence": "unclassified"},
        {"id": "T19_one_group", "title": "", "abstract": "A one-group pretest-posttest design was used with 45 pupils.", "expected_primary": "quasi_experimental", "expected_confidence": "low"},
        {"id": "T21_concept_mapping", "title": "", "abstract": "Students built concept maps; a concept mapping study design was used with 60 learners.", "expected_absent": ["scoping_review"]},
        {"id": "T22_enumeration_review", "title": "", "abstract": "Designs such as surveys and case studies dominated the field.", "expected_primary": "unclassified", "expected_confidence": "unclassified"},
        {"id": "T23_sem_survey", "title": "", "abstract": "Data from 350 university students were collected with an online questionnaire and analysed with PLS-SEM.", "expected_primary": "survey", "expected_confidence": "high", "expected_labels_include": ["survey", "observational"]},
        {"id": "T20_negated_rct", "title": "", "abstract": "Random assignment was not possible, so we compared intact classes in a quasi-experimental design.", "expected_primary": "quasi_experimental", "expected_confidence": "high", "expected_absent": ["randomized_controlled_trial"]},
    ],
}

# Inject the constructed ambiguous examples as additional tests where they carry expectations.
for lid, lab in labels.items():
    ex = lab["ambiguous_example"]
    case = {"id": f"AMB_{lid}", "title": "", "abstract": ex["text"]}
    if ex["expected_labels"]:
        case["expected_labels_include"] = ex["expected_labels"]
    else:
        case["expected_primary"] = "unclassified"
    if "expected_confidence" in ex:
        case["expected_confidence"] = ex["expected_confidence"]
    spec["test_cases"]["cases"].append(case)

with open(sys.argv[1], "w", encoding="utf-8") as fh:
    json.dump(spec, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print("wrote", sys.argv[1])
