# Sentences rewritten after the audit

**Status, 2 January 2027:** all 28 entries are done. At the authors' request Claude wrote the new sentences in the manuscript and the cover letter. The quotes below are the old text, and line numbers refer to the version before this change. The authors still have to check the new sentences and put them in their own words, because the publisher allows AI help for language only.

Three entries were corrected while doing this: 10 (overlaps), 13 (correlations) and 14 (distances).

Each entry shows the current text, what is wrong, and what the new text has to say. Full evidence is in `REPORT.md`.

## Must change: the text does not match the code or the data

### 1. Cause of the loss with old fronts

- [x] **L50:** `Nearly all of this loss comes from outdated cost ranges, not from missing routes`
- [x] **L93:** `robust to missing routes but sensitive to outdated cost ranges`
- [x] **L608:** `One might blame the routes that the old front does not contain. The data say otherwise.`
- [x] **L705:** `The cause is the outdated scale of the costs and not the set of routes.`

**Problem:** The "new costs" test already recomputes the ranges, from the stored routes. The ranges stay wrong there because the stored set lacks the new extreme routes. So missing routes matter too, through the ranges.

**New text must say:** The loss comes from *wrong* ranges. With the right ranges, the stored routes are almost as good as a new front (loss at most 0.0006). Use the same wording in all four places.

### 2. Run time

- [x] **L48:** `Exact label-setting search needs at most 0.11~s per case`
- [x] **L703:** `exact search returns the full front in less than 0.15~s`

**Problem:** Both limits hold for EMOA* only. Maxima over the 54 cases: EMOA* 0.10 s, LTMOA* 0.15 s, T-MDA 0.36 s, NAMOA* 0.88 s.

**New text must say:** Name EMOA* in both places and give the same figure.

### 3. "Milliseconds"

- [x] **L92:** `the exact front takes milliseconds on a 200~m lattice`
- [x] **L687:** `All this takes milliseconds on our lattices.`

**Problem:** True for the median (6 ms), not for the largest cases (about 0.1 s), and not for the 100 m lattice (up to 1.95 s).

**New text must say:** Say that it is the median on the 200 m lattice, or give the maximum.

### 4. Order of labels

- [x] **L235:** `Labels are taken in lexicographic order of $g+H(v)$`
- [x] **L240:** `NAMOA*, EMOA*, LTMOA* and T-MDA differ in how they store labels and check dominance`

**Problem:** The NAMOA* code takes labels by the Euclidean length of g+H. The other three use lexicographic order. The front is the same.

**New text must say:** State the order for NAMOA* separately, and add the order to the list of differences.

### 5. One route per cost vector

- [x] **L239:** `With this consistent estimate the search ends with exactly one route per efficient cost vector~\cite{mandow}.`

**Problem:** The cited algorithm returns all efficient paths. One per cost vector follows from discarding equal labels, the rule in the sentence before.

**New text must say:** Give the discarding rule as the reason. Cite the NAMOA* paper only for completeness of the front.

### 6. Tuning of the swarm methods

- [x] **L431:** `Both were tuned on separate instances.`

**Problem:** Only path MOPSO was tuned, on other winds and point pairs on the same six maps. MOPSO-CD uses the default coefficients of pymoo. Only its number of intermediate points was chosen, and that test is not stored.

**New text must say:** Describe the two methods separately.

### 7. Chebyshev tie rule

- [x] **L268:** `Ties go to the route that comes first in lexicographic order of costs.`
- [x] **L620:** `The Chebyshev rule reaches the most routes, including unsupported ones, but often moves between routes of nearly equal cost.`

**Problem:** In the code, Chebyshev ties go to the route with the smallest plain sum of scaled costs. That gives the 398 routes in the table; the stated rule would give 414. "Often moves between routes of nearly equal cost" was not measured.

**New text must say:** State the tie rule used for Chebyshev. Remove the "nearly equal cost" remark or support it with a number.

### 8. Tags in the abstract

- [x] **L46:** `We prove that raising a tag never worsens its own objective`

**Problem:** Priority is one of the four tags and has no objective.

**New text must say:** Limit the claim to fragility, weight class and urgency.

### 9. Data availability

- [x] **L722:** `The planner, the scripts for all tables and figures, and the result files are available in a public repository~\cite{repo}.`

**Problem:** The exact fronts and the map cache are git-ignored, so the scripts cannot be rerun from a clone. There is no licence yet.

**New text must say:** Either include the fronts in the archived release, or say what is missing.

## Should add: facts a reviewer would ask about

### 10. Overlapping areas

- [x] **L48:** `Tests use 54 cases in six areas of Chennai, India.`
- [x] **L92:** `Evidence from six real urban areas`
- [x] **L699:** `The study covers one city and 18 pairs of points.`

**Problem:** The boxes overlap: B-C 21 %, A-E 20 %, C-E 20 %, B-D 11 %, A-C 1 % of a box.

**New text must say:** One sentence in the design section or under Limits is enough. The abstract can stay as it is.

### 11. Building count

- [x] **L676:** `Only about 1\,\% of the 145,266 distinct buildings`
- [x] **L676:** `in 176 of 5,766 cells`

**Problem:** The number is now corrected. The 5,766 cells are six grids of 961, so overlapping ground is counted more than once.

**New text must say:** Mention that the cells are counted per area.

### 12. Worst wind step

- [x] **L569:** `These means are 10 to 55 times those of a fresh heuristic front.`

**Problem:** A turn of 135 degrees gives a mean loss of 0.040, the largest of all steps. It is visible only in the figure.

**New text must say:** Mention the 135 degree step in the text.

### 13. Predictors of the decision

- [x] **L546:** `Count and quality of a front are thus poor predictors of the decision`

**Problem:** Only the share of routes found is reported. The old values -0.30 / -0.31 were also wrong: about half of the losses are rounding noise near 1e-16, and it was ranked as if it were real. With these losses as zero, the rank correlation with the mean loss (path MOPSO / MOPSO-CD) is -0.51 / -0.34 for the share of routes, -0.25 / -0.33 for hypervolume, +0.21 / +0.31 for the additive error and -0.71 / -0.47 for the share of supported routes.

**New text must say:** Add the values for quality. Consider noting that the share of supported routes predicts better.

### 14. Neighbouring routes

- [x] **L546:** `And a missing route often has a neighbour with nearly the same cost.`

**Problem:** No number is given. Measured on all missed routes of the 54 cases: the largest difference to the nearest found route is 0.9 % of the range in the median for both methods, and 5.7 % (path MOPSO) and 3.9 % (MOPSO-CD) at the 90th percentile.

**New text must say:** Add a number. `scripts/analysis.py` now computes it.

### 15. Large wind changes

- [x] **L612:** `even with new ranges a mean loss of 0.002 remains`

**Problem:** 0.0023 is for calm to 25 km/h. The other direction gives 0.0008.

**New text must say:** Name the direction or give both values.

### 16. Risk column of the area table

- [x] **L401:** ```Risk'' is the mean arc score`

**Problem:** The values belong to one wind, confirmed as calm air. Under either monsoon wind they are 0.35 to 0.57.

**New text must say:** Check the wind in the script and name it in the caption.

### 17. Risk coefficients

- [x] **L669:** `stayed the same in 78.7\,\% of the comparisons`

**Problem:** This includes cases where the coefficient cannot act, such as crosswind in calm air. Without them it is 76.8 %.

**New text must say:** Say so, or give both values.

### 18. Energy error

- [x] **L672:** `186 flights with 558 level legs, 56 flights held out`
- [x] **L672:** `the mean absolute percentage error is 2.9\,\% with our constants`

**Problem:** The source has 209 flights. The errors come from one split; over 100 random splits the means are 3.2 % and 2.9 %.

**New text must say:** Say how the 186 flights were chosen and that the error is from one split, or give the 100-split means.

### 19. Simulated flights

- [x] **L679:** `in a separate 4~km area, 16 of 16 planned routes were flown to landing`

**Problem:** The region is a 6 km box with goals up to about 4 km away. The 16 routes cover 34 planned cases.

**New text must say:** Correct the description of the area.

### 20. Remark after Proposition 1

- [x] **L312:** `So if $\Delta$ is known, the front is not needed to find $x^*(\lambda)$.`

**Problem:** True up to ties. If an objective does not vary, it needs a very small positive weight in the scalar search.

**New text must say:** Add both conditions in a few words.

### 21. Battery case of Proposition 2

- [x] **L326:** `The statement remains true under the battery check`

**Problem:** Raising the weight class can leave no feasible route. The statement needs one to exist.

**New text must say:** Add the condition that a feasible route remains.

## Citations to narrow

### 22. Drone NAMOA* study

- [x] **L120:** `applied a multi-objective A* search to drone routing and returned the full front`

**Problem:** The abstract compares the result with an *estimated* front.

**New text must say:** Drop "returned the full front" unless the full paper confirms it.

### 23. Blood samples

- [x] **L128:** `studies of blood samples found integrity comparable to ground transport~\cite{amukele,stierlin}`

**Problem:** Stierlin et al. compare with a car. Amukele et al. compare with samples that stayed on the ground in the field.

**New text must say:** Separate the two studies.

### 24. Road networks

- [x] **L136:** `In practice, fronts on road networks are often manageable~\cite{raith}.`

**Problem:** The source reports 3 to 10 efficient points on average and 22 at most, for two objectives only.

**New text must say:** Say that this is for two objectives.

### 25. Chebyshev distance

- [x] **L149:** `The weighted Chebyshev distance can reach every efficient solution~\cite{steuer}.`

**Problem:** The plain distance can also return weakly efficient solutions. Later work credits the augmented or lexicographic form.

**New text must say:** Open the paper and name the form it uses.

### 26. Regret

- [x] **L155:** `Their regret is the quantity we call loss.`

**Problem:** Their costs are unscaled and they minimise the maximum regret. The paper scales the costs and reports the mean and the maximum.

**New text must say:** Say "the same idea" and name the difference.

### 27. "Dominate", "mostly", "most"

- [x] **L112:** `swarm and evolutionary methods dominate`
- [x] **L108:** `Delivery by drone is mostly studied as a routing problem`
- [x] **L115:** `Most multi-objective variants build on the general schemes`

**Problem:** These are the authors' own impressions; no cited source says so.

**New text must say:** Soften them, or cite a survey that says so.

### 28. Cover letter

- [x] **cover letter L14:** `often leave the final pick to weights set by experience`

**Problem:** The evidence is one paper.

**New text must say:** Match the wording of the introduction, which names one recent planner.
