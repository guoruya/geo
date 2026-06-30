---
title: 优化建议生成 Bootstrap
module: geo-diagnosis
change_id: 004-bootstrap-optimization-recommendation
change_type: bootstrap
tags: [geo, diagnosis, recommendation]
created: 2026-06-29
updated: 2026-06-29
status: archived
summary: >
  根据诊断缺口的类型、严重程度、证据等级和承接目标，生成可分发到对应工作台的 optimization_recommendation 建议记录。
---

# 优化建议生成 Bootstrap

> 所属模块：[geo-diagnosis](../../spec.md)
> 变更编号：004-bootstrap-optimization-recommendation
> 变更类型：bootstrap
> 创建日期：2026-06-29

## 1. 变更意图（Why）

诊断明细只能说明“哪里有缺口”，还不能直接指导运营、内容、资料、技术或复测团队下一步做什么。本 change 负责把已生成的缺口明细转化为结构化 `optimization_recommendation` 建议记录，并明确建议应由哪个工作台承接，形成诊断到优化任务的交接点。

## 2. 范围（What）

### 2.1 In Scope

- 消费已生成的 `geo_diagnosis_item` 诊断明细。
- 根据缺口类型、严重程度、证据等级和承接目标生成 `optimization_recommendation` 建议记录。
- 判定建议承接去向：内容制作台、商品资料补全、技术收录优化、证据补充、复测任务。
- 为每条建议记录建议类型、优先级、承接工作台、预期产物、关联诊断明细和诊断依据。
- 遵守证据等级约束：`confirmed` / `likely` 可进入任务候选，`suspected` 只生成分析类建议，`manual_required` 进入人工确认。

### 2.2 Out of Scope

- 不执行内容 Brief 生成或正文生成。
- 不修复商品页、Schema、Sitemap、robots 或页面可访问性问题。
- 不补录商品资料。
- 不补采、替换或公开化证据。
- 不执行复测任务，也不做效果归因计算。
- 不提供建议列表、诊断详情或任务中心查询接口。
- 不重新执行缺口规则或健康分计算。

### 2.3 涉及文件（预估）

- `backend/app/modules/geo_diagnosis/models.py`
- `backend/app/modules/geo_diagnosis/schemas.py`
- `backend/app/modules/geo_diagnosis/constants.py`
- `backend/app/modules/geo_diagnosis/services/recommendation_generation.py`
- `backend/app/modules/geo_diagnosis/repositories.py`
- `backend/app/modules/geo_diagnosis/tests/`

### 2.4 流程图（变更后完整流程）

```mermaid
flowchart TD
    A[读取诊断明细]:::extern --> B[按缺口类型识别建议类型]:::new
    B --> C[结合严重程度计算建议优先级]:::new
    C --> D{证据等级}:::new
    D -->|confirmed / likely| E[生成可执行任务候选建议]:::new
    D -->|suspected| F[生成分析类建议]:::new
    D -->|manual_required| G[生成人工确认建议]:::new
    E --> H[判定承接工作台]:::new
    F --> H
    G --> H
    H --> I{承接去向}:::new
    I -->|内容缺口/引用缺口| J[内容制作台]:::new
    I -->|商品资料缺口| K[商品资料补全]:::new
    I -->|技术缺口| L[技术收录优化]:::new
    I -->|证据缺口/合规缺口| M[证据补充]:::new
    I -->|数据复测缺口| N[复测任务]:::new
    J --> O[保存 optimization_recommendation]:::new
    K --> O
    L --> O
    M --> O
    N --> O

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef changed fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.2 输出` — 本 change 实现 `optimization_recommendation` 建议记录的生成与持久化。
- `spec.md §3.3 核心行为描述` — 本 change 实现第 8 条：根据缺口类型和承接目标生成优化建议，并明确进入内容制作台、商品资料补全、技术收录优化、证据补充或复测任务。
- `spec.md §3.4 业务规则与约束` — 本 change 实现证据等级对建议可执行性的约束：`confirmed` / `likely` 进入任务候选，`suspected` 进入分析候选，`manual_required` 进入人工确认。
- `spec.md §5.1 明确包含` — 本 change 仅实现优化建议生成与承接工作台判定。
- `spec.md §5.2 明确排除` — 本 change 保持边界：不执行内容生成、资料补录、技术修复、证据补采或复测任务。

#### 3.B.2 与其他 bootstrap change 的边界

- `001-bootstrap-diagnosis-input-aggregation` 认领输入聚合、缺失维度记录和快照引用；本 change 不重复拉取外部输入快照。
- `002-bootstrap-gap-rule-execution` 认领缺口规则执行和诊断明细生成；本 change 消费诊断明细，不重新判定缺口。
- `003-bootstrap-diagnosis-result-and-score` 认领诊断结果构建和健康分计算；本 change 可读取严重程度和评分结果，但不重新计算健康分。
- 本 change 认领优化建议生成、建议优先级判定、承接工作台判定和 `optimization_recommendation` 保存。
- `005-bootstrap-diagnosis-query-api` 认领只读查询接口；本 change 不提供查询接口。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `geo_diagnosis` 模块内新增优化建议生成服务。服务以诊断主记录和诊断明细为输入，逐条读取缺口类型、严重程度、证据等级、关联 Prompt/内容/证据和建议动作，生成结构化 `optimization_recommendation` 记录。

建议生成逻辑采用明确规则映射，不引入独立复杂规则引擎。缺口类型决定建议大类和默认承接工作台，严重程度影响优先级，证据等级决定建议是否可直接进入任务候选。生成结果只负责把建议交接给正确承接方，不负责承接方后续执行。

### 4.2 外部/内部依赖

- 外部：内容制作台、商品资料补全流程、技术收录优化流程、证据补充流程、复测任务流程。
- 内部：诊断明细、诊断结果、缺口类型枚举、严重程度枚举、证据等级枚举、诊断结果仓储。

### 4.3 TODO 拆解

#### 核心逻辑 / Runtime

- [x] **TODO-S1: 定义优化建议数据结构**
  - **描述**：定义 `optimization_recommendation` 的核心字段，包括建议类型、优先级、承接工作台、预期产物、关联诊断明细、证据等级、状态和租户隔离字段。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/models.py`、`backend/app/modules/geo_diagnosis/schemas.py`
  - **依赖**：无
  - **验收标准**：建议记录能表达五类承接去向，并能关联回诊断主记录和诊断明细。

- [x] **TODO-S2: 实现缺口类型到建议类型和承接工作台的映射**
  - **描述**：将商品资料缺口、证据缺口、内容缺口、技术缺口、引用缺口、合规缺口、数据复测缺口映射到对应建议类型和承接工作台。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/recommendation_generation.py`
  - **依赖**：TODO-S1、TODO-G1
  - **验收标准**：每种已声明缺口类型都能生成明确承接去向，不出现未知工作台字符串。

- [x] **TODO-S3: 实现建议优先级判定**
  - **描述**：根据缺口严重程度、Prompt/关键词优先级、商业价值和证据等级计算建议优先级。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/recommendation_generation.py`
  - **依赖**：TODO-S2
  - **验收标准**：高严重程度、P0 Prompt、`confirmed` 或 `likely` 缺口优先级高于低严重程度或 `suspected` 缺口。

- [x] **TODO-S4: 实现证据等级约束**
  - **描述**：按 spec 规则限制建议下发能力：`confirmed` / `likely` 进入任务候选，`suspected` 进入分析候选，`manual_required` 进入人工确认。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/recommendation_generation.py`
  - **依赖**：TODO-S2
  - **验收标准**：`manual_required` 不会生成可直接执行的内容、技术、证据或复测任务候选。

- [x] **TODO-S5: 持久化 optimization_recommendation**
  - **描述**：保存生成的建议记录，并保留租户、商品、诊断、诊断明细和依据摘要的关联关系。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/repositories.py`、`backend/app/modules/geo_diagnosis/models.py`
  - **依赖**：TODO-S1、TODO-S2、TODO-S3、TODO-S4
  - **验收标准**：一次诊断可生成多条建议记录，且每条建议都能追溯到对应诊断明细。

#### 表现层 / Tooling

- [x] **TODO-C1: 提供内部建议生成调用入口**
  - **描述**：提供供诊断流程内部调用的建议生成入口，接收诊断 ID 或诊断明细集合，返回生成数量和失败原因。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/recommendation_generation.py`
  - **依赖**：TODO-S5
  - **验收标准**：诊断流程可在诊断明细生成后调用该入口生成建议；该入口不是前端查询接口。

#### 共享 / 通用

- [x] **TODO-G1: 定义建议类型、承接工作台和建议状态枚举**
  - **描述**：统一建议类型、工作台类型、建议状态、预期产物类型等枚举，避免散落字符串。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/constants.py`
  - **依赖**：无
  - **验收标准**：核心服务、模型和测试复用同一套枚举。

### 4.4 依赖关系与执行顺序

- TODO-G1 与 TODO-S1 可并行。
- TODO-G1 + TODO-S1 → TODO-S2。
- TODO-S2 → TODO-S3 与 TODO-S4。
- TODO-S3 + TODO-S4 → TODO-S5 → TODO-C1。

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-3**
  - Given 某 P0 Prompt 没有关联已发布内容，且 AI 结果推荐了竞品
  - When 系统生成优化建议
  - Then 系统生成高优先级内容建议，并将承接工作台标记为内容制作台。

- **AC-2 ≡ spec §6 AC-4**
  - Given 商品页不存在 Product Schema，且参数只存在于图片中
  - When 系统生成优化建议
  - Then 系统生成技术收录优化建议，预期产物包含结构化数据和 HTML 参数表方向。

- **AC-3 ≡ spec §6 AC-5**
  - Given AI 回答多次引用竞品内容，但缺乏足够证据证明竞品参数一定更强
  - When 系统生成优化建议
  - Then 系统把建议标记为分析候选或人工确认，不生成 `confirmed` 级可执行建议。

- **AC-4**
  - Given 某卖点关联证据 `public_available=false`
  - When 系统生成优化建议
  - Then 系统生成证据补充或证据替换建议，并将承接工作台标记为证据补充。

- **AC-5**
  - Given 某诊断明细为数据复测缺口
  - When 系统生成优化建议
  - Then 系统生成复测任务建议，但不执行复测。

## 6. 测试标准

### 6.1 单元测试覆盖点

- 缺口类型到建议类型、承接工作台和预期产物的映射。
- 严重程度、Prompt 优先级和证据等级对建议优先级的影响。
- `confirmed` / `likely` / `suspected` / `manual_required` 四类证据等级的建议状态约束。
- 一条诊断明细生成一条或多条建议记录的规则。
- 建议记录保留诊断主记录、诊断明细、租户和商品关联。

### 6.2 集成 / 场景验证

- 场景一：内容缺口 + P0 Prompt + `confirmed`，生成高优先级内容制作台建议。
- 场景二：技术缺口 + `likely`，生成技术收录优化建议，不执行页面修复。
- 场景三：竞品差距 + `manual_required`，生成人工确认建议，不进入可执行任务候选。
- 场景四：同一次诊断包含资料、证据、内容、技术和复测缺口，分别生成对应承接工作台的建议记录。

## 7. 影响评估

- **向后兼容**：是。当前为新模块 bootstrap 落地，不改变既有外部接口。
- **数据影响**：是。需要新增或落地 `optimization_recommendation` 相关持久化结构。
- **依赖影响**：依赖诊断明细和诊断结果已生成；后续任务中心、内容制作台和查询接口依赖本 change 输出。
- **回滚策略**：禁用建议生成调用入口；保留诊断主记录和诊断明细，不再写入新的建议记录。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 建议承接工作台映射过粗 | 建议被分发到错误团队 | 用枚举和规则表集中维护映射，并用单元测试覆盖每类缺口 |
| `suspected` 或 `manual_required` 被误下发执行 | 低可信结论造成错误优化动作 | 在建议生成层强制证据等级约束，测试覆盖四类证据等级 |
| 建议记录缺少追溯关系 | 审核时无法解释建议来源 | 每条建议必须关联诊断主记录、诊断明细和依据摘要 |
| 本 change 越界执行任务 | 与内容、资料、技术、复测模块职责混淆 | 只生成建议记录和承接去向，不调用执行侧动作 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- 2026-06-29：完成 TODO-G1、TODO-S1、TODO-S2、TODO-S3、TODO-S4、TODO-S5、TODO-C1。
- **偏差记录**：链接 `implement.md`（若有）
- 无。
- **测试报告**：链接 `test.md`
- 待 `/eo-test` 生成；当前实现自测命令：`python -m unittest backend.app.modules.geo_diagnosis.tests.test_input_aggregation backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution backend.app.modules.geo_diagnosis.tests.test_result_builder backend.app.modules.geo_diagnosis.tests.test_recommendation_generation`。
- **审查报告**：链接 `review.md`
- **归档日期**：
- 2026-06-29
