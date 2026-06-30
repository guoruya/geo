---
title: 缺口规则执行 Bootstrap
module: geo-diagnosis
change_id: 002-bootstrap-gap-rule-execution
change_type: bootstrap
tags: [geo, diagnosis, gap-rule]
created: 2026-06-29
updated: 2026-06-29
status: archived
summary: >
  落地商品 GEO 诊断的缺口规则执行能力，生成统一结构的缺口明细和证据等级。
---

# 缺口规则执行 Bootstrap

> 所属模块：[geo-diagnosis](../../spec.md)
> 变更编号：002-bootstrap-gap-rule-execution
> 变更类型：bootstrap
> 创建日期：2026-06-29

## 1. 变更意图（Why）

输入聚合完成后，诊断模块需要把商品、证据、内容、技术、AI 检测和竞品等快照转换为可追溯的缺口明细。本 change 只实现缺口规则执行器，让系统能识别 spec 已声明的主要缺口类型，并为每条缺口输出统一结构和证据等级。

## 2. 范围（What）

### 2.1 In Scope

- 执行商品资料缺口规则：缺失字段、缺失参数、参数冲突。
- 执行证据缺口规则：卖点无证据、证据过期、证据不可公开。
- 执行内容缺口规则：P0 Prompt 缺少已发布内容覆盖。
- 执行技术缺口规则：Product Schema 缺失、参数仅存在于图片、页面不可访问、爬虫不可访问。
- 执行 AI 表现缺口规则：未提及、提及但不推荐、引用竞品不引用我方、推荐理由错误、情绪负向。
- 执行竞品差距规则：竞品参数、内容、推荐理由和引用差距。
- 执行合规缺口规则：不可公开证据被用于对外建议、结论缺少可审计依据等。
- 执行数据复测缺口规则：输入缺失、检测过期、结果需要重新检测或人工确认。
- 为每条缺口输出统一结构：缺口类型、严重程度、关联对象、描述、原因、建议动作、证据等级。
- 按规则结果标记 `confirmed`、`likely`、`suspected`、`manual_required` 四类证据等级。

### 2.2 Out of Scope

- 不做输入聚合。
- 不计算商品 GEO 健康分或分维度得分。
- 不生成优化建议记录。
- 不提供诊断中心、任务中心或内容制作台查询接口。
- 不直接执行内容生成、页面修复、证据补采或复测任务。
- 不建设通用规则引擎平台化能力。

### 2.3 涉及文件（预估）

- `backend/app/modules/geo_diagnosis/constants.py`
- `backend/app/modules/geo_diagnosis/schemas.py`
- `backend/app/modules/geo_diagnosis/models.py`
- `backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
- `backend/app/modules/geo_diagnosis/repositories.py`
- `backend/app/modules/geo_diagnosis/tests/`

### 2.4 流程图（变更后完整流程 + Delta 高亮）

```mermaid
flowchart TD
    A[接收标准化诊断输入]:::extern --> B[执行缺口规则]:::new
    B --> C[商品资料缺口规则]:::new
    B --> D[证据缺口规则]:::new
    B --> E[内容缺口规则]:::new
    B --> F[技术缺口规则]:::new
    B --> G[AI 表现缺口规则]:::new
    B --> H[竞品差距规则]:::new
    B --> I[合规缺口规则]:::new
    B --> J[数据复测缺口规则]:::new
    C --> K[统一缺口明细结构]:::new
    D --> K
    E --> K
    F --> K
    G --> K
    H --> K
    I --> K
    J --> K
    K --> L[标记证据等级]:::new
    L --> M[输出给评分和结果构建]:::extern

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef changed fill:#fff3cd,stroke:#ffc107,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.2 输出` — 本 change 仅实现 `geo_diagnosis_item` 诊断明细的规则命中输出，不实现诊断主记录、建议记录和查询输出。
- `spec.md §3.3 核心行为描述` — 本 change 实现第 4、5、6、9 条中与缺口规则识别、统一缺口结构、证据等级和不可判定维度相关的部分。
- `spec.md §3.4 业务规则与约束` — 本 change 实现缺口规则相关约束，不实现健康分、建议生成或任务下发。
- `spec.md §4.2 安全要求` — 本 change 实现不可公开证据、审计依据和人工复核相关的规则判定。
- `spec.md §5.1 明确包含` — 本 change 仅实现缺口规则执行与诊断明细生成。
- `spec.md §6 验收标准` — 本 change 覆盖 AC-1 至 AC-6 中与缺口识别和证据等级相关的部分。

#### 3.B.2 与其他 bootstrap change 的边界

- `001-bootstrap-diagnosis-input-aggregation` 认领输入聚合、缺失维度记录和快照引用；本 change 消费其标准化输入，不重复拉取或聚合输入。
- 本 change 认领缺口规则执行、规则命中结果、统一缺口明细结构和证据等级标注。
- `003-bootstrap-diagnosis-result-and-score` 认领诊断结果构建和健康分计算，消费本 change 输出的缺口明细。
- `004-bootstrap-optimization-recommendation` 认领优化建议生成，消费本 change 输出的缺口类型、严重程度和证据等级。
- `005-bootstrap-diagnosis-query-api` 认领只读查询接口，消费已落库的诊断结果和建议。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `geo_diagnosis` 模块内新增缺口规则执行服务。服务入口接收 `001` 产出的标准化诊断输入，按缺口类型执行一组明确的代码规则，输出统一的 `DiagnosisGapItem` 列表。

V1 规则以代码规则和可配置阈值为主，不引入独立规则引擎。每条规则只负责判断是否命中、命中原因、关联对象、严重程度和证据等级；评分、建议生成和查询展示交给后续 change。

当输入缺失或证据不足时，规则只能输出 `suspected` 或 `manual_required`，不能伪造 `confirmed` 结论。

### 4.2 外部/内部依赖

- 外部：无新增外部服务依赖。
- 内部：依赖 `001-bootstrap-diagnosis-input-aggregation` 的标准化诊断输入、缺失维度和快照引用。
- 后续：评分计算器、诊断结果构建器、优化建议生成器会消费本 change 的缺口明细。

### 4.3 TODO 拆解

#### 核心逻辑 / Runtime

- [x] **TODO-S1: 定义缺口明细和规则结果结构**
  - **描述**：定义缺口类型、严重程度、证据等级、关联对象、缺口描述、原因说明和建议动作字段。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/schemas.py`、`backend/app/modules/geo_diagnosis/models.py`
  - **依赖**：无
  - **验收标准**：所有缺口类型都能用同一结构表达，且包含 spec 要求的证据等级。

- [x] **TODO-S2: 实现商品资料和证据缺口规则**
  - **描述**：识别商品字段缺失、参数缺失、参数冲突、卖点无证据、证据过期、证据不可公开。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
  - **依赖**：TODO-S1
  - **验收标准**：缺少目标人群、核心场景、P0 参数或公开证据时，输出对应缺口明细。

- [x] **TODO-S3: 实现内容和技术缺口规则**
  - **描述**：识别 P0 Prompt 未覆盖、Product Schema 缺失、参数仅存在于图片、页面不可访问和爬虫不可访问。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
  - **依赖**：TODO-S1
  - **验收标准**：P0 Prompt 无已发布内容或商品页技术可发现性不足时，输出对应缺口明细。

- [x] **TODO-S4: 实现 AI 表现和竞品差距规则**
  - **描述**：识别 AI 未提及、提及但不推荐、引用竞品、推荐理由错误、情绪负向和竞品差距。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
  - **依赖**：TODO-S1
  - **验收标准**：AI 检测显示竞品优势但证据不足时，只输出 `likely` 或 `manual_required`，不输出 `confirmed`。

- [x] **TODO-S5: 实现合规和数据复测缺口规则**
  - **描述**：识别不可公开证据外用风险、缺少审计依据、输入缺失、检测过期和需要复测的场景。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
  - **依赖**：TODO-S1
  - **验收标准**：输入不可用或结论依据不足时，输出不可判定或复测类缺口。

- [x] **TODO-S6: 持久化规则命中明细**
  - **描述**：保存规则执行产生的缺口明细、证据等级、关联对象和规则命中原因。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/repositories.py`、`backend/app/modules/geo_diagnosis/models.py`
  - **依赖**：TODO-S2、TODO-S3、TODO-S4、TODO-S5
  - **验收标准**：一次诊断可以查到本次规则命中的全部缺口明细。

#### 表现层 / Tooling

- [x] **TODO-C1: 提供内部规则执行入口**
  - **描述**：提供给诊断编排流程调用的内部入口，接收诊断输入快照 ID 或标准化输入对象，返回缺口明细集合。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/services/gap_rule_execution.py`
  - **依赖**：TODO-S6
  - **验收标准**：内部调用可以独立触发规则执行，不暴露面向前端的查询接口。

#### 共享 / 通用

- [x] **TODO-G1: 定义缺口规则枚举和证据等级常量**
  - **描述**：统一缺口类型、规则编码、严重程度、证据等级和关联对象类型。
  - **涉及文件**：`backend/app/modules/geo_diagnosis/constants.py`
  - **依赖**：无
  - **验收标准**：规则执行、持久化和测试使用同一套枚举，不使用散落字符串。

### 4.4 依赖关系与执行顺序

- TODO-G1 与 TODO-S1 可并行。
- TODO-G1 + TODO-S1 → TODO-S2 / TODO-S3 / TODO-S4 / TODO-S5。
- TODO-S2 + TODO-S3 + TODO-S4 + TODO-S5 → TODO-S6 → TODO-C1。

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-1**
  - Given 某商品缺少目标人群和核心场景，且 P0 参数为空
  - When 系统执行缺口规则
  - Then 系统生成资料类缺口，明确指出缺失字段和建议动作。

- **AC-2 ≡ spec §6 AC-2**
  - Given 某卖点被内容引用，但关联证据 `public_available=false`
  - When 系统执行缺口规则
  - Then 系统生成证据缺口，并给出替换证据或改为内部参考的建议动作。

- **AC-3 ≡ spec §6 AC-3**
  - Given 某 P0 Prompt 没有关联已发布内容，且 AI 结果推荐了竞品
  - When 系统执行缺口规则
  - Then 系统生成内容缺口，并标记可被后续建议生成消费的高严重程度。

- **AC-4 ≡ spec §6 AC-4**
  - Given 商品页不存在 Product Schema，且参数只存在于图片中
  - When 系统执行缺口规则
  - Then 系统生成技术缺口，并给出结构化数据和 HTML 参数表建议动作。

- **AC-5 ≡ spec §6 AC-5**
  - Given AI 回答多次引用竞品内容，但缺乏足够证据证明竞品参数一定更强
  - When 系统执行缺口规则
  - Then 系统把该结论标记为 `likely` 或 `manual_required`，而不是 `confirmed`。

- **AC-6 ≡ spec §6 AC-6**
  - Given 某些外部输入不可用
  - When 系统执行缺口规则
  - Then 系统只输出可判定维度的结论，并生成数据复测或人工确认类缺口，不伪造已确认缺口。

## 6. 测试标准

### 6.1 单元测试覆盖点

- 商品资料缺失、参数缺失和参数冲突规则。
- 卖点无证据、证据过期、证据不可公开规则。
- P0 Prompt 无内容覆盖规则。
- Product Schema 缺失、参数图片化、页面不可访问、爬虫不可访问规则。
- AI 未提及、提及不推荐、引用竞品、推荐理由错误、情绪负向规则。
- 竞品差距证据不足时的 `likely` / `manual_required` 等级判定。
- 输入缺失、检测过期和需要复测规则。
- 规则输出结构字段完整性和枚举合法性。

### 6.2 集成 / 场景验证

- 场景一：输入快照完整且商品资料缺失，规则执行后生成资料类缺口并持久化。
- 场景二：证据不可公开且内容引用该卖点，规则执行后生成证据和合规缺口。
- 场景三：AI 检测推荐竞品但证据不足，规则执行后输出 `likely` 或 `manual_required`。
- 场景四：AI 检测或竞品输入缺失，规则执行后只处理可判定维度，并生成复测或人工确认类缺口。

## 7. 影响评估

- **向后兼容**：是。当前为新模块 bootstrap 落地。
- **数据影响**：是。需要新增或补充诊断明细、规则编码、证据等级和关联对象字段。
- **依赖影响**：依赖 `001-bootstrap-diagnosis-input-aggregation`；后续评分、结果构建和建议生成依赖本 change 输出。
- **回滚策略**：禁用规则执行入口，保留输入聚合能力；已生成的缺口明细可按诊断批次清理或标记失效。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 规则边界过宽导致误报 | 运营误判优化优先级 | 每条缺口保留规则编码、原因和证据等级 |
| 输入质量不足导致 confirmed 误判 | 诊断结论可信度下降 | 缺证据时只能输出 `likely`、`suspected` 或 `manual_required` |
| 缺口类型和后续建议类型耦合过重 | 后续建议生成难以调整 | 本 change 只输出建议动作文本和承接线索，不生成建议记录 |
| 规则实现扩张为平台化引擎 | bootstrap 范围失控 | V1 使用明确代码规则和枚举，不做通用规则引擎 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- 2026-06-29：完成 TODO-G1、TODO-S1、TODO-S2、TODO-S3、TODO-S4、TODO-S5、TODO-S6、TODO-C1。
- **偏差记录**：链接 `implement.md`（若有）
- 无。
- **测试报告**：链接 `test.md`
- 待 `/eo-test` 生成；当前实现自测命令：`python -m unittest backend.app.modules.geo_diagnosis.tests.test_input_aggregation backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution`。
- **审查报告**：链接 `review.md`
- **归档日期**：
- 2026-06-29
