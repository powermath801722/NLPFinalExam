"""Generate docs/expert-roster.md and docs/skill-matrix.md from team_data.py."""
from pathlib import Path
from collections import Counter

from team_data import AGENTS, SKILLS, holders, working_list, validate

ROOT = Path(__file__).resolve().parents[2]
NAME = {a["id"]: a["name"] for a in AGENTS}


def who(ids):
    return ", ".join(f"{NAME[i]} (`{i}`)" for i in ids)


def roster():
    errs = validate()
    assert not errs, errs
    models = Counter(a["model"] for a in AGENTS)
    L = []
    L.append("# EDUINTEL Expert-Agent Roster\n")
    L.append("**Project lead:** you (the student). **Team size:** 18 agents, including the required "
             "orchestrator (Atlas), meta agent (Meta), NLTK expert (Lex) and spaCy expert (Syntax).\n")
    L.append("> Generated from `scripts/team/team_data.py` (single source of truth), so the roster, "
             "`skill-matrix.md`, `agent-brains.md` and the `.claude/` files cannot drift apart. "
             "Regenerate with `python scripts/team/generate_docs.py`.\n")
    L.append("## Architecture decision this team is built for\n")
    L.append("EDUINTEL runs entirely on Netlify with no external application server and no paid backend "
             "(see `docs/technical-recommendations.md`):\n")
    for b in [
        "Python with **NLTK** and **spaCy** runs **only during the Netlify build** and writes versioned static JSON.",
        "**NLTK** also runs **live in the browser** through **Pyodide 314.0.8** (nltk 3.9.4) for *Analyze Your Own Research*; compatibility was verified with a live headless-browser test.",
        "**spaCy cannot run in Pyodide.** Its results are precomputed, and its EntityRuler patterns are exported to a clearly labelled in-browser JS matcher.",
        "The front end is a static app: client-side search, filters and SVG charts.",
        "Research data is acquired by developers (not at deploy time) and committed as a dated snapshot.",
    ]:
        L.append(f"* {b}")
    L.append("")
    L.append("## Team at a glance\n")
    L.append("| # | Agent | Identifier | Model | Primary responsibility |")
    L.append("|---|---|---|---|---|")
    for i, a in enumerate(AGENTS, 1):
        L.append(f"| {i} | **{a['name']}**, {a['title']} | `{a['id']}` | {a['model'].capitalize()} | {a['responsibility']} |")
    L.append("")
    L.append(f"Model mix: {models['opus']} Opus · {models['sonnet']} Sonnet · {models['haiku']} Haiku. "
             "Opus goes where a reasoning error would invalidate research conclusions or cascade through the team; "
             "Sonnet goes to well-specified engineering checked by tests; Haiku goes to narrow, checklist-driven configuration.\n")

    L.append("## Collaboration structure\n")
    L.append("```")
    L.append("                         Atlas (orchestrator) ◄──── audits ──── Meta (meta agent)")
    L.append("                                   │")
    L.append("   ┌──────────── RESEARCH ─────────┼──────────── NLP ─────────────┬──────── ENGINEERING ─────────┐")
    L.append("   Scholar ◄─► Method ◄─► Evidence │  Lex (NLTK) ◄─contract─► Syntax (spaCy)  Architect ─► Pipeline ─► Netlify")
    L.append("        │         │          │     │      │                    │        │          │")
    L.append("        └── Curator ◄── Ethics     │      └──── Validation ────┘        Interface ◄─ Visual ◄─ Graph")
    L.append("              (data)               │        (measures both)               ▲")
    L.append("                                   │                                  Pyodide (browser NLTK)")
    L.append("                                   └──────────────── Quality (tests everything) ─────────────────┘")
    L.append("```\n")
    L.append("Required collaborations (from the project brief):\n")
    for b in [
        "**Lex and Syntax** keep separate responsibilities but share one sentence-offset contract and compatible JSON shapes. spaCy owns sentence boundaries (its parser handled *et al.* / *e.g.* correctly where NLTK's punkt did not), and NLTK consumes those offsets.",
        "**Scholar, Method and Evidence** jointly separate findings, author interpretations, limitations, correlational claims, causal claims and unsupported conclusions.",
        "**Curator, Method and Ethics** make sure every record is licensed, documented, traceable and reproducible before it enters the corpus.",
        "**Validation, Lex and Syntax** agree measurable evaluation criteria *before* the rules are tuned, and the benchmark is held out from rule development.",
        "**Meta** independently checks for missing expertise, overlaps, excess complexity and architectural contradictions.",
        "**Atlas** runs every task whose inputs are ready in parallel and waits only on real handoffs.",
    ]:
        L.append(f"* {b}")
    L.append("")

    L.append("## Agent profiles\n")
    for i, a in enumerate(AGENTS, 1):
        L.append(f"### {i}. {a['name']}, {a['title']} (`{a['id']}`)\n")
        L.append(f"**Primary responsibility:** {a['responsibility']}  ")
        L.append(f"**Job description:** {a['job']}  ")
        L.append(f"**Model:** {a['model'].capitalize()}. {a['model_reason']}  ")
        L.append(f"**Personality and communication style:** {a['personality']}\n")
        L.append("**Detailed responsibilities**")
        L += [f"- {r}" for r in a["responsibilities"]]
        L.append("\n**Required skills** (see `skill-matrix.md`; ★ = expert proficiency)")
        sk = list(dict.fromkeys(a["skills"] + [s for s, v in SKILLS.items() if v["working"] == "ALL"]))
        cells = []
        for s in sk:
            star = " ★" if a["id"] in SKILLS[s]["expert"] else ""
            shared = [x for x in holders(s) if x != a["id"]]
            share_txt = f"shared with {len(shared)}" if len(shared) < 17 else "whole team"
            cells.append(f"`{s}`{star} ({share_txt})")
        L.append("- " + " · ".join(cells))
        L.append("\n**Required knowledge** (in `knowledge/" + a["id"] + "/`)")
        L += [f"- {k}" for k in a["knowledge"]]
        L.append("\n**Deliverables**")
        L += [f"- {d}" for d in a["deliverables"]]
        L.append("\n**Depends on:** " + "; ".join(a["depends_on"]))
        L.append("\n**Quality standards**")
        L += [f"- {q}" for q in a["quality"]]
        L.append("\n**Boundaries (must not assume or claim)**")
        L += [f"- {b}" for b in a["boundaries"]]
        L.append("")

    L.append("## Why there is no database administrator or backend engineer\n")
    for b in [
        "**There is no runtime server to run a database or API.** Netlify Functions support only TypeScript, JavaScript and Go, and the project rules out an external application server. Python exists only during the build (`docs/netlify-architecture.md`).",
        "**The \"database\" is a versioned set of static JSON files** generated at build time and served from Netlify's CDN. Querying (search, filters, aggregation) happens in the browser over those files. Schema design, which a DBA would normally own, is held by the Software Architect and the Pipeline Engineer through the `static-json-data-contracts` skill.",
        "**There is no user data to store.** User-pasted abstracts are analysed in the browser (Pyodide) and never sent anywhere. There are no accounts, sessions, writes or transactions, so there is nothing for a DBA to tune, back up or secure.",
        "**Data acquisition is an offline developer task** (Curator), not a running ingestion service, so there is no ETL backend to operate.",
    ]:
        L.append(f"* {b}")
    L.append("")
    L.append("## Roles considered and rejected (or merged)\n")
    L.append("| Considered role | Decision | Reason |")
    L.append("|---|---|---|")
    for r in [
        ("Database administrator", "Rejected", "No database at runtime (see above)."),
        ("Backend / API engineer", "Rejected", "No runtime server is possible or wanted on Netlify for Python."),
        ("DevOps / cloud engineer", "Merged into Netlify + Pipeline", "Hosting is fully managed; the only ops surface is `netlify.toml` and the build command."),
        ("Security engineer", "Merged into Ethics + Netlify", "The attack surface is a static site; CSP, no secrets and no user-data upload are covered by `privacy-by-design` and `netlify-deployment`."),
        ("Statistician", "Merged into Evidence + Validation + Lex", "No inferential statistics or meta-analysis is performed; corpus statistics and evaluation metrics are covered by existing skills."),
        ("Separate UX designer", "Merged into Interface + Visual", "One static app; accessibility and visual design skills already sit with these two."),
        ("Machine-learning engineer (model training)", "Rejected for V1", "V1 uses pretrained `en_core_web_sm` plus rules; a supervised design classifier is listed as future work in `advanced-nlp-methods.md`."),
        ("Pyodide engineer", "**Kept**", "Browser Python is a distinct execution environment with its own packaging, file-system, worker and performance problems, verified as non-trivial in the live test."),
        ("Knowledge graph expert", "**Kept**", "The relationship layer needs traceable edges and support thresholds; without an owner, co-occurrence would quietly become implied causation."),
    ]:
        L.append(f"| {r[0]} | {r[1]} | {r[2]} |")
    L.append("")
    L.append("## Execution phases and owners\n")
    L.append("| Phase | Lead agents (run in parallel where inputs are ready) | Waits on |")
    L.append("|---|---|---|")
    for p in [
        ("1 Research and data acquisition", "Scholar, Curator, Method, Ethics", "none"),
        ("2 Research taxonomy", "Scholar, Method, Evidence", "Phase 1 search strategy"),
        ("3 NLTK implementation", "Lex", "development sample from Curator; JSON contract from Architect"),
        ("4 spaCy implementation", "Syntax", "development sample; term lists from Phase 2"),
        ("5 Evidence and methodology analysis", "Scholar, Method, Evidence (with Lex and Syntax)", "Phases 2–4"),
        ("6 Advanced research intelligence", "Graph, Lex, Evidence", "Phases 3–5 outputs"),
        ("7 Application development", "Architect, Interface, Visual, Graph", "JSON contracts (can start on fixtures)"),
        ("8 Interactive analysis", "Pyodide, Interface", "NLTK functions from Phase 3"),
        ("9 Evaluation and QA", "Quality, Validation", "Benchmark annotations and builds"),
        ("10 Independent peer review", "Lex↔Syntax, Scholar+Evidence, Curator+Ethics, Architect+Netlify, Meta", "Phase 9"),
        ("11 Documentation", "all, coordinated by Atlas", "ongoing"),
        ("12 Netlify readiness", "Netlify, Pipeline", "Phase 9 green; **no production deploy without the project lead's go-ahead**"),
        ("13 Final delivery", "Atlas", "all"),
    ]:
        L.append(f"| {p[0]} | {p[1]} | {p[2]} |")
    L.append("")
    return "\n".join(L)


def matrix():
    L = []
    L.append("# EDUINTEL Skill Matrix\n")
    L.append(f"{len(SKILLS)} skills, deduplicated so that no two skills cover the same ability under different names. "
             "Each skill becomes `.claude/skills/<skill-id>/SKILL.md` in Step 5.\n")
    L.append("> Generated from `scripts/team/team_data.py`. **Proficiency:** ★ Expert = owns the skill, writes its "
             "standards and reviews others' use of it · ○ Working = applies it correctly under those standards.\n")
    by_level = {"foundational": [], "intermediate": [], "specialist": []}
    for sid, s in SKILLS.items():
        by_level[s["level"]].append(sid)
    counts = {k: len(v) for k, v in by_level.items()}
    shared = sum(1 for sid in SKILLS if len(holders(sid)) > 1)
    L.append(f"**Summary:** {counts['foundational']} foundational · {counts['intermediate']} intermediate · "
             f"{counts['specialist']} specialist. {shared} of {len(SKILLS)} skills are shared by two or more agents; "
             f"{len(SKILLS) - shared} are specialist-only.\n")
    for level, title in [("foundational", "Foundational skills (every agent)"),
                         ("intermediate", "Intermediate shared skills"),
                         ("specialist", "Specialist skills")]:
        L.append(f"## {title}\n")
        L.append("| Skill (id) | Definition | ★ Expert | ○ Working | # agents |")
        L.append("|---|---|---|---|---|")
        for sid in by_level[level]:
            s = SKILLS[sid]
            wl = "all other agents" if s["working"] == "ALL" else who(working_list(s)) or "—"
            L.append(f"| **{s['name']}** (`{sid}`) | {s['definition']} | {who(s['expert'])} | {wl} | {len(holders(sid))} |")
        L.append("")
    # grid
    L.append("## Agent × skill grid (intermediate and specialist skills)\n")
    cols = [sid for sid in SKILLS if SKILLS[sid]["level"] != "foundational"]
    L.append("Columns are numbered; the key follows the grid.\n")
    L.append("| Agent | " + " | ".join(str(i + 1) for i in range(len(cols))) + " |")
    L.append("|---|" + "---|" * len(cols))
    for a in AGENTS:
        row = []
        for sid in cols:
            s = SKILLS[sid]
            row.append("★" if a["id"] in s["expert"] else ("○" if a["id"] in holders(sid) else ""))
        L.append(f"| {a['name']} | " + " | ".join(row) + " |")
    L.append("")
    L.append("**Key:** " + " · ".join(f"{i + 1} = `{sid}`" for i, sid in enumerate(cols)) + "\n")
    L.append("## Specialist-only vs shared\n")
    so = [sid for sid in SKILLS if len(holders(sid)) == 1]
    L.append("* Specialist-only skills: " + (", ".join(f"`{s}`" for s in so) if so else
             "none. Every skill has at least one second holder, so there is a reviewer for each skill and no single point of failure.") )
    L.append("* Most widely shared non-foundational skills: " + ", ".join(
        f"`{sid}` ({len(holders(sid))})" for sid in sorted(cols, key=lambda x: -len(holders(x)))[:6]))
    L.append("")
    L.append("## Deduplication decisions\n")
    for b in [
        "One `statistical-text-analysis` skill covers FreqDist, collocations, TF-IDF, NMF and trends, instead of separate 'keyword extraction', 'topic modeling' and 'trend analysis' skills.",
        "`hedging-negation-analysis` is one skill shared by NLTK (lexicon) and spaCy (dependency scope); they are not two near-duplicates.",
        "`static-json-data-contracts` replaces both 'API design' and 'database schema design', because the JSON files *are* the API and the database.",
        "`evidence-appraisal` (judging claims) is kept separate from `study-design-classification` (labelling designs), because they have different owners, outputs and failure modes.",
    ]:
        L.append(f"* {b}")
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    (ROOT / "docs" / "expert-roster.md").write_text(roster())
    (ROOT / "docs" / "skill-matrix.md").write_text(matrix())
    print("wrote docs/expert-roster.md and docs/skill-matrix.md")
