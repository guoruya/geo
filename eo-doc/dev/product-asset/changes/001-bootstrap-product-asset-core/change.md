---
title: 商品资产核心能力 Bootstrap
module: product-asset
change_id: 001-bootstrap-product-asset-core
change_type: bootstrap
tags: [product, asset, bootstrap]
created: 2026-06-30
updated: 2026-06-30
status: draft
summary: >
  首次落地商品资产中心的品牌、商品、参数、卖点、证据素材、禁用话术和资产快照查询能力。
---

# 商品资产核心能力 Bootstrap

> 所属模块：[product-asset](../../spec.md)
> 变更编号：001-bootstrap-product-asset-core
> 变更类型：bootstrap
> 创建日期：2026-06-30

## 1. 变更意图（Why）

`geo-diagnosis` 已具备诊断流程，但还缺少真实商品资产输入。本变更把 `product-asset` spec 中声明的 V1 核心能力落成本地后端模块，为诊断、关键词 Prompt、内容制作和 AI 检测提供稳定商品资产快照。

## 2. 范围（What）

### 2.1 In Scope

- 建立商品资产领域模型：品牌、商品、参数、卖点、证据素材、禁用话术。
- 建立基础校验：租户归属、商品唯一性、商品状态、证据有效期、卖点证据绑定状态。
- 建立本地仓储和服务，支持创建、更新、查询和快照读取。
- 建立查询输出对象，供下游模块读取商品资产快照。
- 编写本地单元测试，覆盖 spec 中的核心 AC。

### 2.2 Out of Scope

- 不实现登录认证、角色权限和会话管理。
- 不实现内容生成、LLM 调用、Prompt 渲染。
- 不实现 GEO 诊断规则、健康分或优化建议。
- 不实现复杂文件上传、OCR、RAG、爬虫采集。
- 不接真实数据库迁移；V1 先保持本地模块可测试。

### 2.3 涉及文件（预估）

- `backend/app/modules/product_asset/__init__.py`
- `backend/app/modules/product_asset/models.py`
- `backend/app/modules/product_asset/schemas.py`
- `backend/app/modules/product_asset/repositories.py`
- `backend/app/modules/product_asset/services.py`
- `backend/app/modules/product_asset/routes.py`
- `backend/app/modules/product_asset/tests/test_product_asset.py`

### 2.4 流程图（变更后完整流程 + Delta 高亮）

bootstrap 只是实现 spec 已声明能力，流程由 spec §3.5 表达；本 change 不额外修改流程。

## 3. Spec Delta / 实现范围

### 分支 B — 实现范围（bootstrap）

#### 3.B.1 认领的 spec 章节

- `spec.md §3.1 输入` — 完整实现本地服务层接收的输入结构与校验。
- `spec.md §3.2 输出` — 完整实现商品资产详情和快照输出结构。
- `spec.md §3.3 核心行为描述` — 实现品牌、商品、参数、卖点、证据、禁用话术、状态和快照行为。
- `spec.md §3.4 业务规则与约束` — 实现租户隔离、商品状态、证据有效期和禁用话术适用范围相关规则。
- `spec.md §6 验收标准` — 用单元测试覆盖 AC-1 到 AC-7。

#### 3.B.2 与其他 bootstrap change 的边界

无。本模块当前没有其他 bootstrap change。

## 4. 实施方案（How）

### 4.1 技术方案概述

新增 `backend/app/modules/product_asset` 模块，沿用现有 Python 后端模块风格，先以数据模型、服务和本地仓储支撑 V1 行为。服务层负责校验和快照构建，仓储层只负责按租户存取数据。

实现保持简单：不引入数据库迁移、不接外部文件存储、不做通用规则引擎。证据、卖点和禁用话术先作为结构化对象管理，后续真实存储或文件处理通过独立 change 演进。

### 4.2 外部/内部依赖

- 外部：无新增第三方依赖。
- 内部：概念上依赖 `tenant-auth` 提供 `tenant_id`，本 change 只接收并校验传入的租户上下文，不实现认证。
- 下游：`geo-diagnosis`、`keyword-prompt`、`content-production`、`ai-detection` 后续可读取商品资产快照。

### 4.3 TODO 拆解

#### 模式 A — 默认三分类

##### 核心逻辑 / Runtime

- [ ] **TODO-S1: 建立商品资产领域模型**
  - **描述**：定义品牌、商品、参数、卖点、证据素材、禁用话术和资产快照的数据结构。
  - **涉及文件**：`backend/app/modules/product_asset/models.py`
  - **依赖**：无
  - **验收标准**：模型字段覆盖 spec §3.1 / §3.2 的输入输出。

- [ ] **TODO-S2: 建立商品资产校验服务**
  - **描述**：实现租户校验、商品唯一性、状态切换、证据有效期、卖点证据状态和禁用话术适用范围校验。
  - **涉及文件**：`backend/app/modules/product_asset/services.py`
  - **依赖**：TODO-S1
  - **验收标准**：服务能返回明确错误或标记，不把缺失证据当作保存失败。

- [ ] **TODO-S3: 建立本地仓储与查询服务**
  - **描述**：实现按租户保存、查询商品资产和生成只读资产快照。
  - **涉及文件**：`backend/app/modules/product_asset/repositories.py`, `backend/app/modules/product_asset/services.py`
  - **依赖**：TODO-S1
  - **验收标准**：同租户可查询，跨租户访问被拒绝或查不到。

##### 表现层 / Tooling

- [ ] **TODO-C1: 建立本地 API 外观**
  - **描述**：提供最小商品资产创建、详情查询和快照查询接口或接口外观。
  - **涉及文件**：`backend/app/modules/product_asset/routes.py`, `backend/app/modules/product_asset/schemas.py`
  - **依赖**：TODO-S2, TODO-S3
  - **验收标准**：接口输出结构与服务输出一致，错误信息可被前端识别。

##### 共享 / 通用

- [ ] **TODO-G1: 编写模块单元测试**
  - **描述**：覆盖商品唯一性、资料缺失标记、卖点证据状态、证据过期、禁用话术、租户隔离和商品状态过滤。
  - **涉及文件**：`backend/app/modules/product_asset/tests/test_product_asset.py`
  - **依赖**：TODO-S1, TODO-S2, TODO-S3
  - **验收标准**：本模块测试全部通过。

### 4.4 依赖关系与执行顺序

- TODO-S1 → TODO-S2
- TODO-S1 → TODO-S3
- TODO-S2 + TODO-S3 → TODO-C1
- TODO-S1 + TODO-S2 + TODO-S3 → TODO-G1

## 5. 验收标准（AC）

- **AC-1 ≡ spec §6 AC-1**
  - Given 同一租户下已经存在同名同型号商品
  - When 用户再次创建相同商品
  - Then 系统拒绝创建并返回重复商品错误

- **AC-2 ≡ spec §6 AC-2**
  - Given 商品缺少目标人群或核心场景
  - When 用户保存商品
  - Then 系统允许保存草稿并在资产校验结果中标记资料缺失

- **AC-3 ≡ spec §6 AC-3**
  - Given 某卖点没有绑定证据
  - When 下游读取商品资产快照
  - Then 系统返回该卖点并标记 `missing_evidence`

- **AC-4 ≡ spec §6 AC-4**
  - Given 某证据已经过期
  - When 内容制作台读取可公开素材
  - Then 系统不把该证据标记为可公开引用

- **AC-5 ≡ spec §6 AC-5**
  - Given 商品级和品牌级都配置了禁用话术
  - When 下游读取商品资产快照
  - Then 系统同时返回商品级和品牌级禁用话术，并标明适用范围

- **AC-6 ≡ spec §6 AC-6**
  - Given 用户属于租户 A
  - When 用户请求租户 B 的商品资产
  - Then 系统拒绝访问

- **AC-7 ≡ spec §6 AC-7**
  - Given 商品状态为 `disabled`
  - When GEO 诊断请求默认商品列表
  - Then 系统不返回该商品作为默认可诊断对象

## 6. 测试标准

### 6.1 单元测试覆盖点

- 商品唯一性校验。
- 草稿商品缺失资料标记。
- 卖点无证据时的 `missing_evidence` 标记。
- 过期证据不作为可公开引用输出。
- 品牌级和商品级禁用话术合并。
- 跨租户查询或写入拒绝。
- `disabled` 商品默认查询过滤。

### 6.2 集成 / 场景验证

- 使用本地仓储创建品牌和商品后，读取商品详情应返回完整结构。
- 创建商品参数、卖点、证据和禁用话术后，资产快照应包含下游所需字段。
- 当请求缺少或不匹配 `tenant_id` 时，应返回明确错误。

## 7. 影响评估

- **向后兼容**：是。新增模块，不修改现有 `geo-diagnosis` 行为。
- **数据影响**：否。V1 先落地本地模块和测试，不执行数据库迁移。
- **依赖影响**：后续 `geo-diagnosis` 可通过独立 change 接入本模块输出。
- **回滚策略**：删除新增 `backend/app/modules/product_asset` 模块和对应测试即可回到当前状态。

## 8. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 商品资产字段过多导致首次实现过重 | 拖慢 bootstrap | 只实现 spec 中 V1 核心字段，复杂文件/知识库后续 change |
| 下游直接依赖可变对象 | 诊断不可追溯 | 提供只读快照输出，包含生成时间 |
| 认证模块未完全实现 | 租户隔离测试不稳定 | 本模块接收显式 `tenant_id`，先用服务层校验覆盖 |

## 9. 开放问题

无。

## 10. 实施记录

> 此章节由 eo-implement / eo-test / eo-review 增量追加，change 作者初始不需要填。

- **实施日期**：
- **偏差记录**：链接 `implement.md`（若有）
- **测试报告**：链接 `test.md`
- **审查报告**：链接 `review.md`
- **归档日期**：
