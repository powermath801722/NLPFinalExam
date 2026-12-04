# EDUINTEL Team Audit (Step 5): Meta findings

**Auditor:** Meta (`meta-agent`) · **Date:** 2026-12-04 · **Requested by:** Atlas (`orchestrator`) · **Finding IDs:** `TV-###`

## 0. Scope, method and what was not repeated

**In scope:** the 18 agent files in `.claude/agents/`, the 39 skills in `.claude/skills/`, the 18 folders in `knowledge/`, `CLAUDE.md`, `docs/expert-roster.md`, `docs/skill-matrix.md`, `docs/agent-brains.md` and `scripts/team/team_data.py`. Where an in-scope file depends on a research doc in `docs/`, I read that doc too.

**Not repeated:** the 65 structural checks in `scripts/team/validate_team.py` (report: `reports/team-validation-auto.md`).

**Mechanical checks re-run (only the ones the validator does not cover):**

| Check | Command | Result |
|---|---|---|
| Validator still green | `.venv/bin/python scripts/team/validate_team.py` | `65/65 checks passed` |
| Generated-doc drift | Copied the tracked files to a scratch directory, ran `generate_docs.py` and `generate_agents.py` there, then `diff -rq` against `docs/` and `.claude/agents/` | No differences. The working tree is clean. |
| Every agent file has the mandatory knowledge-first section | `grep -l "Before you do anything: read your knowledge (mandatory)" .claude/agents/*.md \| wc -l`, and a per-agent check for `knowledge/<id>/README.md` | 18 of 18. None missing. |
| Knowledge-note hygiene | Per-folder check for `Verified` and "How this applies to EDUINTEL" | Every note has both. Some READMEs have no `Verified` line, which is not required. |
| Local environment | `.venv/bin/python -c "import nltk, spacy; ..."` | Python 3.13.18, **nltk 3.9.2**, spaCy 3.8.18, en_core_web_sm 3.8.0 |
| Dedup reference code in the skill | `.venv/bin/python -I .claude/skills/deduplication-record-linkage/dedup.py` | `dedup.py self-tests passed`, exit 0 |
| Preloaded skill volume per agent | Sum of `wc -c` over the `SKILL.md` files in each agent's `skills:` list | From 44 KB (Atlas, 7 skills) to 122 KB (Syntax, 17 skills) |

**Severity scale** (`knowledge/meta-agent/finding-severity-rubric.md`; `team-audit-gap-detection` skill):

* **Blocking:** contradicts the fixed architecture, or would ship wrong data, before Step 6 work starts.
* **Major:** likely to cause wrong work or rework. Fix it before the affected phase starts.
* **Minor:** clarity or consistency.

## 1. Summary

| Area | Blocking | Major | Minor |
|---|---|---|---|
| Missing expertise / phase coverage | 0 | 3 | 0 |
| Ownership overlap and ambiguity | 0 | 2 | 1 |
| Contradictions (paths, contracts, versions, windows, thresholds) | 1 | 5 | 6 |
| Unverified or risky claims | 0 | 1 | 0 |
| Complexity and model assignment | 0 | 0 | 3 |
| Meta's own knowledge and deliverables | 0 | 0 | 1 |
| **Total** | **1** | **11** | **11** |

Answers to the six questions in the brief are in §8. The verdict is in §9.

---

## 2. Blocking

### TV-001 [blocking] Three incompatible layouts for the static data contract (paths, schema location, cache headers)

**Evidence**

* **Layout A, flat** (the fixed architecture):
  * `CLAUDE.md:16` writes to `site/data/*.json`.
  * `CLAUDE.md:64` says "follows the schemas in `schemas/`".
  * `CLAUDE.md:18` serves NLTK data from `site/nltk_data/*.zip`.
  * The Architect deliverable is `schemas/*.json` (`docs/expert-roster.md:433`).
* **Layout B, `pipeline/export/schemas/`:**
  * `.claude/skills/static-json-data-contracts/SKILL.md:21`
  * `.claude/skills/python-build-pipelines/SKILL.md:29`
  * `.claude/skills/structured-handoff/SKILL.md:26` and `handoff-template.md:17`
  * `.claude/skills/automated-testing/test-plan-checklist.md:17`
  * `.claude/skills/orchestration-parallel-planning/plan-template.md:15`
  * The Architect's own note, `knowledge/software-architect/json-schema-data-contracts.md:74`, contradicts the Architect's own roster deliverable.
* **Layout C, content-hashed `site/data/v/<hash>/`:**
  * `knowledge/software-architect/json-schema-data-contracts.md:74,84`
  * `knowledge/software-architect/static-data-architecture.md:63`
  * `knowledge/netlify-engineer/headers-and-caching.md:64,83`
  * `knowledge/frontend-engineer/fetch-json-error-handling.md:39,61`
  * `knowledge/netlify-engineer/redirects-and-routing.md:45`
  * `knowledge/pyodide-engineer/nltk-data-in-browser.md:86` (`site/nltk_data/v1/`)
* **Envelope fields differ.** `CLAUDE.md:64` says every file carries `pipeline_version` and `snapshot_date` (via `build_info.json`). The Architect note's envelope uses `data_version` instead (`knowledge/software-architect/json-schema-data-contracts.md:75`).
* **Cache trap.** The template Netlify will copy, `.claude/skills/netlify-deployment/netlify.toml.example:24-27`, and the draft in `docs/netlify-architecture.md:357-364` both set `Cache-Control: public, max-age=31536000, immutable` on `/data/*` and `/nltk_data/*`. Under Layout A the file names are *not* content-addressed, and that includes `site/data/build_info.json`. Browsers would then keep stale data for up to a year after a redeploy. Netlify's own note warns about exactly this (`docs/netlify-architecture.md:381`; `knowledge/netlify-engineer/headers-and-caching.md:16`). However, the copy-ready template applies the header by default and leaves the condition to a comment. The agent most likely to copy it runs on Haiku.

**Why blocking:** In wave W1, Architect, Pipeline, Interface, Visual, Pyodide, Netlify and Quality all start building against this contract in parallel (`knowledge/orchestrator/phase-plan-dependency-graph.md`, Parallel waves). Two of the three layouts contradict `CLAUDE.md` §2/§6. Whichever one is used, at least four agents will produce code that does not connect, and the cache header can ship stale evidence counts to users.

**Proposed fix (owner: `software-architect`; Atlas decides):**

1. Before W1, write one ADR (`docs/adr/0001-static-data-layout.md`) that fixes:
   * the schema location (`schemas/` as in `CLAUDE.md`, or amend `CLAUDE.md`);
   * flat vs versioned data paths;
   * the envelope fields;
   * the NLTK zip path.
2. Each owner then updates the losing references: the skills listed above, plus the Architect, Netlify, Frontend and Pyodide notes.
3. Netlify changes `netlify.toml.example` so that `immutable` is **commented out by default** and is only enabled for paths that are actually versioned.

**Re-check:** `grep -rnE "pipeline/export/schemas|/data/v/|site/data/v/|nltk_data/v1" .claude knowledge docs CLAUDE.md` returns only the chosen layout, and `netlify.toml.example` has no active `immutable` header on an unversioned path.

---

## 3. Major

### TV-002 [major] The one contract `CLAUDE.md` mandates (Lex↔Syntax sentence offsets) is defined in two shapes

**Evidence**

| Source | Shape | Key |
|---|---|---|
| `.claude/skills/structured-handoff/SKILL.md:38` and `handoff-template.md:47` | `{"record_id", "sentences": [{"start", "end"}]}` in `data/processed/sentences.json` | `record_id` |
| `.claude/skills/spacy-pipeline-engineering/SKILL.md:26,40` (the skill Syntax preloads as expert) | `"sents": [[start, end], ...]` inside a per-document object | `"id"` |

`CLAUDE.md` §5 requires "one sentence-offset contract".

**Proposed fix:** Syntax (`spacy-expert`) is the producer and chooses the shape. Architect records it in `schemas/`. The other skill is aligned to it.

**Re-check:** `grep -rn '"sents"\|"sentences"' .claude/skills` shows one shape.

### TV-003 [major] Snapshot and manifest paths differ between producer (Curator) and consumer (Pipeline)

**Evidence**

* **Producer side (Curator):**
  * `CLAUDE.md` §2 and `docs/technical-recommendations.md:37-38`: `data/raw/snapshot-YYYY-MM-DD.json` plus `data/metadata/manifest.json`.
  * This matches the Curator deliverables (`docs/expert-roster.md:283-284`).
* **Consumer side (Pipeline):** `knowledge/pipeline-engineer/content-hashing-and-versioning.md:42,63` reads `data/raw/manifest.json` and hashes the whole `data/raw` tree.
* **Research docs that agents read first:**
  * `docs/academic-datasets.md:380` uses `data/snapshots/<YYYY-MM-DD>-v<n>/`.
  * `docs/netlify-architecture.md:208,232,261,276` uses `data/snapshots/<date>/records.jsonl` and the command `python -m acquire`, which matches no module in the package map.
  * `docs/ethics-and-responsible-research.md:127` uses `data/raw/2026-12-03/`.
  * `docs/netlify-architecture.md:279` itself says `data/raw/`, so that doc contradicts itself.

**Impact:** Curator (Sonnet) writes one path and Pipeline (Sonnet) reads another. The build's "fail loudly" hash check would fail on the first integration run.

**Proposed fix:** Curator (`dataset-expert`) and Pipeline (`pipeline-engineer`) confirm the `CLAUDE.md` layout in the handoff contract. Architect updates `docs/netlify-architecture.md` §3 and `docs/academic-datasets.md` §4.5. Ethics updates its doc's line 127. Pipeline updates its note.

**Re-check:** `grep -rn "data/snapshots\|data/raw/manifest\|python -m acquire" docs knowledge .claude` returns nothing.

### TV-004 [major] No implementing owner for the Phase 5–6 Python modules

**Evidence**

* `docs/technical-recommendations.md:49-50` places `nlp/classification` (taxonomy over 12 dimensions, study design, claim/limitation/causal cues) and `nlp/advanced` (TF-IDF, NMF, similarity, trends, gap matrix, co-occurrence) in the build.
* Phase 5 leads are Scholar, Method and Evidence (`docs/expert-roster.md:760`). None of them holds `python-engineering` (`docs/skill-matrix.md:22`: holders are Pipeline, Lex, Syntax, Curator, Pyodide, Graph, Quality, Validation and Architect).
* Evidence's deliverable is "`nlp/classification/claims.py` rules" (`expert-roster.md:359`).
* Method's deliverable is "nlp design-cue lexicon" (`:322`).
* `study_design.py` (`.claude/skills/study-design-classification/SKILL.md:15`) and `taxonomy.py` (`.claude/skills/research-taxonomy-design/SKILL.md`) have **no deliverable owner**.
* `nlp/advanced/tfidf.py`, `topics.py` and `trends.py` are covered by `statistical-text-analysis`, whose expert is Lex (`SKILL.md:12,98`), but they are not in Lex's deliverables (`expert-roster.md:168-171`).
* `nlp/advanced/gaps.py` (`research-gap-analysis/SKILL.md`) has no implementer. Only Graph (`graph.py`) has an `nlp/advanced` deliverable.

**Impact:** Atlas has no single accountable owner to route these files to (`CLAUDE.md` §5, "exactly one accountable owner"). The Opus research agents would either write production Python without the engineering skill or wait for a handoff nobody owes.

**Proposed fix (Atlas decides; edit `team_data.py`, then regenerate):** Split *specification* from *implementation*.

* Method, Evidence and Scholar own rule specs and lexicon JSON.
* A named implementer owns each module:
  * `nlp/classification/*` → Pipeline (or Lex for cue-matching code);
  * `nlp/advanced/{tfidf,topics,trends}.py` → Lex;
  * `nlp/advanced/gaps.py` → Graph or Pipeline.
* Add these paths to the deliverables.

**Re-check:** every module in `technical-recommendations.md` §4.1 appears in exactly one agent's deliverables.

### TV-005 [major] The phase table omits real work and real dependencies

**Evidence** (`docs/expert-roster.md:754-768`, hard-coded in `scripts/team/generate_docs.py:132-143` rather than in `team_data.py`, which the roster calls the "single source of truth", `expert-roster.md:5`)

1. **Pipeline leads no phase before 12.** Phase 9 nevertheless "waits on … builds" (`:764`), and `pipeline/build.py` plus `site/data/*.json` are Pipeline deliverables (`:468-469`).
2. **Validation appears only in Phase 9.** But the roster says Validation, Lex and Syntax agree criteria "*before* the rules are tuned" (`:61`), and Atlas's plan starts annotation guidelines in W1 (`knowledge/orchestrator/phase-plan-dependency-graph.md`, Parallel waves).
3. **Phase 3 (`:758`) does not list Syntax's sentence-offset contract**, although Lex "Depends on spacy-expert (sentence offsets contract)" (`:173`).
4. **Phase 4 (`:759`) does not list the Architect JSON contract**, although Syntax depends on it (`:213`).
5. **Architect's `schemas/*.json` sits in Phase 7** in the orchestrator note, while the waves start it in W1.

**Impact:** An agent reading only the roster table will schedule Pipeline and Validation too late. This is the serialisation the orchestration skill warns against.

**Proposed fix (owner: `orchestrator`):**

* Move the phase table into `team_data.py`.
* Add Pipeline to Phase 7 ("build skeleton on fixtures").
* Add Validation to Phase 1/2 ("guidelines + benchmark draw").
* Add the missing Phase 3/4 inputs.
* Regenerate the docs.

### TV-006 [major] Overlapping or two-owner deliverables

**Evidence**

| Artifact | Owner A | Owner B |
|---|---|---|
| `nlp/classification/claims.py` rules | Evidence (`expert-roster.md:343,359`) | Scholar, expert of `abstract-interpretation`, which "designs" the same claim/limitation rules (`.claude/skills/abstract-interpretation/SKILL.md:15,80`; roster `:234`) |
| `site/js/charts.js` | Visual (`expert-roster.md:576`) | Interface owns `site/js/*` (`:542`) |
| `site/data/graph.json`, `entity_patterns.json`, `evaluation.json` | Graph, Syntax, Validation (`:610,209,681`) | Pipeline owns `site/data/*.json` (`:469`) |
| `site/data/flow.json` | "Curator and Method agents produce" it (`knowledge/visualization-expert/prisma-2020-flow-diagram.md:80`) | Pipeline (`site/data/*.json`); `prisma-flow-reporting` expert is Method |
| `site/py/live_nltk.py` | Pyodide (`expert-roster.md:397`) | "generated or copied by `pipeline/export/`" (`knowledge/software-architect/module-boundaries.md:79`); "share the module, or copy it at build time" (`knowledge/nltk-expert/pyodide-compatibility.md:70`) |
| `nlp/lexicons/design_cues.json` | Method (`study-design-classification/SKILL.md:15`) | Lex owns `nlp/lexicons/*.json` (`expert-roster.md:169`) |
| "validity audit" | Scholar, "validity audit notes" (`:248`) | Evidence, "validity audit" (`:362`) |

**Proposed fix (owner: `orchestrator`, in `team_data.py`):** Adopt one rule: *a domain agent owns the module and its content; Pipeline owns only the export step and the write to `site/data/`*. Then:

* Name `charts.js` as Visual's, excluded from Interface's `site/js/*`.
* Make `live_nltk.py` a build-time copy of `nlp/nltk_layer.py` (Lex owns the content, Pipeline the copy, Pyodide the loader).
* Name Scholar as reviewer, not designer, of `claims.py`.
* Merge the two "validity audit" deliverables into one Phase 10 Scholar+Evidence report.

### TV-007 [major] The Pyodide worker message protocol is defined twice, incompatibly, inside a circular dependency

**Evidence**

| Source | Worker sends | Notes |
|---|---|---|
| `knowledge/frontend-engineer/web-workers.md:52-57` | `{type, id, payload}`, errors as `payload.message` | no `ready` message |
| `knowledge/pyodide-engineer/web-workers.md:54-62,80-81` | `{type:"result", id, json}` and `{type:"error", id?, error}` | adds `{type:"ready"}` |

The roster has Pyodide depend on frontend-engineer (`expert-roster.md:401`) and Interface depend on pyodide-engineer (`:544`), with no owner for the interface between them.

**Proposed fix:** Architect owns the worker message contract as a schema (`schemas/worker-messages.schema.json` or equivalent), written before Phase 8. Interface and Pyodide both build to it.

### TV-008 [major] Inclusion year window: 2010 in the method doc, 2015 everywhere else

**Evidence**

* `docs/research-methodology.md:83` says "Fixed time window, for example 2010 to the snapshot date".
* `docs/research-methodology.md:92` (criterion I2) says "[2010, snapshot year]".
* `docs/technical-recommendations.md:91-92` and every acquisition skill (`academic-literature-search/SKILL.md:31`, `dataset-acquisition-provenance/SKILL.md:39-41`, `prisma-flow-reporting/SKILL.md:29`) use **2015–2026**.
* Method, who owns `data/metadata/inclusion_criteria.json` (`expert-roster.md:321`), is told to read `research-methodology.md` first (`.claude/agents/methodology-expert.md`).

**Impact:** The I2 exclusion count in the PRISMA-style flow will be wrong or inconsistent with the query filter.

**Proposed fix:** Method decides, writes the window into `inclusion_criteria.json`, and the losing doc is updated. Note that with a 2015 query filter, I2 should exclude zero records, and the flow should say why.

### TV-009 [major] Acquisition skills omit OpenAlex `include_pulled`, so the retracted count would silently be zero

**Evidence**

* Five knowledge notes state that OpenAlex hides pulled (including retracted) works from list and search results unless `include_pulled=true`:
  * `knowledge/academic-research/source-evaluation.md:32,45`
  * `knowledge/evidence-expert/retractions.md:23,44`
  * `knowledge/methodology-expert/inclusion-exclusion-criteria-pico.md:41`
  * `knowledge/dataset-expert/README.md:19`
  * `docs/academic-datasets.md:506`
* The skills Curator preloads give copy-ready query strings with no `include_pulled` and no separate `is_retracted:true` pass (`dataset-acquisition-provenance/SKILL.md:39-41`; `academic-literature-search/SKILL.md:41-43`).
* `CLAUDE.md` §7 requires "Retracted works are excluded and counted".

**Measured 2026-12-04 (live OpenAlex API, n = 1 query pair):** the title search `"effect of ChatGPT on students"` with `publication_year:2025` returned **2** results by default and **3** with `include_pulled=true`. The extra work is W4410129808, Wang & Fan 2025, `is_retracted: true`. Explicit `is_retracted:true` or `doi:` filters do return pulled works (count 102 for `primary_topic.id:T14414,is_retracted:true` either way), so the knowledge notes' "or a separate `is_retracted:true` pass" works.

**Proposed fix:** Curator adds the retraction pass to both skills' query recipes and to the manifest (`include_pulled` field, as already in `knowledge/dataset-expert/provenance-and-reproducibility.md:28`).

### TV-010 [major] Corpus size is undecided, and the architecture's numbers describe a different query

**Evidence**

* `docs/technical-recommendations.md:20` says "Live counts: 5,478 records for the precision query" and does not mention the citation floor.
* `docs/academic-datasets.md:276` says the 5,478 figure is *with* `cited_by_count:>9`, and that without it the count is "higher (not measured)".
* `.claude/skills/dataset-acquisition-provenance/SKILL.md:39` gives the floor-free URL as the main pull.
* Size and build budgets assume "about 2,500–3,500 records" (`technical-recommendations.md:78`).

**Measured 2026-12-04 (live OpenAlex API):**

| Query | Count |
|---|---|
| Floor-free precision query (exact filter from the skill) | **28,696** |
| Same query plus `cited_by_count:>9` | 5,478 |

**Impact:** A Curator following the skill verbatim pulls about 8–11× the budgeted corpus. That size is untested against the Explorer index budget (~1.5 MB) and build time. The alternative, the citation floor, biases against 2025–2026 work (`academic-datasets.md:276`).

**Proposed fix:** Scholar + Method (Opus) decide the sampling frame (no floor plus seeded year-stratified sample of N, or floor), record it as a Phase 1 decision, and Curator records it in the manifest. Architect corrects `technical-recommendations.md:20` to state the floor.

### TV-011 [major] The planned "Researcher & Institution Explorer" conflicts with the no-author-profiling rule and has no spec or owner

**Evidence**

* `docs/project-overview.md:54` lists "Researcher & Institution Explorer" among the 18 modules that Interface must build (`team_data.py:552`, "its 18 sections").
* `CLAUDE.md` §7 says "No author leaderboards or individual profiling. Author names are personal data."
* `docs/ethics-and-responsible-research.md:56` says "no author profiles, no author rankings".
* The only team mention of the risk is a pitfall line in `.claude/skills/privacy-by-design/SKILL.md:70`.

**Proposed fix:** Ethics (`research-ethics`) and Scholar define the module's allowed content before Phase 7, for example institution- and country-level counts only, with author names appearing only on record detail pages with attribution. Atlas records the decision. Interface builds to it.

### TV-012 [major] Held-out benchmark integrity depends only on instructions, and two roles cut against it

**Evidence**

* `data/annotations/` lives in the same repository, and Lex, Syntax, Method and Evidence all have `Read`/`Bash` (`.claude/agents/*.md` frontmatter).
* **Role conflict 1:** Scholar's skill tells it to label sentence roles in `data/annotations/` gold sets (`abstract-interpretation/SKILL.md:16`) *and* to design the `claims.py` rules (`:15`).
* **Role conflict 2:** Method co-authors the design annotation guidelines and owns the design cues (`expert-roster.md:306-307`).
* **Role conflict 3:** Validation's responsibility "require fixes and re-measure (report before and after)" (`expert-roster.md:664`) is benchmark-driven tuning, which `knowledge/nlp-evaluator/circular-evaluation-and-held-out-sets.md:31` says ends the hold-out after two rounds.

**Impact:** Evaluation numbers in `site/data/evaluation.json` could be optimistic without being labelled so. That is an evidence-honesty risk under `CLAUDE.md` §9.

**Proposed fix (owner: `nlp-evaluator`):**

1. Keep benchmark ids and gold files out of every rule author's task brief.
2. Have Atlas brief rule authors with dev-split paths only.
3. Record the annotators of each pass and require that the rule author for a component is not its sole annotator.
4. Reword `:664` to "error analysis on the dev split; benchmark re-scored once per release, rounds counted and reported".

---

## 4. Minor

### TV-013 [minor] The fuzzy dedup thresholds have three versions

**Evidence**

| Source | Rule |
|---|---|
| `docs/research-methodology.md:110` | token-set ≥ 0.92 **and** shared surname |
| `knowledge/methodology-expert/duplicate-detection.md:25` | same as above (Method's note) |
| `docs/academic-datasets.md:310` | `token_sort_ratio` ≥ 95, with a 90–95 review band |
| `.claude/skills/deduplication-record-linkage/SKILL.md:53` and `dedup.py` | `SequenceMatcher` ≥ 0.95, chosen unilaterally |

The skill does flag the conflict and requires recording it in the manifest. Even so, the Curator+Method Phase 10 review pair would be checking against different rules.

**Fix:** Method and Curator agree one rule, and the other sources are updated. These remain untested defaults until validated on 100+ pairs, as the skill says.

### TV-014 [minor] Retraction placement in the flow is inconsistent

* `prisma-flow-reporting/SKILL.md:28` counts retracted records as "removed before screening".
* `deduplication-record-linkage/SKILL.md:52` says "excluded at screening".
* `knowledge/methodology-expert/inclusion-exclusion-criteria-pico.md:41` makes it screening criterion I7.

**Fix:** Method picks one box.

### TV-015 [minor] `requirements-build.txt` vs `requirements.txt`

`docs/nltk-research.md:335` pins NLTK in `requirements-build.txt`. Netlify auto-installs only `requirements.txt` (`CLAUDE.md` §2; `docs/netlify-architecture.md:32`).

**Fix:** Lex corrects the file name.

### TV-016 [minor] EntityRuler canonical id style differs

* `docs/spacy-research.md:101,114` uses `gpt-4`.
* `docs/spacy-research.md:271-272` and `.claude/skills/entity-ruler-patterns/SKILL.md:17` use snake_case `gpt_4`.

**Fix:** Syntax normalises the doc to snake_case.

### TV-017 [minor] Browser vs build sentence segmentation is a parity gap with no UI label requirement

* The build uses spaCy sentences.
* The browser uses patched `PunktTokenizer` (`nltk-lexical-analysis/SKILL.md:17`; `knowledge/nltk-expert/tokenizers.md:68`).
* Sentence-level VADER and hedge rates in "Analyze Your Own Research" can therefore differ from the corpus for the same text.

**Fix:** Pyodide and Interface add "sentences split by NLTK Punkt in your browser; corpus uses spaCy" to the panel label.

### TV-018 [minor] Network view scope is ambiguous

* The roster gives Graph "network layout data" (`expert-roster.md:598`) and Visual a "network view" (`:563`).
* `knowledge-graph-modeling/SKILL.md:93` says "keep V1 tabular".
* The layout recipe needs networkx (`knowledge/knowledge-graph-expert/network-visualization-practice.md:51`), which is not in the pins and is labelled Future.

**Fix:** Atlas confirms V1 = table plus small precomputed ego views, or table only.

### TV-019 [minor] Two documents could each claim to be "the architecture"

* The Architect deliverable is `docs/architecture.md` (`expert-roster.md:432`).
* `CLAUDE.md` §2 names `docs/technical-recommendations.md` as the final architecture.

**Fix:** Either drop `docs/architecture.md` or define it as the implementation-level doc that defers to `technical-recommendations.md` and the ADRs.

### TV-020 [minor] Wording in Method's role conflicts with the honesty rules

Method's primary responsibility is "Systematic review methods, study classification, research quality" (`expert-roster.md:27,299`). But `evidence-appraisal` forbids "quality" labels, and EDUINTEL is not a systematic review (`CLAUDE.md` §1).

**Fix:** "Review-method standards (PRISMA-style flow), study-design classification, reporting cues".

### TV-021 [minor] Stale "early draft" references and local version drift

* `.claude/skills/netlify-deployment/SKILL.md:58` and `python-build-pipelines/SKILL.md:58` warn against a `python -m pipeline --snapshot` draft that no longer exists. `docs/netlify-architecture.md:346` now uses `python -m pipeline.build`. This is harmless but stale.
* The local `.venv` has nltk **3.9.2** (measured above). The build preflight is designed to fail on `nltk 3.9.2 != pinned 3.9.4` (`python-build-pipelines/build-preflight-checklist.md:10`), so the first local `python -m pipeline.build` will fail until the venv is rebuilt from `requirements.txt`.

**Fix:** Pipeline notes this in the first build handoff.

### TV-022 [minor] Context load from preloaded skills, and which docs agents are pointed to

**Measured:** total preloaded `SKILL.md` bytes per agent:

| Agent | Skills | Bytes |
|---|---|---|
| Syntax | 17 | 121,854 |
| Validation | 16 | 113,106 |
| Lex | 14 | 98,229 |
| Pyodide | 14 | 97,619 |

This is before the knowledge folder and `CLAUDE.md` (8,042 B). The "every skill has ≥ 2 holders" policy (`docs/skill-matrix.md:9`: "0 are specialist-only") produces preloads that are review-only for that agent, for example Syntax: `knowledge-graph-modeling`, `study-design-classification`, `research-taxonomy-design`. Agents can still invoke non-preloaded skills on demand (sub-agents doc, verified below).

Separately, Evidence holds `vader-evaluative-language` and `hedging-negation-analysis` but its "read the relevant research" list omits `docs/nltk-research.md` (`.claude/agents/evidence-expert.md:36`).

**Fix:** Atlas optionally trims working-only preloads, and adds `nltk-research.md` to Evidence's list.

### TV-023 [minor] Meta's own knowledge and deliverable paths are stale (self-finding)

* `knowledge/meta-agent/audit-contradiction-detection.md:50` says the netlify draft uses `python -m pipeline`. It no longer does (TV-021).
* `:53` says the evaluation doc lists 6 labels. It lists all 7 (`docs/evaluation-and-benchmarks.md:13`).
* `:7` says "about 30 skills". There are 39.
* Meta's team-audit deliverable appears under three names:
  * `docs/team-validation.md` (`.claude/agents/meta-agent.md:45`, `team_data.py:339`);
  * "Step 6" (`team-audit-gap-detection/SKILL.md:36`);
  * this file, as requested.
* `meta-agent.md:31` tells Meta to read `docs/team-validation.md`, which does not exist.
* `docs/README.md:37` says `agent-brains.md` is added "later", but it already exists and is not indexed.

**Fix:** I will propose the note updates to Atlas. Atlas decides the canonical team-audit path, then edits `team_data.py`, regenerates, and indexes `agent-brains.md`.

---

## 5. Claim spot-check (14 claims; question 4)

All checks were made on 2026-12-04.

| # | Claim (where) | Source checked | Verdict |
|---|---|---|---|
| C1 | Pyodide 314.0.8 runs CPython 3.14.2 and ships nltk 3.9.4 + regex (`CLAUDE.md` §2; `technical-recommendations.md:15`) | `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json` (curl) | **Verified:** `python: 3.14.2`, `nltk 3.9.4`, depends `['regex']` |
| C2 | spaCy and its compiled deps are absent from Pyodide (`technical-recommendations.md:17`) | same lockfile | **Verified:** none of spacy/thinc/blis/cymem/preshed/murmurhash/srsly present |
| C3 | Pyodide requires a module worker (`knowledge/meta-agent/project-rules-summary.md` R3) | https://pyodide.org/en/stable/usage/webworker.html | **Verified:** "Pyodide requires a module-type worker…"; "Classic workers using `importScripts()` are not supported." |
| C4 | Netlify Functions are TS/JS/Go only (`CLAUDE.md` §2) | https://docs.netlify.com/build/functions/get-started/ | **Verified:** TS and JS documented, Go via the Lambda-compatible API; Python not mentioned |
| C5 | nltk 3.9.4 exists; latest is 3.10.4 (`docs/nltk-research.md:20`) | PyPI JSON API | **Verified:** latest 3.10.4; 3.9.4 uploaded 2026-03-24 |
| C6 | spaCy 3.8.18 (local, pinned family 3.8.x) | PyPI JSON API | **Verified:** latest 3.8.18 |
| C7 | `en_core_web_sm` 3.8.0 is 12.8 MB (`technical-recommendations.md:18`) | GitHub release wheel, HEAD `Content-Length` | **Verified:** 12,806,118 bytes |
| C8 | Skill description + `when_to_use` truncated at 1,536 chars; `disable-model-invocation` blocks preloading (`knowledge/meta-agent/skill-config-rules-and-failure-modes.md`) | https://code.claude.com/docs/en/skills.md | **Verified** (quoted in the docs table) |
| C9 | Sub-agents preload only the first 32 distinct skills; per-invocation `model` overrides the file (`docs/agent-brains.md`, policy) | https://code.claude.com/docs/en/sub-agents.md | **Verified:** "up to the first 32 distinct names"; precedence list puts the per-invocation parameter first |
| C10 | Wang & Fan (2025), doi:10.1057/s41599-025-04787-y, retracted, 806 OpenAlex citations (`evidence-appraisal/SKILL.md:37`) | OpenAlex `works/doi:…`; Crossref retraction notice 10.1057/s41599-026-07310-z (`update-to` type `retraction`) | **Verified:** `is_retracted: true`, `cited_by_count: 806` |
| C11 | OpenAlex hides pulled works by default (knowledge notes, TV-009) | Live API test (see TV-009) | **Verified, with nuance:** hidden from search results; explicit `is_retracted:true` or `doi:` filters still return them |
| C12 | VanLehn 2011: human tutoring d = 0.79, ITS 0.76; Ma et al. 2014: ITS vs large-group g ≈ .42, no significant difference vs individual human tutoring; Cheung & Slavin 2016: effects about twice as large for small/published/experimenter-made (`evidence-appraisal/SKILL.md:33-35`) | Crossref metadata for all three DOIs + abstracts via OpenAlex | **Verified** against the published abstracts |
| C13 | Kulik & Fletcher 2016 and Cohen 1960 DOIs resolve (`evidence-appraisal`, `evidence-based-citation`) | Crossref | **Verified:** *Review of Educational Research* 2016; *Educational and Psychological Measurement* 1960 |
| C14 | "Live counts: 5,478 records for the precision query" (`technical-recommendations.md:20`) | Live OpenAlex count | **Misleading as stated:** 5,478 only with `cited_by_count:>9`; 28,696 without (TV-010) |

The 18 modules behind "its 18 sections" were also counted against `docs/project-overview.md:54`: there are 18. **Verified.** No fabricated source was found in the sample.

## 6. Complexity (question 5)

* **No merge recommended.** I looked for an agent whose whole job is a sub-bullet of another's and found none with duplicated deliverables. The roster's "Roles considered and rejected" table (`expert-roster.md:738-750`) holds up for a static app: there is no DBA, no backend and no DevOps role.
* **Weakest case for a separate role: Netlify.** It has three small deliverables and is cheap on Haiku, so it is kept. Mitigate as in §7.
* **Real complexity costs:**
  * forced two-holder skill sharing (TV-022);
  * three Opus research agents with overlapping audit deliverables (TV-006);
  * the phase table living in `generate_docs.py` instead of the declared single source of truth (TV-005).
* **About 165 knowledge notes** is high but not harmful, because notes are read on demand.

## 7. Knowledge-first instructions and model assignments (question 6)

* **Knowledge-first:** passed. All 18 agent files contain the mandatory section and point to their own `knowledge/<id>/README.md` (command in §0). Enforcement is by instruction only, because nothing in Claude Code forces a read. The handoff format's "sources consulted" field is the practical check, and Meta should sample it in Phase 10.
* **Models:** the 9 Opus / 8 Sonnet / 1 Haiku split matches `docs/agent-brains.md` and is sensible, with two notes:
  1. **Netlify on Haiku** writes the CSP and cache headers, where the TV-001 trap sits. Keep Haiku, but make Architect review of `netlify.toml` headers a required Phase 12 gate, not only Phase 10.
  2. **Curator on Sonnet** should not own corpus-scope decisions (TV-010). Route those to Scholar and Method, which are Opus. No model changes are needed.

## 8. Answers to the brief

1. **Missing expertise:** every phase has a lead, and no needed *skill* is missing. There are *ownership* gaps for the `nlp/classification` and `nlp/advanced` modules (TV-004), and the phase table omits Pipeline and Validation timing (TV-005).
2. **Overlap:**
   * Evidence vs Method on design labels is clean: Method owns labels and cues, Evidence consumes them in profiles.
   * Scholar vs Evidence on `claims.py`, Visual vs Interface on `charts.js`, and Pipeline vs domain agents on `site/data/` all overlap (TV-006).
   * Pipeline vs Architect on schemas is a *location* conflict more than an ownership one (TV-001).
3. **Contradictions:** TV-001, 002, 003, 008, 013, 014, 015, 016 and 021.
   * Versions (nltk 3.9.4, Pyodide 314.0.8, spaCy 3.8.x, `en_core_web_sm` 3.8.0, `PYTHON_VERSION=3.13`) are consistent everywhere I grepped. The only exception is the disclosed local nltk 3.9.2.
   * The 7 spaCy labels are consistent in all 7-label lists, including `docs/evaluation-and-benchmarks.md:13`.
   * The worker path `site/js/pyodide-worker.mjs` is consistent, except the skill template's placeholder `/js/worker.mjs` (`netlify.toml.example:37`, which is marked "adjust").
   * `site/data/flow.json` vs `data/flow.json` is already reconciled in `prisma-flow-reporting/SKILL.md:42`.
4. **Claims:** 14 sampled (§5). 13 verified, 1 misleading (TV-010).
5. **Complexity:** §6.
6. **Knowledge-first and models:** §7.

## 9. Verdict

**Not ready for Step 6 as-is. It will be ready after one blocking and four contract-level major findings are fixed, which is about a day of owner edits.**

* **Must fix before W1 starts:**
  * TV-001: data layout, schema location and cache headers (Architect ADR).
  * TV-002: sentence-offset shape.
  * TV-003: snapshot and manifest path.
  * TV-004 and TV-005: owners for the classification and advanced modules, plus phase timing for Pipeline and Validation.
* **Can proceed in parallel now:** Phase 1 research and acquisition (Scholar, Curator, Method, Ethics), on condition that Atlas's briefs include the TV-008 window decision, the TV-009 retraction pass and the TV-010 sampling decision.
* **Must be closed before the phase that needs them:**
  * TV-006 and TV-011 before Phase 7;
  * TV-007 before Phase 8;
  * TV-012 before benchmark annotation.
* Minor findings can be batched.

Atlas decides adoption. I will mark findings resolved only after re-running the listed re-check commands.

## 10. Sources consulted

* **Knowledge:** `knowledge/meta-agent/README.md`, `audit-team-completeness.md`, `audit-contradiction-detection.md` (partly stale; see TV-023), `finding-severity-rubric.md`, `project-rules-summary.md`, `skill-config-rules-and-failure-modes.md`, `subagent-config-rules-and-failure-modes.md` (all Verified 2026-12-03); `knowledge/orchestrator/phase-plan-dependency-graph.md`. Other agents' notes are cited inline.
* **Docs:** `CLAUDE.md`; `docs/README.md`, `expert-roster.md`, `skill-matrix.md`, `agent-brains.md`, `technical-recommendations.md`, `netlify-architecture.md`, `academic-datasets.md`, `research-methodology.md`, `nltk-research.md`, `spacy-research.md`, `evaluation-and-benchmarks.md`, `ethics-and-responsible-research.md`, `project-overview.md`.
* **External (all Verified: 2026-12-04):**
  * Pyodide lockfile: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide-lock.json
  * Pyodide web-worker docs: https://pyodide.org/en/stable/usage/webworker.html
  * Netlify Functions get-started: https://docs.netlify.com/build/functions/get-started/
  * Claude Code skills docs: https://code.claude.com/docs/en/skills.md
  * Claude Code sub-agents docs: https://code.claude.com/docs/en/sub-agents.md
  * PyPI JSON for nltk and spacy: https://pypi.org/pypi/nltk/json, https://pypi.org/pypi/spacy/json
  * spaCy model wheel: https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
  * OpenAlex API: https://api.openalex.org/works (queries as quoted in TV-009, TV-010 and C10–C12)
  * Crossref API: https://api.crossref.org/works/ for 10.3102/0013189X16656615, 10.1037/a0037123, 10.1080/00461520.2011.611369, 10.3102/0034654315581420, 10.1177/001316446002000104, 10.1057/s41599-026-07310-z
