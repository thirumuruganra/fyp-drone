"""Turn check_s3.log (first-pass S3 recheck) into dashboard rows."""
import json, re, sys
from pathlib import Path

here = Path(__file__).parent
log = (here / "check_s3.log").read_text()
namoa = int(re.search(r"NAMOA\* routes (\d+)", log).group(1))
rows = [{"run": "NAMOA* (exact)", "budget": "exhaustive", "routes": namoa, "pareto_optimal": namoa,
         "namoa_beaten": 0, "seconds": float(re.search(r"routes \d+ in ([\d.]+)s", log).group(1))}]
for m in re.finditer(r"MOPSO (\d+)x(\d+)x(\d+) arch (\d+): .*?pooled ND (\d+), on NAMOA\* front (\d+), "
                     r"NAMOA\* pts beaten (\d+), (\d+)s", log):
    sw, it, reps, arch, nd, on, beat, sec = m.groups()
    rows.append({"run": f"MOPSO {sw}x{it}, {reps} run{'s' if reps != '1' else ''}, archive {arch}",
                 "budget": f"{int(sw) * int(it) * int(reps)} particle moves", "routes": int(nd),
                 "pareto_optimal": int(on), "namoa_beaten": int(beat), "seconds": float(sec)})
assert len(rows) == 5, rows
checks = {k: re.search(p, log).group(1) for k, p in {
    "cost_mismatch": r"cost mismatch (\d+)", "simple": r"simple paths (\d+)/", "dominated_pairs": r"dominated pairs (\d+)",
    "distinct_2dp": r"@ 2 dp: (\d+)", "ws_supported": r"weighted-sum optima: (\d+)"}.items()}
meta = [{"label": "make_s3_json.py", "value": Path(__file__).read_text(), "type": "code", "lang": "python"},
        {"label": "check_s3.py", "value": (here / "check_s3.py").read_text(), "type": "code", "lang": "python"},
        {"label": "Input", "value": "check_s3.log; graph S3_500_dense seed 303, code at commit e0c3f28"},
        {"label": "NAMOA* route checks", "value": f"cost mismatches {checks['cost_mismatch']}, simple paths {checks['simple']}/{namoa}, "
                  f"dominated pairs {checks['dominated_pairs']}, distinct cost vectors at 2 dp {checks['distinct_2dp']}, "
                  f"weighted-sum optima found {checks['ws_supported']}, all on the NAMOA* front"}]
Path(sys.argv[1]).write_text(json.dumps({"rows": rows, "meta": meta}, indent=1))
print(json.dumps(rows, indent=1))
