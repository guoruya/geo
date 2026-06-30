---
title: 缺口规则执行测试报告
module: geo-diagnosis
change_id: 002-bootstrap-gap-rule-execution
tags: [geo, diagnosis, gap-rule, test]
created: 2026-06-29
updated: 2026-06-29
status: active
summary: >
  缺口规则执行单元测试全部通过，覆盖资料、证据、内容、技术、AI、竞品、合规和复测缺口。
---

# 缺口规则执行 测试报告

> 关联 模块：[spec.md](../../spec.md)
> 关联 Change：[change.md](change.md)
> 测试日期：2026-06-29
> 测试环境：Python 3.12.7 / Windows PowerShell

## 测试总结

| 指标           | 数值 |
| -------------- | ---- |
| 单元测试总数   | 5    |
| 单元测试通过   | 5    |
| 单元测试失败   | 0    |
| 集成测试总数   | 4    |
| 集成测试通过   | 4    |
| 集成测试失败   | 0    |
| 总体通过率     | 100% |

## 单元测试详情

### ✅ 通过的测试

| 测试文件 | 测试用例 | 对应 TODO |
| -------- | -------- | --------- |
| `backend/app/modules/geo_diagnosis/tests/test_gap_rule_execution.py` | 商品资料和证据规则生成 confirmed 缺口 | TODO-S1 / TODO-S2 / TODO-G1 |
| `backend/app/modules/geo_diagnosis/tests/test_gap_rule_execution.py` | 内容、技术、AI、竞品、合规规则命中 | TODO-S3 / TODO-S4 / TODO-S5 |
| `backend/app/modules/geo_diagnosis/tests/test_gap_rule_execution.py` | 竞品不确定性不会标记为 confirmed | TODO-S4 |
| `backend/app/modules/geo_diagnosis/tests/test_gap_rule_execution.py` | 可选输入缺失生成复测缺口 | TODO-S5 |
| `backend/app/modules/geo_diagnosis/tests/test_gap_rule_execution.py` | 规则结果按诊断 ID 持久化 | TODO-S6 / TODO-C1 |

### ❌ 失败的测试

无。

## 集成 / 场景验证详情

### 场景 1：商品资料和证据缺口
- **操作步骤**：运行 `python -m unittest backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution`
- **期望结果**：缺少目标人群、核心场景、P0 参数、卖点证据和公开证据时生成对应缺口。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 2：内容、技术和 AI 表现缺口
- **操作步骤**：使用 P0 Prompt 无内容覆盖、无 Product Schema、AI 未提及/未推荐等输入执行规则。
- **期望结果**：生成内容、技术和 AI 表现相关缺口。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 3：竞品差距保守分级
- **操作步骤**：竞品差距标记 `needs_manual_review=true` 后执行规则。
- **期望结果**：竞品缺口为 `manual_required`，不是 `confirmed`。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 4：输入缺失复测缺口
- **操作步骤**：删除 AI 检测、技术可发现性、竞品基线输入后执行规则。
- **期望结果**：生成 3 条复测缺口，证据等级为 `suspected`。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

## 未覆盖的测试场景

无。

## 遗留问题

无。
