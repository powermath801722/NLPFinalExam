# OpenAlex work fields: abstracts, topics, retractions, language, study designs

Verified: 2026-12-03 (Works attributes page; reconstruction snippet tested on two live records)

## `abstract_inverted_index` and the "legal reasons" note

The Works attributes page describes the field as an object that maps each word to its positions, and states: "OpenAlex does not ship plaintext abstracts for legal reasons; reconstruct the abstract from the index."

Further points from the same entry:

- When a preprint and its published version are merged into one work, the abstract is the published version's, taken from Crossref or PubMed.
- Coverage is higher for newer works: over 60% of 2022 works, against about 45% of pre-2000 works.
- Abstracts come from diverse sources and are sometimes text-mined from the full text. They can carry trailing non-abstract text such as section headings or keywords.

### Tested reconstruction snippet

```python
from __future__ import annotations

def reconstruct_abstract(inv: dict[str, list[int]] | None) -> str | None:
    """Rebuild plain text from an OpenAlex abstract_inverted_index."""
    if not inv:
        return None
    positions: dict[int, str] = {}
    for word, idxs in inv.items():
        for i in idxs:
            positions[i] = word
    return " ".join(positions[i] for i in sorted(positions))

assert reconstruct_abstract({"Despite": [0], "growing": [1], "interest": [2], "in": [3]}) == "Despite growing interest in"
assert reconstruct_abstract({"a": [0, 2], "b": [1]}) == "a b a"
assert reconstruct_abstract(None) is None and reconstruct_abstract({}) is None
```

The first assertion uses the docs' own example. The snippet was run on 2026-12-03 against two live works (W4400940858 and W4392661661). It produced 175 and 214 words; in both cases the word count equalled the maximum position + 1, so there were no gaps.

**Caveats:**

- The original whitespace, line breaks and some punctuation spacing are lost.
- Tokens carry their attached punctuation ("(AI)", "processes,").
- Abstracts may include headings such as "Background:" or trailing keywords.

So the pipeline should normalise the text and record `abstract_source = "openalex_inverted_index"`. If a position is missing, keep the gap visible in QA logs rather than silently joining across it.

## Topics and `primary_topic`

- `topics` holds the work's **three** most likely topics, best first. Each has a `score` and its subfield/field/domain. The `score` is the classifier's calibrated probability that the topic is the work's main one, so the 2nd and 3rd scores are often near 0.
  - Live example (W4400940858): scores 0.837, 0.151 and 0.003.
- `primary_topic` is the same as the first entry in `topics`. It is `null` when the work cannot be classified or has no title or abstract.
- Relevant IDs (from the earlier research, re-observed live): subfield `3304` (Education) and topic `T14414` "Artificial Intelligence in Education". The live record's `primary_topic` was T14414 with subfield 3304.
- Topic labels are model output. Treat them as a retrieval aid, not ground truth.

## `is_retracted`, `is_pulled` and a 2026 behaviour change

- `is_retracted` is true when any of these holds:
  - Retraction Watch lists the DOI as retracted (and not reinstated);
  - Crossref or PubMed records a retraction;
  - the title starts with "Retracted".

  Retraction Watch is read daily. Curators can override wrong flags.
- **Retracted works are also "pulled"** (with two exceptions: retract-and-replace, and Cochrane reviews withdrawn as out of date). **Pulled works are left out of lists, searches and counts unless you add `include_pulled=true`.** A filter on `is_retracted` brings them back.
  - The Filter page dates this default to **19 November 2026**. Counts taken before and after that date are therefore not directly comparable.
- `pull_notice_works` lists the retraction, withdrawal or removal notices OpenAlex holds. An empty list means OpenAlex holds none, not that none exists.
- Live check: `filter=primary_topic.id:T14414,is_retracted:true` returned `meta.count` 102, with the first result `is_retracted: true, is_pulled: true`.

## `language`

The language of the work's **metadata** (title and abstract), not necessarily of the full text:

- coded as ISO 639-1, or ISO 639-3 where no two-letter code exists;
- detected with fastText `lid.176` from the title and the start of the abstract, falling back to the language the source record declares;
- can be unset.

## `study_designs` (now documented)

- Possible values: Randomized Controlled Trial, Clinical Trial, Observational Study, Case Report, Systematic Review, Meta-Analysis, Study Protocol.
- Parent designs are included: every RCT is also a clinical trial, and every meta-analysis is also a systematic review.
- Values come from automated tagging of the title and abstract, "held to at least 99% precision" for RCTs and 95% for the others.
- Only works with an abstract and a research-carrying type are tagged. **An empty list means "not tagged, or none of these seven", never "not a study".**
- This updates `docs/academic-datasets.md`, which called the field undocumented.

## How this applies to EDUINTEL

- **Abstract reconstruction:** put `reconstruct_abstract` in `pipeline/acquisition/openalex.py` with the unit tests above in `tests/unit/`. Store the original inverted index only in the gitignored raw cache, not in `data/raw/` (see the abstract policy in `data-licensing-summary.md`).
- **Retracted works:** to *list* retracted works (as `docs/ethics-and-responsible-research.md` §2.9 asks), run a separate query with `is_retracted:true` or add `include_pulled=true`. A default query silently omits them, so the PRISMA-style counts would hide them. Record the `include_pulled` setting in the manifest.
- **Topics:** store `primary_topic` and all three `topics` with their scores. Do not threshold on `score` without validating it on the gold set.
- **Study designs:** use `study_designs` only as a weak, biomedical-oriented signal next to EDUINTEL's own study-design classifier. Do not report its empty list as "non-empirical".
- **Language:** `language:en` filters on metadata language. Say so in the coverage report.

## Sources

- OpenAlex, Works attributes (abstract_inverted_index, topics, primary_topic, is_retracted, is_pulled, language, study_designs): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- OpenAlex, Filter (pulled-works default since 19 Nov 2026): https://help.openalex.org/api/filtering/ (Verified: 2026-12-03)
- Live API checks: https://api.openalex.org/works (Verified: 2026-12-03)
