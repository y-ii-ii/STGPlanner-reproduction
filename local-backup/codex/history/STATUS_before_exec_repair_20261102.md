# STGPlanner 最新交接状态

2026-10-30：本轮原STG恢复与双机优化有限试验已结束，DUAL_ROBOT_STG_RESTORE_LIMITS_20261030.json已4/4封顶。每次≤2400秒（含启动/中止），原始结果/失败/干预记录全部保留。实际ROS/Gazebo与11311/11312/11345空闲。后续仅离线审阅/报告/交接；不启动第5次、不原生重放、不继续改算法，未来试验需新的明确有限授权。

单机完整95%已恢复：01 T95=777.821sim；02恢复原管理器触发后T95=749.880sim、里程1187.86m，原旧基线760.100sim/1187.54m。01/02结尾验收均21/21通过。

双机：03仅共享任务，主动诊断中止在37.0198%，没有T95；raw finish_reason=null与KeyboardInterrupt保持，解释见intervention。04地图同步候选结果：覆盖74.2141%，T95=Nonesim，结束=agent_diagnostic_abort，总里程1673.48m。性能标记{'single95_restored': True, 'dual_union95': False, 'dual_sim_T95_faster': False, 'dual_wall_T95_faster': False, 'dual_area_per_meter_better': False, 'control_comparison_supported': True, 'all_four_trial_evidence_checks': True, 'generalized_superiority_proven': False}。不能把功能验收或本轮额度结束当成更快更好已完成。

报告：[Scene4原生探索恢复与单双机T95优化报告](outputs/Scene4原生探索恢复与单双机T95优化报告.html)，附件outputs/dual_robot_stg_restore_20261030，权威交接STG_RESTORE_STAGE_COMPLETION_20261030.json。原始benchmarks/results/restore_stg_scene4_20261030_01_single/02_single/03_dual/04_dual，逐轮implementation及实际二进制冻结。

代码codex/worktrees/dual-jackal-s1/benchmarks/dual_robot_stg_restore；原生隔离overlay /opt/stgplanner/dual_robot_stg_restore_ws。04启用来源独立ExactTime远端原始观测，射线使用远端原点，不覆写本机sensor/base状态；评分仍本机来源独立后并集。04库/监督器启动验收不同于02，32项单机关闭新增功能后的源码执行保持契约通过，不宣称同二进制重复；没有额外单机跑数。活动原生入口仍HeriGraphCoverPlanner，字面RapidCover备用类未独立运行验证。

04的重复终点与余量不足诊断是重要剩余问题，见trial_04_execution_diagnosis.json与完整报告；需要在原生可观测任务上补齐足迹/终点可执行性和阻塞反馈，禁止用评分真值/已知world几何喂给探索器。原主Git库/默认单机链未改，02实际源码/二进制可离线恢复；不重用旧结果目录启动。原单机、全部S1–S4、上一轮native、TARE/FAEL/GBP2均按SHA保持，旧全部scope限制不重置。未提交/推送私有仓库。
