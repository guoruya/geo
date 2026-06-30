# AGENTS.md

## 协作约定

### 编码前先思考

不要假设，不要藏着困惑。如果需求有歧义，先问清楚再动手；如果有更简单的方案，说出来，不要默默选一个方向就跑；如果搞不懂在做什么，停下来把不清楚的地方说清楚。

### 简洁优先

用最少的代码解决问题。不要添加没人要求的功能，不要为一次性代码创建抽象层，不要为"将来可能有用"的场景做提前设计。200 行能搞定的事，不要写成 1000 行。

检验标准只有一个：这段代码会不会让资深工程师皱眉头说"过度设计了"？

### 精准修改

只动该动的地方。修 bug 时不要顺手重构相邻代码，不要"改进"和任务无关的地方，不要改变代码风格。每一行改动都应该能直接追溯到这次任务的需求。

### 目标驱动执行

把模糊指令变成可验证的目标。"添加校验"不是任务，"为非法输入写测试，然后让测试通过"才是。"修一个 bug"不是任务，"写一个能复现这个 bug 的测试，然后让它通过"才是。用测试定义成功标准，让 AI 自己循环执行直到通过。

<!-- eo-doc:start -->
## eo-doc 文档体系（代码侧）

代码侧文档根目录 `eo-doc/`。本表即目录索引，按任务类型读对应子目录 INDEX，不要一次性读完。

涉及代码时：`agent-handbook/INDEX.md` 是必读的代码地图指南。先扫 INDEX 定位模块，再按需读具体模块详情，不要通读。

| 目录 | 用途 | 何时读 |
|------|------|--------|
| [agent-handbook/](eo-doc/agent-handbook/INDEX.md) | 代码架构、模块入口、接口索引 | 看/改代码前先读 INDEX，按需深入 |
| [dev/](eo-doc/dev/INDEX.md) | 功能开发文档（spec/change/review） | 查模块基线、变更和评审结果 |
| [templates/](eo-doc/templates/) | eo-* 技能扩展点 | eo-* 技能启动时自动读取 |

> 项目管理侧（roadmap / backlog / decisions / lessons / 原始 PRD 与设计）见 `.eo-project.json` 的 `project_root` 字段。
<!-- eo-doc:end -->

<!-- eo-project:start -->
## EO-Project

本项目通过 `.eo-project.json` 关联到项目管理侧：`D:/gsj/8/obsidian/laofengbo/projects/GEO2.0`

- 模式：`vault`
- 项目管理侧（roadmap / backlog / decisions / lessons 等）：`D:/gsj/8/obsidian/laofengbo/projects/GEO2.0`
- 代码侧文档：`eo-doc/`

### 待办提醒

当对话中出现"以后要做"、"TODO"、"先跳过"、"回头处理"等信号，或用户做了 workaround 时，主动提示：

> 检测到待办事项：「{内容}」。要加入项目 backlog 吗？

用户确认后，追加到 `D:/gsj/8/obsidian/laofengbo/projects/GEO2.0/backlog.md`。

### 决策同步

当对话中出现关键技术决策（选型、架构、方案取舍），提示：

> 这是一个关键决策。要记录到 decisions/ 吗？

用户确认后，在 `D:/gsj/8/obsidian/laofengbo/projects/GEO2.0/decisions/` 创建决策记录。

### 经验教训

当用户提到"踩坑"、"下次不这么干"、"学到了"时，提示：

> 要记录到 lessons/ 吗？

用户确认后，在 `D:/gsj/8/obsidian/laofengbo/projects/GEO2.0/lessons/` 创建经验记录。
<!-- eo-project:end -->
