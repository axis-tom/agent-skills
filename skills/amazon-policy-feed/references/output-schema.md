# 输出字段

## 列表结果

| 字段 | 类型 | 说明 |
|---|---|---|
| `provider` | string | `sellercentral` / `public` / `linkfox`。 |
| `query.site` | string \| null | 请求的站点代码；`public` 恒为 `null`；`sellercentral --site all` 为 `"all"`。 |
| `query.from` | string \| null | 开始日期；`sellercentral --date-basis all` 为 `null`。 |
| `query.to` | string \| null | 结束日期；同上。 |
| `query.category` | string | `sellercentral` / `linkfox` 固定 `policy`；`public` 可为 `policy` / `brand` / `product` / `all`。 |
| `query.keyword` | string \| null | 关键词过滤条件。 |
| `query.page` | integer | 当前页，从 1 开始。 |
| `query.pageSize` | integer | 每页条数。 |
| `query.dateBasis` | string | 仅 `sellercentral`：`effective` / `first-seen` / `all`。 |
| `query.locale` | string | 仅 `sellercentral`：请求语言，如 `zh-CN`。 |
| `returned` | integer | 本页实际返回条数，可能小于 `pageSize`。 |
| `items` | array | 资讯列表，见下表。 |
| `nextPage` | integer \| null | 下一页页码；`null` 表示没有更多。LinkFox 为推断值，见 `warnings`。 |
| `source.name` | string | 数据源名称。 |
| `source.url` | string | 数据源页面。 |
| `source.sites` | array[string] | 仅 `sellercentral`：本次请求的站点列表。 |
| `source.fetchedAt` | string | 本次抓取时间（UTC ISO 8601）。 |
| `warnings` | array[string] | 非致命提示，例如某站点抓取失败、首次运行无缓存基线。 |

### `items[]`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | `sellercentral`：`US-2026-xxxxxxxxxxxx`；`public`：`news-notices-YYMMDD` 等 slug；`linkfox`：32 位记录 ID。 |
| `title` | string | 资讯标题。 |
| `summaryZh` | string \| null | 仅 LinkFox 提供 AI 中文摘要；其他 provider 为 `null`。 |
| `publishedAt` | string \| null | 发布时间。`sellercentral` 恒为 `null`；`public` 列表按 URL `YYMMDD`、详情按页面日期；`linkfox` 为 `yyyy-MM-dd HH:mm:ss`。 |
| `effectiveDate` | string \| null | 仅 `sellercentral`：从正文提取的生效日期 `YYYY-MM-DD`。 |
| `year` | integer \| null | 仅 `sellercentral`：条目所在年份标题。 |
| `url` | string \| null | 原文链接（含锚点）。LinkFox 详情没有，为 `null`。 |
| `anchor` | string \| null | 仅 `sellercentral`：页面锚点。 |
| `source` | string | `amazon-seller-central-policy` / `amazon-global-selling` / `linkfox-amazon-policy-feed`。 |
| `site` | string \| null | `sellercentral` / `linkfox` 的站点代码；`public` 为 `null`。 |
| `category` | string | `policy`（`public` 还可能是 `brand` / `product`）。 |
| `firstSeenAt` | string \| null | 仅 `sellercentral`：本地缓存第一次看到该条目的 UTC 时间；`--no-cache` 时为 `null`。 |
| `updatedAt` | string \| null | 仅 `sellercentral`：最近一次检测到正文变化的 UTC 时间。 |
| `isNew` | boolean | 仅 `sellercentral`：缓存已存在、但该 `id` 首次出现。 |

## 详情结果

| 字段 | 类型 | 说明 |
|---|---|---|
| `provider` | string | `sellercentral` / `public` / `linkfox`。 |
| `id` | string | 记录 ID。 |
| `title` | string \| null | 标题。 |
| `summaryZh` | string \| null | AI 中文摘要；`sellercentral` / `public` 为 `null`。 |
| `publishedAt` | string \| null | 发布时间；`sellercentral` 和 LinkFox 详情为 `null`。 |
| `effectiveDate` | string \| null | 仅 `sellercentral`。 |
| `year` | integer \| null | 仅 `sellercentral`。 |
| `url` | string \| null | 原文链接；LinkFox 详情接口不返回，故为 `null`。 |
| `anchor` | string \| null | 仅 `sellercentral`。 |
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
| 2 | 参数错误（日期、分页、站点、id、date-basis 等） |
| 3 | 认证失败或缺少 Key |
| 4 | 积分不足 |
| 5 | 数据源/解析/业务错误 |
| 6 | 网络错误 |

## 时间与分页语义

- `--days 30` 表示包含今天在内的 30 个自然日：`end - 29 天` 到 `end`。
- `--from` / `--to` 是闭区间；`--to 2026-11-30` 会包含 11 月 30 日全天。
- `--days` 不能和 `--from` / `--to` 同时使用。
- `sellercentral` 默认按 `effectiveDate` 过滤；`--date-basis first-seen` 按缓存时间过滤；`--date-basis all` 不与日期参数同时使用。
- `public` 和 `linkfox` 在本地/服务端按各自发布日期过滤和分页。
- LinkFox 的 `total` 是本次返回条数，不是总数；`nextPage` 只是按整页推断。
