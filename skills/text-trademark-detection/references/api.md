# API contract

## Endpoint

`POST /v1/trademarks/detect`

Content-Type: `application/json`.

## Request

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `productTitle` | string | one of title/text | `""` | Max 5,000 chars. |
| `productText` | string | one of title/text | `""` | Max 50,000 chars. Put bullets, description and backend keywords here. |
| `regions` | string[] | no | `["US"]` | Two-letter codes. `EU` is normalized to `EM`. Max 20 unique. |
| `mode` | `"smart"` \| `"fast"` | no | `smart` | `smart` enables live lookup + context calibration (no LLM re-rank); `fast` uses the local snapshot only. |
| `riskMode` | `"balanced"` \| `"strict"` \| `"full"` | no | `balanced` | Filters `riskCandidates`. |
| `limit` | int | no | 100 | 1–500. Number-level rows in `data`. |
| `nameLimit` | int | no | 100 | 1–200. Name-level candidates. |
| `evidenceLimit` | int | no | 200 | 1–200. Evidence rows. |
| `includeDead` | bool | no | true | `false` drops dead records. |
| `includeNumberDetails` | bool | no | true | Kept for contract compatibility; number rows are always expanded. |
| `live` | bool \| null | no | env | Overrides `NOVACOMPLY_TRADEMARK_LIVE`. |

At least one of `productTitle` / `productText` must be non-blank.

## Response

```json
{
  "detectId": "tm_...",
  "releaseVersion": "v1.0.0",
  "dataVersion": "uspto-tmsearch-20261203#286b1be6",
  "mode": "smart",
  "riskMode": "balanced",
  "fallbackReason": null,
  "textTrademarkRadar": 2,
  "coverage": {
    "requestedRegions": ["US"],
    "supportedRegions": ["US"],
    "profileOnlyRegions": [],
    "uncoveredRegions": [],
    "covered": true,
    "note": "文本检测覆盖：US（数据版本 ...）；快照为定向抽样..."
  },
  "data": [
    {
      "region": "US",
      "registrationNumber": "5268740",
      "applicationNumber": "86764566",
      "numberType": "registered",
      "status": "active",
      "statusLabel": "REGISTERED AND RENEWED",
      "holder": "APPLE INC. (CORPORATION; CALIFORNIA, USA)",
      "niceClass": [{"code": "009", "full_name": "Electrical and scientific apparatus"}]
    }
  ],
  "total": 1,
  "dataTruncated": false,
  "riskCandidates": [
    {
      "trademarkName": "AIRPODS",
      "riskLevel": "high",
      "score": 5,
      "matchTier": "full",
      "matchedText": "airpods",
      "originalTextMatches": ["AirPods"],
      "registrationNumbers": ["5268740"],
      "holder": "APPLE INC. ...",
      "trademarksStatus": "active",
      "niceClass": [{"code": "009", "full_name": "Electrical and scientific apparatus"}],
      "isFamous": true,
      "isCompatibility": null,
      "isCommonSense": null
    }
  ],
  "matchedEvidence": [],
  "riskCandidatesTruncated": false,
  "matchedEvidenceTruncated": false,
  "scopeNote": "本结果是基于已覆盖法域的初筛，不是侵权认定或法律意见..."
}
```

## Error handling

| Status | Meaning | Action |
|---|---|---|
| 422 | Invalid body (blank text, region count, limit) | Fix the request. |
| 200 + `fallbackReason` | Live lookup failed; snapshot result only | Treat as partial and send to human review. |
| 200 + `coverage.covered=false` | No requested region has text coverage | Do not report as clean. |

`live=false` is not an error. It is an explicit offline mode. In offline mode,
`fallbackReason` stays `null`; the coverage note still says the result comes
from a curated snapshot.

## cURL

```bash
curl -X POST http://127.0.0.1:8000/v1/trademarks/detect \
  -H "Content-Type: application/json" \
  -d '{
    "productTitle": "Apple AirPods Pro 2 wireless earbuds",
    "productText": "Active noise cancelling; USB-C charging; up to 30 hours",
    "regions": ["US"],
    "riskMode": "balanced",
    "live": false
  }'
```

## Metadata

`GET /v1/trademarks/meta` returns the snapshot version, record count, supported
regions and whether live lookup is enabled.
