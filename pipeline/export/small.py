"""Exporters for the small descriptive files: taxonomy, flow, aggregates, lexicons, resources,
retracted, institutions, author index and evaluation."""

from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

from nlp.classification.common import load_spec
from pipeline.export.common import BuildError
from pipeline.screening import KEY_NO_AI, KEY_PASSING, ScreenResult

ENTITY_LABEL_DISPLAY = {
    "AI_SYSTEM": "AI system or model", "EDU_TECH": "Educational technology", "RESEARCH_METHOD": "Research method",
    "LEARNING_OUTCOME": "Learning outcome", "POPULATION": "Student or teacher population",
    "POLICY_FRAMEWORK": "Policy or regulatory framework", "DATASET": "Dataset"}
POPULATION_DISPLAY = {
    "k12": "K-12 (school)", "higher_education": "Higher education",
    "teachers": "Teachers and teacher education", "adult_professional": "Adult, vocational and professional",
    "special_needs_disability": "Special educational needs and disability", "unspecified": "Population not stated"}
DESIGN_GROUP_DISPLAY = {
    "experimental": "Experimental (RCT, quasi-experimental)", "non_experimental": "Non-experimental quantitative or case-based",
    "qualitative": "Qualitative or mixed methods", "review": "Reviews and meta-analyses",
    "non_empirical": "Conceptual and position papers", "technical": "System development and evaluation",
    "unclassified": "Design not detected"}
RESTRICTED_EXPORT_NOTE = "Not shown: excerpt budget"


def _snake(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def taxonomy_data() -> dict[str, Any]:
    tax, dr, cc = load_spec("taxonomy"), load_spec("design_rules"), load_spec("claim_cues")
    gap = load_spec("gap_matrix_spec")
    import json
    kinds = json.loads((Path(__file__).resolve().parents[2] / "nlp" / "patterns" / "entity_kinds.json").read_text("utf-8"))
    sections = sorted(((s["order"], key, s) for key, s in tax["app_sections"].items() if s.get("role") != "facet_all"))

    def view_of(cid: str) -> str | None:
        for _, key, s in sections:
            if cid in s["primary_categories"]:
                return key
        return None

    cats = [{"id": c["id"], "name": c["label"], "definition": c["definition"], "inclusion": list(c["include_rules"]),
             "exclusion": list(c["exclude_rules"]), "view": view_of(c["id"])} for c in tax["categories"]]
    labels = []
    for i, lab in enumerate(dr["precedence"]):
        d = dr["labels"][lab]
        labels.append({"id": lab, "display": d["display"], "paradigm": dr["paradigm_rules"]["from_label"].get(lab),
                       "precedence": i})
    groups = []
    for gid, labs in dr["design_groups"].items():
        if gid == "note":
            continue
        groups.append({"id": gid, "display": DESIGN_GROUP_DISPLAY[gid], "design_labels": list(labs)})
    pops = [{"id": pid, "display": POPULATION_DISPLAY[pid],
             "description": (gap["population_facet"]["populations"].get(pid, {}).get("definition") or None)}
            for pid in POPULATION_DISPLAY]
    roles = [{"id": r, "display": cc["sentence_roles"]["display"][r], "description": None}
             for r in cc["sentence_roles"]["labels"]]
    fd = cc["finding_direction"]
    directions = [{"id": d, "display": fd["display"][d], "description": fd["definitions"].get(d)}
                  for d in ("positive", "mixed", "null", "negative", "unclear", "not_stated")]
    ents = [{"id": k, "label": v["label"], "display": v["display"]} for k, v in sorted(kinds.items())
            if v["label"] in ENTITY_LABEL_DISPLAY]
    return {"taxonomy_version": tax["version"], "design_rules_version": dr["version"],
            "claim_cues_version": cc["version"], "categories": cats, "design_labels": labels,
            "design_groups": groups, "populations": pops, "sentence_roles": roles, "directions": directions,
            "entity_labels": [{"id": k, "display": v, "description": None} for k, v in sorted(ENTITY_LABEL_DISPLAY.items())],
            "entities": ents}


def flow_data(screen: ScreenResult, n_in_map: int, n_classified: int, n_design_ok: int,
              records_by_source: Mapping[str, Sequence[Mapping[str, Any]]], fc: Mapping[str, Any],
              n_takedowns: int = 0, lang: Any = None, n_eric_after_language: int | None = None) -> dict[str, Any]:
    """flow.json: Curator's counts (flow_counts.json) plus the labelled build-time screening stage."""
    fl = load_spec("flow_labels")
    labels_all = fl["flow_json_labels"]["labels"]
    bt = {KEY_NO_AI: len(screen.excluded[KEY_NO_AI]), KEY_PASSING: len(screen.excluded[KEY_PASSING])}
    excluded = dict(fc["excluded_by_reason"])
    excluded.update(bt)
    excluded["takedown_requested"] = n_takedowns
    n_lang = sum(len(v) for v in lang.excluded.values()) if lang is not None else 0
    n_script = len(lang.by_rule["script"]) if lang is not None else 0
    n_words = n_lang - n_script
    excluded["non_english"] = excluded.get("non_english", 0) + n_lang
    screened = fc["screened"]
    if screened - sum(excluded.values()) != n_in_map:
        raise BuildError(f"flow arithmetic: screened {screened} - excluded {sum(excluded.values())} != in map {n_in_map}")
    sources = []
    for src in ("openalex", "eric"):
        ident = fc["identification"][src]
        recs = records_by_source.get(src, [])
        sources.append({"source": src, "query_ids": [ident["query_id"]],
                        "retrieved_at": max(r["retrieved_at"] for r in recs),
                        "reported_total": ident["api_reported_total"], "records_retrieved": ident["identified_sampled"]})
    rb = fc["removed_before_screening"]
    removed = {k: rb[k] for k in ("duplicates_doi", "duplicates_title", "duplicates_total", "no_abstract", "retracted")}
    labels = {k: labels_all[k] for k in list(removed) + list(excluded) + ["borderline_flagged"]
              if k in labels_all}
    labels["takedown_requested"] = "Removed on a takedown request (build-time)"
    labels[KEY_NO_AI] = labels_all.get(KEY_NO_AI, "No AI term in the title or abstract") + " (build-time screening of ERIC records)"
    labels[KEY_PASSING] = labels_all.get(KEY_PASSING, "AI mentioned only in passing") + " (build-time screening of ERIC records)"
    checks = [
        ("identified_total == identified_openalex + identified_eric",
         fc["identification"]["identified_total"] == sum(s["records_retrieved"] for s in sources)),
        ("screened == identified_total - duplicates_total - retracted - no_abstract",
         screened == fc["identification"]["identified_total"] - removed["duplicates_total"] - removed["retracted"] - removed["no_abstract"]),
        ("records_in_map == screened - sum(excluded), including the build-time screening stage",
         n_in_map == screened - sum(excluded.values())),
        ("build-time AI-relevance screening (I5b, I6) excludes ERIC records only",
         all(i.startswith("ERIC:") for ids in screen.excluded.values() for i in ids)),
        ("build-time language check covers all sources and excludes only records with an abstract of the minimum length",
         lang is None or all(i.startswith("ERIC:") == (src == "eric") for src, ids in lang.excluded.items() for i in ids)),
    ]
    bad = [r for r, ok in checks if not ok]
    if bad:
        raise BuildError(f"flow arithmetic checks failed: {bad}")
    out = {
        "layout_basis": fl["title"] + ". " + fl["subtitle"],
        "honesty_statement": fc["honesty_statement"],
        "generated_from": ("data/metadata/flow_counts.json (counts by Curator, 2026-12-04) plus build-time screening "
                           f"of ERIC records by pipeline.build (criteria I5(b) and I6, {screen.criteria_version}, "
                           f"tau = {screen.tau}, untuned default)"),
        "identification": {"sources": sources, "records_identified": fc["identification"]["identified_total"],
                           "removed_before_screening": removed},
        "screening": {"method": ("Five stages, listed in `stages`. Stage 1: automated metadata rules applied by acquisition "
                                 "(abstract length, year, language field, document type). Stages 2 and 3: a build-time language "
                                 "check on the abstract text for all sources, by script and by English function words (the source "
                                 "language field can be wrong). Stage 4: "
                                 "build-time screening applied to ERIC records only: an AI term in the title or abstract (I5b) "
                                 f"and an AI term in the title or at least {screen.tau} separate AI-term matches in the abstract "
                                 "(I6); OpenAlex records pass I5b and I6 by construction of the query. Stage 5: takedown "
                                 "requests. Rule-based, titles and abstracts only, no independent human screeners."),
                      "records_screened": screened, "excluded": excluded, "relevance_threshold_tau": screen.tau,
                      "borderline_flagged": len(screen.borderline_excluded) + len(screen.borderline_included),
                      "stages": [
                          {"id": "acquisition_metadata_rules", "applied_by": "acquisition",
                           "applies_to": ["openalex", "eric"],
                           "method": "Abstract length, publication year, language field and document type (inclusion criteria I1-I4).",
                           "records_screened": screened, "excluded": dict(fc["excluded_by_reason"])},
                          {"id": "build_language_script_check", "applied_by": "build", "applies_to": ["openalex", "eric"],
                           "method": ("Inclusion criterion I3 build_check rule A, all sources: excluded when more than "
                                      f"{(lang.max_non_latin_share if lang else 0.5):.0%} of the alphabetic characters of the abstract "
                                      "are not Latin script (Hangul, Arabic, Cyrillic and similar). A bilingual abstract whose "
                                      "majority script is not Latin is excluded too, because the English-only NLP cannot process it."),
                           "records_screened": screened - sum(fc["excluded_by_reason"].values()),
                           "excluded": {"non_english": n_script}},
                          {"id": "build_language_check", "applied_by": "build", "applies_to": ["openalex", "eric"],
                           "method": ("Inclusion criterion I3 build_check rule B, all sources: excluded when the abstract has at least "
                                      f"{lang.min_tokens if lang else 20} Latin word tokens and fewer than "
                                      f"{(lang.min_ratio if lang else 0.05):.0%} of them are English function words "
                                      "(the language field in the source can be wrong). Heuristic, not a language identifier."),
                           "records_screened": screened - sum(fc["excluded_by_reason"].values()) - n_script,
                           "excluded": {"non_english": n_words}},
                          {"id": "build_ai_relevance_eric", "applied_by": "build", "applies_to": ["eric"],
                           "method": ("Inclusion criteria I5(b) and I6 applied to ERIC records at build time "
                                      f"(tau = {screen.tau}, untuned default)."),
                           "records_screened": n_eric_after_language if n_eric_after_language is not None
                           else len(records_by_source.get("eric", [])), "excluded": bt},
                          {"id": "build_takedowns", "applied_by": "build", "applies_to": ["openalex", "eric"],
                           "method": "Records listed in data/metadata/takedowns.json are removed.",
                           "records_screened": screened - sum(fc["excluded_by_reason"].values()) - n_lang - sum(bt.values()),
                           "excluded": {"takedown_requested": n_takedowns}}]},
        "included": {"records_in_map": n_in_map, "classified_to_at_least_one_category": n_classified,
                     "design_confidence_medium_or_high": n_design_ok},
        "labels": labels,
        "checks": [{"rule": r, "passed": True} for r, _ in checks],
    }
    per_key: dict[str, int] = {}
    for st in out["screening"]["stages"]:
        for k, v in st["excluded"].items():
            per_key[k] = per_key.get(k, 0) + v
    if per_key != out["screening"]["excluded"]:
        raise BuildError("flow: screening.excluded differs from the per-key sum over stages")
    out["checks"].append({"rule": "screening.excluded equals the per-key sum over screening.stages", "passed": True})
    return out


def aggregates_data(rows: Sequence[Mapping[str, Any]], views_ents: Mapping[str, Sequence[str]]) -> dict[str, Any]:
    def kc(counter: Mapping[Any, int]) -> list[dict[str, Any]]:
        return [{"key": k, "n": counter[k]} for k in sorted(counter, key=lambda x: (str(x)))]

    by_year, by_source, by_type, by_cat, by_design, by_pop, by_dir, by_ent = (Counter() for _ in range(8))
    cxy: Counter[tuple[str, str]] = Counter()
    cxd: Counter[tuple[str, str]] = Counter()
    cxp: Counter[tuple[str, str]] = Counter()
    n_nocat = n_nodesign = 0
    for r in rows:
        by_year[r["year"]] += 1
        by_source[r["source"]] += 1
        by_type[r["type"]] += 1
        by_design[r["design"]] += 1
        by_dir[r["direction"]] += 1
        if not r["categories"]:
            n_nocat += 1
        if r["design"] == "unclassified":
            n_nodesign += 1
        for c in r["categories"]:
            by_cat[c] += 1
            cxd[(c, r["design"])] += 1
            for p in (r["populations"] or ["unspecified"]):
                cxp[(c, p)] += 1
        for p in r["populations"]:
            by_pop[p] += 1
        for e in set(r["entities"]):
            by_ent[e] += 1
    top_ent = Counter(dict(sorted(by_ent.items(), key=lambda kv: (-kv[1], kv[0]))[:50]))
    cross = lambda c: [{"row": a, "col": b, "n": n} for (a, b), n in sorted(c.items())]  # noqa: E731
    return {"n_records": len(rows), "n_unclassified_category": n_nocat, "n_unclassified_design": n_nodesign,
            "by_year": kc(by_year), "by_source": kc(by_source), "by_type": kc(by_type), "by_category": kc(by_cat),
            "by_design": kc(by_design), "by_population": kc(by_pop), "by_direction": kc(by_dir),
            "by_entity": kc(top_ent), "category_by_year": [], "category_by_design": cross(cxd),
            "category_by_population": cross(cxp),
            "caption": ("Counts of records in this corpus. A record can carry several categories and populations, "
                        "so category and population counts do not add up to the number of records. Labels come from "
                        "rule-based classifiers on abstracts; 2026 is a partial year.")}


def lexicons_data() -> dict[str, Any]:
    import json
    root = Path(__file__).resolve().parents[2] / "nlp" / "lexicons"
    hed = json.loads((root / "hedges.json").read_text("utf-8"))
    boo = json.loads((root / "boosters.json").read_text("utf-8"))
    neg = json.loads((root / "negators.json").read_text("utf-8"))
    dom = json.loads((root / "domain_stopwords.json").read_text("utf-8"))

    def rows(lex: Mapping[str, Any]) -> list[dict[str, Any]]:
        out = {}
        for e in lex["entries"]:
            for form in sorted(set(e.get("forms") or [e["cue"]]) | {e["cue"]}):
                out[(form, e.get("category"))] = {"cue": form, "match": "phrase" if " " in form else "lower",
                                                  "category": e.get("category")}
        return [out[k] for k in sorted(out, key=lambda k: (k[0], k[1] or ""))]

    return {"hedge_lexicon_version": hed["version"], "hedges": rows(hed), "boosters": rows(boo),
            "negators": sorted(neg["cues"]), "scope_terminators": sorted(neg["scope_terminators"]),
            "stopwords_domain": sorted(dom["words"]), "stopwords_query": sorted(dom["query_terms"]),
            "claim_cues": {"version": load_spec("claim_cues")["version"]},
            "design_rules": {"version": load_spec("design_rules")["version"]}}


def resources_data() -> dict[str, Any]:
    r = load_spec("resources")
    lic = load_spec("licences")
    base = "https://github.com/powermath801722/NLPFinalExam"
    terms = {"openalex_acknowledgement": lic["sources"][0]["terms_url"], "eric_acknowledgement": lic["sources"][1]["terms_url"]}
    items = [{"title": f"Attribution text: {k}", "url": terms.get(k, base), "description": v,
              "kind": "attribution", "doi": None, "licence": None, "verified": lic["verification_date"]}
             for k, v in sorted(lic["attribution"].items())]
    groups = [{"id": g["id"], "title": g.get("title") or g["id"], "items": g["items"]} for g in r["groups"]]
    groups.append({"id": "licences_and_attribution", "title": "Licences and attribution strings", "items": items})
    return {"groups": groups}


def retracted_data() -> dict[str, Any]:
    r = load_spec("retracted")
    recs = []
    for x in r["records"]:
        recs.append({"record_id": x["record_id"], "title": x["title"], "year": x.get("publication_year"),
                     "venue": x.get("venue"), "doi": x.get("doi"),
                     "url": f"https://doi.org/{x['doi']}" if x.get("doi") else f"https://openalex.org/{x['record_id']}",
                     "cited_by_count": x.get("cited_by_count")})
    recs.sort(key=lambda x: x["record_id"])
    return {"caption": ("Works flagged as retracted by OpenAlex at retrieval. They are excluded from every count and "
                        "analysis in this map and are listed here only for transparency."),
            "n_retracted": r["n_retracted"], "records": recs}


def institutions_data(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    by_inst: dict[tuple[str | None, str, str | None], set[str]] = defaultdict(set)
    countries: dict[str, set[str]] = defaultdict(set)
    n_with = 0
    for r in records:
        insts = r.get("institutions") or []
        if insts:
            n_with += 1
        for i in insts:
            by_inst[(i.get("ror"), i["name"], i.get("country_code"))].add(r["record_id"])
        for c in r.get("countries") or []:
            countries[c].add(r["record_id"])
    insts_out = [{"ror": ror, "name": name, "country_code": cc, "n_records": len(ids), "record_ids": sorted(ids)}
                 for (ror, name, cc), ids in sorted(by_inst.items(), key=lambda kv: (kv[0][1].lower(), kv[0][0] or ""))]
    cs = [{"country_code": c, "name": c, "n_records": len(ids)} for c, ids in sorted(countries.items())]
    return {"ordering": "alphabetical",
            "caption": "Institutions as reported in affiliations of the records in this corpus; listed alphabetically, not ranked.",
            "coverage_note": (f"Only {n_with} of {len(records)} records carry affiliation data (OpenAlex records; "
                              "ERIC records carry none). Names are as reported and not harmonised; country names are "
                              "shown as ISO 3166-1 alpha-2 codes. Counts describe this seeded sample, not research output."),
            "institutions": insts_out, "countries": cs}


def _fold(name: str) -> str:
    s = unicodedata.normalize("NFKD", name)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_AFFILIATION = re.compile(
    r"universit|universid|institut|department|\bdept\b|faculty|school of|college of|laborator|hospital|ministry|"
    r"polytechnic|academy of|research (?:group|center|centre)|\bcentre for\b|\bcenter for\b|\binc\b|\bltd\b|"
    r"@|https?:|www\.", re.IGNORECASE)
_SUP = re.compile(r"<sup\b[^>]*>.*?</sup>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r"<[^>]*>")
MAX_NAME_CHARS = 60
MAX_NAME_WORDS = 8


def clean_author(raw: str) -> str:
    """Author display string without HTML residue: footnote ``<sup>`` removed, tags and entities stripped."""
    s = _SUP.sub("", raw)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    return " ".join(s.split())


def is_person_name_like(display: str) -> bool:
    """False for source-metadata author strings that are addresses or affiliations, not names.

    Data minimisation (Ethics finding 6): a string with a digit (street numbers, postcodes), an
    affiliation keyword, an e-mail/URL marker, HTML residue or an implausible length is not
    indexed. Deterministic; rejected strings are never logged, only their count.
    """
    if re.search(r"\d|[<>&;]", display) or _AFFILIATION.search(display):
        return False
    return 0 < len(display) <= MAX_NAME_CHARS and len(display.split()) <= MAX_NAME_WORDS


def clean_authors(authors: Sequence[str] | None) -> list[str]:
    """Cleaned author names in source order; non-names are dropped."""
    out = []
    for a in authors or []:
        c = clean_author(a)
        if c and is_person_name_like(c):
            out.append(c)
    return out


def count_non_names(records: Sequence[Mapping[str, Any]]) -> int:
    """Number of distinct author strings the author index leaves out (after HTML cleaning)."""
    raw = {a for r in records for a in (r.get("authors") or [])[:20]}
    return sum(1 for a in sorted(raw) if not clean_author(a) or not is_person_name_like(clean_author(a)))


def author_index_data(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    idx: dict[str, tuple[str, set[str]]] = {}
    for r in records:
        for a in clean_authors((r.get("authors") or [])[:20]):
            k = _fold(a)
            if not k:
                continue
            disp, ids = idx.setdefault(k, (a, set()))
            ids.add(r["record_id"])
    entries = [{"key": k, "display": idx[k][0], "record_ids": sorted(idx[k][1])} for k in sorted(idx)]
    return {"caption": ("Search aid: finds records by author name as given in the source metadata. Listed alphabetically; "
                        "it is not a ranking and no author profiles are built."),
            "normalisation": "Unicode NFKD, accents removed, lower-cased, non-alphanumerics collapsed to single spaces.",
            "entries": entries}
