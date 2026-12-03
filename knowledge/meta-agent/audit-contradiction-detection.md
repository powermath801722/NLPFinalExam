# Audit procedure: contradiction detection across docs, agents, skills and code

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03

## Why this matters

The Claude Code memory documentation warns that if two instructions contradict each other, "Claude may pick one arbitrarily", and recommends periodically reviewing CLAUDE.md files, nested CLAUDE.md files and `.claude/rules/` for outdated or conflicting instructions. EDUINTEL has many instruction surfaces (CLAUDE.md, 18 agent files, about 30 skills, 13 research docs, the knowledge notes and the code itself), so contradictions are likely to appear as these evolve.

## Step 1: build the claim inventory

For each **fixed fact** (versions, limits, architecture decisions), list every place it is stated:

```bash
# version and pin facts
grep -rnE "nltk[= ]+3\.[0-9]+\.[0-9]+|Pyodide 3[0-9]{2}\.[0-9]+\.[0-9]+|en_core_web_sm[^ ]* 3\.[0-9.]+|PYTHON_VERSION|spaCy 3\.[0-9]" \
  CLAUDE.md docs .claude knowledge scripts netlify.toml requirements.txt 2>/dev/null
# architecture claims that must never appear in positive form
grep -rniE "spacy (runs|in) (the )?browser|nltk\.download\(|systematic review|evidence score|research shows|causes" \
  CLAUDE.md docs .claude knowledge site 2>/dev/null
```

Put the results in a table: *fact → value → file:line*. Any fact with more than one distinct value is a candidate contradiction.

## Step 2: classify each candidate

| Type | Example pattern | Usually |
|---|---|---|
| **Version drift** | build pin vs local venv vs Pyodide lock | Real if both claim to describe the *same* environment |
| **Scope confusion** | "Python runs on Netlify" (true at build) vs "no Python on Netlify" (true at runtime) | Not a contradiction if each statement names its stage; a finding if the stage is omitted |
| **Stale copy** | a knowledge note copies a number that `docs/` later corrected | Real; the newer, cited source wins |
| **Role conflict** | two agents both "own" a file, or a boundary contradicts a responsibility | Real |
| **Instruction vs config** | prompt says "read-only reviewer" but `tools` include `Write` | Real |
| **Code vs doc** | `netlify.toml` command ≠ the documented build command | Real, and usually blocking |
| **Negation false positive** | grep hit on "not a systematic review" | Not a contradiction |

## Step 3: resolve which side is right

1. Find the **primary source** for the fact (official docs, lockfile, PyPI JSON, live measurement), not another project file.
2. Re-check it today (see `verifying-technical-claims.md`).
3. If both project statements are stale, the finding names the correct value and the source.
4. If the two statements describe different stages or environments, the finding is "ambiguous wording". Recommend adding the stage, for example "at build time".

## Step 4: report

Each contradiction becomes one numbered finding citing **both** locations (file:line), the authoritative value with its source and date, the severity (see `finding-severity-rubric.md`) and the owner who should fix it. Meta files the finding; it does not edit the files.

## Known high-risk pairs in EDUINTEL (check every audit)

* `nltk==3.9.4` (build pin, `CLAUDE.md` §2) vs nltk **3.9.2** in the local venv (`docs/nltk-research.md`). This is acceptable only where the text says which environment produced a number.
* The draft `netlify.toml` in `docs/netlify-architecture.md` §4.6 uses `python -m pipeline --snapshot ... --out site` and `PYODIDE_VERSION`, whereas `CLAUDE.md` and `docs/technical-recommendations.md` §4.4 use `python -m pipeline.build`. The real `netlify.toml` must match **one** documented command; flag any mismatch.
* Worker file name: `docs/netlify-architecture.md` §4.6 headers mention `/worker.mjs`, while the roster deliverable is `site/js/pyodide-worker.mjs`. Headers must target the real path.
* "Explorer index below about 1.5 MB" (`docs/technical-recommendations.md` §4.3) vs what the build actually writes; check with a size test.
* spaCy label set: the 7 custom labels in `CLAUDE.md`/the architecture brief vs the 6 listed in the `docs/evaluation-and-benchmarks.md` §2.1 table (which omits DATASET). Confirm every label has a P/R/F1 row.

## Sources

* Claude Code docs, "Write effective instructions" (consistency) and "Audit your instruction files" (`/doctor prompt-audit`, v2.1.283+): https://code.claude.com/docs/en/memory.md. Verified: 2026-12-03.
* Project files cited above: `CLAUDE.md`, `docs/nltk-research.md` (line 4: local NLTK 3.9.2), `docs/netlify-architecture.md` §4.6, `docs/technical-recommendations.md` §4.3–4.4, `docs/evaluation-and-benchmarks.md` §2.1, `docs/expert-roster.md`. Verified: 2026-12-03 by reading the files.

## How this applies to EDUINTEL

* Run Steps 1–4 at the start of the Phase 10 audit and again before Phase 13, because documentation (Phase 11) keeps changing.
* `/doctor prompt-audit` is a useful second opinion on `.claude/` and CLAUDE.md, but it proposes edits. Meta records its findings and leaves adoption to Atlas.
* The high-risk pairs above were observed in the docs on 2026-12-03. Treat them as **things to re-check**, not confirmed defects: the real `netlify.toml` and worker file may not exist yet.
