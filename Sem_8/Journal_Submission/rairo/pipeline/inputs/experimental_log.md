# Experimental log (all values from ../data and ../scripts)

## 1. Experimental Setup
- 6 areas of Chennai, lattice 200 m, box 6 km, 781 to 891 nodes, 5,568 to 6,686 arcs. OSM extract December 2026, Copernicus 30 m DEM.
- 3 winds: calm, 25 km/h from 225 deg, 25 km/h from 45 deg. 3 distance bands: 1.5-2.5, 3-4, > 5 km. 54 main cases, 18 OD pairs.
- 18 scaling cases (2, 4, 6 km box, farthest pair). 18 cases on a 100 m lattice (3,112 to 3,571 nodes, 23,464 to 27,686 arcs).
- 90 tag settings (5 x 3 x 3 x 2), 83 distinct weight vectors.
- Path MOPSO and pymoo MOPSO-CD: 30 runs, swarm 100, 200 iterations, 1,620 runs each on main cases.
- Intel i7-14650HX, Python 3.12.8, networkx 3.5, numpy 1.26.4, pymoo 0.6.2.
- Battery check not used in comparisons. With placeholder constants: 1.0 kg infeasible in 18 of 18 long cases and 4 of 18
  medium cases; 0.5 kg in 11 of 18 long; 0.25 kg in 5 of 18 long.
- Checks: 4,860 scalar shortest path comparisons, max gap 1.4e-11; 72 x 225 saved picks reproduced; cost error max 8.9e-15.

## 2. Raw Numeric Data
| area | nodes | arcs | buildings | mean risk | front min | front median | front max | routes | supported | EMOA* max s |
|---|---|---|---|---|---|---|---|---|---|---|
| A Thiruvanmiyur | 891 | 6686 | 30977 | 0.344 | 3 | 32 | 71 | 277 | 82 | 0.015 |
| B T. Nagar | 889 | 6632 | 73029 | 0.362 | 10 | 28 | 42 | 254 | 95 | 0.011 |
| C Guindy | 781 | 5568 | 75540 | 0.386 | 3 | 8 | 286 | 780 | 119 | 0.103 |
| D Anna Nagar | 890 | 6646 | 81516 | 0.284 | 8 | 12 | 60 | 229 | 76 | 0.016 |
| E Velachery | 804 | 5900 | 59504 | 0.302 | 2 | 18 | 67 | 236 | 73 | 0.014 |
| F Sholinganallur | 786 | 5586 | 20851 | 0.224 | 6 | 41 | 225 | 790 | 158 | 0.104 |

| band | median km | front min | front median | front max | labels | EMOA* median ms | EMOA* max ms | path MOPSO s | MOPSO-CD s | routes | supported |
|---|---|---|---|---|---|---|---|---|---|---|---|
| short | 1.59 | 2 | 6.5 | 33 | 40 | 4.1 | 6.7 | 3.2 | 18.4 | 137 | 66 |
| medium | 3.69 | 8 | 23 | 43 | 186.5 | 5.6 | 12.8 | 6.9 | 18.8 | 428 | 148 |
| long | 5.56 | 41 | 59 | 286 | 859.5 | 14.3 | 104 | 13.2 | 18.8 | 2001 | 389 |

Main cases: 2,566 routes, 603 supported (23.5 %, exact arithmetic), front median 28, quartiles 8.5 and 49, max 286. Spread (max/min - 1)
median 9.0 % length, 9.1 % energy, 26.4 % risk; max 46.6, 46.9, 209 %.

| method | median s | mean s | max s |
|---|---|---|---|
| NAMOA* | 0.0130 | 0.0848 | 0.876 |
| EMOA* | 0.0063 | 0.0160 | 0.104 |
| LTMOA* | 0.0059 | 0.0200 | 0.155 |
| T-MDA | 0.0068 | 0.0373 | 0.361 |
| path MOPSO run | 6.92 | 7.85 | 17.8 |
| MOPSO-CD run | 18.7 | 18.7 | 19.6 |

| method | front size | cases | routes found % | same pick % | mean loss | runs with loss > 0.01 % |
|---|---|---|---|---|---|---|
| path MOPSO | 1-10 | 18 | 92.8 | 99.9 | 0 | 0 |
| path MOPSO | 11-50 | 22 | 73.0 | 99.0 | 0.00004 | 0.2 |
| path MOPSO | 51-100 | 8 | 47.8 | 91.3 | 0.0016 | 9.6 |
| path MOPSO | >100 | 6 | 27.2 | 94.3 | 0.00006 | 0 |
| path MOPSO | all | 54 | 70.8 | 97.6 | 0.00026 | 1.5 |
| MOPSO-CD | 1-10 | 18 | 96.6 | 99.7 | 0 | 0 |
| MOPSO-CD | 11-50 | 22 | 73.3 | 97.8 | 0.0002 | 3.2 |
| MOPSO-CD | 51-100 | 8 | 46.5 | 90.8 | 0.0022 | 10.8 |
| MOPSO-CD | >100 | 6 | 24.1 | 94.0 | 0.0002 | 1.7 |
| MOPSO-CD | all | 54 | 71.6 | 97.0 | 0.00043 | 3.1 |

HV ratio 0.9980 / 0.9983; additive eps mean 0.0085 / 0.0092, max 0.176 / 0.156. Max loss 0.065 / 0.078. Worst run same pick 4.4 / 15.6 %.
Complete fronts 26.7 / 30.7 % of runs; all 90 picks equal 78.7 / 85.6 %. Spearman share vs loss -0.30 / -0.31. 23 of 24 (path MOPSO)
and 25 of 50 (MOPSO-CD) runs with loss > 0.01 come from Velachery, calm, long.

100 m lattice: front 13 to 997; EMOA* 0.029 to 1.95 s, LTMOA* to 5.71 s. Front 200 -> 100 m: Guindy long 254 -> 997, Sholinganallur long 198 -> 630,
Velachery long 58 -> 262, Thiruvanmiyur long 42 -> 229, Anna Nagar long 58 -> 164, T. Nagar long 42 -> 55. 16 of 18 below 0.25 s. Front grew in 18 of 18.

Supported routes found per run: 89 % / 90 %. Loss with exact ranges (missing routes alone): 0.00025 / 0.00036.

Stored routes after a wind change (rules.judge_old): old = old costs and ranges; new costs = costs recomputed, dominated dropped;
ranges = also payoff-table ranges of the new wind. Median loss of "old" below 0.005 at every step. Best stored route within 0.0001 of "ranges".
"ranges" loss at most 0.0006 at every step (speed -15 km/h). Reversal 225/45: old 98.8 % same, 0.00007.

| wind change | old same % | old loss | new costs same % | new costs loss | ranges same % | ranges loss |
|---|---|---|---|---|---|---|
| speed -10 | 60.7 | 0.0142 | 78.8 | 0.0131 | 88.2 | 0.0003 |
| speed -5 | 84.0 | 0.0029 | 96.7 | 0.0025 | 99.5 | 0.00002 |
| speed -2.5 | 92.5 | 0.0005 | 97.9 | 0.0003 | 99.6 | 0.00001 |
| speed +2.5 | 88.1 | 0.0031 | 90.9 | 0.0033 | 99.4 | 0.00001 |
| speed +5 | 77.1 | 0.0033 | 91.1 | 0.0033 | 99.4 | 0.0001 |
| speed +10 | 71.7 | 0.0045 | 89.8 | 0.0033 | 99.2 | 0.0001 |
| direction 15 | 86.9 | 0.0086 | 96.4 | 0.0020 | 99.8 | 0.00001 |
| direction 45 | 82.4 | 0.0080 | 86.5 | 0.0102 | 99.7 | 0.00001 |
| direction 90 | 74.0 | 0.0178 | 77.0 | 0.0161 | 99.7 | 0.00002 |
| calm to 25 km/h | 36.3 | 0.0783 | 67.9 | 0.0064 | 80.5 | 0.0023 |
| 25 km/h to calm | 36.3 | 0.0396 | 58.5 | 0.0253 | 78.5 | 0.0008 |

| rule | distinct routes | unsupported % | violations of 10,368 |
|---|---|---|---|
| weighted sum p=1 | 167 | 0 | 0 |
| p=2 | 118 | 4.3 | 0 |
| p=4 | 108 | 19.7 | 0 |
| Chebyshev | 398 | 30.9 | 0 |
| TOPSIS | 187 | 2.0 | 9 |

| preset | length median % | energy median % | risk median % | length mean | energy mean | risk mean |
|---|---|---|---|---|---|---|
| fragile (5,1,1,3) | 0.85 | 1.41 | 2.18 | 5.15 | 5.29 | 5.51 |
| mixed (3,2,2,3) | 0.00 | 0.28 | 8.79 | 1.20 | 1.44 | 12.37 |
| emergency (1,1,3,5) | 0.00 | 0.14 | 11.18 | 0.00 | 0.21 | 18.59 |
| relief (1,3,1,2) | 0.00 | 0.10 | 11.50 | 0.07 | 0.20 | 18.82 |

Distinct preset routes per case: 1 in 14, 2 in 12, 3 in 21, 4 in 7 cases.
Payoff table range wrong in 4 of 54 cases, smallest ratio 0.88; picks same 99.9 %.
Multipliers, same pick as (3,2,2): equal 87.2; U x0.5 80.3, x1.5 87.2; W x0.5 79.9, x1.5 82.9; F x0.5 64.9, x1.5 72.8; exponent 1 98.7, 1.5 94.0, 2 88.7, 3 82.0 %.
Priority changes the route in 2.6 % at 1.07, 14.2 % at 1.5, 24.6 % at 2, 37.5 % at 3.
Risk weights x0.5 / x1.5 one at a time, 72 cases x 4 presets: pick unchanged 78.7 % over the 8 active weights (84.5 % over all 11; obstacle, gust and weather are zero on every route); population x0.5 57.6 %, restricted x0.5 61.5 %.
Energy vs DJI M100 flights (186 flights, 558 legs, 56 held out): MAPE 2.9 %, refitted 2.4 %; mass exponent 1.41 (1.31-1.51); head 0.13, cross 0.05; cruise 36 % of flight energy.
Heights: 99.1 % of 180,119 OSM buildings use a default by type; cruise altitude below tallest roof of second source in 176 of 5,766 cells.
SITL: 16 of 16 flights landed, cross-track p95 <= 0.56 m, separate 4 km region.

## 3. Qualitative Observations
- Incomplete fronts seldom change the pick because missed routes lie close to found ones or carry no weight vector.
- A wind change shifts the range of the risk objective, so the same weights mean another compromise. Fresh ranges repair it.
- The tail matters: median loss after wind change is small, mean is not.
