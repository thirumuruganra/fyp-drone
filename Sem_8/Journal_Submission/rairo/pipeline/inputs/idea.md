# Payload-based route choice on exact Pareto fronts for delivery drones

## Problem Statement
A delivery drone flies between fixed points over a city. Length, energy and risk conflict. The best compromise depends
on the parcel (fragile, heavy, urgent), which changes at every flight. The usual practice fixes weights by hand, or
approximates the front with a swarm or evolutionary method and leaves the final choice open.

## Core Hypothesis
Split the work. Stage 1 computes the exact set of efficient routes on a city lattice. Stage 2 maps four payload tags to
weights by a closed formula and picks one route. Hypothesis: on lattices of city size stage 1 is cheap enough to repeat
at each weather update, so an approximate front is not needed; and missing routes
hardly change the decision. Tested and refined: an old front hurts because its cost ranges are out of date, not because
routes are missing.

## Proposed method
- Three-objective shortest path on a directed 8-neighbour lattice; costs length, energy with wind, risk exposure.
- NAMOA*, EMOA*, LTMOA*, T-MDA with the ideal-point heuristic.
- Tag weights proportional to 3U, 2W, 2F (distance, energy, risk), sharpened by exponent 1.07 if priority >= 4.
- Selection by weighted sum of normalised costs; battery filter optional.
- Propositions: (1) the weighted-sum pick equals one scalar shortest path; (2) raising a tag never worsens its own
  objective, also with the battery filter; (3) same for weighted Chebyshev with a fixed tie order; (4) loss of a pick made
  on an incomplete or outdated front is at most eps + 2 delta.

## Contribution
Decision-level evaluation: compare fronts by the loss of the route finally chosen, over all tags, not by front quality only.
