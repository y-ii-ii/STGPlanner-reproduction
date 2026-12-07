---
title: Jackal双机器人S1隔离检查报告
date: 2026-10-29
lang: zh-CN
---

# Jackal双机器人S1隔离检查报告

**本轮已按上限结束：4/4次启动，未进入S2，无活动ROS/Gazebo。最终一次双机器人复合检查通过51项；前3次失败全部保留，不能写成4次均通过。独立单实例回归仍未验收完成。**

本轮沿用Jackal、Scene4、原STGPlanner规划二进制和原公共执行组件，在隔离工作树与构建空间实现双实例命名、坐标输入、控制和输出隔离。S1验证接口与受控运动，没有实现地图融合、探索区域分配或通信故障测试，没有运行双机器人完整探索。

## 1 授权与实际次数

用户授权仅S1、最多4次、每次不超过180秒、完成后汇报且不进入下一阶段。所有新world启动尝试计数，包括失败与中止。除此之外，监督器还限制含启动的墙钟时间≤180秒。没有补跑第5次，没有调整原GBP2的3/3限制。

| 次数 | 判定 | 实际墙钟秒，含启动清理 | 相对仿真秒 | 结果与原因 |
|---|---|---:|---|---|
| 01 | 失败 | 29.665 | 完整末点缺失，见时钟核对 | 启动监督器误用保存world的绝对时钟；单实例回归未完成 |
| 02 | 失败 | 53.711 | 24.027 | 点云frame重复前缀，twist_mux共用/diagnostics；运动前停止 |
| 03 | 失败 | 52.905 | 23.359 | 诊断话题已修复；点云frame仍重复，运动前停止 |
| 04 | 通过 | 79.954 | 46.064 | 同一world内依次完成两机控制隔离、统一急停和原生规划请求 |

第04次计划ID仍为robot_2_only_team_stop。利用同一次world、同一限时窗口，实际在其中依次检查robot_1运动、双方停车、robot_2运动中统一急停；没有重启world、重置地图或开第二个试验。该调整已在启动前的manifest修订中记录。

[权威限额与记录](../DUAL_ROBOT_S1_LIMITS.json)位于codex目录；[结果汇总](dual_robot_s1_20261029/summary.json)包含全部原始结果路径。HTML中的权威限额链接相对路径已单独核对。

## 2 实现改动

| 部分 | 已完成实现 | 对原单机基线的处理 |
|---|---|---|
| Jackal模型 | 每机URDF link/joint、Gazebo插件、controller与传感器端点采用robot_1/robot_2前缀 | 从原URDF静态展开派生；不改原文件 |
| ROS命名 | 传感器、动作、路径、速度、停止和诊断端点逐机隔离；TF、clock等公共基础设施共享 | 使用新增launch，不替换原入口 |
| 坐标链 | 独立map/sensor/base_link，已知起点映射到共同的归一化world；FALCO使用对应world里程计和注册点云 | 沿用原归一化高度约定，不将Gazebo raw world与归一化world混用 |
| 输出frame | localPlanner新增output_base_frame，terrainAnalysis新增output_frame | 默认仍为原base_link/map；仅在隔离构建中启用逐机参数 |
| 原生规划器 | 两机各运行原topo_planner_node；用每进程包路径沙箱隔离固定统计文件 | 原规划源码、收益和二进制不改动 |
| 输出数据 | 每试验、每机器人独立ROS_HOME、诊断、日志、TF／话题图和指纹 | 不写入原单机files/exploration_data |
| 试验监督 | 启动前预占计数、校验指纹、墙钟／仿真看门狗、运动前拦截、按token清理 | 所有运行使用全新结果目录 |

独立工作树：[dual-jackal-s1](../worktrees/dual-jackal-s1)；实际构建空间为WSL内/opt/stgplanner/dual_robot_s1_ws。新构建只包含local_planner、terrain_analysis及catkin预构建包，构建通过；没有重建原工作空间或TARE／FAEL／GBP2原生库。

修改的C++文件：

- [localPlanner.cpp](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/stgp_planner/robot_move/cmu_planner/local_planner/src/localPlanner.cpp)
- [terrainAnalysis.cpp](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/stgp_planner/robot_move/cmu_planner/terrain_analysis/src/terrainAnalysis.cpp)

新增工具与说明：[S1实现目录](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_s1)。提供[源码包](dual_robot_s1_20261029/implementation_source.zip)及[两份原有源文件的补丁](dual_robot_s1_20261029/frame_parameters.patch)，不包含认证信息或全量历史结果。

## 3 最终一次通过了什么

最后一次运行墙钟79.954秒，相对仿真46.064秒。规划器请求使用原生Action，返回状态SUCCEEDED与1段路径；探索路径没有执行。

| 检查 | 实测 | 判定 |
|---|---|---|
| 两机传感器与frame | 点云分别为robot_1/velodyne/VLP_16和robot_2/velodyne/VLP_16；注册点云／里程计为对应world输入 | 通过 |
| TF | 无未加前缀或跨机器人父子边；父节点和发布者唯一；world到各base_link可查询 | 通过 |
| ROS图 | 无跨机器人订阅或非约定全局端点；诊断话题逐机独立 | 通过 |
| 控制出口 | 每机cmd_vel仅由自身pathFollower发布 | 通过 |
| robot_1受控运动 | 运动确认点位移2.687129m，动作完成 | 通过 |
| robot_1运动时robot_2 | 位移0.000186775m，速度指令为0 | 通过 |
| robot_2受控运动 | 位移0.716267m时，在动作仍ACTIVE且指令非零时触发统一急停 | 通过 |
| robot_2运动时robot_1 | 位移0.000166498m，速度指令为0 | 通过 |
| 急停 | 双机停止Action应答；应答耗时2.045墙钟秒，触发后额外位移0.028487m | 通过 |
| 最终停车 | 两机指令为0；3仿真秒观察段漂移分别0.000294m、0.026057m，低于事先使用的0.08m阈值 | 通过 |
| 原生STGPlanner请求 | robot_1规划Action成功，返回1段路径；两机原生规划器均实际加载 | 通过 |
| 数据与清理 | 每机有独立规划统计，进程按归属清理，原基线指纹未变 | 通过 |

“同伴静止”是指控制指令为0且实测漂移在阈值内，不是声称物理位姿数学上完全不变。急停Action应答包含执行链等待，不能解释成网络时延。robot_2最后停车观察有约2.6cm漂移，已保留原始轨迹。

![最终一次的真实控制与物理位姿记录](dual_robot_s1_20261029/s1_isolation_trace.png)

图中命令诊断曲线采用max(|vx|,|wz|)，同时包含m/s与rad/s分量，仅用于观察何时有命令；1.047的角速度值不是1.047m/s。短程受控运动不是协同探索覆盖率测试。

## 4 失败记录与修正

### 01 时钟判断错误

Scene4保存的初始sim_time为15228.482秒。首版监督器误将/clock绝对值与165秒软停止阈值比较，启动阶段被误判。原结果中的simulation_under_180_s=false是这个记账错误，不能据此宣称实际运行了15228秒。

原result.json保留不改；[离线时钟核对](dual_robot_s1_20261029/trial01_clock_audit.json)说明最后存盘的相对时钟点为0.049秒，但首版未保存清理后的精确末次/clock，不能把该值写成完整试验时长。该次墙钟29.665秒，计入一次失败，单实例规划／控制回归未完成。

后续按world保存时间计算相对时长，并保留清理后的末次时钟；02—04的记录均低于180秒。

### 02 诊断话题和点云frame未完全隔离

两机twist_mux默认发布全局/diagnostics，且雷达插件给已经带完整前缀的frame再次添加robotNamespace，生成重复前缀。其他多项接口已正常，但运动前门禁拒绝继续。原两机URDF、ROS图、TF与失败检查均保留。

### 03 诊断话题修复后，点云frame仍不正确

/diagnostics已隔离，失败项缩小为两机点云frame。没有执行运动命令。检查此前完整失败列表后确认需要修正Velodyne插件配置；03不是运动隔离失败，也不是探索算法失败。

### 04 最终修复版本

雷达frameName使用插件命名空间内的VLP_16后缀，由实际插件解析成各自的完整frame；诊断保持逐机隔离。修改只应用到尚未运行的04输入，之前的输入和结果不覆盖。

04通过全部51项本次复合检查。它验证了最终配置的双实例隔离和双向受控运动，不把01—03改为成功，也不当作独立单机复测。

## 5 基线与部署验收

每次结束核对122项原文件／配置／二进制指纹，本轮均未变化；原Git工作区仍在fix/fael-gbp2-progress，HEAD c251037117f67ae0cb87d81f2e81d7bbfbfa4c77，工作区干净。

- 原始指纹：[baseline_before.json](dual_robot_s1_20261029/baseline_before.json)
- 最终指纹核对与实际进程／端口：[final_acceptance.json](dual_robot_s1_20261029/final_acceptance.json)
- 04实际加载二进制：[runtime_fingerprints.json](../../benchmarks/results/dual_stgp_20261029_s1_04/runtime_fingerprints.json)
- 04全部检查：[result.json](../../benchmarks/results/dual_stgp_20261029_s1_04/result.json)

未启动TARE／FAEL／GBP2，未覆盖旧结果，未调整公共95%阈值。原生STGPlanner二进制SHA为9573e2396d081a3ada7a1c269aba231df34a95ff752a0adbf92e335870ca3842。

S1新增源码、配置和报告当前保留在本地独立工作树／codex目录，未提交或推送；不将旧私有备份验收说成已覆盖本次新增内容。

## 6 S1阶段结论与边界

**本轮有限检查已完成并停止，最终双实例复合检查通过；S1尚不能记为所有原计划案例均已验收。** 尚缺修复后版本的独立单实例回归成功记录；原计划独立双机静止检查也没有成功的独立运行，但04在运动前和运动后重新验证了相应静止子检查。

这一结论允许保留当前实现继续审阅，但本轮没有进入S2的授权。若后续要关闭S1剩余验收项，需要用户新的明确有限次数；不会自动补跑。接下来仍应先补齐S1验收，而不是把地图合并或协同探索收益当作已验证。

本轮未验证：团队地图融合正确性、任务分配收益、受限通信与断联、窄道会车、接触碰撞传感器统计、长期稳定性、双机95%探索，以及四足模型。控制隔离通过不代表这些能力已具备。

## 7 原始数据入口

所有运行均为新目录，文件没有覆盖：

- [dual_stgp_20261029_s1_01原始结果](../../benchmarks/results/dual_stgp_20261029_s1_01/result.json)：events、metrics、冻结输入和实现快照均在同目录。
- [dual_stgp_20261029_s1_02原始结果](../../benchmarks/results/dual_stgp_20261029_s1_02/result.json)：events、metrics、冻结输入和实现快照均在同目录。
- [dual_stgp_20261029_s1_03原始结果](../../benchmarks/results/dual_stgp_20261029_s1_03/result.json)：events、metrics、冻结输入和实现快照均在同目录。
- [dual_stgp_20261029_s1_04原始结果](../../benchmarks/results/dual_stgp_20261029_s1_04/result.json)：events、metrics、冻结输入和实现快照均在同目录。

本轮报告对应此前[双机器人调研与设计](多机器人协同探索调研与双机器人实验设计.html)的S1范围；后续阶段仅为原设计提案，尚未执行。
