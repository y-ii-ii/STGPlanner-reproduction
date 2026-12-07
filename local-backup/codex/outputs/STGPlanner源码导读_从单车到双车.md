# STGPlanner 源码导读｜从单车到双车

原版部分对应本项目最初的 Scene4 单 Jackal 主线，双车部分取自 Old dual02 实际运行的冻结副本。原版主仓库的 `stgp_planner` 与单车基线标签在这部分没有差异。本页用于离线阅读，历史脚本和 launch 作为源码入口阅读。 [原版锚点](scene4_success_restore_20261105/original_anchor.json) · [成功配置选择清单](../ACTIVE_SCENE4_BASELINES.json)

## 1. 原版单车

```mermaid
flowchart TD
    A["sim_env.launch 启动一台 Jackal"] --> B["雷达点云与仿真位姿"]
    B --> C["Ufomap 插入射线"]
    C --> D["GlobalTopoManager 更新通行栅格、骨架和拓扑"]
    X["Explorer 请求规划"] --> E["TopoPlanner Action"]
    D --> E
    E --> F["HeriGraphCoverPlanner 选择分支、前沿或回溯目标"]
    F --> G["栅格求路、简化并返回分段路径"]
    G --> X2["Explorer 提交路径执行 Action"]
    X2 --> H["PathExecution 发布前视目标"]
    H --> I["FALCO localPlanner 局部避障"]
    I --> J["pathFollower 输出 cmd_vel"]
    B --> I
    J -->|"车辆移动，获得新观测"| B
```

| 模块 | 在 VS Code 搜索的函数或配置 | 数据怎么走 |
|---|---|---|
| 启动和 ROS 接线 | [sim_env.launch](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/launch/sim_env.launch) 中的 `jackal_world.launch`；[explorer.launch](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/launch/explorer.launch) 中的 `remap` | Scene4 与单台 Jackal 启动。Explorer 的规划和执行 Action 映射到规划节点和路径执行节点。 |
| 探索调度 | [explorer.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/exploration_manager/src/explorer.cpp) 中的 `callForPlanner`、`followThePath` | 原版 Explorer 负责请求路径、提交路径和判断何时继续规划。先看主循环调用位置，再看这两个函数。 |
| 占据建图 | [ufomap.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/planner/src/perception/ufomap.cpp) 中的 `pointCloudOdomCallback` | 配对本机点云和传感器位姿，把点云变换到世界坐标，以本机传感器位置为原点向 UFOMap 插入射线。 |
| 地图到骨架 | [global_topo_manager.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/planner/src/perception/global_topo_manager.cpp) 中的 `updateGridMap`、`updateSkeleton`、`updateTopo` | 三维占据状态转成二维通行状态，进一步维护骨架、分叉和分支。 |
| 目标与几何路径 | [topo_planner.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/planner/src/topo_planner/topo_planner.cpp) 中的 `plannerCallback`；[heri_graph_cover_planner.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp) 中的 `Initialize`、`planning`、`heri_topo_planning`、`MYgetPathInGridMap2D` | 入口从地图更新和高层选目标走到栅格求路。看当前分支怎么继续、何时找历史分支、何时回退到 UFO 前沿引导。最后返回分段路径。 |
| 执行和底盘 | [path_execution.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/path_execution/src/path_execution.cpp) 中的 `executeCallback` 和 `look_ahead_goal_pub_.publish`；[localPlanner.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/cmu_planner/local_planner/src/localPlanner.cpp) 中的 `pubPath`；[pathFollower.cpp](../../catkin_ws/src/STGPlanner/stgp_planner/robot_move/cmu_planner/local_planner/src/pathFollower.cpp) 中的 `pubSpeed` | 分段路径变成前视点，本车点云和地形用于避障，跟踪器把局部路径转为线速度、角速度。 |

## 2. 双车增加了什么

```mermaid
flowchart TD
    P["prepare.py 隔离两台车的话题、TF、Action 和输出"] --> R1["车 1 本地 STG"]
    P --> R2["车 2 本地 STG"]
    C1["车 1 点云和传感器位姿"] --> R1
    C1 -->|"作为远端观测"| R2
    C2["车 2 点云和传感器位姿"] --> R2
    C2 -->|"作为远端观测"| R1
    R1 -->|"候选和可达代价"| A["中央竞标 core.py"]
    R2 -->|"候选和可达代价"| A
    A -->|"任务归属偏好"| R1
    A -->|"任务归属偏好"| R2
    R1 -->|"本车路径和候选速度"| G["traffic.py 会车准入"]
    R2 -->|"本车路径和候选速度"| G
    G --> V["各车最终 cmd_vel"]
    G -->|"交通等待等执行反馈"| R1
    G -->|"交通等待等执行反馈"| R2
    C1 --> S["独立来源计分，取覆盖并集"]
    C2 --> S
```

| 改造板块 | 对照原版的位置 | 双车如何处理 |
|---|---|---|
| **新增逐车隔离和监督** | 原版 launch 只接一台车，Explorer 驱动一组 Action。 | [prepare.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/prepare.py) 的 `prepare` 固化逐车模型、命名空间和 remap。[run.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/run.py) 的 `driver` 逐车调用原生规划和执行 Action。先读 [冻结 stack.launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/stack.launch) 看真实话题。 |
| **新增远端观测入口** | 单车已有 `Ufomap::pointCloudOdomCallback`。 | 在 [run.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/run.py) 看 `cloud_cb` 和时间配对；再看 [native_map_exchange.cpp](scene4_success_restore_20261105/frozen_success/dual02/implementation/overlay_src/planner/src/perception/native_map_exchange.cpp) 的 `remotePointCloudOdomCallback`。以远端传感器位置为射线原点插入本地 UFOMap，本车位姿由自身里程计维护。各车用更新后的地图维护各自拓扑。 |
| **新增候选导出和中央分工** | 单车由 STG 内部直接选择前沿。 | [native_team_hooks.cpp](scene4_success_restore_20261105/frozen_success/dual02/implementation/overlay_src/planner/src/heri_graph_cover_planner/native_team_hooks.cpp) 的 `publishNativeCatalog` 将前沿汇入 4 m 任务格，用已知可通行栅格算出价。[core.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/core.py) 的 `assignment` 先分不同任务种子，再分其余任务格。`run.py` 将结果发到 `/team/native_ownership`。 |
| **修改原生分支和前沿选择** | 原 `Initialize` 决定当前分支是否还能继续。 | 对比 [双车版 HeriGraphCoverPlanner](scene4_success_restore_20261105/frozen_success/dual02/implementation/overlay_src/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp) 的 `Initialize` 与原版，再进入 `preferNativeBranch`。原生选择优先考虑本车归属，保留未完成的历史分支，必要时回退到原生探索。中央归属是偏好，实际路径由各车生成。 |
| **新增终点检查、会车和反馈** | 原版的跟踪器直接发速度，路径由原生执行 Action 跟随。 | 双车将候选速度重映射到 `s3/raw_cmd_vel`。[traffic.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/traffic.py) 的 `TrafficController.select` 在最终速度发布前判断同时通行、让行或停车重规划。[progress.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/progress.py) 监测剩余路径长度。[execution_repair.cpp](scene4_success_restore_20261105/frozen_success/dual02/implementation/overlay_src/planner/src/heri_graph_cover_planner/execution_repair.cpp) 的 `repairExecutionPath` 检查路径终点，`executionFeedback` 接收外层反馈并暂缓相应前沿。 |
| **新增团队计分** | 单车只统计自己的覆盖。 | [冻结 mapping.launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/mapping.launch) 启动每车独立评分器。两车只用各自的观测计分，[core.py](scene4_success_restore_20261105/frozen_success/dual02/implementation/core.py) 的 `score_sets` 对 0.4 m 评分格取并集，`run.py` 记录首次达到 95% 的时刻。 |

## 3. 在编辑器里跟一遍具体改动

1. **从规划回调读起。** 在原版 `TopoPlanner::plannerCallback` 找地图更新、原生规划、路径返回。再到 [双车版规划回调](scene4_success_restore_20261105/frozen_success/dual02/implementation/overlay_src/planner/src/topo_planner/topo_planner.cpp)，找 `publishNativeCatalog` 和 `repairExecutionPath`。这两处分别把候选送出和把终点检查接入。
2. **跟一次分工往返。** 从 `publishNativeCatalog` 追到 `run.py` 的订阅和 `assignment`，再从 `/team/native_ownership` 回到 `preferNativeBranch`。例如两台车都能走到左右两个走廊时，中央可以先给两台车选不同任务；每台再在自己的图上求实际路径。
3. **从底盘反查会车。** 在原版 `pathFollower.cpp` 找 `/cmd_vel`，到冻结 `stack.launch` 找 `s3/raw_cmd_vel`，最后到 `run.py` 找 `traffic_controller.select` 和最终速度发布。这能直接看到车间安全接入的位置。
4. **要扩到第三台车时，先标出双车假设。** `prepare.py` 固定两台车和对端 remap；`initializeNativeMapExchange` 只维护一个远端来源；`assignment` 枚举各车候选的组合；`TrafficController.select` 按两车切换优先权。三车以上需要分别设计多来源同步、任务匹配和多方通行冲突处理。

[原版至双车完整代码对照](scene4_success_restore_20261105/code_before_after.html) · [双车方法说明](STGPlanner双车协同探索方法说明_成功版本.md) · [Old dual02 原始结果](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/result.json)
