"""Normalise OpenAlex and ERIC API records into the EDUINTEL record schema.

Pure functions; no I/O. The schema is deliberately compact (see ``RECORD_KEYS``).
"""

from __future__ import annotations

import html
import re
from typing import Any

from pipeline.acquisition.dedup import doi_from_eric_url, normalise_doi

OPENALEX_LICENCE_NOTE = (
    "Metadata: OpenAlex, CC0. Abstract reconstructed from abstract_inverted_index; "
    "third-party text (copyright publisher/author): display with attribution and a link, no bulk export."
)
ERIC_LICENCE_NOTE = (
    "Metadata: ERIC (IES), freely available, no explicit open licence found. Abstract: authors/publishers "
    "retain copyright: display with attribution and a link, no bulk export."
)

OPEN_LICENCES = frozenset({"cc0", "cc-by", "public-domain"})  # docs/data-licensing.md §2.4 item 1

_TAG_RE = re.compile(r"</?[A-Za-z][^<>]*>")
_WS_RE = re.compile(r"\s+")


def clean_text(raw: str | None) -> str | None:
    """HTML-unescape, strip markup tags (JATS/HTML) and collapse whitespace; None if empty."""
    if raw is None:
        return None
    text = html.unescape(raw)
    text = _TAG_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text or None


def reconstruct_abstract(inv: dict[str, list[int]] | None) -> str | None:
    """Rebuild an abstract from an OpenAlex ``abstract_inverted_index``.

    Words are ordered by position (ties by word for determinism). Returns None for
    a missing or empty index.
    """
    if not inv:
        return None
    pairs = sorted((pos, word) for word, positions in inv.items() for pos in positions)
    text = " ".join(word for _, word in pairs)
    return clean_text(text)


def short_openalex_id(url_or_id: str | None) -> str | None:
    """``https://openalex.org/W123`` -> ``W123``."""
    if not url_or_id:
        return None
    return url_or_id.rstrip("/").rsplit("/", 1)[-1]


def word_count(text: str | None) -> int:
    """Whitespace-delimited word count (0 for None)."""
    return len(text.split()) if text else 0


def rights_tier(licence: str | None, source: str, abstractor: str | None) -> str:
    """"open" only for a source-reported CC0 / CC BY / public-domain licence on an OpenAlex work; else "restricted".

    ERIC records (including every abstractor "As Provided") and records without a licence are restricted.
    """
    if source != "openalex" or not licence:
        return "restricted"
    return "open" if licence.strip().lower() in OPEN_LICENCES else "restricted"


def normalise_openalex(work: dict[str, Any], *, query_id: str, retrieved_at: str) -> dict[str, Any]:
    """Map one OpenAlex work (``select=`` fields) to the record schema."""
    wid = short_openalex_id(work.get("id"))
    loc = work.get("primary_location") or {}
    src = loc.get("source") or {}
    oa = work.get("open_access") or {}
    authors: list[str] = []
    insts: dict[tuple[str, str], dict[str, Any]] = {}
    countries: set[str] = set()
    for au in work.get("authorships") or []:
        name = (au.get("author") or {}).get("display_name")
        if name:
            authors.append(name)
        for inst in au.get("institutions") or []:
            name_i = inst.get("display_name") or ""
            ror = inst.get("ror") or ""
            if not (name_i or ror):
                continue
            cc = inst.get("country_code")
            insts[(ror, name_i)] = {"name": name_i or None, "ror": ror or None, "country_code": cc}
            if cc:
                countries.add(cc)
        for cc in au.get("countries") or []:
            if cc:
                countries.add(cc)
    topics: list[str] = []
    for t in work.get("topics") or []:
        dn = t.get("display_name")
        if dn and dn not in topics:
            topics.append(dn)
    pt = (work.get("primary_topic") or {}).get("display_name")
    if pt and pt not in topics:
        topics.insert(0, pt)
    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    return {
        "record_id": wid,
        "source": "openalex",
        "source_id": wid,
        "doi": normalise_doi(work.get("doi")),
        "query_id": query_id,
        "retrieved_at": retrieved_at,
        "licence_note": OPENALEX_LICENCE_NOTE,
        "title": clean_text(work.get("title")),
        "abstract": abstract,
        "abstract_source": "openalex_inverted_index" if abstract else None,
        "publication_year": work.get("publication_year"),
        "publication_date": work.get("publication_date"),
        "date_precision": work.get("publication_date_precision"),
        "type": work.get("type"),
        "language": work.get("language"),
        "venue": src.get("display_name"),
        "authors": authors,
        "institutions": [insts[k] for k in sorted(insts, key=lambda k: (k[0], k[1]))],
        "countries": sorted(countries),
        "cited_by_count": work.get("cited_by_count"),
        "cited_by_as_of": retrieved_at[:10],
        "is_retracted": bool(work.get("is_retracted")),
        "license": loc.get("license"),
        "abstract_rights_tier": rights_tier(loc.get("license"), "openalex", None),
        "abstract_word_count": word_count(abstract),
        "is_oa": oa.get("is_oa"),
        "oa_url": oa.get("oa_url"),
        "landing_url": loc.get("landing_page_url"),
        "openalex_topics": topics,
        "subjects": None,
        "peer_reviewed": None,
        "education_level": None,
        "publication_types": None,
        "abstract_provenance": None,
    }


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v]
    return [str(v)]


def normalise_eric(doc: dict[str, Any], *, query_id: str, retrieved_at: str) -> dict[str, Any]:
    """Map one ERIC API document to the record schema (year-only dates, no DOI field)."""
    eid = doc.get("id")
    langs = [x.lower() for x in _as_list(doc.get("language"))]
    language = "en" if "english" in langs else (langs[0] if langs else None)
    ptypes = _as_list(doc.get("publicationtype"))
    abstract = clean_text(doc.get("description"))
    try:
        year = int(doc.get("publicationdateyear"))
    except (TypeError, ValueError):
        year = None
    url = doc.get("url")
    fulltext = f"https://files.eric.ed.gov/fulltext/{eid}.pdf" if str(doc.get("e_fulltextauth")) == "1" else None
    pr = doc.get("peerreviewed")
    return {
        "record_id": f"ERIC:{eid}",
        "source": "eric",
        "source_id": eid,
        "doi": doi_from_eric_url(url),
        "query_id": query_id,
        "retrieved_at": retrieved_at,
        "licence_note": ERIC_LICENCE_NOTE,
        "title": clean_text(doc.get("title")),
        "abstract": abstract,
        "abstract_source": "eric_description" if abstract else None,
        "publication_year": year,
        "publication_date": None,
        "date_precision": "year",
        "type": "article" if "Journal Articles" in ptypes else None,
        "language": language,
        "venue": clean_text(doc.get("source")),
        "authors": [clean_text(a) or "" for a in _as_list(doc.get("author"))],
        "institutions": [],
        "countries": [],
        "cited_by_count": None,
        "cited_by_as_of": None,
        "is_retracted": False,
        "license": None,
        "abstract_rights_tier": "restricted",
        "abstract_word_count": word_count(abstract),
        "is_oa": None,
        "oa_url": fulltext,
        "landing_url": url,
        "openalex_topics": [],
        "subjects": [clean_text(s) or "" for s in _as_list(doc.get("subject"))],
        "peer_reviewed": None if pr is None else str(pr).upper() == "T",
        "education_level": _as_list(doc.get("educationlevel")),
        "publication_types": ptypes,
        "abstract_provenance": doc.get("abstractor"),
    }
