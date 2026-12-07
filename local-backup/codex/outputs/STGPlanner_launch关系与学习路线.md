# STGPlanner launch 关系与学习路线

这份路线从本机原版单 Jackal 的启动脚本出发，随后对照四算法评测和成功双车 Old dual02。所有入口均用于阅读源码。

## 1. 先看谁启动谁

[Start-STGPlanner.ps1](../../Start-STGPlanner.ps1) 在 WSL 中调用 [scripts/run.sh](../../scripts/run.sh)。从 `run.sh` 第 90 行往下看，能看到三次独立的 `roslaunch`。

1. 启动 **sim_env.launch**，待 Gazebo 物理服务可用后请求解除暂停，再等到雷达点云。
2. 启动 **robot_move.launch**，等到 `/base_link/odometry`。
3. 启动 **explorer.launch**，接上探索调度、规划和统计。

下面的树里，`include` 是 launch 文件加载另一个 launch，`node` 是 launch 启动一个运行节点。同级 launch 之间的数据联系要另看话题与 Action。

```text
Start-STGPlanner.ps1
└─ scripts/run.sh
   ├─ ① sim_env.launch
   │  └─ include jackal_world.launch
   │     ├─ include empty_world.launch      启动 Gazebo，加载传入的 Scene4.world
   │     ├─ include description.launch      生成 Jackal 的 robot_description
   │     ├─ include control.launch          加载底盘控制器与 twist_mux
   │     ├─ include teleop.launch           遥控入口，摇杆分支由参数控制
   │     ├─ node urdf_spawner               按 x/y/z 生成一台 Jackal
   │     └─ node robot_state_publisher
   ├─ ② robot_move.launch
   │  ├─ node slam_sim_output              点云与真值里程计同步、配准
   │  ├─ node 两个静态 TF 发布器             world → map，sensor → base_link
   │  ├─ node sensor_odom_to_world         生成雷达和车体的世界系里程计
   │  ├─ include path_execution.launch     启动 path_execution_node
   │  ├─ include terrain_analysis.launch   启动 terrainAnalysis
   │  └─ include local_planner.launch      启动 localPlanner 与 pathFollower
   └─ ③ explorer.launch
      ├─ include planner.launch            启动 topo_planner_node，按配置启动 RViz
      │  └─ rosparam 加载 topo_planner_Scene4.yaml
      ├─ node explorer_node               管理请求规划、执行路径和停止
      └─ include visualization_tools.launch
         ├─ node exploration_data         记录里程计、规划耗时、覆盖等
         └─ node realTimePlot.py            由 plot 参数控制
```

原版 `robot_move.launch` 中的 `traversability_analysis_3d.launch` include 在 XML 注释里。原版局部避障使用的是 `terrain_analysis.launch` 启动的地形分析。可视化分支里，`rviz` 和 `plot` 控制各自的显示节点，`exploration_data` 节点照常启动。

## 2. 把启动树和数据流分开读

| 在文件里看到 | 读法 | 项目里的例子 |
|---|---|---|
| `<include file="...">` | 进入另一个 launch，看它接收什么参数 | `explorer.launch` 把 `topo_planner_Scene4.yaml` 传给 `planner.launch` |
| `<arg>`、`$(arg ...)` | 启动时传参、取值 | `world=Scene4` 在仿真分支选场景，在探索分支选同名 YAML |
| `<node pkg="..." type="..." name="...">` | 在包里找对应可执行程序。C++ 程序可用包内 `CMakeLists.txt` 的 `add_executable` 找到入口 | `planner` 包的 `topo_planner_node` |
| `<param>`、`<rosparam>` | 给运行节点设置参数，或者加载整份 YAML | 规划节点加载 Scene4 参数 |
| `<remap from="..." to="...">` | 把节点代码里的接口名接到实际名字。去找另一端的发布者、订阅者或 Action 客户端、服务端 | `/vehicle_execute` 接到 `/path_execution_node/vehicle_execute` |
| `if`、`unless`、`<!-- ... -->` | 判断这段配置在当前参数下是否启用 | RViz、实时绘图、被注释的三维通行性分析 |

比如 `explorer.launch` 没有 include `path_execution.launch`。两者的运行联系是 `explorer_node` 向 `path_execution_node` 提交执行 Action。读到这种关系时，接线靠的是 remap 后的接口名。

## 3. 按这个顺序在 VS Code 阅读

1. **先从 [run.sh](../../scripts/run.sh) 第 90 行确认三个入口。** 用一次全局搜索找 `start_launch`，分清脚本先后启动的三个分支和 launch 内部 include 的子文件。
2. **读 [sim_env.launch](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/launch/sim_env.launch) → [jackal_world.launch](../../catkin_ws/src/STGPlanner/3rdparty/jackal/jackal_gazebo/launch/jackal_world.launch)。** 只追两项：`world_name` 最后交给谁，以及 `x/y/z` 最后在哪个 `spawn_model` 节点使用。想追底盘速度，再读 [control.launch](../../catkin_ws/src/STGPlanner/3rdparty/jackal/jackal_control/launch/control.launch)。
3. **读 [robot_move.launch](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/launch/robot_move.launch) 的上半段。** 追 `/jackal/velodyne/velodyne_points` 和仿真真值里程计，经 `slam_sim_output` 得到 `/registered_point_cloud`、`/laser_odom_init`。再追到 `sensor_odom_to_world`，分清给建图用的 `/sensor_to_world/odometry` 和给执行用的 `/base_link/odometry`。
4. **读 [explorer.launch](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/launch/explorer.launch) → [planner.launch](../../catkin_ws/src/STGPlanner/stgp_planner/planner/launch/planner.launch)。** 这是接在前两次学习之后的重点。先追 `world` 怎么变成 [topo_planner_Scene4.yaml](../../catkin_ws/src/STGPlanner/stgp_planner/planner/resource/topo_planner_Scene4.yaml)，再在 [explorer.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/src/explorer.cpp) 找 `callForPlanner` 和 `followThePath`，对应「请求规划」与「提交路径」两次 Action 调用。
5. **回到运动子文件，把路径追到车轮。** 在 [path_execution.launch](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/path_execution/launch/path_execution.launch) 看执行器接收的车体里程计；在 [terrain_analysis.launch](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/cmu_planner/terrain_analysis/launch/terrain_analysis.launch) 看局部地形的输入；在 [local_planner.launch](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/cmu_planner/local_planner/launch/local_planner.launch) 找前视点 remap。最后到 [pathFollower.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/cmu_planner/local_planner/src/pathFollower.cpp) 搜 `cmd_vel`，回到 Jackal 的 `control.launch` 找速度的接收方。
6. **最后补看 [visualization_tools.launch](../../catkin_ws/src/STGPlanner/stgp_planner/visualization_tools/launch/visualization_tools.launch)。** 挑一条输入，如 `iteration_time`，追它从规划节点到统计节点。读到这里再转向评测和多车。

最短的闭环自查顺序：

```text
Gazebo 点云和里程计 → STG 更新地图
Explorer 请求规划 → STG 选目标并返回分段路径
→ Explorer 提交路径
→ PathExecution 取前视点
→ localPlanner 用本地地形选路径
→ pathFollower 发 /cmd_vel
→ Jackal 控制器让车移动
```

## 4. 主线读完后，怎样对照另外两套配置

| 版本 | 从哪里开始 | 重点比较什么 |
|---|---|---|
| **四算法评测** | [benchmark_trial.py](../../benchmarks/benchmark_trial.py) | 仿真仍从 `sim_env.launch` 启动。运动层用 [benchmarks/config/movement.launch](../../benchmarks/config/movement.launch)，其中的地形入口是 [terrain_static.launch](../../benchmarks/config/terrain_static.launch)。随后由评测脚本选择 `stgp.launch`、`tare.launch`、`fael.launch` 或 `gbp2.launch`，并另外启动覆盖评分器。评测版 STG 入口见 [stgp.launch](../../benchmarks/config/stgp.launch)。 |
| **成功双车 Old dual02** | [冻结 run.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/run.py) | [simulation.launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/simulation.launch) 在同一个 world 生成两车，[stack.launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/stack.launch) 为每台车接入感知、执行与原生规划器，[mapping.launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/mapping.launch) 启动每车独立评分器。逐车调度、任务归属和让行在 Python 与原生 C++ 中实现。 |

对照双车时，优先在 `stack.launch` 搜 `robot_1`、`robot_2`、`remote_point_cloud` 和 `raw_cmd_vel`。这四个词分别定位两套独立栈、远端观测入口和速度安全接点。完整的代码对应见 [STGPlanner 源码导读](STGPlanner源码导读_从单车到双车.md)。
