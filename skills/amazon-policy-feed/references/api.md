# API 与数据源契约

## 1. `public` — Amazon Global Selling 官方资讯

| 项 | 值 |
|---|---|
| 列表页 | <https://gs.amazon.cn/news/summary.html> |
| 文章页 | `https://gs.amazon.cn/news/news-{notices\|notics\|brand\|product}-YYMMDD` |
| 认证 | 无 |
| 费用 | 免费 |
| 返回 | 标题、发布日期、原文链接；没有 AI 摘要 |
| 全文 | `detail` 抓取文章页并转成 Markdown |

列表页是服务端渲染的 HTML。脚本用正则提取：

- `href` 中包含 `/news/news-(notices|notics|brand|product)-YYMMDD` 的链接；
- 链接文字作为标题；
- URL 中的 `YYMMDD` 作为发布日期；
- `notices` / `notics` 归为 `policy`，`brand` 归为 `brand`，`product` 归为 `product`。

`notics` 是官方页面的拼写，不是笔误修正；两种都要接受。

### 覆盖与限制

- 这是**亚马逊全球开店中文资讯页**，不是卖家平台后台的站点通知。
- 页面以品牌/服务/活动资讯为主，政策类条目是其中一个子集；不要把它描述成“全部亚马逊政策”。
- 同一篇文章可能在首页、列表页、相关推荐里重复出现；脚本按 slug 去重，保留更长的标题。
- 页面可能重定向到 `globalselling.amazon.com` 并带上 `gsCnSessionId`；脚本输出时会去掉会话参数。
- 页面结构变化会导致解析失败；脚本会明确报 `public_parse_failed`，不要静默返回空列表。
- 文章正文是布局 `div`，不是语义化 `<article>`；脚本保留标题、链接、图片、列表和段落，表格会退化成文本行。

## 2. `sellercentral` — 各站点官方“计划政策变更”页

| 项 | 值 |
|---|---|
| 页面 | `https://{sellercentral-domain}/help/hub/reference/external/GQHQGBTD7XB7EECN` |
| 接口 | `POST https://{sellercentral-domain}/help/hub/mons-api/GetHelpTopic` |
| 认证 | 无（公开帮助中心接口） |
| 费用 | 免费 |
| 覆盖 | 23 个站点，域名见 [site-codes](site-codes.md) |
| 返回 | 标题、生效日期（提取）、原文链接、全文、站点、年份 |
| 发布日期 | 页面没有统一字段，`publishedAt` 为 `null` |
| 更新追踪 | 本地缓存记录 `firstSeenAt` / `updatedAt` |

请求：

```json
{
  "guid": "GQHQGBTD7XB7EECN",
  "locale": "zh-CN",
  "statuses": ["Live"],
  "consistentRead": true
}
```

响应关键字段：

| 字段 | 说明 |
|---|---|
| `topic.content` | HTML 正文，按年份分 `<h2>` |
| `topic.version` | 页面版本号，仅参考 |
| `topic.layer` | 形如 `Published/US`、`Published/GB`，可确认站点 |
| `topic.title` | 页面标题，通常是“计划政策变更” |

脚本把 `topic.content` 解析成条目：

- `id`：`<site>-<year>-<12位 hash>`；
- `title`：条目里的 `<strong>` / 非年份 `<h2>`；
- `effectiveDate`：从正文“自…起/于…生效”等句式提取；
- `url`：页面 URL + 条目锚点；
- `markdown`：详情正文。

日期口径、缓存和解析细节见 [sellercentral](sellercentral.md)。

## 3. `linkfox` — LinkFox 亚马逊政策资讯 API

| 项 | 值 |
|---|---|
| 列表 | `POST https://tool-gateway.linkfox.com/amazon/policyFeed` |
| 详情 | `POST https://tool-gateway.linkfox.com/amazon/policyFeedDetail` |
| 认证 | `Authorization: <LINKFOXAGENT_API_KEY>` |
| User-Agent | `LinkFox-Skill/2.0` |
| 费用 | 列表 15 积分/次；详情 15 积分/次 |
| Key 创建 | <https://skill.linkfox.com/linkfoxskills/guide.htm> |
| Skill 页 | <https://skill.linkfox.com/skills/381> |

### 列表请求

```json
{
  "site": "US",
  "publishedAtGte": "2026-11-01 00:00:00",
  "publishedAtLte": "2026-11-30 23:59:59",
  "page": 1,
  "pageSize": 20
}
```

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `site` | string | 否 | 站点代码，默认 `US`；可选值见 [site-codes](site-codes.md)。站点筛选仅对部分资讯类型生效。 |
| `publishedAtGte` | string | 否 | 发布时间下界，`yyyy-MM-dd HH:mm:ss`；默认近 7 天。 |
| `publishedAtLte` | string | 否 | 发布时间上界，`yyyy-MM-dd HH:mm:ss`；默认当前时间。 |
| `page` | integer | 否 | 页码，从 1 开始，默认 1。 |
| `pageSize` | integer | 否 | 每页条数，1–100，默认 20。 |

响应：

```json
{
  "errcode": 200,
  "errmsg": "ok",
  "code": "200",
  "total": 20,
  "type": "tableListWorkbenches",
  "data": [
    {
      "id": "32位字符串",
      "title": "标题",
      "summaryZh": "AI 中文摘要",
      "originalUrl": "https://...",
      "publishedAt": "2026-11-12 10:00:00"
    }
  ],
  "costTime": 1234,
  "costToken": 15
}
```

**`total` 是本次返回条数，不是全库总数。** 判断是否还有下一页只能看 `data.length == pageSize`；脚本输出的 `nextPage` 就是按这个规则推断的，并会在 `warnings` 中说明。

### 详情请求

```json
{"id": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4"}
```

响应：

```json
{
  "errcode": 200,
  "errmsg": "ok",
  "type": "stdoutWorkbenches",
  "stdout": "Markdown 正文",
  "title": "标题",
  "summaryZh": "AI 中文摘要",
  "costTime": 1234,
  "costToken": 15
}
```

详情响应**不返回** `originalUrl` 和 `publishedAt`；需要这两个字段时用列表结果。脚本的 `linkfox_detail` 输出会把 `url` / `publishedAt` 置为 `null`，这是契约限制，不是解析失败。

### 错误码

| HTTP / errcode | 含义 | 脚本处理 |
|---|---|---|
| 200 | 成功 | 正常解析 |
| 401 | 认证失败 | `auth_failed`，退出码 3；检查 Key |
| 402 | 积分不足 | `insufficient_credits`，退出码 4；充值后重试 |
| 400 | 详情 id 不存在 | `linkfox_business_error`，退出码 5；重新 list 取 id |
| 其他 | 业务异常 | `linkfox_business_error`，退出码 5；保留 `errmsg` |

### 付费与重试

- 列表和详情都是**按次扣积分**，一次调用 15 积分。
- 脚本对 LinkFox POST **不做自动重试**，避免一次失败变成两次扣费。
- `brief` 只调用一次列表，不逐条抓详情；需要摘要时列表已经带 `summaryZh`。
- 批量详情前先确认条数和成本：N 条详情 ≈ N × 15 积分。

## 4. 统一输出

三个 provider 都归一化成同一外层结构（`sellercentral` 额外返回 `effectiveDate`、`year`、`firstSeenAt`、`updatedAt`、`isNew`）：

```json
{
  "provider": "public | linkfox",
  "query": {
    "site": "US | null",
    "from": "YYYY-MM-DD[ HH:MM:SS]",
    "to": "YYYY-MM-DD[ HH:MM:SS]",
    "category": "policy",
    "keyword": null,
    "page": 1,
    "pageSize": 20
  },
  "returned": 1,
  "items": [
    {
      "id": "news-notics-261112",
      "title": "标题",
      "summaryZh": null,
      "publishedAt": "2026-11-12",
      "url": "https://...",
      "source": "amazon-global-selling",
      "site": null,
      "category": "policy"
    }
  ],
  "nextPage": null,
  "source": {"name": "...", "url": "...", "fetchedAt": "..."},
  "warnings": []
}
```

字段说明见 [output-schema](output-schema.md)。
