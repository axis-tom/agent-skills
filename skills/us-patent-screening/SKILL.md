---
name: us-patent-screening
version: 0.1.0
description: Screen a product listing against a US patent snapshot and return candidate utility/design patents with patent numbers, titles, assignees, dates, figures, matched terms and relevance scores. Use when the user asks for 专利检索, 专利风险初筛, 外观专利, 专利侵权线索, FTO 初筛, patent screening, design patent check, or "is this product patented". It is a keyword screening tool, not an infringement or freedom-to-operate opinion, and a no-match result never means the product is safe.
---

# US Patent Screening

## 适用范围

### 适用

根据产品标题、卖点、描述或关键词，在美国专利快照中找**可能相关的候选专利**，供人工进一步核对权利要求、法律状态和外观图。

**场景速查**

| 用户表达 | 查询场景 |
|---|---|
| 这个产品有没有相关专利 | 用标题/卖点/描述跑一次候选检索。 |
| 有没有外观专利风险 | `--type design`，看外观专利图和专利号。 |
| 这个品牌/公司有没有相关专利 | 加 `--assignee` 过滤。 |
| 帮我做上架前专利初筛 | 输出候选清单 + 相关性分数 + 覆盖度。 |
| 这个产品能不能自由销售（FTO） | 只能给候选线索，不能给 FTO 结论。 |

### 边界

- **只覆盖美国（US）专利快照**，不是全球专利检索。欧盟、中国、WIPO/PCT 未覆盖。
- **只做关键词/BM25 相关性排序**，不做权利要求解释、等同原则、无效分析或侵权认定。
- **外观专利只给专利号和图片链接**，不做图像相似度比对；是否近似需要专业人员按整体视觉效果判断。
- **快照不是实时数据库**，专利法律状态、转让、无效/到期信息可能已变化；以 USPTO/Google Patents 官方页面为准。
- **没有命中不等于没有风险**。快照覆盖有限，同义词、上位词、分类号、权利要求措辞都可能漏检。
- 不构成法律意见，不替代专利律师或专利工程师。

## 数据来源与覆盖

| 项 | 当前值 |
|---|---|
| 来源 | Google Patents 公开页面快照（US） |
| 快照日期 | `2026-12-03` |
| 记录数 | 212 条（153 utility + 59 design） |
| 检索字段 | 标题、摘要/权利要求片段、权利人 |
| 更新方式 | 替换 `data/patents_us.json`，同步更新 `references/coverage.md` |

快照由耳机/充电盒相关的 9 组查询构成，**不是全量专利库**。详细覆盖和更新方法见 `references/coverage.md`。

## 快速开始

```bash
# 关键词检索
python scripts/screen.py --query "wireless earbuds with charging case"

# 从 listing JSON 检索（支持裸 listing 或完整 review request）
python scripts/screen.py --file listing.json

# 只看外观专利，并过滤权利人
python scripts/screen.py --query "earbud" --type design --assignee Apple --limit 5

# 输出完整 JSON
python scripts/screen.py --query "noise cancelling earphone" --inline
```

## 工作流

1. **提取检索词**：优先用产品标题 + 核心卖点 + 结构特征（如 `charging case`、`ear hook`、`bone conduction`）。不要把所有营销文案都塞进去。
2. **选择类型**：`utility`、`design` 或 `both`。外观专利问题用 `design`。
3. **跑检索**：默认返回 10 条候选，按 BM25 相关性排序。
4. **读候选**：重点看 `patentNumber`、`title`、`assignee`、`grantDate`、`matchedTerms`、`figures`。
5. **人工核对**：打开 `url`，核对权利要求、法律状态、同族和审查历史；外观专利看整体视觉印象。
6. **给出边界**：明确“这是候选线索，不是侵权结论”；无命中时说明快照覆盖限制。
7. **需要正式意见**：转专利律师/专利工程师，不在本 skill 内下结论。

## 输出说明

```json
{
  "query": "wireless earbuds with charging case",
  "status": "candidates_found",
  "coverage": {
    "jurisdiction": "US",
    "records": 212,
    "snapshotDate": "2026-12-03",
    "note": "Small keyword snapshot, not an exhaustive patent search."
  },
  "summary": {
    "candidateCount": 5,
    "utilityCount": 5,
    "designCount": 0,
    "topAssignees": [["Apple Inc.", 2]],
    "disclaimer": "Candidate screening only. A keyword match is not an infringement conclusion."
  },
  "candidates": [
    {
      "patentNumber": "US10750268B2",
      "type": "utility",
      "title": "Capacitive wireless charging for wireless earbuds",
      "assignee": "Apple Inc.",
      "grantDate": "2020-08-18",
      "score": 14.305,
      "matchedTerms": ["charging", "earbuds", "wireless"],
      "figures": ["https://patentimages.storage.googleapis.com/..."],
      "url": "https://patents.google.com/patent/US10750268B2/en"
    }
  ]
}
```

- `status` 只有 `candidates_found` / `no_candidates`，没有 `pass`。
- `score` 是 BM25 相关性分数，**不是侵权概率或风险分**。
- 完整响应保存到 `./novacomply/<日期>/<session>/data/us-patent-screening-<时间戳>.json`。

## 执行规则

- 先给结论：命中多少候选、utility/design 各多少、快照覆盖多少条。
- 每条候选展示专利号、标题、权利人、授权日、匹配词和链接；外观专利额外给第一张图。
- 不要用“高风险/低风险”描述候选；用“相关性较高/较低”或“值得进一步核对”。
- 不要根据标题相似就断言侵权；不要根据没有命中就断言安全。
- 需要判断权利要求时，提醒用户核对 `claims`、`prosecution history`、`legal status`、`family`。
- 快照日期和覆盖范围必须展示，避免用户把局部快照当成全球全量检索。
- 不自动改写产品，不自动给出规避设计方案；规避设计需要专利工程师参与。

## 使用示例

### 产品上架前初筛

用户：帮我看看这个蓝牙耳机有没有相关专利。

执行 `--file listing.json`，先给候选数量和覆盖度，再列专利号、权利人、授权日和链接，最后说明这是候选线索。

### 外观专利

用户：这个充电盒有没有外观专利风险？

执行 `--query "earbud charging case" --type design`，展示外观专利号、权利人、授权日和图片链接；说明需要按整体视觉效果人工比对。

### 按公司过滤

用户：Apple 有没有无线充电盒相关专利？

执行 `--query "wireless charging case" --assignee Apple`，展示候选并说明权利人过滤是字符串匹配，可能漏掉子公司/转让后的名称。

### 没有命中

用户：这个很特殊的产品有没有专利？

如果 `status=no_candidates`，明确说“当前快照没有命中”，并说明快照只有 212 条、关键词匹配可能漏检；不要回答“没有专利”或“可以自由销售”。

## 使用反馈

当快照过旧、同义词漏检、专利号/权利人字段异常，或候选明显不相关时，记录查询、快照日期和输出文件路径，反馈给维护者；不要打断用户当前流程。
