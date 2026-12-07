#!/bin/bash
set -e -o pipefail

work=/mnt/d/STGPlanner/codex/work/scene4_rviz_archive
source /opt/ros/noetic/setup.bash
export ROS_MASTER_URI=http://127.0.0.1:11419 ROS_HOSTNAME=127.0.0.1
export ROS_HOME="$work/ros" LIBGL_ALWAYS_SOFTWARE=1 QT_X11_NO_MITSHM=1
export QT_SCALE_FACTOR=1

python3 - <<'PY'
import json
import socket
from pathlib import Path

lock = json.loads(Path('/mnt/d/STGPlanner/codex/SIMULATION_LOCK.json').read_text())
if lock['state'] != 'idle' or lock['runtime_active']:
    raise SystemExit('The project runtime is active.')
for port in (11311, 11312, 11345, 11419):
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise SystemExit(f'Port {port} is already in use.')
PY
if pgrep -x 'gzserver|gzclient|roscore|rosmaster' >/dev/null; then
    echo 'Another ROS or Gazebo process is already active.' >&2
    exit 1
fi

roscore -p 11419 > "$work/roscore.log" 2>&1 &
master_pid=$!
cleanup() {
    kill -INT "$master_pid" 2>/dev/null || true
    wait "$master_pid" || true
}
trap cleanup EXIT
for attempt in {1..35}; do
    if rosparam list >/dev/null 2>&1; then break; fi
    if ! kill -0 "$master_pid" 2>/dev/null; then exit 1; fi
    sleep 0.25
done
rosparam list >/dev/null

if [[ "$#" -eq 0 ]]; then
    set -- formal_stgp_01 formal_tare_01 repair_formal_fael_01 repair_formal_gbp2_09
fi
for trial in "$@"; do
    timeout --kill-after=4s 36s python3 -u "$work/render_trial.py" "$trial" 2>&1 | tee "$work/$trial.log"
done
