---
title: 诊断查询接口 Bootstrap
module: geo-diagnosis
change_id: 005-bootstrap-diagnosis-query-api
change_type: bootstrap
tags: [geo, diagnosis, api]
created: 2026-06-29
updated: 2026-06-29
status: archived
summary: >
  落地诊断结果按商品视角、Prompt 视角和建议视角查询的 REST/JSON 只读接口。
---

# 诊断查询接口 Bootstrap

> 所属模块：[geo-diagnosis](../../spec.md)
> 变更编号：005-bootstrap-diagnosis-query-api
> 变更类型：bootstrap
> 创建日期：2026-06-29

## 1. 变更意图（Why）

诊断结果、缺口明细和优化建议落库后，需要提供给诊断中心、任务中心和内容制作台查询。这个 change 只实现只读 REST/JSON 查询能力，让前端能按商品、Prompt 和建议三个视角查看同一份诊断结果。

## 2. 范围（What）

### 2.1 In Scope

- 提供商品视角诊断查询：总分、分维度得分、摘要、主要缺口、不可判定维度和建议概览。
- 提供 Prompt 视角查询：关联 Prompt/关键词、AI 表现、内容覆盖、引用缺口、竞品差距和建议。
- 提供建议视角查询：建议类型、优先级、承接工作台、状态、关联诊断明细和依据摘要。
- 提供诊断详情查询：诊断主记录、明细、证据等级、输入快照引用和建议关联。
- 查询结果按租户隔离，并只返回当前租户可访问数据。
- 输出 REST/JSON schema，供诊断中心、任务中心和内容制作台使用。

### 2.2 Out of Scope

- 不触发诊断执行。
- 不执行输入聚合、缺口规则、评分或建议生成。
- 不修改诊断结果、诊断明细或建议状态。
- 不提供内容生成、资料补录、技术修复、证据补采或复测执行接口。
- 不做复杂报表、趋势归因或运营后台配置。

### 2.3 涉及文件（预估）

- `backend/app/modules/geo_diagnosis/routes.py`
- `backend/app/modules/geo_diagnosis/schemas.py`
- `backend/app/modules/geo_diagnosis/services/query_service.py`
- `backend/app/modules/geo_diagnosis/repositories.py`
- `backend/app/modules/geo_diagnosis/tests/`

### 2.4 流程图（变更后完整流程 + Delta 高亮）

```mermaid
flowchart TD
    A[前端发起查询]:::new --> B{查询视角}:::new
    B -->|商品视角| C[读取诊断主记录和分数]:::new
    B -->|Prompt 视角| D[读取 Prompt 关联缺口和 AI 表现]:::new
    B -->|建议视角| E[读取 optimization_recommendation]:::new
    B -->|诊断详情| F[读取主记录/明细/快照引用]:::new
    C --> G[租户隔离过滤]:::new
    D --> G
    E --> G
    F --> G
    G --> H[组装 REST/JSON 响应]:::new
    H --> I[诊断中心/任务中心/内容制作台]:::extern

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef changed fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.2 输出` — 本 change 实现诊断主记录、诊断明细、建议记录和输入快照引用的 REST/JSON 查询输出。
- `spec.md §3.3 核心行为描述` — 本 change 实现第 10 条：诊断结果可以被前端按商品视角、Prompt 视角和建议视角查询。
- `spec.md §4.2 安全要求` — 本 change 实现查询侧租户隔离和可见性控制。
- `spec.md §4.3 兼容性要求` — 本 change 实现 REST/JSON 输出给诊断中心、任务中心和内容制作台。
- `spec.md §5.1 明确包含` — 本 change 实现诊断结果按商品、Prompt、建议维度查询。
- `spec.md §6 验收标准` — 本 change 覆盖 AC-7。

#### 3.B.2 与其他 bootstrap change 的边界

- `001-bootstrap-diagnosis-input-aggregation` 认领输入聚合和快照引用；本 change 只读快照引用。
- `002-bootstrap-gap-rule-execution` 认领缺口规则执行；本 change 不重新计算缺口。
- `003-bootstrap-diagnosis-result-and-score` 认领诊断结果与健康分；本 change 只读其持久化结果。
- `004-bootstrap-optimization-recommendation` 认领优化建议生成；本 change 只读建议记录。
- 本 change 只认领查询服务、路由和响应 schema，不写诊断执行逻辑。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `geo_diagnosis` 模块内新增查询服务和路由层。查询服务从诊断主记录、诊断明细、输入快照引用和优化建议记录中读取数据，按商品、Prompt、建议和详情四类视角组装响应。路由层只暴露只读 REST/JSON 接口。

查询必须以租户 ID 为强过滤条件，避免跨租户读取诊断结果。响应结构保持前端友好，但不改变底层诊断数据。

### 4.2 外部/内部依赖

- 外部：诊断中心、任务中心、内容制作台前端页面。
- 内部：诊断主记录、诊断明细、分维度得分、输入快照引用、优化建议记录。

### 4.3 TODO 拆解

#### 核心逻辑 / Runtime

- [x] **TODO-S1: 定义查询响应 schema**
  - **描述**：定义商品视角、Prompt 视角、建议视角和诊断详情响应结构。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/schemas.py`
  - **依赖**：无
  - **验收标准**：响应结构包含总分、分维度得分、缺口明细、证据等级、建议关联和快照引用。

- [x] **TODO-S2: 实现商品视角查询**
  - **描述**：按租户和商品查询最新或指定诊断结果，返回总分、分维度得分、摘要、主要缺口和建议概览。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/query_service.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S1
  - **验收标准**：同一商品可查询最新诊断结果，并展示总分、分维度得分和主要缺口。

- [x] **TODO-S3: 实现 Prompt 视角查询**
  - **描述**：按 Prompt/关键词筛选诊断明细，返回 AI 表现、内容覆盖、引用缺口、竞品差距和相关建议。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/query_service.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S1
  - **验收标准**：指定 Prompt 可以查询到关联缺口、证据等级和建议。

- [x] **TODO-S4: 实现建议视角查询**
  - **描述**：按建议类型、优先级、承接工作台和状态查询建议记录，并关联诊断明细和依据摘要。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/query_service.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S1
  - **验收标准**：任务中心或内容制作台可以按承接工作台筛选待处理建议。

- [x] **TODO-S5: 实现诊断详情查询**
  - **描述**：按诊断 ID 返回诊断主记录、全部明细、证据等级、分数、输入快照引用和建议关联。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/query_service.py`、`backend/app/modules/geo_diagnosis/repositories.py`
  - **依赖**：TODO-S1
  - **验收标准**：用户能看到总分、分维度得分、缺口明细、证据等级和优化建议之间的对应关系。

#### 表现层 / Tooling

- [x] **TODO-C1: 暴露只读 REST 路由**
  - **描述**：为商品视角、Prompt 视角、建议视角和诊断详情提供只读路由。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/routes.py`
  - **依赖**：TODO-S2、TODO-S3、TODO-S4、TODO-S5
  - **验收标准**：路由只执行查询，不触发诊断执行或数据修改。

#### 共享 / 通用

- [x] **TODO-G1: 定义查询过滤和分页参数**
  - **描述**：统一诊断 ID、商品 ID、Prompt ID、建议类型、工作台、状态、分页和排序参数。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/schemas.py`
  - **依赖**：无
  - **验收标准**：查询接口使用一致的过滤、分页和排序参数。

### 4.4 依赖关系与执行顺序

- TODO-G1 与 TODO-S1 可并行。
- TODO-S1 + TODO-G1 → TODO-S2 / TODO-S3 / TODO-S4 / TODO-S5。
- TODO-S2 + TODO-S3 + TODO-S4 + TODO-S5 → TODO-C1。

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-7**
  - Given 系统完成一次诊断
  - When 用户查看诊断详情
  - Then 用户可以看到总分、分维度得分、缺口明细、证据等级和优化建议之间的对应关系。

- **AC-2**
  - Given 某商品已有多次诊断
  - When 用户按商品视角查询最新诊断
  - Then 系统返回该商品最新诊断的总分、分维度得分、摘要和主要缺口。

- **AC-3**
  - Given 某 Prompt 关联多个诊断明细
  - When 用户按 Prompt 视角查询
  - Then 系统返回该 Prompt 相关缺口、证据等级、AI 表现和优化建议。

- **AC-4**
  - Given 不同租户存在相同商品 ID 或 Prompt ID
  - When 用户查询诊断结果
  - Then 系统只返回当前租户的数据。

## 6. 测试标准

### 6.1 单元测试覆盖点

- 商品视角响应 schema 组装。
- Prompt 视角缺口和建议关联。
- 建议视角过滤、排序和分页。
- 诊断详情中的主记录、明细、证据等级、快照引用和建议关联。
- 租户隔离过滤。
- 只读查询不会修改诊断结果或建议状态。

### 6.2 集成 / 场景验证

- 场景一：商品诊断完成后，商品视角接口返回最新诊断总览。
- 场景二：Prompt 查询返回内容缺口、AI 表现缺口和关联建议。
- 场景三：任务中心按承接工作台查询建议，只返回对应建议列表。
- 场景四：跨租户查询同一商品 ID，不能读取其他租户诊断结果。

## 7. 影响评估

- **向后兼容**：是。当前为新模块 bootstrap 落地。
- **数据影响**：否。只读查询，不新增业务数据写入。
- **依赖影响**：依赖 003 的诊断结果和 004 的建议记录已经落地。
- **回滚策略**：下线查询路由，不影响诊断执行和结果生成。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 查询接口越界触发诊断执行 | 只读接口职责不清 | 路由只调用查询服务，不依赖执行服务 |
| 跨租户数据泄露 | 严重安全问题 | 所有 repository 查询强制带租户条件 |
| 响应结构过度耦合前端 | 后续页面调整成本高 | schema 保持业务语义，不绑定具体 UI 布局 |
| 大量明细导致响应过重 | 页面加载慢 | 支持分页、过滤和详情分级查询 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- 2026-06-29：完成 TODO-G1、TODO-S1、TODO-S2、TODO-S3、TODO-S4、TODO-S5、TODO-C1。
- **偏差记录**：链接 `implement.md`（若有）
- 无。
- **测试报告**：链接 `test.md`
- 待 `/eo-test` 生成；当前实现自测命令：`python -m unittest discover backend/app/modules/geo_diagnosis/tests`。
- **审查报告**：链接 `review.md`
- **归档日期**：
- 2026-06-29
