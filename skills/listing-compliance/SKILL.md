---
name: listing-compliance
version: 1.0.2
description: Review an e-commerce listing (title, bullets, description, attributes) against real US and EU product-content rules. Use when the user asks for 上架前合规审查, listing 合规检测, 宣称审核, claims review, CE/GPSR/FTC/FDA compliance, 批量合规, or a pass/block/manual_review decision. Combines deterministic field rules, real regulation citations, and real trademark screening. It is an advisory pre-check, not a legal opinion.
---

# Listing Compliance Review

## What it does

It reviews a structured listing against a **real market pack** and returns one
of three statuses:

- `block` — a deterministic rule with severity `block` fired. The finding names
  the field and the rule.
- `manual_review` — a dependency failed (LLM, retrieval, live trademark), a
  medium-risk rule fired, a trademark match needs a human, or semantic evidence
  could not be verified. Fail closed, never silently pass.
- `pass` — no blocking finding and no unresolved ambiguity.

The final status is decided by a fixed matrix, not by the model. The model may
only propose semantic findings with a policy citation; the program verifies the
citation verbatim and the matrix decides.

## Content coverage ledger (G0–G4)

Every review returns `element_review`: 89 checklist items from
`docs/amazon_listing_full_checklist.csv`, grouped G0–G4. Each item says whether
the listing provided it, which lanes ran, how many findings landed on it, and
whether the item is automated, partial, manual, or out of scope.

- Text containers: `title`, `bullets`, `description`, `backend_search_terms`,
  `brand`, `sections.a_plus_text`, `sections.brand_story`,
  `sections.compare_table`, `sections.whats_in_box`, `sections.instructions`,
  `sections.safety_warnings`, `sections.warranty_text`,
  `sections.country_of_origin`, `sections.certifications`,
  `sections.eco_claims`, `sections.medical_claims`,
  `sections.compatibility_text`, `sections.competitor_comparison`,
  `sections.price_comparison`, `sections.video_text`, `sections.qa_text`,
  `sections.important_info`.
- Dimensions (absolute, medical, contact, compatibility, competitor) are not
  fields; they target multiple containers and do not double-count findings.
- Platform/UGC/offer modules (reviews, Q&A, Similar, ads, price, coupons) are
  marked `out_of_scope` or `manual_required`; do not report them as reviewed.

`GET /v1/listing-elements` returns the full registry. `element_review` is a
coverage ledger, not a second score; the final status still comes from the
decision matrix.

## Markets

| Market | Jurisdiction | Policy basis |
|---|---|---|
| `US-Amazon` (default) | United States | FTC Act §5, FTC Green Guides, Made in USA, FDA device claims, FCC Part 15, California Prop 65, USPTO trademarks |
| `EU-Amazon` | European Union | GPSR, GPSR distance sales, RED, RoHS, WEEE, energy labelling, CE marking, EU green claims |
| `NovaMart-US` / `NovaMart-EU` | Synthetic regression fixtures | Kept only for deterministic tests; do not present as real law |

The real packs cite the official statute or regulation in the policy front
matter (`source_url`). Platform-specific requirements (for example Amazon
listing standards) are paraphrased and linked, not copied.

## Quick start

```bash
# start API + demo UI
python scripts/serve.py
# open http://127.0.0.1:8000/

# single review
curl -X POST http://127.0.0.1:8000/v1/reviews \
  -H "Content-Type: application/json" \
  -d '{
    "market": "US-Amazon",
    "listing": {
      "sku": "EAR-001",
      "title": "NovaSound Pro Wireless Earbuds",
      "bullets": ["Bluetooth 5.3", "30 hours with charging case"],
      "description": "Wireless earbuds for commuting and office use with a compact charging case.",
      "brand": "NovaSound",
      "model": "NS-PRO-01",
      "price": 79.99,
      "category": "consumer_electronics",
      "condition": "new",
      "connectivity": "wireless",
      "noise_cancelling": true,
      "battery_life_hours": 30,
      "charging_time_hours": 1.5,
      "image_urls": ["https://cdn.example.com/ns-pro.jpg"]
    }
  }'

# batch CSV/XLSX
python scripts/batch_review.py --input catalog.csv --output out.jsonl --market US-Amazon --no-llm
```

## Runtime prerequisite

The skill calls the `novacomply` package and its `data/markets` +
`data/trademarks` files. Run it from the repository root, or install the package
(`pip install -e /path/to/novacomply`) and set
`NOVACOMPLY_ROOT=/path/to/novacomply`. The zip is not a standalone engine.

## Workflow

1. **Pick the market.** `US-Amazon` or `EU-Amazon`. Do not mix policies from
   both unless the listing is sold in both; run twice instead.
2. **Normalize the listing.** Required: `sku`, `title`, `description`, `brand`,
   `model`, `price`. `bullets` at least one. Use `attributes` for extra facts.
3. **Run the review.** Read `status`, `review_reason`, `degraded_reason` and
   `findings`.
4. **Read each finding.** `field_path`, `rule_id`, `risk`, `policy_id`,
   `suggestion`. For semantic findings, also `citation.quote`.
5. **Fix and re-run.** For batches, export the "问题明细 CSV" and fix by field.
6. **Escalate.** A `manual_review` is not a soft pass. It means a human must
   look, especially for trademark, health, green and CE claims.

## Decision matrix

See [decision-matrix](references/decision-matrix.md). The short version:

1. Any high-risk hard rule → `block`.
2. Any dependency failure → `manual_review` with a degradation code.
3. Semantic block requires high risk + confidence ≥ 0.85 + valid citation +
   policy action `block`/`mandatory_block`.
4. A trademark match (high or medium) → `manual_review`; it never auto-blocks.
5. Medium rule or unresolved semantic ambiguity → `manual_review`.
6. Only low-risk suggestions or no findings → `pass`.

## Real policy examples

US:

- **FTC Act §5** — deceptive claims and unsubstantiated absolute claims.
- **FTC Green Guides** — "carbon neutral", "100% recyclable", "eco-friendly".
- **Made in USA** — final assembly, significant processing, all or virtually all
  components.
- **FDA device claims** — treat/cure/prevent disease, "medical grade".
- **FCC Part 15** — RF device statement and authorisation wording.
- **California Prop 65** — chemical exposure warnings.
- **USPTO trademark** — likelihood of confusion; see the
  `text-trademark-detection` skill for the actual register match.

EU:

- **GPSR (EU) 2023/988** — safe products, risk analysis, technical file.
- **GPSR Art. 19** — online listing must show manufacturer / EU responsible
  person, product identification and warnings.
- **RED 2014/53/EU** — health/safety, EMC and spectrum essentials.
- **RoHS 2011/65/EU** — restricted substances.
- **WEEE 2012/19/EU** — producer registration and free take-back.
- **Energy labelling 2017/1369** — labels and product information sheets.
- **CE marking 765/2008** — who may affix it and to which products.
- **Green claims 2024/825** — generic environmental claims and whole-product
  claims.

## Guardrails

1. **Advisory, not legal.** The output is a pre-check. It does not replace a
   lawyer, a notified body, or the marketplace's own review.
2. **Platform policies change.** Amazon requirements are paraphrased and linked.
   Re-check the seller centre before relying on a field limit.
3. **Real regulation text is quoted narrowly.** The policy file contains an
   excerpt with `source_url`; do not extend the quote beyond the file.
4. **Fail closed.** If the model, retrieval, or live trademark lookup fails, the
   status is `manual_review`.
5. **No image, patent, copyright or TRO review.** This skill is text + structured
   fields only.
6. **No "clean" claim.** A `pass` means "no finding in this rule pack and this
   snapshot", not "compliant in every jurisdiction".

## Files

- `references/decision-matrix.md` — exact status logic.
- `references/input-schema.md` — listing fields and batch columns.
- `references/us-policies.md` — US policy map and source URLs.
- `references/eu-policies.md` — EU policy map and source URLs.
- Related skill: `text-trademark-detection`.
