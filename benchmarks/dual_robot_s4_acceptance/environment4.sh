#!/bin/bash
set -e
source /opt/stgplanner/catkin_ws/devel/setup.bash
source /opt/stgplanner/dual_robot_s1_ws/devel/setup.bash
source /opt/stgplanner/dual_robot_s3_acceptance_ws/devel/setup.bash
export ROS_PACKAGE_PATH=/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s4_acceptance:/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s3_acceptance:/mnt/d/STGPlanner/codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s2:$ROS_PACKAGE_PATH
export ROS_MASTER_URI=http://localhost:11311 ROS_HOSTNAME=localhost GAZEBO_IP=127.0.0.1 GAZEBO_MASTER_URI=http://127.0.0.1:11345
export GAZEBO_MODEL_PATH=/mnt/d/STGPlanner/models GAZEBO_MODEL_DATABASE_URI=file:///mnt/d/STGPlanner/models/
export PYTHONUNBUFFERED=1 QT_X11_NO_MITSHM=1 DISABLE_ROS1_EOL_WARNINGS=1 LIBGL_ALWAYS_SOFTWARE=1 MPLBACKEND=Agg
export ROS_HOME=/mnt/d/STGPlanner/codex/work/dual_robot_s4_acceptance_20261029/ros_home
exec "$@"
