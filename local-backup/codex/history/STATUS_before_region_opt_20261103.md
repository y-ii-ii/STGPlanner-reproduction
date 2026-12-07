# STGPlanner 最新交接状态

2026-11-02双机验证已完成于2/4：DUAL_ROBOT_SCENE4_VALIDATION_LIMITS_20261102.json已closed/blocked，剩余2次未启动，不是4次用尽。两次均在≤2400秒总时限内完成公共并集95%，各24项审计通过。当前ROS/Gazebo清理，11311/11312/11345空闲；本轮不再自动启动仿真、原生地图重放或复测，不继续改算法，不进入下一阶段。旧所有scope限额保持；未来新增试验需用户明确有限授权。

冻结单机04对照：95.0531%，T95=805.116sim/853.085wall，总路程1212.650m。新双机01：95.0449%，T95=734.040sim/1049.533wall，总路程2032.232m，总wall1139.847；02：95.5153%，T95=701.047sim/976.358wall，总路程1872.592m，总wall1069.668。仿真T95分别缩短8.83%/12.93%，观测均值缩短10.88%；本机wall分别增加23.03%/14.45%，总路程增加67.59%/54.42%，不能笼统称整体更优或统计显著。

两轮无非地面接触，最小车体间距0.278m/0.485m，两机停车ACK均通过。7条TRAFFIC_WAIT反馈来自3+2个相遇窗口，均有原生延后计数响应和目标改变；01在559–592sim相遇并自行离开旧互锁区域。纯EXECUTION_STALL原因与RETREAT倒退分支没有在线触发，仅离线核验通过。新实验为Jackal/完美通信，尚非四足或受限通信复验。

代码codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_scene4_validation；原生库仍/opt/stgplanner/dual_robot_exec_repair_ws，与成功单机04二进制SHA一致，无重编译。共同控制/评分代码、core/progress、机器人1模型/控制/规划参数与04核验一致；唯一实际策略修正是单机不调用的双机让行制动预留从8/10改2/2。两轮完整运行源码/二进制一致。离线空间分区候选收益仅0.55%，移至work目录，未启用。最终候选源码/二进制与02冻结版本一致。

交付：[双机并集95与T95报告](outputs/Scene4双机并集95与T95验证报告.html)、SCENE4_DUAL_VALIDATION_COMPLETION_20261102.json及outputs/dual_robot_scene4_validation_20261102；原始benchmarks/results/dual_validate_scene4_20261102_01_dual、02_dual。原单机122项和全部S1/S2/S3/S4及补验、旧原生Scene4、STG恢复、上轮执行修复738项保留校验无变化。原Git主仓库干净，HEAD c251037117f67ae0cb87d81f2e81d7bbfbfa4c77，fix/fael-gbp2-progress；本轮没有远端提交。旧状态见history/STATUS_before_scene4_dual_validation_20261102.md。

后续重点是统一原生前沿区域候选/可达竞标和区域完成收益，减少跟随式重复；当前两轮目标相距≤2m的采样时段约62.30%/51.09%，格子排他归属不等于区域独立。当前仅报告/验收/已测配置恢复，不自动继续；不重跑TARE/FAEL/GBP2，不进入四足。
