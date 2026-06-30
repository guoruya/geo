---
title: 租户与身份上下文核心能力 Bootstrap
module: tenant-auth
change_id: 001-bootstrap-tenant-auth-core
change_type: bootstrap
tags: [tenant, auth, session, rbac, tenant-id]
created: 2026-06-30
updated: 2026-06-30
status: draft
summary: >
  落地租户、用户、角色权限、登录会话和 tenant_id 数据归属约束的基础能力，建立本地开发阶段可用鉴权骨架。
---

# 租户与身份上下文核心能力 Bootstrap

> 所属模块：[tenant-auth](../../spec.md)
> 变更编号：001-bootstrap-tenant-auth-core
> 变更类型：bootstrap
> 创建日期：2026-06-30

## 1. 变更意图（Why）

当前 GEO2.0 业务能力需先具备可追责的身份与租户边界，才能在功能开发早期统一接入安全策略。  
本 change 先完成“能跑起来但不臃肿”的 v1 鉴权底座：租户/用户/角色权限模型、会话鉴权流程、以及业务层 `tenant_id` 强约束，避免跨租户读写成为后续高危事故源。

## 2. 变更范围（What）

### 2.1 In Scope

- 建立租户与用户基础模型：租户状态、用户归属、密码凭据哈希策略。
- 建立会话上下文：登录签发、会话校验、超时失效、下线。
- 建立角色-权限与鉴权接口：`user.read`, `user.write`, `tenant.manage`, `role.assign` 等基础能力。
- 建立 `tenant_id` 归属约束接口规范：创建/更新/删除/查询必须受上下文约束。
- 建立鉴权失败与越权拒绝的审计事件点。

### 2.2 Out of Scope

- 第三方 SSO、OAuth、企业微信/钉钉登录。
- 复杂组织架构（部门树、多级审批链）。
- 租户白标、品牌化、计费套餐。
- 字段级权限（v1 仅 API 粒度 + 基础资源粒度）。
- 高级风控（登录防暴力、IP 风控、设备指纹）。

### 2.3 涉及文件（预估）

- `backend/app/modules/tenant_auth/`（后续实现时）
- `backend/app/modules/tenant_auth/models.py`（租户/用户/角色/权限/会话）
- `backend/app/modules/tenant_auth/schemas.py`（会话与鉴权请求/响应）
- `backend/app/modules/tenant_auth/services/auth_service.py`（登录、刷新、注销）
- `backend/app/modules/tenant_auth/services/rbac_service.py`（角色权限判断）
- `backend/app/modules/tenant_auth/middleware/tenant_context.py`（上下文注入 + tenant_id 强约束）
- `backend/app/modules/tenant_auth/repositories.py`（数据库读写与 `tenant_id` 过滤）

## 3. 变更后流程（含 Delta 标注）

```mermaid
flowchart TD
    A[用户登录入口] --> B{本地凭据校验}:::new
    B -->|失败| C[拒绝并记录 auth.fail]
    B -->|成功| D[加载用户角色与权限]:::new
    D --> E[创建会话上下文 tenant_id/roles/permissions]:::new
    E --> F[返回 AccessToken + 会话元信息]:::new
    F --> G[业务请求到达]
    G --> H[会话解析]:::new
    H --> I{权限匹配}
    I -->|否| J[403 + 审计 authz.deny]
    I -->|是| K[注入 tenant_id]
    K --> L[数据服务按 tenant_id 过滤/校验]:::new
    L --> M[结果返回]

    classDef new fill:#d4edda,stroke:#28a745,stroke-width:2px
    classDef extern fill:#e9ecef,stroke:#6c757d,stroke-dasharray:2 2
```

## 4. Spec Delta / 实施边界

本 change 认领 `tenant-auth` spec 的：

- `§3.1` 租户管理（创建/状态管理、禁用阻断）
- `§3.2` 用户与凭据（本地登录）
- `§3.3` 角色与权限（基础 RBAC）
- `§3.4` 会话（登录会话/校验/失效）
- `§5.5` 业务数据 `tenant_id` 归属约束
- `§8` 关键 Given-When-Then AC-1/2/3/4/5/6

## 5. 实施计划（How）

### 5.1 关键任务

- [ ] **TODO-A1：定义租户与用户域模型**
  - 输出：租户启停模型、用户租户归属模型、会话与角色结构。
  - 验收：任一用户必有唯一租户归属；租户禁用时登录被阻断。

- [ ] **TODO-A2：实现本地登录与会话服务**
  - 输出：登录鉴权、会话签发、会话校验、登出。
  - 验收：凭据正确可登录，超时/失效会话返回 `401`。

- [ ] **TODO-A3：实现 RBAC 鉴权中间件**
  - 输出：基于 `permissions` 的路由级权限判断，拒绝时返回 `403`。
  - 验收：缺权限访问明确失败，且有审计记录。

- [ ] **TODO-A4：建立 tenant_id 数据约束边界**
  - 输出：服务层或仓储层强制注入/校验 `tenant_id`。
  - 验收：缺失 tenant_id 的写入请求拒绝，且无法越权读写他租户记录。

- [ ] **TODO-A5：补齐审计与异常可观测点**
  - 输出：鉴权失败、越权失败、租户禁用登录失败日志事件。
  - 验收：事件可按用户、时间、租户、原因检索。

## 6. 验收标准（AC）

- **AC-1 ≡ spec §8**
  - Given 启用租户下有效凭据，When 登录，Then 返回包含 `tenant_id` 的有效会话并可用于鉴权。
- **AC-2 ≡ spec §8**
  - Given 租户 A 用户访问租户 B 资源，When 携带用户会话，Then 返回 `403` 并记录越权审计。
- **AC-3 ≡ spec §8**
  - Given 会话过期，When 访问受保护接口，Then 返回 `401`。
- **AC-4 ≡ spec §8**
  - Given 用户缺少 `user.read`，When 读取用户列表，Then 返回 `403`。
- **AC-5 ≡ spec §8**
  - Given 缺失 tenant_id 的写入请求，When 执行新增记录，Then 返回 `400` 并拒绝落库。
- **AC-6 ≡ spec §8**
  - Given 租户已禁用，When 继续登录/刷新，Then 返回 `403`。

## 7. 影响评估

- 变更类型：基础能力 Bootstrap，主要影响所有需要鉴权的业务入口。
- 兼容性：为本地开发 V1 提供安全底线，不影响后续切换更完整 IAM 的接口语义。
- 风险：若业务接口未接入中间件，可能出现“未触达鉴权”的假安全边界；本 change 将以接入清单方式逐步收口。

## 8. 风险与缓解

- 风险：会话模型与后续统一网关模型不一致。  
  缓解：固定会话字段最小集合（`tenant_id`, `user_id`, `roles`, `permissions`, `iat`, `exp`），为后续平滑替换留兼容位。
- 风险：跨租户审计漏记录。  
  缓解：鉴权中间件和租户上下文注入均生成审计事件。

## 9. 开放问题

- 会话使用有状态会话库还是无状态 Token 为主线，是否由统一网关统一验签。
- 是否为 `tenant_admin` 增加“用户解禁/角色重置”单独权限位，或沿用 `tenant.manage` 粗粒度位。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，draft 记录可先保留空字段。

- 实施日期：
- 偏差记录：
- 测试报告：
- 审查报告：
- 归档日期：
