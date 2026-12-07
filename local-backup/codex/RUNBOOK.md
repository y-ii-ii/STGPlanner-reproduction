# 新会话恢复与协作清单

2026-11-19 branch本轮4/4结束关闭。01 9.779%/814.070总wall/151.961m，02 4.825%/393.878总wall/55.828m，03 24.616%/1748.536总wall/428.033m，04 12.235%/393.704总wall/137.795m。本轮均无T95。分支收益、任务连续性和入口进展核验见报告。原单机04、Old dual02和旧轮次完整保留。GitHub报告及证据e3180c1cde1f4722cd887c6c01919b467e223a62已推送并核验。ROS/Gazebo空闲，权威TOPOLOGY_BRANCH_LIMITS_20261118.json closed。报告D:/STGPlanner/codex/outputs/Scene4双机分支探索验证报告_20261118.html，收据TOPOLOGY_BRANCH_COMPLETION_20261118.json。

2026-11-19 branch第3/4结束，覆盖24.616%、总wall 1748.536秒、探索1665.453秒、总路程428.033m，双车STOP动作通过，无非地面接触。第4/4使用已推送343b9c9冻结启动，168 Python、87 C++、1079指纹复核通过，新增末段路线分离软代价及有实测进展的长路线有界续行。额度用尽后仅验收和交付，不再启动仿真。

2026-11-19 branch第2/4诊断结束，覆盖4.825%、总wall 393.878秒、探索308.906秒、总路程55.828m，无T95，双车最终ACK通过，无非地面接触。车2停稳证明比普通重试截止晚约118秒，旧配置始终fault。第3/4用已推送f0fe6ec冻结启动，164项Python、87项C++和1079项指纹通过，新增一次新nonce复核与本机扫掠的连续图路前瞻。余最多1次。

2026-11-19 branch第1/4结束，覆盖9.779%、总wall 814.070秒、探索735.881秒、总路程151.961m，无T95，无非地面接触。两车独立终止nonce速度门证明在原始plans中，旧收尾缺车1动作结果汇总，346个首跑文件已做SHA保留。第2/4使用已推送b7a7ff2冻结启动，162项Python及85项C++离线通过，新增弧线降速、入口稳定、远端绕圈监测和末端结果接收修复。余最多2次。

2026-11-19 branch第1/4已用56519fc冻结启动。GitHub远端、152个冻结源码、12个配置文件、9个运行程序与归档、1079项部署及历史指纹复核通过，157项Python及85项C++检查通过。相同Scene4、2 m/s、π/3 rad/s、0.4m并集评分，含启动收尾wall/sim≤2400秒。权威TOPOLOGY_BRANCH_LIMITS_20261118.json，余最多3次。

2026-11-18 branch新轮次0/4。按新授权先离线定位旧区域往返、任务切换、局部受阻和分支选点。最多4次，每次含启动及收尾≤2400秒。权威TOPOLOGY_BRANCH_LIMITS_20261118.json。保留旧轮次，先检查构建及保护指纹。

2026-11-18 parallel本轮4/4结束关闭。01 10.025%/1090.509总wall/288.819m，02 12.991%/1093.761总wall/265.145m，03 20.323%/1592.191总wall/416.688m，04 11.461%/1158.464总wall/302.682m。本轮均无T95。同向制动距离检查、短暂任务保留及本车接近带路径已验证，结论见报告。原单机04、Old dual02和旧轮次完整保留。GitHub报告及证据380aee2c19acb43254e32775e8b5fd05e49afee8已推送并核验。ROS/Gazebo空闲，权威TOPOLOGY_PARALLEL_LIMITS_20261118.json closed。报告D:/STGPlanner/codex/outputs/Scene4双机同时推进验证报告_20261118.html，收据TOPOLOGY_PARALLEL_COMPLETION_20261118.json。

2026-11-18 parallel本轮3/4已完成。第3次因240秒覆盖停滞退出，20.323%、探索wall 1512.276、总wall 1592.191秒、总路程416.688m，双车STOP ACK齐全，无非地面接触。第4/4已用已推送2d57706冻结启动，连续受阻交通退避和发证前短冷却，153项Python及80项C++离线通过。额度用尽后仅验收和上传结果，权威TOPOLOGY_PARALLEL_LIMITS_20261118.json。

2026-11-18 parallel本轮2/4完成。第2次诊断收尾，覆盖12.991%、探索wall 1017.865、总wall 1093.761秒、总路程265.145m，双车STOP ACK齐全且无非地面接触。第3/4已用已推送6d776e4冻结启动。同任务0.65秒零速接续加证书序号复核，以及顺直引导连续扫掠，148项Python与80项C++离线通过，匹配929项历史和编译指纹。权限剩余最多1次。

2026-11-18 parallel本轮1/4完成诊断中止。覆盖10.025%、探索wall 1009.429、总wall 1090.509秒、总路程288.819m，两车停止ACK齐全、无非地面接触。第2/4已用已推送d2b43f0冻结启动。改用本机证书的剩余定向前缀做交通预约、排除在途合同重叠且保留STOP屏障、过滤直行微小转角抖动。145项Python及73项C++离线用例通过，历史核验通过。权威TOPOLOGY_PARALLEL_LIMITS_20261118.json，剩余最多2次。

2026-11-18 parallel第1/4已启动。2c94ec3已推送，140 Python/73 C++及隔离部署928项指纹通过。冻结run01_frozen.sh，真实运行所有权见SIMULATION_LOCK.json。验证FOLLOW、短暂任务保留和本车接近带，比较同期双车实际平移、覆盖及T95。余最多3次，每次含启动收尾≤2400秒。

2026-11-18 parallel 0/4。2c94ec3已推送。140 Python和73 C++通过，旧03起步回放197个同向重叠路样本中16个满足新制动距离和扫掠条件。原生隔离构建进行中，先核对构建及789个历史部署指纹后冻结试次。上一轮双车同时平移03约2.26%、04约32.38%。

2026-11-18 parallel新轮次0/4，先离线修复反复让行、频繁停车和局部受阻，再最多4次，含启动收尾≤2400秒。权威TOPOLOGY_PARALLEL_LIMITS_20261118.json。旧基线、旧部署和全部历史保留，同会话独占。

2026-11-18 motion本轮4/4结束关闭。01 3.329%/297.570总wall/67.992m，02 7.560%/1019.719总wall/180.344m，03 1.099%/327.898总wall/36.709m，04 36.416%/2311.989总wall/694.724m。本轮均无T95。7d6c4ee修复getSuitableTourPoints前沿集合悬空读取，134 Python/70 C++与隔离构建通过。原单机04及Old dual02、326个首轮失败文件、旧轮次历史均保留。GitHub报告及证据793a000a26029037a3534f775c0ed6f1efc65221已推送并核验。ROS/Gazebo空闲，权威TOPOLOGY_MOTION_LIMITS_20261118.json closed。报告D:/STGPlanner/codex/outputs/Scene4双机前沿崩溃修复与推进验证报告_20261118.md，收据TOPOLOGY_MOTION_COMPLETION_20261118.json。

2026-11-18 motion第3/4结束。覆盖停滞，总wall327.898秒，覆盖1.099%和85.60m²，路程36.709m，未达T95。起始通道让行反复，双ACK通过，无接触与原生退出。第4次同一修复提交7d6c4ee复测，余1次≤2400秒。

2026-11-18 motion第2/4结束。覆盖停滞，总wall1019.719秒，覆盖7.560%和588.96m²，路程180.344m，未达T95。无原生退出，双ACK通过，未记录非地面接触。第3次按同一修复提交7d6c4ee进行复测。剩最多2次，旧数据与第1次失败SHA保留。

2026-11-18 motion第2/4启动。前沿快照修复7d6c4ee已推送，134 Python/70 C++、隔离构建、782部署/保护指纹通过。第1次326个文件已独立做SHA，旧基线及全部历史保留。冻结run02_frozen.sh，含启动收尾≤2400秒，本轮至多再用第3、4次。

2026-11-18 motion第1/4退出后离线修复：297.570总wall/213.608探索wall、259.36m²/3.329%、67.992m，无T95；robot2 planner退出139，最终双ACK通过、无接触。归档lib精确符号化到HeriGraphCoverPlanner::getSuitableTourPoints:250/UFOMap toCoord；定时frontierSearch清空集合与动作线程无锁遍历存在悬空Code引用，实际UFO类型已ASan复现。加入同写锁值快照与深度边界，134 Python/70 C++含并发/删除/坏深度/空快照通过。开始独立motion原生增量编译；无运行进程，剩最多3次每次≤2400s，不重置第1次，旧基线和全部历史保留。

2026-11-18 motion第1/4启动：1cf8a23已推送，134 Python/66 C++、独立构建与781指纹含645旧保护/136新源码通过。PASS限制当前请求、作者观测证书去重与保持STOP归属、已提交合同有界10Hz心跳已冻结。run01_frozen.sh每次含启动收尾≤2400s，运行中不改源/库，之后最多余3次，旧所有基线及raw保留；权威TOPOLOGY_MOTION_LIMITS_20261118.json。

2026-11-18 motion离线0/4：PASS改为只缩放已批准曲线且不恢复当前零/反向请求；作者完成证书绑定来源/摘要/计数/观测版本，团队掩码去重不改占据，执行仍等STOP ACK。已提交合同独立10Hz有界续租，保留权威失活/来源陈旧/原执行器超时；133 Python含续租与VelocityFence联动通过，66 C++已通过（原生算法未改）。保存JSON算术检查零请求未被复活，不是T95预测；新motion_native独立全量编译中，尚未仿真/0额度消耗。旧185保护文件/1293上一轮raw/645旧部署指纹须最终核验。

2026-11-18新有限授权motion 0/4：离线修复旧PASS覆盖局部制动、全队观测摘要去重和协调命令租约，重点实际推进，再最多4次新Scene4双机，每次含启动收尾wall/sim≤2400s，失败中止计数。权威TOPOLOGY_MOTION_LIMITS_20261118.json；旧scope保持closed，旧基线/全部历史保留，新独立motion_native/motion Python空间。本会话独占；先离线通过、编译核验和推送，再冻结新目录运行。

2026-11-18 liveness本轮4/4已结束关闭：01 1.842%/558.004总wall/26.940m/diagnostic_abort；02 9.951%/708.838总wall/208.794m/diagnostic_abort；03 3.301%/562.904总wall/65.769m/coverage_stagnation_240wall；04 29.488%/2311.067总wall/705.705m/wall_limit_including_startup。本轮均无95/T95，不能证明比单机04(853.085s/1212.650m)或Old dual02(976.358s/1872.592m)更快更好。原单机04/Old dual02、主Git及全部历史保留，新候选不晋升。已修复一处实际STG vecS坐标引用UAF（旧ASan复现/值传递通过），不能断言历史SIGSEGV唯一原因；增量图事务/摘要缓存、实际ROUTE提交/入口退避、同代固定观测范围、乱序等待/同任务接近路线和净空优先已注释实现。117 Python/66 C++通过，70消息差分一致；638部署指纹含505旧保护，181保护文件/12823旧元数据/990+1157+1221旧rawSHA及1293新rawSHA、旧92/新36程序归档/逐次Git源核验通过。剩余：PASS交通许可覆盖局部零意图、作者观测完成摘要未充分进入跨ID全队去重、任务切换/近墙执行和大图分配开销；证据与下一步见报告，不把采样健康当95%验收。最终算法b4ab2a8b9566505f3f344f7f7cb73ab9e035346a，报告/审计2ce96c70c1064678434a8dd0b51ce3ee2f1da35f已推送远端核验，两Git干净；ROS/Gazebo及端口空闲，锁idle。权威TOPOLOGY_LIVENESS_LIMITS_20261117.json closed，无第五次/补跑/原生重放/继续算法修改，后续须新明确有限授权。报告codex/outputs/Scene4跨任务重派图积压与原生内存修复验证报告_20261117.md/.html，交接证据codex/work/topology_liveness_20261117，收据TOPOLOGY_LIVENESS_COMPLETION_20261117.json。

2026-11-18 liveness第4/4启动（本轮最后一次）：算法b4ab2a8已推送，117 Python/66 C++及638指纹含505旧保护/133当前源码、独立原生编译/ABI通过。冻结run04_frozen.sh；先0.22m规划净空、回退原0.15m安全搜索，执行/恢复余量与速度上限不变。此次含启动收尾wall/sim≤2400s，运行中不改源库，结束后仅验收/报告/保全/上传；无第五次/补跑/原生重放/继续算法修改。旧单机04/Old dual02及所有历史保留，实际归属见锁。

2026-11-18继续同一liveness额度（不重置）：第3/4已由coverage_stagnation_240wall结束，562.904总wall/482.525探索wall、257.12m²/3.301%、65.769m，最终双ACK通过、无非地面接触；36个派发无同代scope变化。仅剩第4次≤2400s。当前实际ROS/Gazebo已空闲，离线补0.22m规划净空优先、原0.15m安全路径回退，保持执行/恢复余量和上限；117 Python与新增净空/窄道回退检查通过，隔离编译中。旧基线历史不变，最后一次后仅验收/报告/保全/上传。

2026-11-17 liveness第3/4启动：719984e已推送，117 Python/64 C++及638部署指纹含505旧保护/133新源码通过。每次派发冻结完成范围；基于实测twist先制动再原地转向、先消除转向残余再直行，保持原余量/占据/未知和速度上限。冻结run03_frozen.sh，每次含启动收尾≤2400s，运行中不改源库；之后最多余1次，旧基线历史保留。

2026-11-17 liveness第2/4诊断中止完成：708.838总wall、775.20m²/9.951%、无95/T95；最后ACK/接触以result验收，剩2次。发现同一version/dispatch的scope随更新变化（15个派发，最多11种digest/8至52格），完成目标漂移；一车近墙5cm恢复余量不足。即将离线固定每次派发任务语义与转向前停稳，不放宽车身占据/未知门槛；无仿真后方可修改及编译。旧基线和历史保留。

2026-11-17 liveness第2/4启动：e6fee0d已推送，112 Python/64 C++、637指纹含505旧保护/132新源码及独立编译通过。命令跨通道最多250ms等待保留STOP租约门槛；原生车身无解时仅尝试同任务本车已知自由图接近路线，4保存场景3通过1仍无解。冻结run02_frozen.sh，运行中不改源库，每次含启动收尾≤2400s，之后最多余2次，基线历史保留。

2026-11-17 liveness第1/4已完成诊断中止：总wall558.004s、探索476.599s、143.52m²/1.842%、26.940m，无95/T95；最终双车停止ACK通过。图应用最大4.02ms、反馈排队30.76ms、计划26.70ms，无崩溃；发现目标先于同序任务命令到达执行器的实证，正离线核验有界等待和同任务已知自由接近路径回退。仅剩3次，每次≤2400s；基线及历史不变，当前无仿真。

2026-11-17 liveness第1/4已启动：231f91c已推送，112 Python/59 C++、70真实消息差分及636指纹含505旧保护/131新源码通过；独立RelWithDebInfo原生/Python构建和Action ABI核验通过。冻结codex/work/topology_liveness_20261117/run01_frozen.sh，≤2400s含启动收尾，运行中不得改源/库。原成功单机04/Old dual02与全部历史保留；权威TOPOLOGY_LIVENESS_LIMITS_20261117.json，后续最多剩3次，不自动补跑。归属看SIMULATION_LOCK.json和实际进程。

2026-11-17 liveness离线阶段0/4：实际STG vecS图类型已复现旧坐标引用heap-use-after-free，改值传递后ASan通过；修空骨架未初始化坐标/历史单子链循环/闭区间索引和conn_num赋值。跨任务入口15-60s退避、仅实际ROUTE提交派发、图copy-on-write关联边校验/摘要缓存已实现；110 Python、原57 C++及新增2断言通过；11107记录100心跳中位117.726ms降为0.228ms，70真实消息新旧接受拒绝/状态/摘要一致。独立liveness_native RelWithDebInfo编译中，尚未仿真/未消耗额度；待编译/旧505指纹/部署源码一致核验与Git提交后冻结01。禁止其他会话占用运行/编译空间，旧181保护文件、历史及1221上一轮raw保留。

2026-11-17新有限授权：先离线修复跨任务重派、拓扑积压和原生SIGSEGV，再最多4次新Scene4双机，每次含启动收尾wall/sim≤2400s，失败中止计数；权威TOPOLOGY_LIVENESS_LIMITS_20261117.json，0/4。新liveness_native/liveness Python空间；旧scope全部保持closed，旧基线和历史不变。当前本会话独占，离线通过、隔离编译和实际进程核验后方可运行冻结脚本。

2026-11-17 STOP/ACK派发与近墙恢复本轮4/4已结束关闭（当前停止入口）：01诊断中止562.901总wall，701.76m²/9.008%；02覆盖停滞709.889总wall，834.08m²/10.707%；03原生planner SIGSEGV(-11)导致required栈退出234.186总wall、149.60m²/1.920%，最终双车ACK失败，保留失败；04 coverage_stagnation_240wall，总wall974.641s、探索wall893.919s、732.96m²/9.409%、166.803m，最终ACK{'robot_1': True, 'robot_2': True}。本轮没有达到并集95%/有效T95，不能证明比单机04(853.085s/1212.650m)或Old dual02(976.358s/1872.592m)更快更好；原成功基线继续选用，候选不晋升。消除空闲PCI STOP风暴、在途ACK/epoch缓存、有限换nonce重试、优先STOP单拥有者调度、≤3m已知自由退离/终点朝向和目标时钟容差；仍有任务/执行重派、图处理积压与源状态过期停车、重复探索。SIGSEGV根因没有调用栈证实修复，最后仅补退出隔离/原生PID健康/致命栈诊断。99 Python/57 ASan/UBSan C++、498指纹含371旧保护、177保护文件/12823旧历史元数据/990+1157旧rawSHA、旧56/新36程序归档与四次121/122/125/127源配置-Git核验通过；算法687e867，报告及审计55b704954b96bb1003343d5c99903a4b72219d24已推送并远端核验。主Git与本分支干净，ROS/Gazebo及11311/11312/11345空闲，锁idle。独立dispatch_native/dispatch Python空间保留不替换旧空间；全部历史保留。权威TOPOLOGY_DISPATCH_LIMITS_20261117.json为4/4 closed，禁止第五次、补跑、原生地图重放或继续算法修改；后续须用户新的明确有限授权。“额度恢复”没有重置实验次数。报告codex/outputs/Scene4_STOP_ACK派发与近墙恢复验证报告_20261117.md/.html，证据codex/work/topology_dispatch_20261117，收据TOPOLOGY_DISPATCH_COMPLETION_20261117.json。

2026-11-17 dispatch第4/4已启动（本轮最后一次）：687e867已推送，99 Python/57 C++、隔离编译和498指纹含371旧保护/127新源码通过。补planner退出时保留里程计、六个原生PID启动时间健康监视与致命栈诊断；未宣称SIGSEGV根因已修复。冻结codex/work/topology_dispatch_20261117/run04_frozen.sh；≤2400s含启动收尾。额度4已满，无第五次/补跑/原生重放，运行中不改源库；结束后只验收、报告、保全和上传。原成功基线及全部历史保留。

2026-11-17 dispatch第3/4退出：robot1原生planner SIGSEGV(-11)，required栈整体退出导致里程计断流，最终双车停止ACK失败，不能隐去。总wall234.186s/探索144.180s，149.60m²/1.920%，30.749m，无非地面接触，无95/T95。优先反馈这段最大排队0.0382s/规划0.0323s、ACK接受8条、无STOP重试，仅有限短程证据。无core/调用栈，未宣称修复SIGSEGV。正离线补planner退出隔离/PID启动时间监视/致命栈诊断，99 Python/57 C++通过，编译中；最后余1次≤2400s，03原始失败不覆盖。

2026-11-17 dispatch第3/4启动：91f5d6b已推送，95 Python/54 C++及496指纹含371旧保护/125新源码通过；新协调器单拥有者优先STOP队列/wall调度并记录ACK拒绝与队列延迟，目标头20ms时钟容差。冻结codex/work/topology_dispatch_20261117/run03_frozen.sh，运行中不改源/库。03之后最多余1次，不重置额度，全部历史保留。

2026-11-17 dispatch第2/4已结束：总wall709.889s，探索627.278s，834.08m²/10.707%，172.718m，覆盖停滞240秒结束，无95/T95；无非地面接触，最终双车ACK通过。期限内多条新鲜STOP证明仍未确认，当前离线补单拥有者优先反馈队列/wall调度及20ms目标时钟投递容差，95 Python/54 C++通过，正在隔离编译。剩2次≤2400s，未启动第3次。基线/历史不变，不能因“额度恢复”重置次数。

2026-11-17 dispatch第2/4已启动：9fc6c7f已推送，90 Python/48 C++检查通过，独立编译及493指纹含371旧保护与122当前源码一致。补STOP证明新鲜重发、一次换新nonce超时重试、无位移EXECUTOR_STOP冷却和身份绑定拒绝诊断。冻结codex/work/topology_dispatch_20261117/run02_frozen.sh，运行中不修改源/库；每次≤2400s含启动收尾。原单机04/Old dual02及01全部原始证据保留，归属见锁。

2026-11-17 dispatch第1/4诊断中止，总wall562.901s／探索476.795s，701.76m²／9.008%，133.735m，无95/T95，无非地面接触，双车最终nonce ACK通过，实际运行清空。发现已停车证明未被协调端确认而双fault，以及无位移EXECUTOR_STOP重派。当前离线补充新鲜STOP证明重发／最多一次换新nonce重试／固定派发起点无进展冷却／结构化执行拒绝反馈；90 Python与48 C++ ASan/UBSan通过。仅剩3次≤2400s；第2次尚未启动，待隔离编译和指纹核验。旧基线及全部历史保留，禁止复用01目录。

2026-11-17 STOP/ACK派发与近墙恢复第1/4已启动：6e845f2已公开推送；84 Python与48 ASan/UBSan C++检查通过，保存地图2m退离及231采样跟踪通过。独立dispatch_native/dispatch Python构建，492指纹含371旧保护及121新源码通过；原主Git、177保护文件、12823历史元数据、990+1157旧rawSHA不变。冻结脚本codex/work/topology_dispatch_20261117/run01_frozen.sh，最多4次每次含启动收尾wall/sim≤2400s；运行中不得修改源或库，归属见SIMULATION_LOCK.json及实际进程。旧基线和旧scope不变；权威TOPOLOGY_DISPATCH_LIMITS_20261117.json。

2026-11-17新授权：离线修复STOP/ACK与任务派发重试环、近墙短恢复后，最多4次新Scene4双机，每次含启动收尾总wall／sim≤2400s，失败／中止计数；新权威TOPOLOGY_DISPATCH_LIMITS_20261117.json，0/4。旧所有scope保持closed，旧基线、结果和wall原生空间均保留；新dispatch_native／dispatch Python空间。先离线通过、核对锁和实际进程，再运行冻结脚本，不自动补跑。

2026-11-17近墙目标／转向／跟踪候选4/4已完成并关闭（当前停止入口）：01/02/03诊断中止，总wall307.241/679.335/559.246s，最终覆盖5.995/12.264/4.837%；04由240秒覆盖停滞守卫结束，总wall484.159s、探索403.276s、459.20m²／5.895%、49.662m。四次均无非地面接触、最终双车nonce停止ACK通过，但全部无95%／T95，不能证明比单机04（853.085s／1212.650m）或Old dual02（976.358s／1872.592m）更快／更好，候选不晋升。完成车身SE(2)接近点／短前缀、实测朝向格点、认证顺序跟踪、最终制动门控、0.05m余量低速短退离及验证导航历史保留；仍有短恢复无解和全队STOP／空路径重试导致派发活性问题，纯Python6轮时序反例已复现，非新仿真。正常最大平移2m/s，转向／跟踪控制律有变化，严格对照边界见报告。76项Python／33项ASan/UBSan C++通过；367指纹含269旧指纹、173保护文件、12823旧历史元数据、990上轮rawSHA、1157本轮rawSHA、旧28／新28程序归档核验；四次96/96/98/98源配置与各自Git提交原始字节一致。最终算法80f0805，报告／审计d16e0d6502d7c78e3e4e8d936210c15b85314144已推送并核验，主Git及本分支干净。原单／双机选用、旧全部scope与历史不变；独立wall_native/wall Python候选保留，不替换旧库。权威TOPOLOGY_WALL_LIMITS_20261117.json：4/4 closed，禁止第五次／自动补跑／原生重放或继续算法修改；后续新在线须用户新明确有限授权。ROS／Gazebo与11311/11312/11345空闲，锁idle。报告codex/outputs/Scene4近墙目标转向与轨迹跟踪修复验证报告_20261117.md/.html；证据codex/work/topology_wall_20261117，收据TOPOLOGY_WALL_COMPLETION_20261117.json。

2026-11-17新授权：先离线定位／修复近墙目标、转向与跟踪触墙，再最多4次新Scene4双机，每次含启动收尾总wall／sim≤2400s，失败／中止计数；权威TOPOLOGY_WALL_LIMITS_20261117.json，0/4。独立wall_native／wall Python候选空间，不覆盖前阶段。旧所有scope保持closed，原单机04／Old dual02和全部原始结果保留。运行前核对锁及进程，当前仅本会话控制。

2026-11-16交通预约／让行验证4/4关闭（最新停止入口）：01启动时钟竞态20.661s；02无路线199.953s、03门控阻断219.306s诊断中止；04补本车地形／UFO观测盲区后执行17.315m、覆盖97.12m²／1.2467%，总wall522.266s，robot1前左轮接触grey_wall_short_clone_1墙体安全中止。四次均无95%／T95，不证明更快／更好，不能以短路程／短中止时间当效率提升。04记录五状态访问、259规划前缀接受／7执行接收、12让行停稳证明，未见RETREAT；539规划拒绝（307当前占据、195转向不足等），近墙／控制跟踪闭环仍失败。02／03最终Action ACK失败保留，04最终双车nonce ACK通过、2s停车漂移约1.63e-7／8.18e-5m，不抹去碰撞。54项Python、22项本轮C++离线检查；新planner编译成功有既有上游警告；269指纹／172保护文件／12823原历史／990新原始文件SHA／28执行程序归档核验。旧单机04（853.085wall、1212.650m）和Old dual02（976.358wall、1872.592m）仍选用，未晋升新候选。最后算法代码b505e98，报告／证据4b6d23eecaa3d9c25ad489328107f09ae7d5f39c已公开推送并核验，主Git与本分支均干净。新候选空间/opt/stgplanner/team_topology_traffic_native_20261116_ws及team_topology_traffic_final_20261116_ws，原空间保留。报告codex/outputs/Scene4拓扑协同交通预约与让行验证报告_20261116.md/.html；本机证据codex/work/topology_traffic_20261116，收据TOPOLOGY_TRAFFIC_COMPLETION_20261116.json。TOPOLOGY_TRAFFIC_LIMITS_20261116.json已4/4 closed，旧scope仍closed；锁idle、ROS／Gazebo／11311/11312/11345空闲。仅验收、报告、保全／恢复已测成功配置；不再修改算法、第五次仿真、原生重放或复测。后续必须用户新的明确有限授权，先核对锁／进程，不复用旧结果目录。

2026-11-16交通验证04/4运行中（勿重复启动）：b505e98候选使用独立traffic_native planner＋traffic_final Python，CPP22检查／Python54及269指纹通过。已解除地形盲区启动阻塞，出现路径接受和双车位移；目前约96m²／1.23%，近墙占据／转向门控重复拒绝，尚无95%或T95。冻结脚本codex/work/topology_traffic_20261116/run04_frozen.sh，运行归属以SIMULATION_LOCK.json实际PID为准；此次结束后无第五次或自动补跑，保留单机04／Old dual02与前三次原始数据。

2026-11-16交通验证当前3/4已结束：01时钟启动守卫误触发20.661s；02通过初始化但未派发原生路线，199.953s诊断中止；03根挂接／ACK即时派发修复后进入原生1/3/4/5，仍被执行车体门控阻断，219.306s诊断中止，三次无新T95。03地形观测显示车身周围约1.6m无回波，本车UFO已有自由证据；正构建独立team_topology_traffic_native_20261116_ws，补本车两层观测一致性及门控原因。54项Python、8项新融合／障碍／未知＋14项既有前缀C++ ASan/UBSan通过。第四次尚未启动，余1次≤2400s，不加第五次；运行前看TOPOLOGY_TRAFFIC_LIMITS_20261116.json和锁／实际进程。前三次原数据保留，01—03代码已推送至07916ce。

2026-11-16新授权：拓扑候选交通预约／让行，先离线再最多4次双机Scene4，每次总wall／sim≤2400秒，失败／中止计数。新权威TOPOLOGY_TRAFFIC_LIMITS_20261116.json，当前0/4，旧全部scope仍closed。同2m/s、0.4m独立源覆盖并集、7790m²分母／7400.5m²阈值，对照单机04和Old dual02；独立代码分支feat/multi-robot-topology，保留成功基线／前两阶段候选和全部历史。运行前核对锁／实际进程，不因恢复会话重复启动。

2026-11-16五状态任务约束／停止ACK增量完成（仅离线）：最新用户要求继续原生接入、停止确认和超时，不启动仿真。独立分支feat/multi-robot-topology已推送75e3cd4／34ac731／66b9b0f／53bae2b，远端HEAD 53bae2ba695055cb404b2dc093382c6086c0b2a7已核验，当前公开仓库获用户许可；主Git与成功单机04／Old dual02仍保留。新bundle /opt/stgplanner/team_topology_native_task_20261116_ws：原Initialize／planning五状态约束视图、未分配历史恢复、本车自由入口接近带、执行者观测完成、会话／版本／dispatch租约、独立最终速度门控、nonce停车证明及单调超时／停滞反馈。修正全局Empty填充值冒充观测、路径数组检查、邻居像素边界及回溯／地图外碰撞缺失返回。46项Python＋51项ASan/UBSan C++检查通过，五包最终build_08成功且无警告；101源／配置与Git及WSL一致，新包／Action／库解析通过。172保护文件、12823历史结果清单／大小／mtime、6原生程序／库及首阶段70源／2二进制未变。新仿真／ROS节点／原生地图重放均0，无新95%／T95；旧所有scope继续closed。新候选仍缺旧run.py完整交通预约／让行，物理停车、五状态在线访问、双车避让及持续95%未验收；图精确关联／任务重复和多车部分观测合并完成仍有限。报告codex/outputs/STGPlanner五状态任务约束与停止ACK离线实施报告_20261116.md/.html，证据codex/work/topology_native_task_20261116，Git内multi_robot/evidence/native_task_offline_20261116，收据TOPOLOGY_NATIVE_TASK_COMPLETION_20261116.json。锁idle，ROS／Gazebo及11311/11312/11345空闲。下一步如需在线，须新的明确有限次数／时限授权，先检查锁／进程，用新栈和整个新ABI；不能直接旧run.py或替换成功对照。

2026-11-16拓扑协同首阶段已实施（仅离线）：用户授权共同world／完美通信的拓扑融合、连通任务、图距离分区与隔离编译，明确不启动仿真，并允许推送当前公开GitHub仓库。独立工作树codex/worktrees/multi-robot-topology，分支feat/multi-robot-topology；已推送2f6d6de／65539fa／37d4b41／5af86c0，远端HEAD已核验。52文件成功planner隔离导入；新增图增量／精确共同路径点融合、free/unknown任务及边界入口、图距离分配／版本交接、ROS适配和本车车体前缀门控。20项Python＋14项C++检查通过，独立/opt/stgplanner/team_topology_offline_20261116_ws两个包编译成功，70源码／配置与WSL一致。172保护文件、12823历史文件及6程序／库不变，主Git干净。未启动ROS／Gazebo／原生重放，无新95%／T95；旧额度全closed。注意新模式保留STG构图及控制接口，但未完整接入原五状态局部选点；ACCEPTED不是物理停车ACK；精确匹配可能漏连、摘要差异仍可能重复任务，不能称已证明更快。报告codex/outputs/STGPlanner拓扑协同首阶段离线实施报告_20261116.md/.html，证据codex/work/topology_implementation_20261116。下一步先查局部任务约束／执行器停止与规模化离线剖析；新在线试验须另有有限授权。

2026-11-16用户澄清分配范围（覆盖此前“三必需／四模式”表述）：距离贪心、MinPos、MDVRP及图Voronoi均仅为候选参考，不要求全部实现或保留策略模式；以实测效果选择最终方法。方案已修正全量策略实现／试验要求，暂优先验证连通任务＋图距离分区＋完成交接；未证明它最优，其他候选仅按具体问题需要引入。本次仅改方案／调研收据／交接，无算法修改、编译、新运行或Git推送；旧基线及试验额度不变。

2026-11-16补充GVP-MREP：按用户新增参考，核对IROS 2024论文2408.05808v1及MIT公开代码f5865b9c9c39e9d85095555f3e04b4fa349fce40的LocalGVP／GlobalGVP和图消息。现有方案增加独立graph_voronoi第四对照，保留距离贪心／MinPos／MDVRP，不默认为三者添加分区前置；采用可通行图距离、连通任务入口、区内优先／合法跨区协助，任务承诺与迟滞为单独适配。补充分区抖动、负载不均、公共瓶颈及等价退化边界和消融。仅更新方案及调研存档，未改算法／编译／仿真／重放／Git提交推送；成功配置、全部历史和旧试验限额不变。下一步仍先离线实现隔离及接口，运行须新有限授权。

2026-11-16新方向方案：先读拓扑融合与任务分配优化方案_20261116。第一步共同world＋完美通信；第二步估计定位／跨车回环，通信距离和字节预算为后续仿真可切换项。用户要求每个完成的逻辑修改加必要注释、记录改动／原因／参考／验证并push私有新分支。先用独立工作树有选择地纳入成功源码，保留旧基线、历史、主分支／标签；旧工作树脏内容不可整体提交／清除。当前仅调研设计，无新试验授权额度；全部旧scope仍closed。

2026-11-07原论文核验补充：讲解见codex/outputs/STGPlanner原论文方法与路径执行讲解_20261107.html。注意原文窄分支优先与作者代码距离优先存在差异，原文主策略不要求每轮显式gain最大化；不要将当前源码描述成论文逐项完全复现。配置／限额未改，无新试验。

2026-11-07文档补充：方法说明见codex/outputs/STGPlanner双车协同探索方法说明_成功版本.html/.md，按原有／新增／修改区分，严格对应已恢复成功配置。未启动试验或修改算法；当前选择仍以ACTIVE_SCENE4_BASELINES.json为准，所有scope保持closed。

## 2026-11-05 成功版本已恢复（最新入口）

先读STATUS、ACTIVE_SCENE4_BASELINES.json及SCENE4_SUCCESS_RESTORATION_20261105.json。用户本次要求回到成功单机04/Old dual02并整理修改前后，没有新增实验授权。当前选择dual_robot_exec_repair/dual_robot_scene4_validation源码与/opt/stgplanner/dual_robot_exec_repair_ws原成功库，单机72/双机70源码及5个指定二进制/库均匹配归档；codex/baselines/scene4_success_20261105的两个env只设置环境、不执行试验。原主仓库核心源码仍为原单机锚点，不应在项目根git init或把协同overlay误认为主仓库已覆盖。

所有历史scope保持closed；不得直接重跑旧run.py、旧frozen launch或复用原结果目录。后续失败候选与全部数据保留，未混入成功基线；后续潜在内存缺陷修复也未混入旧成功库。报告codex/outputs/STGPlanner成功版本恢复与代码实验证据报告.html，逐行代码及证据在scene4_success_restore_20261105。恢复未启动仿真/原生重放/编译，未修改算法；本机双机wall与总路程仍劣于单机，只有sim T95下降。若未来授权新测试，先核对锁/实际进程，再使用新的有限scope与全新结果名。

## 2026-11-05 wall_recovery 4/4关闭（最新入口）

先读STATUS、SCENE4_WALL_RECOVERY_COMPLETION_20261105.json和新报告。本轮全部4次计入，无新95/T95，目标未达成；01/02控制链中止、03/04启动失败，近墙/接触仍未有效验收。ROS空闲，全部历史与原生对照保留。禁止第五次、原生地图重放或继续算法修改；仅验收/离线报告/交接或恢复已测试配置，新实验须用户新的明确有限授权。旧所有scope继续closed，Old dual02成功入口不被失败候选替代。

## 2026-11-05新授权：近墙停滞恢复与接触修复

先读STATUS及DUAL_ROBOT_WALL_RECOVERY_LIMITS_20261105.json。当前0/4，先离线，最多4次总wall/sim≤2400秒，含失败/中止，无自动补跑。代码dual_robot_wall_recovery，先复用冻结runtime_repair原生库，不在旧WS重编译；新实验独立wall_recovery_scene4_20261105结果名。旧所有scope保持closed，保留全部历史，启动前检查锁和实际进程。

## 2026-11-05 runtime_repair 4/4验收关闭（最新入口）

先读STATUS、SCENE4_RUNTIME_REPAIR_COMPLETION_20261104.json和本轮报告。限额4/4关闭，无第五次/原生地图重放/算法续改。仅允许验收、离线报告/交接或恢复已经测试的配置；任何新实验须用户新的明确有限授权。旧所有scope仍closed，历史与8个原生对照二进制保留，最新交付与04一致，Old dual02仍为旧成功入口。

## 2026-11-04新授权：原生运行与近墙恢复修复

先读STATUS和DUAL_ROBOT_RUNTIME_REPAIR_LIMITS_20261104.json。当前03/4启动、01/02诊断中止保留，03使用verified_native软任务偏好，余04一次；先核对锁和实际进程，不重复启动；双机≤2400秒；失败/中止计入。独立代码dual_robot_runtime_repair和新native workspace，全部旧scope保持closed。不得复用旧结果名或改写旧库；运行前查锁及实际进程，本会话独占。

## 2026-11-04区域补验4/4关闭（最新停止入口）

先读STATUS、SCENE4_REGION_FOLLOWUP_COMPLETION_20261104.json和新报告。新scope4/4结束，01触墙、02/03停滞诊断、04原生SIGSEGV/停止ACK失败，未新增95%或T95；全部原始证据与基线保留，原生8个对照二进制未变。只允许验收、离线报告/交接或恢复已测配置，不自动新仿真、原生地图重放、第五次或继续改算法。任何新试验需用户明确有限授权、核对锁和实际进程、使用全新结果名。失败候选保留，不替换成功入口；无实际在线交接/挡路后退验收样本。


## 2026-11-04区域补验当前入口
先读STATUS、DUAL_ROBOT_REGION_FOLLOWUP_LIMITS_20261104.json和锁/实际进程。新scope已用2/4，03准备中；01触墙、02诊断停滞，无T95。全部旧scope仍closed。本会话独占，不因恢复会话重复启动或重用目录。余2次≤2400秒。


## 2026-11-04新授权：区域优化补验与继续优化

最新授权为DUAL_ROBOT_REGION_FOLLOWUP_LIMITS_20261104.json，最多新增4次、每次≤2400秒，启动失败/中止计入。当前0/4；先离线，再原配置修正断言复测。独立代码dual_robot_region_followup，首次复用旧region_opt库且不改旧库，后续原生修改仅新followup_ws。所有旧scope仍closed，不能把新scope当旧05。运行前检查STATUS/锁/实际进程，唯一会话控制。


## 2026-11-04区域优化4/4关闭（最新停止入口）

先读STATUS、SCENE4_REGION_OPT_COMPLETION_20261103.json和新前沿区域优化报告。01/02/03中止、04启动误检，无新增95/T95，所有历史SHA保持，ROS/端口空闲。只允许验收、离线报告/交接或恢复已测配置，不自动第05次、原生重放或继续调算法。当前run.py比04冻结源码仅修正错误消费者断言，6项离线反例通过但未在线复测。进一步试验需新的明确有限次数授权；所有旧scope不重置。


## 2026-11-04恢复：原区域优化额度剩余1次

先读STATUS及DUAL_ROBOT_REGION_OPT_LIMITS_20261103.json。前三次诊断中止均已计数，03=87.6015%、无T95，安全停车/清理审计通过。v4离线61项Python与原生契约通过，原生库编译成功；只允许原scope第04次≤2400秒，不新增第05次、不重置旧scope。新报告与历史保留验收完成后关闭本scope。


## 2026-11-03区域协同优化（当前授权）

新scope DUAL_ROBOT_REGION_OPT_LIMITS_20261103.json，最多新增4次、每次≤2400秒，失败/中止计入。当前0/4，先离线检查，新代码dual_robot_region_opt与独立native workspace；同Scene4/2m/s/原评分并集95%与T95。对照冻结single04及dual_validate01/02，不重跑旧scope。旧所有限额保持closed。运行前核对STATUS/锁/实际进程；本会话独占。


## 2026-11-02双机验证完成于2/4（最新停止入口）

先读STATUS、SCENE4_DUAL_VALIDATION_COMPLETION_20261102.json及Scene4双机并集95与T95验证报告。新scope主动完成于2/4，余2次未启动，不是额度耗尽。两次双机95%且T95=734.040/701.047sim，较04单机805.116sim快8.83%/12.93%；但wall和总路程更高，不能称整体更优。两次24项审计均通过，全部基线/历史SHA保持。代码dual_robot_scene4_validation，复用04原生库，无重编译；只在双机分支制动预留改2/2，离线空间分区候选未启用。当前scope已closed/blocked，仅验收/报告/已测配置恢复，不自动新仿真/原生重放/复测或改算法。后续新试验需用户明确有限授权、核对锁与进程并用全新目录，不重置任何旧scope。


## 2026-11-02新授权：04单机冻结对照的双机验证

新scope DUAL_ROBOT_SCENE4_VALIDATION_LIMITS_20261102.json，最多4次、每次总wall/sim≤2400秒，失败/中止计入。先离线核验，再双机并集95%/T95，对照exec_stg_scene4_20261102_04_single（805.116sim）。旧scope不重置，原生库不重编译；代码dual_robot_scene4_validation，新的dual_validate_scene4_20261102_XX_dual目录。只在双机专用让行模型把制动预留8/10改为2/2，其余控制与评分完整代码、core/progress、原生二进制及robot1物理/局部控制配置与04逐项核验。唯一会话01a18661-03d1-7722-b65f-e6257e8ab382，运行前检查锁和实际进程。


## 2026-11-02执行修复4/4已封顶（最新停止入口）

先读STATUS、EXEC_REPAIR_STAGE_COMPLETION_20261102.json和Scene4近墙终点停滞反馈与双机让行修复报告。新scope4/4结束，01碰墙、02/03初始化停车失败、04单机95.0531%且T95=805.116sim；没有本轮双机T95或同版本性能配对。候选dual_robot_exec_repair当前与04冻结源码/二进制一致，失败轮速PID已撤回，原单机基线/全部历史保持。仅验收/报告/已测配置恢复，不自动新仿真/原生重放/复测或改算法；未来新试验需用户明确有限授权、检查锁和实际进程并使用全新结果名。未进入下一阶段。


## 2026-11-02执行闭环修复新授权

用户明确授权新scope DUAL_ROBOT_EXEC_REPAIR_LIMITS_20261102.json，最多4次、每次总wall/sim≤2400秒，失败和中止计入。先离线检查，再同版本单机95%回归及双机并集T95。代码dual_robot_exec_repair，隔离库/opt/stgplanner/dual_robot_exec_repair_ws。旧所有scope封顶不变，历史原始结果保持，唯一会话01a18661-03d1-7722-b65f-e6257e8ab382控制。已准备但尚未reserved的01_single不是一次正式试验；不得重跑prepare覆盖目录。最新次数/运行状态以STATUS、限额JSON、锁与实际进程为准。


## 2026-10-30 STG恢复四次已封顶（最新停止入口）

先读STATUS、STG_RESTORE_STAGE_COMPLETION_20261030.json和Scene4原生探索恢复与单双机T95优化报告。新STG_RESTORE scope4/4结束，不追加仿真/原生重放/算法修改，不进入新阶段；所有旧scope仍封顶。02单机95%已恢复，03诊断中止，04实际T95/覆盖与局限以报告为准。04库只增加双机原生地图同步入口，32项关闭功能执行保持契约通过但未重跑候选单机，不能称同二进制复测。原单机默认链/全部旧证据保持；运行前需新的明确有限授权、查锁与实际进程、使用新目录。04重复前沿的执行可行性/阻塞反馈是下一修复重点，不以重复发目标或health通过当作协同更优。

## 2026-10-30 原STG主线恢复（最新授权覆盖旧scope停止入口）

用户已授权DUAL_ROBOT_STG_RESTORE_LIMITS_20261030.json：最多新增4次，每次总wall/sim≤2400秒，失败/中止计入；先单机95%回归，再双机。代码benchmarks/dual_robot_stg_restore，原生overlay /opt/stgplanner/dual_robot_stg_restore_ws，当前会话独占。所有旧scope仍封顶，不能重置旧账。先读STATUS/锁/实际进程再执行；不触动原单机/TARE/FAEL/GBP2。单机原生层级规划不受团队偏好影响；双机在原生分支和UFO前沿选择中加优先级，保留回溯和显式原生fallback，不将fallback计为排他归属任务。两机本地地图独立，完美任务/位姿通信，独立旧ABI评分器做并集。

## 2026-10-30 原生Scene4单/双机停止入口

先读STATUS和Scene4双机器人持续探索与T95对照报告。DUAL_ROBOT_NATIVE_SCENE4_LIMITS_20261029.json已4/4封顶，03双机55.9918%、04同版本单机71.4126%，均无T95；原单机760.1sim秒95%基线保留。结构原生约束/持续调用已运行，但有效全空间覆盖与性能目标未达成，不能当完成版。字面RapidCover类不是本次活动入口；03/04用的是新增HeriGraph团队前沿分支。

不追加仿真、原生重放或算法改动；旧所有scope限额保持。代码独立benchmarks/dual_robot_native_scene4，新库/原始目录/源码/二进制均有冻结记录；prepare/run已用名不得重用。后续需要新的明确有限授权，应先保留原STG主线做单机95%回归，再处理有效覆盖任务/收益/完成反馈与协同分配。只读验收和交接入口NATIVE_SCENE4_STAGE_COMPLETION_20261030.json。


## 2026-10-29 S4 C0/C1补验停止入口

先读最新STATUS和Jackal双机器人S4补验报告。DUAL_ROBOT_S4_ACCEPTANCE_LIMITS_20261029.json已2/2封顶，原S4四次结果/限额和全部旧阶段保持；不追加第三次、不进入S5、不原生重放。代码benchmarks/dual_robot_s4_acceptance，算法七文件复用原S4-04通过版本，原始dual_stgp_20261029_s4_acceptance_05/06。每轮implementation与模块路径/SHA为实际源码依据，不复用已用运行名。应用层功能覆盖不等于双机性能优势、完整STG或四足验证；后续新试验仍须明确有限授权。


## 2026-10-29 S4四次试验停止入口

先读STATUS与Jackal双机器人S4受限通信与断联恢复报告。DUAL_ROBOT_S4_LIMITS_20261029.json已4/4关闭；保留C0/C1失败和全部旧结果，不补跑，不进入S5，不原生重放。代码benchmarks/dual_robot_s4，原始dual_stgp_20261029_s4_01至04；每轮implementation为实际源码，生成器仅过程记录不可盲目执行。S4为应用层投影地图/任务同步原型，未证明双机性能优势或完整多机STG完成。新试验须明确有限授权，旧所有scope限额不重置。


## 2026-10-29 S3四次补验停止与恢复入口

新DUAL_ROBOT_S3_ACCEPTANCE_LIMITS_20261029.json已4/4封顶，原S3六次、S1/S2及GBP2限额都保持；不追加试验，不进入S4，不原生重放。先阅读最新STATUS和Jackal双机器人S3补验与修复报告；后续仅离线审阅/交接，新试验须用户明确有限授权。原getNode(Code)叶查询问题仅在新观察器导出端绕过，旧原生库不改；不得误把新执行覆盖层当作旧基线库。补验代码独立benchmarks/dual_robot_s3_acceptance，结果dual_stgp_20261029_s3_acceptance_07至10。旧prepare与已用run_a命令不可重复执行或重用运行名。


> 2026-10-28用户已明确恢复GBP2面积提升与机制验证；本会话独占运行/代码。TARE后续完成并保持原版。旧历史命令不是其他会话的自动执行授权。

## 新会话怎么开始

在STGPlanner项目中创建一个**全新会话**，不要复制完整旧聊天。首条可直接粘贴：

> 请先读取D:/STGPlanner/AGENTS.md、D:/STGPlanner/codex/STATUS.md和RUNBOOK.md，只汇报当前状态与本会话负责范围，暂不启动仿真。

用户明确恢复后，实验会话可用：

> 恢复GBP2验证。先读取项目交接文件，保留06用户中止数据，为新一轮分配新运行名，完整验证95%目标后再更新报告和私有分支。

建议按任务开短会话：①算法与长测；②报告与论文对照；③后续新功能。多开本身不会把会话变成共享完整记忆。共享依据是文件、Git、原始结果和简短阶段交接。不要同时让几个会话操作同一仿真、同一代码文件或切同一个工作目录的分支。

## 启动前核对

```powershell
Get-Content D:/STGPlanner/codex/STATUS.md
Get-Content D:/STGPlanner/codex/SIMULATION_LOCK.json
git -C D:/STGPlanner/catkin_ws/src/STGPlanner status --short
git -C D:/STGPlanner/catkin_ws/src/STGPlanner log -4 --oneline
wsl.exe --list --running
```

2026-10-27用户已在“STGPlanner 报告与论文对照”明确恢复测试；本轮由算法与长测会话01a17c85-9d73-7573-885c-a95dbbc4abbf独占仿真及共享代码/状态写入，报告会话只读。具体运行状态以STATUS.md和SIMULATION_LOCK.json为准，其他会话不能因本清单启动第二套仿真。每次取得控制权前检查实际进程，确认没有其他会话持有仿真；再把锁记录state设为running、owner_thread和trial设为本会话。结束后更新为idle/paused，并写结果路径。锁文件是协作约定，不是操作系统强制互斥。

## 用户明确恢复后的长测示例

无需因迁移重新安装。先确认最新代码、原生编译指纹和配置，必要时再编译。每次采用新目录，禁止覆盖任何已有运行（尤其06/07/08/09）；示例10也须先检查名称是否已占用。

```powershell
git -C D:/STGPlanner/catkin_ws/src/STGPlanner branch --show-current
# 修改源码后才按需重建；正在长测时不得执行：
wsl.exe -d STGPlanner-Ubuntu20 -u root -- bash /mnt/d/STGPlanner/benchmarks/build_progress_repairs.sh gbp2
# 必须先确认本专用发行版没有别的会话正在使用，才能终止并重启：
wsl.exe --terminate STGPlanner-Ubuntu20
wsl.exe -d STGPlanner-Ubuntu20 -u root -- bash /mnt/d/STGPlanner/benchmarks/run_benchmark.sh gbp2 --name repair_formal_gbp2_10 --limit 2400
```

运行前固定选择并保存manifest/config。运行后看result.json、metrics.jsonl、events.jsonl、known_plane_cells.csv、原生日志和停车验收，不能只看是否生成路径。06不能从1082秒原地续算正式试验。

## 报告工具位置

D:/STGPlanner/codex/work保留最新未发布工具草稿，D:/STGPlanner/benchmarks有已部署工具。旧对话脚本的相对路径已随codex/work和codex/outputs迁入；使用前读STATUS中的待办，不要无条件批量运行。

完成新正式运行且整理选择文件后：Linux执行analyze_progress.py、plot_progress.py；Windows执行make_progress_report.py --output D:/STGPlanner/codex/outputs，更新旧报告入口，pandoc生成独立HTML；stage_progress.py归档。正式发布前核查模板不再写06为最终完成，所有验证通过。

## 每次交接写什么

只补必要信息：目标/暂停或运行状态、当前分支与提交、修改文件、测试命令与结果、正在运行的PID/试验名、未解决问题、下一步。状态以最新文件和实际进程为准；历史文件不是当前运行指令。

## 官方依据

AGENTS.md用于持久项目指导，官方说明：https://learn.chatgpt.com/docs/agent-configuration/agents-md 。本项目用短AGENTS加独立状态文件，避免将全部实验历史塞入自动加载上下文。迁入项目不能扩大单会话上下文或保证不发生其他中断。

## 阶段完成后的交接入口

先读SCENE4_STAGE_COMPLETION.json、STATUS.md最新阶段结论，再看四算法论文对比汇总和代码目录说明。STGPlanner/TARE/修复FAEL达95%，GBP2修复09限时56.338896%。TARE时间比论文均值高25.40%；不将所有成功方法称为所有指标接近。

当前只读表格生成器：codex/work/reporting/summarize_four_algorithms.py（仓库副本benchmarks/reporting/）；逐文件说明benchmarks/FILE_INDEX.md；一次性工作文件已归档，旧路径映射和SHA见codex/work/archive/2026-10-27-scene4/move_manifest.json。已部署运行入口仍在原位置。不要重跑旧prepare_formal_09/run_formal_09、旧报告/备份生成器。

本阶段完成不等于全部代码问题修复或论文多次统计复现。GBP2剩余问题已登记但无自动续跑；未来恢复须明确授权、检查仿真锁与实际进程并使用全新结果目录。私有备份核验见SCENE4_STAGE_BACKUP_VERIFIED.json。

## 本轮阶段收尾私有备份已验收

内容提交`6fd0d05332be4571b845c85f71bbb04ed011dbe7`已推送到私有分支fix/fael-gbp2-progress。远端独立恢复克隆的622项清单SHA、412项原始证据、原生地图解压SHA及归档移动文件均核验通过；main、历史基线分支和两个标签未变。验收记录SCENE4_STAGE_BACKUP_VERIFIED.json指向此内容提交；随后仅提交验收/交接元数据，最终分支HEAD以git log和远端核对为准。GBP2继续暂停，本次未启动仿真。

## TARE后续优化已结束

先读STATUS最新TARE结论和TARE优化测试报告。实际原生部署见deployment_state.json，不以D盘上游克隆推断。工具及各自作用见benchmarks/tare_optimization/README.md；原始候选和新原配置对照分开保留。原生感知模型修正与性能收益分开评价，不能将新原配置的改善归到修改名下。当前无活动长测；GBP2继续暂停。后续新实验必须明确范围、先检查锁/进程，并采用新结果名。

## TARE后续私有备份已验收

内容提交`79445155ee6bfaa7621ac99c880bc1a3984d4dd6`已推送到私有分支fix/fael-gbp2-progress。远端独立克隆恢复通过261项新增归档的压缩前后SHA、此前622项清单、67项实验隔离/运行检查，历史原始证据未改动；main、历史基线分支和两个标签均保留。验收记录TARE_OPTIMIZATION_BACKUP_VERIFIED.json指向该内容提交，随后交接/报告互链元数据提交的最终HEAD以git log和远端核对为准。TARE当前恢复已验证原版，无活动测试；GBP2保持暂停。旧四算法表只增加后续入口，保留原预选TARE基线行，全部新对照/候选在TARE报告中单列。

## 当前GBP2恢复优化（2026-10-28，覆盖上方旧暂停状态）

用户已明确恢复GBP2优化，TARE/FAEL不重跑。首先看STATUS最新GBP2章节和SIMULATION_LOCK.json；gbp2_default_frontier_20261028_10正在完整2400秒观察，原生约707.079秒返航且公共覆盖40.4724%，仍不等于探索成功。当前仿真及共享代码仅归原算法会话所有，其他会话不得启动/停止或重编译。

2026-10-28后续检查点：10已完整结束并清理，46项协议验收通过、95%失败；独立新图gbp2_frontier03_20261028_11正在运行，限时2400秒。新监督器已补充实际/proc检查和所有配置文件的冻结指纹；11起只在公共停止后保存原生全局图。不要启动第二轮或编译。

当前工具集中codex/work/gbp2_optimization_20261028；run_trial.sh启动固定协议，run_gbp2_trial.py冻结指纹并按所属结果目录清理，observe_and_save.py只读订阅及结束后保存原生地图。assert_idle.py核对实际/proc、端口与锁；prepare_frontier.py仅空闲后部署预设单阈值，保存before/after。下一预设值0.03，必须新运行名。analyze_running.py读取进度/原生选点日志；compare_plane_maps.py仅离线对比历史成功运行重叠，绝不可给规划器输入这些平面图。不要重跑旧prepare或历史恢复脚本。

## 最新硬限制：GBP2本轮最多3次，已停止

10/11/12三次已完整结束且未达95%，没有覆盖改善。用户限制覆盖旧v1/v2方案：1.5%、全部复测、新ROS/Gazebo/地图重放与算法修改均取消。权威限制codex/GBP2_EXPERIMENT_LIMITS.json；新入口guard_new_experiment.py拒绝继续。仅离线收尾、恢复已测试09配置、报告/交接及私有备份。不得以旧“恢复测试”章节自动续跑。

## GBP2本轮原生参数优化阶段结束（最新）

本轮新增正式试验限额3次（10/11/12）已用完，三次均未达公共95%，也未提高历史修复09的56.338896%覆盖。按用户限制停止GBP2优化，不再测试或修改算法。当前配置下GBP2存在明显覆盖停滞，不作为Scene4达95%的成功基线。

已恢复历史修复09的可追溯已测试配置（前沿0.01、名义高度0.456m），原生源码及两库仍与09一致；该配置仍明确标为未达95%。全部候选before/after、失败数据和校准依据保留，不将较差候选作为默认性能优化。

当前无活动仿真；TARE/FAEL未重跑。当前工具统一在codex/work/gbp2_optimization_20261028，逐文件作用见README.md；实验方案v1/v2、原生快照、所有失败/候选、验证和部署指纹保留。先读最新STATUS，旧长测状态只作历史。后续先核对锁、实际进程和端口，使用新结果目录，不把原生结束或健康通过算作95%成功。私有备份验收见GBP2_OPTIMIZATION_BACKUP_VERIFIED.json。

## GBP2本轮私有备份已验收

内容提交`05eab1424b4c0f9165441543e95777b8675be126`已推送到私有分支fix/fael-gbp2-progress，远端独立克隆恢复通过344项本阶段归档的压缩前后SHA、此前622项索引及261项TARE归档、140项实验检查。旧原始证据不变，main、历史基线分支和两个标签保留。验收记录指向内容提交；随后交接元数据提交的最终HEAD以Git和GBP2_OPTIMIZATION_FINAL_HEAD_VERIFIED.json为准。当前无活动仿真，TARE/FAEL未重跑。

## 双机器人新任务入口（2026-10-29，仅调研/设计）

**后续更新：S1已授权并实施，4/4次数已用完，当前停止。** 先读最新STATUS与codex/outputs/Jackal双机器人S1隔离检查报告.md。原下方“授权0”是调研阶段历史，现以codex/DUAL_ROBOT_S1_LIMITS.json的已结束记录为准：前三次失败、最后一次51项通过，不能称全部案例通过。独立单实例回归仍缺成功记录；未进入S2。

当前源码在独立工作树D:/STGPlanner/codex/worktrees/dual-jackal-s1，隔离构建/opt/stgplanner/dual_robot_s1_ws；原单机源码/入口/二进制未替换。真实数据在benchmarks/results/dual_stgp_20261029_s1_01至04，附件final_acceptance.json核对122项基线SHA及进程/端口空闲。所有旧失败输入/监督器快照保留，首轮绝对时钟误判的解释另存trial01_clock_audit.json。

S1和GBP2额度均不得自动扩大。不重跑固定bootstrap/prepare/修订/运行入口，不启动第5次，不进入地图合并、任务分配或通信实验。下一阶段须用户新明确授权与有限次数；源码和报告尚未提交/推送，旧备份不覆盖它们。

先读STATUS末尾“双机器人协同探索调研”和codex/outputs/多机器人协同探索调研与双机器人实验设计.md。HTML为可离线浏览的独立版本；来源、实际源码核对和待批准实验分阶段上限在codex/outputs/dual_robot_research_20261029。

本阶段未启动ROS/Gazebo、原生地图重放或编译，未修改算法/运行配置。实验计划只是提案，当前新仿真授权额度0；建议首批S1最多4次短时隔离检查，必须另获明确有限额度后才能执行。保持GBP2 3/3硬限制，不将本新任务解读为恢复GBP2优化。现有模型为Jackal，四足型号和迁移阶段需单独冻结。

报告与交接目前只在D盘codex目录，未提交/推送；旧GBP2备份验收不覆盖本次新增文档。不要执行旧恢复、准备、测试或备份脚本。

## S1补验已完成（2026-10-29，最新，覆盖旧“仍缺单机验收”状态）

用户另行授权2次，已分别完成修复配置下的独立单机05和双机静止06，30/45项全部通过。wall66.011/71.971秒、sim36.319/41.106秒，均≤180；结合04双向控制/急停，S1验收项已补齐。原01—03失败不改写，原4次、报告与限额SHA保持；总计6次中3成功3失败。

先读STATUS最新补验收尾、codex/outputs/Jackal双机器人S1补验报告.md和附件dual_robot_s1_acceptance_20261029/final_acceptance.json。新增独立权威文件codex/DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json已2/2封顶，next_stage_authorized=false；旧4/4和GBP2 3/3限额不变。

新工具在独立工作树benchmarks/dual_robot_s1_acceptance，新结果在benchmarks/results/dual_stgp_20261029_s1_acceptance_05/06。复用04的URDF/参数/二进制，无调参编译；原122项基线及377项既有文件SHA全部保留。锁idle、实际进程和端口空闲。尚未提交/推送，不把旧备份当成本轮新增内容的备份。

当前停止，未进入S2；不重复固定启动/准备工具、不重置新限额。下一阶段须用户新的明确授权与有限次数。


## S2建图与计分收尾（2026-10-29，覆盖旧“未进入S2”）

用户另行授权S2最多4次≤240秒，现4/4已封顶，3轮通过、01未完整通过（遮挡导致无同伴回波正例，建图/计分正确）。10项离线合成通过；02同走廊重叠/幂等、03已知90°yaw拼接、04短程移动同伴过滤与原生建图接口接线均通过。四轮原评分器集合交叉核对精确一致；04影子图旧机身体积8占据体素，过滤图前后0。它是有限功能验收，不是完整探索或受限通信统计实验。

权威入口codex/DUAL_ROBOT_S2_LIMITS_20261029.json、outputs/dual_robot_s2_20261029/summary.json和final_acceptance；报告Jackal双机器人S2建图拼接与并集计分报告.md/.html。原始dual_stgp_20261029_s2_01至04不可覆盖。独立代码benchmarks/dual_robot_s2在现有dual-jackal-s1工作树；新二进制/opt/stgplanner/dual_robot_s2/bin/s2_native_map，原库/二进制不重建。04最终frozen/implementation为已测试参考；最初prepare还需要可见性及过滤输入修订脚本，不要盲目重跑prepare。运行器有4次闸门，禁止重置。

原122项基线、561项S1证据/旧限额/原覆盖评分器SHA未变；旧S1 4/4+补验2/2和GBP2 3/3均保持关闭。锁idle、实际进程和11311/11312/11345空闲。当前未进入S3，不执行第5次、受限通信或未知位姿重放。后续仅离线审阅/交接；新增试验需用户新的明确有限授权。新代码/报告本地保存，未提交推送。


## S3六次批次收尾（2026-10-29，覆盖旧“未进入S3”）

用户授权6次≤600秒，已全部消耗，2通过（03基础P0、05定向相遇预约避让）4未完整通过（01启动缺里程计桥、02静态转向停滞、04交接后另一任务末端停滞、06窄道观测图不可达）。S3整体未验收，不进入S4，不启动第7次或继续调算法。原失败与修改前配置保留，不重判或拿局部成功代替阶段完成。

入口为STATUS最新S3节、codex/DUAL_ROBOT_S3_LIMITS_20261029.json、outputs/dual_robot_s3_20261029/summary.json和final_acceptance，报告Jackal双机器人S3任务分配与安全执行报告.md/.html。独立代码dual-jackal-s1工作树benchmarks/dual_robot_s3；无原生重编译。原始dual_stgp_20261029_s3_01至06不可覆盖。03/05各自frozen/implementation为已测试功能参考，06失败不能作窄道成功部署；最终代码尚未回归全部场景，prepare还需阶段修订脚本，禁止盲目重跑或重置限额。

外部观测图/Dijkstra P0经原VehicleExecute/FALCO执行，原生RapidCover内部任务约束未接入；未完整复现GVP MR-DTG。新中央任务唯一归属、停止确认交接、路径预约和最终指令闸门；令牌与缺确认/墓碑主要离线检查，运行窄道尚未通过。05/06新配置到达半径0.5m、raw地形保留0.75s/noDecayDis=0，原单机与S1/S2不改。03两分支并行、05等待避让通过，无撞墙/互撞且有地面接触阳性控制；06未运动、接触采样0不能当避让成功。

保留校验：原122基线、既有S1和733项S2相关文件SHA不变；旧GBP2/S1/S2限额关闭状态保持。锁idle、实际进程/端口空闲，原Git干净HEAD c251037。代码报告本地保存、未推送。后续只离线交接，若恢复补齐S3或开始S4必须用户新的明确授权与有限次数，不自动重放/补测。
