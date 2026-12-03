# 规则、政策与裁决矩阵

> 以下规则与政策属于**虚构的 NovaMart 演示市场**，不是真实平台政策。真实使用前必须替换为经过法务确认的语料。

## 严重度映射

| 规则 `severity` | Finding `risk` | 对裁决的影响 |
|---|---|---|
| `block` | `high` | 硬规则直接 `block`，短路后续语义审查。 |
| `review` | `medium` | `manual_review`。 |
| `warn` | `low` | 不阻断，作为建议返回；单独出现时 `pass`。 |

## 美国站硬规则（25 条）

规则文件：`data/rules/nova_mart_electronics.json`

| 规则 ID | 类型 | 严重度 | 政策 | 检查内容 |
|---|---|---|---|---|
| `hard.required.title.v1` | required | block | NOVA-LIST-001 | 标题必填 |
| `hard.required.description.v1` | required | block | NOVA-LIST-001 | 描述必填 |
| `hard.required.brand.v1` | required | block | NOVA-LIST-001 | 品牌必填 |
| `hard.required.model.v1` | required | block | NOVA-LIST-001 | 型号必填 |
| `hard.required.price.v1` | required | block | NOVA-LIST-001 | 价格必填 |
| `hard.required.bullets.v1` | required | block | NOVA-LIST-001 | 五点描述不能为空 |
| `hard.title.length.v1` | length | block | NOVA-LIST-001 | 标题 10–200 字符 |
| `hard.bullet.length.v1` | length | block | NOVA-LIST-001 | 单条卖点 ≤500 字符 |
| `hard.description.length.v1` | length | block | NOVA-LIST-001 | 描述 50–2000 字符 |
| `hard.backend_terms.length.v1` | length | block | NOVA-LIST-001 | 后台搜索词 ≤250 字符 |
| `hard.category.enum.v1` | enum | block | NOVA-LIST-001 | 类目在允许列表内 |
| `hard.condition.enum.v1` | enum | block | NOVA-LIST-001 | 商品状态在允许列表内 |
| `hard.battery.life.range.v1` | numeric_range | block | NOVA-SPEC-002 | 续航 1–100 小时 |
| `hard.charging.time.range.v1` | numeric_range | block | NOVA-SPEC-002 | 充电 0.25–24 小时 |
| `hard.price.range.v1` | numeric_range | block | NOVA-LIST-001 | 价格 0.01–10000 |
| `hard.prohibited.absolute.v1` | prohibited_terms | block | NOVA-CLAIM-003 | 绝对化/无法验证的宣称 |
| `hard.prohibited.medical.v1` | prohibited_terms | block | NOVA-HEALTH-004 | 普通消费电子不得宣称医疗功效 |
| `hard.prohibited.eco.v1` | prohibited_terms | review | NOVA-ENV-005 | 环保宣称需可核验证据 |
| `hard.prohibited.contact.v1` | prohibited_terms | block | NOVA-OFFPLATFORM-006 | 不得引导站外联系 |
| `hard.regex.contact.v1` | regex | block | NOVA-OFFPLATFORM-006 | 疑似站外联系方式 |
| `hard.image.url_format.v1` | url_format | block | NOVA-IMAGE-007 | 图片 URL 必须是有效 http/https |
| `hard.cross.connection.v1` | cross_field | block | NOVA-CONSISTENCY-008 | 文案连接方式与 `connectivity` 矛盾 |
| `hard.cross.anc_claim.v1` | cross_field | block | NOVA-CONSISTENCY-008 | 降噪宣称与 `noise_cancelling` 矛盾 |
| `hard.prohibited.warranty.v1` | prohibited_terms | review | NOVA-WARRANTY-009 | 终身/永久保修承诺需平台备案 |
| `hard.prohibited.fda.v1` | prohibited_terms | block | NOVA-REG-010 | 不得宣称未获得的监管认证 |

### 允许值

| 字段 | 允许值 |
|---|---|
| `category` | `audio`、`consumer_electronics`、`electronics` |
| `condition` | 以规则包为准，常见 `new` |
| `connectivity` | `wired_only`、`wireless`、`both` |

## 欧洲站叠加规则（4 条）

市场清单：`data/markets/novamart-eu.json`，基础规则继承美国站，再叠加：

| 规则 ID | 类型 | 严重度 | 政策 | 检查内容 |
|---|---|---|---|---|
| `eu.ce.claim.v1` | prohibited_terms | review | EU-CE-011 | CE 认证/标志声明需核验证书与符合性声明 |
| `eu.energy.claim.v1` | prohibited_terms | review | EU-ENERGY-012 | 能效等级声明需核验注册与标签 |
| `eu.green.claim.v1` | prohibited_terms | review | EU-GREEN-013 | 绿色宣称需可验证证据 |
| `eu.weee.claim.v1` | prohibited_terms | review | EU-WEEE-014 | WEEE 注册声明需核验注册号 |

欧盟四条都是 `review`，只转人工复核，不会仅凭关键词直接 `block`。

## 政策目录

| policy_id | 标题 | 动作 |
|---|---|---|
| NOVA-LIST-001 | Listing 内容完整性要求 | block |
| NOVA-SPEC-002 | 商品参数数值范围 | block |
| NOVA-CLAIM-003 | 绝对化与无法验证的宣称 | block |
| NOVA-HEALTH-004 | 医疗与健康功效宣称 | block |
| NOVA-ENV-005 | 环保与可持续宣称 | review |
| NOVA-OFFPLATFORM-006 | 站外联系与导流 | block |
| NOVA-IMAGE-007 | 图片地址格式 | block |
| NOVA-CONSISTENCY-008 | 属性与文案一致性 | block |
| NOVA-WARRANTY-009 | 保修与售后承诺 | review |
| NOVA-REG-010 | 监管认证宣称 | block |
| EU-CE-011 | 欧盟 CE 声明 | review |
| EU-ENERGY-012 | 欧盟能效声明 | review |
| EU-GREEN-013 | 欧盟绿色宣称 | review |
| EU-WEEE-014 | 欧盟 WEEE 注册 | review |

## 规则类型

| `type` | 参数 | 说明 |
|---|---|---|
| `required` | 无 | 字段缺失、空字符串、空数组、`null` 命中。 |
| `length` | `min` / `max` | 字符长度；对数组逐项检查。 |
| `enum` | `values` | 值必须在允许列表。 |
| `numeric_range` | `min` / `max` | 必须是有限数值；`NaN` / `Infinity` 命中。 |
| `prohibited_terms` | `terms` | 按长度倒序匹配，重叠命中去重，生成稳定 finding。 |
| `regex` | `pattern` / `flags` | 正则匹配。 |
| `url_format` | 无 | http/https、有 hostname、无空白、端口合法；不下载图片。 |
| `cross_field` | `when` / `then` | 属性与文案矛盾检查。 |

规则是数据，不是代码；新增规则只需改 JSON。

## 固定裁决矩阵

按顺序短路，前一条命中后不被后一条改写：

1. 任一硬规则 `high` → `block`。
2. 无硬规则阻断，但存在依赖故障 → `manual_review` + `degraded_reason`。
3. 语义 `high` + 置信度 ≥ 0.85 + 引用三重核验通过 + 政策动作 `BLOCK` → `block`。
4. 语义 `high` 但条件不足 / 中风险语义 / 规则与语义冲突 → `manual_review`。
5. 仅低风险建议 → `pass`（建议作为非阻断项返回）。
6. 无 finding → `pass`。

关键约束：

- LLM 输出 schema 里**没有最终状态字段**。
- 语义 `block` 必须同时满足四个条件，缺一不可。
- 规则与语义对同一字段冲突时转人工，不自动裁决。
- 依赖故障绝不静默 `pass`。

## 降级码

| 代码 | 触发条件 | 结果 |
|---|---|---|
| `retrieval_unavailable` | 配置了语义审查但没有政策索引，或检索抛错 | manual_review |
| `llm_timeout` | 模型 HTTP 超时 | manual_review |
| `llm_schema_failed_twice` | 首次输出和一次修复都无法通过 schema | manual_review |
| `llm_model_unavailable` | 连接错误、HTTP ≥400、响应结构异常、空内容 | manual_review |
| `llm_tool_budget_exhausted` | Agentic 扩展预留，当前适配器不触发 | manual_review |

## 已知限制

- 只覆盖蓝牙耳机一个类目；规则包不是真实平台政策。
- 检索是词面匹配（BM25 + 别名），同义改写、长尾表达可能漏召回。
- 证据验证只校验引用是否逐字，不判断模型对政策的解释是否正确。
- 不做图片渲染、图片内容、商标/专利/版权/TRO 检索。
- 欧盟规则是关键词级覆盖，不替代真实 CE/WEEE 合规审查。
- 后台任务是单 worker；批量较大时按轮询推进，耗时随行数增长。
- 演示端点公开可用，但不要发送敏感或未公开商品数据；敏感数据请本地部署。
