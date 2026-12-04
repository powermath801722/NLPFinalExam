"""Sentence roles, finding direction, wording flags and record-level evidence features.

Implements ``data/metadata/claim_cues.json`` (claim_cues v1.0.0, owner Evidence) in the
order of its ``assignment_procedure``: one rhetorical role per sentence (heading, future
work, limitation, recommendation, objective, finding/interpretation, method, background,
positional fallback); verb class (causal / associational / descriptive); direction for
finding sentences only; hedges, boosters and negation from ``nlp.nltk_core``; comparator and
measure-type cues; and record-level flags.

Everything here describes the *wording of an abstract*. No code path produces an effect
size, quality score, certainty or verdict, and VADER tone is never an input. Accuracy is not
yet evaluated until Validation scores it on the held-out benchmark.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Sequence

from nlp.classification.common import TextDoc, Tok, matching_copy, spec_version

ROLE_PREC_HEADING = {"BACKGROUND": "background"}
EXPERIMENTAL = {"randomized_controlled_trial", "quasi_experimental"}
REVIEW = {"literature_review", "systematic_review", "scoping_review", "meta_analysis"}
FINDING_ROLES = frozenset({"finding", "interpretation", "recommendation"})
_COMPARATIVES_UP = {"higher", "greater", "more", "larger", "bigger"}
_COMPARATIVES_DOWN = {"lower", "less", "fewer", "smaller"}
_ADJ_DEPS = frozenset({"amod", "compound", "nmod"})
_AI_SUBJECT = re.compile(r"\b(?:ai|a\.i\.|chatgpt|gpt|chatbot|tool|system|model|assistant|technology|tutor|"
                         r"tutoring|llm|algorithm|software|platform|application|app|agent|intervention)\b", re.I)
_PERCEPTION_CONTEXT = re.compile(r"\b(?:reported|perceived|perceive|found|rated|felt|expressed|participants|"
                                 r"students|teachers|respondents|learners|users)\b", re.I)
_STAT_SIGN = re.compile(r"\b(?:positive|negative)(?:ly)?\s+(?:correlat\w*|associat\w*|relationship|predictor|"
                        r"predict\w*)\b|\b(?:positively|negatively)\s+(?:correlated|associated|predicted)\b", re.I)
_CLAUSE_SPLIT = re.compile(r";|,?\s+\b(?:but|whereas|while|however|although)\b", re.I)
_NEG_WORDS = re.compile(r"\b(?:not|no|never|n't|neither|nor|nothing|none)\b|n't\b", re.I)


def _alt(cues: Sequence[str]) -> re.Pattern[str]:
    parts = sorted({re.escape(c.lower()) for c in cues}, key=lambda s: (-len(s), s))
    return re.compile(r"(?<![\w])(?:" + "|".join(parts) + r")(?![\w])", re.I)


class ClaimAnalyzer:
    """Compile claim_cues once; analyse records with :meth:`analyze_record`."""

    def __init__(self, spec: dict[str, Any], design_spec: dict[str, Any] | None = None,
                 hedge_fn: Callable[[str], dict[str, Any]] | None = None) -> None:
        if hedge_fn is None:
            from nlp.nltk_core import hedge_negation as hedge_fn
        self.hedge_fn = hedge_fn
        self.spec = spec
        self.version = spec_version(spec)
        roles = spec["sentence_roles"]["roles"]
        self.heading_rx = re.compile(spec["sentence_roles"]["structured_headings"]["regex"].replace("(?P<heading>", "(?P<heading>"))
        self.heading_map = {h: role for role, hs in spec["sentence_roles"]["structured_headings"]["map"].items()
                            for h in hs}
        self.legacy = dict((design_spec or {}).get("legacy_id_map", {}).get("map", {}))
        R = roles
        self.fw_phrase = _alt(R["future_work"]["phrase_cues"])
        self.fw_regex = [re.compile(r, re.I) for r in R["future_work"]["regex_cues"]]
        self.fw_counter = _alt(R["future_work"]["counter_cues"])
        self.lim_phrase = _alt(R["limitation"]["phrase_cues"])
        self.lim_counter = _alt(R["limitation"]["counter_cues"])
        self.lim_lemma_rx = re.compile(r"\blimitations?\b", re.I)
        self.lim_sub = {k: _alt(v) for k, v in R["limitation"]["subtypes"].items() if v and isinstance(v, list)}
        self.rec_regex = [re.compile(r, re.I) for r in R["recommendation"]["regex_cues"]]
        self.rec_phrase = _alt(R["recommendation"]["phrase_cues"])
        self.obj_phrase = _alt([c for c in R["objective"]["phrase_cues"] if c not in ("the present study", "the current study")])
        self.obj_conditional = _alt(["the present study", "the current study"])
        self.obj_verbs = re.compile(r"\b(?:aim|examin|investigat|explor|address|assess|evaluat|seek)", re.I)
        F = R["finding"]
        self.f_phrase = _alt(F["phrase_cues"])
        fr = F["regex_cues"]
        self.f_regex = {k: re.compile(v, re.I) for k, v in fr.items()}
        self.f_change_lemmas = set(F["lemma_cues_past_tense_change"]["lemmas"])
        self.f_perception = _alt(F["perception_finding_cues"])
        self.f_counter = _alt(F["counter_cues"])
        self.f_review = _alt(F["review_finding_cues"])
        I = R["interpretation"]
        self.i_phrase = _alt(I["phrase_cues"])
        self.i_matrix = set(I["lemma_cues_matrix"]["lemmas"])
        self.method_phrase = _alt(R["method"]["phrase_cues"])
        self.method_regex = [re.compile(r) for r in R["method"]["regex_cues"]]
        self.bg_phrase = _alt(R["background"]["phrase_cues"])
        sf = spec["sentence_features"]
        self.comparator = _alt(sf["comparison_cues"]["comparator_phrases"])
        self.control_subject = _alt(sf["comparison_cues"]["control_subject_phrases"])
        self.within_group = _alt(sf["comparison_cues"]["within_group_cues"])
        self.measure = {k: _alt(sf["outcome_measure_type"][k]) for k in ("standardised", "researcher_made", "self_report")}
        self.sem_phrase = _alt([c for c in sf["sem_context"]["cues"] if c not in ("sem", "tam")])
        self.sem_case = re.compile(r"\b(?:SEM|TAM)\b")
        self.long_phrase = _alt(sf["longitudinal_cues"]["phrases"])
        self.long_regex = [re.compile(r, re.I) for r in sf["longitudinal_cues"]["regex"]]
        fd = spec["finding_direction"]["cues"]
        self.null_phrase = _alt(fd["null"]["phrases"])
        self.null_regex = [re.compile(r, re.I) for r in fd["null"]["regex"]]
        self.up_lemmas = set(fd["change_up"]["lemmas"]) - _COMPARATIVES_UP - {"gain", "grow"} | {"increase", "rise", "raise", "boost", "elevate", "heighten", "grow"}
        self.down_lemmas = (set(fd["change_down"]["lemmas"]) - _COMPARATIVES_DOWN) | set()
        self.up_phrase = _alt(fd["change_up"]["phrases"])
        self.down_phrase = _alt(fd["change_down"]["phrases"])
        self.fav_lemmas = set(fd["favourable"]["lemmas"])
        self.fav_phrase = _alt(fd["favourable"]["phrases"])
        self.unfav_lemmas = set(fd["unfavourable"]["lemmas"])
        self.unfav_phrase = _alt(fd["unfavourable"]["phrases"])
        self.mixed_phrase = _alt([p for p in fd["mixed_markers"]["phrases"] if p not in ("but not", "whereas", "while")])
        od = spec["finding_direction"]["outcome_desirability"]
        self.undesirable = _alt(od["undesirable_outcome_terms"])
        self.ambiguous = _alt(od["ambiguous_outcome_terms"])
        vc = spec["verb_class"]
        self.causal_lemmas = set(vc["causal"]["lemmas"])
        self.weak_causal = set(vc["causal"]["weak_causal"])
        self.causal_phrase = _alt(vc["causal"]["phrases"])
        self.effect_on = re.compile(r"\b(?:effects?|impacts?|influence)\b(?:\s+\S+){0,10}?\s+\bon\b", re.I)
        self.assoc_phrase = _alt(vc["associational"]["phrases"])
        self.assoc_lemmas = set(vc["associational"]["lemmas"])
        self.statistic = self.f_regex["statistic"]
        self.sig_words = re.compile(r"\bsignificant(?:ly)?\b", re.I)
        self.cond_note = spec["flags"]

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _tokmap(doc: TextDoc) -> dict[int, Tok]:
        return {t.i: t for t in doc.tokens}

    def _subtree_text(self, doc: TextDoc, tmap: dict[int, Tok], root: int) -> str:
        kids: dict[int, list[int]] = {}
        for t in doc.tokens:
            if t.head != t.i:
                kids.setdefault(t.head, []).append(t.i)
        seen, stack = set(), [root]
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            stack.extend(kids.get(k, []))
        return " ".join(tmap[i].text for i in sorted(seen) if i in tmap)

    @staticmethod
    def _first(rx: re.Pattern[str], text: str) -> re.Match[str] | None:
        return rx.search(text)

    def _cue(self, m: re.Match[str], base: int, rule: str) -> dict[str, Any]:
        return {"text": m.group(0), "start": base + m.start(), "end": base + m.end(), "rule": rule}

    # ------------------------------------------------------------------ role assignment
    def _role(self, text: str, base: int, toks: list[Tok], heading_role: str | None, is_review: bool,
              i: int, n: int, has_digit_or_method: bool) -> dict[str, Any]:
        low = text
        cues: list[dict[str, Any]] = []
        basis, conf, secondary = "cue", "high", None

        def done(role: str, rule: str, m: re.Match[str] | None = None, b: str = "cue", c: str = "high") -> dict[str, Any]:
            cs = [self._cue(m, base, rule)] if m else []
            return {"role": role, "role_basis": b, "role_confidence": c, "secondary_role": secondary,
                    "role_cues": cs}

        # heading on this sentence
        hm = self.heading_rx.match(text)
        cur_heading = heading_role
        if hm:
            cur_heading = self.heading_map.get(hm.group("heading").strip().upper(), heading_role)
        # step 2: future work
        m = self.fw_phrase.search(low) or next((r.search(low) for r in self.fw_regex if r.search(low)), None)
        if m and not self.fw_counter.search(low):
            return done("future_work", "ROLE_FUTURE_WORK", m)
        # step 3: limitation
        lm = self.lim_phrase.search(low)
        if not lm:
            l2 = self.lim_lemma_rx.search(low)
            if l2 and not self.lim_counter.search(low):
                lm = l2
                conf = "medium"
        if lm:
            pre = low[:lm.start()].lower()
            concessive = re.match(r"\s*(?:despite|although|though|while|even though)\b", pre) and "," not in low[:lm.start()]
            if not concessive and not (re.match(r"\s*(?:despite|although|though|while|even though)\b", low) and
                                       "," in low and lm.start() < low.index(",")):
                return done("limitation", "ROLE_LIMITATION", lm, c=conf)
            secondary = "limitation"
        # step 4: recommendation
        rm = next((r.search(low) for r in self.rec_regex if r.search(low)), None)
        if rm:
            return done("recommendation", "ROLE_RECOMMENDATION_REGEX", rm)
        rm = self.rec_phrase.search(low)
        if rm:
            return done("recommendation", "ROLE_RECOMMENDATION_PHRASE", rm, c="medium")
        if hm and cur_heading:
            return done(cur_heading, "ROLE_HEADING", None, "heading", "high") | {
                "role_cues": [{"text": hm.group(0).strip(), "start": base + hm.start(),
                               "end": base + hm.end(), "rule": "ROLE_HEADING"}]}
        if heading_role and not hm:
            # heading persists for following sentences until the next heading
            pass
        # step 5: objective
        om = self.obj_phrase.search(low)
        if not om:
            om2 = self.obj_conditional.search(low)
            if om2 and self.obj_verbs.search(low):
                om = om2
        if om:
            return done("objective", "ROLE_OBJECTIVE", om)
        # step 6: finding vs interpretation
        f_cue = self._finding_cue(low, base, toks, is_review)
        i_cue, i_matrix = self._interp_cue(low, base, toks)
        if f_cue and f_cue.get("counter"):
            return done("background", "ROLE_BACKGROUND_COUNTER", None, "counter_cue", "medium") | {
                "role_cues": [f_cue["cue"]]}
        if f_cue and i_cue:
            if i_matrix:
                return {"role": "interpretation", "role_basis": "cue", "role_confidence": "high",
                        "secondary_role": None, "role_cues": [i_cue]}
            return {"role": "finding", "role_basis": "cue", "role_confidence": f_cue["conf"],
                    "secondary_role": "interpretation", "role_cues": [f_cue["cue"]]}
        if f_cue:
            return {"role": "finding", "role_basis": "cue", "role_confidence": f_cue["conf"],
                    "secondary_role": secondary, "role_cues": [f_cue["cue"]]}
        if i_cue:
            return {"role": "interpretation", "role_basis": "cue", "role_confidence": i_cue.get("conf", "high"),
                    "secondary_role": secondary, "role_cues": [i_cue]}
        # step 7-8
        mm = self.method_phrase.search(low) or next((r.search(low) for r in self.method_regex if r.search(low)), None)
        if mm:
            return done("method", "ROLE_METHOD", mm, c="high")
        bm = self.bg_phrase.search(low)
        if bm:
            return done("background", "ROLE_BACKGROUND", bm, c="medium")
        # step 9: positional fallback (never 'finding')
        r = i / max(n - 1, 1)
        if n <= 2:
            role = "background" if i == 0 else "interpretation"
        elif i == 0 or r < 0.35:
            role = "background"
        elif r < 0.75:
            role = "method" if has_digit_or_method else "background"
        else:
            role = "interpretation"
        return {"role": role, "role_basis": "position", "role_confidence": "low",
                "secondary_role": secondary, "role_cues": []}

    def _finding_cue(self, text: str, base: int, toks: list[Tok], is_review: bool) -> dict[str, Any] | None:
        counter = self.f_counter.search(text)
        if counter and not is_review:
            return {"counter": True, "cue": self._cue(counter, base, "ROLE_FINDING_COUNTER_CUE")}
        m = self.f_phrase.search(text)
        if m:
            return {"conf": "high", "cue": self._cue(m, base, "ROLE_FINDING_PHRASE")}
        for name in ("statistic", "percent_result", "past_change_with_significance", "negated_change_result"):
            m = self.f_regex[name].search(text)
            if m:
                return {"conf": "high" if name in ("statistic", "percent_result") else "medium",
                        "cue": self._cue(m, base, f"ROLE_FINDING_{name.upper()}")}
        if is_review:
            m = self.f_review.search(text)
            if m:
                return {"conf": "high", "cue": self._cue(m, base, "ROLE_FINDING_REVIEW")}
        # past-tense change lemma, no hedge verb and no modal governing it
        has_modal = any(t.tag == "MD" for t in toks)
        has_hedge_verb = any(t.lemma in ("suggest", "imply") for t in toks)
        if not has_modal and not has_hedge_verb:
            for t in toks:
                if t.lemma in self.f_change_lemmas and t.pos == "VERB" and (
                        t.tag == "VBD" or (t.tag == "VBN" and any(
                            u.lemma in ("be", "have") and u.head == t.i for u in toks))):
                    return {"conf": "medium", "cue": {"text": t.text, "start": t.start, "end": t.end,
                                                      "rule": "ROLE_FINDING_PAST_CHANGE"}}
        pm = self.f_perception.search(text)
        if pm and re.search(r"\b(?:reported|perceived|found|rated|expressed)\b", text, re.I):
            return {"conf": "medium", "cue": self._cue(pm, base, "ROLE_FINDING_PERCEPTION")}
        return None

    def _interp_cue(self, text: str, base: int, toks: list[Tok]) -> tuple[dict[str, Any] | None, bool]:
        m = self.i_phrase.search(text)
        root_ids = {t.i for t in toks if t.dep == "ROOT"}
        for t in toks:
            if t.lemma in self.i_matrix and t.pos == "VERB" and (t.i in root_ids or (
                    t.dep == "conj" and t.head in root_ids)):
                if t.lemma == "point" and not any(u.text.lower() == "to" and u.head == t.i for u in toks):
                    continue
                if t.lemma == "indicate" and t.tag in ("VBD", "VBN") and not any(
                        u.tag == "MD" for u in toks):
                    continue
                return ({"text": t.text, "start": t.start, "end": t.end, "rule": "ROLE_INTERP_MATRIX",
                         "conf": "high"}, True)
        if m:
            return (self._cue(m, base, "ROLE_INTERP_PHRASE") | {"conf": "high"},
                    m.start() <= 25)
        modal = [t for t in toks if t.tag == "MD" and t.lower in ("can", "may", "might", "could")]
        if modal and not self.statistic.search(text):
            for t in toks:
                if t.head == modal[0].head and t.i != modal[0].i:
                    pass
            for t in toks:
                if t.lemma in ("improve", "enhance", "support", "foster", "promote", "transform", "help",
                               "benefit", "increase", "reduce") and t.pos == "VERB":
                    subj = [u for u in toks if u.head == t.i and u.dep.startswith("nsubj")]
                    if subj and subj[0].lower in ("participants", "students", "teachers", "respondents") and \
                            t.lemma in ("choose", "withdraw", "opt", "select", "access", "use", "complete"):
                        continue
                    return ({"text": modal[0].text, "start": modal[0].start, "end": modal[0].end,
                             "rule": "ROLE_INTERP_MODAL", "conf": "medium"}, False)
        return None, False

    # ------------------------------------------------------------------ verb class
    def _verb_class(self, text: str, toks: list[Tok], base: int) -> tuple[str, list[dict[str, Any]], bool]:
        """Return (class, cues, has_non_weak_or_significant_causal)."""
        causal: list[tuple[dict[str, Any], bool]] = []
        for t in toks:
            if t.pos == "VERB" and t.lemma in self.causal_lemmas and t.dep not in _ADJ_DEPS:
                causal.append(({"text": t.text, "start": t.start, "end": t.end, "rule": "VERB_CAUSAL"},
                               t.lemma in self.weak_causal))
        for m in self.causal_phrase.finditer(text):
            causal.append((self._cue(m, base, "VERB_CAUSAL_PHRASE"), m.group(0).lower().split()[0] in ("effect", "effects", "impact", "impacts", "influence") and False))
        for m in self.effect_on.finditer(text):
            causal.append((self._cue(m, base, "VERB_CAUSAL_EFFECT_ON"), False))
        if causal:
            strong = any(not w for _, w in causal)
            sig = bool(self.sig_words.search(text))
            if strong or sig:
                return "causal", [c for c, _ in causal], True
            # weak-only cues stay stored but do not make the flag
            return "causal", [c for c, _ in causal], False
        assoc = [self._cue(m, base, "VERB_ASSOC_PHRASE") for m in self.assoc_phrase.finditer(text)]
        for t in toks:
            if t.pos == "VERB" and t.lemma in self.assoc_lemmas and any(
                    u.head == t.i and u.dep in ("dobj", "prep", "ccomp", "xcomp", "pobj", "agent") for u in toks):
                assoc.append({"text": t.text, "start": t.start, "end": t.end, "rule": "VERB_ASSOC_LEMMA"})
        if assoc:
            return "associational", assoc, False
        return "descriptive", [], False

    # ------------------------------------------------------------------ direction
    def _clause_directions(self, doc: TextDoc, tmap: dict[int, Tok], text: str, base: int,
                           toks: list[Tok]) -> tuple[str, str | None, list[dict[str, Any]], bool]:
        """Direction of one sentence: (direction, confidence, cues, self_report_cue)."""
        text_c = _STAT_SIGN.sub(lambda m: " " * len(m.group(0)), text)
        parts: list[tuple[int, int]] = []
        last = 0
        for m in _CLAUSE_SPLIT.finditer(text_c):
            parts.append((last, m.start()))
            last = m.end()
        parts.append((last, len(text_c)))
        results: list[tuple[str, str, bool]] = []
        cues: list[dict[str, Any]] = []
        self_report = False
        for a, b in parts:
            seg = text_c[a:b]
            if not seg.strip():
                continue
            d, conf, cs, sr = self._clause_direction(doc, tmap, seg, a, base, [t for t in toks if a <= t.start - base < b], text_c)
            cues.extend(cs)
            self_report = self_report or sr
            if d:
                results.append((d, conf or "medium", sr))
        if self.mixed_phrase.search(text_c):
            m = self.mixed_phrase.search(text_c)
            cues.append(self._cue(m, base, "DIR_MIXED_PHRASE"))
            return "mixed", "high", cues, self_report
        dirs = {d for d, _, _ in results if d != "unclear"}
        if not results:
            return "unclear", None, cues, self_report
        if not dirs:
            return "unclear", None, cues, self_report
        confs = [c for d, c, _ in results if d != "unclear"]
        order = {"low": 0, "medium": 1, "high": 2}
        conf = min(confs, key=lambda c: order[c])
        if len(dirs) > 1:
            return "mixed", conf, cues, self_report
        return next(iter(dirs)), conf, cues, self_report

    def _clause_direction(self, doc: TextDoc, tmap: dict[int, Tok], seg: str, off: int, base: int,
                          toks: list[Tok], full: str) -> tuple[str | None, str | None, list[dict[str, Any]], bool]:
        cues: list[dict[str, Any]] = []
        stat_or_sig = bool(self.statistic.search(seg) or self.sig_words.search(seg))
        # null cues take precedence in the clause
        nm = self.null_phrase.search(seg)
        if not nm:
            for r in self.null_regex:
                nm = r.search(seg)
                if nm:
                    break
        if nm:
            cues.append(self._cue(nm, base + off, "DIR_NULL"))
            return "null", "high", cues, False
        found: list[tuple[str, str, int, int]] = []  # (polarity, kind, start, end) offsets in seg
        spans_taken: list[tuple[int, int]] = []

        def free(s: int, e: int) -> bool:
            return not any(s < b and a < e for a, b in spans_taken)

        phrase_groups = (("fav", self.fav_phrase), ("unfav", self.unfav_phrase),
                         ("up", self.up_phrase), ("down", self.down_phrase))
        for kind, rx in phrase_groups:
            for m in rx.finditer(seg):
                if free(m.start(), m.end()):
                    found.append((kind, "phrase", m.start(), m.end()))
                    spans_taken.append((m.start(), m.end()))
        for t in toks:
            s, e = t.start - base - off, t.end - base - off
            if not free(s, e):
                continue
            low = t.lower
            if t.pos == "VERB" and t.dep in _ADJ_DEPS and low not in _COMPARATIVES_UP | _COMPARATIVES_DOWN:
                continue
            if t.pos == "VERB" and t.lemma in self.fav_lemmas:
                if t.lemma in ("support", "help"):
                    subj = [u for u in doc.tokens if u.head == t.i and u.dep.startswith("nsubj")]
                    if not subj or not _AI_SUBJECT.search(self._subtree_text(doc, tmap, subj[0].i)):
                        continue
                found.append(("fav", "lemma", s, e))
            elif t.pos == "VERB" and t.lemma in self.unfav_lemmas:
                found.append(("unfav", "lemma", s, e))
            elif t.pos == "VERB" and t.lemma in self.up_lemmas:
                found.append(("up", "lemma", s, e))
            elif t.pos == "VERB" and t.lemma in self.down_lemmas:
                found.append(("down", "lemma", s, e))
            elif low in _COMPARATIVES_UP and t.pos in ("ADJ", "ADV", "DET", "NOUN"):
                found.append(("up", "comp", s, e))
            elif low in _COMPARATIVES_DOWN and t.pos in ("ADJ", "ADV", "DET", "VERB"):
                found.append(("down", "comp", s, e))
        # perception-only favourable words
        for m in re.finditer(r"\b(?:useful|helpful|satisfied|satisfaction)\b", seg, re.I):
            if free(m.start(), m.end()) and _PERCEPTION_CONTEXT.search(full):
                found.append(("fav", "perception", m.start(), m.end()))
        if not found:
            return None, None, cues, False
        found.sort(key=lambda x: (x[2], x[3]))
        pols: list[str] = []
        low_conf = False
        self_report = False
        for kind, how, s, e in found:
            cues.append({"text": seg[s:e], "start": base + off + s, "end": base + off + e,
                         "rule": f"DIR_{kind.upper()}_{how.upper()}"})
            if kind == "fav":
                pols.append("positive")
                if how == "perception" or "helpful" in seg[s:e].lower():
                    self_report = True
            elif kind == "unfav":
                pols.append("negative")
            else:
                outcome, fallback = self._outcome_of(doc, tmap, toks, base + off + s, seg, s)
                if self.ambiguous.search(outcome) and not self.undesirable.search(outcome):
                    pols.append("unclear")
                else:
                    undesirable = bool(self.undesirable.search(outcome))
                    up = kind == "up"
                    pols.append("negative" if up == undesirable else "positive")
                low_conf = low_conf or fallback
        # comparator inversion: subject of the cue is the control/comparison condition
        inv = False
        first_cue_start = found[0][2]
        pre = seg[:first_cue_start]
        if self.control_subject.search(pre) and not re.search(r"\b(?:than|compared|versus|vs)\b", pre, re.I):
            inv = True
            pols = [{"positive": "negative", "negative": "positive"}.get(p, p) for p in pols]
        # negation in front of a cue turns the polarity into "null"
        negated = any(_NEG_WORDS.search(seg[max(0, s - 25):s]) and not re.search(r"not\s+only", seg[max(0, s - 25):s], re.I)
                      for _, _, s, _ in found[:1])
        if negated:
            return "null", "high", cues, self_report
        non_unclear = {p for p in pols if p != "unclear"}
        if not non_unclear:
            return "unclear", None, cues, self_report
        if len(non_unclear) > 1:
            return "mixed", "medium", cues, self_report
        pol = next(iter(non_unclear))
        if self_report:
            conf = "medium"
        elif low_conf or inv and not toks:
            conf = "low"
        elif any(k in ("fav", "unfav") and h == "phrase" for k, h, _, _ in found) or stat_or_sig:
            conf = "high"
        else:
            conf = "medium"
        return pol, conf, cues, self_report

    def _outcome_of(self, doc: TextDoc, tmap: dict[int, Tok], toks: list[Tok], abs_start: int,
                    seg: str, rel_start: int) -> tuple[str, bool]:
        """Text of the outcome a change cue modifies, and whether the nearest-noun fallback was used."""
        cue = next((t for t in doc.tokens if t.start == abs_start), None)
        if cue is None:
            for t in doc.tokens:
                if t.start <= abs_start < t.end:
                    cue = t
                    break
        if cue is not None:
            if cue.pos == "VERB":
                kids = [u for u in doc.tokens if u.head == cue.i]
                for dep in ("dobj", "nsubjpass", "nsubj", "attr"):
                    k = next((u for u in kids if u.dep == dep), None)
                    if k:
                        return self._subtree_text(doc, tmap, k.i).lower(), False
            else:
                head = tmap.get(cue.head)
                if head is not None and head.i != cue.i:
                    if cue.dep in ("amod", "det", "quantmod", "advmod", "npadvmod", "acomp") and head.pos in ("NOUN", "PROPN"):
                        return self._subtree_text(doc, tmap, head.i).lower(), False
                    kids = [u for u in doc.tokens if u.head == head.i]
                    k = next((u for u in kids if u.dep in ("nsubj", "nsubjpass")), None)
                    if k:
                        return self._subtree_text(doc, tmap, k.i).lower(), False
                    if head.pos in ("NOUN", "PROPN"):
                        return self._subtree_text(doc, tmap, head.i).lower(), False
            near = [t for t in doc.tokens if t.pos in ("NOUN", "PROPN") and abs(t.i - cue.i) <= 6]
            if near:
                near.sort(key=lambda t: (abs(t.i - cue.i), t.i))
                return near[0].lower, True
        return seg.lower(), True

    # ------------------------------------------------------------------ record analysis
    def analyze_record(self, abstract: TextDoc, *, design: dict[str, Any] | None = None,
                       outcome_ents: Sequence[dict[str, Any]] = (),
                       sample_matches: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
        """Analyse every sentence of one abstract and the record-level features.

        ``design``: ``{"design_labels": [ids or {label,...}], "design_primary", "design_confidence"}``.
        ``outcome_ents``: spaCy entities (``start``, ``end``, ``label``, ``id``).
        ``sample_matches``: output of ``DesignClassifier.extract_sample_sizes``.
        Returns ``{"sentences": [...], "record": {...}}`` (shape: claim_cues ``output_shape``).
        """
        design = design or {"design_labels": [], "design_primary": "unclassified", "design_confidence": "unclassified"}
        labels = {self.legacy.get(x if isinstance(x, str) else x["label"], x if isinstance(x, str) else x["label"])
                  for x in design.get("design_labels", [])}
        primary = self.legacy.get(design.get("design_primary", "unclassified"), design.get("design_primary", "unclassified"))
        dconf = design.get("design_confidence", "unclassified")
        is_review = bool(labels & REVIEW)
        text = matching_copy(abstract.text)
        tmap = self._tokmap(abstract)
        n = len(abstract.sentences)
        heading_role: str | None = None
        by_sent: dict[int, list[Tok]] = {}
        for t in abstract.tokens:
            by_sent.setdefault(t.sent, []).append(t)
        method_sents = {m["sent"] for m in sample_matches if m["unit_family"] == "human_participants"}
        sentences: list[dict[str, Any]] = []
        for i, (s, e) in enumerate(abstract.sentences):
            seg = text[s:e]
            toks = by_sent.get(i, [])
            hm = self.heading_rx.match(seg)
            if hm and hm.group("heading").strip().upper() in self.heading_map:
                heading_role = self.heading_map[hm.group("heading").strip().upper()]
            elif hm is None and heading_role is None:
                pass
            has_dm = bool(re.search(r"\d", seg)) or bool(re.search(r"\b(?:sample|participant|data|instrument|survey|interview)", seg, re.I))
            r = self._role(seg, s, toks, heading_role if heading_role else None, is_review, i, n, has_dm)
            if hm is None and heading_role and r["role_basis"] == "cue" and False:
                pass
            if hm is None and heading_role and r["role_basis"] == "position":
                r.update(role=heading_role, role_basis="heading", role_confidence="high")
            elif hm is None and heading_role and r["role_basis"] == "cue" and r["role"] in ("background", "method") \
                    and heading_role in ("finding", "interpretation", "recommendation", "limitation"):
                r.update(role=heading_role, role_basis="heading", role_confidence="high")
            role = r["role"]
            vclass, vcues, causal_strong = self._verb_class(seg, toks, s)
            hn = self.hedge_fn(abstract.text[s:e])
            hedges = [{"text": c["text"], "start": s + c["start"], "end": s + c["end"]} for c in hn["hedges"] if c["start"] is not None]
            boosters = [{"text": c["text"], "start": s + c["start"], "end": s + c["end"]} for c in hn["boosters"] if c["start"] is not None]
            # statistical exception for 'significant(ly)'
            stat = bool(self.statistic.search(seg))
            boosters = [b for b in boosters if not (b["text"].lower().startswith("significan") and (
                stat or re.search(r"\bsignificant(?:ly)?\s+(?:\S+\s+){0,3}(?:different|difference|differences|higher|lower|effect|predictor|correlation|association)",
                                  seg[b["start"] - s:], re.I)))]
            negs = []
            for c in hn["negations"]:
                if c["start"] is None:
                    continue
                if c["text"].lower() == "without":
                    continue
                if re.match(r"no[- ](?:ai|treatment|intervention)\b", seg[c["start"]:c["start"] + 15], re.I):
                    continue
                if re.match(r"no\s+control\s+group", seg[c["start"]:c["start"] + 16], re.I):
                    continue
                negs.append({"text": c["text"], "start": s + c["start"], "end": s + c["end"],
                             "scope_end": (s + c["scope_end"]) if c.get("scope_end") is not None else s + c["end"]})
            direction = interp = None
            dconf_s = None
            dcues: list[dict[str, Any]] = []
            self_report = False
            if role in ("finding", "interpretation", "recommendation"):
                d, dc, dcues, self_report = self._clause_directions(abstract, tmap, seg, s, toks)
                if role == "finding":
                    direction, dconf_s = d, dc
                else:
                    interp = d if d != "unclear" else None
                    dconf_s = dc
            cue_spans = [(c["start"], c["end"]) for c in vcues + dcues]
            negated = False
            for ng in negs:
                if not cue_spans or any(ng["start"] <= a < ng["scope_end"] or (ng["start"] <= a <= ng["scope_end"]) for a, _ in cue_spans):
                    negated = True
            if re.search(r"\bnot\s+only\b", seg, re.I) and len(negs) == 0:
                negated = False
            if direction == "null" and (self.null_phrase.search(seg) or any(r.search(seg) for r in self.null_regex)) \
                    and (self.null_phrase.search(seg) or negs):
                negated = negated or bool(negs)
            hedged = bool(hedges) and role in FINDING_ROLES
            comp = self.comparator.search(seg)
            mcues = []
            for kind, rx in self.measure.items():
                for m in rx.finditer(seg):
                    mcues.append({"type": kind, "text": m.group(0), "start": s + m.start(), "end": s + m.end()})
            if self_report and not any(m["type"] == "self_report" for m in mcues):
                mcues.append({"type": "self_report", "text": "", "start": s, "end": s})
            outcome_ids = sorted({x["id"] for x in outcome_ents if x["label"] == "LEARNING_OUTCOME" and x["id"]
                                  and s <= x["start"] and x["end"] <= e})
            sentences.append({
                "sent": i, "start": s, "end": e, "role": role, "role_basis": r["role_basis"],
                "role_confidence": r["role_confidence"], "secondary_role": r["secondary_role"],
                "role_cues": r["role_cues"], "verb_class": vclass, "verb_cues": vcues,
                "causal_strong": causal_strong, "direction": direction,
                "interpretation_direction": interp, "direction_cues": dcues,
                "direction_confidence": dconf_s, "hedged": hedged, "hedges": hedges,
                "boosted": bool(boosters), "boosters": boosters, "negated": negated,
                "negation_cues": negs, "outcome_entities": outcome_ids,
                "comparator_text": comp.group(0) if comp else None,
                "measure_type_cues": mcues, "flags": [], "rules_version": self.version,
            })
        return {"sentences": sentences, "record": self._record(abstract, text, sentences, labels, primary, dconf,
                                                                 sample_matches, method_sents)}

    # ------------------------------------------------------------------ record level
    def _record(self, abstract: TextDoc, text: str, sents: list[dict[str, Any]], labels: set[str],
                primary: str, dconf: str, sample_matches: Sequence[dict[str, Any]],
                method_sents: set[int]) -> dict[str, Any]:
        structured = any(self.heading_rx.match(text[s["start"]:s["end"]]) and
                         self.heading_rx.match(text[s["start"]:s["end"]]).group("heading").strip().upper() in self.heading_map
                         for s in sents)
        # record direction
        fdirs = [s["direction"] for s in sents if s["role"] == "finding" and s["direction"]]
        record_direction = self.record_direction(fdirs)
        # outcome directions
        outcomes: dict[str, list[dict[str, Any]]] = {}
        for s in sents:
            if s["role"] == "finding" and s["direction"]:
                for oid in s["outcome_entities"]:
                    outcomes.setdefault(oid, []).append(s)
        order = {"low": 0, "medium": 1, "high": 2}
        outcome_directions = [{"outcome": oid, "direction": self.record_direction([x["direction"] for x in ss]),
                               "sentence_ids": [x["sent"] for x in ss],
                               "confidence": min((x["direction_confidence"] or "low" for x in ss), key=lambda c: order[c])}
                              for oid, ss in sorted(outcomes.items())]
        lim = [s for s in sents if s["role"] == "limitation"]
        lim_sub = sorted({k for s in lim for k, rx in self.lim_sub.items() if rx.search(text[s["start"]:s["end"]])})
        # no comparison group cue
        has_within = any(self.within_group.search(text[s["start"]:s["end"]]) or re.search(r"pre-?test|post-?test", text[s["start"]:s["end"]], re.I) for s in sents)
        has_comp = any(self.comparator.search(text[s["start"]:s["end"]]) for s in sents)
        no_comp = has_within and not has_comp
        sem = bool(self.sem_phrase.search(text) or self.sem_case.search(abstract.text))
        scoped = [s for s in sents if s["role"] in ("objective", "method", "finding")]
        longi = any(self.long_phrase.search(text[s["start"]:s["end"]]) or any(r.search(text[s["start"]:s["end"]]) for r in self.long_regex)
                    for s in scoped)
        mtypes = sorted({m["type"] for s in sents for m in s["measure_type_cues"]})
        # sample sizes (participants only, method or finding sentences)
        role_of = {s["sent"]: s["role"] for s in sents}
        cands = [m for m in sample_matches if m["unit_family"] == "human_participants"
                 and role_of.get(m["sent"]) in ("method", "finding", "objective")]
        n_value = max((m["value"] for m in cands), default=None)
        # flags per sentence
        exp = bool(labels & EXPERIMENTAL)
        rev = bool(labels & REVIEW)
        qe_no_rct = "quasi_experimental" in labels and "randomized_controlled_trial" not in labels
        rec_flags: set[str] = set()
        for s in sents:
            if s["role"] in FINDING_ROLES and s["verb_class"] == "causal" and s["causal_strong"] and not s["negated"]:
                f: list[str] = []
                if not exp and not rev and primary != "unclassified" and dconf in ("high", "medium"):
                    f.append("causal_language_nonexperimental")
                if primary == "unclassified" or dconf == "low":
                    f.append("causal_language_design_uncertain")
                if qe_no_rct and no_comp:
                    f.append("causal_language_no_comparison_cue")
                if rev:
                    f.append("causal_language_review_report")
                s["flags"] = f
                rec_flags.update(f)
        interp_pos = any(s["role"] in ("interpretation", "recommendation") and s["interpretation_direction"] == "positive"
                         and s["direction_confidence"] in ("high", "medium") for s in sents)
        if record_direction in ("null", "negative") and interp_pos:
            rec_flags.add("interpretation_direction_differs")
        if any(s["boosted"] and s["role"] in ("interpretation", "recommendation") for s in sents):
            rec_flags.add("booster_in_interpretation")
        f_with_dir = [s for s in sents if s["role"] == "finding" and s["direction"] not in (None, "unclear")]
        if f_with_dir and all({m["type"] for m in s["measure_type_cues"]} == {"self_report"} for s in f_with_dir) and any(
                s["role"] == "interpretation" and re.search(r"\b(?:effective|effectiveness|improv\w*|enhanc\w*)\b", text[s["start"]:s["end"]], re.I)
                for s in sents):
            rec_flags.add("perception_as_outcome")
        return {
            "structured_abstract": structured, "record_direction": record_direction,
            "outcome_directions": outcome_directions, "limitation_sentence_present": bool(lim),
            "limitation_subtypes": lim_sub,
            "future_work_sentence_ids": [s["sent"] for s in sents if s["role"] == "future_work"],
            "no_comparison_group_cue": no_comp, "sem_context": sem, "longitudinal_cue": longi,
            "measure_types": mtypes, "n_participants_max": n_value, "record_flags": sorted(rec_flags),
            "claim_rules_version": self.version,
        }

    @staticmethod
    def record_direction(sentence_directions: Sequence[str]) -> str:
        """Record-level direction from finding-sentence directions (claim_cues ``record_level``)."""
        if not sentence_directions:
            return "not_stated"
        rest = [d for d in sentence_directions if d != "unclear"]
        if not rest:
            return "unclear"
        if "mixed" in rest or len(set(rest)) > 1:
            return "mixed"
        return rest[0]


def n_band(value: int | None, design_group: str) -> str:
    """Evidence-profile N band (evidence_profile_spec ``by_n_band``): counts only, never pooled."""
    if value is None:
        return "not_applicable" if design_group in ("review", "non_empirical") else "not_reported"
    if value < 30:
        return "lt30"
    if value < 100:
        return "30_99"
    if value < 500:
        return "100_499"
    return "ge500"
