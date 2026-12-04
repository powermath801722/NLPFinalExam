"""Rule-based study-design classifier (``data/metadata/design_rules.json``, design_rules v1.0).

Implements the spec's reference regexes, counter-cues, scope rules, overlap rules,
confidence rules, suppressions, conflict abstention and precedence exactly. Also implements
the spec's extraction roles that Pipeline owns (sample size and units, participants,
intervention, comparison condition type).

Design labels describe *how a study was done*. They are not a quality ranking, and the
classifier abstains (``unclassified``) rather than guessing from topic words. Accuracy is
not yet evaluated until Validation scores it on the held-out benchmark.

All offsets index the unmodified abstract (or title) string; the "matching copy" only
substitutes characters one for one (design_rules ``matching.text_normalisation``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

from nlp.classification.common import TextDoc, compile_rx, matching_copy, spec_version

HIGH, MEDIUM, LOW, UNCLASSIFIED = "high", "medium", "low", "unclassified"
_TIER = {HIGH: 3, MEDIUM: 2, LOW: 1}

_NUMBER_WORDS = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}


def number_from_words(text: str) -> int | None:
    """Convert 'thirty-two', 'a hundred' ... (fixed table; two..ninety-nine, hundred=100)."""
    t = re.sub(r"\s+", " ", text.lower().strip())
    if re.fullmatch(r"(?:one |a )?hundred", t):
        return 100
    parts = re.split(r"[- ]", t)
    total = 0
    for p in parts:
        if p == "one":
            total += 1
        elif p in _NUMBER_WORDS:
            total += _NUMBER_WORDS[p]
        else:
            return None
    return total or None


@dataclass
class Unit:
    """A matching unit: an abstract sentence or a title segment."""

    field: str  # "abstract" | "title"
    sent: int | None
    start: int
    end: int
    text: str  # matching copy of the unit
    interrogative: bool = False
    under_method_heading: bool = False
    method_like: bool = False
    has_self_reference: bool = False
    index: int = 0


@dataclass
class Cue:
    label: str
    rule: str
    kind: str  # "explicit" | "indirect"
    group: str | None
    unit: int
    field: str
    sent: int | None
    start: int
    end: int
    text: str
    caps_label_at: str | None = None
    subtype: str | None = None
    cancelled_by: str | None = None

    def as_dict(self) -> dict[str, Any]:
        d = {"label": self.label, "rule": self.rule, "kind": self.kind, "group": self.group,
             "field": self.field, "sent": self.sent, "start": self.start, "end": self.end,
             "text": self.text}
        if self.cancelled_by:
            d["cancelled_by"] = self.cancelled_by
        return d


class DesignClassifier:
    """Compile design_rules once; classify records with :meth:`classify`."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self.spec = spec
        self.version = spec_version(spec)
        self.labels: dict[str, dict[str, Any]] = spec["labels"]
        self.precedence: list[str] = spec["precedence"]
        self.groups_of_label = {k: v["design_group"] for k, v in self.labels.items()}
        self.paradigm_of_label = {k: v["paradigm"] for k, v in self.labels.items()}
        m = spec["matching"]
        self.allowed_overlaps = {frozenset(p) for p in m["allowed_overlaps"]}
        ctx = spec["sentence_context"]
        self.self_ref = compile_rx(ctx["self_reference"])
        self.method_like_rx = [compile_rx(p) for p in ctx["method_like"]["patterns"]]
        self.heading_rx = compile_rx(ctx["method_like"]["structured_headings"])
        self.method_headings = set(ctx["method_like"]["method_headings"])
        sc = spec["scope_rules"]
        self.clause_rx = compile_rx(sc["clause_boundaries"])
        rules = {r["id"]: r for r in sc["rules"]}
        self.neg_before = compile_rx(rules["negation"]["before"])
        self.neg_after = compile_rx(rules["negation"]["after"])
        self.neg_window = rules["negation"]["window_tokens"]
        self.future_rx = compile_rx(rules["future_or_normative"]["marker"])
        self.previous_rx = compile_rx(rules["previous_work"]["marker"])
        self.enum_rx = compile_rx(rules["enumeration"]["marker"])
        self.enum_window = rules["enumeration"]["window_tokens"]
        self.review_rx = compile_rx(rules["review_context"]["marker"])
        self.review_applies = set(rules["review_context"]["applies_to_design_groups"])
        # compiled cues per label
        self.cue_rx: dict[str, dict[str, list[tuple[dict[str, Any], re.Pattern[str]]]]] = {}
        for lab, ld in self.labels.items():
            self.cue_rx[lab] = {
                kind: [(e, compile_rx(e)) for e in ld[key]]
                for kind, key in (("explicit", "explicit"), ("indirect", "indirect"),
                                  ("counter", "counter_cues"))
            }
        self.conflict_pairs = [frozenset(p) for p in spec["confidence_rules"]["record_level"]["conflict_pairs"]]
        self.paradigm_values = spec["paradigm_rules"]["values"]
        ex = spec["extraction"]
        self._build_extraction(ex)

    # ------------------------------------------------------------------ units
    def _units(self, title: str | None, abstract: TextDoc | None) -> list[Unit]:
        units: list[Unit] = []
        if title and title.strip():
            mt = matching_copy(title)
            for m in re.finditer(r"[^?:]+[?:]?", mt):
                seg = m.group(0)
                if not seg.strip():
                    continue
                s = m.start() + (len(seg) - len(seg.lstrip()))
                e = m.start() + len(seg.rstrip())
                units.append(Unit("title", None, s, e, mt[s:e], interrogative=mt[s:e].endswith("?"),
                                  method_like=True))
        if abstract is not None and abstract.text.strip():
            mt = matching_copy(abstract.text)
            heading_method = False
            for i, (s, e) in enumerate(abstract.sentences):
                text = mt[s:e]
                hm = self.heading_rx.match(text)
                if hm:
                    word = re.sub(r"[:.\s-]+$", "", hm.group(0).strip()).lower()
                    heading_method = word in self.method_headings
                units.append(Unit("abstract", i, s, e, text, interrogative=text.rstrip().endswith("?"),
                                  under_method_heading=heading_method,
                                  has_self_reference=bool(self.self_ref.search(text))))
        for k, u in enumerate(units):
            u.index = k
            if u.field == "title":
                u.has_self_reference = bool(self.self_ref.search(u.text))
        return units

    # ------------------------------------------------------------------ cue matching
    def _match_unit(self, u: Unit) -> tuple[list[Cue], dict[str, list[tuple[str, int, int]]]]:
        cues: list[Cue] = []
        counters: dict[str, list[tuple[str, int, int]]] = {}
        for lab, kinds in self.cue_rx.items():
            lab_cues: list[Cue] = []
            for kind in ("explicit", "indirect"):
                for entry, rx in kinds[kind]:
                    for m in rx.finditer(u.text):
                        if m.end() == m.start():
                            continue
                        lab_cues.append(Cue(lab, entry["id"], kind, entry.get("group"), u.index, u.field,
                                            u.sent, u.start + m.start(), u.start + m.end(),
                                            u.text[m.start():m.end()], entry.get("caps_label_at"),
                                            entry.get("subtype")))
            cues.extend(self._merge_within_label(lab_cues))
            for entry, rx in kinds["counter"]:
                for m in rx.finditer(u.text):
                    counters.setdefault(lab, []).append((entry["id"], u.start + m.start(), u.start + m.end()))
        return cues, counters

    @staticmethod
    def _merge_within_label(cues: list[Cue]) -> list[Cue]:
        """Overlapping matches of one label merge: explicit beats indirect, then the longest wins."""
        order = sorted(cues, key=lambda c: (c.kind != "explicit", -(c.end - c.start), c.start, c.rule))
        kept: list[Cue] = []
        for c in order:
            if all(c.end <= k.start or k.end <= c.start for k in kept):
                kept.append(c)
        return sorted(kept, key=lambda c: (c.start, c.end, c.rule))

    # ------------------------------------------------------------------ scope helpers
    def _clauses(self, u: Unit) -> list[tuple[int, int]]:
        bounds, last = [], 0
        for m in self.clause_rx.finditer(u.text):
            bounds.append((last, m.start()))
            last = m.end()
        bounds.append((last, len(u.text)))
        return [(u.start + a, u.start + b) for a, b in bounds]

    @staticmethod
    def _clause_of(clauses: list[tuple[int, int]], pos: int) -> tuple[int, int]:
        for a, b in clauses:
            if a <= pos <= b:
                return a, b
        return clauses[-1]

    def _scope_cancel(self, c: Cue, u: Unit, clauses: list[tuple[int, int]],
                      neg_children: set[int] | None) -> str | None:
        """Return the id of the scope rule that cancels cue ``c`` in unit ``u`` (or None)."""
        label_def = self.labels[c.label]
        exempt = set(label_def.get("scope_exempt", []))
        if u.interrogative:
            return "interrogative"
        rel = c.start - u.start
        rel_end = c.end - u.start
        ca, cb = self._clause_of(clauses, c.start)
        # negation: negator within window tokens before, or negated predicate right after
        if "negation" not in exempt:
            before = u.text[max(ca - u.start, 0):rel]
            toks = before.split()[-self.neg_window:]
            if toks and self.neg_before.search(" ".join(toks)):
                return "negation"
            after = u.text[rel_end:max(cb - u.start, rel_end)]
            if after and self.neg_after.search(after):
                return "negation"
            if neg_children and neg_children & set(range(c.start, c.end)):
                return "negation"
        for rule_id, rx in (("future_or_normative", self.future_rx), ("previous_work", self.previous_rx)):
            if rule_id in exempt:
                continue
            for m in rx.finditer(u.text):
                if not u.has_self_reference:
                    return rule_id
                ma, mb = self._clause_of(clauses, u.start + m.start())
                if ma <= c.start and c.end <= mb:
                    return rule_id
        if "enumeration" not in exempt and not u.has_self_reference:
            for m in self.enum_rx.finditer(u.text):
                tail = u.text[m.end():]
                n_words = 0
                for w in re.finditer(r"\S+", tail):
                    n_words += 1
                    if n_words > self.enum_window:
                        break
                    pos = u.start + m.end() + w.start()
                    if c.start <= pos < c.end or (c.start >= pos and c.start < u.start + m.end() + w.end()):
                        return "enumeration"
        if "review_context" not in exempt and self.groups_of_label[c.label] in self.review_applies:
            if self.review_rx.search(u.text):
                return "review_context"
        return None

    # ------------------------------------------------------------------ scoring
    def _confidence(self, cues: list[Cue], method_like: dict[int, bool]) -> str | None:
        if not cues:
            return None
        explicit = [c for c in cues if c.kind == "explicit"]
        indirect_groups = {c.group for c in cues if c.kind == "indirect"}
        if any(method_like.get(c.unit, False) for c in explicit):
            conf = HIGH
        elif explicit or len(indirect_groups) >= 2:
            conf = MEDIUM
        else:
            conf = LOW
        caps = [c.caps_label_at for c in cues if c.caps_label_at]
        if caps and _TIER[conf] > _TIER[caps[0]]:
            conf = caps[0]
        return conf

    # ------------------------------------------------------------------ main entry
    def classify(self, title: str | None, abstract: TextDoc | None, *,
                 sample_matches: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        """Classify one record.

        ``title``: the title string (or None). ``abstract``: the analysed abstract (spaCy
        tokens and sentence offsets). ``sample_matches``: surviving human-participant
        sample-size matches (``extract_sample_sizes``), used to decide method-like units.

        Returns the ``output_contract.fields`` of design_rules: ``design_labels``
        ({label, confidence, demoted}), ``design_primary``, ``design_confidence``,
        ``design_status``, ``design_experimental``, ``design_group``, ``design_paradigm``,
        ``design_subtype``, ``design_evidence``, ``design_cues``, ``design_cues_cancelled``,
        ``design_rules_version``.
        """
        units = self._units(title, abstract)
        sample_units = {(m["field"], m["sent"]) for m in sample_matches if m["unit_family"] == "human_participants"}
        for u in units:
            if u.field == "abstract":
                u.method_like = (u.under_method_heading
                                 or any(rx.search(u.text) for rx in self.method_like_rx)
                                 or ("abstract", u.sent) in sample_units)
        method_like = {u.index: u.method_like for u in units}

        neg_children = self._neg_children(abstract) if abstract is not None else {}
        cancelled: list[Cue] = []
        surviving: list[Cue] = []
        for u in units:
            cues, counters = self._match_unit(u)
            if not cues:
                continue
            clauses = self._clauses(u)
            # step 1-2: counter-cues
            kept: list[Cue] = []
            for c in cues:
                reason = None
                for cid, a, b in counters.get(c.label, ()):
                    eff = next(e["effect"] for e, _ in self.cue_rx[c.label]["counter"] if e["id"] == cid)
                    if eff == "overlap" and c.start < b and a < c.end:
                        reason = cid
                    elif eff == "sentence":
                        if cid == "RCT_X_RANDOM_SAMPLE" and c.rule in ("RCT_ASSIGNED", "RCT_ASSIGNMENT"):
                            continue
                        reason = cid
                    if reason:
                        break
                if reason:
                    c.cancelled_by = reason
                    cancelled.append(c)
                else:
                    kept.append(c)
            # step 3: scope rules
            for c in kept:
                nc = {i for i in neg_children.get(u.sent, set())} if u.field == "abstract" else None
                reason = self._scope_cancel(c, u, clauses, nc)
                if reason:
                    c.cancelled_by = reason
                    cancelled.append(c)
                else:
                    surviving.append(c)

        surviving = self._drop_cross_label(surviving, cancelled)
        surviving = self._requires_no_empirical(surviving, cancelled)
        surviving = self._suppress(surviving, cancelled, method_like)
        by_label: dict[str, list[Cue]] = {}
        for c in surviving:
            by_label.setdefault(c.label, []).append(c)
        confs = {lab: self._confidence(cs, method_like) for lab, cs in by_label.items()}
        return self._resolve(by_label, confs, method_like, cancelled)

    # ------------------------------------------------------------------ step helpers
    def _neg_children(self, abstract: TextDoc) -> dict[int, set[int]]:
        """Per sentence, char positions covered by tokens whose head has a spaCy ``neg`` child."""
        out: dict[int, set[int]] = {}
        toks = abstract.tokens
        by_i = {t.i: t for t in toks}
        negated_heads = {t.head for t in toks if t.dep == "neg"}
        for h in negated_heads:
            t = by_i.get(h)
            if t is None or t.sent < 0:
                continue
            out.setdefault(t.sent, set()).update(range(t.start, t.end))
        return out

    def _drop_cross_label(self, cues: list[Cue], cancelled: list[Cue]) -> list[Cue]:
        keep = []
        for c in cues:
            drop = False
            for o in cues:
                if o is c or o.label == c.label or o.unit != c.unit:
                    continue
                if frozenset((c.label, o.label)) in self.allowed_overlaps:
                    continue
                if o.start <= c.start and c.end <= o.end and (o.end - o.start) > (c.end - c.start):
                    drop = True
                    break
            if drop:
                c.cancelled_by = "cross_label_containment"
                cancelled.append(c)
            else:
                keep.append(c)
        return keep

    def _requires_no_empirical(self, cues: list[Cue], cancelled: list[Cue]) -> list[Cue]:
        empirical_groups = {"experimental", "non_experimental", "qualitative", "technical", "review"}
        has_empirical = any(self.groups_of_label[c.label] in empirical_groups for c in cues)
        keep = []
        for c in cues:
            if ("requires_no_empirical_cues" in self.labels[c.label] and c.kind == "indirect"
                    and has_empirical):
                c.cancelled_by = "requires_no_empirical_cues"
                cancelled.append(c)
            else:
                keep.append(c)
        return keep

    def _suppress(self, cues: list[Cue], cancelled: list[Cue], method_like: dict[int, bool]) -> list[Cue]:
        def tier(lab: str, pool: list[Cue]) -> str | None:
            return self._confidence([c for c in pool if c.label == lab], method_like)

        rct = tier("randomized_controlled_trial", cues)
        sysev = tier("system_evaluation", cues)
        out = []
        for c in cues:
            if (c.label == "quasi_experimental" and rct in (HIGH, MEDIUM) and c.kind == "indirect"
                    and c.group in ("comparison_group", "pre_post", "generic_experiment")):
                c.cancelled_by = "suppress_qe_under_rct"
                cancelled.append(c)
            elif (c.label == "observational" and sysev in (HIGH, MEDIUM) and c.group == "prediction"):
                c.cancelled_by = "suppress_prediction_under_system_evaluation"
                cancelled.append(c)
            else:
                out.append(c)
        return out

    def _resolve(self, by_label: dict[str, list[Cue]], confs: dict[str, str | None],
                 method_like: dict[int, bool], cancelled: list[Cue]) -> dict[str, Any]:
        labels = {lab: conf for lab, conf in confs.items() if conf}
        # literature_review demotion
        demoted: set[str] = set()
        if "literature_review" in labels:
            empirical = {"experimental", "non_experimental", "qualitative", "technical"}
            has_emp = any(self.groups_of_label[l] in empirical and labels[l] in (HIGH, MEDIUM) for l in labels)
            lr_high_this = (labels["literature_review"] == HIGH
                            and any(c.rule == "LR_THIS_REVIEW" for c in by_label["literature_review"]))
            if has_emp and not lr_high_this:
                demoted.add("literature_review")
        eligible = {l: c for l, c in labels.items() if l not in demoted}
        status = "classified"
        primary, conf = UNCLASSIFIED, UNCLASSIFIED
        if not eligible:
            status = "abstained_no_cues"
        else:
            top = max(_TIER[c] for c in eligible.values())
            top_labels = [l for l, c in eligible.items() if _TIER[c] == top]
            conflict = (top >= _TIER[MEDIUM]
                        and any(frozenset((a, b)) in self.conflict_pairs
                                for i, a in enumerate(top_labels) for b in top_labels[i + 1:]))
            if conflict:
                status = "abstained_conflict"
            else:
                primary = min(top_labels, key=self.precedence.index)
                conf = eligible[primary]
        ordered = sorted(labels, key=self.precedence.index)
        cues_out = [c for lab in ordered for c in sorted(by_label[lab], key=lambda c: (c.field != "title", c.start, c.end, c.rule))]
        evidence = None
        if primary != UNCLASSIFIED:
            pc = by_label[primary]

            def key(c: Cue) -> tuple[Any, ...]:
                return (c.kind != "explicit", not method_like.get(c.unit, False), c.field != "title",
                        c.unit, c.start)

            best = min(pc, key=key)
            evidence = {"field": best.field, "sent": best.sent, "start": best.start, "end": best.end,
                        "rule": best.rule}
        group = self.groups_of_label.get(primary, "unclassified")
        paradigm = self.paradigm_of_label.get(primary, "unclassified")
        if primary != UNCLASSIFIED:
            q = [l for l in labels if self.paradigm_of_label[l] == "quantitative" and labels[l] in (HIGH, MEDIUM)]
            ql = [l for l in labels if self.paradigm_of_label[l] == "qualitative" and labels[l] in (HIGH, MEDIUM)]
            if q and ql:
                paradigm = "mixed"
        subtype = None
        if primary != UNCLASSIFIED:
            subtype = next((c.subtype for c in by_label[primary] if c.subtype), None)
        return {
            "design_labels": [{"label": l, "confidence": labels[l], "demoted": l in demoted} for l in ordered],
            "design_primary": primary,
            "design_confidence": conf,
            "design_status": status,
            "design_experimental": (self.labels[primary]["experimental"] if primary != UNCLASSIFIED else None),
            "design_group": group,
            "design_paradigm": paradigm,
            "design_subtype": subtype,
            "design_evidence": evidence,
            "design_cues": [c.as_dict() for c in cues_out],
            "design_cues_cancelled": [c.as_dict() for c in sorted(cancelled, key=lambda c: (c.field != "title", c.start, c.label, c.rule))],
            "design_rules_version": self.version,
        }

    # ================================================================== extraction roles
    def _build_extraction(self, ex: dict[str, Any]) -> None:
        self.ss_patterns = [(p, compile_rx(p)) for p in ex["sample_size"]["patterns"]]
        self.part_patterns = [(p, compile_rx(p)) for p in ex["participants"]["patterns"]
                              if p["id"] != "PART_COUNT"]
        self.int_patterns = [(p, compile_rx(p)) for p in ex["intervention"]["patterns"]]
        self.cmp_patterns = [(p, compile_rx(p)) for p in ex["comparison"]["patterns"]]
        self.cmp_types = [(t, compile_rx(t)) for t in ex["comparison"]["condition_type"]["types"]]
        self.cmp_fallback = ex["comparison"]["condition_type"]["fallback"]
        self._human_unit_rx = re.compile(
            r"\b(undergraduate\s+students|faculty\s+members|undergraduates|administrators|postgraduates|"
            r"participants|interviewees|respondents|instructors|adolescents|principals|educators|graduates|"
            r"lecturers|employees|students|teachers|learners|children|trainees|parents|faculty|pupils|"
            r"tutors|adults|nurses)\b", re.IGNORECASE)
        self._group_unit_rx = re.compile(
            r"\b(universities|institutions|classrooms|districts|colleges|sections|schools|classes|courses)\b",
            re.IGNORECASE)
        self._unit_before_rx = re.compile(r"\b(\w+(?:\s+\w+)?)\s*[,(]?\s*$")

    def extract_sample_sizes(self, abstract: TextDoc, units_info: Iterable[Unit] | None = None) -> list[dict[str, Any]]:
        """Surviving sample-size matches (design_rules ``extraction.sample_size``).

        Each: ``{value, unit, unit_family, rule, sent, start, end, approximate, field}``.
        Matches in sentences under the ``previous_work``, ``future_or_normative`` or
        ``review_context`` scope rules are cancelled, except ``SS_COUNT_STUDIES``.
        """
        text = abstract.text
        mt = matching_copy(text)
        out: list[dict[str, Any]] = []
        for i, (s, e) in enumerate(abstract.sentences):
            seg = mt[s:e]
            selfref = bool(self.self_ref.search(seg))
            tmp = Unit("abstract", i, s, e, seg, has_self_reference=selfref)
            clauses = self._clauses(tmp)
            review_scoped = bool(self.review_rx.search(seg))
            markers = [m for rx in (self.future_rx, self.previous_rx) for m in rx.finditer(seg)]

            def scoped_at(abs_start: int, abs_end: int, markers: list = markers,
                          selfref: bool = selfref, clauses: list = clauses, s: int = s) -> bool:
                for mk in markers:
                    if not selfref:
                        return True
                    ma, mb = self._clause_of(clauses, s + mk.start())
                    if ma <= abs_start and abs_end <= mb:
                        return True
                return False

            for pat, rx in self.ss_patterns:
                for m in rx.finditer(seg):
                    raw = m.group(1)
                    num_start = m.start(1)
                    if pat["id"] == "SS_WORD_HUMAN":
                        value = number_from_words(raw)
                    else:
                        try:
                            value = int(raw.replace(",", ""))
                        except ValueError:
                            continue
                    if value is None or value <= 0:
                        continue
                    if not self._guards_ok(seg, m, num_start, raw, pat["id"], value):
                        continue
                    if pat["id"] != "SS_COUNT_STUDIES" and (review_scoped or scoped_at(s + num_start, s + m.end())):
                        continue
                    family = pat.get("unit_family", "unspecified")
                    unit = "unspecified"
                    tail = seg[m.end(1):m.end()]
                    if family == "human_participants":
                        hm = list(self._human_unit_rx.finditer(tail))
                        unit = hm[-1].group(1).lower() if hm else "participants"
                        unit = re.sub(r"\s+", " ", unit)
                    elif family == "groups_or_institutions":
                        gm = list(self._group_unit_rx.finditer(tail))
                        unit = gm[-1].group(1).lower() if gm else "unspecified"
                    elif family == "artefacts":
                        unit = re.findall(r"[A-Za-z]+", tail)[-1].lower() if re.findall(r"[A-Za-z]+", tail) else "unspecified"
                    elif family == "studies":
                        unit = re.findall(r"[A-Za-z]+(?:\s+sizes)?$", tail.strip())[-1].lower() if re.findall(r"[A-Za-z]+(?:\s+sizes)?$", tail.strip()) else "studies"
                    elif pat["id"] in ("SS_N_EQUALS", "SS_SAMPLE_OF"):
                        family, unit = self._resolve_n_unit(seg, m)
                    approx = bool(re.search(r"\b(?:over|more\s+than|about|approximately|around|nearly|almost|up\s+to)\s*$",
                                            seg[:num_start], re.IGNORECASE))
                    out.append({"value": value, "unit": unit, "unit_family": family, "rule": pat["id"],
                                "field": "abstract", "sent": i, "start": s + num_start,
                                "end": s + m.end(), "approximate": approx})
        out.sort(key=lambda d: (d["start"], d["end"], d["rule"]))
        return out

    def _resolve_n_unit(self, seg: str, m: re.Match[str]) -> tuple[str, str]:
        after = " ".join(seg[m.end():].split()[:3])
        before = " ".join(seg[:m.start()].split()[-3:])
        for window in (after, before):
            h = self._human_unit_rx.search(window)
            if h:
                return "human_participants", re.sub(r"\s+", " ", h.group(1).lower())
            g = self._group_unit_rx.search(window)
            if g:
                return "groups_or_institutions", g.group(1).lower()
        return "unspecified", "unspecified"

    @staticmethod
    def _guards_ok(seg: str, m: re.Match[str], num_start: int, raw: str, rule: str, value: int) -> bool:
        after_n = seg[m.start(1) + len(raw):m.start(1) + len(raw) + 10]
        if 1900 <= value <= 2099 and "," not in raw and rule != "SS_N_EQUALS":
            return False
        if re.match(r"\s{0,1}(?:%|percent\b)", after_n):
            return False
        prev = seg[:num_start].split()
        if prev and re.fullmatch(r"(?:grade|grades|year|years|level|form|aged|age|ages|week|weeks|day|days|"
                                 r"chapter|section|table|figure)", prev[-1].strip("()[],.:;").lower()):
            return False
        return True

    def tag_extraction_roles(self, abstract: TextDoc, sample_matches: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        """Per-sentence extraction tags: participants, intervention, comparison (+ condition type).

        Returns ``[{sent, tags: [...], comparison_type | None, cues: [{tag, rule, start, end}]}]``
        for sentences with at least one tag. Scope rule ``negation`` does not apply.
        """
        mt = matching_copy(abstract.text)
        by_sent: dict[int, list[dict[str, Any]]] = {}
        for sm in sample_matches:
            if sm["unit_family"] == "human_participants":
                by_sent.setdefault(sm["sent"], []).append({"tag": "participants", "rule": "PART_COUNT",
                                                           "start": sm["start"], "end": sm["end"]})
        out: dict[int, dict[str, Any]] = {}
        for i, (s, e) in enumerate(abstract.sentences):
            seg = mt[s:e]
            cues = list(by_sent.get(i, []))
            for tag, pats in (("participants", self.part_patterns), ("intervention", self.int_patterns),
                              ("comparison", self.cmp_patterns)):
                for p, rx in pats:
                    for m in rx.finditer(seg):
                        cues.append({"tag": tag, "rule": p["id"], "start": s + m.start(), "end": s + m.end()})
            if not cues:
                continue
            ctype = None
            if any(c["tag"] == "comparison" for c in cues):
                ctype = self.cmp_fallback
                for t, rx in self.cmp_types:
                    if rx.search(seg):
                        ctype = t["type"]
                        break
            out[i] = {"sent": i, "tags": sorted({c["tag"] for c in cues}), "comparison_type": ctype,
                      "cues": sorted(cues, key=lambda c: (c["start"], c["end"], c["rule"]))}
        return [out[k] for k in sorted(out)]


def select_primary_sample(matches: Sequence[dict[str, Any]], method_like_sents: set[int]) -> dict[str, Any] | None:
    """``n_primary`` per design_rules: first human_participants match in a method-like sentence,
    else the first ``SS_N_EQUALS`` match, else the first human_participants match, else None."""
    human = [m for m in matches if m["unit_family"] == "human_participants" and m["rule"] != "SS_N_EQUALS"]
    for m in human:
        if m["sent"] in method_like_sents:
            return m
    for m in matches:
        if m["rule"] == "SS_N_EQUALS":
            return m
    return human[0] if human else None
