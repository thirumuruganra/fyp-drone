# RAIRO-OR submission checklist

Rules read from the journal's instructions and EDP Sciences' policies in December 2026. Re-read them on the day you submit.

## Decide first: generative AI
EDP Sciences' policy (October 2025) lets authors use generative AI to improve language, grammar or clarity, under human
oversight. The journal's ethics page asks for work "entirely written by the authors" with AI assistance declared. **This draft was
written by an AI assistant, which goes beyond that.** Before submission:
- [ ] Rewrite the text in your own words. Treat this file as a worked draft, not as the final text.
- [ ] Check every proof line by line, and be able to explain it.
- [ ] Read each cited paper at least as far as needed to support its sentence. Most were checked for bibliographic data only.
- [ ] Correct the "Use of generative AI" section so that it is true, and declare the tool, version and role in the submission form.
- [ ] The figures are plots of your saved data, but an AI wrote the plotting script. The policy bans AI-generated figures. If unsure
      whether this counts, ask the editorial office or redraw them with your own script.

## Fill in (red in the PDF)
- [x] Author order, corresponding author (Thirumurugan RA), address, phone, e-mails.
- [ ] Consent of every author, including Dr. Sujaudeen, to authorship and to this order.
- [x] Funding (none) and conflict of interest (none).
- [ ] ORCID: entered in Editorial Manager, not in the paper.

## Code and data
- [ ] Check the repository and its history for secrets, and rotate any key, before giving reviewers the link.
- [ ] Add an open licence. There is none now.
- [ ] Archive a release (for example on Zenodo) and put the DOI in the data statement and reference [48].
- [ ] The saved results in `Implementation/outputs/` and the map caches are not all in git. Add those the paper uses to the archive,
      or the numbers cannot be reproduced.

## Format
- [x] LaTeX, class `amsart`. The optional RAIRO macro package was not used.
- [x] Abstract at most 200 words, running title at most 55 characters, MSC codes, keywords.
- [x] Numbered references in alphabetical order and journal style; every entry is cited.
- [x] All figures and tables are cited; figures use different marker shapes and can be read in black and white.
- [x] Data availability statement before the references.
- [ ] A French abstract is mentioned as an option in the instructions; recent papers have English only.

## Submit
- [ ] Editorial Manager: https://www.editorialmanager.com/ro/. It showed a notice "Site under development. Do not use for live
      manuscript submission" when checked. If it still does, write to the editorial office before uploading.
- [ ] Upload `rairo_paper.tex`, `figures/*.pdf`, the compiled PDF and the cover letter.
