# Outline (PaperOrchestra stage 1, done by hand)

The PaperOrchestra CLI needs a Gemini, OpenAI or Vertex key. None is configured, so its stages were
followed manually: outline, literature, section writing, simulated review, format check.
Two deliberate deviations: the manuscript is not anonymised, and limitations are stated openly.

**Claim.** One exact search per trip gives every efficient route. A small rule on four parcel tags then picks
one route, and the behaviour of that rule can be proved rather than only observed.

**Plots** (all from saved data by `scripts/make_figures.py`; no generated artwork):
maps, front_example, recall_time, reach, sensitivity.

**Sections**
1. Introduction: three costs, parcels differ, gap, contributions, what is not claimed.
2. Related work: drone delivery OR, swarm path planning, exact multi-objective search, choosing from a front.
3. Problem and cost model: lattice, three costs, risk score, data.
4. Method: Tier 1, Tier 2, four propositions, battery and weather checks.
5. Experiments: cases, methods, budgets, measures, timing protocol.
6. Results: exact vs swarm; what the tags select; reach and supported routes; is the front needed;
   sensitivity; reuse under wind; flight-stack and energy checks.
7. Discussion and limitations. 8. Conclusion. End matter required by the journal.

**Number sources:** `Sem_8/Evaluation_Report/tables/*.tex`, `data/selection_analysis.json`,
`Implementation/outputs/weight_sensitivity/`, Review I report (SITL, energy, input data).
