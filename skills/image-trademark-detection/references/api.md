# API contract

## CLI

```bash
python -m novacomply.imagecheck detect \
  --image product.jpg \
  --url https://cdn.example.com/main.jpg \
  --base64 "$DATA_URL" \
  --title "Wireless earbuds" \
  --brand "NovaSound" \
  --category consumer_electronics \
  --regions US \
  --mode smart \
  --ocr auto \
  --vision auto \
  --reverse auto \
  --logo-index data/images/logos/manifest.json \
  --reference-index data/images/references.json \
  --max-images 10 \
  --pretty
```

`--image`, `--url` and `--base64` are repeatable. Local paths are for the
CLI/service; the HTTP route rejects them.

```bash
python -m novacomply.imagecheck batch --file products.jsonl --out reports.jsonl
```

Each batch line accepts the same camelCase keys as the JSON body below, for
example:

```json
{"imageUrls":["https://cdn.example.com/a.jpg"],"productTitle":"Earbuds","regions":["US"]}
```

## HTTP

```http
POST /v1/images/detect
Content-Type: application/json
```

```json
{
  "imageUrls": ["https://cdn.example.com/main.jpg"],
  "imageBase64": ["data:image/jpeg;base64,..."],
  "productTitle": "Wireless earbuds",
  "brand": "NovaSound",
  "category": "consumer_electronics",
  "regions": ["US"],
  "mode": "smart",
  "ocr": "auto",
  "vision": "auto",
  "reverse": "auto",
  "maxImages": 10,
  "includeLow": true
}
```

The HTTP route rejects `imagePaths`, `logoIndex` and `referenceIndex` with
`422`. Configure server-side indexes through environment variables instead.

```http
GET /v1/images/meta
```

Returns the configured OCR engines, vision/reverse availability and the
text-trademark region coverage.

## Input fields

| Field | Type | Default | Notes |
|---|---|---|---|
| `imageUrls` | string[] | `[]` | http/https only; SSRF guard |
| `imagePaths` | string[] | `[]` | CLI/service only; HTTP rejects |
| `imageBase64` | string[] | `[]` | raw base64 or data URL |
| `productTitle` | string | `""` | context for optional vision |
| `brand` | string | `""` | seller/brand context |
| `category` | string? | `null` | passed to trademark matcher |
| `regions` | string[] | `["US"]` | text trademark coverage is US only |
| `mode` | `smart`/`fast` | `smart` | fast = local deterministic layers only |
| `ocr` | `auto`/`on`/`off` | `auto` | `on` fails closed if no engine |
| `vision` | `auto`/`on`/`off` | `auto` | `on` fails closed if unavailable |
| `reverse` | `auto`/`on`/`off` | `auto` | `on` fails closed if unavailable |
| `logoIndex` | string? | env | CLI/service only |
| `referenceIndex` | string? | env | CLI/service only |
| `maxImages` | int | `10` | 1–20 |
| `includeLow` | bool | `true` | low-risk context signals |

At least one source is required. Sources are processed in order: URLs, paths,
base64.

## Report fields

| Field | Type | Meaning |
|---|---|---|
| `detectId` | string | report id |
| `releaseVersion` | string | skill version |
| `mode` | string | `smart`/`fast` |
| `status` | `pass`/`manual_review` | final advisory status |
| `reviewReason` | string? | why |
| `degradedReason` | string? | `coverage_gap: ...` |
| `trademarkRadar` | 0–2 | max trademark radar across images |
| `copyrightRadar` | 0–2 | max copyright radar across images |
| `coverage` | object | layer coverage |
| `summary` | object | counts |
| `images` | array | per-image evidence |
| `signals` | array | flattened, sorted evidence |
| `scopeNote` | string | legal boundary |
| `elapsedMs` | int | runtime |

## Per-image result

| Field | Meaning |
|---|---|
| `source` | URL, path or `inline:<sha10>` |
| `sourceKind` | `url` / `path` / `base64` |
| `sha256` | image bytes hash (empty on read failure) |
| `width`/`height`/`format`/`mode`/`bytes` | decoded facts |
| `metadata` | rights/credit/software/GPS/AI flags |
| `ocr` | `status`, `engine`, `text`, `blocks`, `error` |
| `logoMatches` | local visual matches |
| `vision` | model observations / failure |
| `reverse` | reverse-image matches / failure |
| `signals` | image-level signals |
| `radar` | `{trademark, copyright}` 0–2 |
| `status` | `pass`/`manual_review` |
| `error` | source acquisition/decode error |
| `notes` | human-readable caveats |

## Signal fields

```json
{
  "signalId": "img_ab12cd34ef56",
  "category": "trademark",
  "kind": "trademark_text_ocr",
  "risk": "high",
  "score": 4,
  "evidence": "OCR 文字命中注册商标：NIKE（NIKE）",
  "source": "https://cdn.example.com/main.jpg",
  "confidence": 0.99,
  "suggestion": "确认商品/包装上的文字是否属于描述性、兼容性使用...",
  "details": {
    "trademark": "NIKE",
    "registrationNumbers": ["0978952"],
    "matchTier": "full"
  }
}
```

## Status matrix

| Condition | Status |
|---|---|
| Any high/medium signal | `manual_review` |
| Any critical layer missing/failed | `manual_review` |
| Only low/info signals, critical layers all `ok` | `pass` |
| No signals, critical layers all `ok` | `pass` |

There is no `block` status. A human must decide whether to remove, replace,
license or escalate an image.
