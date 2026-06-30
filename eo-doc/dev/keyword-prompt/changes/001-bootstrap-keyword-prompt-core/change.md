---
title: 关键词与 Prompt 核心能力 Bootstrap
module: keyword-prompt
change_id: 001-bootstrap-keyword-prompt-core
change_type: bootstrap
tags: [keyword, prompt, scenario, intent, priority]
created: 2026-06-30
updated: 2026-06-30
status: draft
summary: >
  落地 keyword 与 prompt 的 V1 核心能力：词/提示词建模、场景-意图-商品关系、启停版本控制，以及标准化查询服务。
---

# 关键词与 Prompt 核心能力 Bootstrap

> 所属模块：[keyword-prompt](../../spec.md)  
> 变更编号：001-bootstrap-keyword-prompt-core  
> 变更类型：bootstrap  
> 创建日期：2026-06-30

## 1. 变更意图（Why）

上游 `geo-diagnosis`、`ai-detection`、`content-production` 需要共享同一套关键词与 Prompt 输入契约。当前若由各模块重复定义，会导致字段漂移、优先级冲突和启停状态不一致。该 bootstrap 旨在建立最小可执行底座：统一实体模型、关系模型、版本/状态控制与标准化查询。

## 2. 范围（What）

### 2.1 In Scope

- 建立关键词、Prompt、场景、意图、优先级与状态的基础实体与关系。  
- 建立商品-关键词/Prompt 的绑定关系（含覆盖范围与 scope）。  
- 提供标准化查询服务输出对象（`keyword_records`、`prompt_records`、`product_bindings`、`priority_profile`）。  
- 记录每次查询元数据（调用方、租户、版本、返回条数）以支持审计。  
- 提供草案到启用状态流转与软删除策略。

### 2.2 Out of Scope

- 不做广告/投放平台抓取。  
- 不做复杂自动扩词与智能聚类扩展。  
- 不直接调用 LLM 完成文案生成。  
- 不复制商品资产字段定义（仅保留引用关系）。  
- 不下发执行任务或自动触发上游动作。

### 2.3 流程图（变更后）

```mermaid
flowchart TD
    A[管理员维护关键词/Prompt] --> B[创建/更新核心对象]
    B --> C{校验 tenant + 生命周期规则}
    C -->|通过| D[生成版本与状态]
    C -->|失败| X[返回标准错误]
    D --> E[建立商品-场景-意图绑定]
    E --> F[构建查询索引]
    G[上游服务查询] --> H[参数校验]
    H --> I[加载生效配置]
    I --> J[过滤 disabled + 版本]
    J --> K[排序：优先级 + 版本时间]
    K --> L[返回标准化输入]
    L --> M[记录查询审计]
```

## 3. Spec Delta / 实现范围

- `spec.md §3.1`：建立商品、场景、意图、上下文输入规范。  
- `spec.md §3.2`：落地统一输出对象和审计字段。  
- `spec.md §3.3`：实现排序、过滤、回退、空结果返回与溯源。  
- `spec.md §3.4`：实现生命周期与租户隔离约束。  
- `spec.md §5`：补齐模块范围、排除项与约束说明所对应实现。

## 4. 技术方案（How）

### 4.1 数据模型（Bootstrap）

- `keyword`：关键词实体，含文本、语言、状态、优先级。  
- `prompt`：Prompt 模板实体，含场景、意图、变量占位、版本、状态。  
- `product_prompt_relation`：商品与 Prompt 的多对多关系，含 scope、是否默认、覆盖优先级。  
- `product_keyword_relation`：商品与关键词关系，用于规则检索扩展。  
- `keyword_prompt_snapshot`：标准化输出引用与版本映射。

### 4.2 标准化输入服务

- 提供统一服务方法（建议命名）：`KeywordPromptQueryService.get_inputs(product_id, scenario_code, intent, tenant_id, options)`。  
- 输出对象约定为版本化 JSON，固定返回:
  - `snapshot_version`
  - `keyword_records`
  - `prompt_records`
  - `product_bindings`
  - `priority_profile`
  - `query_status`
- 结果默认返回 `enabled=true` 数据，支持参数切换返回所有版本数据用于排查。

### 4.3 边界控制

- 仅提供配置与查询能力；不提供 LLM 调用能力。  
- 仅落地 `disabled` 过滤，不做跨模块字段语义推断。  
- 遵循现有栈：Python + FastAPI + PostgreSQL-first（兼容 MySQL）。

## 5. 验收标准（AC）

- **AC-1**  
  - Given 某商品有 3 条启用 Prompt，2 条禁用 Prompt  
  - When `enabled_only=true` 查询  
  - Then 仅返回 3 条启用 Prompt，并按优先级与版本稳定排序。  

- **AC-2**  
  - Given 商品缺少商品级绑定，但存在场景默认配置  
  - When 查询返回  
  - Then 使用场景回退策略并在 `query_status` 标记 `fallback=true`。  

- **AC-3**  
  - Given 某条 Prompt 被禁用并被调用方查询  
  - When 查询标准化输入  
  - Then 该 Prompt 不出现在返回列表中。  

- **AC-4**  
  - Given 查询指定历史版本 as_of_version  
  - When 返回结果  
  - Then 结果与历史版本一致，不混入当前最新版本。  

- **AC-5**  
  - Given 跨租户误传 `tenant_id`  
  - When 发起查询  
  - Then 仅返回当前租户数据，并记录审计字段。

## 6. 影响评估

- **向后兼容**：是（新模块新建，属于基础输入契约）。  
- **数据影响**：新增核心管理与关系表，带查询审计记录。  
- **上游影响**：`geo-diagnosis`/`ai-detection`/`content-production` 可切换至统一输入接口。  
- **回滚策略**：禁用该查询服务路由，保留数据表仅用于回放与恢复。

## 7. 风险与缓解

- 风险：场景/意图命名不统一导致上游误匹配。  
  缓解：先固定枚举值清单并沉淀变更流程。  
- 风险：优先级规则与版本回退策略不一致。  
  缓解：在服务层固定排序规则并通过 AC 覆盖。  
- 风险：上游期望字段过宽导致耦合。  
  缓解：输出仅保留最小标准化字段，新增字段采用 optional 版本化追加。

## 8. 实施记录

> 此章节由 `eo-implement` / `eo-test` / `eo-review` 增量追加。

- **实施日期**：
- **偏差记录**：N/A  
- **测试报告**：待补充  
- **审查报告**：待补充  
- **归档日期**：待补充  

