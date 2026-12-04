# Spec generators (metadata)

These are the scripts the spec authors used to generate and check the specs in `data/metadata/`. They are kept here so the specs can be regenerated. The JSON files in `data/metadata/` are the source of truth. If you edit a generator, regenerate its JSON, bump the version and record the change in the spec's changelog.

| Script | Author | Produces / checks |
|---|---|---|
| `gen_design_rules.py` | Method | `data/metadata/design_rules.json` (design_rules v1.0) |
| `gen_inclusion.py` | Method | `data/metadata/inclusion_criteria.json` |
| `validate_design_rules.py` | Method | Structure check; compiles all regexes; runs the 38 constructed test cases on a small reference classifier (`python3 scripts/metadata/validate_design_rules.py data/metadata/design_rules.json`) |
| `build_taxonomy.py` | Scholar | `data/metadata/taxonomy.json` (taxonomy v1.0) and the generated §2.4 of `docs/research-taxonomy.md` |
| `ref_matcher.py` | Scholar | Reference matcher used to check that the taxonomy rules can be implemented (not the production classifier) |

Output paths inside the scripts may point to the authors' scratch directories. Check them before you run a script.
