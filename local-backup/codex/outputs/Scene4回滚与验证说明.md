# Scene4 对比测试的备份与回滚

私有仓库：https://github.com/y-ii-ii/STGPlanner-reproduction  
分支：`benchmark/scene4-baselines`  
本次提交：`9dec3c45184259a0d68e3dfe066040966d807aed`  
本次标签：`scene4-baselines-2026-10-27`

原 `main` / `repro-baseline-2026-10-26` 仍指向 `dfc712982891f29c266083d7efad72ad48e730a2`。远端已核对为私有仓库；重新克隆后，37个协议文件及173个证据文件的校验值均一致。测试数据115项检查通过，不代表四种算法全部探索成功；GBP2、FAEL的限时未完成结果完整保留。

先保存自己的新修改并停止项目仿真，再选择需要的版本。下面命令不带强制覆盖选项，有冲突时应先处理自己的修改：

```powershell
wsl.exe --terminate STGPlanner-Ubuntu20
git -C D:\STGPlanner\catkin_ws\src\STGPlanner switch --detach scene4-baselines-2026-10-27
# 同步本次标签中的执行脚本到实际运行目录，保留 sources/logs/results。
Copy-Item D:\STGPlanner\catkin_ws\src\STGPlanner\benchmarks\* D:\STGPlanner\benchmarks -Recurse -Force
# 源码切换后，重新编译发生变化的公共控制器。
wsl.exe -d STGPlanner-Ubuntu20 -u root -- bash -lc "source /opt/stgplanner/catkin_ws/devel/setup.bash; cd /opt/stgplanner/catkin_ws; catkin build path_execution --no-deps -j2 -p1 --no-status"
```

需要继续开发时，从该标签创建自己的分支。回到原始STGPlanner基线可切换 `repro-baseline-2026-10-26`，并重编译修改过的包。

注意：Git切换不会自动替换已有二进制，也不会切换外部算法工作空间。三个算法的官方克隆在 `D:\STGPlanner\benchmarks\sources`；实际编译源码是专用WSL中的 `/opt/stgplanner/benchmarks/{fael,tare,gbp2}_ws/src`。现有构建脚本保留已经存在的工作空间，未来修改上游算法版本时，需要先归档已有修改，再同步/重新创建相应工作空间并应用记录的兼容补丁；不能只改D盘克隆就认为旧二进制已经更新。精确版本见 `sources.lock.json`，二进制和库来源见 `runtime_linkage.txt`。

离线恢复本仓库的源码、报告、证据及Git历史：

```powershell
git clone --branch benchmark/scene4-baselines STGPlanner-scene4-comparison.bundle STGPlanner-restored
```

Git bundle已通过完整性验证，包含原基线和本次对比分支/标签。它不包含WSL虚拟磁盘或三个上游仓库的完整克隆；这些仍保留在D盘，上游也可按锁定提交重新获取。
