---
title: 优化建议生成代码审查报告
module: geo-diagnosis
change_id: 004-bootstrap-optimization-recommendation
tags: [geo, diagnosis, recommendation, review]
created: 2026-06-29
updated: 2026-06-29
status: active
summary: >
  优化建议生成实现覆盖建议映射、优先级、证据等级约束和追溯关系，无 P0/P1 问题。
---

# 优化建议生成 代码审查报告

> 模块 spec：[spec.md](../../spec.md)
> 关联 Change：[change.md](change.md)
> 审查日期：2026-06-29
> 审查范围：`constants.py`、`schemas.py`、`models.py`、`repositories.py`、`services/recommendation_generation.py`、`tests/test_recommendation_generation.py`

## 审查总结

实现按缺口类型生成建议类型、承接工作台、优先级和状态，`manual_required` 不进入可执行候选。建议保留诊断、租户、商品、规则和原始缺口追溯关系，并避免同规则同描述下的 ID 冲突。✅ 可进入归档前状态。

## P0 - 必须修复（阻塞性问题）

无。

## P1 - 建议修复（重要但不阻塞）

无。

## P2 - 可选优化（锦上添花）

无。

## 验收标准覆盖检查

| AC 编号 | 描述 | 状态 |
|---------|------|------|
| AC-1 | 内容缺口生成内容制作台建议 | ✅ 通过 |
| AC-2 | 技术缺口生成技术收录优化建议 | ✅ 通过 |
| AC-3 | manual_required 不生成 confirmed 可执行建议 | ✅ 通过 |
| AC-4 | 证据缺口生成证据补充建议 | ✅ 通过 |
| AC-5 | 复测缺口生成复测建议但不执行复测 | ✅ 通过 |

## TODO 完成度检查

| TODO | 描述 | 状态 |
|------|------|------|
| TODO-S1 | 定义优化建议数据结构 | ✅ 完成 |
| TODO-S2 | 实现缺口类型到建议类型和承接工作台的映射 | ✅ 完成 |
| TODO-S3 | 实现建议优先级判定 | ✅ 完成 |
| TODO-S4 | 实现证据等级约束 | ✅ 完成 |
| TODO-S5 | 持久化 optimization_recommendation | ✅ 完成 |
| TODO-C1 | 提供内部建议生成调用入口 | ✅ 完成 |
| TODO-G1 | 定义建议类型、承接工作台和建议状态枚举 | ✅ 完成 |
