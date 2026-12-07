# STGPlanner成功版本恢复、代码改动与实验证据报告

**当前基准已切回成功单机04与Old dual02。没有启动新仿真、原生地图重放或重新编译，所有试验限额仍关闭。** 后续失败候选完整保留，但不作为当前选用的基线。恢复核验不等于重新跑出了这些成绩。

本报告的“修改前”指**开始做双机器人改造前的项目单机STGPlanner**，不是上一轮失败版本。代码锚点为`scene4-baselines-2026-10-27`所指提交`9dec3c45184259a0d68e3dfe066040966d807aed`；其planner源码与更早的`repro-baseline-2026-10-26`相同，当前主仓库核心源码与该锚点也无差异。这是本项目最初单机复现快照，不冒称作者GitHub某个未经指定的上游commit原样副本。性能“最初单机”取`formal_stgp_01`实际记录。

“修改后”严格取成功运行的`implementation`、`frozen`和`executed_binaries`，没有混入后来region/runtime/wall候选的补丁。源码及参数证据都能从下列附件复核：

- [完整代码前后对照，可按文件搜索](scene4_success_restore_20261105/code_before_after.html)：20个有实质差异的原生／帧适配文件，另加6个主要协同工具全文。
- [完整原生补丁](scene4_success_restore_20261105/original_to_successful.patch)、[文件清单CSV](scene4_success_restore_20261105/native_file_inventory.csv)、[原版代码锚点](scene4_success_restore_20261105/original_anchor.json)。31个仅换行不同的文件未算作算法改动。
- [单机04→双机02的独立差异](scene4_success_restore_20261105/single04_to_dual02.patch)、[源码/配置/二进制保全副本](scene4_success_restore_20261105/frozen_success/)、[恢复环境与原生核验](scene4_success_restore_20261105/restoration_native_verification.json)。

## 1 先总结问题：为什么后续没有持续变好

|问题层|已确认的事实|数据体现|本次处理|
|---|---|---|---|
|原生探索链回归|早期多机候选绕过原`updateTopo→Initialize→planning`，改用二维边界、硬分配、稀疏输入，并改写路径段|早期同版本单机仅71.4126%，双机55.9918%；恢复原生主线后单机749.880sim达到95%|保留原生主线和路径语义，回到成功版；恢复既有能力不当作相对最初STG的新算法创新|
|协同分工不等于信息分工|4m任务键唯一，但相邻任务可看同一区域；fallback允许继续原生任务|Old dual02相近终点时段占51.09%，地图重叠4543.84m²，总路程比单机04多54.42%|保留已完成95%的软偏好基线，承认效率不足|
|更严格的区域／执行策略限制通行|后续候选同时改变区域候选、竞标、完成反馈、静态保护和恢复，缺少逐项消融|区域优化/补验没有新95%；后续runtime两次停在42.7358%和43.1651%，再两次触墙|退出这些候选的当前选择，代码与失败数据不删除|
|近墙闭环没有验收完成|成功版有终点检查与交通反馈，但纯执行停滞/倒退分支并未在线充分触发；后来物理恢复入口仍会被小角度动作绕过|runtime最后一次采样静止约320.878/151.830sim，两个恢复提案计数均0，最终仍触墙|不把“离线能选动作”写成“实车已脱困”|
|原生潜在内存缺陷|后来离线确认拓扑悬空引用、路径数组越界等；缺少旧崩溃完整现场栈，不能断言唯一根因|区域补验04出现SIGSEGV及停止ACK失败；ASan反例修复前报错、后通过，但组合候选未完成95%|成功旧库与后续内存修复库分开保留；本次不静默混合两个版本|
|监测／恢复接口引入回归|上一轮新恢复暂停规划，连带停止按规划请求发布的执行格图；新包装回调又发生名字覆盖；启动守卫误用于模型就绪等待|wall四次分别为门控心跳超时、格图过期、回调导致位姿验收失败、启动期监测过期；均无T95|这些是实现/集成错误，不归咎于双机理论效率；切回成功入口|
|验收边界不清|静态/单元检查没有覆盖完整ROS回调、启动与运行生命周期|最后118项离线检查通过，仍发生启动失败；部分新试验实际非零准入命令为0|区分源码检查、接口检查、实际执行、95%完成与性能优势，不相互替代|

问题并不都是“新的分配算法不好”。有的是原主线被替换造成回归，有的是安全/执行策略过约束，有的是新实现错误，也有原本就存在的潜在缺陷。不同配置、不同中止时刻的低覆盖结果不能做同条件的算法优劣百分比，更不能逐项计算其因果占比。[最近失败报告](Scene4近墙恢复闭环与双机T95复验报告.html)及[此前稳定性报告](Scene4原生稳定性近墙恢复与双机T95验证报告.html)均保留。

## 2 恢复到了哪里，恢复核验了什么

|配置|当前选用源码|原始成功结果|原生规划工作空间|
|---|---|---|---|
|单机04|`codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_exec_repair`|`benchmarks/results/exec_stg_scene4_20261102_04_single`|`/opt/stgplanner/dual_robot_exec_repair_ws`|
|Old dual02|`codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_scene4_validation`|`benchmarks/results/dual_validate_scene4_20261102_02_dual`|同上|

项目选择清单为`D:/STGPlanner/codex/ACTIVE_SCENE4_BASELINES.json`；环境入口为`codex/baselines/scene4_success_20261105/single04.env.sh`和`dual02.env.sh`，只设置环境、不启动试验。原成功目录本来就被保留，本次验证其仍与归档一致，再将项目选择切回这些目录；没有`git reset`、覆盖旧数据或用候选库替换旧库。

已核验：单机72个、双机70个实现文件与当次manifest相符；两者52个原生包文件完全相同，当前WSL源树也一致；各自5个指定执行文件/库的SHA相符，环境解析回到成功规划节点、原路径执行器及S1帧修正后的局部规划器。规划库SHA为`b6e01f6365fcbb3cf100f8f855a450b2563d55547b3a848e9f0461c0df1aa182`。

**规划库与评分库故意分开。** 规划使用上述协同库；独立评分继续用`/opt/stgplanner/catkin_ws`的原UFOMap ABI，SHA为`a01e2935d854249ce47b4ff07a1847f1cdde313853b4183cc92371e76f8ce8b3`。恢复时保留成功launch中的隔离选择，不能把两个同名`libtopo_planner.so`任意混用。本次核验的是文件和环境解析；实际加载证据来自成功运行当时的`runtime_fingerprints.json`，不是声称今天重新加载运行过。

## 3 最初单机、成功单机、成功双机：结果放在同一张表

|版本|最终覆盖率|T95 sim秒|T95 wall秒|探索总路程m|sim/wall|
|---|---:|---:|---:|---:|---:|
|Original|95.0614%|760.100|763.858|1187.544|0.995|
|Single04|95.0531%|805.116|853.085|1212.650|0.944|
|Dual01|95.0449%|734.040|1049.533|2032.232|0.699|
|Dual02|95.5153%|701.047|976.358|1872.592|0.718|

Original为最初单机`formal_stgp_01`，Single04为本次恢复的单机，Dual01/02是同一成功双机配置的两次运行；当前选择Dual02，并同时保留Dual01，避免只展示最好一次。sim/wall是本次仿真任务区间的比值，不是算法CPU利用率。

**相对最初STGPlanner，成功单机04没有变快。** sim时间增加5.92%，wall增加11.68%，路程增加2.11%。它的价值是增加可审计执行、终点检查、隔离与双机共同代码基础后仍能达到95%，不是单机性能优化的正证据。

**双机02相对匹配单机04，sim T95缩短12.93%，但wall增加14.45%，总路程增加54.42%。** 相对最初单机，双机sim缩短7.77%，wall增加27.82%，路程增加57.69%。因此正确表述是“初步实现双机并集95%，机器人仿真任务时间更短”，还不是“本机实际更快、路程更省”。

最初单机与恢复单机在初始化、规划车体尺寸、旋转检查及监督开销上有差异，不能作为某一补丁的严格消融。单机04和双机02采用匹配的模型/速度/计分口径与同一规划库，双机专用让行分支的制动假设另有修正。样本为一个场景、一次冻结单机、两次双机；没有统计显著性或跨场景稳定优势结论。

![T95与总路程比较](scene4_success_restore_20261105/performance_comparison.png)

![历史覆盖进度，分别使用sim和wall时钟](scene4_success_restore_20261105/coverage_progress.png)

## 4 原生探索器：保留主线，只在实际活动入口接入协同

### 4.1 修改前后与原因

原版活动规划器就是`HeriGraphCoverPlanner`，构造、拓扑更新、Initialize、两层规划、历史回溯和UFO视点引导形成单机闭环。成功版保留这个活动入口；没有把字面`RapidCoverPlanner`类换成主入口，也没有改其TSP/收益求解器来取得这些结果。`rapid_cover_planner/`目录下新增的是策略和格图辅助头。

成功`topo_planner.cpp`在原流程中增加团队策略初始化、终点检查、候选/状态/执行格图发布；`HeriGraphCoverPlanner::Initialize`增加恢复与分支偏好入口；前沿选择和历史回溯增加“团队优先级、再比较原距离”的逻辑。主体`planning()`保持原实现；恢复反馈激活时，最短路另有已知自由格图搜索分支，不能笼统说整个规划器完全没改。

以下为逻辑示意，便于说明前后行为，非逐字代码摘录；实际代码、行号及上下文见[前沿选择逐行对照](scene4_success_restore_20261105/code_before_after.html#file11)：

```cpp
// 前：原版前沿比较
if (distance < min_distancd) { ... }

// 后：单机仍按原距离；双机按归属优先级，再按距离
if (!team_policy.active() ? distance < min_distance :
    priority < best_priority ||
    (priority == best_priority && distance < min_distance)) { ... }
```

`NativeTeamPolicy`的优先级为：本机任务0、未归属1、他机任务2。**这是软偏好，不是禁止执行他机区域的硬约束。** 无自有候选时允许`NATIVE_FALLBACK`继续原生探索；切换分支前用`preservePendingOnSwitch`保存旧未完成前沿，删除的仅是新活动分支在历史中的重复项，不把未完成区域抹掉。

### 4.2 什么得到了改善，证据是什么

早期多机候选替换主线后连同版本单机都停在71.4126%；恢复原主线后曾取得749.880sim的95%单机结果；再经执行修复得到本次Single04，双机两次均到95%。这些支持“原生完整探索能力被恢复并延伸到双机”，不支持逐项量化软偏好带来的T95收益。早期失败与成功之间还同时变化了输入频率、路径传递和执行配置。

### 4.3 仍然不足

软偏好保障任务可用性的代价是重复工作。Old dual02接受的路径意图共有9286次，其中自有任务5502次、fallback3784次，fallback占40.75%（按路径请求次数，不按时间/里程）。这不是排他区域探索器。并集达到95%也不是原生自己宣布100%探索完毕；运行由公共阈值停表。

主要文件：`heri_graph_cover_planner.cpp/.h`、`global_topo_manager.cpp/.h`、新增`native_team_hooks.cpp`与`native_team_policy.h`、`topo_planner.cpp/.h`、`CMakeLists.txt`。

## 5 任务生成、可达竞标与归属：从单机“选自己的下一个任务”到双机协调

**前：** 原版单机根据本机拓扑分支、历史和UFO前沿选择下个任务，没有跨机器人竞价/归属表。

**后：** `publishNativeCatalog()`从未确认的原生局部/历史拓扑标签形成候选，映射到4m世界格（原点−56/−24m，36×32格；不是0.4m评分格）；`TeamGridSearch`在原生已知自由地面格上做8邻域Dijkstra并禁止对角穿角。前沿端点附近允许最后≤2m的乐观竞价估计，**仅用于出价**；实际路径仍由原规划器生成，不向执行器下发竞价器画的直线。

中央`core.py::assignment`先在每机至多16个低代价候选中选不同种子，再给其余格做路径代价Voronoi式归属。8sim秒租期内换人有数值4的代价惩罚；4是加在路径cost上的数值，不是4秒。候选/任务键有版本，归属通过`/team/native_ownership`送入原生策略；逻辑epoch用`map_load_time`，不使用会被ROS改写的Header.seq。各次候选选择/排序期间使用捕获的归属快照。

核心目标的逻辑示意如下；完整实际实现见[core.py](scene4_success_restore_20261105/code_before_after.html#file20)。

```python
# 原版没有这个跨机分配模块；成功版的核心目标
cost = bids[robot][tile]          # 路径代价
score = cost + switch_penalty    # 租期内换人惩罚
# 先选不同种子，再分配其余可达格
```

**收益证据：** 两机均有实际`OWNED_NATIVE_WORK`记录，采样任务声明与唯一owner匹配；原生调用、版本和归属审计通过；完整双机最终并集达95%。这证明归属确实进入活动规划器，不是只有Python分配日志。

**不足证据：** 出价虽然记录了`gain`，中央分配实际仅用`b[3]`路径cost和切换惩罚，没有把预期新信息、重叠或剩余工作量直接纳入目标。候选主要来自原生拓扑标签，也不等于所有UFO引导任务均被完整任务化。Old dual02双方都有目标的699.826sim秒里，终点≤2m占357.564sim秒，即51.09%；其中52.022sim秒任务键不同但终点仍相近。4m格键唯一并没有保证观测区域独立。

原生候选约1sim秒发布一次，归属约0.4wall秒更新一次；原生策略的归属表新鲜度为3wall秒。当前为完美通信中央协调，不是分布式共识，也没有完成可靠的全区域完成事务闭环。

## 6 局部地图、全局地图与“拼接”：共享观测，不共享本机状态

**前：** 一机本地地形/执行格图及原生全局UFOMap，只接收自身观测。

**后：** 每车仍有自身局部地形/执行图与原生全局UFOMap；双机时另外接收同伴点云和传感器位姿，严格按时间戳ExactTime配对，检查来源前缀、world坐标系、有限位姿和四元数。远端射线按远端原点插入自己的UFOMap，最多5sim Hz；不覆盖本机sensor/base位姿。本机雷达源不降频。单机`team/enabled=false`，远端入口不启用。

数据流示意如下；真实远端入口见[native_map_exchange.cpp](scene4_success_restore_20261105/code_before_after.html#file15)。

```cpp
// 前：只有本机 pointCloudOdomCallback
// 后：另一个入口，远端位姿只作远端射线原点
points.transform(source_pose);
map_.insertPointCloud(source_pose.translation(), world_points, ...);
// 不赋值 own current_sensor_pose_/current_robot_pose_
```

Old dual02两个原生规划器分别接受3559和3544帧远端观测，来源分别为`robot_2/sensor`和`robot_1/sensor`，来源/时间检查拒绝数均0；受5Hz上限而节流的帧分别3710和3694。这是共享观测实际进入原生地图的证据，不是仅做评分并集。

共同坐标系和初始相对位置已知，未做ICP/回环/未知位姿SLAM配准；也没有在这两个95%运行中施加丢包/带宽限制。S4受限通信结果独立保留，不能当成本配置已经重测的结论。

**局部执行图另有适配：** `map_2d_manager.cpp`同步队列1→10、记录真实观测时间、忽略空地形输入；显式接CMU地形/注册点云，按CMU的离地高度intensity>0.15m识别障碍，同格occupied优先。原版原有“intensity==1类别标签”解释不能直接拿来解释CMU高度。

成功版的`team/cloud`会过滤已知同伴车体回波；但成功版的本地terrain/FALCO注册点云仍是原`registered_point_cloud`，没有后续新增的`local_peer_cloud_filter`。不能把后期过滤实现写成Old dual02的成果。

主要文件：`ufomap.h/.cpp`、新增`native_map_exchange.cpp`、`remote_observation.h`、`map_2d_manager.h/.cpp`、`prepare.py/run.py`。

## 7 执行终点、反馈和让行：不是把到达不了的点反复重发

### 7.1 终点修复

**前：** 原生路径直接交给执行链，缺少新增的终点朝向车体检查/接近点截断及失败前沿冷却接口。

**后：** `repairExecutionPath()`检查0.7×0.6m朝向车体加0.15m余量；终点占据时从终点沿原路线回退，查找5m内已观测可停接近点，并要求距当前车≥0.6m。找到则保留原路径前缀（APPROACH）；否则拒绝并有限期延后原生前沿，不把拒绝当成完成。unknown保留DEFER_UNKNOWN标记，不谎称已证实安全。

截断行为示意如下；实际边界及条件见[execution_repair.cpp](scene4_success_restore_20261105/code_before_after.html#file10)。

```cpp
// 前：原生 result.paths 直接返回
// 后：只截取原路径安全前缀，不补一段未知直线
result.paths.resize(segment + 1);
result.paths.back().path.resize(point + 1);
execution_status_ = "APPROACH";
```

Single04末次计数显示projected=12、rejected=7、deferred_calls=14，6个不同接近任务；说明检查确实触发。该次无非地面接触并完成95%，支持这一整套执行配置可运行，不足以把全部改善归因于终点检查，更不保证整条路径不会撞墙。

### 7.2 执行进展反馈

`progress.py`使用沿原路径剩余弧长，避免绕障时“离终点欧氏距离暂时变大”被错判。剩余长度改善0.4m算进展，12sim秒无改善上报EXECUTION_STALL；交通等待使用TRAFFIC_WAIT独立原因。反馈包含原目标、前沿证据、时间戳和原因，原生校验6个数和5秒时效；普通停滞冷却45sim秒、交通等待15sim秒，短期进入原生UFO引导恢复，保留待探索历史。

Old dual02有两次真实交通等待闭环：

|机器人/时刻sim秒|原目标|原生延后计数|新目标|随后30sim路程|
|---|---|---|---|---:|
|robot_2 /350.307|(38.2,79.4)|0→2|(36.2,76.6)|34.456m|
|robot_1 /465.728|(49.8,47.4)|4→6|(46.2,46.6)|25.265m|

原生计数响应在记录中分别约0.083/0.062sim秒后出现；这是该次日志的响应观测，不是网络时延标定。**纯EXECUTION_STALL原因在这两次成功双机中未触发，RETREAT倒退也未触发。** 不能说这两条分支已经在线验收。跟踪器会因目标变化>0.8m重置，物理原地小角度反复执行仍是已知不足。

### 7.3 双机安全准入

原版没有两机共享控制出口的同行预测。成功版`traffic.py`按0.7×0.6m朝向矩形、2.5秒预测、0.1秒步长与采样间连续运动余量选择BOTH/YIELD/HOLD_REPLAN；轮换优先级及租期，具备观测空闲格上的有限退让分支。单机不调用双机分支。

单机04→双机成功版本唯一实质运行策略修正，是将制动预留从8m/s²、10rad/s²改为2m/s²、2rad/s²（其余同名代码差异主要是包路径、记账和对照核验；C++完全相同）。旧停车样本约0.446m位移，旧预留约0.236m、新约0.944m，支持采用更保守模型；不是所有速度和地形的形式安全证明。

Dual01/02最小车体间距分别约0.278/0.485m，无非地面接触，两个停止ACK均通过，最大停车漂移约0.000221/0.000218m；两次各24项审计通过。数据支持这两次完整运行的有限安全验收，不等于所有交通与故障场景都安全。

## 8 模型隔离、控制参数和外层驱动改了什么

|部分|开始的STGPlanner|成功版本|为什么这样做/证据边界|
|---|---|---|---|
|实例、话题、动作|单机名称及部分全局端点|robot_1/robot_2的URDF link/joint/插件/controller、传感器、Action、cmd_vel、诊断逐机隔离|S1两机受控运动与停车、TF/ROS图检查；解决双实例串线，不是探索提速证据|
|坐标输出|localPlanner写死base_link，terrainAnalysis写死map|新增output_base_frame与output_frame，单机默认不变，双机配置逐机base/world|只参数化输出frame；仍依赖已知world对齐，不是新SLAM算法|
|规划车体|原launch默认0.4×0.3m|0.7×0.6m|更保守地覆盖Jackal车体；会限制通道/转弯可行性，不能只说提高速度|
|旋转/缩放|checkRotObstacle=false，minPathScale=0.75|true、1.0|执行修复01在663.092sim触墙；04组合修复后完整95%无接触，非单项消融|
|初始化|沿原驱动接近初始化目标|保留原轮驱，初始化≤0.6m/s并按距离渐进减速|02/03停止ACK/漂移失败；撤回轮速反馈，04初始化及停车通过。未保留失败PID改动|
|执行器与路径|原path_execution/FALCO、原生分段路径|仍用同一原path_execution二进制，完整保留段/高度/朝向，外加监督准入|早期候选展平路径/改执行器的回归已撤回；不是重新发明路径执行器|
|重规划|原Explorer到达/扫描反馈驱动|每车持续原生Action请求，到达/扫描或路径发送后约0.1wall节奏|恢复原有闭环，不将输入降到2Hz或重规划降到2sim秒|
|数据输出|原单机固定统计目录|逐车进程包路径沙箱、独立ROS_HOME、日志/计分/参数/二进制指纹|避免两进程覆盖原统计文件，原单机122项基线保留|
|监督工具|原单机Explorer/benchmark基础设施|新增run.py、prepare.py、common、contacts、preflight和审计|负责驱动、记账、来源独立评分、停止和清理；这些新增文件不是18个新探索算法|

初始化仍使用原继承轮驱。成功版没有后来的静态激光保护层、物理BRAKE/ESCAPE恢复、AnyMsg监测包装、150ms判定守卫或异步事件线程改动。成功版规划与执行仍在原组合launch里；后来“栈退出仍有停止ACK”的独立execution.launch修复也未混入本次恢复。

## 9 并集计分：数据怎样证明两机真的有贡献

原版单机统计一个来源格集C₁；成功双机给每车保留只接本机观测的原UFOMap评分器，再由外部评估器取并集。原生规划地图共享与独立评分是两条不同数据通路，评分并集不回灌规划器。

```python
union = set().union(*sources.values())
area_m2 = 0.16 * len(union)
coverage = area_m2 / 7790.0
```

共同口径为Scene4、探索速度上限2m/s、深度0、0<z<0.4m、XY格0.4m，95%阈值7400.5m²（至少46254格）。12m是原生建图/计分最大射线范围；雷达URDF自身131m最大量程没有改成12m。T95为探索计时开始后、首次接收到来源评分并集达阈值的时刻；初始化观测保留、不清空评分。总路程为探索期间两车平移累计之和，不是取较短一车。

|Old dual02地面已知格|格数|面积m²|
|---|---:|---:|
|机器人1来源|36687|5869.92|
|机器人2来源|38216|6114.56|
|两来源交集|28399|4543.84|
|集合并集|46504|7440.64|
|仅机器人1来源|8288|1326.08|
|仅机器人2来源|9817|1570.72|

36687+38216−28399=46504，CSV集合、结果面积和评分库实际加载核验一致。两机各自都不到95%，由去重并集达标；机器人2确有1570.72m²终态独占观测，不能说只是复制机器人1的地图。但独占格是终态来源差集，不等于因果边际收益。

![Old dual02来源地图与重叠](scene4_success_restore_20261105/source_union_map.png)

## 10 收益、不足：哪些是数据支持的，哪些尚不能声称

|结论|数据支持|不能据此声称|
|---|---|---|
|单机能扩展到双机共同达95%|Dual01/02均达标，实际两原生规划器/双方自有任务/双来源地图审计通过|跨场景稳定、实机双四足成功|
|仿真任务时间有所下降|Dual02 701.047sim，比Single04 805.116sim少12.93%|本机wall也更快；wall实际多14.45%|
|交通等待有原生反馈闭环|2条TRAFFIC_WAIT反馈、原生计数/目标变化、随后30sim有实际位移|纯执行停滞和倒退分支在线通过，或全部死锁已解决|
|重复探索仍严重|交集4543.84m²，占来源面积之和37.91%、占并集61.07%；终点相近51.09%；fallback40.75%|把格键唯一当作观测不重叠，或把重叠全部归因某单一代码|
|总路程效率更差|1872.592m对1212.650m，多659.942m；终态并集面积/总米数约3.97对6.11m²/m|因为多一车就能忽略总路程；该比值也不是地图精度/能耗|
|本机双机运行的实时比下降|sim/wall约0.718，对单机0.944；仿真更短而wall更长|将差额全部写成通信耗时、某函数CPU耗时；未做完整性能剖析|
|成功样本安全记录良好|两次均无非地面接触、停止ACK通过、停车漂移低于阈值|无崩溃/碰撞风险。后续发现的潜在UAF/越界补丁不在旧成功库中；本次按原版本恢复，没有混入这些补丁|
|“更好”尚未全面达到|只达到95%公共覆盖目标|地图几何精度、能耗、实机能力或总体效率已更好；这些未测|

当前最准确的结论是：**原生探索能力保留后，双机任务/地图/执行的工程链可以在Scene4完成95%并集，sim T95略优；wall与总路程仍劣于单机。** 后续优化应从这个成功锚点做可独立验收的小改动，并先过启动、观测保活、真实准入/恢复位移，再对照95%；本次没有继续修改算法或启动试验。

## 11 完整文件账与方法归属

下表是原生部分全部实质差异，不包含31个仅换行差异、3个字节相同文件，也不把新增监督/审计模块当作原规划算法文件：

|原项目相对路径|类型|行数前→后|
|---|---|---:|
|`stgp_planner/planner/CMakeLists.txt`|修改|231→234|
|`stgp_planner/planner/include/heri_graph_cover_planner/heri_graph_cover_planner.h`|修改|132→143|
|`stgp_planner/planner/include/perception/global_topo_manager.h`|修改|392→394|
|`stgp_planner/planner/include/perception/map_2d_manager.h`|修改|125→126|
|`stgp_planner/planner/include/perception/ufomap.h`|修改|178→192|
|`stgp_planner/planner/include/rapid_cover_planner/execution_grid.h`|新增|0→23|
|`stgp_planner/planner/include/rapid_cover_planner/native_team_policy.h`|新增|0→61|
|`stgp_planner/planner/include/rapid_cover_planner/remote_observation.h`|新增|0→12|
|`stgp_planner/planner/include/rapid_cover_planner/team_grid_search.h`|新增|0→29|
|`stgp_planner/planner/include/topo_planner/topo_planner.h`|修改|81→99|
|`stgp_planner/planner/src/heri_graph_cover_planner/execution_repair.cpp`|新增|0→108|
|`stgp_planner/planner/src/heri_graph_cover_planner/heri_graph_cover_planner.cpp`|修改|765→792|
|`stgp_planner/planner/src/heri_graph_cover_planner/native_team_hooks.cpp`|新增|0→85|
|`stgp_planner/planner/src/perception/global_topo_manager.cpp`|修改|1515→1529|
|`stgp_planner/planner/src/perception/map_2d_manager.cpp`|修改|319→334|
|`stgp_planner/planner/src/perception/native_map_exchange.cpp`|新增|0→58|
|`stgp_planner/planner/src/perception/ufomap.cpp`|修改|764→765|
|`stgp_planner/planner/src/topo_planner/topo_planner.cpp`|修改|217→225|
|`stgp_planner/robot_move/cmu_planner/local_planner/src/localPlanner.cpp`|修改|957→962|
|`stgp_planner/robot_move/cmu_planner/terrain_analysis/src/terrainAnalysis.cpp`|修改|655→660|

新增工程工具的职责为：`core.py`竞标/集合计分，`progress.py`路径进展，`traffic.py`同行准入，`run.py`持续驱动/反馈/指标/停车，`prepare.py`逐车模型/launch/参数与输出隔离，`contacts.py`接触监测；环境、common、preflight、测试与构建文件另列在manifest。单机与双机的core/progress完全相同；同名文件7处有字节差异，原生C++完全相同，详见[单到双完整差异](scene4_success_restore_20261105/single04_to_dual02.patch)。

方法参考沿用[原调研](多机器人协同探索调研与双机器人实验设计.html)：GVP-MREP的可通行图距离/Voronoi分工思想对应原生格图路径代价竞标；RACER的任务归属/版本/分层思想对应4m任务与连续性；分层保留原STG主线，未移植完整M-TARE。这里没有宣称完整复现MR-DTG、分布式CVRP、飞行轨迹或未知位姿地图拼接。终点/反馈/让行、计分与恢复入口是本项目工程适配。

最终恢复与历史保留记录见[恢复收据](scene4_success_restore_20261105/RESTORATION_RECEIPT.json)。所有旧试验限额保持原样；失败候选和原始基线均保留。当前平台仍是两台Jackal仿真，未迁移四足。没有新增仿真、原生地图重放或编译，恢复后性能尚未重新测量。


## 12 数据与代码的复核入口

下列是本报告实际使用的落盘证据；离线读取和绘图均未向规划器输入地图或反馈。

|结论/内容|证据文件与字段|
|---|---|
|最初单机的95%、时间、路程|[formal_stgp_01/result.json](../../benchmarks/results/formal_stgp_01/result.json)：coverage_fraction、sim_time_s、wall_time_s、distance_m；终态不用滞后的status.json|
|成功单机04|[single04/result.json](../../benchmarks/results/exec_stg_scene4_20261102_04_single/result.json)：T95_sim_s、T95_wall_s、distance_m、contacts、stop_ack；[当次manifest](../../benchmarks/results/exec_stg_scene4_20261102_04_single/manifest.json)|
|成功双机02|[dual02/result.json](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/result.json)：两机distance_m求和、coverage_fraction、T95与intent_counts；[当次manifest](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/manifest.json)|
|双机另一完整样本|[dual01/result.json](../../benchmarks/results/dual_validate_scene4_20261102_01_dual/result.json)|
|覆盖曲线|上述各结果目录的metrics.jsonl：sim_s、wall_s、coverage_fraction；指标首次越阈值与原result交叉核对|
|并集、交集与独占地图|[机器人1来源CSV](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/robot_1/score/known_plane_cells.csv)、[机器人2来源CSV](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/robot_2/score/known_plane_cells.csv)、[落盘并集CSV](../../benchmarks/results/dual_validate_scene4_20261102_02_dual/union_plane_cells.csv)|
|远端观测进入原生UFOMap|[trial_02_map_sync_audit.json](dual_robot_scene4_validation_20261102/trial_02_map_sync_audit.json)|
|交通反馈及后续实际位移|[trial_02_feedback_traffic_audit.json](dual_robot_scene4_validation_20261102/trial_02_feedback_traffic_audit.json)|
|终点靠近比例|[duplicate_target_diagnosis.json](dual_robot_scene4_validation_20261102/duplicate_target_diagnosis.json)，明确是采样积分，不是任务完成率|
|汇总与百分比重算|[performance_evidence.json](scene4_success_restore_20261105/performance_evidence.json)，保存计算用原数与分母|
|成功配置中的实际参数|[success_launch_parameters.json](scene4_success_restore_20261105/success_launch_parameters.json)、[双机冻结launch](scene4_success_restore_20261105/frozen_success/dual02/frozen/stack.launch)|
|完整原生代码前后|[逐行对照HTML](scene4_success_restore_20261105/code_before_after.html)、[原生patch](scene4_success_restore_20261105/original_to_successful.patch)、[全部文件SHA与分类](scene4_success_restore_20261105/native_file_inventory.json)|
|原成功来源/当前选择/历史保全|[选择清单](../ACTIVE_SCENE4_BASELINES.json)、[WSL原生及环境核验](scene4_success_restore_20261105/restoration_native_verification.json)、[宿主历史核验](scene4_success_restore_20261105/host_history_audit.json)、[恢复收据](scene4_success_restore_20261105/RESTORATION_RECEIPT.json)|

代码对照页中新增Python模块的“前”为空，含义是原项目没有该多机器人监督文件；原STG已有单机Explorer、Action和路径执行能力，不能据此理解为这些功能原本不存在。只比较有实质变化的文件，未改的算法也保留在冻结源码中。
