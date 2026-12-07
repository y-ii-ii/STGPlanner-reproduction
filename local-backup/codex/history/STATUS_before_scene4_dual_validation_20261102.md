# STGPlanner 最新交接状态

2026-11-02执行修复阶段已封顶：DUAL_ROBOT_EXEC_REPAIR_LIMITS_20261102.json正式4/4，失败/启动中止均计入，每次总wall≤2400秒。ROS/Gazebo清理完成，11311/11312/11345空闲；不再新增仿真、原生地图重放或复测，不进入下一阶段。旧所有scope限额保持。后续新试验须用户新的明确有限授权。

01单机663.092sim碰墙中止，71.8357%，无T95；02/03初始化停车失败，未进入探索。03轮速PID/有限力矩试验无效且漂移更差，已撤回。04恢复原底层、初始化渐进减速，启用FALCO旋转检查/minPathScale1.0；同Scene4、2m/s上限、原评分ABI达95.0531%，T95=805.116sim/853.085wall，总wall927.285，21项审计通过，无非地面接触，停车漂移0.000003671m。比上一轮单机749.880sim慢7.37%，比原始760.100sim慢5.92%。

本轮没有新双机正式试验，无同版本单双机T95配对，不能宣称双机更快、更好。双机让行/解锁仅12项离线用例和旧29样本预测模型检查；高速实际制动未标定。停滞反馈本轮在线触发0次，不能当在线验收通过。近墙修正在04有12次路径投影、7次拒绝、6个不同接近任务。

候选代码codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_exec_repair，隔离库/opt/stgplanner/dual_robot_exec_repair_ws；最终源码/二进制与04冻结配置一致，原path_execution/评分库保持。当前候选仅完成单机回归，未来如获新授权应冻结04配置后验证高速制动、停滞反馈和双机并集95%/T95。本阶段不继续算法修改。

交付：[修复报告](outputs/Scene4近墙终点停滞反馈与双机让行修复报告.html)、EXEC_REPAIR_STAGE_COMPLETION_20261102.json与outputs/dual_robot_exec_repair_20261102；4次原始结果benchmarks/results/exec_stg_scene4_20261102_01_single至04_single。原单机122项及全部S1/S2/S3/S4/旧原生Scene4/上一轮STG恢复798项SHA均保持，原Git主仓库干净，HEAD c251037117f67ae0cb87d81f2e81d7bbfbfa4c77，分支fix/fael-gbp2-progress；无本轮远端提交。不重跑TARE/FAEL/GBP2，不进入四足。此前状态见history/STATUS_before_exec_repair_20261102.md。
