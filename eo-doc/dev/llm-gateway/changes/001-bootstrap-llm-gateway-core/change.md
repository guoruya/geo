---
title: LLM Gateway Core Bootstrap
module: llm-gateway
change_id: 001-bootstrap-llm-gateway-core
change_type: bootstrap
tags: [llm, gateway, prompt, model, observability]
created: 2026-06-30
updated: 2026-06-30
status: draft
summary: >
  建立 LLM Gateway 核心能力基座：模型配置与 provider 适配器抽象、prompt 渲染、统一调用契约、调用记录、成本统计与错误归一化。
---

# LLM Gateway Core Bootstrap

> 所属模块：[llm-gateway](../../spec.md)  
> 变更编号：001-bootstrap-llm-gateway-core  
> 变更类型：bootstrap  
> 创建日期：2026-06-30

## 1. 变更意图（Why）

当前 `content-production` 与 `ai-detection` 需要同一套可复用的 LLM 访问能力，目前各自容易把模型 SDK 与业务实现耦合。该 change 先搭建网关基座，统一“模型访问合同 + prompt 管理 + 统一响应 + 成本/错误观测”，降低后续接入真实 provider 的改造成本并保证 V1 本地可独立开发调试（mock 优先）。

## 2. 范围（What）

### 2.1 In Scope

- 落地 `llm-gateway` 调用协议（请求/响应模型）：统一输入、输出、错误、trace、指标字段。
- 落地模型配置和 provider 抽象：
  - `IModelProvider` 接口规范；
  - `MockModelProvider` 与 adapter 入口（为真实 provider 预留）。
- 落地 Prompt 模板管理基座：
  - 按 `template_id` 加载、渲染；
  - 变量缺失提示可回传统一错误。
- 落地调用执行链路：
  - 校验 -> 渲染 -> adapter 执行 -> 结果归一化 -> 日志/成本记录 -> 响应返回。
- 落地统一错误归一化：
  - 参数错误、超时、限流、鉴权、上游不可用、未知等分类。
- 落地可观测性最小面：
  - 调用日志、耗时统计、成本估算记录（tenant/provider/model/prompt）。
- 提供给上游的接入约定文档（服务接口和错误码）。

### 2.2 Out of Scope

- 实施真实外部模型 provider 的生产接入（V1 保留适配器接口与配置字段）。
- 复杂 LangGraph 工作流、多工具编排。
- 内容生产/检测任务业务逻辑（如内容生成策略、复用规则、检测决策树）。
- 复杂财务级成本结算（如账单级对账、税前税后拆分）。
- 直接负责 UI 场景、前端交互或任务编排引擎。

### 2.3 变更后完整流程（含新增）

```mermaid
flowchart TD
    CP[content-production 请求] --> GW[llm-gateway API]
    AD[ai-detection 请求] --> GW
    DS[后续智能建议 请求] --> GW
    GW --> Val{参数校验}
    Val -->|失败| ErrMap[错误归一化 + 响应]
    Val -->|通过| Prompt[Prompt 模板读取/渲染]
    Prompt -->|缺变量| ErrMap
    Prompt --> Adapter[模型适配器路由]
    Adapter --> Mock[Mock Provider]
    Adapter --> Real[真实 Provider Adapter（预留）]
    Mock --> Raw[原始返回]
    Real --> Raw
    Raw --> Norm[响应归一化]
    Norm --> Log[调用日志 + 成本记录]
    Log --> GWResp[统一响应]
```

## 3. Spec Delta / 实现范围

### 3.A.1 认领的 spec 章节

- `spec.md §3` — 全面落地模型配置、模板、统一调用、错误归一化与成本记录行为定义。
- `spec.md §4` — 满足 V1 可观察性与安全约束的最小实现。
- `spec.md §5` — 明确边界内能力（adapter 抽象、日志/指标、调用协议）与 V1 排除项（真实 provider、复杂工作流）。
- `spec.md §6` — 对照 AC 实现核心成功准则。

### 3.A.2 与其他模块边界

- 本 change 仅实现基础网关；不实现调用方业务流程细节。
- 与 `content-production` / `ai-detection` 只通过接口契约交互；两侧若已有私有调用逻辑，需要适配迁移。

## 4. 实施方案（How）

### 4.1 技术方案概述

在 `llm_gateway` 模块中引入以下子层：

- `api`：上游服务调用入口（同步/异步可预留）。
- `core`：请求/响应 schema、错误码、错误映射器。
- `prompt`：template 查询与渲染服务。
- `provider`：provider 抽象与 `mock`/`real` 适配器路由。
- `telemetry`：调用日志、指标和成本记录器。

关键点：

1. 响应必须同时保留 `provider_raw` 与 `normalized` 两段，既便于排障又防止上游耦合 provider 原生字段。
2. `provider_raw` 默认经过最小脱敏处理后入库/日志。
3. 成本记录至少提供可汇总字段（tenant_id、provider、model_key、template_id、request_id、status、input_cost_unit、output_cost_unit、latency_ms）。

### 4.2 TODO 拆解（实施）

#### 核心能力

- [ ] **TODO-S1: 定义网关请求/响应协议与错误码契约**
  - **涉及文件**：`backend/app/modules/llm_gateway/schemas.py`
  - **描述**：定义统一 `GatewayRequest`、`GatewayResponse`、`GatewayError` 与 `CallStats`。
  - **验收**：上游可仅依赖统一协议消费，不读取 provider SDK 原生字段。

- [ ] **TODO-S2: 实现 provider 适配器接口与 mock adapter**
  - **涉及文件**：`backend/app/modules/llm_gateway/provider/base.py`、`backend/app/modules/llm_gateway/provider/mock.py`
  - **描述**：实现 `IModelProvider` 接口，Mock 输出可配置模板化回复与错误分支。
  - **验收**：V1 无需真实外部模型即可验证网关核心链路。

- [ ] **TODO-S3: 落地 prompt 模板注册与渲染逻辑**
  - **涉及文件**：`backend/app/modules/llm_gateway/prompt/service.py`
  - **描述**：实现模板加载、变量替换和缺失字段校验。
  - **验收**：变量缺失返回统一参数错误码，且不执行 provider。

- [ ] **TODO-S4: 落地调用执行流水线**
  - **涉及文件**：`backend/app/modules/llm_gateway/services/invoke_service.py`
  - **描述**：从参数校验到 provider 路由、响应归一化、日志与成本记录的主流程编排。
  - **验收**：一次完整请求输出成功时有调用日志与成本记录。

#### 观测与稳定性

- [ ] **TODO-O1: 建立错误归一化与重试标记**
  - **涉及文件**：`backend/app/modules/llm_gateway/core/error_mapper.py`
  - **描述**：将 provider 返回与网关异常映射为 `llm_error_*` 统一码（timeout、rate_limit、auth、provider_unavailable、validation、unknown）。
  - **验收**：超时/限流/鉴权类错误可区分是否可重试。

- [ ] **TODO-O2: 落地调用日志与成本统计**
  - **涉及文件**：`backend/app/modules/llm_gateway/telemetry/call_log.py`、`backend/app/modules/llm_gateway/telemetry/cost.py`
  - **描述**：入库或事件化记录调用轨迹和成本估算字段，支持按 tenant/provider/model/prompt 聚合。
  - **验收**：调用成功与失败都留痕，失败可查询。

### 4.3 依赖关系与执行顺序

- TODO-S1、TODO-O1 可先行定义。
- TODO-S3 依赖 S1 的字段定义。
- TODO-S2 与 TODO-S3 完成后执行 TODO-S4。
- TODO-S4 与 TODO-O2 联动，最后串通端到端调用链。

## 5. 验收标准（AC）

- **AC-1**
  - Given 调用方发起合法请求且 provider=mock
  - When 网关执行
  - Then 返回统一成功响应，包含 `request_id`、`provider`、`response`、`normalized`、`provider_raw`（脱敏后）并写入调用日志与成本记录。

- **AC-2**
  - Given 请求引用不存在的 `prompt_template_id`
  - When 校验阶段执行
  - Then 返回标准化参数错误，不进入 provider 执行。

- **AC-3**
  - Given mock provider 人为抛出超时
  - When 执行链路收到错误
  - Then 返回 `llm_error_timeout` 且 `retryable=true`。

- **AC-4**
  - Given 连续多次相同 tenant 不同模型调用
  - When 查询成本聚合
  - Then 按 `tenant/provider/model/template` 给出次数、耗时、失败率、估算消耗。

- **AC-5**
  - Given 任意失败调用
  - When 查询调用详情
  - Then 能看到完整错误分类与归因字段（错误来源、归一化码、provider 错误码、上下文 ID）。

## 6. 测试标准

### 6.1 单元测试

- 请求 schema 校验：必填项缺失、字段类型异常、tenant 上下文缺失。
- 模板渲染：变量替换、缺失变量、默认值行为。
- 错误归一化映射：超时、限流、鉴权、未知异常。
- 成本记录模型：必需字段补齐与聚合键计算。
- Mock adapter 返回：成功、受控异常、超时分支。

### 6.2 集成测试 / 场景验证

- 场景一：content-production 发起 mock 调用，验证统一响应结构与日志记录。
- 场景二：ai-detection 发起调用，校验错误码映射路径及 retryable 标志。
- 场景三：跨租户调用后统计接口返回隔离数据，验证不会污染。
- 场景四：连续调用后进行成本汇总校验。

## 7. 影响评估

- **向后兼容**：是（新建基础能力，供上游逐步迁移）。
- **数据影响**：会新增调用日志与成本记录（观测数据）；不影响现有业务主数据。
- **依赖影响**：上游模块的 LLM 调用需要按网关协议迁移。
- **回滚策略**：停止暴露网关入口并逐步回退到原始调用方式；现有调用记录为只增数据，可保留。

## 8. 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| 上游调用方强绑定 provider 返回字段 | 迁移成本上升 | 严格采用 spec 的统一响应 schema，并在文档中定义 `provider_raw` 使用边界 |
| 错误分类粒度不准导致重试策略紊乱 | 成功率和成本波动 | 先保证超时/限流/鉴权/鉴权类分类可用，其他保守映射为 unknown |
| 成本估算口径不统一 | 成本看板误导 | 先以估算口径上线，并在 spec 与运营侧明确“估算口径”标签 |
| mock 与真实 provider 响应差异 | 业务联调结果不一致 | 使用 `provider_raw` 与 `normalized` 双层返回，便于对比与回放 |

## 9. 开放问题

1. 统一错误码中的 `retryable` 字段是否固定策略（全局）还是 provider 级可配置，待后续第一轮真实 provider 接入决定。
2. 成本计量字段采用 token 还是字符估算先行落地，是否同时保留双字段。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加。

- **实施日期**：  
- **偏差记录**：  
- **测试报告**：  
- **审查报告**：  
- **归档日期**：  
