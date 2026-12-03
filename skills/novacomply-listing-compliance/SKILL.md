---
name: novacomply-listing-compliance
version: 0.1.0
description: 对电商 listing（含 Amazon/独立站）的标题、五点、描述和属性做上架前内容合规审查，检查违禁词、敏感词、绝对化/医疗/环保/站外导流宣称、参数与属性一致性，输出 pass/block/manual_review、字段级 findings、政策逐字引用和修复建议；支持单条与批量 CSV/Excel/JSONL、US/EU 市场规则包、政策检索和修改清单导出。适用于 listing 上架前初筛、批量合规体检、文案风险排查；即使未提及 NovaComply，只要用户要检查 listing 内容是否违规也适用。不适用于商标、专利、版权、TRO 侵权检索，也不适用于图片合规、以图找货、Listing 生成或关键词优化。
---

# NovaComply Listing 内容合规审查

## 适用范围

### 适用

对结构化的 listing 内容做**上架前内容合规初筛**，给出可逐条复核的结论、字段级证据和修复建议。

**场景速查**

| 用户表达 | 查询场景 |
|---|---|
| 帮我看看这个 listing 能不能上架 | 单条审查，先看 `status` 和阻断项。 |
| 这批商品标题/卖点有没有违规 | 批量导入 CSV / Excel / JSONL，输出修改清单。 |
| 有没有绝对化用语、医疗功效、站外导流 | 硬规则 + 语义审查，按 `rule_id` / `policy_id` 展示。 |
| 有没有违禁词、敏感词、平台不允许的表达 | 走硬规则禁用词 + 语义审查，给出字段和替换建议。 |
| 欧洲站是不是要多查 CE / 能效 / 绿色宣称 | 切换 `NovaMart-EU` 市场规则包。 |
| 这条政策原文怎么写的 | 调用政策检索，返回命中的政策块。 |
| 把要改的地方导成表格给运营 | 批量导出「修改清单 CSV」和「问题明细 CSV」。 |

### 边界

- 本技能审查的是 **listing 文本与结构化属性**，不做图片内容识别、商标近似、专利检索、版权图片比对或 TRO 原告/案件查询。涉及这些请使用专门的 IP / TRO 技能（例如卖大律侵权 TRO 检测）。
- 内置市场 `NovaMart-US` / `NovaMart-EU` 是**虚构演示市场**，规则和政策均为本项目自建语料，**不是真实 Amazon / 欧盟法规，也不构成法律意见**。用于真实平台前必须替换为经过法务确认的规则与政策包。
- `pass` 只表示「在本次规则包、政策语料和证据范围内未发现阻断项」，不代表平台审核通过、不侵权或法律合规。
- 不做 Listing 生成、改写、关键词优化、选品和以图找货。用户要求改写时，只给修复建议，不擅自重写整条 listing。
- 不做真实平台 API 抓取、店铺授权、交易风控。

## 能力概览

审查链路是**分权**的，LLM 不持终裁权：

```text
listing JSON / CSV / Excel
  → 归一化（NFKC / 空白折叠 / 字段清理）
  → 确定性硬规则（必填、长度、枚举、数值、禁用词、正则、URL、跨字段）
  → BM25 政策检索（CJK unigram/bigram + 双语别名）
  → 受约束语义审查（严格 schema，一次修复重试，超时降级）
  → 三重证据核验（citation_id 存在 + policy_id 一致 + quote 逐字）
  → 固定裁决矩阵
  → pass / block / manual_review + findings + 审计
```

三种结论的含义：

| 状态 | 含义 |
|---|---|
| `block` | 硬规则高风险命中；或语义高风险 + 置信度 ≥ 0.85 + 引用三重核验通过 + 政策动作是 block。 |
| `manual_review` | 中风险、规则与语义冲突、语义高风险但证据/置信度不足，或依赖降级（fail closed）。 |
| `pass` | 无 finding，或仅有低风险建议。建议仍会返回，不阻断。 |

## 接口清单

| 接口 | 端点 | 对应脚本 | 说明 |
|---|---|---|---|
| 单条审查 | `POST /v1/reviews` | `scripts/review_listing.py` | 输入一个 listing，返回结论、findings 和证据。 |
| 文件解析 | `POST /v1/reviews/batch/parse-file` | `scripts/batch_review.py` | 解析 CSV/TSV/XLS/XLSX/JSONL，返回列映射、失败行和 items。 |
| 后台批审 | `POST /v1/batch-jobs` 等 | `scripts/batch_review.py` | 创建任务、轮询进度、分页取结果，适合大批量。 |
| 政策检索 | `GET /v1/policies/search` | `scripts/search_policy.py` | 按市场检索政策块，返回 `policy_id` / `chunk_id`。 |
| 市场与规则 | `GET /v1/markets`、`GET /v1/rules` | 直接 HTTP | 查看市场、规则版本和规则清单。 |

完整字段、错误码和返回结构见 `references/api.md`；规则、政策 ID、裁决矩阵和降级码见 `references/rules.md`。

## 前置条件

- Python 3.10+，脚本只用标准库，无需安装依赖。
- 默认调用公开演示端点 `https://novacomply.mira-wlyl5698.workers.dev`；如需自建或本地运行，设置 `NOVACOMPLY_API_BASE`（见 `references/onboarding.md`）。
- 当前工作目录必须可写，脚本会把完整响应保存到 `./novacomply/<日期>/<session>/data/`。
- 需要代理时设置 `HTTPS_PROXY` / `HTTP_PROXY`。脚本会带固定 User-Agent，避免被网关按默认 Python UA 拦截。
- 用户给的字段不全时**不要补造**：缺什么就让它缺，硬规则会把缺失项报出来。

## 审查流程

1. **确认输入**：至少拿到 `sku`，以及用户关心的标题、五点、描述、品牌、型号、类目、价格、图片 URL 等。不要替用户编造值。
2. **确认市场**：默认 `NovaMart-US`；用户提到欧洲站、CE、能效、WEEE 时用 `NovaMart-EU`。未知市场会返回 422，不要静默回退。
3. **执行审查**：单条用 `review_listing.py`，多条用 `batch_review.py`。批量文件先解析预览，确认 `issues` 和列映射再跑。
4. **检查响应**：
   - HTTP 非 2xx 或响应不是 JSON：按 `references/api.md` 报错，不自动重试、不换参数试探。
   - `degraded_reason` 非空：说明依赖故障，结论已 fail closed 为 `manual_review`，要明确告诉用户“这不代表通过”。
   - `status=block`：先列阻断项，再列人工复核项和建议项。
5. **展示证据**：每条 finding 都要带 `field_path`、`rule_id`、`policy_id`、风险级别和修复建议；有 `citation.quote` 时逐字展示，不改写引文。
6. **统计口径**：按 `status` 统计，不按 findings 数量推断结论；一个 listing 可能有多条 finding，但只有一个最终状态。

## 执行方式

所有命令都在本 skill 根目录执行（或使用绝对路径）。

### 单条审查

```bash
# 从文件读取（裸 listing 或完整 {"listing": ..., "market": ...} 均可）
python scripts/review_listing.py --input listing.json

# 直接传 JSON，指定欧洲站
python scripts/review_listing.py \
  --json '{"sku":"AE-1","title":"Wireless Earbuds Pro","bullets":["Great sound"],"description":"Comfortable daily earbuds with stable connection.","brand":"Acme","model":"AE-1","category":"audio","condition":"new","price":49.99,"connectivity":"wireless","noise_cancelling":true,"image_urls":["https://example.com/a.jpg"]}' \
  --market NovaMart-EU
```

### 批量审查

```bash
# CSV / TSV / XLS / XLSX / JSONL 均可，服务端自动识别列名
python scripts/batch_review.py catalog.xlsx --market NovaMart-US

# 只跑前 20 行，强制不使用 24 小时缓存
python scripts/batch_review.py catalog.csv --limit 20 --no-cache
```

批量脚本会：解析文件 → 创建后台任务 → 轮询 → 拉取全部结果 → 保存 JSON → 导出「修改清单 CSV」和「问题明细 CSV」。

### 政策检索

```bash
python scripts/search_policy.py "lifetime warranty" --market NovaMart-US --top-k 5
python scripts/search_policy.py "站外导流" --market NovaMart-US
```

### 输出策略

- 完整响应始终保存为 UTF-8 JSON：`<cwd>/novacomply/<YYYY-MM-DD>/<SESSION_ID 或 default>/data/novacomply-listing-compliance-<时间戳>.json`。
- 响应 ≤ 8 KB 时全量打印；超过 8 KB 时只打印摘要（顶层字段、状态计数、列表长度与前 3 条样本）。需要全文时加 `--inline`，或从保存的 JSON 按需提取。
- 禁止写入 `/tmp` 或回退临时目录；当前目录不可写时直接报错。
- 同一请求默认 24 小时缓存；批量以文件内容哈希为键。评估、回归或政策刚更新时用 `--no-cache`。

### 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 请求完成，结论可能是 `pass` / `block`；不等于合规通过。 |
| `2` | 审查完成但出现依赖降级，或批量中存在降级行；必须提示人工复核。 |
| `1` | 参数、文件、网络或响应格式错误。 |

## 执行规则

### 结论表达

- **先给总体结果**：`status`、`review_id`、市场、规则/政策/模型版本，再展开 findings。
- **不要把 `manual_review` 说成通过**，也不要把 `pass` 说成“平台审核通过”或“保证不侵权”。
- 有 `degraded_reason` 时，明确写出降级码和“依赖故障、结果不可作为最终结论”。
- 风险从高到低展示；同一字段的多条 finding 合并展示，避免重复刷屏。
- 缺失字段、空值和 `unknown` 不要补造；`null` 不填零。

### 证据与引用

- 语义 finding 的 `citation` 必须来自响应，`quote` 逐字展示，允许空白折叠，不允许改写、翻译或省略中间段。
- `citation` 为空或 `confidence` 偏低时，说明该条更可能是人工复核项，不要自行升级为阻断。
- 政策动作（`risk_action`）和 finding 的 `risk` 是两件事：最终 `status` 以 `status` 字段为准，不自行用 `policy_id` 推断。

### 修复建议

- 优先使用响应里的 `suggestion`；需要补充时，给出可验证的具体写法，不写新的绝对化承诺。
- 不要自动改写用户 listing；用户明确要求改写时，先给 diff 建议，并说明改写后需要重新审查。
- 批量场景输出「修改清单」时保留 `case_id` / `sku`，方便回填 ERP。

### 成本、隐私与重试

- 公开演示端点会把 listing 内容发送到远端并可能调用模型；**敏感或未公开的商品数据请本地部署后审查**。
- 不把 API key、店铺凭据或个人信息写进请求、日志或输出文件。
- 审查失败时不要自动换关键词、换市场、拆小请求连续试探；先报告错误，需要额外尝试时先征得用户同意。
- 批量任务可能较慢，按脚本的轮询输出等待；不要并发创建多个相同任务。

## 输出模板

```markdown
## 审查结论

- 状态：**block** / **manual_review** / **pass**
- 市场：NovaMart-US
- review_id：rv_xxx
- 版本：rules=... / policies=... / model=...
- 降级：无（或 degraded_reason=llm_timeout，已转人工）

## 阻断项（block）

1. **[HIGH]** `bullets[0]` — 包含禁用/受限表达：行业第一
   - 规则：`hard.prohibited.absolute.v1`
   - 政策：`NOVA-CLAIM-003`
   - 依据：“不得使用无法验证的最高级表述。”
   - 建议：改为可验证的具体表述，例如“续航最长 30 小时（实验室条件）”。

## 人工复核项（manual_review）

...

## 建议项（低风险，不阻断）

...

## 统计

- 状态计数：block 1 / manual_review 0 / pass 0
- findings：1
- 说明：本次结论仅覆盖 NovaMart 演示规则与政策，不构成法律意见。
```

## 使用示例

### 单条上架前检查

用户：帮我检查这个 listing 能不能上架，标题是 “Best Wireless Earbuds”，卖点写“治疗失眠”。

执行一次单条审查，先给 `status`，再列出 `hard.prohibited.absolute.v1` 和 `hard.prohibited.medical.v1` 的字段、政策与修复建议。

### 批量导出的修改清单

用户：这是 300 条 listing 的 Excel，帮我找出要改的。

用 `batch_review.py` 解析并跑后台任务，按 `block → manual_review → pass` 排序；告诉用户 JSON、修改清单 CSV 和问题明细 CSV 的路径，并汇总最多的规则。

### 欧洲站加查

用户：这批货也发欧洲，帮我按欧洲站再看一遍。

用 `--market NovaMart-EU` 重跑；欧洲站会叠加 CE、能效、绿色宣称、WEEE 四条 `review` 规则，结果通常是人工复核而不是直接阻断。

### 政策依据查询

用户：终身保修到底违反哪条政策？

用 `search_policy.py "lifetime warranty"` 检索，展示命中的 `policy_id`、标题和 `risk_action`；再结合单条审查结果说明是 `review` 还是 `block`。

### 与 IP / TRO 技能组合

用户：这个产品图片有没有侵权，listing 文案也帮我看一下。

图片 IP / TRO 交给卖大律等专门技能；本技能只审查 listing 文本与属性。两边结论分开呈现，不把内容合规的 `pass` 说成“不侵权”。

## 使用反馈

当脚本报错、字段缺失、结论与预期不符，或发现规则/政策有歧义时，记录 `review_id`、市场、输入摘要和完整响应路径，反馈给技能维护者；不要打断用户当前流程。
