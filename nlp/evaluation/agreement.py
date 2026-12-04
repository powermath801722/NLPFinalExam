"""Agreement between two annotation passes of the EDUINTEL benchmark (pre-adjudication).

Owner: Validation (``nlp-evaluator``). Implements GUIDELINES.md §9 step 4:

* entities: pairwise span F1 (exact; and label-match with at least one shared
  character, which for token-aligned spans is token overlap), id agreement on
  exact matches;
* study design: Cohen's kappa;
* taxonomy: per-category yes/no kappa, macro kappa, Krippendorff's alpha with
  the MASI distance (Passonneau 2006) and exact-set agreement;
* sentence role, finding direction, hedged and negated flags: Cohen's kappa on
  sentences that map one to one between the two passes.

Sentence re-keying: the reference pass uses spaCy parser sentences (ADR-0002).
A sentence of the other pass is mapped to a reference sentence when it is the
only other-pass sentence sharing non-whitespace characters with that reference
sentence and that reference sentence is the only one it overlaps. Everything
else is "not one to one" and is excluded from sentence agreement (and counted).

Uncertainty: percentile bootstrap over DOCUMENTS (records), fixed seed. A
resample where kappa is undefined (p_e = 1) is dropped and counted.

The output holds ids, counts and statistics only; no abstract text.
Every function is deterministic and returns JSON-serialisable built-ins.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from typing import Callable, Hashable, Iterable, Mapping, Sequence

from nlp.evaluation import metrics as M
from nlp.evaluation.split import canonical_id

ROUND = 4
DISCLOSURE = "AI-assisted reference labels, not human gold"


def _r(x: float | None) -> float | None:
    return None if x is None else round(float(x), ROUND)


# ------------------------------------------------------------------ set distances


def masi_distance(a: Iterable[Hashable], b: Iterable[Hashable]) -> float:
    """MASI distance (Passonneau 2006) with NLTK 3.9.4's monotonicity weights.

    ``1 - J * m`` with Jaccard J and m = 1 (identical), 0.67 (one set contains
    the other), 0.33 (overlap without containment) or 0 (disjoint). Two empty
    sets have distance 0. Matches ``nltk.metrics.distance.masi_distance``.
    """
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 0.0
    inter, union = len(sa & sb), len(sa | sb)
    if sa == sb:
        m = 1.0
    elif inter == min(len(sa), len(sb)):
        m = 0.67
    elif inter > 0:
        m = 0.33
    else:
        m = 0.0
    return 1.0 - inter / union * m


def nominal_distance(a: Hashable, b: Hashable) -> float:
    """0 when equal, else 1."""
    return 0.0 if a == b else 1.0


def krippendorff_alpha(a: Sequence[Hashable], b: Sequence[Hashable],
                       distance: Callable[[Hashable, Hashable], float] = nominal_distance) -> dict:
    """Krippendorff's alpha for two coders, no missing values.

    alpha = 1 - D_o / D_e, with D_o the mean distance between the two values of
    each unit and D_e the mean distance over all ordered pairs of distinct
    positions among the 2n pooled values (Krippendorff 2011, "Computing
    Krippendorff's alpha-reliability"). ``alpha`` is None when D_e is 0.
    """
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty value lists")
    n = len(a)
    d_o = sum(distance(x, y) for x, y in zip(a, b)) / n
    pooled = list(a) + list(b)
    # group identical values so the O(N^2) sum runs over distinct values
    keys: list[Hashable] = []
    counts: Counter = Counter()
    for v in pooled:
        k = v if not isinstance(v, (set, frozenset)) else frozenset(v)
        if k not in counts:
            keys.append(k)
        counts[k] += 1
    total = 0.0
    for i, ki in enumerate(keys):
        for kj in keys[i + 1:]:
            total += 2 * counts[ki] * counts[kj] * distance(ki, kj)
    big_n = 2 * n
    d_e = total / (big_n * (big_n - 1))
    if math.isclose(d_e, 0.0):
        return {"n": n, "alpha": None, "d_observed": _r(d_o), "d_expected": _r(d_e), "undefined": True}
    return {"n": n, "alpha": _r(1 - d_o / d_e), "d_observed": _r(d_o), "d_expected": _r(d_e),
            "undefined": False}


# --------------------------------------------------------------------- bootstrap


def bootstrap_docs(docs: Sequence, statistic: Callable[[Sequence], float | None],
                   n_boot: int = 1000, alpha: float = 0.05, seed: int = 13) -> dict:
    """Percentile bootstrap over documents that tolerates undefined statistics.

    Same resampling and percentile rule as ``metrics.bootstrap_ci``; resamples
    whose statistic is None are dropped and reported as ``n_undefined``.
    """
    if not docs:
        raise ValueError("no documents to bootstrap")
    rng = random.Random(seed)
    n = len(docs)
    stats, undefined = [], 0
    for _ in range(n_boot):
        v = statistic([docs[rng.randrange(n)] for _ in range(n)])
        if v is None:
            undefined += 1
        else:
            stats.append(float(v))
    stats.sort()
    point = statistic(docs)
    if len(stats) < 2:
        return {"point": _r(point), "lo": None, "hi": None, "n_docs": n, "n_boot": n_boot,
                "n_undefined": undefined, "seed": seed, "method": "percentile bootstrap over documents"}
    k = int(math.floor(alpha / 2 * len(stats)))
    return {"point": _r(point), "lo": _r(stats[k]), "hi": _r(stats[len(stats) - 1 - k]), "n_docs": n,
            "n_boot": n_boot, "n_undefined": undefined, "seed": seed,
            "method": "percentile bootstrap over documents"}


def _kappa_stat(docs: Sequence[Sequence[tuple]]) -> float | None:
    pairs = [p for d in docs for p in d]
    if not pairs:
        return None
    return M.cohen_kappa([p[0] for p in pairs], [p[1] for p in pairs])["kappa"]


def kappa_with_ci(doc_pairs: Sequence[Sequence[tuple]], n_boot: int, seed: int) -> dict:
    """Cohen's kappa over items pooled from documents, with a document bootstrap CI.

    ``doc_pairs``: one list of (label_a, label_b) per document (documents with
    no items are kept, so the resample size stays the number of documents).
    """
    pairs = [p for d in doc_pairs for p in d]
    if not pairs:
        return {"n": 0, "kappa": None, "undefined": True, "ci95": None}
    k = M.cohen_kappa([p[0] for p in pairs], [p[1] for p in pairs])
    ci = bootstrap_docs(list(doc_pairs), _kappa_stat, n_boot=n_boot, seed=seed)
    return {**k, "n_docs": sum(1 for d in doc_pairs if d),
            "ci95": {"lo": ci["lo"], "hi": ci["hi"], "n_boot": n_boot, "seed": seed,
                     "n_undefined_resamples": ci["n_undefined"], "method": ci["method"]},
            "confusion": M.confusion_matrix([p[0] for p in pairs], [p[1] for p in pairs])["by_label"]}


# --------------------------------------------------------------- sentence mapping


def _nws(text: str, start: int, end: int) -> int:
    return sum(not c.isspace() for c in text[start:end]) if end > start else 0


def _shared(text: str, x: Mapping, y: Mapping) -> int:
    return _nws(text, max(x["start"], y["start"]), min(x["end"], y["end"]))


def map_sentences(text: str, ref: Sequence[Mapping], other: Sequence[Mapping]) -> dict:
    """Map ``other`` sentences onto ``ref`` sentences by shared non-whitespace characters.

    Returns ``{"one_to_one": [j or None per ref sentence], "max_overlap": [j or
    None per ref sentence], "kinds": Counter-like dict}``. ``one_to_one[i]`` is
    set only when exactly one other sentence overlaps ref ``i`` and it overlaps
    no other ref sentence. ``max_overlap[i]`` is the other sentence with the
    largest overlap (earliest on ties), used only to project labels for
    adjudication, never for agreement.
    """
    one, best, kinds = [], [], Counter()
    for i, s in enumerate(ref):
        ov = [(_shared(text, s, o), j) for j, o in enumerate(other)]
        ov = [(n, j) for n, j in ov if n > 0]
        best.append(max(ov, key=lambda t: (t[0], -t[1]))[1] if ov else None)
        if len(ov) == 1:
            j = ov[0][1]
            if not any(_shared(text, r, other[j]) > 0 for k, r in enumerate(ref) if k != i):
                one.append(j)
                kinds["one_to_one"] += 1
                continue
            kinds["other_sentence_spans_several_ref_sentences"] += 1
        elif len(ov) > 1:
            kinds["ref_sentence_split_in_other"] += 1
        else:
            kinds["no_overlap"] += 1
        one.append(None)
    return {"one_to_one": one, "max_overlap": best, "kinds": dict(sorted(kinds.items()))}


# -------------------------------------------------------------------- components


def _span3(raw: Iterable[Sequence]) -> list[tuple[int, int, str]]:
    return sorted((int(s[0]), int(s[1]), str(s[2])) for s in raw)


def entity_agreement(a_rows: Sequence[Mapping], b_rows: Sequence[Mapping], labels: Sequence[str],
                     n_boot: int, seed: int) -> dict:
    """Span F1 between passes (A as reference; F1 is symmetric), with document CIs."""
    a_docs = [_span3(r["entities"]) for r in a_rows]
    b_docs = [_span3(r["entities"]) for r in b_rows]
    out: dict = {"n_docs": len(a_rows), "n_spans_a": sum(map(len, a_docs)),
                 "n_spans_b": sum(map(len, b_docs)), "labels": list(labels)}
    for mode in ("exact", "overlap"):
        res = M.span_prf(a_docs, b_docs, mode, labels)
        per_doc = []
        for ga, gb in zip(a_docs, b_docs):
            m, fp, fn = M.match_spans(ga, gb, mode)
            per_doc.append((len(m), len(fp), len(fn)))
        ci = bootstrap_docs(per_doc, M.pooled_f, n_boot=n_boot, seed=seed)
        out[mode] = {"f1": res["micro"]["f"], "tp": res["micro"]["tp"],
                     "only_a": res["micro"]["fn"], "only_b": res["micro"]["fp"],
                     "ci95": {"lo": ci["lo"], "hi": ci["hi"], "n_boot": n_boot, "seed": seed,
                              "method": ci["method"]},
                     "per_label": {k: {"f1": v["f"], "n_a": v["support"], "n_b": v["n_pred"]}
                                   for k, v in res["per_label"].items()}}
    unl_a = [[(s, e, "SPAN") for s, e, _ in d] for d in a_docs]
    unl_b = [[(s, e, "SPAN") for s, e, _ in d] for d in b_docs]
    out["exact_unlabelled_f1"] = M.span_prf(unl_a, unl_b, "exact")["micro"]["f"]
    # canonical-id agreement on exact matches
    same = diff = 0
    both_new = 0
    for ra, rb in zip(a_rows, b_rows):
        ida = {(int(s[0]), int(s[1]), s[2]): s[3] for s in ra["entities"]}
        idb = {(int(s[0]), int(s[1]), s[2]): s[3] for s in rb["entities"]}
        for k in ida.keys() & idb.keys():
            x, y = ida[k], idb[k]
            if str(x).startswith("new:") and str(y).startswith("new:"):
                both_new += 1
            if x == y:
                same += 1
            else:
                diff += 1
    n_ex = same + diff
    out["canonical_id_agreement"] = {
        "n_exact_matches": n_ex, "same_id": same, "share_same": _r(same / n_ex) if n_ex else None,
        "n_both_new_ids": both_new,
        "note": "ids prefixed 'new:' are free-text keys chosen by each annotator; differences "
                "between two new: ids are naming differences, not concept disagreements"}
    return out


def design_agreement(a_rows: Sequence[Mapping], b_rows: Sequence[Mapping], n_boot: int, seed: int) -> dict:
    docs = [[(ra["study_design"], rb["study_design"])] for ra, rb in zip(a_rows, b_rows)]
    return kappa_with_ci(docs, n_boot, seed)


def _tax_set(r: Mapping) -> frozenset:
    return frozenset(r["taxonomy"])


def taxonomy_agreement(a_rows: Sequence[Mapping], b_rows: Sequence[Mapping], categories: Sequence[str],
                       n_boot: int, seed: int) -> dict:
    """Per-category kappa, macro kappa over the categories, alpha (MASI), exact-set share.

    ``none`` is kept as its own value: the set {"none"} is disjoint from every
    category set (MASI distance 1).
    """
    sa = [_tax_set(r) for r in a_rows]
    sb = [_tax_set(r) for r in b_rows]
    per = {}
    for c in list(categories) + ["none"]:
        docs = [[(c in x, c in y)] for x, y in zip(sa, sb)]
        k = kappa_with_ci(docs, n_boot, seed)
        k.pop("confusion", None)
        per[c] = {**k, "n_a": sum(c in x for x in sa), "n_b": sum(c in y for y in sb)}

    def macro(docs: Sequence) -> float | None:
        xs = [d[0] for d in docs]
        ys = [d[1] for d in docs]
        vals = [M.cohen_kappa([c in x for x in xs], [c in y for y in ys])["kappa"] for c in categories]
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None

    def alpha_stat(docs: Sequence) -> float | None:
        return krippendorff_alpha([d[0] for d in docs], [d[1] for d in docs], masi_distance)["alpha"]

    docs = list(zip(sa, sb))
    defined = [c for c in categories if per[c]["kappa"] is not None]
    mk = bootstrap_docs(docs, macro, n_boot=n_boot, seed=seed)
    al = krippendorff_alpha(sa, sb, masi_distance)
    al_ci = bootstrap_docs(docs, alpha_stat, n_boot=n_boot, seed=seed)
    ci = lambda c: {"lo": c["lo"], "hi": c["hi"], "n_boot": n_boot, "seed": seed,  # noqa: E731
                    "n_undefined_resamples": c["n_undefined"], "method": c["method"]}
    return {"n_docs": len(sa), "per_category": per,
            "macro_kappa": {"value": _r(macro(docs)), "n_categories_defined": len(defined),
                            "n_categories": len(categories),
                            "definition": "unweighted mean of per-category yes/no kappa over the "
                                          "18 categories with defined kappa ('none' excluded)",
                            "ci95": ci(mk)},
            "krippendorff_alpha_masi": {**al, "distance": "MASI (NLTK 3.9.4 weights 1/0.67/0.33/0)",
                                        "ci95": ci(al_ci)},
            "exact_set_agreement": _r(sum(x == y for x, y in docs) / len(docs)),
            "mean_labels_a": _r(sum(map(len, sa)) / len(sa)),
            "mean_labels_b": _r(sum(map(len, sb)) / len(sb))}


def sentence_agreement(a_rows: Sequence[Mapping], b_rows: Sequence[Mapping], n_boot: int, seed: int) -> dict:
    """Role, direction and flag kappa on one-to-one mapped sentences (A = spaCy reference)."""
    kinds: Counter = Counter()
    n_a = n_b = 0
    roles, dirs, hedged, negated = [], [], [], []
    unmapped: list[dict] = []
    n_finding_a_only = n_finding_b_only = 0
    for ra, rb in zip(a_rows, b_rows):
        mp = map_sentences(ra["text"], ra["sentences"], rb["sentences"])
        kinds.update(mp["kinds"])
        n_a += len(ra["sentences"])
        n_b += len(rb["sentences"])
        dr, dd, dh, dn = [], [], [], []
        for i, j in enumerate(mp["one_to_one"]):
            sa = ra["sentences"][i]
            if j is None:
                unmapped.append({"record_id": canonical_id(ra["record_id"]), "start": sa["start"],
                                 "end": sa["end"]})
                continue
            sb = rb["sentences"][j]
            dr.append((sa["role"], sb["role"]))
            if sa["role"] == "finding" and sb["role"] == "finding":
                dd.append((sa["direction"], sb["direction"]))
            n_finding_a_only += sa["role"] == "finding" and sb["role"] != "finding"
            n_finding_b_only += sb["role"] == "finding" and sa["role"] != "finding"
            if isinstance(sa["hedged"], bool) and isinstance(sb["hedged"], bool):
                dh.append((sa["hedged"], sb["hedged"]))
            if isinstance(sa["negated"], bool) and isinstance(sb["negated"], bool):
                dn.append((sa["negated"], sb["negated"]))
        roles.append(dr)
        dirs.append(dd)
        hedged.append(dh)
        negated.append(dn)
    n_mapped = sum(map(len, roles))
    role_no_unsure = [[p for p in d if "unsure" not in p] for d in roles]
    return {
        "reference_segmentation": "spaCy parser sentences (pass A; ADR-0002)",
        "n_sentences_a": n_a, "n_sentences_b": n_b, "n_mapped_one_to_one": n_mapped,
        "n_not_one_to_one": n_a - n_mapped, "mapping_kinds": dict(sorted(kinds.items())),
        "not_one_to_one": unmapped,
        "role": kappa_with_ci(roles, n_boot, seed),
        "role_excluding_unsure": {k: v for k, v in kappa_with_ci(role_no_unsure, n_boot, seed).items()
                                  if k != "confusion"},
        "direction": {**kappa_with_ci(dirs, n_boot, seed),
                      "scope": "mapped sentences that both passes label 'finding'",
                      "n_finding_a_only": n_finding_a_only, "n_finding_b_only": n_finding_b_only},
        "hedged": kappa_with_ci(hedged, n_boot, seed),
        "negated": kappa_with_ci(negated, n_boot, seed),
    }


def compute_agreement(a_rows: Sequence[Mapping], b_rows: Sequence[Mapping], *, entity_labels: Sequence[str],
                      categories: Sequence[str], n_boot: int = 1000, seed: int = 13,
                      exclude_ids: Iterable[str] = ()) -> dict:
    """All pre-adjudication agreement figures; rows are paired by canonical record id.

    Raises if the two passes do not cover the same records or annotate different texts.
    """
    excl = {canonical_id(i) for i in exclude_ids}
    a = {canonical_id(r["record_id"]): r for r in a_rows}
    b = {canonical_id(r["record_id"]): r for r in b_rows}
    if set(a) != set(b):
        raise ValueError(f"passes cover different records: {sorted(set(a) ^ set(b))[:5]}")
    ids = sorted(k for k in a if k not in excl)
    for k in ids:
        if a[k]["text_sha256"] != b[k]["text_sha256"]:
            raise ValueError(f"{k}: the passes annotated different texts")
    ra = [a[k] for k in ids]
    rb = [b[k] for k in ids]
    return {"n_records": len(ids), "excluded_records": sorted(excl),
            "entities": entity_agreement(ra, rb, entity_labels, n_boot, seed),
            "study_design": design_agreement(ra, rb, n_boot, seed),
            "taxonomy": taxonomy_agreement(ra, rb, categories, n_boot, seed),
            "sentences": sentence_agreement(ra, rb, n_boot, seed)}


# ------------------------------------------------------------------------- CLI

NON_ENGLISH_DEFAULT = ("W7216583169", "W7217592056")


def _read_jsonl(path) -> list[dict]:
    import json
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def agreement_report(bench_dir, *, n_boot: int = 1000, seed: int = 13,
                     non_english: Sequence[str] = NON_ENGLISH_DEFAULT) -> dict:
    """agreement.json payload for ``bench_dir`` (pass_a.jsonl vs pass_b.jsonl); no abstract text."""
    import hashlib
    import json
    from pathlib import Path

    from nlp.evaluation.run_eval import SCORED_ENTITY_LABELS

    bench = Path(bench_dir)
    root = bench.parents[2]
    a_rows = _read_jsonl(bench / "pass_a.jsonl")
    b_rows = _read_jsonl(bench / "pass_b.jsonl")
    with open(root / "data" / "metadata" / "taxonomy.json", encoding="utf-8") as f:
        cats = [c["id"] for c in json.load(f)["categories"]]
    full = compute_agreement(a_rows, b_rows, entity_labels=SCORED_ENTITY_LABELS, categories=cats,
                             n_boot=n_boot, seed=seed)
    en_only = compute_agreement(a_rows, b_rows, entity_labels=SCORED_ENTITY_LABELS, categories=cats,
                                n_boot=n_boot, seed=seed, exclude_ids=non_english)
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    return {
        "schema": "eduintel.annotation_agreement", "version": "1.0.0",
        "stage": "pre-adjudication",
        "between": "pass A (Validation, AI) vs pass B (Quality, AI): agreement between two AI-assisted "
                   "passes, not human inter-annotator agreement",
        "label_provenance": DISCLOSURE,
        "pass_a_sha256": sha(bench / "pass_a.jsonl"), "pass_b_sha256": sha(bench / "pass_b.jsonl"),
        "guidelines_version": a_rows[0].get("guidelines"),
        "definitions": {
            "kappa": "Cohen's kappa = (p_o - p_e) / (1 - p_e) (Cohen 1960, doi:10.1177/001316446002000104)",
            "span_f1_exact": "pairwise F1, pass A as reference (F1 is symmetric): same start, end and label",
            "span_f1_overlap": "same label and at least one shared character (spans are token-aligned, "
                               "so this is label-match at the token-overlap level); each span matched once",
            "alpha_masi": "Krippendorff's alpha with MASI set distance, cross-checked against "
                          "nltk.metrics.agreement.AnnotationTask.alpha (NLTK 3.9.4)",
            "ci95": "percentile bootstrap over records (documents), n_boot and seed as stated",
            "sentence_mapping": "pass B sentences (regex split) re-keyed onto pass A spaCy parser sentences "
                                "(ADR-0002) by shared non-whitespace characters; only one-to-one pairs count",
        },
        "bootstrap": {"n_boot": n_boot, "seed": seed},
        "all_records": full,
        "english_only": {"excluded_records": sorted(non_english), "entities": en_only["entities"],
                         "n_records": en_only["n_records"]},
    }


def provenance_payload(agr: Mapping, gold_sha256: str | None, guidelines_sha256: str, *,
                       taxonomy_labels: Sequence[str], design_labels: Sequence[str]) -> dict:
    """PROVENANCE.json for the benchmark gold (read by run_eval); ``labels`` fix the scored label lists."""
    full = agr["all_records"]
    lp = ("AI-assisted reference labels, not human gold (pass A: Validation; pass B: Quality; both AI "
          "agent sessions; adjudicated by Validation, who also wrote pass A; human spot-check n = 0)")
    between = "pass A vs pass B, two AI-assisted passes (not human inter-annotator agreement)"
    s = full["sentences"]
    comps = {
        "entities": {"agreement": {"between": between, "metric": "span_f1", "n": full["entities"]["n_spans_a"],
                                   "value": full["entities"]["exact"]["f1"],
                                   "overlap_f1": full["entities"]["overlap"]["f1"],
                                   "ci95": full["entities"]["exact"]["ci95"]}},
        "study_design": {"agreement": {"between": between, "metric": "cohen_kappa", "n": full["study_design"]["n"],
                                       "value": full["study_design"]["kappa"], "ci95": full["study_design"]["ci95"]}},
        "taxonomy": {"agreement": {"between": between + "; mean of per-category yes/no Cohen's kappa",
                                   "metric": "cohen_kappa", "n": full["taxonomy"]["n_docs"],
                                   "value": full["taxonomy"]["macro_kappa"]["value"],
                                   "alpha_masi": full["taxonomy"]["krippendorff_alpha_masi"]["alpha"]}},
        "sentence_roles": {"agreement": {"between": between + "; one-to-one mapped spaCy sentences",
                                         "metric": "cohen_kappa", "n": s["role"]["n"], "value": s["role"]["kappa"],
                                         "n_not_one_to_one": s["n_not_one_to_one"]}},
        "hedge_negation": {"agreement": {
            flag: {"between": between + "; one-to-one mapped spaCy sentences", "metric": "cohen_kappa",
                   "n": s[flag]["n"], "value": s[flag]["kappa"]} for flag in ("hedged", "negated")}},
    }
    comps["taxonomy"]["labels"] = sorted(taxonomy_labels)
    comps["study_design"]["labels"] = sorted(design_labels)
    for c in comps.values():
        c.update({"label_provenance": lp, "kind": "ai_assisted", "human_spot_check_n": 0})
    return {"split": "benchmark", "guidelines_version": "guidelines-v1.1", "guidelines_sha256": guidelines_sha256,
            "gold_sha256": gold_sha256, "components": comps,
            "finding_direction_agreement": {"between": between, "metric": "cohen_kappa", "n": s["direction"]["n"],
                                            "value": s["direction"]["kappa"]}}


def _main(argv: Sequence[str] | None = None) -> int:
    import argparse
    import json
    from pathlib import Path

    ap = argparse.ArgumentParser(description="Pre-adjudication agreement between benchmark passes A and B.")
    ap.add_argument("--bench", default="data/annotations/benchmark")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args(argv)
    rep = agreement_report(a.bench, n_boot=a.n_boot, seed=a.seed)
    out = Path(a.bench) / "agreement.json"
    out.write_text(json.dumps(rep, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
