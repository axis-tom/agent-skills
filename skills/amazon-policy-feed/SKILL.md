---
name: amazon-policy-feed
version: 0.1.0
description: Query Amazon seller policy and regulation news for a marketplace and date range, with paginated lists, AI Chinese summaries and full article text. Use when the user asks for 亚马逊政策, 亚马逊新规, 平台政策更新, 合规公告, 费用变更, FBA 政策, 卖家政策预警, Amazon policy update, seller announcement, or policy feed. Supports the official Amazon Global Selling China notice feed without a key and the LinkFox policy API with 23 site codes. This is an information retrieval tool, not legal advice; always link the original and verify before acting.
---

# Amazon Policy Feed

## 这个 skill 做什么

按**站点 + 时间范围**检索亚马逊面向卖家发布的政策、规则和合规资讯，返回标题、发布时间、原文链接；可选返回 AI 中文摘要和资讯全文。

它解决的是“最近亚马逊又改了什么规则”这一类问题，不解决商品、关键词、销量、Listing 或评论分析。

## 什么时候用

适用：

- 查亚马逊美国/欧洲/日本等站点最近的政策、合规公告、费用变更；
- 做周报/月报，汇总一段时间内的政策动态；
- 看到一条政策标题，想看中文摘要或原文全文；
- 上架前确认某类商品近期有没有新的合规要求；
- 追踪 FBA、配送、退货、产品安全、EPR、CE、锂电池等政策变化。

不适用：

- 查某个 ASIN 的销量、关键词、评论或竞品数据；
- 优化 Listing、广告或选品；
- 卖家账号里的专属通知、绩效警告、Case 回复（需要登录卖家平台）；
- 专利、商标检索（用 `us-patent-screening` / `text-trademark-detection`）；
- 给出“是否合法/是否一定被下架”的法律结论。

## 两个数据源

| provider | 是否需要 Key | 覆盖 | 特色 | 成本 |
|---|---|---|---|---|
| `public`（默认） | 否 | Amazon Global Selling 中文官方资讯（政策/品牌/服务） | 官方原文、可抓全文 | 免费 |
| `linkfox` | 是，`LINKFOXAGENT_API_KEY` | LinkFox 政策库，23 个站点代码 | 站点筛选 + AI 中文摘要 + 全文 | 列表 15 积分/次，详情 15 积分/次 |

`public` 是**亚马逊官方中文资讯页**的公开列表，不是卖家平台后台通知；它的政策条目更新频率取决于官方发布节奏，可能少于 LinkFox 的站点级政策库。需要“美国站/日本站最新政策”这种精确站点筛选时，用 `linkfox`。

## 快速开始

在 skill 目录下运行（只依赖 Python 标准库）：

```bash
# 最近 30 天的亚马逊政策资讯（免费，官方公开源）
python scripts/policy_feed.py list --days 30 --category policy --pretty

# 美国站最近 14 天（需要 LinkFox Key，含 AI 中文摘要）
python scripts/policy_feed.py list --provider linkfox --site US --days 14 --pretty

# 指定日期区间
python scripts/policy_feed.py list --from 2026-10-01 --to 2026-11-30 --page 1 --page-size 20

# 关键词过滤（标题/摘要）
python scripts/policy_feed.py list --days 90 --keyword 锂电池 --pretty

# 看某条资讯全文（public 用列表返回的 id）
python scripts/policy_feed.py detail --id news-notices-260805 --pretty

# 看 LinkFox 某条资讯全文
python scripts/policy_feed.py detail --provider linkfox --id <32位id> --pretty

# 生成中文简报（Markdown）
python scripts/policy_feed.py brief --days 30 --category policy --limit 10

# 查看站点代码
python scripts/policy_feed.py sites
```

设置 Key：

```bash
# macOS / Linux
export LINKFOXAGENT_API_KEY="your-key"

# Windows PowerShell
$env:LINKFOXAGENT_API_KEY = "your-key"
```

Key 在 <https://skill.linkfox.com/linkfoxskills/guide.htm> 创建。**不要**把 Key 写进 SKILL.md、脚本或仓库。

## 工作流

1. **确认范围。** 问清楚站点（US/EU 主要国家/JP…）、时间范围、是不是只要政策类。用户没说时间时默认最近 30 天。
2. **选 provider。**
   - 只要免费、看官方中文原文 → `public`（默认）；
   - 要站点精确筛选、AI 中文摘要、较全的站点政策 → `linkfox`（确认有 Key 和积分）；
   - `auto` 只在“指定了 `--site` 且环境里有 Key”时选 `linkfox`，否则回退 `public` 并给出 warning。
3. **先列列表。** 用 `list`，默认 `--category policy`。先看标题和日期，不要一上来抓全文。
4. **再读详情。** 对用户关心的条目用 `detail` 取全文。`public` 的 `id` 就是 URL 里的 `news-notices-YYMMDD` / `news-notics-YYMMDD`；`linkfox` 的 `id` 是列表返回的 32 位字符串。
5. **摘要要标注来源。** LinkFox 的 `summaryZh` 是数据源生成的 AI 摘要；`public` 没有摘要，需要摘要时由你阅读全文后总结，并注明“基于原文整理”。
6. **给行动建议前先核对原文。** 政策生效日期、适用站点、豁免条件以原文和卖家平台帮助页为准。
7. **输出引用。** 每条至少给标题、发布日期、原文链接；不要让用户只能看到一段没有出处的转述。

## 常用查询配方

```bash
# 本周政策周报（先列表，再按需读 3-5 条详情）
python scripts/policy_feed.py list --days 7 --category policy --page-size 50 --pretty

# 费用/FBA 变化
python scripts/policy_feed.py list --days 180 --keyword FBA --pretty
python scripts/policy_feed.py list --days 180 --keyword 费用 --pretty

# 欧洲合规（锂电池、EPR、CE、GPSR 等）
python scripts/policy_feed.py list --days 180 --keyword 欧洲 --pretty
python scripts/policy_feed.py list --days 180 --keyword 电池 --pretty

# 美国站政策（LinkFox）
python scripts/policy_feed.py list --provider linkfox --site US --days 60 --page-size 50 --pretty
```

## 输出说明

`list` 默认输出 JSON：

```json
{
  "provider": "public",
  "query": {
    "site": null,
    "from": "2026-11-01",
    "to": "2026-11-30",
    "category": "policy",
    "keyword": null,
    "page": 1,
    "pageSize": 20
  },
  "returned": 1,
  "items": [
    {
      "id": "news-notics-261112",
      "title": "亚马逊新规解读：2027低库存水平费用怎么算？3个例子讲清楚",
      "summaryZh": null,
      "publishedAt": "2026-11-12",
      "url": "https://globalselling.amazon.com/news/news-notics-261112",
      "source": "amazon-global-selling",
      "site": null,
      "category": "policy"
    }
  ],
  "nextPage": null,
  "source": {
    "name": "Amazon Global Selling 官方资讯",
    "url": "https://gs.amazon.cn/news/summary.html",
    "fetchedAt": "2026-12-03T12:00:00+00:00"
  },
  "warnings": []
}
```

`detail` 返回：

```json
{
  "provider": "public",
  "id": "news-notices-260805",
  "title": "亚马逊欧洲站锂电池新规：9月30日，未通过TIC认证的商品将下架",
  "summaryZh": null,
  "publishedAt": "2026-08-05",
  "url": "https://gs.amazon.cn/news/news-notices-260805",
  "markdown": "……原文正文……",
  "source": "amazon-global-selling"
}
```

字段细节见 [output-schema](references/output-schema.md)。

## 硬性边界

1. **这不是法律意见。** 政策是否适用于你的商品、是否构成违规，需要结合品类、站点、认证和实际情况判断。
2. **AI 摘要可能漏掉条件。** LinkFox 的 `summaryZh` 只用于快速筛选；生效日期、豁免、过渡期以原文为准。
3. **`public` 不是站点级政策库。** 它是亚马逊全球开店中文资讯，标题可能同时涉及多个站点；不要把它说成“美国站后台通知”。
4. **`public` 的政策条目可能不全。** 官方页面以品牌/服务类资讯为主，政策类条目是其中一个子集；需要完整站点政策时用 `linkfox`。
5. **分页不要造假总数。** LinkFox 的 `total` 是“本次返回条数”，不是全库总数；`nextPage` 只是按“返回条数 == pageSize”推断的提示。`linkfox` 的 `--keyword` 只过滤本页结果，不会让 API 跨页搜索。
6. **不要编造发布日期、生效日期或政策编号。** 列表没有的字段就留空，让用户去原文确认。`public` 的列表日期来自 URL 的 `YYMMDD`，详情日期来自文章页显示；两者不一致时以详情/原文为准，输出会在 `warnings` 提示。
7. **不要绕过付费。** `linkfox` 每次调用都会消耗积分；批量抓详情前先确认用户接受成本。
8. **引用原文。** 输出政策结论时必须带原文链接；不要把第三方解读当成亚马逊官方政策。

## 文件

- `scripts/policy_feed.py` — CLI：`list` / `detail` / `brief` / `sites`。
- `references/api.md` — LinkFox 接口契约、认证、错误码、积分。
- `references/public-feed.md` — 官方公开资讯页的解析范围、分类和限制。
- `references/site-codes.md` — 23 个站点代码。
- `references/output-schema.md` — 输出字段字典。
- `references/legal-boundaries.md` — 使用边界和合规措辞。
- `examples/` — 合成示例，不是真实政策数据。
