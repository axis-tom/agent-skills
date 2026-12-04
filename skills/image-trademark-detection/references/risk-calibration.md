# Risk calibration

Scores are triage aids, not probabilities. The radar is the maximum level:

- `2` — at least one high signal;
- `1` — at least one medium signal, no high;
- `0` — low/info only, or none.

## Trademark

| Signal kind | Default | Why |
|---|---|---|
| `trademark_text_ocr` from a high register candidate | high | exact/phrase match, famous/live mark |
| `trademark_text_ocr` from a medium candidate | medium | token/fuzzy or less famous |
| `trademark_logo_visual` score ≥ 0.92 | high | strong template match |
| `trademark_logo_visual` below 0.92 | medium | weaker/partial match |
| `trademark_logo_vision` confidence ≥ 0.8 | high | model sees a clear logo |
| `trademark_logo_vision` lower confidence | medium | review lead |
| compatibility phrase (`compatible with X`) | low | nominative use, but no logo licence implied |

OCR text from a compatibility phrase is capped by the text matcher's
`isCompatibility` flag. It remains evidence, not a clearance.

## Copyright

| Signal kind | Default | Why |
|---|---|---|
| `stock_watermark_text` | high | Getty/Shutterstock/etc. preview |
| `stock_cdn_url` | high | image hosted on a stock CDN |
| `metadata_stock_agency` | high/medium | rights field names a stock agency |
| `character_name` / `character_visual` | high | named commercial character |
| `franchise_name` | medium | franchise context, needs goods/context |
| `fan_or_replica` | high | "fan art", "replica", "unofficial" |
| `usage_restriction` | high | editorial-only / not for resale |
| `copyright_notice` | medium | © notice needs an authorization check |
| `rights_reserved` | low | context |
| `metadata_copyright` | medium | a copyright field exists |
| `reverse_exact_stock` | high | same image on a stock site |
| `reverse_exact_match` | medium | same image elsewhere |
| `reference_image_match` pHash distance ≤ 4 | high | near-identical known asset |
| `reference_image_match` distance 5–10 | medium | likely reuse |
| `recognizable_person` | medium | right-of-publicity lead |
| `ai_generated_metadata` | info | disclosure/training-data context |

## Score field

`score` is 0–5 for sorting and display:

| risk | score |
|---|---|
| high | 4 |
| medium | 3 |
| low | 2 |
| info | 0 |

The radar is not derived from `score`; it is derived from `risk`. A high signal
with score 4 still makes `trademarkRadar=2`.

## Confidence

`confidence` is the layer's own confidence:

- OCR stock-watermark/character exact phrase: 0.85–0.95;
- register match: `0.55 + 0.09 × register score`, capped at 0.99;
- logo template: the NCC score;
- vision: the model's stated confidence, capped;
- reverse: 0.8 exact, 0.6 candidate;
- pHash: 0.85 exact-ish, 0.65 near.

Confidence does not change the decision matrix in v0.1. A medium/high signal is
always manual review, even at low confidence, because the cost of a false
negative is higher than a human look.

## Calibration warnings

- OCR can read a competitor's name from a comparison chart or a review quote.
  This is evidence of text, not of brand use on the product.
- A logo may be used nominatively to sell genuine goods or to state
  compatibility. The report says "logo found", not "logo infringes".
- A stock watermark could be on a legitimately licensed preview; still replace
  it with the licensed original before publishing.
- A pHash match can be a false positive on flat/generic images; check the
  reference image and the distance.
- Vision models hallucinate. Treat every observation as a lead and verify the
  original image.
