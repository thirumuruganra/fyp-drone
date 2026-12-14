# Medium vs full budget, Oct vs Dec map data

Real areas: oct_medium = `benchmarks_real` (MOPSO 10x50x100, OSM Oct 2026); dec_medium = `benchmarks_real_medium_dec` (10x50x100, OSM Dec 2026); dec_full = `benchmarks_real_full` (30x100x200, OSM Dec 2026). Same 72 cases, seeds, OD pairs, winds. Roads and DEM: Oct caches in all three.

- oct_medium -> dec_medium: map-data effect only (budget fixed).
- dec_medium -> dec_full: budget effect only (map data fixed).
- oct_medium -> dec_full mixes both. Case front sizes can shift with map data (anna_nagar restricted 31 -> 36), so per-area numbers move even at fixed budget.
- Main-case metrics = 54 cases (6 areas x 3 OD x 3 winds, 6 km box); scaling cases (far pair) excluded; runtime medians = main cases / their MOPSO runs.

## Real areas, overall

| scope | metric | oct_medium | dec_medium | dec_full |
|---|---|---|---|---|
| all | namoa_front_size_median | 22.5 | 28 | 28 |
| all | namoa_runtime_s_median | 0.2201 | 0.1936 | 0.1358 |
| all | mopso_run_hv_ratio_mean | 0.9952 | 0.9949 | 0.9977 |
| all | mopso_run_igd_plus_mean | 0.002611 | 0.002832 | 0.001318 |
| all | mopso_run_epsilon_add_mean | 0.01404 | 0.0148 | 0.009447 |
| all | mopso_run_reference_share_mean | 0.6289 | 0.6153 | 0.6903 |
| all | mopso_run_front_size_mean | 17.12 | 18.14 | 22.66 |
| all | mopso_run_runtime_s_median | 79.57 | 82.92 | 515.8 |
| all | mopso_pooled_hv_ratio_mean | 0.9985 | 0.9981 | 0.9991 |
| all | mopso_pooled_igd_plus_mean | 0.0008715 | 0.001022 | 0.0004446 |
| all | mopso_pooled_reference_share_mean | 0.7372 | 0.7238 | 0.8251 |
| all | tier2_non_extreme_share | 0.8519 | 0.8148 | 0.8148 |
| all | tier2_same_as_weighted_share | 0.662 | 0.6759 | 0.6759 |
| all | monotonicity_violations | 0 | 0 | 0 |
| all | wind_robustness_still_nondominated_mean | 0.4847 | 0.4864 | 0.4864 |

## Real areas, per area

| scope | metric | oct_medium | dec_medium | dec_full |
|---|---|---|---|---|
| thiruvanmiyur | namoa_front_size_median | 26 | 32 | 32 |
| thiruvanmiyur | mopso_run_hv_ratio_mean | 0.9989 | 0.9989 | 0.9992 |
| thiruvanmiyur | mopso_run_reference_share_mean | 0.5487 | 0.5706 | 0.6077 |
| thiruvanmiyur | mopso_pooled_hv_ratio_mean | 0.9996 | 0.9994 | 0.9996 |
| thiruvanmiyur | mopso_pooled_reference_share_mean | 0.6332 | 0.6305 | 0.6905 |
| t_nagar | namoa_front_size_median | 28 | 28 | 28 |
| t_nagar | mopso_run_hv_ratio_mean | 0.9938 | 0.9934 | 0.9981 |
| t_nagar | mopso_run_reference_share_mean | 0.6705 | 0.6712 | 0.7935 |
| t_nagar | mopso_pooled_hv_ratio_mean | 0.9978 | 0.9986 | 1 |
| t_nagar | mopso_pooled_reference_share_mean | 0.8152 | 0.8135 | 0.9708 |
| guindy | namoa_front_size_median | 8 | 8 | 8 |
| guindy | mopso_run_hv_ratio_mean | 0.9967 | 0.9966 | 0.9981 |
| guindy | mopso_run_reference_share_mean | 0.6412 | 0.6424 | 0.6818 |
| guindy | mopso_pooled_hv_ratio_mean | 0.9983 | 0.9984 | 0.9985 |
| guindy | mopso_pooled_reference_share_mean | 0.6962 | 0.6995 | 0.803 |
| anna_nagar | namoa_front_size_median | 12 | 12 | 12 |
| anna_nagar | mopso_run_hv_ratio_mean | 0.9996 | 0.999 | 0.9995 |
| anna_nagar | mopso_run_reference_share_mean | 0.8164 | 0.7087 | 0.7853 |
| anna_nagar | mopso_pooled_hv_ratio_mean | 0.9999 | 0.9997 | 0.9999 |
| anna_nagar | mopso_pooled_reference_share_mean | 0.9078 | 0.8272 | 0.9146 |
| velachery | namoa_front_size_median | 18 | 18 | 18 |
| velachery | mopso_run_hv_ratio_mean | 0.9839 | 0.983 | 0.9917 |
| velachery | mopso_run_reference_share_mean | 0.6326 | 0.6336 | 0.7069 |
| velachery | mopso_pooled_hv_ratio_mean | 0.9959 | 0.9933 | 0.9966 |
| velachery | mopso_pooled_reference_share_mean | 0.7534 | 0.778 | 0.8487 |
| sholinganallur | namoa_front_size_median | 41 | 41 | 41 |
| sholinganallur | mopso_run_hv_ratio_mean | 0.9985 | 0.9985 | 0.9994 |
| sholinganallur | mopso_run_reference_share_mean | 0.4641 | 0.4656 | 0.5666 |
| sholinganallur | mopso_pooled_hv_ratio_mean | 0.9996 | 0.9995 | 0.9999 |
| sholinganallur | mopso_pooled_reference_share_mean | 0.6171 | 0.5943 | 0.7232 |

## Checks (NAMOA* reference quality)

| run | cases | NAMOA* truncated | MOPSO run rows | NAMOA* min HV ratio | max IGD | max IGD+ | max I_eps+ | cases not ideal |
|---|---|---|---|---|---|---|---|---|
| benchmarks_real | 72 | 0 | 720 | 1 | 0 | 0 | 0 | 0 |
| benchmarks_real_medium_dec | 72 | 0 | 720 | 1 | 0 | 0 | 0 | 0 |
| benchmarks_real_full | 72 | 0 | 2160 | 1 | 0 | 0 | 0 | 0 |

## Synthetic (S1/S2/S3 x 3 densities), mean over 9 scenarios

medium = `benchmarks_medium` (10x50x100); full = `benchmarks_full` (30x100x200); full_oct = older `benchmarks` (same settings as full, Oct 2026 run, kept for reference).

| scenario | metric | medium | full | full_oct |
|---|---|---|---|---|
| mean | namoa_front_size | 6.333 | 6.333 | 6.333 |
| mean | namoa_runtime_s | 0.03572 | 0.03502 | 0.05324 |
| mean | mopso_run_hv_ratio_mean | 0.9953 | 0.9958 | 0.9958 |
| mean | mopso_run_igd_plus_mean | 0.001182 | 0.0009586 | 0.0009586 |
| mean | mopso_run_epsilon_add_mean | 0.005981 | 0.004935 | 0.004935 |
| mean | mopso_run_reference_share_mean | 0.8447 | 0.8619 | 0.8619 |
| mean | mopso_run_front_size_mean | 5.6 | 5.944 | 5.944 |
| mean | mopso_run_runtime_s_mean | 20.36 | 155.1 | 199.7 |
| mean | mopso_pooled_hv_ratio | 0.9954 | 0.998 | 0.998 |
| mean | mopso_pooled_reference_share | 0.8664 | 0.8889 | 0.8889 |
