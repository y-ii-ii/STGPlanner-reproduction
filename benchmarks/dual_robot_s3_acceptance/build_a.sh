#!/bin/bash
set -e
source /opt/stgplanner/catkin_ws/devel/setup.bash
source /opt/stgplanner/dual_robot_s1_ws/devel/setup.bash
src=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s3_acceptance
mkdir -p /opt/stgplanner/dual_robot_s3_acceptance/bin
g++ -O3 -DNDEBUG -std=c++17 "$src/native_map_a.cpp" -o /opt/stgplanner/dual_robot_s3_acceptance/bin/s3a_native_map $(pkg-config --cflags --libs planner)
mkdir -p /opt/stgplanner/dual_robot_s3_acceptance_ws/src
test ! -e /opt/stgplanner/dual_robot_s3_acceptance_ws/src/path_execution
ln -s "$src/overlay_src/path_execution" /opt/stgplanner/dual_robot_s3_acceptance_ws/src/path_execution
cd /opt/stgplanner/dual_robot_s3_acceptance_ws
catkin config --extend /opt/stgplanner/dual_robot_s1_ws/devel --cmake-args -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3
catkin build path_execution --no-deps -j2 -p1 --no-status
chmod +x "$src"/scripts/*
