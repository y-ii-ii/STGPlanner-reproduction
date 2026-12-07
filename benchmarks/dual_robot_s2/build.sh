#!/bin/bash
set -e
source /opt/stgplanner/catkin_ws/devel/setup.bash
mkdir -p /opt/stgplanner/dual_robot_s2/bin
g++ -O3 -DNDEBUG -std=c++17 /mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s2/native_map.cpp -o /opt/stgplanner/dual_robot_s2/bin/s2_native_map $(pkg-config --cflags --libs planner)
chmod +x /mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s2/scripts/*
