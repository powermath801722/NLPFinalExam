# Parallel orchestration patterns: fan-out research, chaining, isolation

**Owner:** Atlas (`orchestrator`) · **Verified:** 2026-12-03 against https://code.claude.com/docs/en/sub-agents.md ("Common patterns", "Choose between subagents and main conversation")

## The documented patterns

The Claude Code sub-agents page lists three common patterns.

### 1. Isolate high-volume operations

Delegate work that produces large output (running tests, fetching documentation, processing logs) so the verbose output stays in the subagent's context and only a summary returns. Documented example: *"Use a subagent to run the test suite and report only the failing tests with their error messages."*

### 2. Run parallel research (fan-out, then synthesise)

For **independent** investigations, spawn several subagents that work simultaneously; each explores its area and Claude synthesises the findings. The docs warn that many detailed results returning at once can consume significant context, and that each subagent spends its own tokens. For work too large for one context window, the docs suggest separate sessions that pass findings between them.

### 3. Chain subagents (sequential hand-off)

For multi-step workflows, run subagents in sequence: each completes its task and returns results, and Claude passes the relevant context to the next. Documented example: *"use the code-reviewer subagent to find performance issues, then use the optimizer subagent to fix them."*

## When not to use a subagent

The docs recommend the **main conversation** when a task needs frequent back-and-forth, when phases share a lot of context, for quick targeted changes, and when latency matters (a non-fork subagent starts fresh and has to gather context). Use **subagents** when output is verbose, when tool restrictions matter, or when the work is self-contained and can return a summary.

## Orchestration rules derived from the docs (recommendations)

1. **Dependency test before launch.** A task is ready when every input it names exists as a file or a received handoff. Launch all ready tasks in **one** batch (fan-out); do not serialise independent work.
2. **Fan-in is explicit.** After a fan-out, Atlas waits for every completion notification, then writes one synthesis that cites each report. Background results arrive in a later turn, so never report a background task as done before its notification.
3. **Chain only on real data dependencies.** For example, Lex needs Syntax's sentence-offset contract. Everything else runs in parallel.
4. **Isolate noisy work.** Test runs, builds and documentation fetches go to a subagent that returns a short report plus a path to the full log.
5. **Keep reports small.** Ask for the handoff format (see `handoff-contracts.md`) so 10+ parallel reports fit in Atlas's context.
6. **Parallel peer review.** Reviews of independent artefacts are themselves a fan-out (Phase 10). Each reviewer returns numbered findings marked blocking / major / minor.
7. **Respect the limits.** At least 20 concurrent subagents by default, and three nesting layers (see `nested-subagents-and-limits.md`).

## Template: fan-out delegation batch

```text
Launch in parallel (inputs ready):
- Scholar  -> data/metadata/taxonomy.json draft      | inputs: docs/project-overview.md
- Curator  -> pipeline/acquisition/openalex.py        | inputs: docs/academic-datasets.md
- Method   -> data/metadata/inclusion_criteria.json   | inputs: docs/research-methodology.md
- Ethics   -> licence review of OpenAlex/ERIC fields  | inputs: docs/ethics-and-responsible-research.md
Each: return the 5-part handoff report; full detail in reports/<task>.md
Wait for all 4 -> synthesise -> unblock Phase 2.
```

## Sources

* Claude Code docs, "Common patterns" (*Isolate high-volume operations*, *Run parallel research*, *Chain subagents*) and "Choose between subagents and main conversation": https://code.claude.com/docs/en/sub-agents.md. Verified: 2026-12-03.
* Background completion notifications: same page, "Tools, permissions, and results of background subagents". Verified: 2026-12-03.

## How this applies to EDUINTEL

* `CLAUDE.md` §5 requires Atlas to launch every task whose inputs are ready **in parallel** and to wait only on real handoffs. The fan-out pattern above is how that rule is executed.
* Real chains in EDUINTEL: Phase 1 search strategy → Phase 2 taxonomy → Phase 4 term lists; Phase 3 NLTK functions → Phase 8 Pyodide worker; Phase 9 green → Phase 12 Netlify readiness → (project lead's go-ahead) → deploy. Everything else should overlap (see `phase-plan-dependency-graph.md`).
* Phase 7 (application) can start on **fixtures** before the real JSON exists, so it fans out alongside Phases 3–6 instead of waiting.
* The QA run (`pytest -q`, Playwright) is the textbook "isolate high-volume output" case: Quality returns failing tests only, plus the path to `reports/test-report.md`.
* Lex and Syntax are a chain on one point only (spaCy owns sentence boundaries); otherwise they run in parallel.
