---
title: Scene4双机器人持续探索与T95对照报告
date: 2026-10-30
lang: zh-CN
---

# Scene4双机器人持续探索与T95对照报告

本报告只评价本轮有限授权：最多4次，其中单机1次、双机最多3次，每次含启动和清理的wall时间及仿真时间均不超过2400秒；启动失败和中止计次。原单机及S1–S4、GBP2/TARE/FAEL记录不改写。首版使用理想通信和已知公共坐标系，仍是Jackal仿真，未迁移四足。

## 1 实测结论

**最终同版本对照有效，但单/双机均未达到95%，无法计算T95加速比，也不能声称已经比原单狗更快、更好。** 失败是对照结果，不是把有效对照删去。达到95%、限时/停滞、启动失败、安全验收失败分别列出，不用运行结束时间代替T95。

**缺口尚未完全弥补。** 原生内部归属约束、持续规划和路径执行已经接入并实际运行；但“持续产生有效新覆盖、最终达到95%”这一全空间探索闭环没有因此自动成立。不能把调用次数或安全通过当作探索完成。

最终冻结版本：双机03覆盖 **55.9918%**，单机04覆盖 **71.4126%**，两者均因持续低新增覆盖停止。历史原单机仍为95.0614%、T95=760.100sim秒，未被覆盖或改写。

“更好”的判据限于同一时刻的公共覆盖、达到同一95%指标及安全/停车结果；本轮没有独立地图几何精度或能耗真值评价，不能扩展为地图更准、能耗更低或四足实机更好。

## 2 全部试验与保留基线

| 记录 | 配置/结果 | 探索sim(s) | 总wall(s)，含启动清理/最终审计 | 最终公共覆盖 | T95 sim(s) | 安全与停车 |
|---|---|---:|---:|---:|---:|---|
| 原单机 formal_stgp_01 | 旧成功基线，完全保留 | 760.100 | 763.858¹ | 95.0614% | 760.100 | 旧验收口径 |
| 01 dual | Gazebo_non_ground_contact | 19.953 | 102.056 | 1.0824% | — | 未完整通过 |
| 02 dual | initialization_motion | — | 132.325 | 0.9694% | — | 通过 |
| 03 dual | no_coverage_progress_120_sim_s | 752.518 | 1032.624 | 55.9918% | — | 通过 |
| 04 single | no_coverage_progress_120_sim_s | 863.520 | 966.614 | 71.4126% | — | 通过 |

¹ 历史763.858秒是旧报告的探索wall时间，未包含本轮定义的全部启动/清理，不能与新总wall直接当作探索T95比较。最终覆盖含停车/保存前最后观测；阈值首次跨越的数值另保存在result.json的threshold_crossing_score。01/02没有有效T95，早期累计小面积仅为初始化观测。

01：ROS自动重写Header.seq导致任务逻辑epoch误判，原生探索计划执行数0；初始化后robot2漂移并与灰墙接触，停车未通过。数据和实际二进制保留，不作为性能结果。

02：robot1初始化到达并停稳，robot2初始化未完成，65wall秒触发超时；未开始探索计时。无非地面接触，最终两机停车通过。该轮缺少启动轨迹，无法把其停滞唯一归因于某一种控制因素；03/04补齐逐周期启动记录。

审计发现01/02上层FALCO设2.0m/s，但继承的底层Jackal控制器仍限1.0m/s，这是预检遗漏，前两次也因此不具备同速度性能比较资格。03/04明确检查上层规划、跟随与底层控制器三处均为2.0m/s，且采用同一源码和二进制。

## 3 冻结对照与评分

最后一组为03双机/04单机。机器人1均从(0,0)沿+x起步；双机增加机器人2=(-1.8,0)，避开入口侧墙。共同静止建图5sim秒后，以0.6m/s初始化至r1=(3.5,0)、r2=(1.2,0)，逐机停车并静置3sim秒，通过后开始T95计时，保留初始化覆盖。同一入口摆放与初始化路径经过离线静态箱体检查，最小间隙0.409m；几何仅用于实验起点验收，不传给探索器。

| 项目 | 固定值 |
|---|---|
| 场景 | 原Scene4.world字节一致，不改障碍与物理环境 |
| 速度 | localPlanner.maxSpeed/autonomySpeed、pathFollower对应参数、Jackal底层max_velocity均2.0m/s |
| 原生地图/传感 | 本轮原生规划地图0.4m，VLP16，插入最大范围12m，源观测最多2Hz |
| 任务/执行 | 8m区域，原生可通行距离，2sim秒重规划，租期8sim秒、切换惩罚4m |
| 公共评分 | 原版UFOMap depth0且0<z<0.4m的已变化平面栅格成员，面积0.16m²/格 |
| 分母与门槛 | 7790m²，覆盖并集≥7400.5m²，至少46254格 |
| 通信/定位 | 理想共享源观测；每来源独立点云/里程计同步；已知相对位姿 |
| 结束与边界 | 探索软限2250sim秒；含启动wall软限2300秒、硬看门2375秒，留足停车/清理；连续120sim秒无>1m²覆盖增长记停滞 |

双机面积严格按 `A=0.16×|K1∪K2|`，重叠格仅算一次；不把两机面积相加。T95在首次跨阈值时记录仿真和wall秒。独立评分器明确加载原基线libtopo_planner.so，源集合发布给评估器；任务分配和原生规划不读取评分集合、分数、旧成功地图或Gazebo障碍几何。公共计分是已知平面栅格指标，不等于地面真值地图精度。

![覆盖曲线](dual_robot_native_scene4_20261029/coverage.png)

共同可观测时刻取752.518sim秒，使用该时刻之前最后一次已落盘采样：单机面积5562.40m²，双机并集4361.76m²。不会把超出失败/中止时刻的曲线向后外推。

## 4 原生接入与持续闭环

实际TopoPlanner运行入口构造的是HeriGraphCoverPlanner。新opt-in team分支在这个正在使用的原生层内部，遍历全局原生观测栅格的持续前沿，计算可通行路径代价和候选，发布区域竞价；归属约束在目标选择前应用，原生Dijkstra输出实际路径。它不是继续给执行器发送两个固定分支入口，也没有用外部人工路径替代探索规划。此实现是STG内部的团队前沿覆盖变体，不能称为完整复现原论文RapidCover/TSP求解器。

字面RapidCoverPlanner类也已加入同一候选视点及前沿收益约束并编译，但它不是本运行链的主入口，尚未单独运行验证。报告只把实际HeriGraph团队分支的运行记录作为验证证据。

实现文件： [内部归属约束](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_native_scene4/overlay_src/planner/include/rapid_cover_planner/team_task_constraint.h) · [活动原生团队分支](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_native_scene4/overlay_src/planner/src/heri_graph_cover_planner/team_planning.cpp) · [持续监督与执行](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_native_scene4/run.py) · [任务分配](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_native_scene4/core.py) · [独立原版ABI评分](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_native_scene4/score.cpp)。逐轮implementation才是该轮实际版本；当前代码为03/04冻结版本。

闭环为：来源独立同步观测→各机原生建图→全局原生前沿/代价竞价→唯一归属和逻辑epoch→原生内部选点/路径→本机执行→到达/停滞/撤销反馈→有限冷却及再次规划/分配。单机局部IDLE不会被解释为整个Scene4完成。正常运行一直继续至95%、公共限时、停滞或安全停止。

任务逻辑epoch使用OccupancyGrid.info.map_load_time.sec，Header.seq仅作ROS传输序号。过期归属、实际路径终点与元数据身份不符时拒绝执行；归属撤销会取消旧运动。原生路径搜索不使用不可达时直连回退，并禁止对角穿角；起点到邻近原生自由格的连接受原生位置邻域约束，局部原始点云避障与独立接触检查仍是必要安全层。

执行端逐机初始化停车，终点减速包络sqrt(2×0.4×max(d−0.2,0))且不超过2m/s；同伴接近预测在任务终点截断，保留转向、必要时停线速度。规划只用源观测和已知定位，独立Gazebo接触与实际身体间隙用于验收。此交通机制尚非完整时空多机器人规划器。

理想共享建图保留源传感器原点，每来源独立同步，机器人本体位姿仍使用自己的里程计；不是把同伴点云从自己的传感器位置重复射线积分。局部原始地形/安全输入保持本机来源。继承的原生UFOMap/GridMap实现并未在本轮整体重写，不能把本记录当作地图查询缺陷全部修复或几何精度证明。

## 5 参考论文与具体借鉴

| 论文/系统 | 本轮实际借鉴 | 本轮没有声称复现的部分 |
|---|---|---|
| GVP-MREP，Dong等，IROS2024 | 按可通行图距离分配；这里使用原生地面栅格路径代价，不用直线距离跨墙分区 | MR-DTG全部结构、飞行系统与分布式一致性协议 |
| RACER，Zhou等，T-RO2023 | 区域唯一归属、层级任务与版本思想；这里是理想链路下中央归属mask | 完整CVRP、双边飞行协调、受限通信下全场性能 |
| M-TARE / Cao等，Science Robotics2023 | 局部感知/执行与全局粗区域任务分层 | TARE原求解器、追逐/重逢策略 |
| C²-Explorer，2026预印本 | 分配连续性作为设计参考；本轮4m切换惩罚与有限租期是自实现简化 | 原论文连通优化与多阶段分派算法 |

来源：[GVP-MREP论文](https://arxiv.org/html/2408.05808)、[固定源码入口](https://github.com/NKU-MobFly-Robotics/GVP-MREP/blob/f5865b9c9c39e9d85095555f3e04b4fa349fce40/Exploration/graph_partition/src/graph_partition.cpp)；[RACER论文](https://arxiv.org/html/2209.08533)；[Cao等论文](https://www.science.org/doi/10.1126/scirobotics.adf0970)、[M-TARE作者项目](https://www.cmu-exploration.com/m-tare-planner)；[C²-Explorer论文](https://arxiv.org/html/2603.07699)。已冻结的源码审阅范围、版本和许可边界见[原调研报告](多机器人协同探索调研与双机器人实验设计.html)。本轮自行实现适配，没有复制这些外部算法源码，不能将工程结果称为论文多次统计复现。

## 6 验证、原始证据与保留

最终配置通过29组离线契约：12项原生归属、7组原生自由空间路径契约、10组Python分配/并集/终点/接近预测单元检查。03/04配置分别通过22/17项预检，配对13项一致。启动后另核验实际原生节点及共享库、独立旧ABI评分器、自己的里程计、来源分离的共享观测和唯一速度指令发布者；最终核对源CSV与评分集合完全一致。

04在立即清理快照中记录了PID125；原始result保留该记录。随后独立复核该PID已不存在，ROS/Gazebo及11311/11312/11345端口均空闲，见[最终运行审计](dual_robot_native_scene4_20261029/closing_runtime.json)。总wall取complete事件，包含末尾审计；raw result中的runtime_wall_s是较早的清理后快照（04为960.532秒，完整结束事件为966.614秒），不覆盖原始数据。

### 01 dual

原始：[result.json](../../benchmarks/results/native_team_scene4_20261029_01_dual/result.json) · [冻结manifest](../../benchmarks/results/native_team_scene4_20261029_01_dual/manifest.json) · [事件](../../benchmarks/results/native_team_scene4_20261029_01_dual/events.jsonl)。原生计划数{'robot_1': 0, 'robot_2': 0}，里程{'robot_1': 0.004450418934633321, 'robot_2': 3.023224319086807}m；最终并集84.32m²、重叠74.40m²。停车ACK{'robot_1': True, 'robot_2': False}，漂移{'robot_1': 0.0005275335743236852, 'robot_2': 0.16035337411974407}m，停车指令{'robot_1': 0.0, 'robot_2': 0.0}。非地面接触记录100条（最多保存100条）。

![运行轨迹与原生重复规划](dual_robot_native_scene4_20261029/trial_01.png)

### 02 dual

原始：[result.json](../../benchmarks/results/native_team_scene4_20261029_02_dual/result.json) · [冻结manifest](../../benchmarks/results/native_team_scene4_20261029_02_dual/manifest.json) · [事件](../../benchmarks/results/native_team_scene4_20261029_02_dual/events.jsonl)。原生计划数{'robot_1': 0, 'robot_2': 0}，里程{'robot_1': 0.0, 'robot_2': 0.0}m；最终并集75.52m²、重叠70.24m²。停车ACK{'robot_1': True, 'robot_2': True}，漂移{'robot_1': 0.00040163587593858595, 'robot_2': 8.163995493104111e-05}m，停车指令{'robot_1': 0.0, 'robot_2': 0.0}。非地面接触记录0条（最多保存100条）。

### 03 dual

原始：[result.json](../../benchmarks/results/native_team_scene4_20261029_03_dual/result.json) · [冻结manifest](../../benchmarks/results/native_team_scene4_20261029_03_dual/manifest.json) · [事件](../../benchmarks/results/native_team_scene4_20261029_03_dual/events.jsonl)。原生计划数{'robot_1': 362, 'robot_2': 353}，里程{'robot_1': 986.3611918580846, 'robot_2': 884.0271466827515}m；最终并集4361.76m²、重叠692.96m²。停车ACK{'robot_1': True, 'robot_2': True}，漂移{'robot_1': 0.014852774354495337, 'robot_2': 6.079149513554464e-05}m，停车指令{'robot_1': 0.0, 'robot_2': 0.0}。非地面接触记录0条（最多保存100条）。

![运行轨迹与原生重复规划](dual_robot_native_scene4_20261029/trial_03.png)

### 04 single

原始：[result.json](../../benchmarks/results/native_team_scene4_20261029_04_single/result.json) · [冻结manifest](../../benchmarks/results/native_team_scene4_20261029_04_single/manifest.json) · [事件](../../benchmarks/results/native_team_scene4_20261029_04_single/events.jsonl)。原生计划数{'robot_1': 423}，里程{'robot_1': 1130.0556175458478}m；最终并集5563.04m²、重叠0.00m²。停车ACK{'robot_1': True}，漂移{'robot_1': 6.5995682763583e-05}m，停车指令{'robot_1': 0.0}。非地面接触记录0条（最多保存100条）。

![运行轨迹与原生重复规划](dual_robot_native_scene4_20261029/trial_04.png)

## 7 剩余问题与下一步修复落点

03已证明原生调用和执行在工作，且没有非地面接触；失败表现是反复行走却没有有效新覆盖。

最后约120.6sim秒，团队行走298.41m，但并集仅增加0.80m²。这个窗口是对已落盘数据的统计，不是把停滞等同于机器人不动。

同版本单机也未形成有效95%成功记录，因此不能只归因于通信或两机避让。当前证据更需要审查共用的任务生成、收益与完成判据；仅凭两次对照不能把地图共享、分配与候选质量的因果贡献分开。

代码层面可定位的风险：本变体以原生二维通行图的未知边界产生任务，而公共指标是三维地图的指定地面平面成员。二维通行可知不等于地面已充分观测；有限60sim秒冷却也不能证明一个持久前沿已获得新信息。到达目标与任务有效完成尚未用持续观测收益严格关联。以上是由实现与停滞数据提出的修复方向，不把未做的消融实验写成根因定论。

下一步应先恢复/保留原STG能完成单机95%的层级规划与原生视点收益链，再把归属约束施加于真实可观测任务；补齐“二维已通行但地面未覆盖”的持久任务、到达后信息变化反馈、无效前沿去重及分配器对冷却/阻塞的可用性反馈。不得把独立评分真值直接喂给规划器。字面RapidCover求解器若要成为主入口，需要独立单机回归和真实运行验证，不能仅凭筛选函数已编译算作完成。

本轮不在额度用尽后继续改算法或启动第五次试验。这些修复需要新的明确有限授权后，以“先验证单机完整覆盖，再做同版本双机”继续。

原始失败01/02、全部S1/S2/S3/S4、原单机结果和旧限额保持；新试验均独立目录，实际执行二进制与源码逐轮归档。原Git主目录与原库未改，不自动重跑TARE/FAEL/GBP2。原生新库仅位于独立overlay，正常基线启动链不改。私有仓库尚未提交本轮内容。

本轮最多4次的额度完成后关闭，不自动重试、地图原生重放或迁移四足。是否更快/达到95%以第1节有效数据为准；若未达成，有限试验结项不等于性能目标已经完成。

[汇总JSON](dual_robot_native_scene4_20261029/comparison.json) · [配对协议核验](dual_robot_native_scene4_20261029/pair_protocol_preflight.json) · [原结果保留核验](dual_robot_native_scene4_20261029/preservation_after.json)
