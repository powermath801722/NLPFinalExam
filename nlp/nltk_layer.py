"""EDUINTEL NLTK layer: build-time, corpus-level NLTK features.

Runs only at build time (``python -m pipeline.build``), never in the browser. All
single-document logic comes from :mod:`nlp.nltk_core` (the module the browser also
runs), so per-record features and the "Analyze Your Own Research" panel share one
implementation and one JSON shape.

Public API (contract with pipeline-engineer):

* :func:`setup_nltk_data` -- point NLTK at the vendored data and verify SHA-256 sums.
* :func:`record_nlp` -- per-record NLTK features from spaCy sentence offsets (ADR-0002).
* :func:`corpus_stats` -- corpus statistics: top terms, terms by year
  (ConditionalFreqDist), collocations (LLR rank + PMI + t-score with frequency and
  document floors), domain-term frequencies, lexical-diversity summary, hedge/booster/
  negation rates by year, VADER tone distribution by year, KWIC samples.
* :func:`export_lexicons` -- write the embedded lexicons to ``nlp/lexicons/*.json``.

Everything returned is JSON-serialisable, deterministic (sorted, floats rounded to
4 dp) and computed without network access. Association scores are ranks, not
significance tests; VADER tone is exploratory and never evidence of effectiveness.
"""

from __future__ import annotations

import hashlib
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

import nltk
from nltk.collocations import (BigramAssocMeasures, BigramCollocationFinder,
                               TrigramAssocMeasures, TrigramCollocationFinder)
from nltk.probability import ConditionalFreqDist, FreqDist

from nlp import nltk_core as core

LAYER_VERSION = "1.0.0"
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = REPO_ROOT / "nlp" / "nltk_data"
DEFAULT_LEXICON_DIR = REPO_ROOT / "nlp" / "lexicons"

#: Default KWIC terms (ids in DOMAIN_TERMS).
DEFAULT_KWIC_TERMS = ("chatgpt", "generative_ai", "critical_thinking", "academic_integrity",
                      "intelligent_tutoring_systems")
KWIC_CONTEXT_CHARS = 40
KWIC_MAX_LINES = 10
#: Year rows with fewer records than this carry ``suppressed: true`` (shares unstable).
MIN_RECORDS_PER_YEAR = 20
QUERY_BIGRAM = ("artificial", "intelligence")

COLLOCATION_NOTE = ("Association strength used as a rank, not a significance test: tokens "
                    "are not independent and thousands of candidates are compared.")
TONE_CAVEAT = ("VADER evaluative tone is exploratory and sentence-level. It describes "
               "wording, not finding direction, research quality or whether an "
               "intervention works.")


# --------------------------------------------------------------------------------------
# Data setup and lexicon export (I/O allowed: build only)
# --------------------------------------------------------------------------------------


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def nltk_data_checksums(data_dir: str | Path = DEFAULT_DATA_DIR) -> dict[str, str]:
    """Return ``{relative_zip_path: sha256}`` as listed in ``<data_dir>/SHA256SUMS``."""
    sums = {}
    for line in (Path(data_dir) / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            sums[rel] = digest
    return dict(sorted(sums.items()))


def setup_nltk_data(data_dir: str | Path = DEFAULT_DATA_DIR) -> dict[str, str]:
    """Verify the vendored NLTK data and make nltk_core use it (no download, ever).

    Raises:
        FileNotFoundError: if the directory or ``SHA256SUMS`` is missing.
        RuntimeError: on a checksum mismatch (the build must fail loudly).
    Returns:
        The verified ``{relative_zip_path: sha256}`` map (for ``build_info.json``).
    """
    data_dir = Path(data_dir).resolve()
    sums = nltk_data_checksums(data_dir)
    for rel, digest in sums.items():
        path = data_dir / rel
        if not path.is_file():
            raise FileNotFoundError(f"NLTK data file missing: {path}")
        actual = _sha256(path)
        if actual != digest:
            raise RuntimeError(f"NLTK data checksum mismatch for {path}: {actual} != {digest}")
    core.configure_nltk_data(str(data_dir))
    return sums


def export_lexicons(out_dir: str | Path = DEFAULT_LEXICON_DIR) -> list[str]:
    """Write each embedded lexicon to ``<out_dir>/<name>.json`` (sorted keys, indent 2)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, lex in sorted(core.LEXICONS.items()):
        path = out / f"{name}.json"
        path.write_text(json.dumps(lex, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        written.append(str(path))
    return written


# --------------------------------------------------------------------------------------
# Per-record features
# --------------------------------------------------------------------------------------


def record_nlp(record_id: str, text: str, sentences: list) -> dict[str, Any]:
    """Per-record NLTK features using spaCy sentence offsets (ADR-0002).

    Args:
        record_id: corpus id (OpenAlex ``W...`` or ``ERIC:...``).
        text: the cleaned abstract the offsets index into (not re-normalised here).
        sentences: ``[[start, end], ...]`` from the spaCy layer, sorted, non-overlapping.
    Returns:
        ``{"record_id", "sentence_source": "provided", "counts", "top_terms", "bigrams",
        "lexical_diversity", "sentences", "measures", "boosters", "tone", "caveats",
        "meta"}``: the same shape as ``nltk_core.analyze_text`` without ``text``.
    Raises:
        ValueError: (naming the record) if offsets are invalid.
    """
    try:
        res = core.analyze_sentences(text or "", sentences)
    except ValueError as exc:
        raise ValueError(f"record {record_id}: {exc}") from exc
    res.pop("_tokens")
    res["meta"]["sentence_splitter"] = "provided offsets (spaCy, ADR-0002)"
    return {"record_id": record_id, "sentence_source": "provided", **res}


# --------------------------------------------------------------------------------------
# Corpus statistics
# --------------------------------------------------------------------------------------


def _record_fields(rec: dict[str, Any]) -> tuple[str, str, int | None, list | None]:
    rid = rec.get("record_id") or rec.get("id")
    if not rid:
        raise ValueError(f"record without record_id: keys={sorted(rec)}")
    text = rec.get("abstract")
    if text is None:
        text = rec.get("text")
    year = rec.get("publication_year", rec.get("year"))
    year = int(year) if year not in (None, "") else None
    return str(rid), text or "", year, rec.get("sentences")


def _histogram(values: list[float], bins: int, lo: float | None,
               hi: float | None) -> list[dict[str, Any]]:
    """Equal-width bins; lo inclusive, hi exclusive, last bin inclusive."""
    if not values:
        return []
    lo = min(values) if lo is None else lo
    hi = max(values) if hi is None else hi
    if hi <= lo:
        return [{"lo": round(lo, 4), "hi": round(hi, 4), "n": len(values)}]
    width = (hi - lo) / bins
    counts = [0] * bins
    for v in values:
        k = min(int((v - lo) / width), bins - 1)
        counts[max(k, 0)] += 1
    return [{"lo": round(lo + i * width, 4), "hi": round(lo + (i + 1) * width, 4),
             "n": counts[i]} for i in range(bins)]


def _summary(values: list[float], bins: int = 10, lo: float | None = None,
             hi: float | None = None) -> dict[str, Any]:
    """Distribution summary (schema ``_envelope#/$defs/distribution``); nulls when empty."""
    if not values:
        return {"n": 0, "min": None, "q1": None, "median": None, "q3": None, "max": None,
                "mean": None, "histogram": []}
    v = sorted(values)
    if len(v) >= 2:
        q1, _, q3 = statistics.quantiles(v, n=4, method="inclusive")
    else:
        q1 = q3 = v[0]
    return {"n": len(v), "min": round(v[0], 4), "q1": round(q1, 4),
            "median": round(statistics.median(v), 4), "q3": round(q3, 4),
            "max": round(v[-1], 4), "mean": round(statistics.fmean(v), 4),
            "histogram": _histogram(v, bins, lo, hi)}


def _term_index() -> list[dict[str, Any]]:
    out = []
    for cat in core.DOMAIN_TERMS["categories"]:
        for term in cat["terms"]:
            pats = sorted({tuple(re.split(r"[\s\-]+", p.lower().strip()))
                           for p in term["patterns"]}, key=lambda p: (-len(p), p))
            out.append({"id": term["id"], "label": term["label"],
                        "category": cat["category"], "patterns": pats})
    return out


def _split_hyphens(words: list[str]) -> list[str]:
    out = []
    for w in words:
        if "-" in w:
            out.extend(p for p in w.split("-") if p)
        else:
            out.append(w)
    return out


def _count_patterns(stream: list[str], patterns: list[tuple[str, ...]]) -> int:
    """Count non-overlapping occurrences of any pattern (longest patterns first)."""
    used = [False] * len(stream)
    n = 0
    for pat in patterns:
        k = len(pat)
        for i in range(len(stream) - k + 1):
            if tuple(stream[i:i + k]) == pat and not any(used[i:i + k]):
                for j in range(i, i + k):
                    used[j] = True
                n += 1
    return n


def _kwic_regex(patterns: list[tuple[str, ...]]) -> re.Pattern[str]:
    alts = [r"[\s\-]+".join(re.escape(w) for w in p) for p in patterns]
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(alts) + r")(?![A-Za-z0-9])",
                      re.IGNORECASE)


def _collocations(sent_docs: list[list[str]], record_of_doc: list[str], n: int,
                  min_freq: int, min_docs: int, top_k: int) -> list[dict[str, Any]]:
    """LLR-ranked n-gram collocations (n = 2 or 3) with token and record floors."""
    stop = core.content_stoplist()

    def bad(w: str) -> bool:
        return not core.is_content_word(w, stop)

    # Record-level document frequency of candidate n-grams (all words content words).
    df: Counter = Counter()
    per_record: dict[str, set] = defaultdict(set)
    for rid, doc in zip(record_of_doc, sent_docs):
        for i in range(len(doc) - n + 1):
            ng = tuple(doc[i:i + n])
            if not any(bad(w) for w in ng):
                per_record[rid].add(ng)
    for grams in per_record.values():
        df.update(grams)

    if n == 2:
        finder = BigramCollocationFinder.from_documents(sent_docs)
        meas: Any = BigramAssocMeasures()
    else:
        finder = TrigramCollocationFinder.from_documents(sent_docs)
        meas = TrigramAssocMeasures()
    finder.apply_word_filter(bad)
    finder.apply_freq_filter(min_freq)
    finder.apply_ngram_filter(lambda *ng: df.get(tuple(ng), 0) < min_docs)

    llr = dict(finder.score_ngrams(meas.likelihood_ratio))
    pmi = dict(finder.score_ngrams(meas.pmi))
    tsc = dict(finder.score_ngrams(meas.student_t))
    rows = [{"ngram": list(ng), "llr": round(float(llr[ng]), 4),
             "pmi": round(float(pmi[ng]), 4), "t_score": round(float(tsc[ng]), 4),
             "freq": int(finder.ngram_fd[ng]), "docs": int(df[ng])} for ng in llr]
    rows.sort(key=lambda r: (-r["llr"], r["ngram"]))
    return rows[:top_k] if top_k else rows


def _contains(ng: list[str], sub: tuple[str, ...]) -> bool:
    k = len(sub)
    return any(tuple(ng[i:i + k]) == sub for i in range(len(ng) - k + 1))


def corpus_stats(records: Iterable[dict[str, Any]], *, top_k: int = 50, min_freq: int = 5,
                 min_docs: int = 3, kwic_terms: Iterable[str] = DEFAULT_KWIC_TERMS,
                 kwic_context: int = KWIC_CONTEXT_CHARS,
                 kwic_max_lines: int = KWIC_MAX_LINES) -> dict[str, Any]:
    """Corpus-level NLTK statistics for ``site/data`` (content owned by nltk-expert).

    Args:
        records: dicts with ``record_id``, ``abstract`` (or ``text``),
            ``publication_year`` (or ``year``) and, at build time, ``sentences``
            (spaCy offsets into the abstract). Records without ``sentences`` fall back to
            NLTK Punkt (counted in ``meta.n_records_punkt_fallback``). Records without
            text are skipped and counted.
        top_k: rows kept in top-term and collocation lists.
        min_freq: collocation token-frequency floor (``apply_freq_filter``).
        min_docs: collocation record-frequency floor (computed here).
        kwic_terms: DOMAIN_TERMS ids for keyword-in-context samples.
        kwic_context: characters of left/right context.
        kwic_max_lines: maximum lines per KWIC term (at most one per record, in
            ``record_id`` order).

    Returns:
        ``{"meta", "top_terms", "terms_by_year", "collocations", "domain_terms",
        "lexical_diversity", "hedging_negation_by_year", "tone_by_year", "kwic"}``.
        Per-1,000 rates use word tokens as denominator. Shares in by-year rows are
        computed for every year but rows with fewer than ``MIN_RECORDS_PER_YEAR``
        records carry ``suppressed: true``.
    """
    recs = sorted((_record_fields(r) for r in records), key=lambda r: r[0])
    ids = [r[0] for r in recs]
    if len(ids) != len(set(ids)):
        dupes = sorted(k for k, v in Counter(ids).items() if v > 1)
        raise ValueError(f"duplicate record_id(s) in corpus: {dupes[:10]}")

    terms = _term_index()
    term_by_id = {t["id"]: t for t in terms}
    query_terms = frozenset(core.DOMAIN_STOPWORDS["query_terms"])

    n_skipped = n_fallback = 0
    total_words = 0
    fd_terms: FreqDist = FreqDist()
    term_docs: Counter = Counter()
    cfd_domain = ConditionalFreqDist()
    domain_total: Counter = Counter()
    domain_docs: Counter = Counter()
    domain_docs_by_year: dict[int, Counter] = defaultdict(Counter)
    year_words: Counter = Counter()
    year_records: Counter = Counter()
    year_sent: dict[int, Counter] = defaultdict(Counter)
    year_compounds: dict[int, list[float]] = defaultdict(list)
    lexdiv: dict[str, list[float]] = {"ttr": [], "mattr": [], "mtld": []}
    n_lexdiv_short = 0
    sent_docs: list[list[str]] = []
    record_of_doc: list[str] = []
    texts: dict[str, str] = {}
    n_no_year = 0
    category_docs: Counter = Counter()

    for rid, text, year, sents in recs:
        if not text.strip():
            n_skipped += 1
            continue
        if sents is None:
            sents = core.split_sentences(text)
            n_fallback += 1
        res = core.analyze_sentences(text, sents)
        texts[rid] = text
        sent_tokens = res.pop("_tokens")
        flat = [t for st in sent_tokens for t in st]
        words = core.word_tokens(flat)
        total_words += len(words)

        content = core.content_tokens(flat, exclude_query_terms=True)
        fd_terms.update(content)
        term_docs.update(set(content))

        stream = _split_hyphens(words)
        rec_terms: Counter = Counter()
        for t in terms:
            c = _count_patterns(stream, t["patterns"])
            if c:
                rec_terms[t["id"]] = c
        domain_total.update(rec_terms)
        domain_docs.update(rec_terms.keys())
        category_docs.update({term_by_id[k]["category"] for k in rec_terms})

        for st in sent_tokens:
            low = [t.lower() for t in st]
            if low:
                sent_docs.append(low)
                record_of_doc.append(rid)

        ld = res["lexical_diversity"]
        if ld["comparable"]:
            for k in ("ttr", "mattr", "mtld"):
                if ld[k] is not None:
                    lexdiv[k].append(ld[k])
        else:
            n_lexdiv_short += 1

        if year is None:
            n_no_year += 1
            continue
        year_records[year] += 1
        year_words[year] += len(words)
        for tid, c in rec_terms.items():
            cfd_domain[year][tid] += c
            domain_docs_by_year[year][tid] += 1
        ys = year_sent[year]
        for row in res["sentences"]:
            ys["n_sentences"] += 1
            ys["hedged"] += row["hedged"]
            ys["boosted"] += row["boosted"]
            ys["negated"] += row["negated"]
            ys["hedge_cues"] += len(row["hedges"])
            ys["booster_cues"] += len(row["boosters"])
            ys["negation_cues"] += len(row["negations"])
            ys[row["tone"]["label"]] += 1
            year_compounds[year].append(row["tone"]["compound"])

    def per_1k(count: int, denom: int) -> float | None:
        return round(1000 * count / denom, 4) if denom else None

    years = sorted(year_records)

    top_terms = [{"term": w, "count": c, "per_1k": per_1k(c, total_words),
                  "docs": term_docs[w]}
                 for w, c in sorted(fd_terms.items(), key=lambda x: (-x[1], x[0]))[:top_k]]

    terms_by_year = {
        "tracked_terms": sorted(term_by_id),
        "years": [{
            "year": y, "n_records": year_records[y], "n_word_tokens": year_words[y],
            "suppressed": year_records[y] < MIN_RECORDS_PER_YEAR,
            "terms": {tid: {"count": cfd_domain[y][tid],
                            "per_1k": per_1k(cfd_domain[y][tid], year_words[y]),
                            "docs": domain_docs_by_year[y][tid]}
                      for tid in sorted(term_by_id)},
        } for y in years],
    }

    bigrams = _collocations(sent_docs, record_of_doc, 2, min_freq, min_docs, top_k)
    trigrams_all = _collocations(sent_docs, record_of_doc, 3, min_freq, min_docs, 0)
    tri_q = [r for r in trigrams_all if _contains(r["ngram"], QUERY_BIGRAM)]
    tri_other = [r for r in trigrams_all if not _contains(r["ngram"], QUERY_BIGRAM)]

    n_text = len(texts)
    domain_terms = {"categories": []}
    for cat in core.DOMAIN_TERMS["categories"]:
        domain_terms["categories"].append({
            "category": cat["category"], "label": cat["label"],
            "n_records_any": category_docs[cat["category"]],
            "share_records_any": round(category_docs[cat["category"]] / n_text, 4)
            if n_text else None,
            "terms": [{"id": t["id"], "label": t["label"], "count": domain_total[t["id"]],
                       "per_1k": per_1k(domain_total[t["id"]], total_words),
                       "docs": domain_docs[t["id"]],
                       "share_records": round(domain_docs[t["id"]] / n_text, 4)
                       if n_text else None}
                      for t in cat["terms"]],
        })

    def year_row_sent(y: int) -> dict[str, Any]:
        ys, n = year_sent[y], year_sent[y]["n_sentences"]
        return {"year": y, "n_records": year_records[y], "n_sentences": n,
                "n_word_tokens": year_words[y],
                "suppressed": year_records[y] < MIN_RECORDS_PER_YEAR,
                "hedged_sentences": ys["hedged"], "hedged_share": core._share(ys["hedged"], n),
                "boosted_sentences": ys["boosted"],
                "boosted_share": core._share(ys["boosted"], n),
                "negated_sentences": ys["negated"],
                "negated_share": core._share(ys["negated"], n),
                "hedge_cues_per_1k": per_1k(ys["hedge_cues"], year_words[y]),
                "booster_cues_per_1k": per_1k(ys["booster_cues"], year_words[y]),
                "negation_cues_per_1k": per_1k(ys["negation_cues"], year_words[y])}

    def year_row_tone(y: int) -> dict[str, Any]:
        ys, n, comps = year_sent[y], year_sent[y]["n_sentences"], year_compounds[y]
        return {"year": y, "n_records": year_records[y], "n_sentences": n,
                "suppressed": year_records[y] < MIN_RECORDS_PER_YEAR,
                "n_positive": ys[core.LABEL_POSITIVE], "n_negative": ys[core.LABEL_NEGATIVE],
                "n_neutral": ys[core.LABEL_NEUTRAL],
                "share_positive": core._share(ys[core.LABEL_POSITIVE], n),
                "share_negative": core._share(ys[core.LABEL_NEGATIVE], n),
                "share_neutral": core._share(ys[core.LABEL_NEUTRAL], n),
                "compound": _summary(comps, bins=20, lo=-1.0, hi=1.0)}

    kwic_out = []
    for tid in kwic_terms:
        if tid not in term_by_id:
            raise ValueError(f"unknown KWIC term id {tid!r}; see DOMAIN_TERMS")
        rx = _kwic_regex(term_by_id[tid]["patterns"])
        lines, n_matches, recs_with = [], 0, 0
        for rid in sorted(texts):
            ms = list(rx.finditer(texts[rid]))
            if not ms:
                continue
            n_matches += len(ms)
            recs_with += 1
            if len(lines) < kwic_max_lines:
                m, t = ms[0], texts[rid]
                lines.append({"record_id": rid, "start": m.start(), "end": m.end(),
                              "left": t[max(0, m.start() - kwic_context):m.start()],
                              "match": m.group(0),
                              "right": t[m.end():m.end() + kwic_context]})
        kwic_out.append({"term": tid, "label": term_by_id[tid]["label"],
                         "n_matches": n_matches, "n_records": recs_with, "lines": lines})

    all_comps = [c for y in years for c in year_compounds[y]]
    return {
        "meta": {
            "layer_version": LAYER_VERSION, "core_version": core.CORE_VERSION,
            "nltk_version": nltk.__version__,
            "lexicons": {k: v["version"] for k, v in sorted(core.LEXICONS.items())},
            "n_records_input": len(recs), "n_records_analyzed": n_text,
            "n_records_skipped_no_text": n_skipped,
            "n_records_punkt_fallback": n_fallback, "n_records_no_year": n_no_year,
            "n_word_tokens": total_words, "years": years,
            "per_1k_denominator": "word tokens (lower-cased tokens with a letter or digit)",
            "min_records_per_year": MIN_RECORDS_PER_YEAR,
            "top_terms_stoplist": "NLTK English minus negators + domain stopwords + query "
                                  "terms",
        },
        "top_terms": top_terms,
        "terms_by_year": terms_by_year,
        "collocations": {
            "meta": {"rank_by": "likelihood_ratio", "secondary": ["pmi", "t_score"],
                     "min_freq": min_freq, "min_docs": min_docs, "top_k": top_k,
                     "window": "adjacent tokens within one sentence of one record",
                     "word_filter": "content words only (stoplist as content_tokens, "
                                    "query terms kept)",
                     "note": COLLOCATION_NOTE},
            "bigrams": bigrams,
            "trigrams": tri_other[:top_k] if top_k else tri_other,
            "trigrams_with_query_bigram": tri_q[:top_k] if top_k else tri_q,
        },
        "domain_terms": domain_terms,
        "lexical_diversity": {
            "min_tokens": core.LEXDIV_MIN_TOKENS, "n_records_excluded_short": n_lexdiv_short,
            "mattr_window": core.MATTR_WINDOW, "mtld_threshold": core.MTLD_THRESHOLD,
            "ttr": _summary(lexdiv["ttr"]), "mattr": _summary(lexdiv["mattr"]),
            "mtld": _summary(lexdiv["mtld"]),
            "note": "TTR is length-biased; compare MATTR/MTLD. MTLD is an EDUINTEL "
                    "implementation not yet validated against a reference tool. A style "
                    "descriptor, not a quality score.",
        },
        "hedging_negation_by_year": {
            "rows": [year_row_sent(y) for y in years],
            "note": "Lexicon cue matching on surface tokens (approximate, no POS filter). "
                    "Hedges describe author stance, not study quality.",
        },
        "tone_by_year": {
            "rows": [year_row_tone(y) for y in years],
            "overall_compound": _summary(all_comps, bins=20, lo=-1.0, hi=1.0),
            "label_thresholds": [core.NEG_THRESHOLD, core.POS_THRESHOLD],
            "unit": "sentence",
            "caveat": TONE_CAVEAT,
        },
        "kwic": {"context_chars": kwic_context, "max_lines": kwic_max_lines,
                 "selection": "first match in each record, records in record_id order",
                 "display_note": "Abstract excerpts: show with attribution and a link to "
                                 "the source record.",
                 "terms": kwic_out},
    }


# --------------------------------------------------------------------------------------
# Adapter to the Architect's schema (schemas/nltk_stats.schema.json, "data" payload)
# --------------------------------------------------------------------------------------


def to_nltk_stats_data(stats: dict[str, Any], *,
                       kwic: dict[str, Any] | None = None) -> dict[str, Any]:
    """Map :func:`corpus_stats` output to the ``data`` payload of ``nltk_stats.schema.json``.

    Fills every field of schema 1.1.0 that the NLTK layer computes, so the export step only
    wraps the envelope (Phase 10 cross-review: Pipeline previously re-mapped the 1.1.0
    fields itself):

    * ``min_records_per_year`` and a ``suppressed`` flag on every year row of
      ``terms_by_year``, ``cue_rates`` and ``tone_by_year`` (rows below the threshold keep
      their counts and shares but must be shown greyed, never as a trend point);
    * ``trigrams`` WITHOUT and ``trigrams_with_query_bigram`` WITH "artificial
      intelligence" (two lists, each sorted by LLR desc, ties by n-gram);
    * ``tone_by_year`` (sentence-level VADER label counts/shares; exploratory caveat);
    * ``domain_term_categories`` (tracked lexicon terms by category, all terms listed);
    * ``domain_terms``: the flat list of tracked terms with at least one occurrence.

    Args:
        stats: the dict returned by :func:`corpus_stats`.
        kwic: the KWIC payload AFTER the export step's licensing filter
            (``pipeline.export.quotes.filter_kwic``). ``stats["kwic"]`` holds raw abstract
            context and is never copied here; when ``kwic`` is ``None`` the optional
            ``kwic`` field is omitted.
    Returns:
        A JSON-serialisable dict that validates against ``schemas/nltk_stats.schema.json``.
    """
    def items(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"ngram": r["ngram"], "score": r["llr"], "freq": r["freq"],
                 "n_docs": r["docs"], "pmi": r["pmi"], "student_t": r["t_score"]}
                for r in rows]

    def ngram_block(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {"measure": "likelihood_ratio", "min_freq": cm["min_freq"],
                "min_docs": cm["min_docs"], "items": items(rows)}

    col = stats["collocations"]
    cm = col["meta"]
    ld = stats["lexical_diversity"]
    tone = stats["tone_by_year"]
    rows = tone["rows"]
    n_s = sum(r["n_sentences"] for r in rows)
    lex = core.LEXICONS
    data: dict[str, Any] = {
        "stoplists_version": f"nltk-english-minus-negators+{lex['domain_stopwords']['name']}-"
                             f"{lex['domain_stopwords']['version']}",
        "lexicon_version": f"{lex['hedges']['name']}-{lex['hedges']['version']}",
        "n_docs": stats["meta"]["n_records_analyzed"],
        "n_tokens": stats["meta"]["n_word_tokens"],
        "min_records_per_year": stats["meta"]["min_records_per_year"],
        "top_terms": [{"term": t["term"], "count": t["count"], "n_docs": t["docs"],
                       "per_1k": t["per_1k"] or 0.0} for t in stats["top_terms"]],
        "terms_by_year": [{
            "year": y["year"], "n_docs": y["n_records"], "n_tokens": y["n_word_tokens"],
            "suppressed": y["suppressed"],
            "top": [{"term": tid, "count": v["count"], "n_docs": v["docs"],
                     "per_1k": v["per_1k"] or 0.0}
                    for tid, v in sorted(y["terms"].items(),
                                         key=lambda kv: (-kv[1]["count"], kv[0]))
                    if v["count"] > 0],
        } for y in stats["terms_by_year"]["years"]],
        "bigrams": ngram_block(col["bigrams"]),
        "trigrams": ngram_block(col["trigrams"]),
        "trigrams_with_query_bigram": ngram_block(col["trigrams_with_query_bigram"]),
        "lexical_diversity": {"ttr": ld["ttr"], "mattr": ld["mattr"], "mtld": ld["mtld"],
                              "mattr_window": ld["mattr_window"]},
        "cue_rates": [{"group": "year", "key": r["year"], "n_records": r["n_records"],
                       "n_sents": r["n_sentences"], "hedge_rate": r["hedged_share"],
                       "booster_rate": r["boosted_share"],
                       "negation_rate": r["negated_share"], "suppressed": r["suppressed"]}
                      for r in stats["hedging_negation_by_year"]["rows"]],
        "vader": {
            "unit": "sentence", "n_sents": n_s, "thresholds": [core.NEG_THRESHOLD,
                                                               core.POS_THRESHOLD],
            "share_pos": core._share(sum(r["n_positive"] for r in rows), n_s),
            "share_neg": core._share(sum(r["n_negative"] for r in rows), n_s),
            "share_neutral": core._share(sum(r["n_neutral"] for r in rows), n_s),
            "compound": tone["overall_compound"], "caveat": tone["caveat"],
        },
        "tone_by_year": {"rows": [dict(r) for r in rows], "caveat": tone["caveat"]},
        "domain_terms": [{"term": t["id"], "n_docs": t["docs"], "count": t["count"],
                          "source": "lexicon"}
                         for c in stats["domain_terms"]["categories"] for t in c["terms"]
                         if t["count"] > 0],
        "domain_term_categories": [
            {"category": c["category"], "label": c["label"],
             "n_records_any": c["n_records_any"], "share_records_any": c["share_records_any"],
             "terms": [{"id": t["id"], "label": t["label"], "count": t["count"],
                        "per_1k": t["per_1k"], "n_docs": t["docs"],
                        "share_records": t["share_records"]} for t in c["terms"]]}
            for c in stats["domain_terms"]["categories"]],
    }
    if kwic is not None:
        data["kwic"] = kwic
    return data


__all__ = ["DEFAULT_KWIC_TERMS", "LAYER_VERSION", "corpus_stats", "export_lexicons",
           "nltk_data_checksums", "record_nlp", "setup_nltk_data", "to_nltk_stats_data"]
