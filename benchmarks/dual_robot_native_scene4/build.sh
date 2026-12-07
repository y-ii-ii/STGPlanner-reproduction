#!/bin/bash
set -eo pipefail
source /opt/stgplanner/dual_robot_s3_acceptance_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_native_scene4
ws=/opt/stgplanner/dual_robot_native_scene4_ws
mkdir -p "$ws/src"
if [ ! -e "$ws/src/planner" ]; then cp -a "$src/overlay_src/planner" "$ws/src/planner"; else cp -a "$src/overlay_src/planner/." "$ws/src/planner/"; fi
cd "$ws"
catkin config --extend /opt/stgplanner/dual_robot_s3_acceptance_ws/devel --cmake-args -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3
catkin build planner --no-deps -j2 -p1 --no-status
