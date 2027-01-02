# Claim-Evidence Map

Claims: 132 | supported: 109 | partial: 10 | unmapped: 13 | coverage: 82.6%

| ID | Status | Section:Line | Claim | Evidence | Flags |
|---|---|---|---|---|---|
| C004 | unmapped | Abstract:46 | We prove that raising a tag never worsens its own objective, even under a battery limit, and we bound the loss from an imperfect front. | - | - |
| C158 | unmapped | Multi-objective route planning for drones:112 | For this path problem, swarm and evolutionary methods dominate. | - | - |
| C159 | unmapped | Multi-objective route planning for drones:122 | None of these works derives the final choice from the payload, and none measures how | - | - |
| C042 | unmapped | Choosing one efficient solution:158 | Our monotonicity results are elementary cases on a finite set, but they answer a practical question about the tags, and we have not found... | - | - |
| C047 | unmapped | Lattice:172 | The result is a directed graph $G=(V,A)$ with $n=\|V\|$ below 900. | - | unmatched: 900 |
| C160 | unmapped | Stage 1: all efficient routes:240 | NAMOA*, EMOA*, LTMOA* and T-MDA differ in how they store labels and check dominance, not in the front they | - | - |
| C161 | unmapped | Methods compared:431 | Both were tuned on separate instances. | - | - |
| C078 | unmapped | An example:454 | The emergency parcel gets practically the shortest route, 8.80~km with exposure 13.5. | - | unmatched: 8.80, 13.5 |
| C079 | unmapped | An example:454 | The fragile parcel gets a route that is 6.4\,\% longer and has 17\,\% less exposure. | - | unmatched: 6.4 %, 17 % |
| C084 | unmapped | Size and cost of the exact front:466 | Most of what can be gained by choosing among efficient routes is therefore gained in risk. | - | - |
| C105 | unmapped | Incomplete fronts:551 | An exact front removes this doubt at lower cost. | - | - |
| C162 | unmapped | Selection rule and multipliers:620 | The Chebyshev rule reaches the most routes, including unsupported ones, but often moves between routes of nearly equal | - | - |
| C122 | unmapped | Selection rule and multipliers:621 | The linear rule reaches fewer, and is the easiest to explain to an operator and to check by a scalar search. | - | - |
| C006 | partial | Abstract:48 | Exact label-setting search needs at most 0.11~s per case on a 200~m lattice and 2~s on a 100~m lattice. | log_number:200 ~ 200; log_number:100 ~ 1 | unmatched: 0.11 |
| C007 | partial | Abstract:49 | Two swarm methods miss about 29\,\% of the efficient routes, yet lead to the same choice in 97\,\% of the settings. | log_table_row:97 % ~ 96.6 | unmatched: 29 % |
| C017 | partial | Multi-objective route planning for drones:115 | Most multi-objective variants build on the general schemes of Coello et al.~\cite{coello}, Raquel and Naval~\cite{raquel} and Deb et al.~... | citation:coello; citation:raquel; citation:deb | - |
| C020 | partial | Multi-objective route planning for drones:120 | Hernandez-Hernandez et al.~\cite{hernandez14} applied a multi-objective A* search to drone routing and returned the full front. | citation:hernandez14 | - |
| C029 | partial | Exact multi-objective shortest paths:136 | In practice, fronts on road networks are often manageable~\cite{raith}. | citation:raith | - |
| C050 | partial | Stage 1: all efficient routes:239 | With this consistent estimate the search ends with exactly one route per efficient cost vector~\cite{mandow}. | citation:mandow | - |
| C070 | partial | Methods compared:433 | We do not include the swarm method of~\cite{popso}, whose code is public. | citation:popso | - |
| C151 | partial | Conclusion:703 | On lattices of up to 900 nodes, exact search returns the full front in less than 0.15~s, and on a 100~m lattice in at most 2~s. | log_table_row:0.15 ~ 0.155; log_number:100 ~ 1 | unmatched: 900 |
| C155 | partial | Data Availability Statement:722 | The planner, the scripts for all tables and figures, and the result files are available in a public repository~\cite{repo}. | citation:repo | - |
| C156 | partial | Data Availability Statement:722 | \todo{Authors: add a licence, archive the release (for example on Zenodo) and give its DOI here and in~\cite{repo}.} Map data are from Op... | citation:repo | - |
| C005 | supported | Abstract:48 | Tests use 54 cases in six areas of Chennai, India. | log_number:54 ~ 54 | - |
| C008 | supported | Abstract:50 | A front built before the wind changes by 10~km/h does so in only 61--72\,\%. | log_table_row:61 ~ 60.7; log_number:72 % ~ 72 | - |
| C009 | supported | Introduction:66 | A common practice is to pick the route by a weighted sum whose weights are set from experience; one recent planner describes them as ``ty... | citation:popso | - |
| C011 | supported | Introduction:92 | \item Evidence from six real urban areas that the exact front takes milliseconds on a 200~m lattice, and that the choice is robust to mis... | log_number:200 ~ 200 | - |
| C012 | supported | Introduction:96 | The algorithms of stage~1 are published ones, and a label-setting search has been applied to drones before~\cite{hernandez14}. | citation:hernandez14 | - |
| C013 | supported | Multi-objective route planning for drones:108 | Delivery by drone is mostly studied as a routing problem over many customers, often together with a truck~\cite{murray,otto}. | citation:murray; citation:otto | citation audit pending |
| C014 | supported | Multi-objective route planning for drones:109 | A recent survey in this journal covers that literature~\cite{cengiz}. | citation:cengiz | - |
| C015 | supported | Multi-objective route planning for drones:112 | Chokkalingam and Ganesan~\cite{popso} optimise five objectives with adaptive swarm parameters and an entropy-based archive. | citation:popso | - |
| C016 | supported | Multi-objective route planning for drones:113 | Duong et al.~\cite{duong} encode paths by navigation variables to respect kinematic limits, and Phung and Ha~\cite{phung} use spherical v... | citation:duong; citation:phung | - |
| C018 | supported | Multi-objective route planning for drones:116 | Hohmann et al.~\cite{hohmann} combine an evolutionary search with exact shortest paths on an urban map, which is close in spirit to the t... | citation:hohmann | - |
| C019 | supported | Multi-objective route planning for drones:117 | Coelho et al.~\cite{coelho} treat a multi-objective routing problem for a drone fleet. | citation:coelho | - |
| C021 | supported | Multi-objective route planning for drones:121 | Primatesta et al.~\cite{primatesta} search a city risk map for a path with a low combination of risk and flight time. | citation:primatesta | - |
| C022 | supported | Multi-objective route planning for drones:125 | Energy models for delivery drones are compared by Zhang et al.~\cite{zhang}, who report large differences between them. | citation:zhang | - |
| C023 | supported | Multi-objective route planning for drones:126 | Dorling et al.~\cite{dorling} show that consumption grows with payload and battery weight, and Stolaroff et al.~\cite{stolaroff} study th... | citation:dorling; citation:stolaroff | - |
| C024 | supported | Multi-objective route planning for drones:127 | Oakey et al.~\cite{oakey} and Theobald et al.~\cite{theobald} measured vibration during drone transport of medicines, while studies of bl... | citation:oakey; citation:theobald; citation:amukele; citation:stierlin | - |
| C026 | supported | Exact multi-objective shortest paths:133 | The bi-objective case was studied by Hansen~\cite{hansen}, and Martins~\cite{martins} gave a label-setting algorithm for any number of ob... | citation:hansen; citation:martins | citation audit pending |
| C027 | supported | Exact multi-objective shortest paths:134 | The number of efficient paths can grow exponentially with the graph~\cite{hansen}, and the decision problem is hard already for two objec... | citation:hansen; citation:serafini | citation audit pending |
| C028 | supported | Exact multi-objective shortest paths:135 | This motivated approximation schemes with a guaranteed error~\cite{warburton,papa}. | citation:warburton; citation:papa | - |
| C030 | supported | Exact multi-objective shortest paths:138 | Heuristic search goes back to the multi-objective A* of Stewart and White~\cite{stewart}. | citation:stewart | - |
| C031 | supported | Exact multi-objective shortest paths:138 | NAMOA* of Mandow and P\'erez de la Cruz~\cite{mandow} expands labels rather than nodes. | citation:mandow | - |
| C032 | supported | Exact multi-objective shortest paths:139 | Pulido et al.~\cite{pulido} drop one dimension of the check by ordering the expansions, Hern\'andez et al.~\cite{hernandezbi} do so for t... | citation:pulido; citation:hernandezbi; citation:ren22; citation:ren25; citation:ltmoa | citation audit pending |
| C033 | supported | Exact multi-objective shortest paths:142 | The targeted multi-objective Dijkstra algorithm T-MDA~\cite{mdlc23}, based on~\cite{mdlc21}, keeps at most one queue entry per node. | citation:mdlc23; citation:mdlc21 | citation audit pending |
| C034 | supported | Exact multi-objective shortest paths:143 | Salzman et al.~\cite{salzman} survey this family. | citation:salzman | - |
| C035 | supported | Choosing one efficient solution:147 | With positive weights it returns a properly efficient solution~\cite{geoffrion}, but it reaches only supported ones~\cite{das,ehrgottbook... | citation:geoffrion; citation:das; citation:ehrgottbook; citation:marler | citation audit pending |
| C036 | supported | Choosing one efficient solution:149 | The weighted Chebyshev distance can reach every efficient solution~\cite{steuer}. | citation:steuer | citation audit pending |
| C037 | supported | Choosing one efficient solution:150 | TOPSIS~\cite{topsis} ranks alternatives by their distances to the best and the worst point, and knee methods look for strong bends in the... | citation:topsis; citation:branke | citation audit pending |
| C038 | supported | Choosing one efficient solution:151 | Scaling needs the largest cost over the front, which is not in general found from the single-objective optima~\cite{ehrgott}. | citation:ehrgott | - |
| C039 | supported | Choosing one efficient solution:154 | In robot planning, Botros et al.~\cite{botros} choose sample weights so that the regret of having only the sampled solutions is small. | citation:botros | - |
| C040 | supported | Choosing one efficient solution:156 | The R2 indicator~\cite{brockhoff} averages a utility over a set of weights. | citation:brockhoff | - |
| C041 | supported | Choosing one efficient solution:157 | Finally, how an optimal choice moves with a parameter is the subject of monotone comparative statics~\cite{milgrom}. | citation:milgrom | - |
| C046 | supported | Lattice:169 | Building footprints, land use, water and restricted zones come from OpenStreetMap~\cite{osm}, ground heights from the Copernicus 30~m ele... | log_number:30 ~ 30; citation:osm | - |
| C049 | supported | Stage 1: all efficient routes:235 | Labels are taken in lexicographic order of $g+H(v)$, where $H_k(v)$ is the cheapest remaining cost from $v$ to $t$ in objective $k$, obta... | citation:dijkstra | citation audit pending |
| C051 | supported | Stage 2: from tags to a route:266 | A weighted sum of scaled costs is a standard rule~\cite{marler}, and Chokkalingam and Ganesan~\cite{popso} use one of this form, with wei... | citation:marler; citation:popso | citation audit pending |
| C054 | supported | Link with a scalar shortest path:313 | Taking them from the three single-objective optima, the \emph{payoff table}, can give a wrong range when there are three or more objectiv... | citation:ehrgott | - |
| C057 | supported | Loss from an imperfect front:369 | The additive error of $Q$ is the smallest $\varepsilon\ge0$ such that each $x\in\eff$ has a $q\in Q$ with $\nf_k(q)\le\nf_k(x)+\varepsilo... | citation:zitzler03 | citation audit pending |
| C060 | supported | Instances:393 | This gives 54 \emph{main cases}. | log_number:54 ~ 54 | - |
| C061 | supported | Instances:393 | They rest on 18 start and goal pairs, so cases that differ only in the wind are not independent. | log_number:18 ~ 18 | - |
| C063 | supported | Instances:396 | The second repeats the 18 pairs on a 100~m lattice with 3,112 to 3,571 nodes and 23,464 to 27,686 arcs, under wind from $225^\circ$. | log_number:18 ~ 18; log_number:100 ~ 1; log_number:3,112 ~ 3,112; log_number:3,571 ~ 3,571; log_number:23,464 ~ 23,464; log_number:27,686 ~ 27,686; log_number:225 ~ 225 | - |
| C065 | supported | Instances:400 | [t] \caption{Study areas (6~km box, 200~m lattice) and their exact fronts over nine main cases each. ``Risk'' is the mean arc score, ``ro... | log_number:200 ~ 200 | - |
| C066 | supported | Methods compared:423 | For stage~1 we implemented NAMOA*~\cite{mandow}, EMOA*~\cite{ren22,ren25}, LTMOA*~\cite{ltmoa} and T-MDA~\cite{mdlc23} in Python, all wit... | citation:mandow; citation:ren22; citation:ren25; citation:ltmoa; citation:mdlc23 | citation audit pending |
| C068 | supported | Methods compared:428 | \item \emph{MOPSO-CD} is the implementation in the pymoo library~\cite{pymoo} of the method of Raquel and Naval~\cite{raquel}. | citation:pymoo; citation:raquel | - |
| C072 | supported | Measures:439 | We also report the share of exact routes found, the ratio of hypervolumes~\cite{zitzler99} and the additive error. | citation:zitzler99 | - |
| C075 | supported | Measures:447 | The chosen values also matched the scalar shortest paths of Proposition~\ref{pr:scalar} in all 4,860 checks (54 cases, 90 settings), with... | log_number:4,860 ~ 4,860; log_number:54 ~ 54; log_number:90 ~ 90; log_number:1.4 ~ 1.4; log_number:11 ~ 11 | - |
| C076 | supported | An example:453 | Figure~\ref{fig:example} shows the longest pair of area F with wind from $225^\circ$. | log_number:225 ~ 225; figure:fig:example | - |
| C077 | supported | An example:453 | The front has 198 routes. | log_number:198 ~ 198 | - |
| C081 | supported | Size and cost of the exact front:464 | Of the 2,566 routes in total, 603 (23\,\%) are supported. | log_number:2,566 ~ 2,566; log_number:603 ~ 603; log_table_row:23 % ~ 23 | - |
| C082 | supported | Size and cost of the exact front:465 | The trade-off in length and energy is modest: the largest value on the front exceeds the smallest by 9\,\% in the median case for both. | log_number:9 % ~ 8.9 | - |
| C083 | supported | Size and cost of the exact front:465 | For risk the median is 26\,\%, and the largest value over all cases is 209\,\%. | log_number:26 % ~ 26.4 %; log_number:209 % ~ 209 % | - |
| C085 | supported | Size and cost of the exact front:468 | [t] \caption{Exact fronts and run times by distance band (18 main cases each). | log_number:18 ~ 18 | - |
| C086 | supported | Size and cost of the exact front:485 | EMOA* and LTMOA* have the lowest median times, and EMOA* has the lowest maximum, 0.10~s. | log_table_row:0.10 ~ 0.103 | - |
| C087 | supported | Size and cost of the exact front:485 | One swarm run takes between about 7 and 19~s in the median. | log_table_row:19 ~ 18.8 | - |
| C088 | supported | Size and cost of the exact front:489 | [t] \caption{Run time in seconds over the 54 main cases.} \label{tab:times} \small | log_number:54 ~ 54 | - |
| C089 | supported | Size and cost of the exact front:508 | Figure~\ref{fig:runtime} adds the scaling cases and the 100~m lattice. | log_number:100 ~ 1; figure:fig:runtime | - |
| C090 | supported | Size and cost of the exact front:508 | Halving the spacing makes the front larger in all 18 cases, for example from 254 to 997 routes for the long pair of area C. | log_number:18 ~ 18; log_table_row:254 ~ 254; log_number:997 ~ 997 | - |
| C091 | supported | Size and cost of the exact front:509 | EMOA* then needs at most 1.95~s, and less than 0.25~s in 16 of the 18 cases. | log_number:1.95 ~ 1.95; log_number:0.25 ~ 0.25; log_table_row:16 ~ 0.155; log_number:18 ~ 18 | - |
| C092 | supported | Size and cost of the exact front:509 | LTMOA* returned fronts of the same size in up to 5.7~s. | log_number:5.7 ~ 5.71 | - |
| C093 | supported | Size and cost of the exact front:509 | The worst-case growth is exponential, and a much finer lattice or more objectives would eventually call for a bounded approximation such ... | citation:warburton | - |
| C095 | supported | Incomplete fronts:519 | The mean hypervolume ratio is 0.998 for both, and the mean additive error is 0.009. | log_number:0.998 ~ 0.9980; log_number:0.009 ~ 0.0085 | - |
| C096 | supported | Incomplete fronts:519 | In terms of routes they do less well: a run finds 71\,\% (path MOPSO) or 72\,\% (MOPSO-CD) of the efficient routes on average, and about ... | log_table_row:71 % ~ 71; log_number:72 % ~ 72; log_number:100 ~ 1; table:tab:loss; figure:fig:coverage | - |
| C097 | supported | Incomplete fronts:522 | [t] \caption{Effect of missing routes on the choice: 30 runs per case, 90 tag settings per run. ``Same'' is the share of settings with th... | log_number:30 ~ 30; log_number:90 ~ 90 | - |
| C098 | supported | Incomplete fronts:523 | The last column is the share of runs in which at least one setting loses more than 0.01.} \label{tab:loss} \small | log_table_row:0.01 ~ 0.015 | - |
| C099 | supported | Incomplete fronts:545 | In 97.6\,\% and 97.0\,\% of all settings the chosen route is the exact one, and the mean loss is below 0.0005. | log_table_row:97.6 % ~ 97.6; log_table_row:97.0 % ~ 97.0; log_table_row:0.0005 ~ 0.0005 | - |
| C100 | supported | Incomplete fronts:545 | The linear rule only ever picks supported routes, and the swarms, which repair paths with weighted shortest paths, find 90\,\% (path MOPS... | log_number:90 % ~ 90; log_table_row:91 % ~ 91.3 | - |
| C101 | supported | Incomplete fronts:546 | Count and quality of a front are thus poor predictors of the decision: the rank correlation between the share of routes found and the mea... | log_table_row:0.30 ~ 0.302; log_number:0.31 ~ 30.7 % | - |
| C102 | supported | Incomplete fronts:547 | What loss there is comes from missing routes: with the exact ranges it would fall only from 0.00026 to 0.00025 and from 0.00043 to 0.00036. | log_table_row:0.00026 ~ 0.00026; log_number:0.00025 ~ 0.00025; log_table_row:0.00043 ~ 0.00043; log_number:0.00036 ~ 0.00036 | - |
| C103 | supported | Incomplete fronts:550 | The worst run agrees with the exact choice in 4\,\% (path MOPSO) and 16\,\% (MOPSO-CD) of the settings, and the largest single loss is 0.... | log_number:4 % ~ 4; log_table_row:16 % ~ 0.155; log_number:0.065 ~ 0.065; log_number:0.078 ~ 0.078 | - |
| C104 | supported | Incomplete fronts:550 | One case, the long pair of area E in calm air, accounts for 23 of the 24 path MOPSO runs and half of the 50 MOPSO-CD runs with a loss abo... | log_table_row:23 ~ 23; log_number:24 ~ 23.5 %; log_number:50 ~ 0.5; log_table_row:0.01 ~ 0.015 | - |
| C108 | supported | Outdated fronts:568 | With the old front, a change of 10~km/h leaves the right choice in 61\,\% (weaker wind) and 72\,\% (stronger wind) of the settings, with ... | log_table_row:61 % ~ 60.7; log_number:72 % ~ 72; log_table_row:0.014 ~ 0.014; log_number:0.005 ~ 0.005 | - |
| C109 | supported | Outdated fronts:569 | A turn of $45^\circ$ leaves 82\,\% and costs 0.008. | log_number:45 ~ 45; log_table_row:82 % ~ 82; log_number:0.008 ~ 0.0085 | - |
| C110 | supported | Outdated fronts:569 | These means are 10 to 55 times those of a fresh heuristic front. | log_number:55 ~ 55 | - |
| C111 | supported | Outdated fronts:569 | They are driven by a minority of cases, as the median loss stays below 0.005 at every step. | log_number:0.005 ~ 0.005 | - |
| C112 | supported | Outdated fronts:572 | [t] \includegraphics[width=.84\textwidth]{wind} \caption{Using routes stored for 15~km/h from $225^\circ$ after the wind has changed. | log_table_row:15 ~ 0.155; log_number:225 ~ 225 | - |
| C116 | supported | Outdated fronts:608 | Recomputing the costs of the stored routes raises the share of right choices, but it lowers the loss only in part and at some steps, such... | log_number:45 ~ 45 | - |
| C117 | supported | Outdated fronts:608 | Once the ranges are renewed as well, the mean loss falls to at most 0.0006 at every step, the level of a fresh heuristic front. | log_number:0.0006 ~ 0.0006 | - |
| C118 | supported | Outdated fronts:609 | The best stored route for each setting would give the same figure to within 0.0001. | log_table_row:0.0001 ~ 0.01 % | - |
| C119 | supported | Outdated fronts:612 | Between calm air and 25~km/h, the old front gives the right choice in 36\,\% of the settings, and even with new ranges a mean loss of 0.0... | log_number:25 ~ 25; log_table_row:36 % ~ 0.362; log_table_row:0.002 ~ 0.0016 | - |
| C120 | supported | Outdated fronts:612 | Between the two opposite directions of the main cases almost nothing changes (99\,\% and 0.0001 with the old front). | log_table_row:99 % ~ 99.0; log_table_row:0.0001 ~ 0.01 % | - |
| C121 | supported | Selection rule and multipliers:619 | We count the distinct routes that the 90 settings reach over the 54 fronts, and test every single-tag increase, 10,368 in total. | log_number:90 ~ 90; log_number:54 ~ 54; log_table_row:10,368 ~ 10,368 | - |
| C123 | supported | Selection rule and multipliers:623 | [t] \caption{Selection rules over 54 fronts with 2,566 routes. | log_number:54 ~ 54; log_number:2,566 ~ 2,566 | - |
| C124 | supported | Selection rule and multipliers:641 | For the four examples, all four routes coincide in 14 of the 54 cases, mostly on small fronts. | log_table_row:14 ~ 14.3; log_number:54 ~ 54 | - |
| C125 | supported | Selection rule and multipliers:641 | There are two distinct routes in 12 cases, three in 21 and four in 7. | log_table_row:12 ~ 12; log_table_row:21 ~ 0.21 | - |
| C126 | supported | Selection rule and multipliers:642 | The fragile parcel accepts 0.8\,\% more length than the minimum in the median case and stays within 2.2\,\% of the lowest risk. | log_number:0.8 % ~ 0.0085; log_table_row:2.2 % ~ 2.18 | - |
| C127 | supported | Selection rule and multipliers:642 | The emergency parcel gets a route within 0.02\,\% of the shortest in every case and accepts 11\,\% more risk. | log_table_row:0.02 % ~ 0.015; log_number:11 % ~ 11 | - |
| C128 | supported | Selection rule and multipliers:642 | Emergency and relief goods get the same route in 59\,\% of the cases, since length and energy are closely linked in this model. | log_table_row:59 % ~ 59 | - |
| C129 | supported | Selection rule and multipliers:645 | [t] \caption{Excess of the chosen route over the smallest value on the front, in per cent: median (mean) over 54 cases.} \label{tab:prese... | log_number:54 ~ 54 | - |
| C130 | supported | Selection rule and multipliers:661 | With equal multipliers the choice stays the same in 87\,\% of the settings. | log_table_row:87 % ~ 86.9 | - |
| C131 | supported | Selection rule and multipliers:661 | Halving or raising one multiplier by half keeps between 65\,\% and 87\,\%, and fragility is the most sensitive. | log_number:65 % ~ 64.9; log_table_row:87 % ~ 86.9 | - |
| C132 | supported | Selection rule and multipliers:662 | Priority is weak by design: with exponent 1.07 it changes the route in 2.6\,\% of the settings. | log_number:1.07 ~ 1.07; log_number:2.6 % ~ 2.6 % | - |
| C133 | supported | Selection rule and multipliers:662 | An exponent of 2 would raise this to 25\,\%. | log_number:25 % ~ 25 | - |
| C134 | supported | Selection rule and multipliers:664 | Finally, the payoff table gives a wrong range in 4 of the 54 cases, the worst being 88\,\% of the true value. | log_number:54 ~ 54; log_table_row:88 % ~ 0.876 | - |
| C135 | supported | Selection rule and multipliers:664 | The resulting choice is still right in 99.9\,\% of the settings. | log_table_row:99.9 % ~ 99.9 | - |
| C136 | supported | Plausibility of the inputs:669 | \emph{Risk coefficients.} We multiplied each coefficient by 0.5 and by 1.5, one at a time, and recomputed the fronts of all 72 cases on t... | log_number:0.5 ~ 0.5; log_number:1.5 ~ 1.5; log_number:72 ~ 72; log_number:200 ~ 200 | - |
| C137 | supported | Plausibility of the inputs:669 | The choice for the four example parcels stayed the same in 78.7\,\% of the comparisons, counting only the eight coefficients whose terms ... | log_number:78.7 % ~ 78.7 | - |
| C138 | supported | Plausibility of the inputs:669 | Halving the coefficient for population (58\,\%) or for restricted zones (61\,\%) changes most. | log_number:58 % ~ 58; log_table_row:61 % ~ 60.7 | - |
| C139 | supported | Plausibility of the inputs:672 | \emph{Energy.} We compared~\eqref{eq:energy} and~\eqref{eq:batt} with public flight data of a DJI Matrice~100~\cite{rodrigues}: 186 fligh... | log_number:100 ~ 1; log_table_row:186 ~ 186.5; log_number:558 ~ 558; log_number:56 ~ 56; citation:rodrigues | - |
| C140 | supported | Plausibility of the inputs:672 | After scaling to this drone, the mean absolute percentage error is 2.9\,\% with our constants and 2.4\,\% with fitted ones. | log_number:2.9 % ~ 0.029; log_number:2.4 % ~ 2.4 % | - |
| C141 | supported | Plausibility of the inputs:673 | The fitted mass exponent is 1.41 (95\,\% interval 1.31 to 1.51) against our 1.5. | log_table_row:1.41 ~ 1.41; log_table_row:95 % ~ 95; log_table_row:1.31 ~ 0.0131; log_number:1.51 ~ 1.51; log_number:1.5 ~ 1.5 | - |
| C142 | supported | Plausibility of the inputs:673 | The fitted wind coefficients, 0.13 and 0.05, are about a third of ours, so the model overstates the energy effect of wind. | log_number:0.13 ~ 0.13; log_number:0.05 ~ 0.05 | - |
| C143 | supported | Plausibility of the inputs:673 | Cruise is only 36\,\% of the energy of these short flights, and take-off and landing, which our routes share, are not modelled. | log_table_row:36 % ~ 0.362 | - |
| C144 | supported | Plausibility of the inputs:676 | \emph{Building heights.} Only about 1\,\% of the 180,119 distinct buildings carry a height or a number of floors in OpenStreetMap. | log_number:1 % ~ 1; log_number:180,119 ~ 180,119 | - |
| C145 | supported | Plausibility of the inputs:676 | Against a second source, satellite-based height estimates, the cruise height was below the tallest roof in 176 of 5,766 cells. | log_number:176 ~ 176; log_number:5,766 ~ 5,766 | - |
| C146 | supported | Plausibility of the inputs:679 | \emph{Flight.} In software simulation with the ArduPilot autopilot, in a separate 4~km area, 16 of 16 planned routes were flown to landing. | log_table_row:16 ~ 0.155; log_table_row:16 ~ 0.155 | - |
| C147 | supported | Plausibility of the inputs:679 | The 95th percentile of the cross-track error was at most 0.56~m, without entering a restricted zone or touching a roof in the model. | log_table_row:95 ~ 95; log_number:0.56 ~ 0.56 | - |
| C148 | supported | What the comparison says about heuristics:692 | Where swarms have their place, in continuous space with kinematic limits as in~\cite{duong}, no exact front is available. | citation:duong | - |
| C149 | supported | Limits:699 | The study covers one city and 18 pairs of points. | log_number:18 ~ 18 | - |
| C150 | supported | Limits:699 | A 200~m lattice restricts headings to eight directions and overstates length for other directions. | log_number:200 ~ 200 | - |
| C152 | supported | Conclusion:704 | Measured by the route finally flown, missing routes are rarely harmful, with a mean loss below 0.0005. | log_table_row:0.0005 ~ 0.0005 | - |
| C153 | supported | Conclusion:704 | A front made for another wind is harmful more often, with mean losses 10 to 55 times higher for changes of 10~km/h or $45^\circ$. | log_number:55 ~ 55; log_number:45 ~ 45 | - |
| C157 | supported | Data Availability Statement:723 | The flight data used in Section~\ref{sec:plaus} are described in~\cite{rodrigues}. | citation:rodrigues | - |

Unmapped and partial claims must be softened, removed, or backed by real evidence. Never invent evidence.
