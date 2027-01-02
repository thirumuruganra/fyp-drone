# RAIRO-OR submission

Written from scratch in January 2027.

| File | Content |
|---|---|
| `rairo_or_manuscript.tex`, `.pdf` | the paper (`amsart`, the class the journal prefers) |
| `cover_letter.tex`, `.pdf` | letter to the editors |
| `figures/` | concept diagram and four plots, PDF for LaTeX and PNG for viewing |
| `diagrams/` | PlantUML source of the concept diagram; `bash render.sh` inside the folder redraws it |
| `scripts/`, `data/` | analysis and its results; every number in the paper comes from here or from the project reports named in `pipeline/inputs/experimental_log.md` |
| `protected_terms.json` | terms, names, numbers and limits that must stay unchanged when the text is reworded; give it to any person or tool that rewrites the paper |
| `pipeline/` | PaperOrchestra inputs, outline, review log |

## Before you submit

1. **AI policy.** EDP Sciences allows AI tools only to improve language, grammar or clarity, under human oversight and with disclosure.
   This draft was written by an AI assistant, which goes beyond that. Rewrite the text in your own words, check each proof and number yourselves,
   read each cited paper far enough to support its sentence,
   and then correct the declaration in the paper. The policy also bars AI-generated figures: redraw the concept diagram yourselves or ask the
   editorial office whether a diagram from AI-written PlantUML code is allowed. If in doubt, ask the editorial office first. The publisher can reject or retract a paper over this.
2. Settle the red notes in the PDF: funding, AI declaration, conflict of interest, licence and DOI.
3. Check the repository and its whole history for secrets before giving reviewers the link. `.env` is tracked in git and holds the OpenTopography
   key: create a new key, disable the old one, and stop tracking the file. Removing the file alone does not remove it from the history.
4. Add a licence to the repository, archive a release (for example on Zenodo) and put the DOI in the Data Availability Statement and in the
   repository reference. `Implementation/outputs/benchmarks_real_full_v3/cases/` is ignored by git but the scripts need it, so include it in the archive.
5. All authors, including the guide: agree to be an author, and confirm the order, the spelling of names and the corresponding author. Each author links their ORCID in the submission system.
6. Submit at https://www.editorialmanager.com/ro. The page showed an "under development, do not use for live manuscript submission" banner when
   we looked. If it is still there, start from the link on https://www.rairo-ro.org.
7. Optional: the journal's own macro package (`macro-latex-ro.zip` on the instructions page). It was not downloaded; `amsart` is accepted.

## Rebuild

Run from this folder, with `PYTHONUTF8=1`:

    python scripts/analysis.py
    python scripts/graph_checks.py
    python scripts/wind_sweep.py
    python scripts/rule_sensitivity.py
    python scripts/make_figures.py
    latexmk -pdf rairo_or_manuscript.tex && latexmk -c rairo_or_manuscript.tex

The 100 m lattice (`scripts/fine_lattice.py build <folder>`, then `time <folder>`) takes longer and is only needed if the map data change.
