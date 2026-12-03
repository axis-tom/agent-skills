# 输出字段

## 列表结果

| 字段 | 类型 | 说明 |
|---|---|---|
| `provider` | string | `public` 或 `linkfox`。 |
| `query.site` | string \| null | 请求的站点代码；`public` 恒为 `null`。 |
| `query.from` | string | 开始时间。`public` 为 `YYYY-MM-DD`，`linkfox` 为 `YYYY-MM-DD HH:MM:SS`。 |
| `query.to` | string | 结束时间，格式同上。 |
| `query.category` | string | `policy` / `brand` / `product` / `all`；`linkfox` 固定 `policy`。 |
| `query.keyword` | string \| null | 关键词过滤条件。 |
| `query.page` | integer | 当前页，从 1 开始。 |
| `query.pageSize` | integer | 每页条数。 |
| `returned` | integer | 本页实际返回条数，可能小于 `pageSize`。 |
| `items` | array | 资讯列表，见下表。 |
| `nextPage` | integer \| null | 下一页页码；`null` 表示没有更多。LinkFox 为推断值，见 `warnings`。 |
| `source.name` | string | 数据源名称。 |
| `source.url` | string | 数据源页面。 |
| `source.fetchedAt` | string | 本次抓取时间（UTC ISO 8601）。 |
| `warnings` | array[string] | 非致命提示，例如 public 不支持站点筛选、LinkFox 分页为推断。 |

### `items[]`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | `public`：`news-notices-YYMMDD` 等 slug；`linkfox`：32 位记录 ID。 |
| `title` | string | 资讯标题。 |
| `summaryZh` | string \| null | LinkFox 的 AI 中文摘要；`public` 恒为 `null`。 |
| `publishedAt` | string \| null | 发布时间。`public` 列表按 URL 的 `YYMMDD` 推导，详情按页面显示日期；两者可能不同，详情会在 `warnings` 提示。`linkfox` 为 `yyyy-MM-dd HH:mm:ss`。 |
| `url` | string \| null | 原文链接。LinkFox 列表有，详情没有。 |
| `source` | string | `amazon-global-selling` 或 `linkfox-amazon-policy-feed`。 |
| `site` | string \| null | LinkFox 请求的站点；`public` 为 `null`。 |
| `category` | string | `public` 为 `policy` / `brand` / `product`；`linkfox` 为 `policy`。 |

## 详情结果

| 字段 | 类型 | 说明 |
|---|---|---|
| `provider` | string | `public` / `linkfox`。 |
| `id` | string | 记录 ID。 |
| `title` | string \| null | 标题。 |
| `summaryZh` | string \| null | AI 中文摘要；`public` 为 `null`。 |
| `publishedAt` | string \| null | 发布时间；LinkFox 详情接口不返回，故为 `null`。 |
| `url` | string \| null | 原文链接；LinkFox 详情接口不返回，故为 `null`。 |
| `markdown` | string | 正文 Markdown。 |
| `source` | string | 数据源标识。 |
| `costToken` | integer | 仅 LinkFox 详情返回，表示本次消耗。 |
| `warnings` | array[string] | 非致命提示。 |

## 错误输出

错误写到 stderr，stdout 不输出半成品：

```json
{
  "ok": false,
  "error": {
    "code": "missing_api_key",
    "message": "linkfox provider 需要 LINKFOXAGENT_API_KEY。",
    "hint": "在 https://skill.linkfox.com/linkfoxskills/guide.htm 创建 Key..."
  }
}
```

退出码：

| 退出码 | 含义 |
|---|---|
| 0 | 成功 |
| 2 | 参数错误（日期、分页、站点、id 等） |
| 3 | 认证失败或缺少 Key |
| 4 | 积分不足 |
| 5 | 数据源/解析/业务错误 |
| 6 | 网络错误 |

## 时间与分页语义

- `--days 30` 表示包含今天在内的 30 个自然日：`end - 29 天` 到 `end`。
- `--from` / `--to` 是闭区间；`--to 2026-11-30` 会包含 11 月 30 日全天。
- `--days` 不能和 `--from` / `--to` 同时使用。
- `public` 在本地过滤和分页；`linkfox` 由 API 分页。
- LinkFox 的 `total` 是本次返回条数，不是总数；`nextPage` 只是按整页推断。
