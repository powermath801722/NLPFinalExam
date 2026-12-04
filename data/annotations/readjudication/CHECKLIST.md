# Third-party re-adjudication checklist

**Purpose.** EDUINTEL's benchmark labels were made by two AI annotation passes (A and B). An AI adjudicator then resolved their 670 disagreements, but that adjudicator also wrote pass A. It sided with pass A in 75.3% of counted decisions. This review asks an **independent person** to decide a random, blinded sample of **60** of those 670 disagreements. The answers measure:

1. how often an independent reviewer agrees with the original adjudicator; and
2. whether the adjudicator favoured pass A.

| | |
|---|---|
| **Time needed** | About 2–3 hours: 60 items at 2–3 minutes each, plus about 20 minutes to read the guideline sections first. |
| **What you hand back** | One file: the filled-in `worksheet.csv`. |
| **Contact** | Raise questions through the project's GitHub Issues (label `readjudication`). Do not include abstract text in an issue. |

---

## Quick checklist (tick as you go)

**Before you start**
- [ ] I was not involved in writing EDUINTEL, its guidelines or its labels.
- [ ] I will make every decision myself, without ChatGPT, Claude, Copilot or any other AI tool.
- [ ] I have read the guideline sections listed in [Step 2](#step-2-read-the-rules-first-about-20-minutes).
- [ ] I have the worksheet open in a desktop spreadsheet (see [Step 1](#step-1-set-up-about-10-minutes)).
- [ ] I have **not** opened any file on the "do not open" list.

**For each of the 60 rows**
- [ ] I read the **whole** abstract at the source link, not just the highlighted part.
- [ ] I compared Option 1 and Option 2 against the guideline section named in the row.
- [ ] I entered `1`, `2` or `neither` in **your_choice**.
- [ ] If I entered `neither`, I filled in **if_neither_your_label**.
- [ ] I entered `high`, `medium` or `low` in **confidence**.
- [ ] I wrote a short **note** that cites the rule (for example "§3.1 r10: AI + system head is one span").

**Before you hand it back**
- [ ] All 60 rows are answered. None is blank, and nothing was typed in the wrong column.
- [ ] I did not add, delete, reorder or rename any row or column.
- [ ] I saved the file as **CSV (UTF-8)**, named `worksheet.csv`.
- [ ] I filled in the reviewer record at the end of this file.

---

## Step 1. Set up (about 10 minutes)

### What you need
- The repository at the commit where you received this checklist.
- **Optional but recommended:** the local abstracts file `data/raw/abstracts-2026-12-04.json`. It is not in the public repository because the abstracts may be copyrighted, so ask the project lead for it if you want the text copy below.

### Make the worksheet copy that includes the text (optional)

With the abstracts file present, run this from the repository root:

```bash
python scripts/annotation/make_readjudication_sample.py
```

This rebuilds the same 60 items: the seed is fixed, so the output is identical every time. It also writes `data/annotations/readjudication/worksheet_with_text.local.csv`, which adds a **context** column with the exact span or sentence under review.
- That file is **git-ignored**. Never commit it, email it or upload it anywhere.
- Do not fill in this copy. It is for reading only.

### Which file to fill in
Fill in **`data/annotations/readjudication/worksheet.csv`** (no abstract text). If you used the text copy for reading, still type your answers into `worksheet.csv`. The item numbers (R01–R60) match.

### Which program to use
- **Use:** LibreOffice Calc or Microsoft Excel on your own computer.
- **Avoid:** online spreadsheets such as Google Sheets, if you load the text copy. That would upload third-party abstracts to another service.

When opening the CSV:
- choose UTF-8 encoding and comma as the separator;
- if asked, set every column to **Text**, so that `1` and `2` are not reformatted.

### Files you MAY open

| File | What to use it for |
|---|---|
| `data/annotations/GUIDELINES.md` | The rules, especially §2–§7 |
| `data/metadata/taxonomy.json` | The `definition`, `include`, `exclude` and `ambiguous_cases` of each category. **Do not** read `seed_terms` or `negative_terms`. |
| `data/metadata/design_rules.json` | The definitions, confusions and `precedence` order of the 15 designs |
| `data/metadata/claim_cues.json` | **Only** the `sentence_roles` and `finding_direction` definitions. Not the cue lists. |
| `nlp/patterns/entity_kinds.json` | The list of concept ids and their labels, needed for `entity_id` rows |
| The **source** link in each row | The original abstract on the publisher, OpenAlex or ERIC page |

### Files you must NOT open until you have handed the worksheet back
These would reveal which option came from which pass, or what the adjudicator chose:
- `data/annotations/readjudication/SAMPLE.json` (the blinding key)
- `data/annotations/benchmark/adjudication_log.json`, `pass_a.jsonl`, `pass_b.jsonl`, `gold.jsonl`, `agreement.json`
- `reports/annotation-agreement.md`, `reports/nlp-evaluation.md`
- `nlp/patterns/entity_patterns.jsonl`, and any EDUINTEL web page for these records (they show the system's own labels)

If you open one by accident, write it in the reviewer record at the end. Do not hide it.

---

## Step 2. Read the rules first (about 20 minutes)

Read these parts of `data/annotations/GUIDELINES.md` once before starting. Each row names the section that applies.

| Row type (`component`) | Section to read | What the row asks |
|---|---|---|
| `entities` | §3 table, §3.1 boundary rules 1–14, §3.2 examples | Is there an entity at these character positions? If so, what are its exact span and its label? |
| `entity_id` | §3.3 | Which concept id is right for an entity everyone agrees exists? |
| `taxonomy` | §4, plus the category's entry in `taxonomy.json` | Does this research category apply to the record (title + abstract)? |
| `study_design` | §5, plus `design_rules.json` | Which single design describes the study as a whole? |
| `sentence` | §6.1–§6.3 (role, direction) and §7 (hedge, negation flags) | Which role, direction or flag values are right for this sentence? |

---

## Step 3. Decide each row

### How to read a row

| Column | Meaning |
|---|---|
| `item` | R01–R60. Keep the order. |
| `record_id` | The record (W… = OpenAlex, E… = ERIC) |
| `source` | Link to the original abstract. **Read the whole abstract there.** |
| `component` | The kind of decision (table above) |
| `location` | Where in the abstract to look: character positions, a sentence number or the whole abstract. Character positions count from 0, and the end position is not included. The text copy's `context` column shows the exact text. |
| `guideline_section` | The section to apply |
| `option_1`, `option_2` | The two competing labels, in random order. Neither is marked as "original" or "correct". |

### Your answer columns

| Column | What to put | Allowed values |
|---|---|---|
| **your_choice (1/2/neither)** | Which option the guidelines support | exactly `1`, `2` or `neither` |
| **if_neither_your_label** | Only when you chose `neither`: the label you think is right, written like the options (examples below). If you cannot decide between valid labels, write `unsure`. | free text |
| **confidence (high/medium/low)** | `high`: the guidelines decide it clearly. `medium`: you needed judgement, but one option fits better. `low`: both are defensible, or the abstract is ambiguous. | exactly `high`, `medium` or `low` |
| **note** | One short sentence citing the rule. Quote at most **five** words of the abstract. | free text |

### General decision rules
1. **Judge by the guidelines, not by your own preferences.** The question is which option the written rules support.
2. **Both options wrong:** choose `neither` and give your label.
3. **Both acceptable:** choose the one the guidelines prefer, for example by the precedence order or the longest-span rule. If they are truly equal, pick one and set confidence `low`, with the note "both defensible".
4. **Unreadable source** (broken link or paywall): use the text copy's `context` column, and say so in the note. If you still cannot judge, choose `neither` with label `unsure`.
5. **Ignore** the venue, keywords, citation counts and the presence of a `new:` prefix. Do not guess which option came from which pass. Decide on the guideline text alone.
6. **Work in order and do not go back** to change earlier answers because of later items, unless you find a genuine misreading. If you do change one, note it.

### Component guide and examples
The example values below are illustrative and are not taken from your rows.

**`entities`.** Options look like `chars 445-463 AI_SYSTEM (open_learner_model)` or `(no entity here)`. Check, in this order:
1. Is the text a mention of one of the 8 labels? Remember: no `PERSON`; "participants" and "respondents" are not `POPULATION`.
2. Are the boundaries right? Determiners and counts are excluded. "AI" + a system noun is one span (rule 10). Only the method noun counts for data collection: "survey data" → `survey` (rule 11).
3. Is the label right? Check `entity_kinds.json` for known concepts, and that `AI_SYSTEM` beats `EDU_TECH` (rule 7).

If you choose `neither`, write your span as `chars START-END LABEL`, or `(no entity here)`.

**`entity_id`.** Both options name an id for the same span, for example `POPULATION concept id: inservice_teachers` versus `POPULATION concept id: new:instructors`. Choose the id from `entity_kinds.json` whose concept matches the mention (§3.3). An id with the `new:` prefix is correct only when **no** listed concept fits.

**`taxonomy`.** For example, `category 'personalized_learning' APPLIES` versus `does NOT apply`. The category applies only if the record **studies or explicitly discusses** it: in its aims, measures, findings or conclusions. It does not apply for a passing mention in the background, a list of benefits, or a future-work sentence. Read that category's `include`, `exclude` and `ambiguous_cases` in `taxonomy.json`, and the §4 pilot rules.

**`study_design`.** For example, `design = survey` versus `design = observational`.
- Choose the design of the study **as a whole**, as stated or clearly described.
- Watch the traps in §5:
  - "randomly selected" is not an RCT;
  - a control group without stated random assignment is `quasi_experimental`;
  - a review with a reported database search is `systematic_review`;
  - `mixed_methods` applies only if the authors say so or describe both strands.
- `unclassified` is valid when no design is stated.

**`sentence`.** Options list only the fields that differ, for example `role=method` versus `role=objective`, or `direction=positive` versus `direction=unclear`, or `hedged=True` versus `hedged=False`.
- **Role (§6.1–6.2):**
  - the main clause decides;
  - a result in a subordinate clause makes the sentence a `finding`;
  - "results suggest X" is `interpretation`, or `recommendation` when X is advice.
- **Direction (§6.3, findings only):**
  - "did not improve" is `null`, not `negative`;
  - descriptive findings ("most students used it weekly") are `unclear`.
- **Hedged (§7):** `may`, `might`, `suggest` and `potentially` are hedges. `can`, `should` and the noun "potential" are not.
- **Negated (§7):** "not only … but also", `little`, `lack of`, `few` and "no-AI group" are not negation.

If you choose `neither`, write every field, for example `role=finding, direction=null, hedged=False, negated=True`.

### Worked example (synthetic)

| item | component | option_1 | option_2 | your_choice | if_neither_your_label | confidence | note |
|---|---|---|---|---|---|---|---|
| R99 | entities | `chars 10-18 AI_SYSTEM (ai_tools)` | `chars 10-12 AI_SYSTEM (artificial_intelligence)` | `1` | | high | §3.1 r10: "AI tools" is AI + system head, one span |
| R98 | sentence | `role=interpretation` | `role=recommendation` | `2` | | medium | §6.2 r3: "results suggest schools should…" is advice |
| R97 | study_design | `design = randomized_controlled_trial` | `design = survey` | `neither` | `design = quasi_experimental` | high | §5: control group, no random assignment stated |

---

## Step 4. Hand it back and score it

1. Save the file as `data/annotations/readjudication/worksheet.csv`, in CSV UTF-8 format with the same columns.
2. Hand it to the project lead, or commit it on a branch. Do **not** commit the `*.local.csv` text copy.
3. Only now may you look at `SAMPLE.json`. The project runs:

   ```bash
   python -m nlp.evaluation.readjudication
   ```

   This writes `data/annotations/readjudication/RESULT.json`, which holds counts only. It reports:
   - **Agreement with the adjudicator:** the share, with a Wilson 95% interval.
   - **Sides:** how often you sided with pass A, pass B or neither, compared with the adjudicator on the same 60 items.
   - **Agreement by the adjudicator's choice:** your agreement on items the adjudicator resolved for A, compared with items resolved for B. A much lower agreement on A-items is the warning sign of bias toward A. With about 60 items this is a **screening signal**, not a significance test, so the intervals are reported with it.
   - **Agreement per component.**
4. The project then reports these results in `reports/nlp-evaluation.md` next to the benchmark scores. The benchmark labels stay disclosed as "AI-assisted reference labels". This review checks the adjudication on a sample; it does not turn the 80 records into human gold.

**How the sample was drawn**, for the record: 60 of the 670 decisions, stratified by component (entities 15, sentence 15, taxonomy 12, entity_id 10, study_design 8). Within each component, items were allocated in proportion to the adjudicator's outcome (A, B or neither), with seed 20261204 and the option order randomised. Only items where A and B actually differed were eligible. The full plan is in `scripts/annotation/make_readjudication_sample.py`.

---

## Reviewer record (fill in before handing back)

Do not put your full name here unless you want it published. Initials or a role is enough.

```
Reviewer (initials or role):
Relationship to the project (should be: none):
Relevant background (e.g. education research, linguistics):
Date(s) of review:
Total time spent (hours):
AI tools used for decisions (should be: none):
Files from the "do not open" list opened before finishing (should be: none; list any):
Rows where the source link did not work (item numbers):
Anything unclear in the guidelines:
```
