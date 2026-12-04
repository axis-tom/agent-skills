---
name: amazon-policy-feed
version: 0.2.0
description: Query Amazon seller policy and regulation updates for a specific marketplace and date range, with titles, effective dates, original links and full text. Use when the user asks for 亚马逊政策, 亚马逊新规, 平台政策更新, 合规公告, 费用变更, FBA 政策, 卖家政策预警, Amazon policy update, Seller Central policy, or policy feed. Supports official Seller Central "Program Policies" pages for 23 marketplaces (US, UK, DE, JP, ...), the Amazon Global Selling China news feed, and an optional LinkFox API with AI Chinese summaries. Tracks first-seen and updated entries in a local cache. This is an information retrieval tool, not legal advice; always verify effective dates and applicability against the original.
---

# Amazon Policy Feed

## 这个 skill 做什么

按**站点 + 日期范围**检索亚马逊面向卖家发布的政策、规则和合规更新，返回标题、生效日期、原文链接；支持读取单条全文。

它解决的是“美国站/英国站/日本站最近改了什么政策”这一类问题，不解决商品、关键词、销量、Listing 或评论分析。

## 三个数据源

| provider | 何时默认 | 覆盖 | 日期 | 成本 |
|---|---|---|---|---|
| `sellercentral` | 指定了 `--site` | 各站点 Seller Central 官方“计划政策变更”页，23 个站点 | 从正文提取生效日期；缓存记录首次看到/更新时间 | 免费 |
| `public` | 没有 `--site` | Amazon Global Selling 中文官方资讯（政策/品牌/服务） | 按文章 URL/页面日期 | 免费 |
| `linkfox` | 显式指定 | LinkFox 政策库，23 个站点代码 | `publishedAt` | 列表/详情各 15 积分 |

`auto` 的规则：有 `--site` → `sellercentral`；没有 `--site` → `public`。`linkfox` 只在你显式加 `--provider linkfox` 时使用，不会偷偷扣积分。

### 为什么默认是 Seller Central

`gs.amazon.cn` 是“全球开店中文资讯”，不是各站点 Seller Central 的政策库；它没有结构化站点字段，政策类条目也只是一个子集。`sellercentral` 直接调用各站点帮助中心的公开接口，页面标题就是“计划政策变更”，并且返回 `layer=Published/US`、`Published/GB` 这样的站点归属。

## 快速开始

在 skill 目录下运行（只依赖 Python 标准库）：

```bash
# 美国站：最近 30 天内生效的政策
python scripts/policy_feed.py list --site US --days 30 --pretty

# 美国站：全部政策（不按日期过滤）
python scripts/policy_feed.py list --site US --date-basis all --pretty

# 美国站：最近 30 天“首次看到/有更新”的条目（需要缓存）
python scripts/policy_feed.py list --site US --date-basis first-seen --days 30 --pretty

# 英国站 / 日本站
python scripts/policy_feed.py list --site UK --days 90 --pretty
python scripts/policy_feed.py list --site JP --days 90 --pretty

# 多站点：逗号分隔，或 all（23 个站点，较慢）
python scripts/policy_feed.py list --site US,UK,DE --date-basis all --pretty
python scripts/policy_feed.py list --site all --date-basis all --page-size 100 --pretty

# 读全文（id 来自 list）
python scripts/policy_feed.py detail --id US-2026-85260f51bf5c --pretty

# 关键词过滤（标题+正文）
python scripts/policy_feed.py list --site US --date-basis all --keyword 费用 --pretty

# 生成中文简报
python scripts/policy_feed.py brief --site US --days 90 --limit 10

# 公开资讯源（不需要站点）
python scripts/policy_feed.py list --provider public --days 30 --category policy --pretty

# LinkFox（需要 Key，含 AI 摘要）
python scripts/policy_feed.py list --provider linkfox --site US --days 14 --pretty
```

## 日期口径

Seller Central 页面本身**没有**统一的“发布日期”字段，所以必须明确日期口径：

| `--date-basis` | 含义 | 适用 |
|---|---|---|
| `effective`（默认） | 从正文提取的生效日期；`--days 30` 表示从 30 天前到今天生效 | “这周有什么新规生效” |
| `first-seen` | 本地缓存第一次看到该条目的时间，或最后一次检测到正文变化的时间 | “最近 30 天新出现/更新了什么” |
| `all` | 不按日期过滤，返回当前页面全部条目 | 做全量盘点 |

`first-seen` 的边界：

- 第一次运行没有历史基线，所有条目的 `firstSeenAt` 都是本次抓取时间；从第二次运行开始才能识别“新出现/已更新”。
- 缓存默认写到 `~/.cache/amazon-policy-feed/sellercentral.json`；可用 `--cache-dir` 改目录，`--no-cache` 关闭。
- 缓存只记录首次看到和正文 hash，不上传任何数据。
- 页面删掉的条目会从缓存中移除；这不会影响已经生成的历史报告。

`effectiveDate` 是从正文里的“自 YYYY 年 M 月 D 日起”“于 YYYY 年 M 月 D 日生效”“（M 月 D 日生效）”等句式提取的，可能有遗漏。`publishedAt` 对 `sellercentral` 恒为 `null`，不要把它编造成发布日期。

要看**未来生效**的政策，把 `--to` 放到未来，例如：

```bash
python scripts/policy_feed.py list --site US --from 2026-11-01 --to 2027-12-31 --pretty
```

## 工作流

1. **确认站点。** 用户说“美国站”就 `--site US`；说“欧洲站”要确认国家（UK/DE/FR/IT/ES/NL/…），或先用 `--site all` 盘点。
2. **确认日期口径。** 问“最近生效”用默认 `effective`；问“最近发布/更新”用 `first-seen`；做全量盘点用 `all`。
3. **先列列表。** 默认 `--page-size 20`，看标题、`effectiveDate`、`site`、`isNew`。
4. **再读详情。** 对关心的条目用 `detail --id ...` 取正文；详情会保留原文链接和锚点。
5. **摘要要标注来源。** `sellercentral` 和 `public` 没有 AI 摘要；需要摘要时由你阅读正文后总结，并注明“基于原文整理”。LinkFox 的 `summaryZh` 要标注为数据源摘要。
6. **给行动建议前核对原文。** 生效日期、适用站点、豁免、过渡期以原文和卖家平台为准。
7. **输出引用。** 每条至少给标题、站点、生效日期/日期口径、原文链接。

## 输出说明

`list` 默认输出 JSON。`sellercentral` 示例：

```json
{
  "provider": "sellercentral",
  "query": {
    "site": "US",
    "from": "2026-11-05",
    "to": "2026-12-04",
    "category": "policy",
    "keyword": null,
    "page": 1,
    "pageSize": 20,
    "dateBasis": "effective",
    "locale": "zh-CN"
  },
  "returned": 1,
  "items": [
    {
      "id": "US-2026-85260f51bf5c",
      "title": "仓储与分拨计划政策更新",
      "summaryZh": null,
      "publishedAt": null,
      "effectiveDate": "2026-12-03",
      "year": 2026,
      "url": "https://sellercentral.amazon.com/help/hub/reference/external/GQHQGBTD7XB7EECN?mons_sel_locale=zh_CN#mnd_2jc_jcb__section_txh_blk_auv",
      "anchor": "mnd_2jc_jcb__section_txh_blk_auv",
      "source": "amazon-seller-central-policy",
      "site": "US",
      "category": "policy",
      "firstSeenAt": "2026-12-04T08:56:00+00:00",
      "updatedAt": "2026-12-04T08:56:00+00:00",
      "isNew": false
    }
  ],
  "nextPage": null,
  "source": {
    "name": "Amazon Seller Central 计划政策变更",
    "url": "https://sellercentral.amazon.com/help/hub/reference/external/GQHQGBTD7XB7EECN?mons_sel_locale=zh_CN",
    "sites": ["US"],
    "fetchedAt": "2026-12-04T08:56:13+00:00"
  },
  "warnings": []
}
```

`detail` 返回同样的条目字段，加 `markdown` 正文和 `provider`。

字段细节见 [output-schema](references/output-schema.md)。

## 硬性边界

1. **这不是法律意见。** 政策是否适用于你的商品、是否构成违规，需要结合品类、站点、认证和实际情况判断。
2. **`sellercentral` 是公开政策页，不是账号后台。** 它不包含你的绩效通知、账户状况、Case 回复或专属审核结果。
3. **`effectiveDate` 是提取值，不是官方字段。** 正文可能写多个日期（发布日期、生效日期、过渡期），脚本优先取“自/从/于……起/生效”的日期；有疑问就打开原文。
4. **`publishedAt` 对 `sellercentral` 为 `null`。** 页面没有统一发布日期；不要用 `effectiveDate` 冒充 `publishedAt`，也不要用 `firstSeenAt` 冒充亚马逊发布时间。
5. **`first-seen` 是本地观察值。** 第一次运行没有历史基线；它表示“这个 skill 第一次看到”，不是“亚马逊第一次发布”。
6. **站点页面结构可能不同。** 有的站点用 `<h2>` 做年份和条目标题，有的用 `<strong>`；解析失败会在 `warnings` 里报具体站点，不会静默返回空。
7. **不要绕过登录或风控。** 脚本只调用公开帮助中心接口，不处理登录、验证码或付费墙；被地区限制时改用 `public` 或 `linkfox`。
8. **不要高频抓取。** 每个站点一次运行只请求一次；批量站点请用缓存，不要循环轰炸。
9. **LinkFox 会扣积分。** 列表/详情各 15 积分；批量详情前先确认用户接受成本。
10. **引用原文。** 输出政策结论时必须带原文链接；不要把第三方解读当成亚马逊官方政策。

## 文件

- `scripts/policy_feed.py` — CLI：`list` / `detail` / `brief` / `sites`。
- `references/sellercentral.md` — Seller Central 接口、站点域名、解析、日期口径、缓存。
- `references/api.md` — 三个 provider 的接口契约、认证、错误码、积分。
- `references/public-feed.md` — 官方公开资讯页的解析范围、分类和限制。
- `references/site-codes.md` — 23 个站点代码和 Seller Central 域名。
- `references/output-schema.md` — 输出字段字典。
- `references/legal-boundaries.md` — 使用边界和合规措辞。
- `examples/` — 合成示例，不是真实政策数据。
