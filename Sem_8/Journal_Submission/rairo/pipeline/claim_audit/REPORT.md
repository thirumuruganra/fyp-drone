# Claim, number and citation audit

Manuscript: `rairo_or_manuscript.tex`, as on branch `docs/journal` at commit 28f77d5. Audit date: 2 January 2027.
The audit itself changed nothing. Afterwards, at the authors' request, the four numbers in section 1 were corrected in the manuscript. The sentences are listed in `SENTENCES_TO_REWRITE.md` and were rewritten as well, so sections 2, 3 and 5 describe the version before that. Line numbers (L) refer to the `.tex` file.

The wording suggestions say what should change. The publisher allows AI help for language only, so the authors should write the final sentences themselves.

## Result

The main findings hold. All four propositions are sound, and the counts, tables and percentages agree with the raw data except for the four numbers below. No reference is invented or retracted. Several sentences claim more than the evidence shows, and one of them, on old fronts, sits in the abstract.

| Check | Result |
|---|---|
| Claims kept after review | 132: 127 of 157 candidates, plus 5 added by hand |
| Claims with evidence | 109 supported, 10 partly, 13 without (82.6 %, threshold 80 %) |
| Wrong numbers | 4 |
| Citation uses judged | 72: 41 supported, 12 partly, 0 contradicted, 19 not readable |
| References found in Crossref or OpenAlex | 53 of 53 publications |

## 1. Wrong numbers (now corrected)

| Where | Was | Corrected to | Reason |
|---|---|---|---|
| L499, LTMOA* maximum | 0.16 | 0.15 | Measured 0.154784 s; rounded twice |
| L531, path MOPSO, fronts 11-50 | 0.00004 | 0.00003 | Mean 0.0000349; rounded twice |
| L548 | 0.00036 | 0.00035 | Mean 0.0003547; rounded twice |
| L676 | 180,119 distinct buildings | 145,266 distinct | 180,119 adds up six overlapping boxes, so some buildings count twice. The "about 1 %" stays right |

The count uses the project's own box rule (`area_buildings` in `data_validation.py`), which also reproduces the 180,119. Of the distinct buildings, 1,377 (0.95 %) carry a height or a number of floors. The log in `pipeline/inputs/experimental_log.md` still has the four old values.

## 2. Sentences that do not match the code or the data

**2.1 Cause of the loss with old fronts (abstract L50-52, L93, conclusion L703 ff.).** The text blames outdated ranges, not missing routes. But the "new costs" variant already recomputes the ranges, using the stored routes. What loss remains there comes from ranges that are wrong because the extreme routes are missing from the stored set. Missing routes therefore do matter, through the ranges. The data support a narrower statement: the loss comes from wrong ranges, and the best stored route is nearly as good as the best new one. At 15 degrees, new costs alone already cut the loss from 0.0086 to 0.0020.

**2.2 Chebyshev rule (L268 and L635).** The only tie rule in the text is lexicographic order of costs. The code breaks Chebyshev ties by the smallest plain sum of scaled costs. This changes a result: 398 routes with the coded rule, 414 with the stated one. State the coded rule in the section on selection rules (L618), or recompute the row. Proposition 3 covers both.

**2.3 Order of labels (L235 and L240).** Lexicographic order is right for EMOA*, LTMOA* and T-MDA. The NAMOA* code takes labels by the Euclidean length of g+H. The result is the same front, but the description is wrong, and the order is one more way in which the methods differ.

**2.4 Tuning (L431).** "Both were tuned on separate instances" holds for path MOPSO, with other winds and point pairs on the same six maps. MOPSO-CD runs with the default coefficients of pymoo. Only its number of intermediate points was chosen, and no record of that test is stored.

**2.5 Run time (abstract L48, conclusion L703).** At most 0.11 s and less than 0.15 s are true for EMOA* only. LTMOA* needs up to 0.15 s, T-MDA 0.36 s and NAMOA* 0.88 s. Name EMOA* and use one figure in both places. "Milliseconds" (L92, L687) describes the median of 6 ms, not the largest cases.

**2.6 Four tags (abstract L46-47).** Priority has no objective of its own, as L344 says. The abstract should limit the claim to fragility, weight class and urgency.

**2.7 Data availability (L722).** The repository is public but has no licence. The exact fronts (`Implementation/outputs/benchmarks_real_full_v3/cases/`) and the map cache are git-ignored, so a reader cannot rerun the scripts. The paper scripts are not on the main branch until the pull request is merged. Include the fronts in the archived release.

## 3. Facts a reviewer would want stated

1. **Study areas overlap.** Shared area as a share of one 6 km box: B-C 21 %, A-E 20 %, C-E 20 %, B-D 11 %, A-C 1 %. "Six areas" are therefore not independent. The 5,766 cells also count some ground twice.
2. **Worst wind step is not in the table.** At 135 degrees the old front loses 0.040 on average, far more than the steps shown. It appears only in the figure.
3. **Predictors of loss (L546-547).** The printed correlations of -0.30 and -0.31 are wrong. This was found after the first version of this report. About half of the losses are rounding noise near 1e-16, which was ranked as if it were real. With these as zero, the values are -0.51 and -0.34 for the share of routes, -0.25 and -0.33 for hypervolume, +0.21 and +0.31 for the additive error, and -0.71 and -0.47 for the share of supported routes. "Poor predictors" was therefore too strong. `scripts/analysis.py` now computes these values.
4. **Neighbouring routes (L546).** "A missing route often has a neighbour with nearly the same cost" had no number. Over all missed routes, the nearest found route differs by 0.9 % of the range in the median and by 5.7 % (path MOPSO) and 3.9 % (MOPSO-CD) at the 90th percentile.
5. **Calm to 25 km/h (L612).** The remaining loss of 0.002 is for calm to windy. Windy to calm gives 0.0008.
6. **Risk column of the area table.** The values belong to calm air (confirmed by rebuilding the graphs). Under either monsoon wind they are 0.35 to 0.57. Name the wind in the caption.
7. **Risk coefficients (L669).** The 78.7 % includes cases where a coefficient cannot act, such as crosswind in calm air. Without these it is 76.8 %.
8. **Energy error (L672).** 2.9 % and 2.4 % come from one split. Over 100 random splits the means are 3.2 % and 2.9 %. Also say how the 186 flights were chosen from the 209 in the source.
9. **Flight simulation (L679).** The 16 routes cover 34 planned cases. The region is a 6 km box with goals up to about 4 km away, not a 4 km area.
10. **Chebyshev (L620).** "Often moves between routes of nearly equal cost" was not measured. Add a number or remove it.

## 4. Proofs

All four propositions were checked step by step and hold. Three small gaps:

- After Proposition 1, one scalar search gives the same route only up to ties. If an objective does not vary, it still needs a very small positive weight.
- Proposition 2 with the battery limit assumes that a feasible route still exists after the weight class is raised. State it.
- At L239 the "one route per cost vector" result is credited to the NAMOA* paper. That algorithm returns all efficient paths. One per vector follows from the rule at L237 that equal labels are discarded.

## 5. Citations

Confirmed in the papers themselves, among others: the quoted phrase of Chokkalingam and Ganesan (p. 5), their five objectives, adaptive parameters and public code; the spherical-vector and kinematic planners; the energy result of Dorling et al.; the T-MDA queue rule; EMOA* and LTMOA* for three or more objectives; and the regret definition of Botros et al.

### Wording to narrow

| Where | Source | What the source supports |
|---|---|---|
| L120 | Hernandez-Hernandez et al. | The abstract compares with an *estimated* front, so "returned the full front" is too strong |
| L128 | Amukele et al. | Flown samples against samples that stayed on the ground in the field, not against ground transport |
| L136 | Raith and Ehrgott | Road networks gave 3 to 10 efficient points on average and 22 at most, but with *two* objectives. Say so |
| L149 | Steuer and Choo | Later work credits the augmented or lexicographic form. The plain distance can also return weakly efficient routes |
| L155 | Botros et al. | Same idea, but on unscaled costs, and they minimise the maximum |
| L108, L115 | Otto et al.; Coello, Raquel, Deb | "Mostly" and "most variants" are the authors' own observations |
| L112 | none | "Swarm and evolutionary methods dominate" has no source |
| L433 | Chokkalingam and Ganesan | "Free waypoints in continuous space" is a fair reading, but the paper does not say it outright |

The cover letter says planners "often" leave the final pick to experience. The evidence is one paper.

### Not readable here; authors should open these

Murray and Chu; Hansen; Martins; Serafini; Pulido et al.; Hernandez et al. (two objectives); Ren et al. 2025; Maristany de las Casas et al. 2021; Geoffrion; Das and Dennis; Ehrgott (book); Marler and Arora; Steuer and Choo; Hwang and Yoon (TOPSIS); Dijkstra; Zitzler et al. 2003. Nothing suggests an error, and later papers describe several of them the same way. They are marked `cannot_verify` because the source itself was not read. Many other entries were checked against the abstract only; `citation_audit.json` gives the basis for each.

### Corrections published for cited papers

- Stolaroff et al.: author correction, Nat. Commun. 9, 1054 (2018).
- Zhang et al.: corrigendum, Transp. Res. D 115, 103609 (2023).

### Novelty (L122 and L158-160)

"None of these works derives the final choice from the payload" holds for the cited works as far as they could be read. The search found related work that a reviewer may raise. Read these and cite where fitting:

- a UAV study for medical supply in Khartoum that derives criterion weights by pairwise comparison: https://doi.org/10.3390/ijgi15110480
- pickup and delivery of medical goods by drone with weights set by urgency: https://pmc.ncbi.nlm.nih.gov/articles/PMC9245375/
- a review of how multi-objective UAV planners handle preferences: https://www.mdpi.com/2504-446X/8/12/769

None was seen to combine payload tags with a proof that the choice reacts in the right direction. This was a web search, not a systematic review.

## 6. State of the evidence files

- `pipeline/inputs/experimental_log.md` has no links from numbers to source files, and some values are old: it gives 89 % and 90 % where the paper correctly has 90 % and 91 %. 28 numbers in the paper are not in the log. They were checked against data or settings instead.
- The 13 claims without evidence in the tool output are mostly proofs, opinions and the route example, not wrong statements. The pass at 82.6 % depends on which sentences were kept as claims, so read it as a rough guide.
- Citations marked `cannot_verify` still count as supported in that percentage, because the tool only checks that the reference exists.
- The redaction scan found only the four author e-mail addresses, which belong on the title page.
- `.env` with an API key is tracked in the public repository. The README already lists replacing it. Do this before submission.

## Files

- `SENTENCES_TO_REWRITE.md`: each sentence to change, with the facts the new text needs
- `citation_audit.json`: verdict, place in the source and note for each citation
- `claims.json`, `claim_evidence_map.md`: reviewed claims and their evidence
- `numeric_report.json`: every number in the paper compared with the log
- `audit_report.md`: raw output of the audit tool
- `refs.bib`: reference list derived from the manuscript, for the tool only
