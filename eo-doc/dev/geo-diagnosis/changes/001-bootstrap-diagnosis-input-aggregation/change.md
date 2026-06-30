---
title: 诊断输入聚合 Bootstrap
module: geo-diagnosis
change_id: 001-bootstrap-diagnosis-input-aggregation
change_type: bootstrap
tags: [geo, diagnosis, input]
created: 2026-06-29
updated: 2026-06-29
status: archived
summary: >
  落地商品 GEO 诊断的触发上下文、输入快照聚合、缺失维度记录和快照引用能力。
---

# 诊断输入聚合 Bootstrap

> 所属模块：[geo-diagnosis](../../spec.md)
> 变更编号：001-bootstrap-diagnosis-input-aggregation
> 变更类型：bootstrap
> 创建日期：2026-06-29

## 1. 变更意图（Why）

商品 GEO 诊断后续的规则执行、评分、建议生成和查询都依赖一次稳定、可追溯的诊断输入。本 change 先建立诊断触发上下文和输入快照聚合能力，让系统能在资料不完整时继续诊断，并把不可判定维度明确记录下来。

## 2. 范围（What）

### 2.1 In Scope

- 接收新商品接入、AI 检测完成、周期任务、人工触发四类诊断请求。
- 创建单次诊断上下文，记录租户、商品、触发类型和触发时间。
- 聚合商品基础资料、参数卖点、证据、Prompt、内容覆盖、AI 检测、技术可发现性、竞品基线和规则配置的本次快照。
- 记录输入缺失、部分不可用和不可判定维度。
- 输出供后续规则执行使用的标准化诊断输入对象和快照引用。

### 2.2 Out of Scope

- 不执行缺口规则。
- 不计算健康分或分维度得分。
- 不生成诊断明细和优化建议。
- 不提供前端查询接口。
- 不直接实现商品、证据、内容、检测、技术或竞品外部模块能力。

### 2.3 涉及文件（预估）

- `backend/app/modules/geo_diagnosis/`
- `backend/app/modules/geo_diagnosis/models.py`
- `backend/app/modules/geo_diagnosis/schemas.py`
- `backend/app/modules/geo_diagnosis/services/input_aggregation.py`
- `backend/app/modules/geo_diagnosis/repositories.py`
- `backend/app/modules/geo_diagnosis/tests/`

### 2.4 流程图（变更后完整流程 + Delta 高亮）

```mermaid
flowchart TD
    A[接收诊断触发]:::new --> B[创建诊断上下文]:::new
    B --> C[拉取商品资料快照]:::new
    B --> D[拉取证据快照]:::new
    B --> E[拉取 Prompt 与内容覆盖快照]:::new
    B --> F[拉取 AI 检测/技术/竞品快照]:::new
    B --> G[拉取规则配置]:::new
    C --> H[标准化诊断输入]:::new
    D --> H
    E --> H
    F --> H
    G --> H
    H --> I{输入是否齐备}:::new
    I -->|否| J[记录缺失维度和不可判定项]:::new
    I -->|是| K[生成快照引用]:::new
    J --> K
    K --> L[输出给缺口规则执行]:::new

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef changed fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.1 输入` — 本 change 实现诊断触发上下文与各类输入快照的聚合结构。
- `spec.md §3.2 输出` — 本 change 仅实现诊断输入快照引用、失败或部分完成状态的基础输出。
- `spec.md §3.3 核心行为描述` — 本 change 实现第 1、2、3、9 条中与诊断上下文、输入快照、资料缺失和不可判定维度相关的部分。
- `spec.md §4.2 安全要求` — 本 change 实现输入快照按租户隔离和审计痕迹的基础字段。
- `spec.md §5.1 明确包含` — 本 change 仅实现诊断输入快照追溯的基础能力。

#### 3.B.2 与其他 bootstrap change 的边界

- 本 change 认领输入聚合、缺失维度记录和快照引用。
- `002-bootstrap-gap-rule-execution` 认领缺口规则执行，不重复拉取输入。
- `003-bootstrap-diagnosis-result-and-score` 认领诊断结果构建和健康分计算，消费本 change 输出。
- `004-bootstrap-optimization-recommendation` 认领优化建议生成，消费诊断明细。
- `005-bootstrap-diagnosis-query-api` 认领只读查询接口，消费已落库的诊断结果和建议。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `geo_diagnosis` 模块内建立诊断输入聚合服务。入口接收诊断触发请求，生成诊断上下文，再按统一接口读取或接收外部模块的快照数据，最终输出标准化的 `DiagnosisInputSnapshot`。资料缺失不导致流程失败，而是记录为缺失维度，交由后续规则执行生成对应缺口。

快照引用只保存本次诊断依赖的对象标识、版本、时间和可追溯元数据，不复制外部模块的完整业务实现。若外部输入不可用，聚合服务返回部分完成状态，并标记不可判定维度。

### 4.2 外部/内部依赖

- 外部：商品资产中心、证据库、关键词与 Prompt 库、内容资产库、AI 推荐检测中心、技术收录中心、竞品情报系统。
- 内部：后续缺口规则执行器、诊断结果构建器。

### 4.3 TODO 拆解

#### 核心逻辑 / Runtime

- [x] **TODO-S1: 建立诊断触发上下文模型**
  - **描述**：定义诊断触发类型、租户 ID、商品 ID、触发时间、关联检测批次等上下文字段。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/schemas.py`、`backend/app/modules/geo_diagnosis/models.py`
  - **依赖**：无
  - **验收标准**：四类触发请求都能转换成统一诊断上下文。

- [x] **TODO-S2: 实现输入快照聚合服务**
  - **描述**：聚合商品资料、参数卖点、证据、Prompt、内容覆盖、AI 检测、技术可发现性、竞品基线和规则配置。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/input_aggregation.py`
  - **依赖**：TODO-S1
  - **验收标准**：给定完整输入时，服务返回包含全部必需维度的标准化快照。

- [x] **TODO-S3: 记录缺失维度和不可判定项**
  - **描述**：当某类输入缺失或不可用时，保留已获取输入，并记录缺失维度、原因和影响范围。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/input_aggregation.py`
  - **依赖**：TODO-S2
  - **验收标准**：缺少 AI 检测、技术或竞品输入时，不中断聚合流程，并输出不可判定维度。

- [x] **TODO-S4: 持久化输入快照引用**
  - **描述**：保存本次诊断依赖的外部对象引用、版本、时间和来源信息，供审计和追溯。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/models.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S2、TODO-S3
  - **验收标准**：一次诊断可以查到对应输入快照引用和缺失维度记录。

#### 表现层 / Tooling

- [x] **TODO-C1: 提供内部触发入口**
  - **描述**：提供给任务系统或人工触发调用的诊断输入聚合入口，返回聚合结果 ID 或错误状态。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/routes.py`
  - **依赖**：TODO-S1、TODO-S4
  - **验收标准**：接口可接收合法触发请求，并返回诊断上下文标识。

#### 共享 / 通用

- [x] **TODO-G1: 定义快照状态和缺失维度枚举**
  - **描述**：统一输入维度、触发类型、聚合状态、缺失原因等枚举。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/constants.py`
  - **依赖**：无
  - **验收标准**：核心服务和测试复用同一套枚举，不使用散落字符串。

### 4.4 依赖关系与执行顺序

- TODO-G1 与 TODO-S1 可并行。
- TODO-G1 + TODO-S1 → TODO-S2 → TODO-S3。
- TODO-S2 + TODO-S3 → TODO-S4 → TODO-C1。

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-1**
  - Given 某商品缺少目标人群和核心场景，且 P0 参数为空
  - When 用户触发商品诊断
  - Then 输入聚合结果保留缺失字段信息，供后续规则生成资料类缺口。

- **AC-2 ≡ spec §6 AC-6**
  - Given 某些外部输入不可用
  - When 系统执行诊断输入聚合
  - Then 系统只输出已有输入快照，并标记缺失维度和不可判定范围。

- **AC-3**
  - Given 一次 AI 检测完成触发诊断
  - When 聚合服务处理该触发请求
  - Then 诊断上下文包含租户、商品、检测批次、触发类型和触发时间。

## 6. 测试标准

### 6.1 单元测试覆盖点

- 四类触发类型转换为统一诊断上下文。
- 完整输入聚合为标准化快照。
- 可选输入缺失时返回部分完成状态。
- 快照引用保存外部对象 ID、版本和来源。
- 租户 ID 在上下文、快照引用和持久化记录中保持一致。

### 6.2 集成 / 场景验证

- 场景一：完整商品资料触发诊断，成功生成诊断上下文和输入快照引用。
- 场景二：缺少 AI 检测和竞品基线输入，聚合仍成功，但结果标记不可判定维度。
- 场景三：跨租户商品 ID 不能混入同一次诊断上下文。

## 7. 影响评估

- **向后兼容**：是。当前为新模块首次落地。
- **数据影响**：是。需要新增诊断上下文、输入快照引用和缺失维度记录相关存储。
- **依赖影响**：后续缺口规则执行、评分、建议生成和查询接口依赖本 change 输出。
- **回滚策略**：禁用诊断触发入口，并回滚新增表或保留空表不再写入。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 外部模块接口尚未稳定 | 输入聚合字段可能反复变化 | 用快照适配层隔离外部结构，核心诊断只依赖标准化输入 |
| 资料缺失被误判为系统失败 | 后续规则无法输出资料类缺口 | 聚合状态区分失败、部分完成和完成 |
| 快照保存过重 | 存储膨胀和追溯成本升高 | 保存引用和必要摘要，不复制完整外部对象 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- 2026-06-29：完成 TODO-G1、TODO-S1、TODO-S2、TODO-S3、TODO-S4、TODO-C1。
- **偏差记录**：链接 `implement.md`（若有）
- 无。
- **测试报告**：链接 `test.md`
- 待 `/eo-test` 生成；当前实现自测命令：`python -m unittest backend.app.modules.geo_diagnosis.tests.test_input_aggregation`。
- **审查报告**：链接 `review.md`
- **归档日期**：
- 2026-06-29
