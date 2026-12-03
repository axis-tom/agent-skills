# 匹配与评分

## 输入

- `--query`：关键词或产品描述。
- `--file`：listing JSON；脚本拼接 `title + brand + model + bullets + description + attributes` 作为查询。
- `--type`：`utility` / `design` / `both`。
- `--assignee`：权利人子串过滤，大小写不敏感。
- `--limit`：最多返回条数，默认 10。
- `--min-score`：BM25 最低分，默认 0.1。

## 分词

- Unicode NFKC 归一化，转小写。
- 提取英文/数字 token，保留内部连字符（如 `in-ear`）。
- 去掉常见停用词（`the`、`with`、`device` 等）。
- **不做词干化**：`earbud` 与 `earbuds` 会被视为不同 token；`earphone` 与 `earbud` 不会自动等同。

## BM25

- 对每条专利构造文档：`title + title + snippet + assignee`（标题重复一次，提高标题匹配权重）。
- 参数：`k1=1.4`，`b=0.75`。
- 查询词逐个计算 IDF 和词频饱和，求和排序。
- `matchedTerms` 是查询词与文档 token 的交集，用于解释“为什么命中”。

## 分数的含义

- `score` 是**相关性分数**，只用于排序。
- 它不是侵权概率、不是风险分、不是法律结论。
- 不同查询、不同快照之间分数不可直接比较。
- 分数高只表示“关键词/片段更相关”，仍需核对权利要求和法律状态。

## 已知漏检

- 同义词：`earbud` / `earphone` / `headphone` / `in-ear` 可能互相漏检。
- 上位词/下位词：`audio device`、`wearable` 等宽泛表述。
- 权利要求措辞与营销文案差异大。
- 没有 CPC/分类号过滤；没有专利家族合并。
- 外观专利的图像相似度未计算。

## 改进方向

1. 加同义词表和简单词干化。
2. 引入 CPC/IPC 分类过滤（如 `H04R`）。
3. 接 PatentsView 实时检索，补全 claims、法律状态、同族。
4. 对外观专利加感知哈希/视觉嵌入，仅做候选排序，不做侵权判断。
5. 给 `score` 做校准，输出“相关性等级”而不是伪概率。
