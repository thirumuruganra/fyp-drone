#!/usr/bin/env bash
# One Gazebo flight without GUI or QGroundControl (Plan E5): gz server + bare ArduCopter SITL (JSON) + runner + evaluator.
#
#   gazebo/headless_flight.sh <region_id> <mission_dir>      # run from Simulation/ inside WSL; world must be built
#
# Same SITL setup as launch_simulation.py (Iris defaults + sitl_overrides.parm, home = depot pad). The Gazebo world
# is calm, so use calm missions. Prints the evaluator line and the real-time factor (sim flight time / wall time).
set -euo pipefail

SIM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source <(tr -d '\r' < "$SIM_DIR/gazebo/env.sh")      # tr: tolerate a CRLF checkout (Windows git)
REGION="$1"
MISSION="$(cd "$2" && pwd)"
WORLD_DIR="$SIM_DIR/worlds/$REGION"
WORK="$(mktemp -d)"
HOME_ARG="$(python3 - "$MISSION" <<'PY'
import json, sys
m = json.load(open(sys.argv[1] + "/mission.json")); d = m["pads"]["depot"]
print(f"{d['lat']:.7f},{d['lon']:.7f},{m['h_home_amsl_m']:.3f},0")
PY
)"
DEFAULTS="$FYP_ARDUPILOT_DIR/Tools/autotest/default_params"
export GZ_SIM_RESOURCE_PATH="$WORLD_DIR/models:$WORLD_DIR:$GZ_SIM_RESOURCE_PATH"

gz sim -s -r -v2 "$WORLD_DIR/fyp_${REGION}.sdf" > "$WORK/gazebo.log" 2>&1 &
GZ=$!
trap 'kill $GZ ${SITL:-} 2>/dev/null || true' EXIT
(cd "$WORK" && exec "$FYP_ARDUPILOT_DIR/build/sitl/bin/arducopter" -w --model JSON --speedup 1 \
    --defaults "$DEFAULTS/copter.parm,$DEFAULTS/gazebo-iris.parm,$SIM_DIR/gazebo/sitl_overrides.parm" \
    --home "$HOME_ARG" --serial0 udpclient:127.0.0.1:14550 --serial1 tcp:5762 > "$WORK/ardupilot.log" 2>&1) &
SITL=$!
for _ in $(seq 60); do (echo > /dev/tcp/127.0.0.1/5762) 2>/dev/null && break; sleep 1; done

cd "$SIM_DIR"
python sitl_mission_runner.py "$MISSION" | tee "$WORK/runner.log" | grep -E "ABORT|BLOCKED|Flight ended"
RUN="$(sed -n 's/.*Run logs → //p' "$WORK/runner.log" | tail -1)"
python evaluate_gazebo_run.py "$RUN" --no-plots | grep "^\[Eval\] ${RUN##*/}"
python3 - "$RUN" <<'PY'
import json, sys
run = sys.argv[1]
m, man = json.load(open(run + "/metrics.json")), json.load(open(run + "/run_manifest.json"))
print(f"[Headless] RTF = {m['flight_time_s'] / man['flight_wall_s']:.2f} (sim {m['flight_time_s']} s / wall {man['flight_wall_s']:.0f} s), logs {run}")
PY
