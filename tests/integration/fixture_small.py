"""Builder for a clearly synthetic 20-record snapshot used by the end-to-end build test.

Every title starts with ``SYNTHETIC TEST RECORD``; abstracts are assembled from invented
template sentences. Nothing here is a research record. ERIC records 17-19 are built to be
dropped by build-time screening (no AI term, or one passing mention).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SENTENCES = [
    "Background: Artificial intelligence tools are increasingly used by students in university courses.",
    "This study examined whether an AI tutor changed exam scores in a randomized controlled trial with 120 undergraduate students.",
    "Participants were randomly assigned to the AI tutor condition or a control group.",
    "Results showed that students in the AI tutor group scored significantly higher than the control group (p < .01).",
    "Students reported that the chatbot was helpful for brainstorming and feedback.",
    "We surveyed 300 secondary school teachers about machine learning tools and privacy.",
    "There was no significant difference in student engagement between the two groups.",
    "The findings may suggest that adaptive learning systems can support motivation.",
    "A limitation of this study is the small sample from a single university.",
    "Future research should examine long-term effects in primary school settings.",
    "Teachers should receive training before adopting generative AI in their classrooms.",
    "Semi-structured interviews with 24 teachers were analysed thematically.",
]
AI_TITLES = ["AI tutor and exam scores", "Chatbot feedback in university courses", "Machine learning and teacher privacy",
             "Adaptive learning and motivation", "Generative AI in classrooms"]


def abstract_for(i: int) -> str:
    picks = [SENTENCES[(i + k * 3) % len(SENTENCES)] for k in range(8)]
    seen: list[str] = []
    for s in picks:
        if s not in seen:
            seen.append(s)
    return " ".join(seen)


def make_records() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    recs, abstracts = [], {}
    for i in range(20):
        eric = i >= 10
        rid = f"ERIC:EJ99{i:05d}" if eric else f"W99{i:05d}"
        if i == 17:
            title, text = f"SYNTHETIC TEST RECORD {i}: curriculum planning", " ".join([SENTENCES[11], SENTENCES[8], SENTENCES[2], SENTENCES[6], SENTENCES[9], SENTENCES[0].replace("Artificial intelligence tools", "Digital tools")]) + " Students attended lessons about reading and mathematics in many schools across the district during the year."
        elif i == 18:
            title, text = f"SYNTHETIC TEST RECORD {i}: classroom routines", abstract_for(i).replace("AI", "digital").replace("Artificial intelligence", "Digital").replace("generative digital", "digital").replace("machine learning", "routine") + " More text about reading."
        elif i == 19:
            title, text = f"SYNTHETIC TEST RECORD {i}: reading habits", abstract_for(i).replace("Artificial intelligence", "Digital").replace("AI tutor", "tutor").replace("generative AI", "digital").replace("machine learning", "routine").replace("chatbot", "tablet").replace("adaptive learning systems", "workbooks") + " In the age of AI this matters."
        else:
            title, text = f"SYNTHETIC TEST RECORD {i}: {AI_TITLES[i % 5]}", abstract_for(i)
        restricted = eric or i % 2 == 1
        recs.append({
            "abstract_rights_tier": "restricted" if restricted else "open", "also_in": [], "authors": [f"Synthetic Author {i}"],
            "cited_by_count": None if eric else i, "countries": [] if eric else ["XX"], "doi": None if eric else f"10.9999/synthetic.{i}",
            "institutions": [] if eric else [{"country_code": "XX", "name": f"Synthetic Institute {i % 3}", "ror": None}],
            "is_oa": None if eric else True, "is_retracted": False, "landing_url": None, "language": "en",
            "license": None if restricted else "cc-by", "publication_year": 2018 + i % 9, "query_id": "fixture-v1",
            "record_id": rid, "retrieved_at": "2026-01-01T00:00:00Z", "source": "eric" if eric else "openalex",
            "source_id": rid.split(":")[-1], "title": title, "type": "article", "venue": f"Synthetic Journal {i % 4}",
        })
        abstracts[rid] = {"abstract": text}
    snapshot = {"n_records": len(recs), "records": recs, "schema": "eduintel/snapshot", "schema_version": "1.0.0",
                "snapshot_date": "2026-01-01", "snapshot_id": "fixture"}
    return recs, {"abstracts": abstracts, "schema": "eduintel/abstracts", "schema_version": "1.0.0", "snapshot_date": "2026-01-01"} | {"_snapshot": snapshot}


def flow_counts(n_oa: int, n_eric: int, n_included: int) -> dict[str, Any]:
    return {"excluded_by_reason": {"abstract_under_50_words": 0}, "honesty_statement": "EDUINTEL is not a PRISMA-compliant systematic review. Synthetic test counts.",
            "identification": {"eric": {"api_reported_total": n_eric, "identified_sampled": n_eric, "query_id": "fixture-eric"},
                               "openalex": {"api_reported_total": n_oa, "identified_sampled": n_oa, "query_id": "fixture-oa"},
                               "identified_total": n_oa + n_eric},
            "removed_before_screening": {"after_deduplication": n_oa + n_eric, "duplicates_doi": 0, "duplicates_title": 0,
                                         "duplicates_total": 0, "no_abstract": 0, "retracted": 0},
            "screened": n_included, "included": n_included}


def write_fixture(root: Path) -> tuple[Path, Path]:
    """Write snapshot, abstracts and flow counts under ``root``; return (snapshot, flow_counts)."""
    raw = root / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    recs, ab = make_records()
    snap = ab.pop("_snapshot")
    (raw / "snapshot-2026-01-01.json").write_text(json.dumps(snap), encoding="utf-8")
    (raw / "abstracts-2026-01-01.json").write_text(json.dumps(ab), encoding="utf-8")
    fc = root / "flow_counts.json"
    fc.write_text(json.dumps(flow_counts(10, 10, 20)), encoding="utf-8")
    return raw / "snapshot-2026-01-01.json", fc
