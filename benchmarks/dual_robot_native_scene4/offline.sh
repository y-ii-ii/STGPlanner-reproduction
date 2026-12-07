#!/bin/bash
set -eo pipefail
source /opt/stgplanner/catkin_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_native_scene4
g++ -std=c++17 "$src/test_constraint.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_constraint" $(pkg-config --cflags --libs roscpp nav_msgs)
"$src/bin/test_constraint"
g++ -std=c++17 "$src/test_grid.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_grid"
"$src/bin/test_grid"
python3 "$src/test_offline.py"
