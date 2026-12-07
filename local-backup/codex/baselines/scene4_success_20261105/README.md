# 已恢复的成功基线

本目录只选择并核验成功版本，不启动新试验。

- single04：exec_stg_scene4_20261102_04_single，853.085wall秒，1212.650m。
- dual02：dual_validate_scene4_20261102_02_dual，976.358wall秒，1872.592m。
- 两者规划库均为/opt/stgplanner/dual_robot_exec_repair_ws，b6e01f6365fcbb3cf…；未混入runtime_repair/wall_recovery后续补丁。

环境文件由成功版本environment.sh原文去掉最后exec生成，只执行环境选择。完整路径与源码/二进制指纹见D:/STGPlanner/codex/ACTIVE_SCENE4_BASELINES.json。

所有历史试验限额仍关闭。不要直接重跑旧run.py或旧frozen launch；新试验需要新的有限授权和新结果名。原始结果与后续失败候选均保留。当前恢复核验不是新的T95复测。
