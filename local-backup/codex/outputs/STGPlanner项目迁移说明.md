# STGPlanner项目迁移与多会话使用说明

已将接续材料放入已有STGPlanner项目（D盘），侧栏按项目分组，并在项目中建立“STGPlanner 算法与长测”和“STGPlanner 报告与论文对照”两个全新的短会话（只读初始化，保持暂停）。

旧对话“部署并测试 STGPlanner”的迁移接口返回成功，但重新查询仍显示未归属，因此不能确认它已移入；旧对话保留原位置作历史。新会话通过文件接续，无需携带全部旧聊天。代码、WSL环境和历史结果原路径不变，避免搬动编译环境。项目根已建立简短AGENTS.md；codex/STATUS.md记录最新事实，RUNBOOK.md给出恢复命令和多会话规则；原Git仓库也保存了可版本回滚的交接副本。

改善主要来自**分任务开新的短会话，并通过文件/Git交接**。把原来的长对话移入项目并不会缩短历史，也不会扩大单会话上下文；多个会话不能默认知道彼此的完整聊天。官方AGENTS.md说明：https://learn.chatgpt.com/docs/agent-configuration/agents-md 。

以后打开左侧STGPlanner项目，点新建会话，首条可输入：

> 先读取D:/STGPlanner/AGENTS.md、D:/STGPlanner/codex/STATUS.md和RUNBOOK.md，按最新状态接手本会话任务，暂不启动仿真。

建议分为算法长测、报告论文对照、后续新功能三个主题。两个新会话已创建，仅初始化与待命，不自动启动新的实验任务。需要恢复时，在实验会话明确说“恢复GBP2完整验证”；原长对话留作历史查询即可。

一套WSL/ROS/Gazebo同一时间由一个会话控制；共享Git目录一次只允许一个会话写入/切分支，独立代码工作采用不同工作树。状态文件和锁记录提供协调，不是强制文件锁。

暂停前GBP2第六轮已突破41%，在1082.027仿真秒达到54.153530%，1179.247米；因用户暂停结束，停车检查通过，尚未达到95%。下次须新开完整试验，不能把本轮当作完整2400秒长测或自然完成。最新正式部署报告尚待恢复验证后更新，本次只完成项目迁移和交接配置。

项目内路径：

- 最新交接：D:/STGPlanner/codex/STATUS.md
- 恢复与协作：D:/STGPlanner/codex/RUNBOOK.md
- 当前暂停记录：D:/STGPlanner/codex/PAUSED.json
- 工具草稿/报告副本：D:/STGPlanner/codex/work、outputs
- 真正Git仓库：D:/STGPlanner/catkin_ws/src/STGPlanner
- 最新试验：D:/STGPlanner/benchmarks/results/repair_formal_gbp2_06

原会话工作区和交付全部保留；项目内复制的文件有SHA256迁移清单，不重新安装、不重建场景、不删除旧证据。
