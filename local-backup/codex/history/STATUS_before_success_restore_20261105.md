# STGPlanner 最新交接状态

2026-11-05 dual_robot_wall_recovery本轮4/4结束并关闭，目标未达成：没有新增95%/T95，近墙实际脱困和接触修复未通过在线验收。停止新增仿真、原生地图重放及算法修改，不得第五次；任何新试验须用户新的明确有限授权。权威DUAL_ROBOT_WALL_RECOVERY_LIMITS_20261105.json，完成SCENE4_WALL_RECOVERY_COMPLETION_20261105.json。全部旧scope继续closed。ROS/端口已空闲。

- 01: command_gate_heartbeat_lost；进入探索=True，覆盖2.8344%，无T95，总wall194.233秒，总路程35.382m，停止ACK={'robot_1': True, 'robot_2': True}，接触监测已建立=True。
- 02: native_execution_grid_unavailable_or_stalled；进入探索=True，覆盖1.0044%，无T95，总wall119.046秒，总路程0.091m，停止ACK={'robot_1': True, 'robot_2': True}，接触监测已建立=True。
- 03: runtime_isolation_or_pose_acceptance_failed；进入探索=False，覆盖0.9879%，无T95，总wall95.970秒，总路程0.000m，停止ACK={'robot_1': True, 'robot_2': True}，接触监测已建立=True。
- 04: independent_physical_observer_stale；进入探索=False，覆盖0.0000%，无T95，总wall43.970秒，总路程0.000m，停止ACK={}，接触监测已建立=False。

01心跳超时，02物理恢复暂停规划导致执行格图停止刷新，03新增AnyMsg包装回调调用的physical函数名被旧初始化变量覆盖为list而监测停更，04已修复独立回调名但0.65秒运行期监测新鲜度守卫在等待Gazebo双模型就绪时提前触发，连执行/评分/接触监测端点都未建立。前三次停止ACK成功，01栈退出探针成功；04 ACK为空，不可称四次均成功。01安全引用缺2条格图ID，02未准入实际移动，03/04未进入探索，全部失败如实保留。

已实现但未完整在线验收：独立物理BRAKE/ESCAPE恢复、恢复中原生规划保活而只暂停执行、本车注册激光点碰撞层、原始静态格图与历史free让行分离、完整压缩安全输入及门控时延、异步事件写盘与1ms线程切换。04离线118项Python/原生契约及配置预检通过，但生命周期集成仍失败；不能据此宣布修复完成。保存GIL组件压力测试约309ms->60ms，不是完整在线唯一根因证明。最新失败候选源码与04归档相同，未替代旧成功入口。原生C++库及10个对照二进制未变。

后续修复入口：启动就绪与活动期监测阈值分阶段；先短时检查双模型持续更新、格图保活、真实门控频率/年龄与恢复实际位移，再验证全图95%。本轮结束后未再修算法。

原单机04对照：95.0531%，805.116sim/853.085wall/1212.650m；Old dual02确为双车：95.5153%，701.047sim/976.358wall/1872.592m。旧双机只在sim T95有12.93%收益，wall+14.45%、路程+54.42%。全部历史保留：11016个宿主历史文件、66个WSL原生路径、本轮1057个原始文件SHA一致。primary Git clean，HEAD c251037117f67ae0cb87d81f2e81d7bbfbfa4c77。

报告codex/outputs/Scene4近墙恢复闭环与双机T95复验报告.html/.md；附件dual_robot_wall_recovery_20261105。CODE codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_wall_recovery；WORK codex/work/dual_robot_wall_recovery_20261105。不重跑S1—S4/TARE/FAEL/GBP2，不进入四足。下一步仅验收、交接、报告或恢复已经测试的配置。
