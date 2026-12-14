# Risk-weight sensitivity (Plan A)

## Saved fronts re-costed

**Picks unchanged in 88.7 % of (case, preset, perturbation) combinations** (72 cases x 4 presets x 22 perturbations = 6336). Counting only perturbations that moved some saved route's risk (e.g. wind weight under calm wind does nothing): 83.0 %.

| weight | scale | cases with effect | preset picks unchanged % | (effective only) % | 225-tag picks unchanged % |
|---|---|---|---|---|---|
| obstacle | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| obstacle | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| building | 0.5 | 72/72 | 81.2 | 81.2 | 77.8 |
| building | 1.5 | 72/72 | 80.2 | 80.2 | 79.2 |
| terrain | 0.5 | 72/72 | 94.8 | 94.8 | 91.5 |
| terrain | 1.5 | 72/72 | 87.2 | 87.2 | 87.2 |
| wind | 0.5 | 54/72 | 96.5 | 95.4 | 97.9 |
| wind | 1.5 | 54/72 | 92.4 | 89.8 | 93.1 |
| gust | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| gust | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| weather | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| weather | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| population | 0.5 | 72/72 | 64.9 | 64.9 | 64.0 |
| population | 1.5 | 72/72 | 78.8 | 78.8 | 77.6 |
| nfz | 0.5 | 69/72 | 66.7 | 65.2 | 68.5 |
| nfz | 1.5 | 69/72 | 75.3 | 74.3 | 73.9 |
| water | 0.5 | 62/72 | 85.8 | 83.5 | 84.1 |
| water | 1.5 | 62/72 | 87.5 | 85.5 | 86.5 |
| comm | 0.5 | 72/72 | 90.3 | 90.3 | 91.0 |
| comm | 1.5 | 72/72 | 90.3 | 90.3 | 89.3 |
| turbulence | 0.5 | 54/72 | 87.5 | 83.3 | 87.2 |
| turbulence | 1.5 | 54/72 | 92.4 | 89.8 | 89.9 |

| preset | picks changed | unchanged % |
|---|---|---|
| fragile_medical | 225/1584 | 85.8 |
| emergency_medicine | 158/1584 | 90.0 |
| disaster_relief | 137/1584 | 91.4 |
| mixed_cargo | 195/1584 | 87.7 |

## Full NAMOA* re-search

**Picks unchanged in 84.5 % of (case, preset, perturbation) combinations** (72 cases x 4 presets x 22 perturbations = 6336). Counting only perturbations that moved some saved route's risk (e.g. wind weight under calm wind does nothing): 76.8 %.

| weight | scale | cases with effect | preset picks unchanged % | (effective only) % | 225-tag picks unchanged % |
|---|---|---|---|---|---|
| obstacle | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| obstacle | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| building | 0.5 | 72/72 | 75.7 | 75.7 | 70.5 |
| building | 1.5 | 72/72 | 73.3 | 73.3 | 74.0 |
| terrain | 0.5 | 72/72 | 86.5 | 86.5 | 83.3 |
| terrain | 1.5 | 72/72 | 86.8 | 86.8 | 86.6 |
| wind | 0.5 | 54/72 | 91.7 | 88.9 | 90.9 |
| wind | 1.5 | 54/72 | 89.6 | 86.1 | 90.6 |
| gust | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| gust | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| weather | 0.5 | 0/72 | 100.0 | n/a | 100.0 |
| weather | 1.5 | 0/72 | 100.0 | n/a | 100.0 |
| population | 0.5 | 72/72 | 57.6 | 57.6 | 56.5 |
| population | 1.5 | 72/72 | 73.3 | 73.3 | 72.7 |
| nfz | 0.5 | 69/72 | 61.5 | 59.8 | 63.7 |
| nfz | 1.5 | 69/72 | 65.3 | 63.8 | 62.6 |
| water | 0.5 | 62/72 | 77.4 | 73.8 | 76.9 |
| water | 1.5 | 62/72 | 84.4 | 81.9 | 82.6 |
| comm | 0.5 | 72/72 | 84.4 | 84.4 | 84.2 |
| comm | 1.5 | 72/72 | 83.0 | 83.0 | 81.0 |
| turbulence | 0.5 | 54/72 | 83.7 | 78.2 | 82.3 |
| turbulence | 1.5 | 54/72 | 85.8 | 81.0 | 82.9 |

| preset | picks changed | unchanged % |
|---|---|---|
| fragile_medical | 319/1584 | 79.9 |
| emergency_medicine | 215/1584 | 86.4 |
| disaster_relief | 188/1584 | 88.1 |
| mixed_cargo | 258/1584 | 83.7 |

## Limits

- Weights that change no saved route's risk in any of these cases, so they cannot change a pick here: obstacle, gust, weather (component is 0 on every route: synthetic-only, calm/clear benchmark weather).
- Weights are scaled one at a time and not renormalised (`ρ = clip(Σ w_k ρ_k)` in module 1).
- Saved-front method: routes not on the saved baseline front are not reconsidered. It measures pick stability over the saved front, not a full re-search. The re-search table above removes this limit.
- Baseline rebuilt from the caches reproduces every saved front cost (< 1e-3) and every saved preset pick, else the script stops.
- Weights stay guesses until the AHP matrix (`ahp.py`) is filled in; this shows how much that matters, not that the weights are right.
