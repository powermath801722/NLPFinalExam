"""Throwaway reference implementation of taxonomy v1.0 decision_rules, used only to check the spec.
Not a deliverable: Pipeline owns nlp/classification/taxonomy.py (ADR-0004)."""
import json
import sys

import spacy

nlp = spacy.load("en_core_web_sm")
SPEC = json.load(open(sys.argv[1]))
R = SPEC["decision_rules"]
DASH = {"-", "–", "—", "/"}
POSS = {"'s", "'", "’s", "’"}


def toks(doc):
    out = []
    for t in doc:
        if t.text in DASH or t.text.lower() in POSS:
            continue
        out.append((t.text, t.text.lower(), t.lemma_.lower(), t.sent.start, t.idx))
    return out


_cache = {}


def term_seqs(term):
    if term not in _cache:
        tt = toks(nlp(term))
        _cache[term] = ([x[0] for x in tt], [x[1] for x in tt], [x[2] for x in tt])
    return _cache[term]


def find(term, mode, tk):
    orth, low, lem = term_seqs(term)
    n = len(low)
    hits = []
    for i in range(len(tk) - n + 1):
        span = tk[i:i + n]
        if mode == "case_sensitive":
            ok = [x[0] for x in span] == orth
        elif mode == "surface":
            ok = [x[1] for x in span] == low
        else:
            s_low = [x[1] for x in span]
            s_lem = [x[2] for x in span]
            ok = s_low in (low, lem) or s_lem in (low, lem)
        if ok:
            hits.append((i, i + n, span[0][3]))
    return hits


def contains_any(phrases, tk_sent):
    return any(find(p, "either", tk_sent) for p in phrases)


def classify(text):
    doc = nlp(text)
    tk = toks(doc)
    sents = {}
    for x in tk:
        sents.setdefault(x[3], []).append(x)
    fw = {s for s, t in sents.items() if contains_any(R["suppression"]["future_work_sentences"]["cues"], t)}
    sn = {s for s, t in sents.items() if contains_any(R["suppression"]["scope_negation"]["cues"], t)}
    gates = R["context_gates"]["gates"]
    ctx = R["context_lists"]
    raw = {}
    for c in SPEC["categories"]:
        neg = [h for n in c["negative_terms"] for h in find(n, "either", tk)]
        hits = []
        for st in c["seed_terms"]:
            for (a, b, s) in find(st["term"], st["match"], tk):
                if any(a < nb and na < b for na, nb, _ in neg) or s in fw or s in sn:
                    continue
                g = gates.get(c["id"])
                if st["strength"] == "weak" and g and st["term"] in g["terms"]:
                    if not contains_any(ctx[g["context"]], sents[s]):
                        continue
                hits.append([a, b, s, st["term"], st["strength"]])
        # merge overlapping hits: keep strongest, then longest
        hits.sort(key=lambda h: (h[4] != "strong", -(h[1] - h[0]), h[0]))
        kept = []
        for h in hits:
            if not any(h[0] < k[1] and k[0] < h[1] for k in kept):
                kept.append(h)
        raw[c["id"]] = kept
    # enumeration cap
    per_sent = {}
    for cid, hits in raw.items():
        for h in hits:
            per_sent.setdefault(h[2], set()).add(cid)
    sep = {s: sum(1 for x in tt if x[0] in {",", ";"}) for s, tt in sents.items()}
    out = {}
    for cid, hits in raw.items():
        terms = {}
        for h in hits:
            strength = "weak" if (len(per_sent[h[2]]) >= 4 and sep[h[2]] >= 2) else h[4]
            w = R["scoring"]["weights"]["strong_in_abstract" if strength == "strong" else "weak_in_abstract"]
            if terms.get(h[3], (0,))[0] < w:
                terms[h[3]] = (w, strength)
        ns = sum(1 for v in terms.values() if v[1] == "strong")
        nw = sum(1 for v in terms.values() if v[1] == "weak")
        if not (ns >= 1 or nw >= 2):
            continue
        score = sum(v[0] for v in terms.values())
        nsent = len({h[2] for h in hits})
        conf = "high" if (score >= 4 and ns >= 1 and nsent >= 2) else "medium" if score >= 3 else "low"
        out[cid] = (conf, score, sorted(terms))
    return out


if __name__ == "__main__":
    agree = disagree = 0
    for c in SPEC["categories"]:
        for e in c["examples"]:
            got = classify(e["text"])
            exp = set(e["expected"])
            ok = set(got) == exp
            agree += ok
            disagree += not ok
            flag = "OK  " if ok else "DIFF"
            print(f"{flag} [{c['id']}] {e['text']}\n     expected={sorted(exp)}\n     matcher={ {k: v[0] for k, v in got.items()} } {[v[2] for v in got.values()]}")
    print(f"examples where matcher == annotator expectation: {agree}/{agree + disagree}")
    # extra passing-mention probes
    for t in ["Generative AI raises concerns about privacy, bias, plagiarism and equity in education.",
              "Future research should examine privacy and long-term effects.",
              "Students did not improve their academic performance with the chatbot.",
              "Privacy was beyond the scope of this study."]:
        print("PROBE", t, "->", {k: v[0] for k, v in classify(t).items()})
