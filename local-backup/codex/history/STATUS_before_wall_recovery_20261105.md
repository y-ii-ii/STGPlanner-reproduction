# STGPlanner 最新交接状态

2026-11-05验收收尾：2026-11-04授权的dual_robot_runtime_repair本轮4/4结束并关闭，停止新增试验及算法修改；只有新的明确有限授权才能新仿真，不自动第五次或原生地图重放。权威限额DUAL_ROBOT_RUNTIME_REPAIR_LIMITS_20261104.json，完成文件SCENE4_RUNTIME_REPAIR_COMPLETION_20261104.json。全部旧scope继续closed。ROS/端口已空闲。

- 01: diagnostic_abort，42.7358%，T95 sim=None / wall=None，总wall1043.140s，总路程785.233m，ACK={'robot_1': True, 'robot_2': True}，审计失败项=[]。
- 02: diagnostic_abort，43.1651%，T95 sim=None / wall=None，总wall1233.110s，总路程1031.744m，ACK={'robot_1': True, 'robot_2': True}，审计失败项=[]。
- 03: Gazebo_non_ground_contact，12.1592%，T95 sim=None / wall=None，总wall303.909s，总路程231.731m，ACK={'robot_1': True, 'robot_2': True}，审计失败项=['no_non_ground_contact']。
- 04: Gazebo_non_ground_contact，14.0899%，T95 sim=None / wall=None，总wall761.929s，总路程195.260m，ACK={'robot_1': True, 'robot_2': True}，审计失败项=['no_non_ground_contact']。

离线确认并修复生产拓扑递归UAF、路径数组越界、失效历史/缺失返回和前沿读写同步风险；旧现场无完整崩溃栈，不能断言单一旧SIGSEGV来源。本轮01实际退出规划栈后独立执行/感知仍存活，两机原停止ACK成功。01/02为12m区域硬约束诊断；03/04恢复Old dual02原生4m软任务偏好，取消同度数邻域跳过；04再增加15sim秒已观测墙体记忆（03触墙反例离线修复）。99项Python及原生/配置预检通过；独立native WS /opt/stgplanner/dual_robot_runtime_repair_ws。最新交付与04冻结源码相符，尚未作为成功入口替代Old dual02。

Old dual02是双车：95.5153%，T95 701.047sim/976.358wall，总路程1872.592m；单机04：95.0531%，805.116sim/853.085wall，总路程1212.650m。原单机、双机对照和全部S1—S4及后续历史、旧8个原生二进制SHA保留。新01—04原始SHA冻结。primary Git clean，HEAD c251037117f67ae0cb87d81f2e81d7bbfbfa4c77。

报告 codex/outputs/Scene4原生稳定性近墙恢复与双机T95验证报告.html/.md；附件 codex/outputs/dual_robot_runtime_repair_20261104。代码 codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_runtime_repair；中间脚本 codex/work/dual_robot_runtime_repair_20261104。下一步仅验收/报告/交接或恢复已经测试配置，不继续算法修改，TARE/FAEL/GBP2/四足不在本轮。
