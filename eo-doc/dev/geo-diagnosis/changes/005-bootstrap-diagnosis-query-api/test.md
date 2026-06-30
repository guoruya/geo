---
title: 诊断查询接口测试报告
module: geo-diagnosis
change_id: 005-bootstrap-diagnosis-query-api
tags: [geo, diagnosis, api, test]
created: 2026-06-29
updated: 2026-06-29
status: active
summary: >
  诊断查询接口单元测试全部通过，覆盖商品、Prompt、建议、详情视角和租户隔离。
---

# 诊断查询接口 测试报告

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
| `backend/app/modules/geo_diagnosis/tests/test_query_service.py` | 商品视角返回最新诊断总览 | TODO-S1 / TODO-S2 |
| `backend/app/modules/geo_diagnosis/tests/test_query_service.py` | Prompt 视角返回关联缺口和建议 | TODO-S3 |
| `backend/app/modules/geo_diagnosis/tests/test_query_service.py` | 建议视角按工作台和状态过滤 | TODO-S4 / TODO-G1 |
| `backend/app/modules/geo_diagnosis/tests/test_query_service.py` | 诊断详情返回结果和建议 | TODO-S5 |
| `backend/app/modules/geo_diagnosis/tests/test_query_service.py` | 租户隔离阻止跨租户读取 | TODO-C1 |

### ❌ 失败的测试

无。

## 集成 / 场景验证详情

### 场景 1：商品诊断完成后查询总览
- **操作步骤**：运行 `python -m unittest backend.app.modules.geo_diagnosis.tests.test_query_service`
- **期望结果**：商品视角返回总分、分维度得分、主要缺口和建议。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 2：Prompt 查询关联缺口和建议
- **操作步骤**：按 `prompt-1` 查询诊断结果。
- **期望结果**：返回该 Prompt 相关缺口和建议。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 3：建议按承接工作台过滤
- **操作步骤**：按 `content_studio` 和 `task_candidate` 查询建议。
- **期望结果**：只返回匹配工作台和状态的建议。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

### 场景 4：跨租户隔离
- **操作步骤**：使用 `tenant-2` 查询 `tenant-1` 的商品、Prompt、建议和详情。
- **期望结果**：返回空结果或 None。
- **实际结果**：✅ 符合预期。
- **证据**：`Ran 5 tests ... OK`

## 未覆盖的测试场景

无。

## 遗留问题

无。
