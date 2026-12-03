# NovaComply Skill 接口说明

## 公共调用规范

- **默认基础地址**：`https://novacomply.mira-wlyl5698.workers.dev`
- **覆盖方式**：环境变量 `NOVACOMPLY_API_BASE`，或脚本参数 `--base-url`。
- **请求方式**：JSON 接口使用 `Content-Type: application/json`；文件解析使用 `multipart/form-data`。
- **User-Agent**：`NovaComply-Skill/1.0`。默认 Python UA 可能被网关拦截，脚本已固定该值。
- **超时**：单条 120 秒；批量创建/结果 120 秒；轮询总等待默认 1800 秒。
- **代理**：标准库自动读取 `HTTPS_PROXY` / `HTTP_PROXY`。只配置了系统 IE 代理时，需要显式导出环境变量。
- **编码**：请求和响应均为 UTF-8。

### 响应判断

- HTTP 2xx 且响应体是合法 JSON：请求成功。
- HTTP 非 2xx：视为失败，读取响应体前 500 字符作为诊断，不自动重试。
- HTTP 2xx 但不是 JSON：视为协议异常，不把原文猜成审查结果。
- 业务状态看响应体的 `status`；依赖故障看 `degraded_reason`。

### 错误码

| HTTP | 场景 | 处理 |
|---|---|---|
| 400 | 请求体字段不合法、listing 含未知字段 | 修正字段；Pydantic 会拒绝 `extra`。 |
| 404 | review_id / job_id 不存在 | 检查 ID；不要无限重试。 |
| 422 | 未知市场、参数越界 | 用 `GET /v1/markets` 确认市场；修正参数。 |
| 429 / 402 | 供应商限流或配额不足 | 报告用户，降低批量并发或更换模型；不要连续试探。 |
| 5xx | 网关或后端异常 | 报告错误；保留输入，稍后由用户决定是否重试。 |

## 接口：单条审查

### 请求

`POST /v1/reviews`

```json
{
  "market": "NovaMart-US",
  "listing": {
    "sku": "AE-1",
    "title": "Wireless Earbuds Pro",
    "bullets": ["Great sound and long battery life"],
    "description": "Comfortable daily earbuds with stable connection and clear calls.",
    "brand": "Acme",
    "model": "AE-1",
    "category": "audio",
    "condition": "new",
    "connectivity": "wireless",
    "noise_cancelling": true,
    "battery_life_hours": 30,
    "charging_time_hours": 1.5,
    "price": 49.99,
    "currency": "USD",
    "image_urls": ["https://example.com/a.jpg"],
    "backend_search_terms": "",
    "attributes": {}
  }
}
```

`listing` 字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `sku` | string | 是 | 非空，批次内建议唯一。 |
| `title` | string | 否 | 硬规则会检查是否为空和长度。 |
| `bullets` | string[] | 否 | 五点描述；空数组会被必填规则命中。 |
| `description` | string | 否 | 商品描述。 |
| `brand` | string/null | 否 | 品牌。 |
| `model` | string/null | 否 | 型号。 |
| `category` | string/null | 否 | 允许值：`audio`、`consumer_electronics`、`electronics`。 |
| `condition` | string/null | 否 | 允许值以规则包为准（如 `new`）。 |
| `connectivity` | string/null | 否 | `wired_only`、`wireless`、`both`。 |
| `noise_cancelling` | boolean/null | 否 | 用于和文案中的 ANC/降噪宣称做一致性检查。 |
| `battery_life_hours` | number/null | 否 | 1–100。 |
| `charging_time_hours` | number/null | 否 | 0.25–24。 |
| `price` | number/null | 否 | 0.01–10000。 |
| `currency` | string | 否 | 默认 `USD`。 |
| `image_urls` | string[] | 否 | 只校验 URL 格式，不下载、不渲染图片。 |
| `backend_search_terms` | string | 否 | 后台搜索词，≤250 字符。 |
| `attributes` | object | 否 | 扩展属性；未知字段不能直接放在 listing 顶层。 |

`market` 可选，默认服务端市场（`NovaMart-US`）。

### 响应

```json
{
  "review_id": "rv_b567479c2a8c44cf981576c69258141b",
  "status": "block",
  "findings": [
    {
      "finding_id": "F-f79cd1dabb98",
      "source_type": "hard_rule",
      "rule_id": "hard.category.enum.v1",
      "field_path": "category",
      "risk": "high",
      "message": "category 的值 'bluetooth_earbuds' 不在允许列表中",
      "suggestion": "选择 audio / consumer_electronics / electronics 之一",
      "violation_key": "invalid_enum:bluetooth_earbuds",
      "policy_id": "NOVA-LIST-001",
      "citation": null,
      "confidence": 1.0
    }
  ],
  "review_reason": null,
  "degraded_reason": null,
  "versions": {
    "rules": "nova-mart-electronics-v1#2c81cbb75f30",
    "policies": "bm25-cjk-v1#f7f89333f186",
    "model": "free/glm-5.3-flash"
  },
  "elapsed_ms": 0
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| `review_id` | string | 审查唯一标识，可用于审计查询。 |
| `status` | string | `pass` / `block` / `manual_review`。 |
| `findings` | array | 问题列表，可能为空。 |
| `review_reason` | string/null | 转人工的说明（如有）。 |
| `degraded_reason` | string/null | 降级码；非空表示依赖故障，结论已 fail closed。 |
| `versions` | object | 规则、政策索引、模型版本。 |
| `elapsed_ms` | number | 服务端耗时。 |

`finding` 字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `finding_id` | string | 稳定 ID。 |
| `source_type` | string | `hard_rule` / `semantic`（以实际返回为准）。 |
| `rule_id` | string | 规则或语义检查 ID。 |
| `field_path` | string | 精确字段路径，如 `bullets[0]`。 |
| `risk` | string | `high` / `medium` / `low`。 |
| `message` | string | 问题描述。 |
| `suggestion` | string | 修复建议。 |
| `violation_key` | string | 去重/聚合键。 |
| `policy_id` | string/null | 关联政策。 |
| `citation` | object/null | 语义引文，含 `policy_id`、`quote`、`citation_id`。 |
| `confidence` | number | 0–1；硬规则通常为 1.0。 |

`citation` 的 `quote` 已在服务端通过逐字核验；展示时不要改写、翻译或省略中间段。

## 接口：批量文件解析

`POST /v1/reviews/batch/parse-file`

- `multipart/form-data`，字段名 `file`。
- 支持 `.csv`、`.tsv`、`.xls`、`.xlsx`、`.jsonl`、`.json`。
- 上传上限 15 MB；Excel 读取所有可见工作表，隐藏工作表跳过。
- 不执行审查，只解析和列映射。

响应包含：

| 字段 | 说明 |
|---|---|
| `format` | 识别出的格式。 |
| `total_rows` | 数据行数。 |
| `items` | `{case_id, market, listing}` 数组。 |
| `issues` | 解析失败行：`{line, message}`。 |
| `mapping` | 原始列 → 内部字段的映射。 |
| `ignored_columns` | 未参与审查的列。 |
| `sheets` | Excel 工作表名。 |

常见列名会自动映射：`item_name`、`title`、`bullet_point1..5`、`product_description`、`seller_sku`、`marketplace`、`商品标题`、`卖点`、`站点` 等。`market` 列可逐行覆盖请求级市场。

## 接口：批量审查任务

大批量优先使用后台任务，避免同步请求超限。

### 创建

`POST /v1/batch-jobs`

```json
{
  "market": "NovaMart-US",
  "items": [
    {"case_id": "A-1", "market": null, "listing": {"sku": "A-1", "...": "..."}}
  ]
}
```

- `items` 最多 5000 条。
- `market` 可为空，逐行 `market` 优先。

响应 `BatchJobSummary`：

| 字段 | 说明 |
|---|---|
| `job_id` | 任务 ID。 |
| `status` | `queued` / `running` / `cancelling` / `completed` / `failed` / `cancelled`。 |
| `market` | 任务默认市场。 |
| `total` / `processed` | 总数 / 已处理数。 |
| `status_counts` | 各结论计数。 |
| `degraded_count` | 降级行数。 |
| `error` | 失败原因。 |
| `created_at` / `updated_at` | 时间戳。 |

### 轮询

`GET /v1/batch-jobs/{job_id}`

轮询到 `completed` / `failed` / `cancelled` 为止。Cloudflare 演示环境按轮询推进批次，建议 1–2 秒一次，不要并发轰炸。

### 取结果

`GET /v1/batch-jobs/{job_id}/results?offset=0&limit=200`

响应：

```json
{
  "job": {"job_id": "job_xxx", "status": "completed", "...": "..."},
  "offset": 0,
  "limit": 200,
  "results": [
    {
      "case_id": "A-1",
      "market": "NovaMart-US",
      "sku": "A-1",
      "title": "Wireless Earbuds Pro",
      "review": {"review_id": "rv_xxx", "status": "pass", "...": "..."}
    }
  ]
}
```

分页直到取满 `job.processed`。结果可能按完成顺序返回，脚本会按 `block → manual_review → pass` 重排后再导出。

### 控制

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/v1/batch-jobs/{id}/cancel` | 停止运行中的任务。 |
| `POST` | `/v1/batch-jobs/{id}/resume` | 继续失败或停止的任务，只补未完成行。 |
| `DELETE` | `/v1/batch-jobs/{id}` | 删除任务；运行中需先停止。 |

## 接口：政策检索

`GET /v1/policies/search?q=...&top_k=5&market=NovaMart-US`

| 参数 | 必填 | 说明 |
|---|---|---|
| `q` | 是 | 查询词，支持中英文和别名。 |
| `top_k` | 否 | 1–20，默认 5。 |
| `market` | 否 | 不传用默认市场；未知市场 422。 |

响应是数组：

```json
[
  {
    "policy_id": "NOVA-WARRANTY-009",
    "chunk_id": "NOVA-WARRANTY-009#0",
    "title": "保修与售后承诺",
    "risk_action": "review",
    "version": "v1"
  }
]
```

检索只返回元数据，不返回正文和分数；需要正文时读取 `data/policies/<policy_id>.md`（本地仓库）或按政策 ID 展示结论。

## 接口：市场与规则

`GET /v1/markets` 返回市场清单：

```json
[
  {
    "market": "NovaMart-US",
    "label": "美国站",
    "description": "...",
    "category": "bluetooth_earbuds",
    "version": "novamart-us-v1",
    "rules_version": "nova-mart-electronics-v1",
    "default": true
  }
]
```

`GET /v1/rules?market=NovaMart-EU` 返回规则摘要：`id`、`type`、`severity`、`policy_id`。

`GET /healthz` 返回服务状态、默认市场、规则/政策索引/模型版本，可用于连通性检查。

## 脚本运行约定

### 输出路径

```text
<cwd>/novacomply/<YYYY-MM-DD>/<session>/data/novacomply-listing-compliance-<timestamp>.json
<cwd>/novacomply/<YYYY-MM-DD>/<session>/data/novacomply-listing-compliance-<timestamp>-modifications.csv
<cwd>/novacomply/<YYYY-MM-DD>/<session>/data/novacomply-listing-compliance-<timestamp>-findings.csv
```

- `<session>` 取环境变量 `SESSION_ID`，清洗后使用；未设置时为 `default`。
- 批量 CSV 使用 UTF-8 BOM，Excel 可直接打开。
- 当前目录不可写时在请求前报错，不回退到临时目录。

### 缓存

- 单条：以「基础地址 + 请求体」为键，24 小时；仅在无 `degraded_reason` 时写入。
- 批量：以「基础地址 + 文件 SHA-256 + 市场 + limit」为键，24 小时；任务完成后写入。
- 命中时响应附加 `_cache.hit=true`，仍会另存一份完整 JSON。
- `--no-cache` 跳过读写；评估、回归或政策更新后必须使用。

### 打印

- ≤ 8000 字节：完整 JSON 打印到标准输出。
- \> 8000 字节：打印保存路径 + 摘要（顶层字段、状态计数、列表长度、前 3 条样本）。
- `--inline` 强制全量打印，同时仍保存文件。

### 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 请求完成（结论可能是 pass / block）。 |
| `2` | 出现依赖降级（单条 `degraded_reason` 非空，或批量 `degraded_count > 0`）。 |
| `1` | 参数、文件、网络或响应格式错误。 |
