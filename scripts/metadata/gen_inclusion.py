"""Generate data/metadata/inclusion_criteria.json (Method's spec). Run: python3 gen_inclusion.py OUT_PATH."""
import json
import sys

AI_CI = (r"\bartificial\s+intelligence\b|\bmachine\s+learning\b|\bdeep\s+learning\b|\bintelligent\s+tutoring\b|\bgenerative\s+(?:AI|artificial\s+intelligence)\b"
         r"|\bChatGPT\b|\bGPT-?\d\w*\b|\blarge\s+language\s+models?\b|\bchat-?bots?\b|\bconversational\s+agents?\b|\blearning\s+analytics\b"
         r"|\bautomated\s+(?:essay\s+)?(?:scoring|grading|feedback|assessment)\b|\badaptive\s+learning\s+(?:systems?|platforms?|technolog\w*)\b"
         r"|\bnatural\s+language\s+processing\b|\bneural\s+networks?\b|\beducational\s+data\s+mining\b")
AI_CS = r"\bAI\b|\bA\.I\.|\bGenAI\b|\bLLMs?\b|\bNLP\b|\bAIEd\b|\bAIED\b"
EDU_CI = (r"\beducation(?:al)?\b|\bstudents?\b|\bteachers?\b|\bteaching\b|\bclassrooms?\b|\bschools?\b|\buniversit(?:y|ies)\b|\bcolleges?\b"
          r"|\blearners?\b|\bpupils?\b|\bundergraduates?\b|\bcurricul(?:um|a)\b|\bcourses?\b|\bK-?12\b|\btutor(?:s|ing)?\b|\binstruction(?:al)?\b"
          r"|\bpedagog(?:y|ical)\b|\bacademic\s+(?:integrity|performance|achievement|writing|dishonesty)\b|\bliteracy\b")

spec = {
    "spec": "eduintel/inclusion_criteria",
    "version": "inclusion_criteria v1.0",
    "schema_version": "1.0.0",
    "created": "2026-12-04",
    "owner": "methodology-expert (specification)",
    "implementers": {"before_screening_and_I1_I5": "dataset-expert (pipeline/acquisition/screen.py, dedup.py)", "I5_ai_term_and_I6_if_applied_at_build": "pipeline-engineer"},
    "reviewers": ["research-ethics", "academic-research"],
    "binding_decisions": ["docs/adr/0003-corpus-scope-and-screening.md (window 2015-2026, English, article|review, include_pulled=true, retractions removed before screening, dedup thresholds)"],
    "supersedes": "docs/research-methodology.md §2.4 where it differs: the window is 2015-2026 (not 2010 or 'snapshot year') and I4 admits only types article and review (not book chapters, proceedings, reports or preprints), per ADR-0003.",
    "statement": "These criteria select records for a descriptive research map. They are applied automatically to titles, abstracts and metadata, in a fixed order, by rules, without independent human screeners and without full texts. EDUINTEL is not a systematic review and not PRISMA-compliant (see docs/methodology.md).",
    "evaluation_order": {
        "before_screening": ["I8", "I7", "I1.missing_abstract"],
        "screening": ["I1", "I2", "I3", "I4", "I5", "I6"],
        "first_failing_only": "Each record is counted once, under the first criterion it fails in this order. 'exclusion_reason' stores that criterion's reason key. The flow counts are computed from these fields and never hand-edited.",
        "why_this_order": "Duplicates are merged first so that a work found in both OpenAlex and ERIC is counted once in every later box. Retraction is checked before abstract availability so that every retracted work appears in the retracted box and the Retracted Records panel, whatever else is wrong with it. Screening then runs from the cheapest, least ambiguous metadata checks (abstract length, year, language, type) to the text-based relevance checks (I5, I6), so that the judgement-like criteria are applied only to records that pass every objective one.",
    },
    "not_criteria": {
        "note": "Deliberately NOT used to include or exclude (descriptive map, scoping-review practice; Cochrane Handbook ch. 3 advises that outcomes are rarely eligibility criteria).",
        "items": ["outcomes or whether outcome data are reported", "comparator", "study design (design is a facet, not an eligibility rule)", "direction or tone of findings",
                  "citation count (no citation floor; ADR-0003)", "country or education level (facets)", "open-access status"],
        "source_level_limits_outside_these_criteria": "ERIC records come from the peer-reviewed query (peerreviewed:T, eric-v1); the OpenAlex query requires primary topic T14414 and has_abstract:true. These query limits act before identification and are reported with the search strings, not as exclusion reasons.",
    },
    "criteria": [
        {
            "id": "I1", "name": "Abstract of at least 50 words",
            "rule": "Include if the cleaned abstract has at least 50 whitespace-delimited words (pipeline.acquisition.normalize.word_count). Records with no abstract at all are removed before screening (I1.missing_abstract); records with 1-49 words are excluded at screening.",
            "rationale": "Every NLP layer (dimensions, design cues, sentence roles) reads the abstract; very short abstracts cannot be analysed reliably. This biases the map against venues and document types that publish no or short abstracts.",
            "stage": "screening", "automated": True,
            "threshold": {"min_words": 50, "counting": "len(abstract.split()) on the cleaned abstract"},
            "fields": ["abstract"],
            "exclusion_reason_key": "abstract_under_50_words",
            "pre_screening_component": {"id": "I1.missing_abstract", "rule": "abstract is null or empty after cleaning", "stage": "before screening", "automated": True,
                                         "flow_key": "removed_before_screening.no_abstract",
                                         "rationale": "A record without an abstract cannot be screened on its text; PRISMA 2020 places such losses before screening ('other reasons')."},
            "known_bias": "abstract availability varies by publisher and discipline; OpenAlex abstracts are reconstructed from inverted indexes",
            "applied_in_query": "OpenAlex has_abstract:true (so missing abstracts are rare from OpenAlex)",
        },
        {
            "id": "I2", "name": "Publication year 2015-2026",
            "rule": "Include if publication_year is between 2015 and 2026 inclusive. 2026 is a partial year and is marked as such in every trend.",
            "rationale": "Fixed window decided in ADR-0003. It covers the pre-GenAI decade and the GenAI era (2023 onwards). Pre-2015 classics (e.g. intelligent-tutoring meta-analyses) are cited as context, not counted.",
            "stage": "screening", "automated": True,
            "threshold": {"min_year": 2015, "max_year": 2026, "partial_year": 2026},
            "fields": ["publication_year"],
            "exclusion_reason_key": "outside_window_2015_2026",
            "applied_in_query": "OpenAlex from/to_publication_date; ERIC publicationdateyear:[2015 TO 2026]",
        },
        {
            "id": "I3", "name": "English language",
            "rule": "Include if the source language field is English ('en' for OpenAlex; English for ERIC).",
            "rationale": "The NLP pipeline (NLTK and spaCy en_core_web_sm) is English-only. This is a KNOWN BIAS, contrary to Cochrane advice to avoid language restrictions; it under-represents research published in other languages and is reported as a limitation.",
            "stage": "screening", "automated": True,
            "fields": ["language"],
            "exclusion_reason_key": "non_english",
            "known_bias": "language bias; OpenAlex language detection can be wrong for short or mixed-language texts",
            "applied_in_query": "OpenAlex language:en",
        },
        {
            "id": "I4", "name": "Document type article or review",
            "rule": "Include if the record's type is 'article' or 'review' (OpenAlex type; ERIC publication types mapped by Curator). Everything else (book chapters, proceedings, reports, preprints, errata, editorials typed as such, paratext, datasets) is excluded.",
            "rationale": "ADR-0003 restricts the corpus to journal-type research documents. Commentaries and position papers typed as 'article' remain in the corpus and are labelled by the design classifier, not excluded here.",
            "stage": "screening", "automated": True,
            "fields": ["type"],
            "allowed_values": ["article", "review"],
            "exclusion_reason_key": "document_type_not_article_or_review",
            "known_bias": "excludes conference papers, which carry much computing-side AIED work, and grey literature such as policy reports",
            "applied_in_query": "OpenAlex type:article|review",
        },
        {
            "id": "I5", "name": "About education and about AI",
            "rule": "Include if (a) the record is about education AND (b) at least one AI term occurs in the title or abstract. (a) is satisfied by OpenAlex primary topic T14414 'Artificial Intelligence in Education' or membership of ERIC (an education index), otherwise by at least one education term in the title or abstract. (b) is always checked on the text with ai_terms, because the ERIC query matches any field, including descriptors.",
            "rationale": "The map covers AI in education. Records that match the search only through keywords, descriptors or references are not about the topic in their own words.",
            "stage": "screening", "automated": True,
            "fields": ["title", "abstract", "openalex_primary_topic", "source"],
            "terms": {
                "ai_terms": [{"regex": AI_CI, "flags": "i"}, {"regex": AI_CS, "flags": ""}],
                "education_terms": [{"regex": EDU_CI, "flags": "i"}],
                "note": "Regexes are Python re / ECMAScript compatible. 'learning' alone is not an education term (it matches 'machine learning'). Lists align with the AI block in docs/research-methodology.md §2.3; if Scholar's data/metadata/queries.json or taxonomy.json defines a newer AI block, raise it with Method before changing these lists, and bump the version.",
            },
            "exclusion_reason_keys": {"education_fails": "not_about_education", "ai_term_missing": "no_ai_term_in_title_or_abstract"},
        },
        {
            "id": "I6", "name": "AI is central, not mentioned in passing",
            "rule": "Include if an AI term occurs in the title, OR at least tau = 2 non-overlapping AI-term matches occur in the abstract (run both ai_terms regexes, then merge overlapping spans so that 'generative AI' counts once, not twice). A record with exactly one abstract match and none in the title is excluded and flagged 'borderline' for the human audit sample.",
            "rationale": "Phrases such as 'in the age of AI' in an abstract about something else would otherwise inflate every count. tau = 2 is an untuned default from docs/research-methodology.md §2.4; it must be checked on an audit sample before it is called validated.",
            "stage": "screening", "automated": True,
            "threshold": {"tau_abstract_mentions": 2, "title_match_passes": True, "status": "untuned default"},
            "fields": ["title", "abstract"],
            "uses_terms_of": "I5.ai_terms",
            "exclusion_reason_key": "ai_in_passing_below_threshold",
            "borderline_flag": "screening_borderline = true for records with exactly one abstract AI match (excluded) and for records that pass only through the title with zero abstract matches (included)",
            "audit": "A random sample of I5/I6 exclusions and borderline inclusions (at least 50 records or all, if fewer; fixed seed) is read by a person and the false-exclusion rate is published on the methodology page. Until then I6 is reported as an unaudited rule.",
            "applied_in_query": "OpenAlex oa-core-v1 already requires an AI term in the title (title.search), so OpenAlex records pass I6 by construction; the criterion matters for ERIC records.",
        },
        {
            "id": "I7", "name": "Not retracted",
            "rule": "Remove before screening every record with is_retracted = true (OpenAlex, queried with include_pulled=true). Count them in the flow and list them by title and DOI in the Retracted Records panel ('retracted per OpenAlex at snapshot').",
            "rationale": "Retracted work must not be counted as evidence; it can still be highly cited (Wang & Fan 2025, doi:10.1057/s41599-025-04787-y, retracted, 806 OpenAlex citations on 2026-12-03, docs/research-methodology.md §2.4). Without include_pulled=true OpenAlex hides pulled works and they cannot be counted (ADR-0003).",
            "stage": "before screening", "automated": True,
            "fields": ["is_retracted"],
            "flow_key": "removed_before_screening.retracted",
            "known_limit": "ERIC has no retraction field; an ERIC-only record is checked only if it merges with an OpenAlex record. Retraction status is as of the snapshot date.",
        },
        {
            "id": "I8", "name": "Not a duplicate",
            "rule": "Merge duplicates before screening (ADR-0003): (a) equal normalised DOI -> merge; (b) otherwise normalised-title similarity >= 0.95 and |year difference| <= 1 -> merge; (c) 0.90-0.95 -> logged for manual review, not merged; (d) two different DOIs are never merged. One canonical record is kept with all source ids.",
            "rationale": "Duplicates inflate every count ('N records mention X'); wrong merges silently delete a study, hence the conservative thresholds and the review log.",
            "stage": "before screening", "automated": True,
            "fields": ["doi", "title", "publication_year"],
            "threshold": {"title_similarity_merge": 0.95, "title_similarity_review": [0.90, 0.95], "max_year_gap": 1, "status": "untested defaults until checked on >= 100 labelled pairs (ADR-0003)"},
            "flow_keys": ["removed_before_screening.duplicates_doi", "removed_before_screening.duplicates_title"],
            "log": "data/metadata/dedup_log.json (merge rows must equal duplicates_doi + duplicates_title)",
        },
    ],
    "implementation_status_observed": {
        "observed_on": "2026-12-04",
        "source": "pipeline/acquisition/screen.py (dataset-expert, in progress) and data/metadata/flow_counts.json (snapshot 2026-12-04), read-only",
        "observations": [
            "I8, I7, I1.missing_abstract, I1, I2, I3 and I4 are implemented in this order, with the reason keys used above.",
            "I5(a) education is implemented through the OpenAlex topic list and ERIC membership (reason key not_about_education).",
            "I5(b) AI term in title/abstract and I6 AI centrality are NOT implemented in screen.py as observed. OpenAlex records satisfy both through the title.search query; ERIC records (eric-v1 searches all fields) are not checked. Owner decision needed: Curator adds them to screen.py, or Pipeline applies them at build and the flow shows them as screening exclusions.",
        ],
    },
    "test_fixtures": {
        "note": "Constructed descriptions for tests/unit (one pass, one fail, one borderline per text criterion). Not corpus text.",
        "I1": {"pass": "abstract of 50 words", "fail": "abstract of 49 words", "borderline": "abstract of exactly 50 words including hyphenated tokens"},
        "I5": {"pass": "ERIC record: 'Teachers used ChatGPT to draft feedback...'", "fail": "ERIC record whose only AI term is in the descriptors", "borderline": "'AI' only as part of 'AIDS' (must not match: case-sensitive word boundary)"},
        "I6": {"pass": "title contains 'artificial intelligence'", "fail": "abstract mentions 'in the age of AI' once; title has no AI term", "borderline": "abstract mentions 'chatbot' once and 'LLM' once (2 matches -> pass)"},
    },
}

with open(sys.argv[1], "w", encoding="utf-8") as fh:
    json.dump(spec, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print("wrote", sys.argv[1])
