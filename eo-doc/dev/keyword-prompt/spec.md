---
title: 关键词与 Prompt 管理模块需求规格说明
module_name: keyword-prompt
tags: [keyword, prompt, intent, ranking, integration]
created: 2026-06-30
updated: 2026-06-30
status: confirmed
summary: >
  统一管理关键词、Prompt 场景、用户意图、优先级和商品关联关系，提供启停状态与标准化查询能力，为 geo-diagnosis、ai-detection、content-production 供给一致输入。
---

# 关键词与 Prompt 管理模块需求规格说明

> 状态：已确认（活文档，随 change 归档持续演化）  
> 创建日期：2026-06-30
> 所属里程碑：Phase 1 商品 GEO 2.0 词库与提示词底座

## 1. 概述

### 1.1 模块简述

`keyword-prompt` 模块负责在 GEO2.0 中承载关键词与 Prompt 的统一建模、归档和分发。模块输出“可检索、可审计、可复用”的标准输入对象，驱动诊断、检测、内容生产的提示词链路。

### 1.2 所属系统

模块属于 GEO2.0 的增长基础域，服务于：

- `geo-diagnosis`：按商品、场景和意图消费统一关键词 / Prompt 输入，形成可追溯诊断上下文；
- `ai-detection`：按任务类型、意图、优先级和禁用状态抽取检测 Prompt；
- `content-production`：按场景和商品匹配度生成可执行的内容任务提示输入。

### 1.3 关联文档

- [GEO2.0 商品增长系统 PRD](../../vault/docs/prd.md)
- [商品 GEO 优化闭环设计](../../vault/docs/商品GEO优化闭环设计.md)
- [内容制作台详细设计文档](../../vault/docs/内容制作台详细设计文档.md)
- [后端设计文档](../../vault/docs/后端设计文档.md)

### 1.4 模块架构图

```mermaid
flowchart LR
    Admin[运营配置界面 / 规则任务]:::consumer --> KP[关键词与 Prompt 管理服务]
    KP --> KS[关键词库]
    KP --> PS[Prompt 库]
    KP --> RI[意图与场景映射]
    KP --> PR[商品关系映射]
    KP --> API[标准化查询服务]

    API --> GD[geo-diagnosis]:::consumer
    API --> AD[ai-detection]:::consumer
    API --> CP[content-production]:::consumer

    KP --> Audit[变更日志与版本]

    classDef consumer fill:#d1ecf1,stroke:#0c5460
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 2. 用户故事与场景

### 2.1 目标用户

- 商品运营：希望给不同商品配置可控的关键词与 Prompt 并支持快速上下线；
- 诊断与检测研发：希望稳定复用一套场景/意图定义，减少重复字段定义；
- 内容策划：希望按商品场景快速拉取标准提示集合；
- 运营管理：希望可追踪启停、覆盖范围和修改历史。

### 2.2 用户故事

- 作为运营者，我希望在一个地方管理关键词、Prompt 和场景映射，以便三端能力使用同一套规则。
- 作为诊断分析师，我希望系统按商品和意图返回优先级排序后的 Prompt 列表，以便生成稳定输入。
- 作为检测工程师，我希望禁用/下线的 Prompt 不再参与检测任务，以避免误触发。
- 作为内容生产者，我希望在创建内容任务时获取该商品当前生效的场景 Prompt，以缩短准备时间。

### 2.3 使用场景

1. 商品接入场景  
   前置条件：商品建立上下线状态。  
   预期结果：查询 `keyword-prompt` 获得该商品的生效 Prompt 与关联关键词集合。

2. 诊断任务触发场景  
   前置条件：`geo-diagnosis` 发起单商品诊断。  
   预期结果：按意图与优先级返回标准输入对象，忽略禁用词/禁用 Prompt，并带可追溯版本。

3. AI 检测场景  
   前置条件：`ai-detection` 对商品分批执行检测。  
   预期结果：按场景策略返回可配置的检测 Prompt 集合与变量占位参数映射。

4. 周期复盘场景  
   前置条件：运营修改关键词优先级。  
   预期结果：历史诊断可追溯到旧版本 Prompt，新的诊断自动使用新版本。

## 3. 功能需求

### 3.1 输入

| 输入 | 来源 | 必填 | 说明 |
|------|------|------|------|
| 商品标识 `product_id` | 调用方 | 是 | 多租户下的商品唯一标识 |
| 场景编码 `scenario_code` | 调用方 | 否 | 未传时默认按商品默认场景 |
| 意图类型 `intent` | 调用方/管理端 | 是 | 可取值如 `discovery`、`consideration`、`conversion` |
| 租户标识 `tenant_id` | 调用方 | 是 | 用于数据隔离 |
| 商品关联关系过滤 | 调用方 | 否 | 可按状态、分类、版本筛选 |
| 查询上下文 `query_context` | 调用方 | 否 | 任务类型、来源渠道、语言、地区 |
| 启停控制 `enabled_only` | 调用方 | 否 | 默认 true，仅返回启用项 |
| 生效版本 `as_of_version` | 调用方 | 否 | 用于回看历史一致性 |

### 3.2 输出

| 输出 | 去向 | 说明 |
|------|------|------|
| `keyword_records` | geo-diagnosis / ai-detection / content-production | 关键词记录与版本化元数据 |
| `prompt_records` | 同上 | Prompt 内容、意图、场景、优先级、上下文变量、禁用标志 |
| `product_bindings` | 同上 | 商品-关键词/Prompt 关联关系和覆盖范围 |
| `priority_profile` | 同上 | 生效优先级、排序值、权重来源 |
| `prompt_query_audit` | 运维 | 查询原因、调用方、版本、返回记录数 |

### 3.3 核心行为

1. 模块接收商品、场景、意图与任务类型查询，返回统一 DTO。  
2. 同一查询中按优先级、状态和有效期排序，默认只返回 `enabled=true` 的记录。  
3. 关键词、Prompt、场景、意图与商品关系采用统一的关联模型，并保留版本号与更新时间。  
4. 当商品未配置关系时，返回空结果且带可控的空结果标记，不抛出 500 类系统错误。  
5. 模块需支持“商品级默认”和“场景级覆盖”两级策略：场景级覆盖可替代或补充商品级配置。  
6. 查询时需要返回最小溯源字段：`record_id`、`version`、`changed_at`、`updated_by`。  
7. 用户修改、禁用、恢复等操作要产生日志，支持后续追溯。  
8. 所有返回对象必须支持“标准化输入接口”，避免上游模块重复定义同名字段。

### 3.4 业务规则与约束

- 同一商品同一场景下可以存在多条 Prompt，但仅可有一条 `default=true`。  
- 在 `enabled=false` 时，该关键词或 Prompt 不应参与任何上游任务消费。  
- 优先级支持数值越大优先级越高，`weight` 与 `created_at` 做二级排序。  
- 关键词与 Prompt 的生命周期分为：`draft`、`active`、`retired`，V1 优先保留 `draft` 与 `active`。  
- 商品-场景-意图-Prompt 查询必须按 `tenant_id` 严格隔离。  
- 不允许把商品资产字段完整复制进 Prompt 模块（例如商品参数细节、图片集合等）；只存储必要外键与引用。  
- 同一版本查询必须具备幂等性，避免结果抖动导致上游任务重建。

### 3.5 核心流程图

```mermaid
flowchart TD
    A[查询请求] --> B{校验 tenant_id 与查询参数}
    B -->|非法| X[返回参数错误]
    B -->|合法| C[识别场景-意图上下文]
    C --> D[加载商品绑定关系]
    D --> E{是否存在商品级配置}
    E -->|有| F1[组合商品级关键词/Prompt]
    E -->|无| F2[按场景默认策略回退]
    F1 --> G[按 enabled/priority/version 排序与过滤]
    F2 --> G
    G --> H[装配标准化输入对象]
    H --> I[返回给上游并记录查询审计]
    I --> J[上游服务消费]
```

## 4. 非功能需求

### 4.1 性能

- V1 要求在常规商品查询场景下实现稳定查询延迟；未设硬指标，但应满足单商品单次查询优先返回 `keyword_records` 与 `prompt_records`。
- 支持分页与字段级裁剪以降低返回体积（优先返回必要字段）。

### 4.2 安全

- 全量接口按 `tenant_id` 过滤，拒绝跨租户污染。  
- 日志/审计只记录引用与版本，不记录下游敏感业务答案内容。  
- 禁止未授权方写入启停状态与关联关系。

### 4.3 兼容性

- 结果模型对接 `geo-diagnosis`、`ai-detection`、`content-production` 时保持统一字段名与类型。  
- 与后端主线技术栈兼容：Python + FastAPI，数据库以 PostgreSQL 为主，兼容 MySQL。

## 5. 边界与限制

### 5.1 明确包含（In Scope）

- 关键词字典与 Prompt 仓库的统一管理。  
- 场景、意图、优先级与商品关联规则配置。  
- 启停状态、版本、审计、标准化查询与结果排序。  
- 为上游模块提供标准化输入 DTO 与查询服务。

### 5.2 明确排除（Out of Scope）

- 不做广告/投放平台抓取。  
- 不做复杂自动扩词或自动聚类扩展。  
- 不直接调用 LLM 完成文案生成。  
- 不定义商品资产字段细节的完整 schema，避免与商品资产模块重复。  
- 不下发上游任务执行动作（仅供给输入，不执行采集/发布/修订）。

### 5.3 已知约束

- V1 以可落地的统一输入契约为主，部分规则参数可先以配置驱动。  
- 依赖上游业务对场景与意图命名的一致性；不在模块内强制改造全局词汇体系。  
- 多租户、软删除和历史版本回放需与数据库落库策略同步。

## 6. 验收标准（Acceptance Criteria）

- **Given** 商品 `P1001` 已配置场景 `scenario_search` 的三个启用 Prompt，**When** `geo-diagnosis` 查询时传入 `intent=consideration`，**Then** 返回按优先级排序的启用记录，且 `enabled=false` 记录不返回。  
- **Given** 同一商品在场景级配置存在，但商品级配置缺失，**When** `content-production` 查询，**Then** 模块返回场景默认集合并打上 `scope=fallback` 标记。  
- **Given** 调用方请求历史版本 `as_of_version=v3`，**When** 查询商品 Prompt，**Then** 返回与该版本一致的关联关系，不能混入当前版本新增内容。  
- **Given** 某 Prompt 被设置为 `enabled=false`，**When** `ai-detection` 发起任务查询，**Then** 该 Prompt 不参与检测 Prompt 列表。  
- **Given** 商品无任何绑定，**When** 任一上游查询，**Then** 返回空列表且给出 `query_status=empty`，服务不返回 5xx。  
- **Given** 任意查询包含跨租户 `tenant_id`，**When** 读取数据，**Then** 仅返回当前租户内对象，并记录审计。  

## 7. 开放问题

1. `priority` 的默认策略应由业务侧静态配置还是由配置中心托管？  
2. 场景与意图的词表是否需要与 LLM Gateway 共用一套命名规范？  
3. 是否需要在 V1 增加“Prompt 变更回滚窗口”用于诊断事件回放？

## 8. 关联变更

> 此章节由 eo-archive 自动维护，归档的 change 会追加到此表。

| 变更 | 日期 | 摘要 |
|------|------|------|
| [001-bootstrap-keyword-prompt-core](changes/001-bootstrap-keyword-prompt-core/change.md) | 2026-06-30 | [bootstrap] 建立关键词与 Prompt 核心管理与标准化查询底座。 |

## 9. 变更记录

| 日期 | 变更内容 | 变更人 |
|------|---------|--------|
| 2026-06-30 | 模块初始化 | eo-module-init |
| 2026-06-30 | bootstrap 初始化 `keyword`、`prompt`、关联关系与标准化查询（草案） | eo-implement 草案 |
