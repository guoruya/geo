---
title: 关键词与 Prompt 管理模块 Spec 审查报告
spec_name: keyword-prompt
tags: [keyword, prompt, review]
created: 2026-06-30
updated: 2026-06-30
status: active
summary: >
  Spec 结构完整、边界可执行，且明确 V1 排除项，当前可进入 bootstrap change 阶段。
---

# 关键词与 Prompt 管理模块 Spec 审查报告

> 关联 Spec：[spec.md](spec.md)
> 审查日期：2026-06-30
> Spec 状态：已确认

## 审查总结

该 Spec 明确了 `keyword-prompt` 的职责边界、输入输出、优先级规则、禁用控制和标准化查询契约，且对接 `geo-diagnosis`、`ai-detection`、`content-production` 的输入角色写得清晰。结论：✅ 该基线可进入 `bootstrap` change 阶段。

## P0 - 必须修订（阻塞）

无。

## P1 - 建议修订（不阻塞）

无。

## 结构完整性检查

| 章节 | 状态 | 备注 |
|------|------|------|
| 1.1 模块简述 | ✅ | 职责边界集中于关键词/Prompt 底座 |
| 1.2 所属系统 | ✅ | 三个上游模块接入关系明确 |
| 1.4 模块架构图 | ✅ | 依赖关系与结果流清晰 |
| 2.2 用户故事 | ✅ | 覆盖运营、研发、内容侧 |
| 3.1 输入 | ✅ | 商品、场景、意图、上下文和过滤维度完整 |
| 3.2 输出 | ✅ | 上游消费对象和追溯字段可观测 |
| 3.3 核心行为 | ✅ | 覆盖排序、过滤、追溯和回退 |
| 3.4 业务规则与约束 | ✅ | 包含去重优先级、状态、租户与 scope 规则 |
| 3.5 流程图 | ✅ | 查询、回退、审计链路完整 |
| 5.1-5.3 边界与限制 | ✅ | 明确不做抓取、扩词、LLM 调用及资产字段复制 |
| 6 验收标准 | ✅ | Given-When-Then 覆盖关键业务分支 |
| 7 开放问题 | ✅ | 记录待决边界，便于 V1 分批补充 |

## 结论

当前 `status: confirmed`，`P0/P1` 均无。可进入 `eo-implement`。

