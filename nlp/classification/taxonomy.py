"""Rule-based, multi-label, abstaining taxonomy classifier (``data/metadata/taxonomy.json``).

Implements ``decision_rules`` of taxonomy v1.0 exactly: seed terms matched on spaCy
tokens (surface or lemma), negative-term overlap, future-work and scope-negation
sentence suppression, context gates, overlap merge, enumeration cap, scoring weights,
assignment threshold and confidence. Records with no category are ``unclassified``.

Counts of tagged records say what the rule-based classifier tagged. They are not
evidence that a topic matters, works or is harmful. Accuracy is *not yet evaluated*
until Validation scores it on the held-out benchmark.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, NamedTuple

from nlp.classification.common import Lemmatizer, TextDoc, Tok, is_dash_or_possessive, spec_version

ABSTAIN = "unclassified"


class _Entry(NamedTuple):
    category: str
    term: str
    strength: str
    mode: str
    cased: tuple[str, ...]
    lower: tuple[str, ...]
    lemma: tuple[str, ...]
    negative: bool


class _MTok(NamedTuple):
    tok: Tok
    lower: str
    lemma: str


class _Hit(NamedTuple):
    category: str
    term: str
    strength: str
    zone: str  # "title" | "abstract"
    sent: int | None
    first: int  # index into the matching-token list
    last: int
    start: int
    end: int


def _norm_term(term: str) -> str:
    return " ".join(term.lower().split())


class TaxonomyClassifier:
    """Compile a taxonomy spec once, then classify records with :meth:`classify`."""

    def __init__(self, spec: dict[str, Any], lemmatize: Lemmatizer) -> None:
        self.spec = spec
        self.version = spec_version(spec)
        self.category_ids = [c["id"] for c in spec["categories"]]
        rules = spec["decision_rules"]
        self.weights = rules["scoring"]["weights"]
        sup = rules["suppression"]
        self.future_cues = [c.lower() for c in sup["future_work_sentences"]["cues"]]
        self.scope_cues = [c.lower() for c in sup["scope_negation"]["cues"]]
        self.enum_min_categories = 4
        self.enum_min_separators = 2
        self.context_lists = {k: [self._seq(lemmatize, t) for t in v]
                              for k, v in rules["context_lists"].items()}
        self.gates = {cat: ({_norm_term(t) for t in g["terms"]}, g["context"])
                      for cat, g in rules["context_gates"]["gates"].items()}
        self._surf: dict[str, list[_Entry]] = defaultdict(list)
        self._lemma: dict[str, list[_Entry]] = defaultdict(list)
        self._cased: dict[str, list[_Entry]] = defaultdict(list)
        for cat in spec["categories"]:
            for t in cat["seed_terms"]:
                self._register(lemmatize, cat["id"], t["term"], t["strength"], t.get("match", "either"), False)
            for term in cat.get("negative_terms", []):
                self._register(lemmatize, cat["id"], term, "negative", "either", True)

    @staticmethod
    def _seq(lemmatize: Lemmatizer, term: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
        _, low, lem = lemmatize(term)
        return low, lem

    def _register(self, lemmatize: Lemmatizer, cat: str, term: str, strength: str, mode: str,
                  negative: bool) -> None:
        cased, low, lem = lemmatize(term)
        if not low:
            raise ValueError(f"taxonomy term {term!r} of {cat} has no tokens after normalisation")
        entry = _Entry(cat, _norm_term(term), strength, mode, cased, low, lem, negative)
        if mode == "case_sensitive":
            self._cased[cased[0]].append(entry)
            return
        self._surf[low[0]].append(entry)
        if mode == "either":
            self._lemma[lem[0]].append(entry)

    # ------------------------------------------------------------------ matching
    @staticmethod
    def _mtokens(doc: TextDoc) -> list[_MTok]:
        return [_MTok(t, t.lower, t.lemma) for t in doc.tokens if not is_dash_or_possessive(t.text)]

    def _match(self, mt: list[_MTok]) -> list[tuple[_Entry, int, int]]:
        """All (entry, first, last) matches in a token list (contiguous, within one sentence)."""
        found: dict[tuple[int, int, int], tuple[_Entry, int, int]] = {}
        for i, m in enumerate(mt):
            for src, key in ((self._surf, m.lower), (self._lemma, m.lemma), (self._cased, m.tok.text)):
                for entry in src.get(key, ()):
                    n = len(entry.lower)
                    if i + n > len(mt):
                        continue
                    window = mt[i:i + n]
                    if len({w.tok.sent for w in window}) != 1:
                        continue
                    if entry.mode == "case_sensitive":
                        ok = tuple(w.tok.text for w in window) == entry.cased
                    elif entry.mode == "surface":
                        ok = tuple(w.lower for w in window) == entry.lower
                    else:
                        ok = (tuple(w.lower for w in window) == entry.lower
                              or tuple(w.lemma for w in window) == entry.lemma)
                    if ok:
                        found[(id(entry), i, i + n - 1)] = (entry, i, i + n - 1)
        return [found[k] for k in sorted(found, key=lambda k: (k[1], k[2], k[0]))]

    @staticmethod
    def _has_sequence(low: list[str], lem: list[str], seq: tuple[tuple[str, ...], tuple[str, ...]]) -> bool:
        s_low, s_lem = seq
        n = len(s_low)
        for i in range(len(low) - n + 1):
            if tuple(low[i:i + n]) == s_low or tuple(lem[i:i + n]) == s_lem:
                return True
        return False

    def _context_ok(self, name: str, mt: list[_MTok], sent: int | None) -> bool:
        window = [m for m in mt if m.tok.sent == sent] if sent is not None else mt
        low, lem = [m.lower for m in window], [m.lemma for m in window]
        return any(self._has_sequence(low, lem, seq) for seq in self.context_lists[name])

    # ------------------------------------------------------------------ classification
    def classify(self, title: TextDoc | None, abstract: TextDoc | None) -> dict[str, Any]:
        """Classify one record from its analysed title and abstract.

        Returns ``{"categories": [{"id", "confidence", "score", "n_strong", "n_weak",
        "n_sentences", "cues": [{"text", "zone", "sent", "start", "end", "term", "strength",
        "rule"}]}], "categories_status", "taxonomy_version"}``; categories sorted by id.
        """
        zones: list[tuple[str, TextDoc, list[_MTok]]] = []
        if title is not None and title.text.strip():
            zones.append(("title", title, self._mtokens(title)))
        if abstract is not None and abstract.text.strip():
            zones.append(("abstract", abstract, self._mtokens(abstract)))
        title_mt = next((z[2] for z in zones if z[0] == "title"), [])
        abs_doc = next((z[1] for z in zones if z[0] == "abstract"), None)

        sent_flags: dict[int, bool] = {}
        if abs_doc is not None:
            for i, (s, e) in enumerate(abs_doc.sentences):
                low = abs_doc.text[s:e].lower()
                sent_flags[i] = (any(c in low for c in self.future_cues)
                                 or any(c in low for c in self.scope_cues))

        valid: list[_Hit] = []
        for zone, doc, mt in zones:
            matches = self._match(mt)
            negs: dict[str, list[tuple[int, int]]] = defaultdict(list)
            for entry, a, b in matches:
                if entry.negative:
                    negs[entry.category].append((a, b))
            for entry, a, b in matches:
                if entry.negative:
                    continue
                if any(a <= nb and na <= b for na, nb in negs.get(entry.category, ())):
                    continue
                sent = mt[a].tok.sent if zone == "abstract" else None
                if zone == "abstract" and sent_flags.get(sent, False):
                    continue
                gate = self.gates.get(entry.category)
                if gate and entry.strength == "weak" and entry.term in gate[0]:
                    ok = self._context_ok(gate[1], mt, sent)
                    if not ok and zone == "abstract":
                        ok = self._context_ok(gate[1], title_mt, None) if title_mt else False
                    if not ok:
                        continue
                valid.append(_Hit(entry.category, entry.term, entry.strength, zone, sent, a, b,
                                  mt[a].tok.start, mt[b].tok.end))

        merged = self._merge(valid)
        merged = self._enumeration_cap(merged, abs_doc)
        return self._score(merged, zones)

    @staticmethod
    def _merge(hits: list[_Hit]) -> list[_Hit]:
        """Within a category and zone, overlapping hits keep the strongest, then the longest."""
        keep: list[_Hit] = []
        rank = {"strong": 0, "weak": 1}
        groups: dict[tuple[str, str], list[_Hit]] = defaultdict(list)
        for h in hits:
            groups[(h.category, h.zone)].append(h)
        for key in sorted(groups):
            chosen: list[_Hit] = []
            for h in sorted(groups[key], key=lambda h: (rank[h.strength], -(h.last - h.first), h.first, h.term)):
                if all(h.last < c.first or c.last < h.first for c in chosen):
                    chosen.append(h)
            keep.extend(chosen)
        return sorted(keep, key=lambda h: (h.category, h.zone, h.first, h.term))

    def _enumeration_cap(self, hits: list[_Hit], abs_doc: TextDoc | None) -> list[_Hit]:
        if abs_doc is None:
            return hits
        by_sent: dict[int, set[str]] = defaultdict(set)
        for h in hits:
            if h.zone == "abstract" and h.sent is not None:
                by_sent[h.sent].add(h.category)
        capped: set[int] = set()
        sep_by_sent: dict[int, int] = defaultdict(int)
        for t in abs_doc.tokens:
            if t.text in (",", ";") and t.sent >= 0:
                sep_by_sent[t.sent] += 1
        for sent, cats in by_sent.items():
            if len(cats) >= self.enum_min_categories and sep_by_sent[sent] >= self.enum_min_separators:
                capped.add(sent)
        if not capped:
            return hits
        return [h._replace(strength="weak") if (h.zone == "abstract" and h.sent in capped) else h
                for h in hits]

    def _score(self, hits: list[_Hit], zones: list[tuple[str, TextDoc, list[_MTok]]]) -> dict[str, Any]:
        docs = {z: d for z, d, _ in zones}
        w = self.weights
        by_cat: dict[str, list[_Hit]] = defaultdict(list)
        for h in hits:
            by_cat[h.category].append(h)
        out = []
        for cat in sorted(by_cat):
            hs = by_cat[cat]
            term_weight: dict[str, int] = {}
            term_strong: dict[str, bool] = {}
            for h in hs:
                wt = w[f"{h.strength}_in_{h.zone}"]
                term_weight[h.term] = max(term_weight.get(h.term, 0), wt)
                term_strong[h.term] = term_strong.get(h.term, False) or h.strength == "strong"
            n_strong = sum(1 for t in term_strong if term_strong[t])
            n_weak = sum(1 for t in term_strong if not term_strong[t])
            if not (n_strong >= 1 or n_weak >= 2):
                continue
            score = sum(term_weight.values())
            sents = {h.sent for h in hs if h.zone == "abstract"}
            n_sent = len(sents) + (1 if any(h.zone == "title" for h in hs) else 0)
            title_strong = any(h.zone == "title" and h.strength == "strong" for h in hs)
            if title_strong or (score >= 4 and n_strong >= 1 and n_sent >= 2):
                conf = "high"
            elif score >= 3:
                conf = "medium"
            else:
                conf = "low"
            cues = []
            for h in sorted(hs, key=lambda h: (h.zone != "title", h.start, h.end, h.term)):
                text = docs[h.zone].text[h.start:h.end]
                cues.append({"text": text, "zone": h.zone, "sent": h.sent, "start": h.start,
                             "end": h.end, "term": h.term, "strength": h.strength,
                             "rule": f"TAX_{cat.upper()}_{h.strength.upper()}"})
            out.append({"id": cat, "confidence": conf, "score": score, "n_strong": n_strong,
                        "n_weak": n_weak, "n_sentences": n_sent, "cues": cues})
        return {"categories": out, "categories_status": "classified" if out else "unclassified",
                "taxonomy_version": self.version}
