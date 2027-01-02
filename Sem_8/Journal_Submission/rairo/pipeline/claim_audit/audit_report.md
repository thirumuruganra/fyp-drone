# Claim-Evidence Audit Report

**Coverage:** 82.6% (threshold 80%) - PASS

- Claims: 132 (supported 109, partial 10, unmapped 13)
- Cited-fact claims awaiting source audit: 12
- Numbers checked against log: 490 (28 not found in log)

## Claims needing action

| ID | Status | Where | Claim | Why |
|---|---|---|---|---|
| C004 | unmapped | Abstract:46 | We prove that raising a tag never worsens its own objective, even under a battery limit, and we bound the loss from an i | no evidence found |
| C158 | unmapped | Multi-objective route planning for drones:112 | For this path problem, swarm and evolutionary methods dominate. | no evidence found |
| C159 | unmapped | Multi-objective route planning for drones:122 | None of these works derives the final choice from the payload, and none measures how | no evidence found |
| C042 | unmapped | Choosing one efficient solution:158 | Our monotonicity results are elementary cases on a finite set, but they answer a practical question about the tags, and  | no evidence found |
| C047 | unmapped | Lattice:172 | The result is a directed graph $G=(V,A)$ with $n=\|V\|$ below 900. | numbers not in log: 900 |
| C160 | unmapped | Stage 1: all efficient routes:240 | NAMOA*, EMOA*, LTMOA* and T-MDA differ in how they store labels and check dominance, not in the front they | no evidence found |
| C161 | unmapped | Methods compared:431 | Both were tuned on separate instances. | no evidence found |
| C078 | unmapped | An example:454 | The emergency parcel gets practically the shortest route, 8.80~km with exposure 13.5. | numbers not in log: 8.80, 13.5 |
| C079 | unmapped | An example:454 | The fragile parcel gets a route that is 6.4\,\% longer and has 17\,\% less exposure. | numbers not in log: 6.4 %, 17 % |
| C084 | unmapped | Size and cost of the exact front:466 | Most of what can be gained by choosing among efficient routes is therefore gained in risk. | no evidence found |
| C105 | unmapped | Incomplete fronts:551 | An exact front removes this doubt at lower cost. | no evidence found |
| C162 | unmapped | Selection rule and multipliers:620 | The Chebyshev rule reaches the most routes, including unsupported ones, but often moves between routes of nearly equal | no evidence found |
| C122 | unmapped | Selection rule and multipliers:621 | The linear rule reaches fewer, and is the easiest to explain to an operator and to check by a scalar search. | no evidence found |
| C006 | partial | Abstract:48 | Exact label-setting search needs at most 0.11~s per case on a 200~m lattice and 2~s on a 100~m lattice. | numbers not in log: 0.11 |
| C007 | partial | Abstract:49 | Two swarm methods miss about 29\,\% of the efficient routes, yet lead to the same choice in 97\,\% of the settings. | numbers not in log: 29 % |
| C017 | partial | Multi-objective route planning for drones:115 | Most multi-objective variants build on the general schemes of Coello et al.~\cite{coello}, Raquel and Naval~\cite{raquel | no evidence found |
| C020 | partial | Multi-objective route planning for drones:120 | Hernandez-Hernandez et al.~\cite{hernandez14} applied a multi-objective A* search to drone routing and returned the full | no evidence found |
| C029 | partial | Exact multi-objective shortest paths:136 | In practice, fronts on road networks are often manageable~\cite{raith}. | no evidence found |
| C050 | partial | Stage 1: all efficient routes:239 | With this consistent estimate the search ends with exactly one route per efficient cost vector~\cite{mandow}. | no evidence found |
| C070 | partial | Methods compared:433 | We do not include the swarm method of~\cite{popso}, whose code is public. | no evidence found |
| C151 | partial | Conclusion:703 | On lattices of up to 900 nodes, exact search returns the full front in less than 0.15~s, and on a 100~m lattice in at mo | numbers not in log: 900 |
| C155 | partial | Data Availability Statement:722 | The planner, the scripts for all tables and figures, and the result files are available in a public repository~\cite{rep | no evidence found |
| C156 | partial | Data Availability Statement:722 | \todo{Authors: add a licence, archive the release (for example on Zenodo) and give its DOI here and in~\cite{repo}.} Map | no evidence found |

## Citation audit

Verdicts: cannot_verify=19, partially_supported=12, supported=41

| Claim | Cite key | Verdict | Locator | Notes |
|---|---|---|---|---|
| C009 | popso | supported | page: p. 5, after Eq. (7) | Phrase matches word for word. |
| C012 | hernandez14 | supported | section: Abstract |  |
| C013 | murray | cannot_verify | -: - | No abstract or text available. |
| C013 | otto | partially_supported | section: Abstract | Survey of optimisation for civil drone use in general, not only delivery with ma |
| C014 | cengiz | supported | section: Abstract |  |
| C015 | popso | supported | page: p. 5, Eq. (4); p. 9, Eqs. (15)-(19); p. 2 |  |
| C016 | duong | supported | page: p. 1, abstract; p. 3 |  |
| C016 | phung | supported | page: p. 4, Eq. (9) |  |
| C017 | coello | partially_supported | section: Abstract | Each is a general scheme. That most drone variants build on them is the authors' |
| C017 | deb | partially_supported | section: Abstract | Each is a general scheme. That most drone variants build on them is the authors' |
| C017 | raquel | partially_supported | section: Abstract | Each is a general scheme. That most drone variants build on them is the authors' |
| C018 | hohmann | supported | section: Abstract |  |
| C019 | coelho | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. |
| C020 | hernandez14 | partially_supported | section: Abstract | The abstract compares the solutions found with an estimated Pareto front. 'Retur |
| C021 | primatesta | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. |
| C022 | zhang | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. A corrig |
| C023 | dorling | supported | page: p. 1, abstract; p. 2 |  |
| C023 | stolaroff | supported | section: Abstract | An author correction exists (Nat. Commun. 9, 1054, 2018). |
| C024 | amukele | partially_supported | section: Abstract | Flown samples were compared with samples that were driven to the field and then  |
| C024 | oakey | supported | page: p. 1, abstract |  |
| C024 | stierlin | supported | section: Abstract |  |
| C024 | theobald | supported | page: p. 1, abstract |  |
| C026 | hansen | cannot_verify | -: - | Page behind a login. Later papers describe it this way. |
| C026 | martins | cannot_verify | -: - | No abstract or text available. Later papers describe it this way. |
| C027 | hansen | cannot_verify | -: - | Page behind a login. Salzman et al. (p. 2) cite it for the exponential number of |
| C027 | serafini | cannot_verify | -: - | Page behind a login. Salzman et al. (p. 2) cite it for NP-hardness. |
| C028 | papa | supported | section: Abstract |  |
| C028 | warburton | supported | section: Abstract |  |
| C029 | raith | partially_supported | page: p. 20, Table 4 | Road networks there have 3 to 10 efficient cost vectors on average and 22 at mos |
| C030 | stewart | supported | section: Abstract |  |
| C031 | mandow | supported | page: p. 2 |  |
| C032 | hernandezbi | cannot_verify | -: - | Not read. Salzman et al. (p. 4) describe it this way. |
| C032 | ltmoa | supported | page: p. 1, abstract; p. 7, Table 4 |  |
| C032 | pulido | cannot_verify | -: - | Not read. Salzman et al. (pp. 3-4) and Hernandez et al. 2023 (p. 3) describe it  |
| C032 | ren22 | supported | page: p. 1, abstract |  |
| C032 | ren25 | cannot_verify | -: - | Publisher blocks automated access; no abstract available. |
| C033 | mdlc21 | cannot_verify | -: - | Not read. The abstract of the T-MDA paper says it builds on it. |
| C033 | mdlc23 | supported | page: p. 4, Alg. 1 |  |
| C034 | salzman | supported | page: p. 1, abstract; pp. 3-4 |  |
| C035 | das | cannot_verify | -: - | Page behind a login. |
| C035 | ehrgottbook | cannot_verify | -: - | Book, no text available. |
| C035 | geoffrion | cannot_verify | -: - | No abstract or text available. |
| C035 | marler | cannot_verify | -: - | Page behind a login. |
| C036 | steuer | cannot_verify | -: - | Page behind a login. Later work credits the augmented or lexicographic form with |
| C037 | branke | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. |
| C037 | topsis | cannot_verify | -: - | Book, no text available. |
| C038 | ehrgott | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. |
| C039 | botros | supported | page: p. 6, Def. 1 and Problem 1 | Their regret is on unscaled costs and they minimise its maximum; the paper scale |
| C040 | brockhoff | supported | section: Abstract |  |
| C041 | milgrom | supported | section: Abstract |  |
| C046 | osm | supported | section: Abstract |  |
| C049 | dijkstra | cannot_verify | -: - | No abstract or text available; standard reference. |
| C050 | mandow | partially_supported | page: pp. 4, 11 | NAMOA* returns all nondominated paths. One route per cost vector follows from di |
| C051 | marler | cannot_verify | -: - | Page behind a login. |
| C051 | popso | supported | page: p. 5, Eqs. (5) and (7) |  |
| C054 | ehrgott | supported | section: Abstract | Abstract text seen in search results only; the page itself was blocked. |
| C057 | zitzler03 | cannot_verify | -: - | The abstract does not give the definition; full text not read. |
| C066 | ltmoa | supported | page: p. 4, Alg. 5 |  |
| C066 | mandow | supported | page: pp. 4-6 |  |
| C066 | mdlc23 | supported | page: p. 4, Alg. 1 |  |
| C066 | ren22 | supported | page: p. 2, Alg. 1 |  |
| C066 | ren25 | cannot_verify | -: - | Publisher blocks automated access; no abstract available. |
| C068 | pymoo | supported | section: Abstract |  |
| C068 | raquel | supported | section: Abstract |  |
| C070 | popso | partially_supported | page: p. 5, Eq. (4); p. 9, Eqs. (18)-(19); p. 22 | Five cost terms and public code confirmed. Free waypoints in continuous space ar |
| C072 | zitzler99 | supported | page: p. 4 | The source gives the volume itself; the ratio is the authors' own step. |
| C093 | warburton | supported | section: Abstract |  |
| C139 | rodrigues | partially_supported | section: Abstract | The source has 209 flights. The 186 used here are a subset, and the paper does n |
| C148 | duong | supported | page: p. 1, abstract |  |
| C155 | repo | partially_supported | section: README and .gitignore | Public, but the exact fronts and the map cache are git-ignored, so the result fi |
| C156 | repo | partially_supported | section: README and .gitignore | Public, but the exact fronts and the map cache are git-ignored, so the result fi |
| C157 | rodrigues | supported | section: Abstract |  |

## Numbers in the paper but not in the experimental log

| Number | Where |
|---|---|
| 603110 | (front matter):34 |
| 44 | (front matter):34 |
| 27469700 | (front matter):34 |
| 0.11 | Abstract:48 |
| 29 % | Abstract:49 |
| 120 | Lattice:167 |
| 900 | Lattice:172 |
| 150 | Arc costs:205 |
| 0.80 | Arc costs:205 |
| 12.983 | Instances:412 |
| 80.259 | Instances:412 |
| 13.042 | Instances:413 |
| 80.234 | Instances:413 |
| 13.012 | Instances:414 |
| 80.205 | Instances:414 |
| 13.085 | Instances:415 |
| 80.210 | Instances:415 |
| 12.972 | Instances:416 |
| 80.218 | Instances:416 |
| 12.901 | Instances:417 |
| 80.228 | Instances:417 |
| 500 | Methods compared:427 |
| 8.80 | An example:454 |
| 13.5 | An example:454 |
| 6.4 % | An example:454 |
| 17 % | An example:454 |
| 35 % | Size and cost of the exact front:479 |
| 900 | Conclusion:703 |

Derived values (ratios, deltas) may be legitimately absent; confirm each is computable from logged values, otherwise remove it.

---
Unsupported claims are softened or removed. Support is never fabricated, and the audit must not be gamed to satisfy a gate or an evaluator.
