#!/bin/bash
set -eo pipefail
source /opt/stgplanner/catkin_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_native_scene4
mkdir -p "$src/bin"
g++ -O3 -DNDEBUG -std=c++17 "$src/score.cpp" -o "$src/bin/team_score" $(pkg-config --cflags --libs planner)
chmod +x "$src/bin/team_score"
