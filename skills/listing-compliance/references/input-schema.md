# Input schema

## Single listing

```json
{
  "sku": "EAR-001",
  "title": "NovaSound Pro Wireless Earbuds",
  "bullets": ["Bluetooth 5.3", "30 hours with charging case"],
  "description": "Wireless earbuds for commuting and office use with a compact charging case.",
  "brand": "NovaSound",
  "model": "NS-PRO-01",
  "category": "consumer_electronics",
  "condition": "new",
  "connectivity": "wireless",
  "noise_cancelling": true,
  "battery_life_hours": 30,
  "charging_time_hours": 1.5,
  "price": 79.99,
  "currency": "USD",
  "image_urls": ["https://cdn.example.com/ns-pro.jpg"],
  "backend_search_terms": "bluetooth earbuds noise cancelling",
  "attributes": {"color": "black", "manufacturer": "NovaSound Ltd."},
  "sections": {
    "a_plus_text": "Compatible with Apple AirPods Pro.",
    "brand_story": "Designed in California.",
    "whats_in_box": "Earbuds, charging case, USB-C cable",
    "warranty_text": "12-month limited warranty",
    "certifications": "FCC Part 15; CE marked",
    "eco_claims": "Packaging made from 80% recycled paper",
    "safety_warnings": "Choking hazard: small parts",
    "eu_responsible_person": "NovaSound GmbH, Berlin"
  },
  "video_urls": ["https://cdn.example.com/ns-pro.mp4"]
}
```

Required: `sku`, `title`, `description`, `brand`, `model`, `price`, and at least
one bullet. `extra="forbid"` applies to the `Listing` model: unknown top-level
fields are rejected, so put extra facts in `attributes`.

## Field notes

| Field | Type | Notes |
|---|---|---|
| `sku` | string | Stable ID. Used in batch result mapping. |
| `title` | string | Required; 10–200 chars in the US pack. |
| `bullets` | string[] | Each ≤500 chars. |
| `description` | string | Required; 50–2000 chars. |
| `brand` | string | Required. |
| `model` | string | Required; no placeholders. |
| `category` | string | `consumer_electronics` / `audio` / `electronics` / `home_kitchen` / `beauty` / `apparel` / `general`. |
| `condition` | string | `new`, `used_like_new`, `refurbished`. |
| `connectivity` | string | `wired_only`, `wireless`, `both`. |
| `noise_cancelling` | bool | Cross-checked against ANC claims. |
| `battery_life_hours` | number | 1–100. |
| `charging_time_hours` | number | 0.25–24. |
| `price` | number | > 0. |
| `image_urls` | string[] | URL format only; no image rendering. |
| `video_urls` | string[] | Recorded in the coverage ledger; video content is not parsed. |
| `backend_search_terms` | string | ≤250 chars. |
| `attributes` | object | Free-form structured facts, including EU manufacturer/importer. |
| `sections` | object | Extended text containers; see the table below. |

## `sections` keys

| Key | Content |
|---|---|
| `a_plus_text` | A+ / Premium A+ text |
| `brand_story` | From the Brand / Brand Story text |
| `compare_table` | comparison table text |
| `whats_in_box` | package contents |
| `instructions` | manual / usage instructions |
| `safety_warnings` | warnings and safety text |
| `warranty_text` | warranty / after-sales text |
| `country_of_origin` | country of origin / Made in USA |
| `certifications` | CE / FCC / FDA / UL claims |
| `eco_claims` | environmental / recycling claims |
| `medical_claims` | medical / health claims |
| `compatibility_text` | compatibility statement |
| `competitor_comparison` | competitor comparison text |
| `price_comparison` | price / discount comparison text |
| `video_text` | video script / captions (video itself not parsed) |
| `qa_text` | seller-provided Q&A text |
| `important_info` | important information / legal disclaimer |
| `eu_responsible_person` | GPSR responsible person |
| `weee_registration` | WEEE registration text |
| `energy_label` | energy label / EPREL text |
| `textile_composition` | fiber composition / care |
| `cosmetic_ingredients` | cosmetic ingredients |
| `trademark_authorization` | trademark authorization note |
| `variation_names` | variation names (color/size) |

## Batch input

Accepted: CSV, TSV, XLS, XLSX (all visible sheets), JSONL, JSON.

Common column aliases are mapped automatically:

- title: `title`, `item_name`, `商品标题`, `标题`
- bullets: `bullet_point1..5`, `卖点`, `五点描述`
- description: `product_description`, `description`, `商品描述`
- sku: `sku`, `seller_sku`, `SKU`
- market: `market`, `marketplace`, `站点`
- brand/model/price: `brand`, `model`, `price`
- A+: `A+ 内容`, `a_plus_text`, `a_plus`
- brand story: `品牌故事`, `brand_story`, `from_the_brand`
- compare table: `对比表`, `compare_table`
- what's in box: `包装内容`, `包装清单`, `whats_in_box`
- instructions: `使用说明`, `说明书`, `instructions`
- safety warnings: `安全警告`, `安全信息`, `safety_warnings`
- warranty: `保修`, `warranty_text`
- country of origin: `产地`, `原产国`, `country_of_origin`
- certifications: `认证`, `认证声明`, `certifications`
- eco/medical/compatibility: `环保宣称`, `医疗宣称`, `兼容性说明`
- video: `视频链接`, `video_urls`

A per-row `market` overrides the request-level market, so one file can contain
US and EU rows. Unmapped columns are listed in the preview; they are **not**
reviewed. Do not assume notes, cost or internal comments were checked.

## Batch limits

- Synchronous batch: ≤50 items.
- Background job: ≤5000 items, SQLite-backed, resumable after restart.
