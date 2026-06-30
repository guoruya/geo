---
title: LLM Gateway 模块需求规格说明
module_name: llm-gateway
tags: [llm, gateway, ai, prompt, cost, observability]
created: 2026-06-30
updated: 2026-06-30
status: confirmed
summary: >
  提供统一的大语言模型访问层，覆盖模型配置、Prompt 模板、调用抽象、调用记录、成本统计与错误归一化，服务 content-production 与 ai-detection，并为后续智能建议复用。
---

# LLM Gateway 模块需求规格说明

> 状态：已确认（活文档，随 change 归档持续演化）  
> 创建日期：2026-06-30  
> 所属里程碑：Phase 1 LLM Gateway Bootstrap

## 1. 概述

### 1.1 模块简述

LLM Gateway 负责“模型访问中间层”能力：统一模型配置与 Prompt 模板管理、统一调用抽象、调用执行上下文、调用记录、成本统计与错误归一化。它不直接承载模型业务策略，而是给上游任务（如 `content-production`、`ai-detection`）提供稳定可替换的模型访问入口。

### 1.2 所属系统

该模块属于 `GEO2.0` 的基础 AI 能力层，位于内容制作与检测任务上游，承担：
- 将各业务模块的 LLM 需求转为统一调用请求；
- 将不同模型/适配器返回结果统一标准化给调用方；
- 对调用进行审计、可观测、成本与错误归因。

### 1.3 关联文档

- [GEO2.0 商品增长系统 PRD](../../vault/docs/prd.md)
- [LLM/AI 能力分层设计（待补充）](../../vault/docs/LLM能力分层设计.md)
- [后端设计文档](../../vault/docs/后端设计文档.md)

### 1.4 模块架构图

```mermaid
flowchart LR
    CP[content-production]:::consumer --> Gateway[LLM Gateway]
    AD[ai-detection]:::consumer --> Gateway
    DS[后续智能建议]:::consumer --> Gateway
    Gateway --> Config[模型配置与实例注册]
    Gateway --> Prompt[Prompt 模板管理]
    Gateway --> Adapter[模型适配器层]
    Adapter --> Mock[Mock Provider]
    Adapter --> Provider[Provider Adapter（预留）]
    Gateway --> Log[调用记录与审计]
    Gateway --> Cost[成本统计与计量]
    Gateway --> Err[错误归一化]
    Gateway --> Resp[统一响应]

    classDef consumer fill:#d1ecf1,stroke:#0c5460
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:5 5
```

## 2. 用户故事与场景

### 2.1 目标用户

- 平台 AI 平台组：希望统一接入不同模型，避免业务模块绑死具体厂商实现。
- 内容与检测产品侧：希望只关注业务输入（模板 ID、约束、上下文）而非 SDK 差异。
- 运维与 FinOps：希望每次调用都能追踪成本、延迟、失败原因。

### 2.2 用户故事

- 作为平台开发者，我希望在不改业务业务逻辑下替换模型 provider，以减少模型迁移成本。
- 作为内容生产任务开发者，我希望调用 `llm-gateway` 即可复用统一的 prompt、错误码和重试策略，保持任务逻辑稳定。
- 作为检测侧开发者，我希望错误统一映射为可编排的错误码，并可与业务重试逻辑对齐。
- 作为运营分析者，我希望查看单次和聚合成本统计，监控单业务线模型消耗与异常率。

### 2.3 使用场景

1. 内容提纲生成  
   前置条件：内容生产任务请求已准备好模板参数。  
   期望结果：网关按模型配置构建调用参数，返回标准化响应并写入调用日志与成本指标。

2. AI 检测判定调用  
   前置条件：检测任务传入检测目标文本与上下文。  
   期望结果：检测侧获取统一响应结构和可判定错误码，并可按错误码触发后续重试策略。

3. 本地开发调试  
   前置条件：未接入真实外部模型。  
   期望结果：Mock provider 提供稳定、可复现的返回与可预期的异常，用于联调与自动化测试。

## 3. 功能需求

### 3.1 输入

| 输入 | 来源 | 必填 | 说明 |
|------|------|------|------|
| `provider` | 调用方 | 是 | 当前会话选用的模型供应商名称（如 `mock`）。 |
| `model_key` | 配置中心 | 是 | 模型标识（用于命名、成本映射、版本追踪）。 |
| `prompt_template_id` | Prompt 仓库 | 是 | 绑定模板与版本。 |
| `prompt_variables` | 调用方 | 否 | 模板变量字典，支持字符串、数字、布尔值。 |
| `response_schema` | 调用方 | 否 | 可选输出约束（默认返回文本）。 |
| `timeout_ms` | 调用方/配置 | 否 | 覆盖默认超时时间。 |
| `max_retries` | 配置 | 否 | 由网关统一处理的重试上限（V1 先仅记录，不硬编码重试）。 |
| `tenant_id` | 上下文 | 是 | 多租户隔离和审计字段。 |
| `trace_id` / `span_id` | 上下文 | 否 | 观测链路字段，用于跨服务追踪。 |
| `budget_snapshot` | 配置/上下文 | 否 | 可选成本上限或分配标识（V1 预留）。 |

### 3.2 输出

| 输出 | 去向 | 说明 |
|------|------|------|
| `llm_response` | 上游业务 | 统一格式响应体、文本/JSON 内容与元信息。 |
| `llm_call_log` | 日志/审计库 | 每次调用记录、请求参数摘要、耗时、token/字符估算、状态。 |
| `llm_call_error` | 错误平台 | 统一错误码、错误分类、可重试标识、归因维度。 |
| `llm_cost_record` | 成本看板 | 按 tenant/provider/model/prompt 聚合的调用次数、估算消耗。 |
| `prompt_render_result` | 调用方/排障 | 渲染后 prompt 内容、变量缺失信息与回退信息。 |

### 3.3 核心行为

1. 网关必须先验证最小参数完整性（tenant/provider/prompt_template_id），再进行 prompt 渲染与执行。
2. 模板渲染缺失字段应产生标准错误，不得静默丢弃变量。
3. 同一上下文下重复同一请求可落入可选幂等策略（V1 暂不强制缓存）。
4. 适配器层至少支持 `mock` 与 provider 抽象，真实 provider 接入为未来接线点。
5. 每次调用必须产生日志：输入摘要、provider/model、耗时、失败码、重试次数、上下文 ID。
6. 每次调用必须产生成本记录：至少保留 tenant、provider、model、prompt、request_id、token 估算/字节计数和状态。
7. 错误码必须先映射到统一分类（可重试、参数问题、鉴权问题、限流、上游不可用、超时、未知），并返回给上游。
8. 网关返回的响应需包含 `provider_raw` 与 `normalized` 两层信息，便于排障和兼容。
9. 模块不得处理具体内容生产/检测业务逻辑，只输出可复用的模型调用结果与错误元信息。

### 3.4 业务规则与约束

- 对外 API 不应直接暴露 provider SDK 特定字段；只能通过统一协议返回。
- 同一 `prompt_template_id` 与 `model_key` 组合应产生可追溯版本关系，方便问题回溯。
- 真实外部模型接入在 V1 可以保留接口/配置，不要求实现全部 provider。  
- V1 本地开发环境默认使用 `mock provider`；若启用真实 provider，需兼容 mock 的返回协议。
- 禁止在网关层新增内容写入行为（如新增商品、改数据库业务记录），仅产生调用与统计副作用。
- 网关层不做 LangGraph 复杂工作流编排，不提供自动提示拆分或多步推理树编排。

### 3.5 核心流程图

```mermaid
flowchart TD
    A[上游任务发起调用] --> B{参数校验}
    B -->|缺失必填项| E[返回标准化参数错误]
    B -->|通过| C[加载模型配置 + Prompt 模板]
    C --> D[渲染模板]
    D --> F{provider=mock?}
    F -->|是| G[Mock Adapter 执行]
    F -->|否| H[Provider Adapter 执行（预留）]
    G --> I[统一错误映射]
    H --> I
    I --> J[写调用日志]
    J --> K[写成本与指标]
    K --> L[返回统一响应]
```

## 4. 非功能需求

### 4.1 性能

- V1 本地开发环境至少支持 20 QPS 的串并结合成稳定响应（以单机进程测试基线为准，后续由压力测试文档补齐）。
- `mock provider` 的 p95 响应时间需控制在 300ms 内（本地稳定环境）。

### 4.2 安全与合规

- 记录与日志必须带 tenant 维度，默认过滤跨租户读取/查询。
- 任何 provider 原始响应中的敏感字段必须遵循脱敏规则落库。
- 错误码和审计信息不得泄露密钥、完整 prompts 或业务敏感正文。

### 4.3 可维护性

- 采用 adapter 接口隔离，新增 provider 不影响上游调用合同。
- 所有错误码、状态码、日志字段定义使用统一字典常量，避免散落字符串。
- 提供配置热加载策略（V1 可先支持重启加载）。

## 5. 边界与限制

### 5.1 明确包含（In Scope）

- 模型配置读写定义（模型、路由、默认参数、重试策略字段）。
- Prompt 模板注册、版本化读取与渲染结果追踪。
- 统一调用协议、适配器抽象、响应归一化。
- 调用记录、错误归一化、成本估算与日志/指标落地。
- 为 `content-production`、`ai-detection` 提供调用约定与集成契约。

### 5.2 明确排除（Out of Scope）

- 真实外部模型接入实施（V1 可保留接口但不要求全量接入）。
- 复杂 LangGraph / 多步工具编排工作流。
- 内容生成、检测策略模型设计与后处理决策模型（上述业务逻辑属于调用方）。
- 模型训练、微调、RAG 索引构建、知识库管理。
- 直接对外提供终端用户 UI，网关仅服务后台任务与内部服务。

### 5.3 已知约束

- 当前仓库文档优先，真实代码路径与配置表仍在启动阶段，V1 实现应与代码落地进度同步。
- 成本统计以估算值为主，V1 不要求与所有 provider 的计费口径完全一致。
- 错误码映射优先满足 V1 已知 provider 模式，后续新增 provider 要补充映射策略。

## 6. 验收标准（Acceptance Criteria）

- **Given** 调用方使用合法参数且 provider 配置为 `mock`，**When** 发起一次调用，**Then** 系统返回标准化成功结果，且写入调用日志与成本记录。
- **Given** `prompt_template_id` 不存在，**When** 发起调用，**Then** 系统返回统一参数错误码，不触发 adapter 执行。
- **Given** Mock Provider 模拟上游超时，**When** 网关处理该响应，**Then** 返回归一化超时错误码，并标记 `retryable=true`。
- **Given** 同一 tenant 的两次调用使用不同模型，**When** 查询成本汇总，**Then** 能按 tenant/provider/model 分组展示次数与消耗。
- **Given** 调用方请求中出现敏感字段，**When** 记录调用日志，**Then** 日志中不应明文保留敏感原文。
- **Given** 上游模块为 `content-production` 或 `ai-detection`，**When** 并行调用 `llm-gateway`，**Then** 上游仅依赖统一响应协议，不依赖具体 provider SDK 字段。
- **Given** provider 适配器返回未知错误，**When** 映射响应码，**Then** 系统返回 `llm_error_unknown` 且保留 `provider_raw` 信息供排障。

## 7. 开放问题

1. 成本估算是否统一按 token 计费（含输入/输出区分），或以字节/字符进行近似映射？  
2. 统一 `provider_raw` 是否需要脱敏白名单（避免排障与合规冲突）？
3. 是否需要在 V1 加入可观测的 `trace_id` 强制校验（失败调用必须一定有 trace）？

## 8. 关联变更

> 此章节由 eo-archive 自动维护，归档的 change 会追加到此表。

| 变更 | 日期 | 摘要 |
|------|------|------|

## 9. 变更记录

| 日期 | 变更内容 | 变更人 |
|------|---------|--------|
| 2026-06-30 | 模块初始化 | eo-module-init |
