---
title: Jackal双机器人S1补验报告
date: 2026-10-29
lang: zh-CN
---

# Jackal双机器人S1补验报告

**新增两次补验均通过，2/2额度已用完；S1剩余验收项已补齐，当前无活动ROS/Gazebo，未进入S2。** 本轮复用此前第04次通过检查的配置和二进制，没有重新调参或编译。原4次结果、原限额文件、原报告和单机基线保持不变。

S1验收闭合依据为：本轮05独立单机回归、本轮06独立双机静止检查，以及此前04同一world中的双向控制与统一急停验证。此前01—03仍为失败，不能改写为6次全通过。

## 1 新增两次结果

| 新运行 | 验收项目 | 检查数 | 墙钟秒，含启动清理 | 相对仿真秒 | 判定 |
|---|---|---:|---:|---:|---|
| acceptance_05 | 独立单机回归 | 30 | 66.011 | 36.319 | 全部通过 |
| acceptance_06 | 独立双机静止 | 45 | 71.971 | 41.106 | 全部通过 |

用户本轮授权最多2次，每次≤180秒，并要求不进入S2。两次都同时约束仿真相对时长及含启动的墙钟时长；失败或中止也会消耗次数。没有追加第3次，也没有复用旧目录或重置旧4次计数。

新权威记录：[DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json](../DUAL_ROBOT_S1_ACCEPTANCE_LIMITS_20261029.json)；本轮[结果汇总](dual_robot_s1_acceptance_20261029/summary.json)、[最终验收](dual_robot_s1_acceptance_20261029/final_acceptance.json)。

## 2 独立单机回归

实际Gazebo模型和ROS图确认只有robot_1，没有robot_2模型或节点。传感器、点云frame、坐标变换、唯一控制出口、Action接口和独立统计输出均通过。

| 项目 | 实测 |
|---|---|
| 受控运动 | 3m目标初始化，确认点实际位移2.710863m，运动Action成功 |
| 原生STGPlanner | SUCCEEDED，返回1段非空路径；该探索路径未执行 |
| 停车 | 停止Action成功，最终指令为0 |
| 最终3仿真秒停车漂移 | 0.000055069m |
| 时钟 | 从保存world的15228.482秒起计算相对时长，正确排除历史时间偏移 |
| 数据与基线 | 新沙箱输出；原单机和前4次文件指纹未变 |

这是修复后的独立单实例接口回归成功记录，补齐了原01未完成的验收项。受控初始化和规划请求不等于完整探索，未把该运行记为95%探索成功。

[05原始结果](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_05/result.json) · [05实际进程指纹](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_05/runtime_fingerprints.json)

## 3 独立双机静止检查

独立启动仅含robot_1、robot_2的world。两机均保持停止，没有发送受控运动目标，原生规划器只验证服务器就绪、进程与建图健康，不声称单独执行了robot_2规划请求。

| 项目 | robot_1 | robot_2 |
|---|---:|---:|
| 独立静止观察窗 | 8.028仿真秒 | 8.028仿真秒 |
| 观察窗最大平面位移 | 0.000454941m | 0.000454739m |
| 观察窗最大指令 | 0 | 0 |
| 最终3仿真秒停车漂移 | 0.000174128m | 0.000175469m |
| 停止Action应答 | 成功 | 成功 |
| 传感器／TF／控制／输出隔离 | 通过 | 通过 |

观察窗最大位移分别约0.455毫米、0.455毫米，均低于沿用的0.08m验收阈值。指标来自观察窗内持续采样的最大位移，另有最终停车段独立检查。不是宣称物理位姿严格不变，也没有将静止检查替代运动中的避碰验收。

[06原始结果](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_06/result.json) · [06 ROS图](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_06/ros_graph.json) · [06 TF记录](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_06/tf_audit.json)

## 4 修复配置如何保持一致

本轮直接复制第04次保存的最终URDF、planner/controller YAML与二进制清单；各文件逐字节SHA核对一致，没有重新展开并调整模型，也没有重新构建任何包。

允许的差异仅为新结果／ROS_HOME／包路径沙箱，以及05移除robot_2实例。launch做了静态展开检查；实际运行再次核对模型数量、话题图、frame和可执行文件身份。

监督器由第04次真实保存版本派生，只增加独立的2次计数、新路径、单机无同伴断言、非空规划结果断言，以及双机整个静止窗的漂移／零指令检查。动作链、速度上限、地图配置和时钟修复沿用通过版本。

[监督器差异](dual_robot_s1_acceptance_20261029/harness_changes.patch) · [来源记录](dual_robot_s1_acceptance_20261029/harness_provenance.json) · [静态预检](dual_robot_s1_acceptance_20261029/preflight.json)

## 5 历史与单机基线保留

保留验证覆盖原122项基线文件／配置／二进制，以及377项此前S1结果、原报告、附件与旧限额文件。本轮结束时SHA全部未变，原Git工作区仍干净，HEAD为c251037117f67ae0cb87d81f2e81d7bbfbfa4c77。

| 原运行 | 原判定 | 原始记录 |
|---|---|---|
| 01 | 失败，原记录保留 | [原始结果](../../benchmarks/results/dual_stgp_20261029_s1_01/result.json) |
| 02 | 失败，原记录保留 | [原始结果](../../benchmarks/results/dual_stgp_20261029_s1_02/result.json) |
| 03 | 失败，原记录保留 | [原始结果](../../benchmarks/results/dual_stgp_20261029_s1_03/result.json) |
| 04 | 通过 | [原始结果](../../benchmarks/results/dual_stgp_20261029_s1_04/result.json) |

总计发生6次S1相关启动：原4次加本轮2次，其中3次成功、3次失败。S1验收项补齐不改变这些历史判定，也不是六次统计复现的性能结论。

[此前S1报告](Jackal双机器人S1隔离检查报告.html)保持原样，其当时“仍缺单机/静止验收”的结论由本补充报告追加说明；没有重写旧报告掩盖失败。保留清单见[preservation_before.json](dual_robot_s1_acceptance_20261029/preservation_before.json)。

## 6 收尾状态与范围

新增2/2次已封顶并阻止新启动；原4/4限额和GBP2的3/3限额不变。最终实际/proc与11311、11312、11345端口检查为空闲，仿真锁已归idle；不终止其他发行版，不启动下一阶段。

**按既定S1范围，验收项现已补齐。** 尚未实施或验收S2的地图融合、任务分配、受限通信、窄道会车、双机完整覆盖和四足模型。后续阶段需要新的明确授权，本轮没有执行。

原始数据分别位于：

- [acceptance_05目录](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_05)
- [acceptance_06目录](../../benchmarks/results/dual_stgp_20261029_s1_acceptance_06)

各目录保留frozen输入、implementation执行版本、ROS图、TF、metrics/events、实际二进制指纹与历史保留核对。新监督器在[独立补验实现目录](https://github.com/y-ii-ii/STGPlanner-reproduction/blob/backup/scene4-dual-20261207/benchmarks/dual_robot_s1_acceptance)，原算法和部署入口未替换。新增工具和报告只保存在本地，未提交/推送，不将旧私有备份说成已包含本轮内容。
