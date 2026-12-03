# Audit checklist: documentation completeness

**Owner:** Meta (`meta-agent`) · **Verified:** 2026-12-03

Documentation is complete when a new reader can (a) understand what EDUINTEL claims and does not claim, (b) reproduce the build, and (c) trace every number to a source. This checklist is applied in Phase 10 and again before Phase 13.

## A. Research docs follow the house structure

`docs/README.md` defines the structure for each research document: research question · detailed findings · technical implications · implementation recommendations · limitations and uncertainties · sources (with verification date) · verified facts vs recommendations.

- [ ] Every `docs/*-research.md` and topic doc has all seven sections (headings may be numbered).
- [ ] Each "Sources" section carries a verification date.
- [ ] Each doc has a "verified facts vs recommendations" table, and the labels are used consistently in the body.
- [ ] `docs/README.md` indexes every file in `docs/` (no orphan docs, no dead links).

```bash
for f in docs/*.md; do
  for h in "question" "findings" "implications" "recommendations" "limitations" "sources" "verified"; do
    grep -qi "^#.*$h" "$f" || echo "$f: missing section ~ $h"; done; done
```

(The heading grep is a heuristic; confirm misses by reading the file.)

## B. Required project documents exist

- [ ] `CLAUDE.md` (project rules): under about 200 lines, as Claude Code's memory docs recommend.
- [ ] `docs/expert-roster.md`, `docs/skill-matrix.md`, `docs/agent-brains.md` regenerated from `scripts/team/team_data.py` (they must agree; regenerate and `git diff` to prove it).
- [ ] `docs/team-validation.md` (Meta's team audit).
- [ ] `docs/architecture.md`, `schemas/*.json` and ADRs (Architect).
- [ ] `docs/deploy.md` and the deploy-readiness checklist (Netlify), stating the go-ahead rule.
- [ ] `reports/dataset-report.md`, `reports/nlp-evaluation.md`, `reports/research-analysis.md`, `reports/test-report.md`, `reports/ethics-review.md`, `reports/meta-audit.md`.
- [ ] `data/annotations/GUIDELINES.md`, written **before** annotation (check git history order).
- [ ] `data/metadata/manifest.json` with query ids, dates and counts.

## C. Reproducibility

- [ ] README states the exact commands: venv creation, `pip install -r requirements.txt`, `python -m pipeline.build`, `pytest -q`, local serving. These match `netlify.toml` and `CLAUDE.md` §11.
- [ ] Every pin in `requirements.txt` is documented with a reason (`docs/technical-recommendations.md` §4.2).
- [ ] The snapshot date and corpus hash appear in `site/data/build_info.json` and in the docs.

## D. Honesty statements are present where users see results

- [ ] The methodology page says it is a research map, **not a systematic review or meta-analysis**.
- [ ] VADER panels say exploratory and sentence-level.
- [ ] Gap views say "potential gap requiring human verification".
- [ ] The validation page shows n, metric definitions and error examples, and discloses AI-assisted labels when used.
- [ ] Every panel names its producing library or method; the JS matcher panel says it is not the spaCy model.
- [ ] Abstract displays carry attribution and a source link; licence notes are visible.

## E. Knowledge bases

- [ ] Each `knowledge/<id>/` has README + ≥ 5 notes; each note has sources with links, "Verified:" and "How this applies to EDUINTEL" (`validate_team.py` checks links and dates).
- [ ] Notes do not contradict `docs/` (run `audit-contradiction-detection.md`).

## Sources

* `docs/README.md` (house structure and index). Verified: 2026-12-03.
* `docs/expert-roster.md` (deliverables per agent); `docs/technical-recommendations.md` §4; `docs/evaluation-and-benchmarks.md` §2–4; `CLAUDE.md` §6–§11. Verified: 2026-12-03.
* Claude Code docs, CLAUDE.md size guidance ("target under 200 lines per CLAUDE.md file"): https://code.claude.com/docs/en/memory.md. Verified: 2026-12-03.

## How this applies to EDUINTEL

* Section B lists the deliverables promised in the roster. A missing one at Phase 13 is a **blocking** finding if a user-facing claim depends on it (for example `reports/nlp-evaluation.md` behind the Validation page), otherwise **major**.
* Section D is where the methodological integrity of a research-map project is visible to users. Missing honesty statements are treated as **blocking** (see `finding-severity-rubric.md`).
