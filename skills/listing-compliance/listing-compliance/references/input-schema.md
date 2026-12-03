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
  "attributes": {"color": "black", "manufacturer": "NovaSound Ltd."}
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
| `category` | string | `consumer_electronics` / `audio` / `electronics`. |
| `condition` | string | `new`, `used_like_new`, `refurbished`. |
| `connectivity` | string | `wired_only`, `wireless`, `both`. |
| `noise_cancelling` | bool | Cross-checked against ANC claims. |
| `battery_life_hours` | number | 1–100. |
| `charging_time_hours` | number | 0.25–24. |
| `price` | number | > 0. |
| `image_urls` | string[] | URL format only; no image rendering. |
| `backend_search_terms` | string | ≤250 chars. |
| `attributes` | object | Free-form facts, including EU manufacturer/importer. |

## Batch input

Accepted: CSV, TSV, XLS, XLSX (all visible sheets), JSONL, JSON.

Common column aliases are mapped automatically:

- title: `title`, `item_name`, `商品标题`, `标题`
- bullets: `bullet_point1..5`, `卖点`, `五点描述`
- description: `product_description`, `description`, `商品描述`
- sku: `sku`, `seller_sku`, `SKU`
- market: `market`, `marketplace`, `站点`
- brand/model/price: `brand`, `model`, `price`

A per-row `market` overrides the request-level market, so one file can contain
US and EU rows. Unmapped columns are listed in the preview; they are **not**
reviewed. Do not assume notes, cost or internal comments were checked.

## Batch limits

- Synchronous batch: ≤50 items.
- Background job: ≤5000 items, SQLite-backed, resumable after restart.
