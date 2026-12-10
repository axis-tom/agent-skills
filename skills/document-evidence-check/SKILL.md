---
name: document-evidence-check
version: 0.1.0
description: Screen seller documents and certificates for e-commerce compliance. Use when the user asks for 文件核验, 证书核验, 证据清单, CPC, GCC, FCC SDoC/FCC ID, SDS, UN38.3, DoC, 品牌授权, UFLPA, or "这份证书够不够". Checks type, issuer role, validity, model/site scope and listing consistency, and returns missing / registered_unverified / verified / failed / expired. Also generates clearly watermarked synthetic document fixtures for testing. Formal verification only, not authenticity or legal advice.
---

# Document Evidence Check

## What it answers

> 这份文件在形式上是否满足当前 SKU 的要求？

It does **not** answer:

- 这份证书是不是真的；
- 发证机构有没有资质；
- 产品是否已经合规；
- 平台会不会批准。

## Five gates

A document is checked against:

1. **类型**：是不是这个品类/触发条件要求的文件；
2. **出具方**：出具方角色是否合格（制造商/进口商/美国责任方/认可实验室/TCB/权利人…）；
3. **有效期**：签发日期、过期日期、最大年龄、版本；
4. **覆盖范围**：型号、站点；
5. **内容一致**：品牌/型号/listing 信息、必需章节。

## Statuses

| 状态 | 含义 |
|---|---|
| `missing` | 没有登记这份文件 |
| `registered_unverified` | 已登记，但存在告警/无法确认项 |
| `verified` | 五关形式核验通过（不代表真伪/法律合规） |
| `failed` | 类型、范围、内容或必填项不通过 |
| `expired` | 已过期或超过最大年龄 |

## Commands

```bash
# 需要哪些文件
python skills/document-evidence-check/scripts/check.py \
  --sku data/schemas/standard_sku.hybrid.example.json --requirements --pretty

# 核验
python skills/document-evidence-check/scripts/check.py \
  --sku data/schemas/standard_sku.hybrid.example.json --verify --pretty

# 生成合成测试文件（带水印，不可提交平台）
python skills/document-evidence-check/scripts/check.py \
  --sku data/schemas/standard_sku.hybrid.example.json \
  --generate --out data/audit/synthetic_documents --variant mixed --pretty
```

## Workflow

1. 读取 Standard SKU（`data/schemas/standard_sku.schema.json`）。
2. 根据类目/属性/站点/品牌/原产地推导 required documents。
3. 对每份文件跑五关检查。
4. 输出 `missing / registered_unverified / verified / failed / expired`。
5. 缺失、失败、过期一律转人工；不得写成“合规”。

## Synthetic fixture generator

`--generate` 生成的是**测试夹具**，不是真实证书：

- 文件头部固定水印：`SYNTHETIC TEST FIXTURE — NOT A REAL CERTIFICATE — NOT VALID FOR PLATFORM SUBMISSION`
- 出具方：`SYNTHETIC TEST ISSUER (NOT A REAL ISSUER)`
- 编号：`SYNTH-...`
- 可生成 `pass / expired / wrong_model / unqualified_issuer / inconsistent / missing_sections / mixed`
- 输出 `.md` + `.json`，用于测试 verifier，不要上传平台。

## Runtime prerequisite

The skill calls the `novacomply` package and `data/documents/`. Run from the
repository root, or install the package (`pip install -e /path/to/novacomply`)
and set `NOVACOMPLY_ROOT=/path/to/novacomply`. The zip is a thin adapter, not a
standalone document engine.

## Boundaries

- 形式核验不等于真伪核验；发证机构资质、证书真伪、授权链仍需官方库/人工。
- 文件要求目录来自草稿讨论，法规和平台政策会变；使用前按最新原文核对。
- 不是法律意见；法律责任仍在卖家/进口商。
- 合成文件只用于测试，不得提交平台或用于任何真实申报。

## Files

- `scripts/check.py` — requirements / verify / generate CLI
- `references/document-requirements.md` — 文件要求目录
- `references/legal-boundaries.md` — 边界与时效
- `examples/standard_sku.json` — 示例 SKU
