#!/bin/bash
set -eo pipefail
source /opt/stgplanner/catkin_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_scene4_validation
g++ -std=c++17 "$src/test_policy.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_policy" $(pkg-config --cflags --libs roscpp nav_msgs)
"$src/bin/test_policy"
g++ -std=c++17 "$src/test_grid.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_grid"
"$src/bin/test_grid"
g++ -std=c++17 "$src/test_remote.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_remote" $(pkg-config --cflags --libs roscpp nav_msgs sensor_msgs)
"$src/bin/test_remote"
python3 "$src/test_offline.py"

g++ -std=c++17 "$src/test_execution_grid.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_execution_grid"
"$src/bin/test_execution_grid"
python3 "$src/test_recovery.py"
