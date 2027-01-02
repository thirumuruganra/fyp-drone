# Review log (simulated reviewer, one round, same assistant as the writer, so not an independent review)

| Point raised | Action |
|---|---|
| First draft blamed missing routes for the loss of old fronts. Not tested. | Tested (`rules.judge_old`). Claim was wrong: outdated ranges cause the loss. Abstract, Sections 5.3, 7.4, 8.3, 9 and Figure 4 rewritten. |
| First draft computed ranges of recomputed fronts with dominated routes still in. Unfair to old fronts. | Dominated routes are now dropped first. |
| "Swarms find most supported routes" had no number. | Measured: 90 % and 91 %. |
| "Within forecast error" had no source. | Removed. |
| One scalar search gives the same linear pick. Why a front? | Proposition 1 states it, Section 8.1 answers. |
| Swarm methods contain exact shortest paths. | Stated in Sections 6.2 and 8.4. |
| No run of the original POPSO method. | Open. Stated as a limit. |
| One city, 18 pairs, uncalibrated risk weights, no real flight. | Open. Stated as limits. |
