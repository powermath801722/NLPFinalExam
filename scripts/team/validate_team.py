"""Validate the EDUINTEL agent team and write the automated part of docs/team-validation.md.

Checks (rules from https://code.claude.com/docs/en/sub-agents and /skills, verified 2026-12-03):
  * every roster agent has .claude/agents/<id>.md with parseable frontmatter starting on line 1
  * required fields name + description present; name has no ':' and does not start with '-'
  * model is one of the documented aliases; tools resolve to known tool names
  * every skill listed in an agent's `skills` exists as .claude/skills/<id>/SKILL.md (<= 32 per agent)
  * every SKILL.md has frontmatter with name == directory and description (+when_to_use) <= 1536 chars
  * every skill in docs/skill-matrix.md exists; no orphan skill directories
  * every agent has knowledge/<id>/README.md plus >= 5 notes; notes carry sources and a verification date
  * no duplicate agent names; required roles present
Exit code 1 on any failure.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from team_data import AGENTS, SKILLS, validate as validate_data  # noqa: E402

MODELS = {"opus", "sonnet", "haiku", "fable", "inherit"}
KNOWN_TOOLS = {"Agent", "Read", "Grep", "Glob", "Bash", "Edit", "Write", "WebFetch", "WebSearch",
               "NotebookEdit", "TodoWrite", "Skill"}
REQUIRED_ROLES = {"orchestrator", "meta-agent", "nltk-expert", "spacy-expert"}


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fm, data, key = text[4:end], {}, None
    for line in fm.splitlines():
        if re.match(r"^\s+-\s+", line) and key:
            data.setdefault(key, [])
            if isinstance(data[key], list):
                data[key].append(line.split("-", 1)[1].strip())
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val.startswith('"') and val.endswith('"'):
                val = val[1:-1].replace('\\"', '"')
            data[key] = val if val else []
    return data


def main():
    checks, failures = [], []

    def check(ok, label, detail=""):
        checks.append((ok, label, detail))
        if not ok:
            failures.append(f"{label}: {detail}")

    check(not validate_data(), "team_data.py internal consistency", "; ".join(validate_data()))
    ids = [a["id"] for a in AGENTS]
    check(len(ids) == 18, "18 agents in roster", str(len(ids)))
    check(REQUIRED_ROLES <= set(ids), "required roles present (orchestrator, meta, NLTK, spaCy)")
    check(len({a["name"] for a in AGENTS}) == len(AGENTS), "agent display names unique")

    skill_dirs = {p.name for p in (ROOT / ".claude/skills").iterdir() if p.is_dir()} if (ROOT / ".claude/skills").exists() else set()
    rows = []
    for a in AGENTS:
        f = ROOT / ".claude/agents" / f"{a['id']}.md"
        problems = []
        if not f.exists():
            problems.append("file missing")
        else:
            fm = parse_frontmatter(f.read_text())
            if fm is None:
                problems.append("frontmatter missing or not on line 1")
            else:
                if fm.get("name") != a["id"]:
                    problems.append(f"name {fm.get('name')!r} != {a['id']}")
                if ":" in str(fm.get("name", "")) or str(fm.get("name", "")).startswith("-"):
                    problems.append("illegal name")
                if not fm.get("description"):
                    problems.append("no description")
                if fm.get("model") not in MODELS:
                    problems.append(f"bad model {fm.get('model')}")
                tools = [t.strip() for t in str(fm.get("tools", "")).split(",") if t.strip()]
                bad = [t for t in tools if t.split("(")[0] not in KNOWN_TOOLS]
                if bad:
                    problems.append(f"unknown tools {bad}")
                sk = fm.get("skills") or []
                if len(sk) > 32:
                    problems.append("more than 32 preloaded skills")
                missing = [s for s in sk if not (ROOT / ".claude/skills" / s / "SKILL.md").exists()]
                if missing:
                    problems.append(f"unresolved skills {missing}")
                if f"knowledge/{a['id']}/" not in f.read_text():
                    problems.append("does not instruct reading its knowledge folder")
        for od in a.get("on_demand", []):
            if od not in a["skills"] or not (ROOT / ".claude/skills" / od / "SKILL.md").exists():
                problems.append(f"bad on_demand skill {od}")
        kdir = ROOT / "knowledge" / a["id"]
        notes = [p for p in kdir.glob("*.md") if p.name != "README.md"] if kdir.exists() else []
        if not (kdir / "README.md").exists():
            problems.append("knowledge README missing")
        if len(notes) < 5:
            problems.append(f"only {len(notes)} knowledge notes")
        unsourced = [n.name for n in notes if not re.search(r"https?://", n.read_text())
                     or not re.search(r"[Vv]erified", n.read_text())]
        if unsourced:
            problems.append(f"notes without links/verification date: {unsourced}")
        words = sum(len(n.read_text().split()) for n in notes)
        rows.append((a, len(notes), words, problems))
        check(not problems, f"agent `{a['id']}`", "; ".join(problems))

    skill_rows = []
    for sid in SKILLS:
        f = ROOT / ".claude/skills" / sid / "SKILL.md"
        problems = []
        if not f.exists():
            problems.append("SKILL.md missing")
        else:
            text = f.read_text()
            fm = parse_frontmatter(text)
            if fm is None:
                problems.append("frontmatter missing")
            else:
                if fm.get("name") not in (None, sid):
                    problems.append(f"name {fm.get('name')!r} != dir")
                d = str(fm.get("description", "")) + str(fm.get("when_to_use", ""))
                if not fm.get("description"):
                    problems.append("no description")
                if len(d) > 1536:
                    problems.append(f"description {len(d)} chars > 1536")
                if str(fm.get("disable-model-invocation", "")).lower() in {"true", "yes", "on", "1"}:
                    problems.append("disable-model-invocation prevents preloading")
            skill_rows.append((sid, len(text.split()), len(list((ROOT / ".claude/skills" / sid).iterdir()))))
        check(not problems, f"skill `{sid}`", "; ".join(problems))
    orphans = sorted(skill_dirs - set(SKILLS))
    check(not orphans, "no orphan skill directories", ", ".join(orphans))

    matrix = (ROOT / "docs/skill-matrix.md").read_text() if (ROOT / "docs/skill-matrix.md").exists() else ""
    check(all(f"`{s}`" in matrix for s in SKILLS), "every skill appears in docs/skill-matrix.md")
    check((ROOT / "CLAUDE.md").exists(), "CLAUDE.md exists")
    check((ROOT / "docs/agent-brains.md").exists(), "docs/agent-brains.md exists")

    # ---- report ----
    passed = sum(1 for c in checks if c[0])
    L = ["## Automated validation (`scripts/team/validate_team.py`)\n",
         f"**Result: {passed}/{len(checks)} checks passed.** {'All checks passed.' if not failures else 'FAILURES PRESENT.'}\n",
         "| Check | Result | Detail |", "|---|---|---|"]
    for ok, label, detail in checks:
        L.append(f"| {label} | {'✅ pass' if ok else '❌ FAIL'} | {detail} |")
    L += ["", "### Knowledge base coverage\n", "| Agent | Model | Notes (excl. README) | Words |", "|---|---|---|---|"]
    for a, n, w, _ in rows:
        L.append(f"| {a['name']} (`{a['id']}`) | {a['model']} | {n} | {w:,} |")
    L.append(f"| **Total** | | **{sum(r[1] for r in rows)}** | **{sum(r[2] for r in rows):,}** |")
    L += ["", "### Skill library\n", "| Skill | SKILL.md words | Files in skill dir |", "|---|---|---|"]
    for sid, w, nfiles in skill_rows:
        L.append(f"| `{sid}` | {w} | {nfiles} |")
    report = "\n".join(L) + "\n"
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/team-validation-auto.md").write_text(report)
    print(report if "-v" in sys.argv else f"{passed}/{len(checks)} checks passed")
    for f in failures:
        print("FAIL", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
