## S3最新授权与准备状态（2026-10-29，覆盖下方“未授权S3”历史）

用户已明确授权S3最多新增6次、每次sim及含启动清理wall≤600秒；范围为简单双分支任务分配、路径执行和安全避让，暂不进入S4。权威codex/DUAL_ROBOT_S3_LIMITS_20261029.json，旧S1/S2/GBP2限额不修改。11项离线核心检查通过；新独立代码benchmarks/dual_robot_s3、双分支与窄道新world已准备，首版以机器人观测生成0.4m可通行图和前沿入口，静态/P0分配后经现有VehicleExecute/FALCO执行；未移植GVP完整MR-DTG，未改STG内部RapidCover覆盖求解器。新增任务唯一归属、释放确认/墓碑、保守路径意图预约、窄道令牌及失去许可默认停车的最终指令闸门。原122项基线、既有S1以及733项S2相关文件已建立保留校验。0/6时准备六个新目录dual_stgp_20261029_s3_01至06；实际次数以新限额为准，失败/中止也计数。先静态2次、P0 2次、定向相遇1次、窄道1次。当前控制会话01a18661-03d1-7722-b65f-e6257e8ab382，仍使用原独立工作树，不重建原二进制。下方S2结论为已完成历史。
# STGPlanner 最新交接状态

更新时间：2026-10-29（双机器人S2收尾；GBP2历史限制继续有效）。先读本文件和RUNBOOK，再核对权威限额与实际进程。

## 当前状态：S2有限功能验收完成，4/4封顶，无活动仿真，未进入S3

用户最新授权：按调研报告进入S2，先离线合成，再验证双机建图、已知位姿拼接和覆盖并集；最多新增4次，每次≤240秒，保留原单机与全部S1，不进入S3。本批已全部完成并封顶；10项离线合成检查通过，4次中3通过、1未完整通过，不能写成4/4成功。01的建图计分正确，但两机间墙体遮挡，过滤正例为0，原失败与修改前配置均保留；02—04改为同走廊(0,0)/(3,0)，分别完成静止重叠/快照幂等、90°初始yaw拼接、短程移动同伴过滤。

| S2 | 验收 | wall含启动清理(s) | 相对sim含清理(s) | 并集(m²) |
|---|---|---:|---:|---:|
| 01 | 未完整通过 61/62 | 87.548 | 55.004 | 167.84 |
| 02 | 通过 62/62 | 88.171 | 55.033 | 76.16 |
| 03 | 通过 65/65 | 87.159 | 55.095 | 76.16 |
| 04 | 通过 71/71 | 92.909 | 55.975 | 84.00 |

四轮逐机原生映射与独立原评分器插入次数一致、已知平面集合对称差0；团队并集与独立CSV集合并精确一致。0.4m原生格网、原截面0<中心z<0.4、公共分母7790m²保持；诊断建图流按2Hz关键帧抽样，不作单机性能或95%探索对比。03真实注册点变换和90°yaw通过。04第二台确认点位移2.689692m，第一台漂移0.000191773m且指令0；影子图原机身体积8占据体素，过滤图运动前/同伴离开后均0；输出点记录为原始真子集、无新增端点。仅本次短程验证，不外推长期断联动态清理。

实现位于独立工作树codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_s2；新原生观察器/opt/stgplanner/dual_robot_s2/bin/s2_native_map，链接原生UFOMap插入算法。原STGPlanner及S1二进制均不重建。按来源boot/seq保存最新全量体素快照，重复/错序拒绝及占据冲突标记；本轮没有实现低带宽chunk补传或未知位姿SLAM。04原生规划器的自身cloud/sensor_odometry接入本机过滤流，原地形和FALCO安全链保持raw注册点云。团队图没有接管任务/规划，不执行协同自主探索。

报告codex/outputs/Jackal双机器人S2建图拼接与并集计分报告.md/.html，附件dual_robot_s2_20261029；原始benchmarks/results/dual_stgp_20261029_s2_01至04。各轮frozen配置、执行源码快照、ROS图/TF、原生图、原评分CSV、计分及停车检查保留；03/04还留过滤原始字节与保留索引，04留pre_motion和unmasked shadow。源码ZIP和SHA、summary/final_acceptance/final_preservation在附件目录。离线报告/修订脚本codex/work/dual_robot_s2_20261029。

权威限额codex/DUAL_ROBOT_S2_LIMITS_20261029.json：4/4，new_attempts_blocked=true，next_stage_authorized=false；无第5次或S3。旧GBP2 3/3、S1 4/4、S1补验2/2文件及原122项基线、561项既有证据/旧限额/原评分器SHA通过。全部六次S1结果和旧报告未改，原Git工作区干净，分支fix/fael-gbp2-progress、HEAD c251037保持。新代码/报告未提交/推送，旧私有备份未覆盖本轮。

SIMULATION_LOCK idle、runtime_active=false，实际ROS/Gazebo/新观察器及11311/11312/11345空闲。控制会话01a18661-03d1-7722-b65f-e6257e8ab382。后续保持停止；不得重跑旧prepare/运行名、重置S2限额、自动进入S3、GBP2优化或地图重放。新的试验须用户新的明确授权与有限次数。可读的复用入口是04冻结配置及其implementation；prepare最初版本还需后续两个修订脚本才能得到04最终配置，不能盲目重跑。

## 既往状态记录

以下保留各阶段当时的结论；“未授权S2/未进入S2”等旧表述为历史，不覆盖上方最新S2结果。S1及GBP2各自的停止/次数限制继续有效。

### 原S1/GBP2状态入口（历史）

更新时间：2026-10-29（双机器人S1补验收尾；GBP2运行与备份验收仍为2026-10-28记录）。本文件是当前恢复入口，旧阶段叙述已另存history。

### S1补验收尾（历史；后续S2以上方新记录为准）

最新结果（S1补验）：使用第04次通过的修复配置完成新增05独立单机回归、06独立双机静止检查，分别30/45项全部通过。wall含启动清理66.011/71.971秒，相对sim 36.319/41.106秒，均≤180秒。05确认只有robot_1、运动/停止成功、原生规划返回1段非空路径；06独立静止观察8.028sim秒，两机最大位移0.000454941/0.000454739m，指令均为0。结合此前04双向控制与急停，既定S1验收项现已补齐；不改写原01—03失败，合计6次为3成功/3失败，不宣称六次全通过或完整探索成功。

新报告codex/outputs/Jackal双机器人S1补验报告.md/.html，附件dual_robot_s1_acceptance_20261029；新原始数据benchmarks/results/dual_stgp_20261029_s1_acceptance_05/06。原122项基线及377项既有S1数据/报告/限额SHA全部保留；原Git工作区干净、HEAD c251037未变。未调参、未编译；仅新增独立计数、路径与验收断言。新2/2限额已关闭，原4/4和GBP2 3/3文件不变，锁idle，实际/proc和11311/11312/11345空闲。未进入S2，后续须新的明确授权。

补验授权记录（已完成并封顶）：使用修复后的配置，新增最多2次，分别做独立单机回归和双机静止检查，每次≤180秒，保留原4次及单机基线。新权威记录codex/DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json，旧DUAL_ROBOT_S1_LIMITS.json和GBP2限额不修改。新结果使用dual_stgp_20261029_s1_acceptance_05/06，严格各启动一次，失败/中止也计数。复用S1-04已验证URDF、规划/控制参数和二进制；仅新路径与单机移除robot_2组有差异，无重新调参或编译。控制会话不变；实际状态及次数先看新限额和SIMULATION_LOCK。

首批S1历史结果（由补验章节追加后续结论）：S1已用4/4次。01启动监督器误用Scene4保存时钟，单实例回归未完成；02有全局诊断话题及重复点云frame；03诊断已修复但点云frame仍重复，均在运动前结束；04修复后在同一world内完成双向受控运动、统一急停与原生STGPlanner请求，51项检查全部通过。4次含启动/清理的wall时间29.665/53.711/52.905/79.954秒；02—04相对sim时间24.027/23.359/46.064秒，01完整末次sim缺失，时钟解释另存trial01_clock_audit.json。全部失败保留，不称4/4通过；独立单实例回归仍缺成功记录。新试验已拦截，不自动补跑或进入S2。

报告codex/outputs/Jackal双机器人S1隔离检查报告.md/.html，附件codex/outputs/dual_robot_s1_20261029；原始结果benchmarks/results/dual_stgp_20261029_s1_01至04。独立工作树codex/worktrees/dual-jackal-s1，隔离构建/opt/stgplanner/dual_robot_s1_ws。122项原配置/数据/二进制指纹保留，原Git工作区干净、HEAD c251037未变。实际/proc及11311/11312/11345空闲，SIMULATION_LOCK已归idle。S1改动未提交/推送，旧备份不覆盖新文件。详细交接见末尾“S1双实例隔离收尾”。

首批授权记录（已完成）：用户选择先沿用Jackal验证双机器人协同，明确仅实施S1，最多4次、每次≤180秒，完成后汇报，不进入S2。权威记录codex/DUAL_ROBOT_S1_LIMITS.json；每个新仿真启动尝试计一次，包括失败/中止。另加180秒含启动的wall看门狗。当前控制会话01a18661-03d1-7722-b65f-e6257e8ab382，独立工作树codex/worktrees/dual-jackal-s1，隔离构建/opt/stgplanner/dual_robot_s1_ws。基线源工作区和原二进制不改动；旧GBP2限制不变。实际次数以S1限额文件为准，启动前核对SIMULATION_LOCK和实际进程。

调研阶段历史记录：2026-10-29先完成论文学习与方案报告，交付为codex/outputs/多机器人协同探索调研与双机器人实验设计.md及同名独立HTML，来源/架构图/原始设计在codex/outputs/dual_robot_research_20261029。该调研阶段没有启动仿真；其后用户另行授权的S1已按上方最新结果实施并结束。以下GBP2结论和硬限制继续有效。

本轮新增正式试验限额3次（10/11/12）已用完，三次均未达公共95%，也未提高历史修复09的56.338896%覆盖。按用户限制停止GBP2优化，不再测试或修改算法。当前配置下GBP2存在明显覆盖停滞，不作为Scene4达95%的成功基线。

已恢复历史修复09的可追溯已测试配置（前沿0.01、名义高度0.456m），原生源码及两库仍与09一致；该配置仍明确标为未达95%。全部候选before/after、失败数据和校准依据保留，不将较差候选作为默认性能优化。

Scene4四算法原基线阶段已完成；TARE后续已完成且恢复验证原版，FAEL成功数据保留、均未重跑。本阶段按用户最新3次上限结束，当前全部所属运行已清理，95%目标仍未达到；不再继续调参、重放或补测。新实验入口已硬拦截，限制见codex/GBP2_EXPERIMENT_LIMITS.json。

## 本阶段全部结果

| 运行 | 前沿阈值 | 距地高度(m) | 观察(s) | 原生结束(s) | 覆盖 | 路程(m) | 公共95% |
|---|---:|---:|---:|---:|---:|---:|---|
| gbp2_default_frontier_20261028_10 | 0.1 | 0.456 | 2400.040 | 707.079 | 40.472401% | 794.006 | 未达到 |
| gbp2_frontier03_20261028_11 | 0.03 | 0.456 | 2400.026 | 769.861 | 41.706804% | 905.129 | 未达到 |
| gbp2_sensor_height_20261028_12 | 0.01 | 0.5192 | 2400.036 | 未结束 | 28.535045% | 2482.385 | 未达到 |

历史修复09：2400.007s、56.338896%、4388.80m²、2413.450m、未原生结束、sim_time_limit；06为用户中止，07/09完整失败，08为诊断，均不覆盖或混成重复。修复FAEL01：1017.008s、95.3365854%、1351.931m。

## 验证与剩余问题

本轮证据显示两种失效表现：低阈值保留残余三维收益，局部往返且全局回退受阻；提高至3%/10%后则在约40%覆盖时耗尽合格前沿并返航。几何名义高度校准虽缩小平地参考高度差，本次覆盖仍只有28.5350%，没有解决停滞；单次结果不能证明该校准在所有条件下必然降低性能。原生3D收益、前沿资格和全局回退与二维公共完整覆盖不等价。工程上按当前Scene4适配不足归档；这些有限观测不能证明GBP2在所有此类场景理论上都无法成功，也不能排除尚未核实的适配因素。

不再启动1.5%阈值、复测、地图重放或新源码优化。仅完成离线结果整理、交接及私有备份；保留STGPlanner/TARE/FAEL已成功基线与GBP2未达标对照。今后若用户另行明确恢复，必须先设新的有限次数和停止条件，不能自动扩展本轮限制。

每轮保持公共95%/7790m²分母、12m、2m/s、采样2000、2400秒、独立新图。原生源码与两库均为工程修复09；原生提前返航、公共95%、完整限时、用户中止分别记录。报告不宣称论文五次统计复现。运行时URDF导出雷达距地0.5192m；TF点云/传感器原点差约0.3mm，不能混用原始Gazebo world与归一化world宣称TF错误。详细证据及所有失败见报告。

## 路径、版本与恢复

- 实际Git根：D:/STGPlanner/catkin_ws/src/STGPlanner；私有库y-ii-ii/STGPlanner-reproduction，分支fix/fael-gbp2-progress。本阶段起点8c55a9a，最终HEAD以Git/远端验收为准；main及历史基线分支、两个标签保持不变。
- WSL：STGPlanner-Ubuntu20，真正原生源码/库在/opt/stgplanner/benchmarks/*_ws；修改D盘上游克隆不会更新二进制。当前部署SHA见codex/outputs/gbp2_optimization_20261028/deployment_state.json。
- 原始结果：D:/STGPlanner/benchmarks/results；当前工具：codex/work/gbp2_optimization_20261028/README.md；交付：codex/outputs/GBP2优化测试报告.md/.html及gbp2_optimization_20261028；Git副本为benchmarks/gbp2_optimization_20261028、evidence/gbp2-optimization-20261028。
- 旧状态：codex/history/scene4-before-gbp2-phase-close-20261028.md；Git中本阶段前状态在project-context/history/scene4-before-gbp2-optimization-20261028。更早原始聊天工作区路径保存在旧状态，不必读取整段历史聊天。
- 后续先读本文件、RUNBOOK、SIMULATION_LOCK并核对实际/proc和端口；只有一个会话控制WSL/ROS/Gazebo及共享Git写入。新测试用新目录，不重跑旧prepare、恢复、归档脚本。
- 本阶段私有备份以GBP2_OPTIMIZATION_BACKUP_VERIFIED.json为准；文件生成前不冒称远端已验收。此前TARE内容7944515、最终8c55a9a已验收；四算法阶段内容6fd0d05、最终7a1b99e已验收。

## GBP2本轮私有备份已验收

内容提交`05eab1424b4c0f9165441543e95777b8675be126`已推送到私有分支fix/fael-gbp2-progress，远端独立克隆恢复通过344项本阶段归档的压缩前后SHA、此前622项索引及261项TARE归档、140项实验检查。旧原始证据不变，main、历史基线分支和两个标签保留。验收记录指向内容提交；随后交接元数据提交的最终HEAD以Git和GBP2_OPTIMIZATION_FINAL_HEAD_VERIFIED.json为准。当前无活动仿真，TARE/FAEL未重跑。

## 最终私有HEAD核验（本地补记）

最终本地与远端HEAD：c251037117f67ae0cb87d81f2e81d7bbfbfa4c77。独立恢复副本干净，344项新增归档、622项既有索引、261项TARE归档及140项协议/数据核对通过。次数3/3已封顶，后续新实验和复测均禁止；当前无ROS/Gazebo活动。内容检查点05eab14和最终验收元数据提交均已推送。详见GBP2_OPTIMIZATION_FINAL_HEAD_VERIFIED.json。

## 双机器人协同探索调研（2026-10-29，报告阶段完成）

- 用户目标：STGPlanner从单机器人扩展为双机器人，涉及局部/全局地图、任务与路径分配、通信和分阶段实验；本阶段先搜索论文和公开代码并交付设计报告。
- 调研6组来源：2023分层探索论文/M-TARE、RACER、GVP-MREP、C²-Explorer、MUI-TARE、DCL-SLAM。已核对公开版本和关键实现入口；MUI-TARE主仓库当前为说明占位，不能当成完整实现。未安装/编译上游包。
- 推荐路线：每机保留STGPlanner与本地安全地图，新增团队任务层；先共同坐标与中心协调，P0使用地面通行图上的Voronoi分配，再按瓶颈测试负载/连续性增强；未知位姿和四足迁移另设阶段。已确认当前基线仿真模型为Jackal，不将复制两台Jackal称为双四足验证。
- 交付：codex/outputs/多机器人协同探索调研与双机器人实验设计.md/.html；附件目录dual_robot_research_20261029含architecture.svg、research_manifest.json、source_code_audit.json、EXPERIMENT_PLAN_DRAFT.json、VALIDATION.json。工具为codex/work/dual_robot_research_20261029/report.css、validate_report.py、README.md。
- 源码审阅发现：绝对话题/TF/控制输出需要逐项隔离；多实例会共用并trunc统计文件；原Action没有任务归属；本机空目标完成不能直接视作团队完成；评分器应逐机映射并统计已知平面并集。
- 验证：17项离线文档/链接/JSON/来源/原状态检查通过；Git仍在fix/fael-gbp2-progress，HEAD c251037，工作区干净。本阶段新文件位于Git仓库外，尚未提交/推送，不将2026-10-28旧备份验收说成已包含本报告。
- 当前授权边界：仅调研与设计；新仿真0次、编译0次、算法修改0次。GBP2原3/3上限、锁与部署配置未修改。EXPERIMENT_PLAN_DRAFT明确当前新仿真额度为0。
- 下一步：用户决定平台路线并明确下一阶段有限次数后，才实现/启动相应实验。建议首批S1最多4次≤180秒的单实例回归、双实例静止、分别单向命令隔离；不自动连跑后续阶段，不重跑TARE/FAEL/GBP2。

## S1双实例隔离收尾（2026-10-29，4/4封顶）

- 用户已授权先沿用Jackal，仅S1最多4次、每次≤180秒；当前4次已全部消耗。codex/DUAL_ROBOT_S1_LIMITS.json为本阶段权威计数，new_attempts_blocked=true、next_stage_authorized=false；原GBP2限制文件SHA不变。
- 实现：独立Git工作树中的benchmarks/dual_robot_s1新增生成、监督、预检与收尾工具；两个C++文件仅增加可配置输出frame，默认保留单机值。新包单独编译，不重建原工作空间。模型/插件/controller、TF、话题/action/控制/诊断均逐机隔离；两机FALCO使用各自world数据；每个原生规划进程通过包路径沙箱隔离固定统计输出。
- 运行01—03失败保留：首轮时钟检查把保存world的15228.482秒当本次时长，未完成单实例回归；第二轮重复点云frame与全局/diagnostics；第三轮已修复诊断，仍因重复frame未进入运动。第04次修正Velodyne frameName后通过51项。原result不改写，首轮时钟解释为离线附录。
- 第04次同一world内先robot_1、再robot_2运动，并在后者ACTIVE时统一急停。确认点位移2.687129m/0.716267m，未受令同伴漂移0.000187m/0.000166m且指令0；急停额外位移0.028487m；最终3sim秒停车漂移0.000294m/0.026057m，低于预设0.08m。robot_1原生规划Action成功返回1段路径，但未执行探索路径；robot_2只验证原生服务器与进程/建图健康，不冒称其规划请求也已单独验收。
- 当前结论：最终配置的双实例核心隔离和双向受控运动通过；本轮有限检查已结束，S1原计划独立单实例回归仍未完成，不能把最终复合检查当作4次全部成功。未做地图融合、任务分配、通信故障、窄道碰撞或完整95%探索。后续先补齐S1剩余验收，但必须有新的明确有限额度，不自动执行S2。
- 证据：附件summary.json、final_acceptance.json、baseline_before.json、trial01_clock_audit.json、源码ZIP/patch、s1_isolation_trace.png；每轮目录保留frozen输入、implementation监督器快照、ROS图、TF、实际加载二进制SHA、metrics/events及停车/基线检查。
- 收尾：122项原文件SHA未变，原分支fix/fael-gbp2-progress及HEAD c251037保持；原单机启动入口未替换；实际进程与端口空闲，锁idle。没有第5次启动，S1限额和GBP2限额均未扩大。
- 本地新增实现/报告尚未提交或推送；后续读取工作树现状，不要重跑bootstrap、prepare、修订或旧固定运行名工具。工作树需要保留用于继续审阅。

## S1剩余验收补齐收尾（2026-10-29，新增2/2封顶，覆盖上方旧缺项状态）

- 用户另行明确授权最多2次，独立单机与双机静止各一次，每次≤180秒，不进入S2。独立新限额codex/DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json已关闭；旧4次限额与结果、原报告及GBP2限制未改写。
- 配置复用：直接复制第04次最终URDF、planner/controller YAML和二进制清单，字节SHA一致；只有新输出/ROS_HOME/包路径沙箱，以及单机移除robot_2组不同。无调参、编译或算法改动。
- 新05独立单机30项通过：唯一robot_1且无robot_2节点，受控运动确认点位移2.710863m、动作成功，原生规划SUCCEEDED返回1段非空路径，最终3sim秒停车漂移0.000055069m、指令0。wall66.011秒、sim36.319秒。
- 新06独立双机静止45项通过：观察窗8.028sim秒，两机最大平面位移0.000454941m/0.000454739m、指令均0；最终停车漂移0.000174128m/0.000175469m。wall71.971秒、sim41.106秒。
- 结论：结合04既有的双向运动/急停，S1既定验收项已补齐；历史01—03仍失败，原始结果未改，总计6次中3成功3失败。没有协同地图、分配、通信故障或95%探索验证，没有S2授权或启动。
- 交付：codex/outputs/Jackal双机器人S1补验报告.md/.html；附件含preservation_before、preflight、harness来源/差异、summary、final_acceptance、源码ZIP。新数据在benchmarks/results/dual_stgp_20261029_s1_acceptance_05/06，监督器在独立工作树benchmarks/dual_robot_s1_acceptance，离线报告工具在codex/work/dual_robot_s1_acceptance_20261029。
- 验证：原122项基线和377项既有证据/报告/限额SHA全部保留，原Git工作区干净、HEAD c251037；实际/proc与三个端口空闲、SIMULATION_LOCK idle。源代码和报告均仅在本地，未提交/推送，旧私有备份不覆盖新增内容。
- 后续：保持停止，不重用05/06目录或重置补验限额；若进入S2需用户新的明确授权与有限次数。
