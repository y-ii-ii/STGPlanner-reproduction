# S1剩余验收补验

2026-10-29用户新授权最多2次，分别做修复配置下的独立单机回归、双机静止检查，每次≤180秒，完成即停，不进入S2。

本轮独立限额为D:/STGPlanner/codex/DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json。原S1的4次记录和限额文件保持原样，不重置；GBP2的3次上限不变。所有新启动失败和中止也消耗次数。

本轮不编译、不调参：复制S1-04已测试的最终URDF、planner/controller配置和二进制清单，参数逐字节核对一致。仅替换输出/ROS_HOME/包路径沙箱路径，单机案例移除robot_2组。

- acceptance_common.py：独立授权、实际进程/端口检查，保护122项原基线和377项既有结果/报告/限额文件。
- prepare_acceptance.py：生成新05/06目录，离线解析launch；没有仿真启动。
- run_acceptance.py：从04保存的真实监督器派生，单独最多2次；单机验证3m受控初始化、停止及非空原生规划请求；双机保持停止，观察至少8仿真秒并核对最大漂移/零指令。
- environment.sh：使用原隔离构建，ROS_HOME指向新目录，不改变原基线启动链。

数据：benchmarks/results/dual_stgp_20261029_s1_acceptance_05与06。各自保存frozen、implementation、ROS图、TF、加载程序指纹、metrics/events、停车和历史保留检查。禁止覆盖或重复启动已有目录。

S1只验证接口隔离与受控运动，不做地图融合、任务分配、通信故障或完整95%探索。不得将本轮补验成功改写成此前4次都通过。
