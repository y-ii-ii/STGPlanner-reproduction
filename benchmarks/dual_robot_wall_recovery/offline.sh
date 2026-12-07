#!/bin/bash
set -eo pipefail
source /opt/stgplanner/catkin_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_wall_recovery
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

g++ -std=c++17 "$src/test_region_route.cpp" -I "$src/overlay_src/planner/include" -o "$src/bin/test_region_route"
"$src/bin/test_region_route"
python3 "$src/test_regions.py"

python3 "$src/test_leader_support.py"

python3 "$src/test_free_memory.py"

python3 "$src/test_acceptance.py"

python3 "$src/test_static_guard.py"

python3 "$src/test_runtime_repair.py"

python3 "$src/test_native_preference.py"

python3 "$src/test_wall_recovery.py"
