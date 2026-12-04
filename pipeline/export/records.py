"""Records index and shards, plus the per-record rows used by the corpus-level analyses.

Licensing (Ethics hard rules, ``data/metadata/licences.json``): the open tier shows the full
abstract; the restricted tier shows a whole-sentence excerpt of at most 100 whitespace-delimited
words, ``is_excerpt`` true, with attribution and a source link. Every offset, cue, entity,
claim and quoted sentence that is exported for a restricted record is rebased onto the excerpt
or dropped when it is not fully inside it, so no restricted text beyond the excerpt reaches
``site/``.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Callable, Mapping, Sequence

from nlp.advanced.gaps import future_work_named_designs, gap_design_group
from nlp.classification.common import load_spec
from typing import Collection

from pipeline.export.common import (Display, RESTRICTED_WORD_BUDGET, build_excerpt, full_display)

LICENCE_LABELS = {"cc-by": "CC BY", "cc0": "CC0", "public-domain": "Public domain"}
PRIORITY = {"finding": 1, "future_work": 2, "limitation": 3, "objective": 4, "interpretation": 5,
            "recommendation": 5, "method": 6, "background": 7}
MAX_CUES = 150
MAX_ENTITY_ROWS = 120
_SNAKE_RX = re.compile(r"[^a-z0-9]+")
CAPTIONS = {
    "tone": ("Sentence tone is VADER lexicon sentiment (NLTK), an exploratory measure of wording. "
             "It does not show whether an intervention works."),
    "claims": ("Subject-verb-object relations are extracted by spaCy dependency patterns from the abstract; "
               "they describe wording, not causal effects, and have not been validated on this corpus."),
    "design": ("Design labels, sentence roles and cues come from the EDUINTEL rule-based classifiers applied to "
               "the abstract. They are not the authors' own labels and are not a quality rating."),
}


def snake(text: str, fallback: str = "x") -> str:
    s = _SNAKE_RX.sub("_", text.lower()).strip("_")
    return s or fallback


def source_url(rec: Mapping[str, Any]) -> str:
    """DOI link, else the source landing page, else the OpenAlex / ERIC record page."""
    if rec.get("doi"):
        return f"https://doi.org/{rec['doi']}"
    if rec.get("landing_url"):
        return rec["landing_url"]
    if rec["source"] == "openalex":
        return f"https://openalex.org/{rec['source_id']}"
    return f"https://eric.ed.gov/?id={rec['source_id']}"


def attribution(rec: Mapping[str, Any], tier: str, lic: Mapping[str, Any]) -> str:
    a = lic["attribution"]
    ack = a["openalex_acknowledgement"] if rec["source"] == "openalex" else a["eric_acknowledgement"]
    if tier == "open":
        label = LICENCE_LABELS.get((rec.get("license") or "").lower(), rec.get("license") or "not stated")
        return f"(c) the authors or publisher; licence reported by the source: {label}. {ack}"
    return ("(c) the authors or publisher. Shown as an excerpt (not the full abstract) for scholarly analysis; "
            f"see the source for terms. {ack}")


MAX_TITLE_OFFSET_CHARS = 60


def title_sentences(rec: Mapping[str, Any], sentences: Sequence[Sequence[int]]) -> list[int]:
    """Sentences covering the record's own title when the abstract opens with it (else empty).

    The title is shown with every record anyway, so including that opening text in the excerpt
    adds no exposure; it still counts toward the 100-word budget.
    """
    title = (rec.get("title") or "").split()
    abstract = rec.get("abstract") or ""
    if not title:
        return []
    m = re.search(r"\s+".join(re.escape(w) for w in title), abstract, re.IGNORECASE)
    if m is None or m.start() > MAX_TITLE_OFFSET_CHARS:
        return []
    return [i for i, (s, e) in enumerate(sentences) if s < m.end() and e > m.start()]


def citation(rec: Mapping[str, Any], authors: Sequence[str]) -> str:
    """Short citation: first author's surname (``et al.`` if more than one), year, title.

    Deterministic; the surname is the last whitespace-separated token of the first listed author.
    Bibliographic metadata only (no profiling).
    """
    year = rec.get("publication_year")
    title = " ".join((rec.get("title") or "").split())
    who = ""
    if authors:
        who = authors[0].split()[-1] + (" et al." if len(authors) > 1 else "")
    head = f"{who} ({year})." if who else f"({year})."
    return f"{head} {title}"


def make_display(b: Mapping[str, Any], shared: Collection[str] = frozenset(), title_rule: bool = True) -> Display | None:
    """Display policy for one record: full text (open tier), excerpt (restricted tier) or None.

    ``shared``: 25-word runs that occur in more than one restricted abstract; an excerpt never shows one.
    """
    rec, out, td = b["rec"], b["out"], b["td"]
    if td is None:
        return None
    sents = out["sentences"]
    if rec.get("abstract_rights_tier") == "open":
        return full_display(rec["abstract"], len(sents))
    claims = b["claims"]["sentences"]
    design_sents = {c["sent"] for c in b["design"]["design_cues"] if c.get("field") == "abstract"}
    design_sents |= {m["sent"] for m in b["ss"]}
    prio = []
    for i in range(len(sents)):
        role = claims[i]["role"] if i < len(claims) else "background"
        prio.append(0 if i in design_sents else PRIORITY.get(role, 7))
    return build_excerpt(rec["abstract"], sents, prio, RESTRICTED_WORD_BUDGET, shared=shared,
                         forced=title_sentences(rec, sents) if title_rule else ())


def _n_sample(b: Mapping[str, Any]) -> dict[str, Any] | None:
    roles = {s["sent"]: s["role"] for s in b["claims"]["sentences"]} if b["claims"] else {}
    c = [m for m in b["ss"] if m["unit_family"] == "human_participants"
         and roles.get(m["sent"]) in ("method", "finding", "objective")]
    if not c:
        return None
    m = max(c, key=lambda m: (m["value"], -m["start"]))
    return {"value": m["value"], "unit": m.get("unit") or "participants", "start": m["start"], "end": m["end"]}


def build_record_view(b: Mapping[str, Any], lic: Mapping[str, Any], gap_spec: Mapping[str, Any],
                      pops_named: Callable[[str], list[str]],
                      shared: Collection[str] = frozenset()) -> dict[str, Any]:
    """Everything exported for one record: index row parts, shard record, analysis row."""
    rec, out, td, tax, des = b["rec"], b["out"], b["td"], b["tax"], b["design"]
    claims, pops, nl = b["claims"], b["pops"], b["nltk"]
    disp = make_display(b, shared)
    tier = rec.get("abstract_rights_tier") or "restricted"
    rid = rec["record_id"]

    def rb(start: int, end: int) -> tuple[int, int] | None:
        return disp.rebase(start, end) if disp else None

    # ---- sentences and cues
    sent_rows: list[list[Any]] = []
    cues: list[list[Any]] = []
    tone_by_span = {(s["start"], s["end"]): s["tone"]["compound"] for s in (nl["sentences"] if nl else [])}
    dirs = {"positive", "mixed", "null", "negative", "unclear", "not_stated"}

    def cue(kind: str, label: str, sent: int | None, start: int, end: int, rule: str) -> None:
        r = rb(start, end)
        if r is not None and sent is not None:
            cues.append([kind, snake(label), sent, r[0], r[1], re.sub(r"[^A-Za-z0-9_.:-]", "_", rule)])

    if claims:
        for s in claims["sentences"]:
            r = rb(s["start"], s["end"])
            if r is None:
                continue
            d = s["direction"] if s["direction"] in dirs else None
            sent_rows.append([s["sent"], r[0], r[1], s["role"], d, s["verb_class"], bool(s["hedged"]),
                              bool(s["boosted"]), bool(s["negated"]), tone_by_span.get((s["start"], s["end"]))])
            for c in s["role_cues"]:
                cue("role", s["role"], s["sent"], c["start"], c["end"], c["rule"])
            for c in s["hedges"]:
                cue("hedge", c["text"], s["sent"], c["start"], c["end"], "HEDGE")
            for c in s["boosters"]:
                cue("booster", c["text"], s["sent"], c["start"], c["end"], "BOOSTER")
            for c in s["negation_cues"]:
                cue("negation", c["text"], s["sent"], c["start"], c["end"], "NEGATION")
            for c in s["verb_cues"]:
                cue("verb_class", s["verb_class"], s["sent"], c["start"], c["end"], c["rule"])
    for c in des["design_cues"]:
        if c.get("field") == "abstract":
            cue("design", c["label"], c["sent"], c["start"], c["end"], c["rule"])
    for cat in tax["categories"]:
        for c in cat["cues"]:
            if c["zone"] == "abstract":
                cue("category", cat["id"], c["sent"], c["start"], c["end"], c.get("rule") or "TAXONOMY")
    for p in pops["populations"]:
        for c in p["cues"]:
            if c["zone"] == "abstract":
                cue("population", p["id"], c["sent"], c["start"], c["end"], c["rule"])
    for m in b["ss"]:
        if m["unit_family"] == "human_participants":
            cue("sample_size", m.get("unit") or "participants", m["sent"], m["start"], m["end"], m["rule"])
    if claims:
        for s in claims["sentences"]:
            if s["role"] == "limitation":
                cue("limitation", "limitation", s["sent"], s["start"], s["end"], "ROLE_LIMITATION")
    # total order over all six fields: the cut at MAX_CUES never depends on set iteration order
    cues = sorted({tuple(c) for c in cues}, key=lambda c: (c[3], c[4], c[0], c[1], c[2], c[5]))[:MAX_CUES]
    cues = [list(c) for c in cues]

    # ---- entities
    ent_rows = []
    for e in out["ents"]:
        if e["label"] == "PERSON" or (e["label"] == "ORG" and e.get("kind") == "other_org"):
            continue
        r = rb(e["start"], e["end"])
        if r is not None:
            ent_rows.append([r[0], r[1], e["label"], e["id"], e["source"]])
    ent_rows = ent_rows[:MAX_ENTITY_ROWS]

    # ---- claims (quotes must appear in the displayed text)
    shown = disp.text if disp else ""
    claim_rows = []
    for c in out["claims"]:
        if disp is None or c["sent"] not in disp.kept_sentences:
            continue
        if disp.is_excerpt and not (c["subj"] in shown and c["obj"] in shown):
            continue
        claim_rows.append({k: c[k] for k in ("sent", "subj", "subj_ent", "verb", "obj", "obj_ent", "pattern",
                                             "verb_class", "negated", "hedged", "attributed", "confidence")
                           if k in c})

    sample = _n_sample(b)
    sample_row = None
    if sample:
        r = rb(sample["start"], sample["end"])
        if r is not None and sample["value"] >= 1:
            sample_row = {"n": sample["value"], "unit": sample["unit"], "start": r[0], "end": r[1]}
    nltk_row: dict[str, Any]
    if nl:
        ld, ms, cn = nl["lexical_diversity"], nl["measures"], nl["counts"]
        n_s = max(cn["n_sentences"], 1)
        nltk_row = {"n_tokens": ld["n_tokens"], "n_types": ld["n_types"], "ttr": ld["ttr"], "mattr": ld["mattr"],
                    "mtld": ld["mtld"], "hedge_rate_per_sent": round(ms["hedging"]["n_cues"] / n_s, 4),
                    "tone": {"n_sents": cn["n_sentences"], "mean": nl["tone"]["mean_compound"],
                             "share_pos": ms["positive_evaluative"]["share"],
                             "share_neg": ms["negative_evaluative"]["share"]}}
    else:
        nltk_row = {"n_tokens": 0, "n_types": 0, "ttr": None, "mattr": None, "mtld": None,
                    "hedge_rate_per_sent": None, "tone": {"n_sents": 0, "mean": None, "share_pos": None, "share_neg": None}}

    abstract_display = None
    if disp:
        abstract_display = {"text": disp.text, "is_excerpt": disp.is_excerpt, "rights_tier": tier,
                            "attribution": attribution(rec, tier, lic), "source_url": source_url(rec)}
    from pipeline.export.small import is_person_name_like
    authors = [a for a in (rec.get("authors") or []) if is_person_name_like(a)]
    n_authors = len(authors)
    shard_rec = {
        "record_id": rid, "doi": rec.get("doi"), "authors": authors[:20],
        "authors_truncated": n_authors > 20,
        "source_records": [{"source": rec["source"], "source_id": rec["source_id"], "url": source_url(rec),
                            "query_id": rec["query_id"], "retrieved_at": rec["retrieved_at"]}],
        "n_in_corpus_citations": None, "abstract_display": abstract_display,
        "n_sentences_total": len(out["sentences"]), "sentences": sent_rows, "cues": cues, "entities": ent_rows,
        "concepts": [c["key"] for c in out["concepts"][:15]], "claims": claim_rows,
        "design_labels": sorted(snake(x["label"]) for x in des["design_labels"]),
        "design_paradigm": snake(des["design_paradigm"]) if des.get("design_paradigm") else None,
        "sample_size": sample_row, "nltk": nltk_row, "similar": [],
    }

    # ---- index row parts and analysis row
    crec = claims["record"] if claims else None
    rd = crec["record_direction"] if crec else "not_stated"
    ent_counts = Counter(e["id"] for e in out["ents"] if e["id"] and e["label"] != "PERSON")
    top_ents = [k for k, _ in sorted(ent_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    cats = {c["id"]: c["confidence"] for c in tax["categories"]}
    popc = {p["id"]: p["confidence"] for p in pops["populations"]}
    design = snake(des["design_primary"])
    dconf = des["design_confidence"] if des["design_confidence"] in ("high", "medium", "low") else None
    flags = crec["record_flags"] if crec else []
    ev = None
    fw = []
    if claims and disp:
        for s in claims["sentences"]:
            r = rb(s["start"], s["end"])
            if r is None:
                continue
            text = disp.text[r[0]:r[1]]
            if s["role"] == "future_work":
                fw.append({"sent": s["sent"], "start": r[0], "end": r[1], "text": text,
                           "named_pops": pops_named(rec["abstract"][s["start"]:s["end"]]),
                           "named_designs": future_work_named_designs(
                               rec["abstract"][s["start"]:s["end"]],
                               gap_spec["future_work_harvesting"]["design_cues_in_future_work"])})
            if ev is None and s["role"] == "finding" and s["direction"] == rd and rd in ("positive", "negative", "null") \
                    and s["direction_confidence"] in ("high", "medium"):
                ev = {"sent": s["sent"], "start": r[0], "end": r[1], "text": text,
                      "hedged": bool(s["hedged"]), "negated": bool(s["negated"])}
    row = {"id": rid, "year": rec.get("publication_year"), "title": rec.get("title") or "",
           "text": (rec.get("title") or "") + ". " + (rec.get("abstract") or ""),
           "categories": cats, "design": design, "design_confidence": dconf,
           "design_group": gap_design_group(des["design_group"]) if des["design_group"] else "unclassified",
           "paradigm": des.get("design_paradigm"), "populations": popc, "direction": rd,
           "entities": sorted(ent_counts), "flags": flags, "limitation_present": bool(crec and crec["limitation_sentence_present"]),
           "longitudinal": bool(crec and crec["longitudinal_cue"]),
           "n_value": crec["n_participants_max"] if crec else None, "future_work": fw, "evidence_sentence": ev,
           "restricted": tier != "open", "has_abstract": td is not None,
           "doi": rec.get("doi"), "source_url": source_url(rec), "citation": citation(rec, authors),
           "no_comparison_group_cue": bool(crec and crec["no_comparison_group_cue"]),
           "self_report_only": bool(crec and crec["measure_types"] == ["self_report"]),
           "structured_abstract": bool(crec and crec["structured_abstract"])}
    index_parts = {"categories": [[k, cats[k]] for k in sorted(cats)], "design": design, "design_confidence": dconf,
                   "populations": sorted(popc), "entities": top_ents, "directions": [rd],
                   "has_abstract": td is not None}
    meta = {k: rec.get(k) for k in ("record_id", "title", "publication_year", "venue", "type", "source", "also_in",
                                     "is_oa", "cited_by_count")}
    return {"shard": shard_rec, "row": row, "index": index_parts, "display": disp, "meta": meta}


INDEX_COLUMNS = ["record_id", "title", "year", "sources", "type", "venue_index", "categories", "design",
                 "design_confidence", "populations", "entities", "directions", "has_abstract", "is_open_access",
                 "cited_by_count", "shard"]


def assemble_records(views: Sequence[Mapping[str, Any]], similar: Mapping[str, Sequence[Mapping[str, Any]]],
                     per_shard: int) -> tuple[dict[str, Any], dict[int, dict[str, Any]]]:
    """Index payload and ``{shard_no: payload}``; records are sorted by id, 0-based shard numbers."""
    order = sorted(views, key=lambda v: v["shard"]["record_id"])
    venues = sorted({v["meta"].get("venue") for v in order if v["meta"].get("venue")})
    vidx = {name: i for i, name in enumerate(venues)}
    rows: list[list[Any]] = []
    shards: dict[int, dict[str, Any]] = {}
    for n, v in enumerate(order):
        shard_no = n // per_shard
        m, ix = v["meta"], v["index"]
        sources = sorted({m["source"]} | ({"eric"} if m.get("also_in") else set()))
        rows.append([m["record_id"], m["title"], m["publication_year"], sources, snake(m.get("type") or "article"),
                     vidx.get(m.get("venue")), ix["categories"], ix["design"], ix["design_confidence"],
                     ix["populations"], ix["entities"], ix["directions"], ix["has_abstract"], m.get("is_oa"),
                     m.get("cited_by_count"), shard_no])
        rec = dict(v["shard"])
        rec["similar"] = list(similar.get(rec["record_id"], []))
        shards.setdefault(shard_no, {"shard": shard_no, "captions": CAPTIONS, "columns": {
            "sentences": ["sent", "start", "end", "role", "direction", "verb_class", "hedged", "boosted",
                          "negated", "tone"],
            "cues": ["kind", "label", "sent", "start", "end", "rule"],
            "entities": ["start", "end", "label", "id", "source"]}, "records": []})["records"].append(rec)
    index = {"n_records": len(rows), "records_per_shard": per_shard, "venues": venues,
             "columns": INDEX_COLUMNS, "records": rows}
    return index, shards
