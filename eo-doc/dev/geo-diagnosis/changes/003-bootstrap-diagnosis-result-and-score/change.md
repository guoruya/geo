---
title: 诊断结果与健康分 Bootstrap
module: geo-diagnosis
change_id: 003-bootstrap-diagnosis-result-and-score
change_type: bootstrap
tags: [geo, diagnosis, score]
created: 2026-06-29
updated: 2026-06-29
status: archived
summary: >
  落地诊断主记录、诊断明细归档、证据等级汇总、不可判定维度记录和商品 GEO 健康分计算能力。
---

# 诊断结果与健康分 Bootstrap

> 所属模块：[geo-diagnosis](../../spec.md)
> 变更编号：003-bootstrap-diagnosis-result-and-score
> 变更类型：bootstrap
> 创建日期：2026-06-29

## 1. 变更意图（Why）

缺口规则执行后，系统需要把规则命中结果沉淀为一次可查询、可比较、可审计的诊断结果，并计算商品 GEO 健康分和各分维度得分。本 change 建立诊断主记录、明细归档和评分能力，为后续优化建议生成与诊断查询提供稳定数据源。

## 2. 范围（What）

### 2.1 In Scope

- 生成 `geo_diagnosis` 诊断主记录，记录总分、分维度得分、摘要、触发信息和状态。
- 持久化 `geo_diagnosis_item` 诊断明细，关联缺口类型、严重程度、证据等级、原因和建议动作。
- 保证同一诊断上下文重试时结果写入幂等，不产生重复主记录或重复明细。
- 汇总输入缺失导致的不可判定维度。
- 按商品资料完整度、证据可信度、内容覆盖度、技术可发现性、AI 推荐表现、竞品差距修复度计算分维度得分。
- 计算商品 GEO 健康分，用于排序、比较和复盘。
- 保留诊断结果到输入快照、规则命中和证据等级的追溯关系。

### 2.2 Out of Scope

- 不拉取或聚合诊断输入。
- 不新增缺口规则。
- 不生成优化建议记录。
- 不提供前端查询接口。
- 不执行任务下发、内容生成、页面修复、证据补采或复测。

### 2.3 涉及文件（预估）

- `backend/app/modules/geo_diagnosis/models.py`
- `backend/app/modules/geo_diagnosis/schemas.py`
- `backend/app/modules/geo_diagnosis/constants.py`
- `backend/app/modules/geo_diagnosis/services/result_builder.py`
- `backend/app/modules/geo_diagnosis/services/score_calculation.py`
- `backend/app/modules/geo_diagnosis/repositories.py`
- `backend/app/modules/geo_diagnosis/tests/`

### 2.4 流程图（变更后完整流程 + Delta 高亮）

```mermaid
flowchart TD
    A[读取诊断上下文和输入快照引用]:::extern --> B[读取缺口规则结果]:::extern
    B --> C[构建诊断明细]:::new
    C --> D[汇总证据等级和不可判定维度]:::new
    D --> E[计算分维度得分]:::new
    E --> F[计算 GEO 健康分]:::new
    F --> G[生成诊断摘要和状态]:::new
    G --> H[保存 geo_diagnosis 主记录]:::new
    C --> I[保存 geo_diagnosis_item 明细]:::new
    H --> J[输出给建议生成和查询接口]:::extern
    I --> J

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef changed fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.2 输出` — 本 change 实现 `geo_diagnosis` 诊断主记录、`geo_diagnosis_item` 诊断明细归档和失败或部分完成状态。
- `spec.md §3.3 核心行为描述` — 本 change 实现第 5、6、7、9 条中与诊断明细结构、证据等级、健康分和不可判定维度相关的部分。
- `spec.md §3.4 业务规则与约束` — 本 change 实现健康分由六个分维度组成、评分不替代缺口明细的约束。
- `spec.md §5.1 明确包含` — 本 change 实现商品 GEO 健康分计算、诊断明细生成和证据等级标注结果沉淀。
- `spec.md §6 验收标准` — 本 change 覆盖 AC-6、AC-7，并为 AC-1 至 AC-5 的结果展示提供数据基础。

#### 3.B.2 与其他 bootstrap change 的边界

- `001-bootstrap-diagnosis-input-aggregation` 认领输入聚合、缺失维度记录和快照引用；本 change 只消费其诊断上下文和快照引用。
- `002-bootstrap-gap-rule-execution` 认领缺口规则执行和规则命中结果；本 change 不重新判定缺口。
- 本 change 认领诊断结果构建、明细归档、证据等级汇总、不可判定维度沉淀和健康分计算。
- `004-bootstrap-optimization-recommendation` 认领优化建议生成，消费本 change 的诊断结果和明细。
- `005-bootstrap-diagnosis-query-api` 认领只读查询接口，消费本 change 的持久化结果。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `geo_diagnosis` 模块内新增诊断结果构建器和评分计算器。结果构建器接收诊断上下文、输入快照引用和缺口规则结果，生成诊断主记录与诊断明细；评分计算器基于分维度规则计算得分，并把不可判定维度从可判定维度中剥离，避免凭空给出确定结论。

评分用于排序和比较，不覆盖缺口明细。所有分数都必须能回溯到规则命中、输入缺失或证据等级，不允许只保存一个不可解释的总分。

同一诊断上下文重试时，结果写入必须保持幂等；允许更新同一结果版本，不允许产生重复主记录或重复明细。

### 4.2 外部/内部依赖

- 外部：无新增外部服务依赖。
- 内部：依赖 `001-bootstrap-diagnosis-input-aggregation` 的诊断上下文和输入快照引用；依赖 `002-bootstrap-gap-rule-execution` 的缺口明细和证据等级。
- 后续：`004-bootstrap-optimization-recommendation` 和 `005-bootstrap-diagnosis-query-api` 消费本 change 输出。

### 4.3 TODO 拆解

#### 核心逻辑 / Runtime

- [x] **TODO-S1: 定义诊断主记录和明细模型**
  - **描述**：定义 `geo_diagnosis` 与 `geo_diagnosis_item` 的核心字段、状态、分数、摘要、证据等级和关联关系。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/models.py`、`backend/app/modules/geo_diagnosis/schemas.py`
  - **依赖**：无
  - **验收标准**：主记录能关联租户、商品、触发上下文、输入快照和多条诊断明细。

- [x] **TODO-S2: 实现诊断明细归档**
  - **描述**：把缺口规则结果转换为可持久化的诊断明细，保留缺口类型、严重程度、关联对象、原因、建议动作和证据等级。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/result_builder.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S1
  - **验收标准**：一次诊断的规则命中结果全部保存为诊断明细，并能追溯到规则结果。

- [x] **TODO-S3: 实现分维度得分计算**
  - **描述**：计算商品资料完整度、证据可信度、内容覆盖度、技术可发现性、AI 推荐表现、竞品差距修复度六个维度得分。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/score_calculation.py`
  - **依赖**：TODO-S1、TODO-S2
  - **验收标准**：每个维度都有明确输入依据，缺失输入对应维度标记为不可判定或部分判定。

- [x] **TODO-S4: 实现 GEO 健康分和诊断摘要**
  - **描述**：按权重汇总分维度得分，生成总分、主要缺口摘要、不可判定维度和诊断状态。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/score_calculation.py`、`backend/app/modules/geo_diagnosis/services/result_builder.py`
  - **依赖**：TODO-S3
  - **验收标准**：总分只基于可判定维度计算，并在结果中保留不可判定维度说明。

- [x] **TODO-S5: 持久化诊断结果**
  - **描述**：保存诊断主记录、分维度得分、总分、摘要、状态、明细和输入快照引用，并保证同一诊断上下文重试时写入幂等。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S2、TODO-S4
  - **验收标准**：一次诊断完成后，可通过诊断 ID 查到主记录、分数、明细和快照引用；同一诊断上下文重试不会产生重复记录。

#### 表现层 / Tooling

- [x] **TODO-C1: 提供内部结果构建入口**
  - **描述**：提供给诊断编排流程调用的内部入口，接收诊断上下文和规则结果，返回诊断结果 ID。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/result_builder.py`
  - **依赖**：TODO-S5
  - **验收标准**：诊断流程可在规则执行完成后调用该入口完成结果落库。

#### 共享 / 通用

- [x] **TODO-G1: 定义评分维度、诊断状态和权重配置**
  - **描述**：统一评分维度、诊断状态、不可判定维度、默认权重和分数边界。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/constants.py`
  - **依赖**：无
  - **验收标准**：评分服务、结果模型和测试复用同一套枚举和权重配置。

### 4.4 依赖关系与执行顺序

- TODO-G1 与 TODO-S1 可并行。
- TODO-S1 → TODO-S2。
- TODO-G1 + TODO-S2 → TODO-S3 → TODO-S4。
- TODO-S2 + TODO-S4 → TODO-S5 → TODO-C1。

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-6**
  - Given 某些外部输入不可用
  - When 系统构建诊断结果和健康分
  - Then 系统只对可判定维度计算结论，并在诊断结果中标记缺失维度，不伪造已确认缺口。

- **AC-2 ≡ spec §6 AC-7**
  - Given 系统完成一次诊断
  - When 用户查看诊断详情
  - Then 数据层已保存总分、分维度得分、缺口明细、证据等级和输入快照引用之间的对应关系。

- **AC-3**
  - Given 规则执行输出多条缺口明细
  - When 结果构建器保存诊断结果
  - Then 每条明细都能关联诊断主记录、缺口类型、严重程度、原因说明和证据等级。

## 6. 测试标准

### 6.1 单元测试覆盖点

- 诊断主记录和明细结构字段完整性。
- 缺口规则结果到诊断明细的转换。
- 六个分维度得分计算。
- 不可判定维度不参与伪确定结论。
- 总分边界：最低分、最高分、部分维度缺失、全部维度不可判定。
- 诊断摘要包含主要缺口和不可判定维度。
- 同一诊断上下文重复执行时结果写入幂等。

### 6.2 集成 / 场景验证

- 场景一：输入完整且有多类缺口，生成主记录、明细、分维度得分和总分。
- 场景二：缺少 AI 检测和竞品输入，结果标记不可判定维度，总分不伪造这两个维度的确定结论。
- 场景三：同一次诊断的主记录、明细和快照引用可以通过诊断 ID 串联追溯。
- 场景四：同一诊断上下文重复执行，不新增重复主记录或明细。

## 7. 影响评估

- **向后兼容**：是。当前为新模块 bootstrap 落地。
- **数据影响**：是。需要新增或落地诊断主记录、诊断明细、分维度得分和状态字段。
- **依赖影响**：依赖输入聚合与缺口规则执行；建议生成和查询接口依赖本 change 输出。
- **回滚策略**：禁用结果构建入口；保留输入聚合和规则执行能力，不再生成新的诊断主记录。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 分数掩盖缺口明细 | 用户只看总分导致误判 | 评分结果必须关联缺口明细和不可判定维度 |
| 输入缺失时仍给出确定分数 | 诊断可信度下降 | 缺失维度单独标记，不伪造 `confirmed` 结论 |
| 权重过早复杂化 | bootstrap 范围膨胀 | V1 使用默认权重配置，不做运营后台配置 |
| 结果和规则输出重复存储不一致 | 审计困难 | 结果明细保存规则结果引用和快照引用 |
| 重试产生重复结果 | 数据污染 | 以诊断上下文作为幂等键更新同一结果版本 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- 2026-06-29：完成 TODO-G1、TODO-S1、TODO-S2、TODO-S3、TODO-S4、TODO-S5、TODO-C1。
- **偏差记录**：链接 `implement.md`（若有）
- 无。
- **测试报告**：链接 `test.md`
- 待 `/eo-test` 生成；当前实现自测命令：`python -m unittest backend.app.modules.geo_diagnosis.tests.test_input_aggregation backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution backend.app.modules.geo_diagnosis.tests.test_result_builder`。
- **审查报告**：链接 `review.md`
- **归档日期**：
- 2026-06-29
