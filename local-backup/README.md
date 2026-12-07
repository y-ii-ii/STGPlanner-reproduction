# STGPlanner 源码归档与恢复

归档日期为 2026-12-07。版本入口如下。

| 用途 | Git 分支与入口 |
| --- | --- |
| 最新双车拓扑候选 | `backup/stgplanner-20261207`，基于 `feat/multi-robot-topology` 的 `e3180c1`。[源码](../multi_robot) · [2026-11-22 后续设计](codex/outputs/STG双车拓扑融合与协同探索修改方案_20261122.md) |
| 已验证的 Scene4 单机 04 和 Old dual02 | `backup/scene4-dual-20261207`。[成功版方法说明](codex/outputs/STGPlanner双车协同探索方法说明_成功版本.md) · [基线配置](codex/ACTIVE_SCENE4_BASELINES.json) |
| 四算法复现、FAEL 与 GBP2 修订 | `fix/fael-gbp2-progress`，提交 `c251037`，含 `benchmarks/sources.lock.json`、构建脚本、补丁和已上传证据。 |
| 复现主线与早期基线 | `main`、`benchmark/scene4-baselines` 和两个历史标签 `repro-baseline-2026-10-26`、`scene4-baselines-2026-10-27`。 |

[项目交接状态](codex/STATUS.md) · [历次恢复清单](codex/RUNBOOK.md) · [报告目录](codex/outputs) · [实际 WSL 编译源码和 SHA-256](native)

归档包含源码、配置、Markdown 和实验限额。旧文档中的本机路径、绝对二进制指纹和原始证据引用用于追溯历史。WSL 镜像、编译产物、未入库原始数据和临时文件需要单独留存才能逐字节恢复。

## 获取项目

旧脚本按 `D:\STGPlanner` 和 `/mnt/d/STGPlanner` 定位。以下 PowerShell 命令同时恢复主工作树、双车源码和文档。

```powershell
$root = 'D:\STGPlanner'
$repo = "$root\catkin_ws\src\STGPlanner"
git clone -c core.longpaths=true -c core.autocrlf=false --branch fix/fael-gbp2-progress https://github.com/y-ii-ii/STGPlanner-reproduction.git $repo
git -C $repo worktree add "$root\codex\worktrees\dual-jackal-s1" backup/scene4-dual-20261207
git -C $repo worktree add "$root\codex\worktrees\multi-robot-topology" backup/stgplanner-20261207
Copy-Item -LiteralPath "$repo\deployment\scripts" -Destination $root -Recurse
Copy-Item -Path "$repo\deployment\windows\*" -Destination $root
Copy-Item -LiteralPath "$repo\benchmarks" -Destination $root -Recurse
$archive = "$root\codex\worktrees\multi-robot-topology\local-backup"
Copy-Item -Path "$archive\codex\*" -Destination "$root\codex" -Recurse
```

已有相同布局的仓库可以先设置 `git config core.longpaths true`，再执行 `git fetch origin --tags`，然后在各自工作树更新相应分支。恢复到已有目录前先核对 Git 状态和现存文件。

## 恢复构建环境

在 Windows 上使用 WSL2 Ubuntu 20.04 和 ROS Noetic。全新系统按[部署报告第四节](../docs/STGPlanner部署报告.md#4-从基础系统重建的部署指令)下载并校验 Ubuntu 基础镜像，再导入命名为 `STGPlanner-Ubuntu20` 的发行版。已安装 ROS 的共享 WSL 可沿用。

```powershell
# ROS Noetic 未安装时执行
wsl.exe -d STGPlanner-Ubuntu20 -u root -- bash /mnt/d/STGPlanner/scripts/bootstrap.sh
# 构建原生主工作空间，脚本会准备 Gazebo 模型
wsl.exe -d STGPlanner-Ubuntu20 -u root -- bash /mnt/d/STGPlanner/scripts/build.sh
```

在 WSL 中继续构建成功版及拓扑候选前，先校验归档文件。

```bash
root=/mnt/d/STGPlanner
dual="$root/codex/worktrees/dual-jackal-s1/benchmarks"
archive="$root/codex/worktrees/multi-robot-topology/local-backup"
(cd "$archive/native" && sha256sum --quiet -c SHA256SUMS)
bash "$dual/dual_robot_s1/build_overlay.sh"
bash "$dual/dual_robot_exec_repair/build.sh"
mkdir -p "$dual"/{dual_robot_native_scene4,dual_robot_exec_repair,dual_robot_scene4_validation}/bin
bash "$dual/dual_robot_native_scene4/build_score.sh"
cp "$dual/dual_robot_native_scene4/bin/team_score" "$dual/dual_robot_exec_repair/bin/"
cp "$dual/dual_robot_native_scene4/bin/team_score" "$dual/dual_robot_scene4_validation/bin/"
```

构建脚本若需要写入 `/opt/stgplanner`，请在具备该目录写权限的 WSL shell 中执行。经重新编译的二进制应重新记录 SHA-256。历史冻结启动器会检查旧二进制哈希，适用于对应的原始部署。

拓扑候选的最终原生和 Python 软件包见 [native](native)。历史 [build_branch_offline.sh](../multi_robot/build_branch_offline.sh) 以之前的拓扑原生空间为依赖。全新环境应在独立工作空间从已检查的旧版依赖逐级构建，或用基础成功版覆盖所需包后重新进行离线验收。四算法对照另见 [构建与修订索引](../benchmarks/FILE_INDEX.md)。

这次归档只校验了 GitHub 取回和源文件完整性。恢复说明中的构建流程及新环境下的运行有待重新验收。所有历史实验额度仍已关闭，新仿真、重放或复测须有新的明确授权与有限次数。
