# STGPlanner 原版源码入门路线

把 STGPlanner 当作一辆第一次进入陌生楼层的小车。它要反复回答三个问题。**我看到了什么？接下来探索哪里？车要怎么开过去？** 先追完一轮，再按模块回头学习算法。

本文使用作者公开提交 `59b41451f7b80ba09a9bcbaf44b58141cd6f9de8`。本地独立副本的 491 个文件已与该提交逐文件校验。在 VS Code 选择「文件 → 打开文件夹」，打开原版目录即可在作者源码中搜索。 [原版目录](D:/STGPlanner/codex/work/STGPlanner_upstream_59b4145) · [作者 README](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/README.md) · [公开提交](https://github.com/Haochen-Niu/STGPlanner/commit/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8)

## 第一遍先追一轮「要路 → 给路 → 走路」

1. 从 [explorer.launch](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/launch/explorer.launch#L4) 开始。找 `<include>` 和 `<node>`，看看它怎样启动 `explorer_node` 和 `topo_planner_node`。再看 `/topo_planner` 的 `remap`，它把客户端使用的名字接到实际服务端。
2. 打开 [Explorer 主循环](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/src/explorer.cpp#L60)，只圈出 `callForPlanner` 和 `followThePath`。前者向规划器要路径，后者把拿到的 `path_segments` 发给执行器。
3. 打开 [TopoPlanner::plannerCallback](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/topo_planner/topo_planner.cpp#L65)，只找 `updateTopo()`、`Initialize()` 和 `planning()` 三个调用，最后找到 `result.paths`。这里可以看到规划器怎样更新图、做探索决策、把路径装进结果。
4. 打开 [PathExecution::executeCallback](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/robot_move/path_execution/src/path_execution.cpp#L257)，确认它的输入是什么，再搜 `look_ahead_goal_pub_.publish`。你现在就能说清楚规划结果怎样交给车。

第一遍读到能画出这条链就可以。下面的传感器和控制两端会在后面补齐。

```mermaid
flowchart TD
    A[激光雷达和位姿] --> B[UFOMap 占据地图]
    B --> C[二维栅格和骨架]
    C --> D[骨架拓扑图]
    D --> E[选择分支和探索目标]
    E --> F[栅格求路和路径分段]
    F --> G[前视目标和局部避障]
    G --> H[速度指令和底盘]
    H -->|车辆开始移动并获得新观测| A
```

## 第二遍按顺序读代码和算法

| 顺序 | 先理解什么 | 源码和自查问题 |
|---|---|---|
| 1. ROS 启动 | `launch` 负责启动节点与连接名字。Topic 是持续传数据的通道，Action 用于提交任务并接收结果，回调是收到数据或事件后运行的函数。 | 依次读三份启动文件。[sim_env.launch](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/launch/sim_env.launch) 启动 Gazebo 和 Jackal，[explorer.launch](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/launch/explorer.launch) 启动探索与规划，[robot_move.launch](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/launch/robot_move.launch) 启动传感器转换与运动模块。 `world:=Scene4` 怎样走到 [Scene4 规划参数](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/resource/topo_planner_Scene4.yaml)？ |
| 2. 管理探索任务 | 看 Explorer 在什么情况下要新路径，拿到路径后如何发送。Action 文件里两条 `---` 分出目标、结果和反馈。 | 从 [explorer_node.cpp 的 main](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/src/explorer_node.cpp#L6) 进入 [Explorer 的 while 循环](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/exploration_manager/src/explorer.cpp#L60)。对照 [ExplorerPlanner.action](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/control_planner_interface/action/ExplorerPlanner.action) 和 [VehicleExecute.action](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/control_planner_interface/action/VehicleExecute.action)，沿 [请求规划](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/control_planner_interface/src/control_planner_interface.cpp#L77)、[发送执行目标](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/control_planner_interface/src/pci_vehicle.cpp#L44) 各追一次。自查问题哪个 Action 的目标里带路径？ |
| 3. 点云到地图 | 点云是一批激光测距点，位姿提供车或传感器的位置与朝向。占据栅格记录空闲、占据和未知。前沿在空闲与未知交界附近。 | 先读 [Ufomap::pointCloudOdomCallback](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/ufomap.cpp#L188) 看点云如何写入 UFOMap，再读 [GlobalTopoManager::updateGridMap](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L159) 看变化体素如何更新拓扑所用的二维栅格。原版仿真接进来的里程计是哪条话题？回到 `robot_move.launch` 看。 |
| 4. 地图到骨架和图 | 在纸上画 T 形走廊并描出中心线。骨架表达可通行区域的连接形状。读论文图 2，理解细化如何从边界逐层向内推进，`wavefront` 记录推进层数。再把端点、连接点、分叉和汇合画成图。 | 看 [updateSkeleton](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L243) 与 [incrementalThinning](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L588) 的输入输出，再看 [updateTopo](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L265) 和 [updateNodesRecursion](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L367) 如何沿骨架扩展节点。一条无分叉的直走廊与一个 T 字路口，在图里有什么区别？ |
| 5. 图到探索目标 | 在论文图 3 上标出以下步骤。继续当前分支、切换分支、回溯、用边界前沿继续探索、规划并移动、结束。 | 先读 [HeriGraphCoverPlanner::Initialize](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp#L124)，标出 `frontierClassify`、`updateCurrentExploreBranch`、`localFrontierRelocate` 和 `is_frontier_guiding_`。当前分支仍有前沿时走哪条分支？其他候选存在哪里？ |
| 6. 目标到路径 | 先手推一次 A*。在格子图里，用「已走代价 + 到目标的估计代价」给候选格排序，并记下各格从哪一格抵达。再把折线路径中可以直连的部分合并。 | 看 [planning 的两条路径](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp#L301)，其中拓扑求路走 `heri_topo_planning`，前沿引导走 `two_opt_solve_planning`。沿 [栅格 A*](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L1243) 找 `dist`、`estimation` 和 `backpointers`，接着看 [路径直线化](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L1357)。读到后备分支时再理解 2-opt 如何尝试反转路线的一段来改进访问顺序。 |
| 7. 路径到车轮 | 计划路径由许多点组成。执行器选前方一个短期目标，局部规划器结合障碍选择附近可走的路径，跟踪器输出线速度和角速度。 | 从 [发布前视目标](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/robot_move/path_execution/src/path_execution.cpp#L437) 追到 [local_planner.launch 的话题改名](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/robot_move/cmu_planner/local_planner/launch/local_planner.launch#L20)，再到 [localPlanner 发布 /path](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/robot_move/cmu_planner/local_planner/src/localPlanner.cpp#L574) 和 [pathFollower 发布 /cmd_vel](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/robot_move/cmu_planner/local_planner/src/pathFollower.cpp#L230)。哪个模块直接发布速度？ |

第 4、5、6 步可以一边读图一边读代码。作者把增量骨架提取、拓扑图更新和探索状态机分别放在论文 III-B、III-C、III-D。 [骨架和图 2](https://arxiv.org/html/2412.13664v4#S3.SS2) · [拓扑图更新](https://arxiv.org/html/2412.13664v4#S3.SS3) · [状态机和图 3](https://arxiv.org/html/2412.13664v4#S3.SS4)

### 用一个 T 字路口把三层串起来

```text
左边前沿 ◇ ────── ● ────── ◇ 右边前沿
                  │
                  ▲ 小车
```

1. **地图**。假设车看见了两条走廊的入口，远处还是未知。为两边各标一个前沿。
2. **探索策略**。假设车当前正在探索左支。只要左支仍有可用前沿，先沿左支找目标。再假设左支扫描完了，在纸上划去左侧前沿，打开 `Initialize()`，追踪程序怎样找另一条分支。
3. **路径和执行**。选定右边目标后，画出从小车经过路口到右支的格子路线。圈出车接下来只需跟踪的一个点，想一想它何时会随车的位置更新。

这个例子用于先理解角色分工。细读切换逻辑时，论文状态 2 用最小 `wavefront` 表示优先较窄分支，而作者公开提交的 `updateCurrentExploreBranch()` 比较车到候选前沿的栅格距离平方 `squaredIdDistance`。写笔记时给这两条规则各标明出处。 [论文状态 2](https://arxiv.org/html/2412.13664v4#S3.SS4) · [分支切换的实际比较](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/perception/global_topo_manager.cpp#L843)

## 碰到陌生代码，怎样继续读

- **找不到函数在哪里。** 在 VS Code 按 `Ctrl+Shift+F` 全局搜索 `类名::函数名`，例如 `TopoPlanner::plannerCallback`。首次遇到类，先在 `include/` 的头文件 `.h` 看它保存了哪些成员，再到 `src/` 的 `.cpp` 看函数实现。
- **不知道谁调用它。** 看到 `subscribe`、定时器或 Action Server，把注册时传进去的函数名圈出来。看到 ROS 名字接不上，回 `.launch` 找 `remap`。从 [Preprocess 构造函数](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/include/preprocess/preprocess.h#L50) 能看见地图和规划相关对象是怎样接起来的。
- **C++ 看不懂。** 读到哪补到哪。先学 `if/else`、`for`、`vector`、引用 `&` 与成员访问 `->`。之后再补图的邻接关系、递归、栈和优先队列。在 `incrementalThinning` 里遇到 `cv::Mat`，先把它想成一张由格子组成的表。
- **变量太多。** 每次只写四行笔记，分别回答谁调用它、输入是什么、它改变了什么、输出交给谁。比如 `plannerCallback` 接收 Explorer 的规划请求，读取当前位姿与更新后的图，生成路径，再把 `result.paths` 交回 Explorer。
- **看到多个名字相近的规划器。** 以实际构造为准。[TopoPlanner 构造函数](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/src/topo_planner/topo_planner.cpp#L6) 实例化的是 `HeriGraphCoverPlanner`。`rapid_cover_planner/`、`preprocess/topo_graph.cpp` 和 `3rdparty/` 可以留到能追完主循环之后，在遇到具体依赖时打开。

## 第三遍补齐外围模块

学完主链后，用项目目录画一张模块图。计划参数从 [planner.launch](https://github.com/Haochen-Niu/STGPlanner/blob/59b41451f7b80ba09a9bcbaf44b58141cd6f9de8/stgp_planner/planner/launch/planner.launch#L7) 追到 Scene4 YAML。若想理解坐标，从 `sensor_conversion/` 对照 launch 中的 TF 与里程计接线。若想理解局部障碍如何进入控制，从 `robot_move/cmu_planner/terrain_analysis/` 追到 `localPlanner`。想看原版如何展示探索结果，再读 `visualization_tools/`。遇到 Gazebo 车模、ROS 消息依赖或 UFOMap 的八叉树时，再回 `3rdparty/` 查实现。

合上代码后，用自己的话回答这几个问题。**地图为什么变了？下一目标为什么在这个分支？路径谁求？速度谁发？下一轮又由谁发起？** 现在开始的话，先做第一遍的前三步，用自己的话说出 `result.paths` 从哪里来、交给谁。

