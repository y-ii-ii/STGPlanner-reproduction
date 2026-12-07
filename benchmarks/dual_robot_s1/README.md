# Jackal S1 双实例隔离

仅实现2026-10-29用户授权的S1：最多4次启动，每次最多180仿真秒，并附加180墙钟秒（含启动）看门狗。禁止自动进入S2，禁止补跑第5次。权威计数在D:/STGPlanner/codex/DUAL_ROBOT_S1_LIMITS.json，每次启动前落盘预占额度，失败和中止也计入。

源代码位于独立Git工作树D:/STGPlanner/codex/worktrees/dual-jackal-s1，构建空间/opt/stgplanner/dual_robot_s1_ws。保留原单机源码、配置、二进制、结果与GBP2旧限制。

## 实现

- prepare_s1.py：静态展开原Jackal URDF，给link/joint、插件、controller和传感器加robot_1/robot_2前缀；生成逐机launch/参数；不启动节点地解析launch；记录二进制身份。
- planner使用原已验证二进制，每进程提供独立ROS_PACKAGE_PATH和ROS_HOME，使原硬编码相对统计路径解析到本次结果的沙箱。规划源码和收益未改动。
- 对localPlanner和terrainAnalysis仅新增输出frame参数，默认保持base_link/map。在隔离工作空间构建，原工作空间二进制不重建。两机FALCO使用各自world里程计和world注册点云，避免非零起点混用局部坐标。
- finalize_preflight.py：在0次启动时检查4个输入和122项基线指纹；只作静态核对。
- run_s1.py：每次显式运行一个index，检查限额、输入/二进制指纹和空闲状态；记录ROS图、TF来源、传感器、真实Gazebo位姿、控制、action、停车和所属清理。
- environment.sh：只设置本次环境再执行明确指定的Python文件，没有自动试验序列。
- build_overlay.sh：隔离构建两个带frame参数的包；不运行仿真。运行期间不得重建。

## 时钟与范围

Scene4保存了sim_time=15228.482秒。180秒指新运行的相对时长，不能把/clock绝对值当作运行时长。首轮监督器因此误判并提前结束，原失败结果必须保留，不补跑；后续使用world保存时钟为起点并同时约束wall时间。

S1仅检查隔离和受控运动；不融合地图、不分派协同探索任务、不主张95%探索成功。S1-04在受控运动中触发统一停车，验收各机应答和停车后指令/漂移。规划返回的探索路径不会在S1自动执行。

所有真实数据在D:/STGPlanner/benchmarks/results/dual_stgp_20261029_s1_01至04；implementation目录保留每轮启动时的实际监督器版本，frozen保留URDF、参数、launch和二进制清单。不得覆盖或重用这些目录。
