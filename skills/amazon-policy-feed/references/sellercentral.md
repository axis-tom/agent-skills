# Seller Central 站点政策页

## 数据源

各站点 Seller Central 帮助中心的“计划政策变更”页：

```text
https://sellercentral.amazon.com/help/hub/reference/external/GQHQGBTD7XB7EECN
```

页面是 JS 渲染的，但背后有一个公开 JSON 接口：

```http
POST https://{sellercentral-domain}/help/hub/mons-api/GetHelpTopic
Content-Type: application/json;charset=UTF-8

{
  "guid": "GQHQGBTD7XB7EECN",
  "locale": "zh-CN",
  "statuses": ["Live"],
  "consistentRead": true
}
```

不需要登录、Cookie 或 CSRF token。响应中的 `topic.content` 是 HTML，`topic.version` 是页面版本号，`topic.layer` 形如 `Published/US`、`Published/GB`，可用于确认站点归属。

## 站点域名

| 代码 | 域名 |
|---|---|
| `US` | `sellercentral.amazon.com` |
| `CA` | `sellercentral.amazon.ca` |
| `MX` | `sellercentral.amazon.com.mx` |
| `BR` | `sellercentral.amazon.com.br` |
| `UK` | `sellercentral.amazon.co.uk` |
| `DE` | `sellercentral.amazon.de` |
| `FR` | `sellercentral.amazon.fr` |
| `IT` | `sellercentral.amazon.it` |
| `ES` | `sellercentral.amazon.es` |
| `NL` | `sellercentral.amazon.nl` |
| `SE` | `sellercentral.amazon.se` |
| `PL` | `sellercentral.amazon.pl` |
| `BE` | `sellercentral.amazon.com.be` |
| `IE` | `sellercentral.amazon.ie` |
| `EG` | `sellercentral.amazon.eg` |
| `ZA` | `sellercentral.amazon.co.za` |
| `TR` | `sellercentral.amazon.com.tr` |
| `SG` | `sellercentral.amazon.sg` |
| `AE` | `sellercentral.amazon.ae` |
| `SA` | `sellercentral.amazon.sa` |
| `IN` | `sellercentral.amazon.in` |
| `JP` | `sellercentral.amazon.co.jp` |
| `AU` | `sellercentral.amazon.com.au` |

部分地区网络可能无法访问某些域名（握手超时/连接重置）。脚本会逐站点捕获错误，在 `warnings` 里列出失败站点；不会因为一个站点失败就丢掉其他站点。

## 页面结构

`topic.content` 由多段 `.help-content` 组成，通常包含：

```html
<h2>2026 年计划政策变更</h2>
<p>下面列出了亚马逊计划政策近期已生效的变更以及即将实施的变更。</p>
<p><strong>仓储与分拨计划政策更新</strong></p>
<p>自 2026 年 12 月 3 日起，……</p>
```

变体：

- 有些站点用 `<h2>` 作为单条政策标题（例如 CA 的 2024 年区域）；
- 有些标题是独立的 `<strong>`，不包在 `<p>` 里；
- 正文可能包含 `<ul>`、`<table>`、`<a>`、`<br>`；
- 年份标题可能是 `2026 年计划政策变更`，英文 locale 可能是 `2026 Program Policies`。

解析器用一个小型 DOM 树按块遍历：

1. `<h2>YYYY 年计划政策变更</h2>` 开新一年；
2. 以 `<strong>` 开头的短段落、独立 `<strong>`、或非年份 `<h2>` 视为条目标题；
3. 其后的段落、列表、表格归入该条；
4. 以“下面/以下/The following”开头的段落视为导语，跳过；
5. 以“注意：/Note:”开头的短段落不会被误判为标题。

## 生效日期

页面没有统一的发布日期字段。脚本从条目标题+正文提取 `effectiveDate`：

| 句式 | 示例 | 结果 |
|---|---|---|
| 自/从/于 + 完整日期 + 起/生效 | 自 2026 年 12 月 3 日起 | `2026-12-03` |
| 完整日期 + 生效/实施/适用 | 该政策于 2026 年 11 月 2 日生效 | `2026-11-02` |
| 开头完整日期 | 2026 年 7 月 6 日，我们将更新…… | `2026-07-06` |
| 括号内月日 + 生效 | （9 月 30 日生效） | 年份取条目所在年 |
| 自 + 月日 + 起 | 自 4 月 30 日起 | 年份取条目所在年 |

如果正文有多个日期，优先取“自/从/于……起/生效”的那个；没有匹配则退回第一个完整日期；仍没有就 `null`。提取值可能和官方意图不一致，**最终以原文为准**。

`publishedAt` 对 `sellercentral` 恒为 `null`。不要用 `effectiveDate` 或 `firstSeenAt` 冒充发布日期。

## 日期口径

| `--date-basis` | 逻辑 |
|---|---|
| `effective`（默认） | 按 `effectiveDate` 过滤；没有日期的条目在应用窗口时被排除，并在 `warnings` 里计数。要查未来生效的政策，把 `--to` 放到未来日期。 |
| `first-seen` | 按缓存里的 `firstSeenAt`/`updatedAt` 过滤；第一次运行没有基线，会提示。 |
| `all` | 不过滤，返回当前页面全部条目；不能和 `--days/--from/--to` 同时使用。 |

## 缓存

默认路径：

```text
~/.cache/amazon-policy-feed/sellercentral.json
```

结构：

```json
{
  "version": 1,
  "sites": {
    "US": {
      "pageVersion": 193,
      "fetchedAt": "2026-12-04T08:56:00+00:00",
      "entries": {
        "US-2026-85260f51bf5c": {
          "firstSeenAt": "2026-12-04T08:56:00+00:00",
          "updatedAt": "2026-12-04T08:56:00+00:00",
          "bodyHash": "…"
        }
      }
    }
  }
}
```

- `firstSeenAt`：第一次在页面看到该 `id`；
- `updatedAt`：最近一次检测到正文 hash 变化；
- `isNew`：缓存已存在、但该 `id` 首次出现；
- `pageVersion` 仅作参考，不参与日期判断。

缓存写入失败（只读目录、权限问题）不会让命令失败，只会加一条 `warnings`。`--no-cache` 关闭读写；此时 `--date-basis first-seen` 会报错。

## 限制

- 这是“计划政策变更”页，不是全部帮助文档；具体政策细节要打开链接。
- 页面可能按站点裁剪内容，某些条目只出现在部分站点。
- 页面结构变化会导致 `sellercentral_parse_failed`；不要静默返回空。
- 不要高频请求；一个站点一次运行只请求一次，批量站点用缓存。
- 不是法律意见，也不代表账号后台通知。
