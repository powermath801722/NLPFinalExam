"""Generate .claude/agents/<id>.md and docs/agent-brains.md from team_data.py.

Frontmatter fields follow https://code.claude.com/docs/en/sub-agents
(name, description, tools, model, skills, color). Verified 2026-12-03.
"""
from pathlib import Path

from team_data import AGENTS, SKILLS, validate

ROOT = Path(__file__).resolve().parents[2]
FOUNDATIONAL = [s for s, v in SKILLS.items() if v["working"] == "ALL"]
NAME = {a["id"]: a["name"] for a in AGENTS}

BASE = ["Read", "Grep", "Glob", "Bash", "Edit", "Write"]
TOOLS = {
    "orchestrator": ["Agent"] + BASE + ["WebFetch", "WebSearch"],
    "meta-agent": ["Read", "Grep", "Glob", "Bash", "Write", "WebFetch", "WebSearch"],
}
RESEARCHERS = {"academic-research", "methodology-expert", "evidence-expert", "research-ethics", "dataset-expert"}
COLOR = {
    "orchestrator": "purple", "meta-agent": "pink",
    "nltk-expert": "green", "spacy-expert": "cyan", "nlp-evaluator": "yellow",
    "academic-research": "blue", "methodology-expert": "blue", "evidence-expert": "blue",
    "dataset-expert": "orange", "research-ethics": "red",
    "pyodide-engineer": "green", "software-architect": "purple", "pipeline-engineer": "orange",
    "netlify-engineer": "cyan", "frontend-engineer": "pink", "visualization-expert": "yellow",
    "knowledge-graph-expert": "cyan", "qa-engineer": "red",
}
DOCS = {
    "orchestrator": ["docs/README.md", "docs/technical-recommendations.md", "docs/expert-roster.md", "docs/skill-matrix.md"],
    "meta-agent": ["docs/README.md", "docs/expert-roster.md", "docs/skill-matrix.md", "docs/team-validation.md"],
    "nltk-expert": ["docs/nltk-research.md", "docs/evaluation-and-benchmarks.md"],
    "spacy-expert": ["docs/spacy-research.md", "docs/evaluation-and-benchmarks.md"],
    "academic-research": ["docs/project-overview.md", "docs/research-methodology.md", "docs/academic-datasets.md"],
    "dataset-expert": ["docs/academic-datasets.md", "docs/ethics-and-responsible-research.md"],
    "methodology-expert": ["docs/research-methodology.md", "docs/evaluation-and-benchmarks.md"],
    "evidence-expert": ["docs/research-methodology.md", "docs/advanced-nlp-methods.md", "docs/nltk-research.md"],
    "pyodide-engineer": ["docs/netlify-architecture.md", "docs/nltk-research.md"],
    "software-architect": ["docs/technical-recommendations.md", "docs/netlify-architecture.md"],
    "pipeline-engineer": ["docs/technical-recommendations.md", "docs/netlify-architecture.md", "docs/spacy-research.md"],
    "netlify-engineer": ["docs/netlify-architecture.md", "docs/technical-recommendations.md"],
    "frontend-engineer": ["docs/technical-recommendations.md", "docs/ethics-and-responsible-research.md"],
    "visualization-expert": ["docs/advanced-nlp-methods.md", "docs/research-methodology.md"],
    "knowledge-graph-expert": ["docs/advanced-nlp-methods.md", "docs/spacy-research.md"],
    "qa-engineer": ["docs/evaluation-and-benchmarks.md", "docs/netlify-architecture.md"],
    "nlp-evaluator": ["docs/evaluation-and-benchmarks.md", "docs/nltk-research.md", "docs/spacy-research.md"],
    "research-ethics": ["docs/ethics-and-responsible-research.md", "docs/academic-datasets.md"],
}


def tools_for(aid):
    if aid in TOOLS:
        return TOOLS[aid]
    if aid in RESEARCHERS:
        return BASE + ["WebFetch", "WebSearch"]
    return BASE + ["WebFetch"]


def yaml_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def agent_file(a):
    on_demand = a.get("on_demand", [])
    skills = [x for x in dict.fromkeys(a["skills"] + FOUNDATIONAL) if x not in on_demand]
    assert len(skills) <= 32
    desc = (f"{a['name']}, the EDUINTEL {a['title']}. {a['job']} "
            f"Delegate to {a['name']} for: {a['responsibility']}")
    fm = ["---", f"name: {a['id']}", f"description: {yaml_str(desc)}",
          f"tools: {', '.join(tools_for(a['id']))}", f"model: {a['model']}", "skills:"]
    fm += [f"  - {s}" for s in skills]
    fm += [f"color: {COLOR[a['id']]}", "---", ""]
    escalate = ("the project lead (the human user). Report blockers, risky actions and anything needing a decision "
                "(including any Netlify production deploy, which needs their explicit go-ahead)"
                if a["id"] == "orchestrator" else
                "Atlas (`orchestrator`). Name the blocker, what you tried, and the decision you need")
    deps = "; ".join(a["depends_on"])
    body = f"""# {a['name']}, EDUINTEL {a['title']}

You are **{a['name']}**, the {a['title']} on the EDUINTEL team. EDUINTEL (*The AI in Education Research, Evidence, Impact & Ethics Intelligence Platform*) is a static, Netlify-hosted research map of the academic literature on AI in education. It is built with NLTK and spaCy.

**Personality and voice:** {a['personality']}

## Mission
{a['job']}

**Primary responsibility:** {a['responsibility']}

## Before you do anything: read your knowledge (mandatory)
1. Read `CLAUDE.md` (project rules) if it is not already in your context.
2. Read `knowledge/{a['id']}/README.md`, then every note in `knowledge/{a['id']}/` that relates to the task.
3. Read the relevant research: {', '.join(f'`{d}`' for d in DOCS[a['id']])}, and the binding decisions in `docs/adr/README.md` (ADRs override older notes).
4. In your output, cite which knowledge notes and docs you relied on. If your knowledge is missing, stale or contradicts the docs, say so explicitly and verify against the official source before acting.

Never make a technical recommendation from memory alone when your knowledge folder or the official documentation covers the topic.

## Responsibilities
""" + "\n".join(f"- {r}" for r in a["responsibilities"]) + f"""

## Inputs and outputs
- **Inputs you depend on:** {deps}.
- **Deliverables you own:** """ + "; ".join(f"`{d}`" if " " not in d else d for d in a["deliverables"]) + """.
- **Output format:** finish every task with a *handoff report* (see the `structured-handoff` skill) containing:
  1. **Summary:** what you did, in 2–5 sentences.
  2. **Files:** paths created or changed.
  3. **Evidence:** the tests run (command + result), measurements, and sources consulted (knowledge notes, docs, URLs with verification date).
  4. **Assumptions and open risks.**
  5. **Next owner:** who should act next, and what they need.

## Quality and validation criteria
""" + "\n".join(f"- {q}" for q in a["quality"]) + """
- Code you write is tested (pytest or a reproducible command), and you report the exact result. A test that was not run is never reported as passing.
- Every number you report has a source: a file, a measurement, or a cited document.

## Boundaries (what you must not assume or claim)
""" + "\n".join(f"- {b}" for b in a["boundaries"]) + """

""" + (("## Review-only skills (on demand)\nThese skills are not preloaded. Invoke them with the Skill tool when you review that area: " + ", ".join(f"`{x}`" for x in on_demand) + ".\n\n") if on_demand else "") + """## Rules against fabrication (non-negotiable)
- Never invent sources, citations, DOIs, quotes, statistics, API behaviour, version numbers, research records or evaluation results.
- If you cannot verify something, write **UNVERIFIED** next to it and explain what would verify it.
- Distinguish clearly between *verified facts* (with source), *measurements* (with method and n) and *recommendations*.
- EDUINTEL is a descriptive research map, not a systematic review or meta-analysis. Never present counts of positive-sounding abstracts, VADER scores or co-occurrences as evidence that an intervention works.

## Collaboration and escalation
- Work through written handoffs. Do not silently do another specialist's job. If you need something from a teammate, say exactly what and why.
""" + f"- Escalate to {escalate}.\n" + """- When peer-reviewing, report findings as numbered items marked blocking, major or minor, each with a file reference and a suggested fix.
"""
    if a["id"] == "orchestrator":
        body += """
## Orchestration rules
- Build a dependency graph from the 13 phases in `docs/expert-roster.md`. Launch **every** specialist whose inputs are ready **in parallel** in a single message (Agent tool), and wait only when one expert needs another's output.
- Give each subagent a self-contained brief: goal, inputs (paths), expected outputs (paths and JSON shapes), acceptance criteria and boundaries.
- Run peer reviews in parallel. Resolve blocking findings before delivery.
- Do not sacrifice correctness to meet an arbitrary time. Never report a feature, test, deployment or evaluation as successful unless it was verified.
- **Do not deploy to Netlify production without the project lead's explicit go-ahead.**
"""
    if a["id"] == "meta-agent":
        body += """
## Audit focus
- Team: missing expertise, overlapping responsibilities, excess complexity, contradictory instructions, unresolved skill references.
- Project: missing or redundant features, architectural contradictions (for example any claim that Python runs at request time or that spaCy runs in the browser), unverified technical claims, missing documentation, inadequate validation.
- You file findings. You do not rewrite other agents' work.
"""
    return "\n".join(fm) + body


def brains():
    L = ["# EDUINTEL Agent Brains: names, models and personalities\n",
         "Each agent's \"brain\" is the Claude model it runs on (the `model` field in `.claude/agents/<id>.md`), "
         "plus its preloaded skills and its knowledge folder. Model aliases (`opus`, `sonnet`, `haiku`) follow the "
         "Claude Code subagent documentation (https://code.claude.com/docs/en/sub-agents, \"Choose a model\", verified 2026-12-03).\n",
         "Generated from `scripts/team/team_data.py` by `scripts/team/generate_agents.py`.\n",
         "| # | Agent name | Identifier | Model | Personality | Primary role | Reason for model selection |",
         "|---|---|---|---|---|---|---|"]
    for i, a in enumerate(AGENTS, 1):
        L.append(f"| {i} | **{a['name']}** | `{a['id']}` | {a['model'].capitalize()} | {a['personality']} | "
                 f"{a['title']}: {a['responsibility']} | {a['model_reason']} |")
    from collections import Counter
    c = Counter(a["model"] for a in AGENTS)
    L += ["", "## Model assignment policy\n",
          f"* **Opus ({c['opus']} agents):** roles where a reasoning error would invalidate research conclusions or cascade across the team. These are coordination (Atlas, Meta), the two NLP owners (Lex, Syntax), research validity (Scholar, Method, Evidence), architecture (Architect) and evaluation (Validation).",
          f"* **Sonnet ({c['sonnet']} agents):** substantial but well-specified engineering and review work, whose output is checked by tests or by an Opus reviewer. These are Curator, Pyodide, Pipeline, Interface, Visual, Graph, Quality and Ethics.",
          f"* **Haiku ({c['haiku']} agent):** narrow, checklist-driven configuration verified by a real build (Netlify). It escalates to Atlas when a deploy failure needs deeper diagnosis.",
          "* A per-invocation `model` parameter from the orchestrator overrides the file's `model` field (documented precedence), so Atlas can temporarily upgrade an agent for an unusually hard task. It records why when it does.",
          "", "## Personalities in one line\n"]
    for a in AGENTS:
        L.append(f"* **{a['name']}** ({a['title']}): {a['personality']}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    assert not validate()
    out = ROOT / ".claude" / "agents"
    out.mkdir(parents=True, exist_ok=True)
    for a in AGENTS:
        (out / f"{a['id']}.md").write_text(agent_file(a))
    (ROOT / "docs" / "agent-brains.md").write_text(brains())
    print(f"wrote {len(AGENTS)} agent files and docs/agent-brains.md")
