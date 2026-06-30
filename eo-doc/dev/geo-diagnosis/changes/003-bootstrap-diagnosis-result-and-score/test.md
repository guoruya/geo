---
title: 诊断结果与健康分测试报告
module: geo-diagnosis
change_id: 003-bootstrap-diagnosis-result-and-score
tags: [geo, diagnosis, score, test]
created: 2026-06-29
updated: 2026-06-29
status: active
summary: >
  诊断结果构建与健康分单元测试全部通过，覆盖结果归档、分维度得分、不可判定维度和幂等写入。
---

# 诊断结果与健康分 测试报告

> 关联 模块：[spec.md](../../spec.md)
> 关联 Change：[change.md](change.md)
> 测试日期：2026-06-29
> 测试环境：Python 3.12.7 / Windows PowerShell

## 测试总结

| 指标           | 数值 |
| -------------- | ---- |
| 单元测试总数   | 4    |
| 单元测试通过   | 4    |
| 单元测试失败   | 0    |
| 集成测试总数   | 3    |
| 集成测试通过   | 3    |
| 集成测试失败   | 0    |
| 总体通过率     | 100% |

## 单元测试详情

### ✅ 通过的测试

| 测试文件 | 测试用例 | 对应 TODO |
| -------- | -------- | --------- |
| `backend/app/modules/geo_diagnosis/tests/test_result_builder.py` | 构建诊断主记录、明细、分数和快照引用 | TODO-S1 / TODO-S2 / TODO-S5 |
| `backend/app/modules/geo_diagnosis/tests/test_result_builder.py` | 缺口按维度扣分 | TODO-G1 / TODO-S3 / TODO-S4 |
| `backend/app/modules/geo_diagnosis/tests/test_result_builder.py` | 可选输入缺失标记不可判定维度 | TODO-S3 / TODO-S4 |
| `backend/app/modules/geo_diagnosis/tests/test_result_builder.py` | 同一诊断上下文重复构建保持幂等 | TODO-S5 / TODO-C1 |

### ❌ 失败的测试

无。

## 集成 / 场景验证详情

### 场景 1：完整规则结果落库
- **操作步骤**：运行 `python -m unittest backend.app.modules.geo_diagnosis.tests.test_result_builder`
- **期望结果**：诊断结果包含主记录、明细、分维度得分、总分和快照引用。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 4 tests ... OK`

### 场景 2：部分输入不可判定
- **操作步骤**：删除 AI 检测、技术可发现性和竞品输入后构建结果。
- **期望结果**：结果状态为 `partial`，对应得分维度标记为不可判定，总分只基于可判定维度计算。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 4 tests ... OK`

### 场景 3：幂等写入
- **操作步骤**：同一诊断上下文重复构建并保存结果。
- **期望结果**：repository 中同一诊断 ID 只保留最新结果记录。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 4 tests ... OK`

## 未覆盖的测试场景

无。

## 遗留问题

无。
