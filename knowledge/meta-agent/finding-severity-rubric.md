# Scoring rubric for findings: blocking, major, minor

**Owner:** Meta (`meta-agent`), used by every Phase 10 reviewer · **Verified:** 2026-12-03

`CLAUDE.md` §5 requires peer reviews to report numbered findings marked **blocking / major / minor**, with blocking findings resolved before delivery. Meta's quality standard is to separate blocking issues from suggestions. This rubric makes the labels consistent across reviewers.

## Definitions

### Blocking: must be fixed before delivery or deploy

Any **one** of these is enough:

1. **Misleads about evidence or method:** presents VADER as effectiveness, implies causation from co-occurrence or dependency relations, calls EDUINTEL a systematic review or meta-analysis, presents a single evidence score, presents potential gaps as proven, or calls AI-assisted labels human gold.
2. **Architecture contradiction that breaks the product:** relies on runtime Python, spaCy in Pyodide, `nltk.download()` in the browser, or API calls during the Netlify build.
3. **Fabrication or untraceable numbers:** an invented source, record, version or metric, or a user-facing number not computed from data.
4. **Legal or ethical exposure:** bulk abstract export, missing attribution, secrets in the repo or `site/`, author profiling.
5. **False test claims:** a test reported as passing that was not run, or a test weakened or skipped to get green.
6. **Build or deploy failure:** the documented build command fails from a clean venv, or a production deploy happens without the project lead's go-ahead.
7. **Agent or skill silently not loading** when it owns a deliverable on the critical path.

### Major: fix before Phase 13 unless Atlas accepts the risk in writing

* A wrong but non-misleading technical claim (stale version, wrong limit) in docs or reports.
* A missing required section, report or label that users or graders will look for.
* Ownership gaps or overlaps (no owner or two owners for a deliverable).
* Accessibility failures with real user impact (serious or critical axe violations, keyboard trap, no labels).
* Measurable performance regression beyond the documented budget.
* Evaluation reported without n or without metric definitions.

### Minor: fix when convenient

* Wording, formatting or consistency issues that do not change meaning.
* Context bloat (long preloaded skills) without demonstrated harm.
* Redundancy between notes; nice-to-have tests; small refactors.

## Tie-breakers

* **Who is affected?** End users or graders seeing a false statement → raise one level.
* **Is it reversible later?** A deploy, a publication or data released under a licence → raise one level.
* **Confidence:** if the problem is real but its impact is uncertain, keep the lower level and state the uncertainty. Do not inflate a finding to get attention ("must not invent problems to appear thorough").

## Finding record

```markdown
### F-12 [major] <title>
Evidence: <file:line or URL + date re-checked>
Rule/standard violated: <CLAUDE.md §x | docs/... | official doc URL>
Impact: <who or what, how>
Recommendation: <smallest fix> · Owner: <agent id>
Status: open | fixed (re-checked YYYY-MM-DD by <how>) | accepted risk (by Atlas, reason)
```

## Score summary for the audit report

Report counts per severity and per area, for example:

| Area | Blocking | Major | Minor |
|---|---|---|---|
| Methodology and claims | | | |
| Architecture and build | | | |
| Data and licensing | | | |
| Tests and QA | | | |
| Team and configuration | | | |

Delivery readiness = **zero open blocking findings** and every open major finding either fixed or accepted in writing by Atlas.

## Sources

* `CLAUDE.md` §5 (blocking / major / minor; blocking resolved before delivery), §7–§10. Verified: 2026-12-03.
* `docs/expert-roster.md`, Meta profile (quality standards, boundaries) and Phase 10 row. Verified: 2026-12-03.
* axe-core impact levels used for the accessibility rows (minor, moderate, serious, critical): https://github.com/dequelabs/axe-core/blob/develop/doc/API.md (results objects). Fetched 2026-12-03; the mapping of axe "serious/critical" to our "major" is a project recommendation, not an axe rule.

## How this applies to EDUINTEL

* All Phase 10 review pairs (Lex↔Syntax, Scholar+Evidence, Curator+Ethics, Architect+Netlify, Meta) use this rubric, so Atlas can merge their findings into one table.
* The blocking list mirrors the prohibited assumptions in `CLAUDE.md` §10. When §10 changes, update this note on the same day.
