# Decisions reserved for the project lead

These are collected during Step 6 and raised before any Netlify deploy, as instructed. Until you decide, the reversible default below each one applies.

1. **Committing full abstracts to the public GitHub repo.**
   - Why it matters: the Netlify build needs the abstracts to run NLTK and spaCy, but committing them to a public repo is a bulk copy of text that authors and publishers hold rights to (`docs/data-licensing.md`).
   - **Default:** the file `data/raw/abstracts-*.json` is git-ignored, so the site can only be built locally until you choose.
   - **Options:**
     - (a) Commit the file, keeping its notice and takedown process.
     - (b) Make the repository private.
     - (c) Build locally and deploy the prebuilt `site/` folder. This needs a new ADR.
2. **Licences** for EDUINTEL's own code and derived data.
   - **Recommendation:** MIT for the code and CC BY 4.0 for the derived data. No LICENSE file exists yet.
3. **Takedown contact.**
   - **Default:** GitHub Issues on the repository. GitHub Issues are enabled (checked through the GitHub API on 2026-12-04).
4. **CLAUDE.md §6 wording.** It was changed during Step 5 to describe the ADR-0001 file format and to point to `docs/adr/`.
5. **Netlify production deploy.** It needs your explicit go-ahead. It will not be done until you give it.
6. **Human spot-check of the evaluation labels (optional).**
   - The benchmark labels come from two independent AI passes: Validation and Quality.
   - They are disclosed as "AI-assisted reference labels, not human gold".
   - If you can review a few records against `data/annotations/GUIDELINES.md`, the reports can state that a human checked them.
