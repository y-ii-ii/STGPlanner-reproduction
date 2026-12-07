# Jackal双机器人S3补验与修复报告

2026-10-29 · 新明确授权的四次有限补验结束 · **停在S3，未进入S4**

本次新增4/4次已结束，4次通过、0次未完整通过。已补齐本次指定的两次静态分区、互换起点执行中交接、窄道实际通行功能验收。原单机基线、全部S1/S2及原S3六次结果均保留，旧六次的2通过／4未完整通过结论不改写。新增运行目录为`dual_stgp_20261029_s3_acceptance_07`至`10`。

## 1. 本次结果

| 新增次序／场景 | 结果与实际检查 | wall(s) | sim(s) | 两机完成任务数 |
|---|---|---:|---:|---:|
| 1（S3-07）静态分区／原起点 | 通过 71/71 | 107.560 | 75.370 | 1 / 1 |
| 2（S3-08）静态分区／互换起点 | 通过 71/71 | 114.698 | 86.889 | 1 / 1 |
| 3（S3-09）P0／互换起点＋执行中交接 | 通过 74/74 | 118.541 | 88.981 | 1 / 1 |
| 4（S3-10）1.5m窄道／令牌通行 | 通过 79/79 | 126.754 | 97.580 | 1 / 1 |

wall为监督器运行时钟起点至所属仿真清理完成，包含启动、执行、停车与清理；sim从新world自身零点至清理后最后时钟，二者均低于600秒。启动前编译、配置检查和仿真停止后的SHA验收另计。检查计数不代替整轮结果，异常也会使整轮失败。原场景几何SHA一致，未增宽窄道或移除墙体。

![四次实际轨迹；圆为起点、方为终点、星号为已完成入口；灰墙只供验收](dual_robot_s3_acceptance_20261029/s3a_trajectories.png)

两次静态规则均固定robot_1负责左侧、robot_2负责右侧，第二次互换两台起点。互换场景的交叉意图触发预约等待后释放，随后两台均完成入口任务。两组使用相同修复代码与执行参数，不将这两次功能检查作为性能统计。

## 2. 窄道断连的离线定位与修复

本次先只读打开原S3-06已保存原生地图，不插入或重新播放任何点云，不启动ROS/Gazebo。对同一份地图的坐标查询与真实叶节点迭代进行对照：x=0.2m、y=±0.2m、z=0.2/0.6/1.0/1.4/1.8m，共10个位置，查询报告occupied，实际对应叶节点为free；靠墙y=±0.6m的叶节点确为occupied。见[只读诊断](dual_robot_s3_acceptance_20261029/leaf_query_diagnosis.json)及[原始输出](dual_robot_s3_acceptance_20261029/old_narrow_native_readonly.txt)。

源码`3rdparty/ufomap/ufomap/include/ufo/map/octree.h`中`getNode(Code)`以`depth > code.getDepth()`遍历并提前返回，漏掉目标深度的最后一级子节点，深度0查询取到上一层；上一层的最大占据值污染了旧观察器通过`isOccupied(code)`导出的状态。旧报告“导出中央身体高度层有occupied”的记录属实，但不能据此认定中央真实叶节点均占据。本报告补充这一根因，旧原始文件与旧报告保留。

新独立观察器通过`beginLeaves`及迭代器的`isOccupied/isFree`读取实际叶节点。粗图导出用叶节点Code及祖先匹配恢复每个已知格的状态；细图用已知均匀叶节点投影身体高度0.10–1.20m，occupied优先，未知不填充。规划端只接受带`actual_leaf_iterator`标记的0.1m世界坐标快照。0.4m格网对1.5m通道加0.65m安全膨胀也过于粗糙，因此另建0.1m规划图；物理膨胀半径仍为0.65m，评分分辨率仍为0.4m。

原UFOMap共享库、旧观察器与原评分器没有修改或重建。修复当前外部协调器读取地图状态的方式，尚未全局修复原STG内部所有坐标查询调用。旧覆盖计分使用已知平面集合成员关系，未以occupied/free数作为面积权重；本次仍逐机对原评分器检查插入次数和已知平面集合完全一致，再核验并集，避免把状态导出修复混作面积提升。

## 3. 执行停滞与交接修复

原短折返问题继续采用“直接连接全在已观测自由格中才删除最近栅格首点”。新增隔离`path_execution`覆盖层：前视累计弧长由1.0m增至1.4m，必要时继续查找到0.95m欧氏距离、累计弧长最多2.2m，减少拐角附近短前视点引起的持续近距转向。所有四组执行入口到达容差统一0.5m；协调器按实际下发的重验证终点检查完成，原任务入口另存，避免0.35m旧阈值和重验证终点错位导致不能结束。

局部raw地形沿用原S3-05已测试的0.75秒历史/noDecayDis=0；长期地图过滤新鲜同伴，实时安全链仍使用raw注册点云。末端指令闸门仍是唯一`cmd_vel`发布者，permission超时0.65秒归零。独立心跳和足迹监控在线程中持续运行，使细图计算期间仍能更新许可与紧急停止。

第3次采用真正的执行中交接：原拥有者先实际移动≥0.55m；取消旧VehicleExecute并获得终态PREEMPTED/RECALLED，另获VehicleStop成功确认；连续停车2秒、指令近零、漂移<0.08m后，记录RELEASE_ACK，再向新拥有者提交epoch+1。已转移分支保持归属，忙碌机器人不被分配第二分支，候选任务必须具有有限已观测图路径。运行的具体动作状态、漂移、epoch与先后顺序见[任务证据](dual_robot_s3_acceptance_20261029/summary.json)。本次该复合场景完整通过。

第4次仍使用原1.5m物理通道。两机目标位于对侧房间，通道区域由夹具显式声明，令牌不按超时自动释放；当前拥有者实际退出后确认释放，第二台才能激活。两台均实际穿越并各释放一次，未发生同时占用，见[通行证据](dual_robot_s3_acceptance_20261029/narrow_physical_crossing.json)。这不是在线自动识别窄道或断联后的令牌回收试验。

![冻结的细规划图、分配路径和保存的实际穿越时间线；虚线为明确释放事件](dual_robot_s3_acceptance_20261029/narrow_planning_and_crossing.png)

## 4. 验证、安全和覆盖口径

离线14项检查通过：实际叶查询差异、窄道细图连通、未知断口禁止通行、真实障碍保持封闭、元数据拒绝、占据冲突、图距离归属、epoch排他、墓碑、令牌净空、连接与前视几何、到达容差、足迹距离。四组启动文件／隔离目录／冻结SHA和二进制等88项预检通过，全部在新增仿真前完成。每次保存实际进程指纹，并只读核对两台实际加载的`libpath_execution.so`与新冻结库一致。

| 新增次序 | 最小两机足迹间距(m) | 离线采样最小墙间距(m) | 机器人—地面接触对 | 非地面接触对 | 预约等待事件 |
|---|---:|---:|---:|---:|---:|
| 1 | 1.714 | 0.251 | 242632 | 0 | 0 |
| 2 | 0.884 | 0.285 | 295312 | 0 | 1 |
| 3 | 0.449 | 0.271 | 296882 | 0 | 1 |
| 4 | 0.406 | 0.349 | 334968 | 0 | 1 |

足迹采用0.70m×0.60m保守矩形和Gazebo实际姿态；足迹间距<0.18m触发独立保护。墙体真值只用于事后距离验收，不参与图搜索；路径输入另存逐格已观测性、无斜角穿障及来源epoch。接触流以机器人—地面数据作阳性控制。距离来自离散采样，不构成连续时间安全证明。速度为名义配置，未进行制动曲线或速度上界的完整验收。

完成计分的轮次逐机0.4m平面集合与原评分器对称差0、插入次数一致，团队并集与独立集合运算一致。细规划图不读取覆盖评分器或场景几何。面积是本场景观测并集，不能当作Scene4 95%目标或算法面积提升。本批不进行统计性能复现、带宽压力或断联接管测试。

## 5. 借鉴方法、实现边界与交接

| 论文／公开代码 | 本次使用方式 | 实现边界 |
|---|---|---|
| Dong等，GVP-MREP，IROS 2024，*Fast and Communication-Efficient Multi-UAV Exploration Via Voronoi Partition on Dynamic Topological Graph* | 延续已观测图上的Dijkstra图距离P0归属；换成准确叶状态的0.1m地面图 | 没有移植完整MR-DTG；静态分区是对照，交接后分支锁定属于本项目约束 |
| Cao等，2023，*Representation granularity enables time-efficient autonomous exploration in large, complex worlds*及M-TARE | 借鉴局部精细表达和团队任务层分开的原则，分离0.1m规划与0.4m评分 | 具体分辨率和修复为本项目工程设计，未使用其VRP或追逐策略 |
| C²-Explorer，2026 | 延续区域承诺／减少任务争用思路 | owner、epoch、停止ACK、分支锁定和通道令牌为中央原型，未实现论文完整协议或断联机制 |

参考：[GVP-MREP论文](https://arxiv.org/abs/2408.05808)／[原调研核对源码版本](https://github.com/NKU-MobFly-Robotics/GVP-MREP/tree/f5865b9c9c39e9d85095555f3e04b4fa349fce40)；[分层探索论文](https://doi.org/10.1126/scirobotics.adf0970)／[M-TARE源码](https://github.com/caochao39/mtare_planner/tree/57b0a183c4578cb1412c0c35326232372b60bd25)；[C²-Explorer论文](https://arxiv.org/abs/2603.07699)／[源码](https://github.com/Robotics-STAR-Lab/C2-Explorer/tree/fd1c76a49a4453f91da4984e123b56932c5382f3)。方法范围沿用[原调研报告](多机器人协同探索调研与双机器人实验设计.html)。

执行链仍为“原生建图→外部团队图／入口任务规划→VehicleExecute/FALCO”。STG内部RapidCover层级任务约束尚未接入，不能将本次功能通过描述为完整多机器人STG算法完成；未知初始位姿SLAM、受限通信、断联接管仍未验证。本次按用户要求停止，不进入S4。

新限额`DUAL_ROBOT_S3_ACCEPTANCE_LIMITS_20261029.json`四次已关闭，旧S3六次以及S1/S2/GBP2限额不变，不追加第5次。原122项单机基线、561项S1相关、733项S2相关及996项S3相关证据SHA检查全部保留，清单有重叠，不相加称为去重总数。原Git工作区干净，分支`fix/fael-gbp2-progress`、HEAD `c251037117f67ae0cb87d81f2e81d7bbfbfa4c77`不变。全部新代码／结果本地保存，未提交或推送；旧私有备份未包含本轮。

交付：[逐轮汇总](dual_robot_s3_acceptance_20261029/summary.json) · [最终验收与剩余边界](dual_robot_s3_acceptance_20261029/final_acceptance.json) · [历史保留校验](dual_robot_s3_acceptance_20261029/final_preservation.json) · [只读离线诊断](dual_robot_s3_acceptance_20261029/leaf_query_diagnosis.json) · [88项启动前检查](dual_robot_s3_acceptance_20261029/offline_preflight.json) · [源码ZIP](dual_robot_s3_acceptance_20261029/s3a_source.zip) · [源码SHA](dual_robot_s3_acceptance_20261029/source_sha256.json) · [原始记录SHA](dual_robot_s3_acceptance_20261029/raw_sha256.json) · [离线工具ZIP](dual_robot_s3_acceptance_20261029/offline_tools.zip) · [交付核验](dual_robot_s3_acceptance_20261029/delivery_validation.json)。新源码位于独立工作树`benchmarks/dual_robot_s3_acceptance`，实际执行源码逐轮在implementation冻结；离线工具在`codex/work/dual_robot_s3_acceptance_20261029`。新结果不能覆盖／复用旧运行名，原生共享库补丁与后续试验须另立范围并获得新有限授权。
