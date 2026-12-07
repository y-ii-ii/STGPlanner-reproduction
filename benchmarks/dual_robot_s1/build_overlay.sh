#!/bin/bash
set -eo pipefail
source /opt/stgplanner/catkin_ws/devel/setup.bash
python3 - <<'PY'
from pathlib import Path
root=Path('/opt/stgplanner/dual_robot_s1_ws')
src=root/'src'
src.mkdir(parents=True,exist_ok=True)
base=Path('/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/stgp_planner/robot_move/cmu_planner')
for name in ['local_planner','terrain_analysis']:
    path=src/name
    if not path.exists():path.symlink_to(base/name,target_is_directory=True)
    assert path.resolve()==(base/name).resolve()
PY
cd /opt/stgplanner/dual_robot_s1_ws
catkin config --extend /opt/stgplanner/catkin_ws/devel --cmake-args -DCMAKE_BUILD_TYPE=Release
catkin build local_planner terrain_analysis --no-deps -j2 --no-status
