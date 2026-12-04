# EDUINTEL Team Audit Re-check (Step 5): Rounds 1 and 2

**Auditor:** Meta (`meta-agent`) · **Date:** 2026-12-04 · **Re-checks:** `reports/meta-team-audit.md` (TV-001..TV-023) against `docs/team-validation.md` and the ADRs in `docs/adr/0001..0005`.

* **Round 1** checked commit `b722bf4`. Its full evidence text is preserved in this file at commit `36e664f`.
* **Round 2** checked commit `36e664f` on branch `claude/intelligent-goodall-32cdjb`, against Atlas's section "Round 2: Meta's re-check and follow-up fixes" in `docs/team-validation.md`.

**Rule applied:** binding instructions (`.claude/skills/**`, `.claude/agents/*.md`, `CLAUDE.md`, `scripts/team/team_data.py`) must agree with the ADRs. Knowledge notes and older research docs may keep a superseded design only under a "Superseded in part by ADR-..." banner.

## Mechanical checks (Round 2)

| Check | Command | Result |
|---|---|---|
| Validator | `.venv/bin/python scripts/team/validate_team.py` | `65/65 checks passed`, exit 0 |
| Generated-doc drift | `git archive HEAD` into the scratchpad, run `generate_docs.py` and `generate_agents.py`, then `diff -rq` against `docs/` and `.claude/agents/` | No differences |
| Skill "Who holds" vs `team_data.holders()` | scratchpad script, n = 39 skills | 0 mismatches (Round 1: 4) |
| Layout grep | `grep -rnE "pipeline/export/schemas\|/data/v/\|site/data/v/\|nltk_data/v1" .claude CLAUDE.md scripts` | 0 hits |
| Graph skill example (Atlas's claim) | the `python` block of `knowledge-graph-modeling/SKILL.md`, extracted and run with `.venv/bin/python -I` | 1 edge, `weight 3`, `npmi 0.437`, exit 0. **Claim confirmed.** |

## Verdicts

Severity of what remains: **M** = major, **m** = minor. "—" means the item was already resolved in Round 1.

| ID | Round 1 | Round 2 | Round 2 evidence | Remaining action (owner) |
|---|---|---|---|---|
| TV-001 | PARTIAL | **RESOLVED** | Three skills now say their shapes are the `data` payload inside the ADR-0001 envelope: `entity-ruler-patterns/SKILL.md:26`, `knowledge-graph-modeling/SKILL.md:26` and `statistical-text-analysis/SKILL.md:26`. `CLAUDE.md:64` states the envelope `{schema, schema_version, provenance, data}`, which agrees with ADR-0001 §3 and `static-json-data-contracts`. | Process note: `CLAUDE.md` was edited in `36e664f`. Whether the project lead approved it is **UNVERIFIED**; Atlas should confirm. |
| TV-002 | PARTIAL | **PARTIAL (m)** | `handoff-template.md:47` now uses `[[0,142]]`. The prose at `spacy-pipeline-engineering/SKILL.md:26` uses `record_id`. Banners are in place at `docs/spacy-research.md:292` and `docs/nltk-research.md:260`. **But** the same skill's code example still emits `"id": rec_id` (`spacy-pipeline-engineering/SKILL.md:39`). | Syntax: change `:39` to `"record_id": rec_id`. |
| TV-003 | PARTIAL | **PARTIAL (M)** | The paths are fixed (`content-hashing-and-versioning.md:42,63`; `ethics-and-responsible-research.md:127`). **New problem: the hash contract between Curator and Pipeline does not match.** <br>• Pipeline computes `corpus_sha256 = tree_sha256(Path("data/raw"))` and compares it with the manifest (`knowledge/pipeline-engineer/content-hashing-and-versioning.md:63`). <br>• Curator's binding manifest schema stores `snapshot_sha256`, the hash of the snapshot *file* (`.claude/skills/dataset-acquisition-provenance/manifest-schema.json:11`; `knowledge/dataset-expert/provenance-and-reproducibility.md:32`). <br>• Curator also keeps raw pages under `data/raw/<date>/...`, and these "may be gitignored" (`dataset-acquisition-provenance/SKILL.md:30`). <br>A tree hash therefore never equals the file hash, and it differs between a local checkout and Netlify. `provenance-and-reproducibility.md:42` also calls the field `build_info.corpus_hash`. | Architect adds one line to ADR-0001 §3: "`corpus_sha256` = sha256 of the bytes of `data/raw/snapshot-YYYY-MM-DD.json`, equal to the manifest's `snapshot_sha256`". Pipeline then changes note `:63` to hash that file. Curator renames `build_info.corpus_hash` to `corpus_sha256` at `provenance-and-reproducibility.md:42`. |
| TV-004 | PARTIAL | **RESOLVED** | `study-design-classification/SKILL.md:15,26` and `research-taxonomy-design/SKILL.md:16` now point to `data/metadata/{design_rules,taxonomy}.json`. 0 holder mismatches. | none |
| TV-005 | PARTIAL | **PARTIAL (m)** | Rows 5 and 6 of the note now match. **But** three rows of `knowledge/orchestrator/phase-plan-dependency-graph.md` still differ from `PHASES`: <br>• `:11` (Phase 1) omits "Architect writes `schemas/*.json`" (`team_data.py:674`); <br>• `:13` (Phase 3) omits Validation and Pipeline's skeleton (`:676`); <br>• `:17` (Phase 7) still lists `schemas/*.json` as a Phase 7 output. | Atlas: copy rows 1, 3 and 7 from `PHASES`. |
| TV-006 | PARTIAL | **PARTIAL (M)** | ADR-0004:14 and `team_data.py:485,525` now give one owner each to `requirements.txt`, the `site/nltk_data` zips and the `site/py/nltk_core.py` copy. The content-vs-export rule is in ADR-0004:31. There is one validity audit, Evidence's (`team_data.py:465`). **But** the Pyodide skill still builds `live_nltk.py` as a self-contained module and never loads `nltk_core.py`: <br>• `pyodide-browser-python/SKILL.md:55` fetches only `/py/live_nltk.py`; <br>• `:75` onward re-implements the functions; <br>• the string `nltk_core` appears nowhere in the skill. <br>ADR-0004:18 says `live_nltk.py` is "a thin wrapper importing a copy of `nlp/nltk_core.py`". A Sonnet agent following the skill would fork the code and lose build/browser parity. | Pyodide: in `:55`, fetch `/py/nltk_core.py` and write it into the Pyodide FS on `sys.path` before running `live_nltk.py`. Make the `:75` example import from `nltk_core`. Add `site/py/nltk_core.py (copied by pipeline/export)` to `:27`. Verify with the existing Node run. |
| TV-007 | PARTIAL | **RESOLVED** | ADR-0002 banners are at the top of `knowledge/frontend-engineer/web-workers.md` and `knowledge/pyodide-engineer/web-workers.md`. The `module-boundaries.md` banner points to `nltk_core.py`. | none |
| TV-008 | RESOLVED | — | | |
| TV-009 | RESOLVED | — | | |
| TV-010 | PARTIAL | **PARTIAL (m)** | `docs/technical-recommendations.md:78` now says about 4,000 records. **But** `dataset-acquisition-provenance/SKILL.md:63` still says "to reach the 2,500 target". | Curator: change it to "to reach the ADR-0003 target". |
| TV-011 | PARTIAL | **RESOLVED** | ADR-0005:9 limits institutions to search or an alphabetical table, never a ranked top-N. `privacy-by-design/SKILL.md:44` and `gdpr-basics.md:48` agree with it. | none |
| TV-012 | PARTIAL | **PARTIAL (m)** | ADR-0004:29-30 bars every spec author from being the sole annotator and limits tuning to the dev split. `team_data.py:636` and `nlp-evaluator.md:45` were reworded, and `annotation-protocols/SKILL.md:17,25` and `abstract-interpretation/SKILL.md:16` are aligned. **But** the skill's supporting template still says `data/annotations/benchmark_ids.json` (`.claude/skills/annotation-protocols/guidelines-template.md:17`). | Validation: change it to `data/annotations/benchmark/FROZEN.json`. |
| TV-013 | PARTIAL | **RESOLVED** | `knowledge/methodology-expert/duplicate-detection.md:25` now follows ADR-0003. | none |
| TV-014 | PARTIAL | **RESOLVED** | `inclusion-exclusion-criteria-pico.md:41` says I7 is "removed before screening". | none |
| TV-015 | RESOLVED | — | | |
| TV-016 | PARTIAL | **RESOLVED** | ADR-0002:25 now says `k12`. `grep -rn k_12` finds 0 hits outside `docs/team-validation.md`. | none |
| TV-017 | RESOLVED | — | | |
| TV-018 | PARTIAL | **RESOLVED** | `knowledge-graph-modeling/SKILL.md:9,18,37` follow ADR-0005 (ego SVGs, `min_support` 5). The edge field is `records` both there and in `static-json-data-contracts/SKILL.md:50`. The example runs. | none |
| TV-019 | RESOLVED | — | | |
| TV-020 | RESOLVED | — | | |
| TV-021 | PARTIAL | **RESOLVED** | Grep for "3.9.2 locally" or "local nltk is 3.9.2" finds 0 hits. `python-build-pipelines/SKILL.md:44` says the preflight must **fail**. The "Tested code (nltk 3.9.2)" headings are accurate history. | none |
| TV-022 | RESOLVED | — | | |
| TV-023 | RESOLVED | — | | |
| N-1 | new | **RESOLVED** | `gap_matrix.json` is used in `static-json-data-contracts:50`, `research-gap-analysis:15` and `data-visualization:16`. The only `gaps.json` left is in a bannered note. | none |
| N-2 | new | **RESOLVED** | `netlify.toml.example:29` targets `/js/pyodide-worker.mjs`. | none |
| N-3 | new | **RESOLVED** | The package map at `software-architecture-design/SKILL.md:32` includes `nltk_core.py`, `schemas/`, `docs/adr/` and `site/py/`. | none |
| N-4 | new | **RESOLVED** | `CLAUDE.md:65` points to `docs/adr/`. Approval is UNVERIFIED (see TV-001). | Atlas: confirm the project lead's approval. |
| N-6 | new (R2) | **OPEN (m)** | `study-design-classification/SKILL.md:36` writes `site/data/eval_design.json`. `CLAUDE.md` §9 says NLP evaluation numbers come from `site/data/evaluation.json`, and ADR-0004 gives evaluation to Validation. | Method: change it to "Validation scores the design labels into `site/data/evaluation.json` (component `study_design`)". |

(N-5 is folded into TV-003.)

**Tally:**
* Of the 15 Round 1 PARTIAL items, 9 are now RESOLVED and 6 are still PARTIAL (TV-002, 003, 005, 006, 010, 012).
* N-1 to N-4 are RESOLVED.
* One new minor item (N-6) is open.
* Overall: 17 of 23 TV findings are resolved, and none is NOT RESOLVED.

## Overall verdict (Round 2)

**Ready for Step 6, with two small major fixes required before the agents they affect start.** Every contract that the Phase 3–7 producers and consumers share is now consistent: the envelope, offsets, entity ids, graph scope, ownership and privacy. The validator is green and nothing has drifted.

The two remaining majors are each a one- to three-line edit:
1. **TV-003 (corpus hash definition).** Fix it before Curator writes the first manifest in Phase 1. Otherwise the build's "fail loudly" hash check will fail on the first integration run, or pass vacuously.
2. **TV-006 (Pyodide skill does not load `nltk_core.py`).** Fix it before Phase 8 starts.

The four minors (TV-002, 005, 010, 012) and N-6 can be batched during Step 6.

One process item remains: Atlas edited `CLAUDE.md` (lines 64–65). Under my brief, `CLAUDE.md` changes need the project lead's go-ahead, and that approval is UNVERIFIED.

I will mark the remaining items resolved only after re-running the evidence above.

## Sources consulted

* **Knowledge:** `knowledge/meta-agent/README.md`, `audit-contradiction-detection.md` and `finding-severity-rubric.md` (Verified 2026-12-03); the other notes are cited inline.
* **Docs:** `CLAUDE.md`, `docs/team-validation.md` (Round 2 section), `docs/adr/0001`–`0005`, `reports/meta-team-audit.md`, `docs/technical-recommendations.md`, `docs/spacy-research.md`, `docs/nltk-research.md` and `docs/ethics-and-responsible-research.md`.
* **External:** none needed. All verdicts rest on repository files and the commands above, run on 2026-12-04.
