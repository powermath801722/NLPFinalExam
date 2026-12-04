"""Population detection (``population_facet`` of ``data/metadata/gap_matrix_spec.json``, v1.0.0).

Detects K-12, higher education, teachers (with sublevel), adult/professional and special
needs/disability populations from the title and from sentences whose role is objective,
method or finding. Cues in other sentences are kept as *mentioned* populations (used only
to attach authors' future-work sentences to the populations they name). A record with no
population cue is ``unspecified``: generic "students" never sets a population.

Rules implemented from the spec: scope, negation, the teacher rule (a school or university
level that directly modifies a teacher noun gives ``teachers`` with a sublevel and does not
also add k12 or higher_education), exclusion patterns ("teacher-led"), case-sensitive
upper-case abbreviations, 'University of <Place>' not counting, and the confidence rules.
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from nlp.classification.common import TextDoc, spec_version

SCOPE_ROLES = frozenset({"objective", "method", "finding"})
PARTICIPANT_VERB = re.compile(r"\b(?:recruited|surveyed|interviewed|participated|participating|enrolled|"
                              r"respondents|participants)\b", re.IGNORECASE)
NEGATION_BEFORE = re.compile(r"\b(?:not|no|excluding|exclude|excluded|except|without|beyond|rather\s+than|"
                             r"other\s+than)\b[^,;.:]{0,25}$", re.IGNORECASE)
TEACHER_NOUN = r"(?:teachers?|educators?|instructors?|lecturers?|staff)"
_COUNT_RE = re.compile(r"\b(?:\d+|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty)\b",
                       re.IGNORECASE)


def _phrase_rx(cues: Sequence[str], *, flags: int = re.IGNORECASE) -> re.Pattern[str]:
    parts = sorted({re.escape(c) for c in cues}, key=lambda s: (-len(s), s))
    return re.compile(r"(?<![\w-])(?:" + "|".join(parts) + r")(?![\w-])", flags)


class PopulationDetector:
    """Compile the population cues of a gap-matrix spec; detect with :meth:`detect_record`."""

    def __init__(self, spec: dict[str, Any]) -> None:
        facet = spec["population_facet"]
        self.version = facet["version"]
        self.spec_version = spec_version(spec)
        pops = facet["populations"]
        self.ids = list(pops)
        k12, he, te, ad, sn = (pops[k] for k in ("k12", "higher_education", "teachers",
                                                 "adult_professional", "special_needs_disability"))
        self.k12_sub: dict[str, re.Pattern[str]] = {s: _phrase_rx(c) for s, c in k12["sublevels"].items()}
        self.k12_general = _phrase_rx(k12["general_cues"])
        self.k12_regex = [re.compile(r, re.IGNORECASE) for r in k12["regex"]]
        self.k12_weak = _phrase_rx(k12["weak_cues"])
        self.he_cues = _phrase_rx(he["cues"])
        self.he_weak = _phrase_rx(he["weak_cues"])
        self.he_counter = _phrase_rx(he["counter_cues"])
        self.te_sub: dict[str, re.Pattern[str]] = {s: _phrase_rx(c) for s, c in te["sublevels"].items()}
        self.te_general = _phrase_rx(te["general_cues"])
        self.te_exclusion = _phrase_rx(te["exclusion_patterns"])
        self.ad_cues = _phrase_rx(ad["cues"])
        self.ad_case = _phrase_rx(ad["case_sensitive_cues"], flags=0)
        self.sn_cues = _phrase_rx(sn["cues"])
        self.sn_case = _phrase_rx(sn["case_sensitive_cues"], flags=0)
        self.sn_weak = _phrase_rx(sn["weak_cues"])
        self.level_modifier = re.compile(
            r"(?P<level>" + "|".join(sorted({p.pattern for p in (self.k12_general, self.he_cues)}
                                            | {p.pattern for p in self.k12_sub.values()})) + r")"
            r"[\s-]+(?:level\s+)?(?P<noun>" + TEACHER_NOUN + r")(?![\w-])", re.IGNORECASE)
        self.he_staff = re.compile(r"(?<![\w-])(?:university|college)\s+(?:teachers?|instructors?|lecturers?)(?![\w-])",
                                   re.IGNORECASE)
        self.univ_of = re.compile(r"(?<![\w-])(?:university|college)\s+of\b", re.IGNORECASE)
        self.name_university = re.compile(r"\b[A-Z][a-z]+\s+(?:State\s+)?(?:University|College)\b")

    # ------------------------------------------------------------------ one segment
    def detect_segment(self, text: str, base: int = 0, tokens: Sequence[Any] = ()) -> list[dict[str, Any]]:
        """Cues in one text segment: ``[{population, sublevel, weak, text, start, end, rule}]``.

        ``base`` is added to offsets; ``tokens`` (TextDoc tokens of the segment, optional) let the
        teacher rule skip "teacher" used as a compound modifier.
        """
        cues: list[dict[str, Any]] = []
        consumed: list[tuple[int, int]] = []

        def add(pop: str, sub: str | None, m: re.Match[str], rule: str, weak: bool = False,
                grp: str | int = 0) -> None:
            s, e = m.start(grp), m.end(grp)
            if NEGATION_BEFORE.search(text[:s][-40:]):
                return
            cues.append({"population": pop, "sublevel": sub, "weak": weak, "text": text[s:e],
                         "start": base + s, "end": base + e, "rule": rule})

        # teacher rule first: level + teacher noun -> teachers (sublevel from the modifier)
        for m in self.level_modifier.finditer(text):
            level = m.group("level").lower()
            sub = None
            for name, rx in self.k12_sub.items():
                if rx.search(level):
                    sub = name
            if sub is None:
                sub = "higher_education_staff" if self.he_cues.search(level) else "k12_general"
            if sub == "higher_education_staff" or sub in self.k12_sub or sub == "k12_general":
                add("teachers", sub, m, "TEACHER_LEVEL_MODIFIER")
                consumed.append((m.start(), m.end()))
        for m in self.he_staff.finditer(text):
            if not any(a <= m.start() < b for a, b in consumed):
                add("teachers", "higher_education_staff", m, "TEACHER_HE_STAFF")
                consumed.append((m.start(), m.end()))

        def free(m: re.Match[str]) -> bool:
            return not any(a < m.end() and m.start() < b for a, b in consumed)

        excluded = [(m.start(), m.end()) for m in self.te_exclusion.finditer(text)]
        # teachers: sublevel cues, then general cues, skipping exclusion patterns and compound modifiers
        for name, rx in self.te_sub.items():
            for m in rx.finditer(text):
                if free(m):
                    add("teachers", name, m, f"TEACHER_{name.upper()}")
                    consumed.append((m.start(), m.end()))
        for m in self.te_general.finditer(text):
            if not free(m) or any(a <= m.start() < b for a, b in excluded):
                continue
            word = m.group(0).lower()
            if word in ("teacher", "educator") and self._is_compound(m, tokens, base):
                continue
            if word in ("teacher", "educator") and not re.match(r"\s*(?:educat|train)", text[m.end():], re.I):
                if re.match(r"[\s-]+[a-z]", text[m.end():]) and not tokens:
                    continue
            add("teachers", None, m, "TEACHER_GENERAL")
        # k12
        for name, rx in self.k12_sub.items():
            for m in rx.finditer(text):
                if free(m):
                    add("k12", name, m, f"K12_{name.upper()}")
        for m in self.k12_general.finditer(text):
            if free(m):
                add("k12", None, m, "K12_GENERAL")
        for rx in self.k12_regex:
            for m in rx.finditer(text):
                if free(m):
                    add("k12", None, m, "K12_GRADE")
        for m in self.k12_weak.finditer(text):
            if free(m):
                add("k12", None, m, "K12_WEAK", weak=True)
        # higher education
        counters = [(m.start(), m.end()) for m in self.he_counter.finditer(text)]
        univ_of = [(m.start(), m.end() + 30) for m in self.univ_of.finditer(text)]
        for m in self.he_cues.finditer(text):
            if not free(m):
                continue
            if any(a <= m.start() < b for a, b in counters + univ_of):
                continue
            w = m.group(0).lower()
            if w in ("university", "universities", "college", "colleges") and self.name_university.search(
                    text[max(m.start() - 25, 0):m.end()]) and not re.search(
                    r"(?:students|setting|at|in|from)\s+(?:a|an|the|one|two|\d+)?\s*\w*$", text[:m.start()]):
                continue
            add("higher_education", None, m, "HE_CUE")
        for m in self.he_weak.finditer(text):
            if free(m):
                add("higher_education", None, m, "HE_WEAK", weak=True)
        # adult/professional, special needs
        for rx, rule in ((self.ad_cues, "AD_CUE"), (self.ad_case, "AD_CASE")):
            for m in rx.finditer(text):
                add("adult_professional", None, m, rule)
        for rx, rule in ((self.sn_cues, "SN_CUE"), (self.sn_case, "SN_CASE")):
            for m in rx.finditer(text):
                add("special_needs_disability", None, m, rule)
        for m in self.sn_weak.finditer(text):
            add("special_needs_disability", None, m, "SN_WEAK", weak=True)
        cues.sort(key=lambda c: (c["start"], c["end"], c["population"], c["rule"]))
        return cues

    @staticmethod
    def _is_compound(m: re.Match[str], tokens: Sequence[Any], base: int) -> bool:
        if not tokens:
            return False
        for t in tokens:
            if t.start - base == m.start():
                return t.dep == "compound"
        return False

    # ------------------------------------------------------------------ record level
    def detect_record(self, title: str | None, abstract: TextDoc | None,
                      roles: Sequence[str]) -> dict[str, Any]:
        """Populations of one record.

        ``roles``: the sentence role of each abstract sentence (claims layer). Returns
        ``{"populations": [{"id", "confidence", "sublevels": [...], "cues": [...]}],
        "mentioned": [{"sent", "population", "text", "start", "end"}], "status",
        "population_cues_version"}``. ``populations`` is sorted by id and empty when
        ``unspecified``.
        """
        found: dict[str, list[dict[str, Any]]] = {}
        mentioned: list[dict[str, Any]] = []
        if title and title.strip():
            for c in self.detect_segment(title):
                c = {**c, "zone": "title", "sent": None, "confidence": "low" if c["weak"] else "high"}
                found.setdefault(c["population"], []).append(c)
        if abstract is not None:
            for i, (s, e) in enumerate(abstract.sentences):
                seg = abstract.text[s:e]
                toks = [t for t in abstract.tokens if t.sent == i]
                cues = self.detect_segment(seg, s, toks)
                role = roles[i] if i < len(roles) else "background"
                if role in SCOPE_ROLES:
                    for c in cues:
                        if c["weak"]:
                            conf = "low"
                        elif role == "method" and (_COUNT_RE.search(seg) or PARTICIPANT_VERB.search(seg)):
                            conf = "high"
                        else:
                            conf = "medium"
                        found.setdefault(c["population"], []).append({**c, "zone": "abstract", "sent": i,
                                                                      "confidence": conf})
                else:
                    for c in cues:
                        if not c["weak"]:
                            mentioned.append({"sent": i, "population": c["population"], "text": c["text"],
                                              "start": c["start"], "end": c["end"], "role": role})
        out = []
        order = {"high": 0, "medium": 1, "low": 2}
        for pop in sorted(found):
            cs = found[pop]
            conf = min((c["confidence"] for c in cs), key=lambda x: order[x])
            subs = sorted({c["sublevel"] for c in cs if c["sublevel"]})
            out.append({"id": pop, "confidence": conf, "sublevels": subs,
                        "cues": [{k: c[k] for k in ("text", "start", "end", "zone", "sent", "rule")} for c in cs]})
        return {"populations": out, "mentioned": mentioned,
                "status": "specified" if out else "unspecified",
                "population_cues_version": self.version}

    def named_in_sentence(self, sentence: str) -> list[str]:
        """Population ids named inside one sentence (non-weak cues), sorted (future-work 'named_cells')."""
        return sorted({c["population"] for c in self.detect_segment(sentence) if not c["weak"]})
