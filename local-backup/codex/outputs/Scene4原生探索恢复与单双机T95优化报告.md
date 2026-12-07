# Scene4原生探索恢复与单双机T95优化报告

本轮尚未形成双机安全达到95%的有效受控T95对照，不能宣称双机更快、更好。单机完整覆盖能力已恢复：本轮2次单机均形成95%记录。

用户授权最多4次、每次≤2400秒，启动失败/中止均计入；本轮使用4/4次。全部先单机回归、后双机验证。原旧单机、S1–S4及上一轮4次数据均保留。有限试验结项与性能目标达成分开判断。

## 1 结果与T95

| 运行 | 结果/覆盖率 | T95仿真秒 | T95墙钟秒 | 启停总墙钟秒 | 总里程m |
|---|---|---:|---:|---:|---:|
| 原旧单机 formal_stgp_01 | 95.0614% | 760.100 | 763.858 | 历史协议 | 1187.54 |
| 上一版单机 04 | 71.4126%，停滞 | 未达到 | 未达到 | 966.614 | 1130.06 |
| 上一版双机 03 | 55.9918%，停滞 | 未达到 | 未达到 | 1032.624 | 1870.39 |
| 本轮01 single | 95.0285%，coverage_threshold | 777.821 | 813.110 | 888.465 | 1207.36 |
| 本轮02 single | 95.0182%，coverage_threshold | 749.880 | 779.774 | 851.010 | 1187.86 |
| 本轮03 dual | 37.0198%，agent_diagnostic_abort | 未达到 | 未达到 | 573.905 | 978.81 |
| 本轮04 dual | 74.2141%，agent_diagnostic_abort | 未达到 | 未达到 | 1375.680 | 1673.48 |

T95从完成初始化/停车后开始计时；初始化观测保留，评分不重置。墙钟T95衡量本机仿真实际耗时，总墙钟另含启动与停止/审计。仿真T95是机器人运动时间指标；两机增加同一主机的计算负载，墙钟加速必须单列。原旧单机是保留的历史参照，当前对照包含一致的保守车体/地形配置，不能把历史与当前当成完全同配置消融。

![覆盖随时间变化](dual_robot_stg_restore_20261030/coverage_comparison.png)

## 2 为什么上一版退化

已确认的实现变化如下。上一轮把多项变化捆在一起，没有逐项消融，所以只能确认代码差异与对应失效风险，不能量化每一项的因果占比。

| 确认的变化 | 影响及本轮修复 |
|---|---|
| 新增initializeTeam路径绕过原updateTopo/Initialize/planning主线 | 丢失原拓扑分支遍历、历史回溯和原生UFO视点引导；本轮恢复原主线，单机团队偏好完全禁用 |
| 用二维未知边界与短期访问冷却生成新探索任务 | 二维通行已知与指定地面平面充分观测不是同一目标；本轮改用原生未完成分支/前沿，不用评分真值构造任务 |
| 输入被降为最多2Hz，重规划降至2仿真秒一次 | 传感更新和目标反馈大幅变稀；本轮恢复完整源帧，第1次0.1sim请求周期，第2次起恢复发送路径后0.1wall或当前目标已扫描/到达触发 |
| 原生分段路径被展平、朝向和高度重写，执行器切换 | 本轮完整转交原生分段路径，恢复原单机路径执行器及原跟踪方式 |
| 双机对区域做硬筛选，竞价又未完全反映局部冷却/阻塞 | 可能限制全空间任务可用性；本轮以原生任务优先级协同，保留未完成历史和明确标记的原生fallback |

上一版双机最后约120.6仿真秒走了298.4m，但并集只增加0.8m²；这是“在行走但无有效新覆盖”，不能只归因于速度、通信或机器人静止。上一版同版本单机也失败，说明共用探索链本身存在回归。

本轮01先证明原主线能再次达到95%：T95=777.821sim，仅比历史760.100sim慢约2.3%；之后进一步修正重规划时钟，并重新做同版本单机回归。不能把01与后续驱动版本混成严格配对。

## 3 双机协同的实际接入

活动入口仍是TopoPlanner构造的HeriGraphCoverPlanner。原updateTopo、Initialize主体、planning主体、分支历史与UFO引导均保留；NativeTeamPolicy只在原生分支/前沿比较和切换处施加偏好。单机active=false，走原比较条件；双机优先自己的任务，再考虑无归属与他机任务。字面RapidCoverPlanner不是当前活动入口，本轮没有宣称已独立运行验证该备用类。

任务来自真实原生未完成拓扑前沿/历史分支，统一到4m世界格。各机在原生已知自由通行图上计算接近代价（03仅本机观测，04含来源独立的同伴观测）；距未确认端点≤2m的剩余段仅是明确的乐观竞价估计，实际路线始终由原求解器生成，不由竞价器直连发路。中央分配先选不同种子任务，再做有有限租期/切换惩罚的路径代价Voronoi归属。

分配结果通过/team/native_ownership进入原生候选与分支选择。逻辑epoch放在map_load_time中，Header.seq只作ROS传输序号；一份规划使用不可变快照。切换分支会保存旧未完成分支，避免丢任务。原生结果与监督记录用iteration及实际终点核对，完整路径段/朝向/高度直接转发。

没有自己归属的可用任务时允许NATIVE_FALLBACK继续原生探索；它不宣称排他占有任务。归属变更可将旧OWNED_NATIVE_WORK降级为fallback，避免把“归属改变”解释成停止全场探索。此软偏好有助于完整性，但仍可能重复探索；占比与重叠在下表和原始记录中报告。

03采用已知公共坐标和完美任务/位姿通信，但原生地图只有本机观测，出现高重复覆盖，在诊断点主动结束。04增加原生地图同步：对每个远端来源独立ExactTime配对，远端射线使用其自己的传感器世界位姿，以≤5Hz插入本机原生地图，本机输入保持完整频率；远端回调不覆盖本机sensor/base状态。原自输入UFOMap实现、主求解器与驾驶/安全/评分循环保持；新增入口只在双机显式开启。此处是已知公共坐标下的理想原生观测共享，不是未知位姿SLAM地图配准，也没有重测受限通信。公共评分器仍只积分各自本机来源，再做并集，不把融合地图复制两次当作两机收益。

| 运行 | 已接受任务意图计数 | 最终地图重叠m² | 每米并集面积m²/m |
|---|---|---:|---:|
| 01 single | {'robot_1': {'SINGLE_NATIVE': 7389}} | 0.00 | 6.13 |
| 02 single | {'robot_1': {'SINGLE_NATIVE': 4665}} | 0.00 | 6.23 |
| 03 dual | {'robot_1': {'NATIVE_FALLBACK': 107, 'OWNED_NATIVE_WORK': 2477}, 'robot_2': {'NATIVE_FALLBACK': 245, 'OWNED_NATIVE_WORK': 2149}} | 2332.16 | 2.95 |
| 04 dual | {'robot_1': {'OWNED_NATIVE_WORK': 5995, 'NATIVE_FALLBACK': 1160}, 'robot_2': {'NATIVE_FALLBACK': 3724, 'OWNED_NATIVE_WORK': 3351}} | 3229.28 | 3.45 |

未改动原单机库和默认启动链。局部安全采用原始本机点云、同伴体点过滤、保守车体0.7×0.6m、线速度上限2m/s、失去控制心跳时停车、同伴接近预测及独立Gazebo接触验收。初始化单独限速0.6m/s并逐机确认停车；探索阶段取消上一版额外的终点制动改写。它仍是有限场景的反应式避让，不是完整时空交通规划器。

## 4 受控对照与“更快、更好”

单机02与双机03：比较类型identical_native_binary_and_driver；Scene4世界、速度、评分库与分辨率/分母/阈值、控制器、重规划时钟、完整自输入、R1模型/起点/初始化和局部避障等控制项全部一致。共同时间349.296sim时，单机覆盖48.2444%，双机并集36.8719%。

单机02与双机04：比较类型controlled_dual_map_input_extension_different_binary；Scene4世界、速度、评分库与分辨率/分母/阈值、控制器、重规划时钟、完整自输入、R1模型/起点/初始化和局部避障等控制项全部一致。共同时间749.880sim时，单机覆盖95.0141%，双机并集74.2141%。
04新增双机地图入口，因此规划库/节点二进制及监督器启动验收代码不同；32项源码契约确认单机关闭新增入口后，原自输入UFOMap、原求解器、整个探索/执行/安全/评分循环保持。受4次上限约束，没有再重跑候选关闭功能的单机；此对照不是同二进制重复试验。完整SHA与差异均保留。

“更好”至少要求两机并集达到同一95%、没有以碰撞或提前终止换取时间优势，并查看重叠与总里程。达到相同95%且更快，可支持本场景下的初步时间优势；不能因机器人数量增加就宣称普遍更优，也不把两机面积相加冒充覆盖并集。

## 5 评分、验收与逐轮证据

评分沿用原生UFOMap指定地面平面成员：最细层depth0、0<z<0.4，XY格边长0.4m。面积=0.16×源格集合并集大小，分母7790m²，95%阈值7400.5m²，至少46254格。原评分库单独加载，独立源CSV、最终并集CSV与结果面积逐一核对；评分真值不输入原生规划/分配器。

离线检查覆盖原规划函数保持、原UFOMap源文件一致、待完成分支保存、逻辑版本/失联回退、自由图路径不穿角、任务分配、覆盖并集和启动解析。实际运行再核对加载二进制/共享库、自己的里程计/局部地图、唯一速度发布者、接触、停车、计时和清理。报告中的离线验收通过不等于95%性能通过。

### 01 single

原始：[result](../../benchmarks/results/restore_stg_scene4_20261030_01_single/result.json) · [manifest](../../benchmarks/results/restore_stg_scene4_20261030_01_single/manifest.json) · [事件](../../benchmarks/results/restore_stg_scene4_20261030_01_single/events.jsonl) · [实际冻结源码](../../benchmarks/results/restore_stg_scene4_20261030_01_single/implementation/) · [离线结尾验收](dual_robot_stg_restore_20261030/trial_01_audit.json)。验收21/21通过。

非地面接触0条，最小两机身体间隙未达到m（单机不适用）；停车ACK{'robot_1': True}，最大漂移{'robot_1': 6.262515495553892e-05}。原生阶段计数{'ORIGINAL_HIERARCHY': 7400}，源映射帧数{'robot_1': {'frames': 8046, 'removed': 0}}。地图同步记录{'robot_1': None}。

![运行轨迹与源覆盖](dual_robot_stg_restore_20261030/trial_01.png)

### 02 single

原始：[result](../../benchmarks/results/restore_stg_scene4_20261030_02_single/result.json) · [manifest](../../benchmarks/results/restore_stg_scene4_20261030_02_single/manifest.json) · [事件](../../benchmarks/results/restore_stg_scene4_20261030_02_single/events.jsonl) · [实际冻结源码](../../benchmarks/results/restore_stg_scene4_20261030_02_single/implementation/) · [离线结尾验收](dual_robot_stg_restore_20261030/trial_02_audit.json)。验收21/21通过。

非地面接触0条，最小两机身体间隙未达到m（单机不适用）；停车ACK{'robot_1': True}，最大漂移{'robot_1': 0.0003206678811305937}。原生阶段计数{'ORIGINAL_HIERARCHY': 4677}，源映射帧数{'robot_1': {'frames': 7766, 'removed': 0}}。地图同步记录{'robot_1': None}。

![运行轨迹与源覆盖](dual_robot_stg_restore_20261030/trial_02.png)

### 03 dual

原始：[result](../../benchmarks/results/restore_stg_scene4_20261030_03_dual/result.json) · [manifest](../../benchmarks/results/restore_stg_scene4_20261030_03_dual/manifest.json) · [事件](../../benchmarks/results/restore_stg_scene4_20261030_03_dual/events.jsonl) · [实际冻结源码](../../benchmarks/results/restore_stg_scene4_20261030_03_dual/implementation/) · [离线结尾验收](dual_robot_stg_restore_20261030/trial_03_audit.json)。验收22/22通过。

非地面接触0条，最小两机身体间隙1.076m（单机不适用）；停车ACK{'robot_1': True, 'robot_2': True}，最大漂移{'robot_1': 0.00019648388746369634, 'robot_2': 8.624333789889549e-05}。原生阶段计数{'ORIGINAL_HIERARCHY': 4996}，源映射帧数{'robot_1': {'frames': 3782, 'removed': 149306}, 'robot_2': {'frames': 3759, 'removed': 148573}}。地图同步记录{'robot_1': None, 'robot_2': None}。

![运行轨迹与源覆盖](dual_robot_stg_restore_20261030/trial_03.png)

### 04 dual

原始：[result](../../benchmarks/results/restore_stg_scene4_20261030_04_dual/result.json) · [manifest](../../benchmarks/results/restore_stg_scene4_20261030_04_dual/manifest.json) · [事件](../../benchmarks/results/restore_stg_scene4_20261030_04_dual/events.jsonl) · [实际冻结源码](../../benchmarks/results/restore_stg_scene4_20261030_04_dual/implementation/) · [离线结尾验收](dual_robot_stg_restore_20261030/trial_04_audit.json)。验收24/24通过。

非地面接触0条，最小两机身体间隙0.793m（单机不适用）；停车ACK{'robot_1': True, 'robot_2': True}，最大漂移{'robot_1': 0.00019445065699298338, 'robot_2': 0.021098506755879567}。原生阶段计数{'ORIGINAL_HIERARCHY': 14258}，源映射帧数{'robot_1': {'frames': 9575, 'removed': 1456405}, 'robot_2': {'frames': 9554, 'removed': 1485400}}。地图同步记录{'robot_1': {'enabled': True, 'remote_frames': 4659, 'rejected': 0, 'throttled': 4837, 'stamp': 16184.897, 'source_frame': 'robot_2/sensor', 'origin': [41.1455655683, 27.0647424924, 0.456162593052]}, 'robot_2': {'enabled': True, 'remote_frames': 4644, 'rejected': 0, 'throttled': 4820, 'stamp': 16184.897, 'source_frame': 'robot_1/sensor', 'origin': [41.6881863996, 25.4021956022, 0.456143771412]}}。

![运行轨迹与源覆盖](dual_robot_stg_restore_20261030/trial_04.png)

03、04均为明确记录的主动诊断中止，原始result.finish_reason=null及KeyboardInterrupt日志保留；解释见[03干预记录](dual_robot_stg_restore_20261030/trial_03_intervention.json)、[04干预记录](dual_robot_stg_restore_20261030/trial_04_intervention.json)。两次均计入额度，没有T95；未把中止时长冒充T95，也没有把它们称为限时自然结束。

[04单机关闭新增功能执行保持契约](dual_robot_stg_restore_20261030/native_map_sync_inactive_contract.json)。

## 6 已定位的双机剩余瓶颈

04地图同步在实际运行中成立：两机分别插入4659/4644帧远端观测，拒绝计数均0；发布的是各自正确来源的原点，独立评分保持本机来源。它解决了观测交换入口，但没有使整个任务执行链获得加速。

第一个瓶颈是执行可行性与失败反馈。2号原生终点（8.2，43.0）连续重复约353.2仿真秒、2663个原生规划返回。221.645sim时只读几何检查发现：按0°轴向0.7×0.6m车体，该终点距一个墙体余量约0.0583m，低于初始化验收用0.15m余量。这支持名义终点余量不足的判断，不是全姿态不可达证明；几何只用于离线解释，未喂给规划器。随后2号在新的地图/任务更新后自行恢复，没有人工给它新目标。见[原始只读检查](dual_robot_stg_restore_20261030/trial_04_execution_diagnosis.json)。

第二个瓶颈是对称安全停等，证据更直接。后段两机在相邻位置停住，只读订阅29个样本均显示原始线速度请求2m/s、最终线速度0；按现有预测最近中心距约1.023m，小于固定1.45m门限，代码会把双方线速度都置零。两机角速度也近0，没有优先让行/安全退让状态，双方等待条件持续存在。现场观测的地图来源XY位置与Gazebo物理XY相差约0.8/1.1mm，不能把此次停等归为原点互换。见[29个零命令观察](dual_robot_stg_restore_20261030/trial_04_readonly_hold_observation.json)。

两次诊断都没有发布移动/改目标命令。04在超过单机749.880sim的T95后仍仅74.214%，且连续长时间无新增覆盖，因而主动结束。其T95仍是未达到，不给出加速比。最终总里程1673.48m、高于达到95%的单机1187.86m；最终重叠3229.28m²，说明任务分配还没有优化团队的边际信息收益和整场完成时间。不同4m任务格并不等于不同有效观测区域。

下一次获新的有限授权后，应先用已观测地图做与局部车体一致的原生终点/路径余量检查；把“未改善目标距离、重复行走、被安全层持续阻塞”反馈到原生任务可用性和分支历史，保留待完成任务而不是永远删除。安全门需要先评估确定优先级的一方通行、另一方停车的真实足迹预测；不安全时规划有检查的退让/重试，不能仅盲降中心距门限。任务层还需要按可执行视点/分支簇的边际未知体素收益分配，惩罚重复可见区域，并与原生全局任务完成反馈保持一致。这些是下一轮修复落点，本轮未在第4次结束后继续改算法或补跑。

实现：[原生主线](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_stg_restore/overlay_src/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp) · [原生任务偏好](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_stg_restore/overlay_src/planner/src/heri_graph_cover_planner/native_team_hooks.cpp) · [来源独立地图同步](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_stg_restore/overlay_src/planner/src/perception/native_map_exchange.cpp) · [执行/安全门](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_stg_restore/run.py)。

## 7 论文方法借鉴

| 论文/公开系统 | 本轮实际使用的思想 | 边界 |
|---|---|---|
| GVP-MREP | 用可通行图路径代价做Voronoi式分配，避免隔墙直线距离分区 | 自实现原生地面图代价与4m任务格，非完整MR-DTG复现 |
| RACER | 分层区域归属、任务版本、分配连续性 | 本轮为完美链路中央任务服务，原生内部软偏好；非完整CVRP与分布式协议 |
| M-TARE / Cao等 | 全局粗任务与本机局部原生探索/执行分层 | 保留STG求解器，不复制TARE求解器/重逢策略 |
| C²-Explorer | 切换连续性与有限租期的设计参考 | 原生任务历史保留与有限切换惩罚是本项目适配，非原连通优化算法 |

参考：[GVP-MREP论文](https://arxiv.org/html/2408.05808)、[固定公开源码审阅入口](https://github.com/NKU-MobFly-Robotics/GVP-MREP/blob/f5865b9c9c39e9d85095555f3e04b4fa349fce40/Exploration/graph_partition/src/graph_partition.cpp)；[RACER论文](https://arxiv.org/html/2209.08533)；[Cao等Science Robotics论文](https://www.science.org/doi/10.1126/scirobotics.adf0970)、[M-TARE作者项目](https://www.cmu-exploration.com/m-tare-planner)；[C²-Explorer论文](https://arxiv.org/html/2603.07699)。公开代码版本、许可证和此前审阅范围沿用[原调研报告](多机器人协同探索调研与双机器人实验设计.html)。本轮自行适配，没有把这些论文完整算法或统计结果当成本项目已复现。

## 8 保存与当前边界

本轮使用4/4次；全部原始数据、逐轮implementation与实际二进制分开保存。旧原单机和全部S1/S2/S3/S4/上一轮native结果按SHA核验保持。没有重跑TARE/FAEL/GBP2，没有启动额外原生地图重放，没有迁移四足或进入新阶段。

当前性能结论以第1/4节有效配对为准。后续仍需更多独立配对、更多地图与通信条件验证泛化；如本轮性能目标未达成，仍保留失败并明确未达成，不在4次额度用尽后继续改算法或加试。原Git主目录/旧基线启动配置不改，本轮尚未提交私有仓库。

[汇总JSON](dual_robot_stg_restore_20261030/comparison.json) · [退化诊断证据](dual_robot_stg_restore_20261030/regression_diagnosis.json) · [保留核验](dual_robot_stg_restore_20261030/preservation_after.json)
