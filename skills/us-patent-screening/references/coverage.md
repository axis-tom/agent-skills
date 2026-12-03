# 数据覆盖与更新

## 当前快照

| 项 | 值 |
|---|---|
| 文件 | `data/patents_us.json` |
| 来源 | Google Patents 公开专利页面（XHR 搜索结果快照） |
| 司法辖区 | US |
| 生成日期 | 2026-12-03 |
| 记录数 | 212 |
| Utility | 153 |
| Design | 59 |
| 字段 | 专利号、类型、标题、权利人、发明人、申请/授权/公开日期、摘要/权利要求片段、图片、PDF、Google Patents URL |

## 快照查询

| 查询 | 类型 | 页数 |
|---|---|---|
| `wireless earbuds` | 全部 | 3 |
| `earbud charging case` | 全部 | 3 |
| `noise cancelling earphone` | 全部 | 3 |
| `in-ear headphone` | 全部 | 3 |
| `bone conduction earphone` | 全部 | 2 |
| `earphone ear tip` | 全部 | 2 |
| `earbud` | DESIGN | 2 |
| `earphone` | DESIGN | 2 |
| `headphone` | DESIGN | 2 |

每页 10 条，按 Google Patents 默认相关性返回；不同查询之间按公开号去重。

## 覆盖边界

- **不是全量**：212 条只是耳机/充电盒相关查询的前几页，不是 USPTO 全库。
- **不是实时**：快照生成后，专利授权、失效、转让、复审、无效等状态可能变化。
- **不是全球**：只包含 US 公开号；没有 CN/EP/JP/KR/WIPO/PCT。
- **不是权利要求全文**：`snippet` 是 Google Patents 返回的摘要/权利要求片段，不是完整 claims。
- **不是图像检索**：外观专利只给图片 URL，不做视觉相似度计算。
- **同义词有限**：没有词干化/同义词扩展；`earbud` / `earphone` / `headphone` 可能互相漏检。

## 更新方法

### 方式一：重新生成 Google Patents 快照

在浏览器打开任意 Google Patents 页面，用同源 `fetch` 调用：

```text
/xhr/query?url=<urlencoded q=...&country=US[&type=DESIGN][&page=N]>&exp=
```

把返回的 `results.cluster[0].result[].patent` 转成快照记录，保留：

```json
{
  "patentNumber": "US10750268B2",
  "type": "utility",
  "title": "...",
  "assignee": "...",
  "inventor": "...",
  "filingDate": "2018-06-29",
  "grantDate": "2020-08-18",
  "priorityDate": "...",
  "publicationDate": "...",
  "snippet": "...",
  "figures": ["https://patentimages.storage.googleapis.com/..."],
  "pdfUrl": "https://patentimages.storage.googleapis.com/...",
  "url": "https://patents.google.com/patent/US10750268B2/en",
  "sourceQuery": "wireless earbuds"
}
```

外层结构：

```json
{
  "meta": {
    "source": "Google Patents XHR snapshot",
    "jurisdiction": "US",
    "generated_at": "2026-12-03T...",
    "queries": [],
    "fetched": [],
    "records": 212,
    "design": 59,
    "utility": 153,
    "note": "Candidate screening only..."
  },
  "patents": []
}
```

更新后同步修改 `SKILL.md` 和本文件的快照日期/记录数。

### 方式二：接官方或商业 API

- **USPTO PatentsView Search API**：免费 API key，适合做实时全文/权利人/CPC 检索；需要把返回字段映射成上面的快照结构。
- **USPTO Open Data Portal**：官方数据，适合做批量同步。
- **EPO OPS / 商业专利数据库**：覆盖全球，但需要授权和配额评估。

接实时 API 时，不要静默回退到旧快照；要么明确标注 `source=live`，要么明确报错。

## 覆盖度输出

每次检索都会返回：

```json
"coverage": {
  "source": "Google Patents XHR snapshot",
  "snapshotDate": "2026-12-03",
  "jurisdiction": "US",
  "records": 212,
  "designRecords": 59,
  "utilityRecords": 153,
  "note": "Small keyword snapshot, not an exhaustive patent search."
}
```

展示结果时必须带上 `snapshotDate` 和 `records`，避免把局部快照当成全量检索。
