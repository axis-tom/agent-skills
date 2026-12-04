# Field dictionary

## ImageReport

| Field | Type | Meaning |
|---|---|---|
| `detectId` | string | `img_<uuid>` |
| `releaseVersion` | string | `v0.1.1` |
| `mode` | `smart`/`fast` | smart may use vision/reverse; fast is local only |
| `status` | `pass`/`manual_review` | advisory status |
| `reviewReason` | string? | why the status was chosen |
| `degradedReason` | string? | coverage gap code(s) |
| `trademarkRadar` | 0–2 | maximum trademark radar across images |
| `copyrightRadar` | 0–2 | maximum copyright radar across images |
| `coverage` | `ImageCoverage` | layer detail |
| `summary` | `ImageSummary` | counts |
| `images` | `ImageResult[]` | per-image evidence |
| `signals` | `ImageSignal[]` | flattened and sorted |
| `scopeNote` | string | legal boundary |
| `elapsedMs` | int | wall-clock time |

## ImageCoverage

| Field | Meaning |
|---|---|
| `requestedLayers` | all layer names the report can contain |
| `layers` | `LayerCoverage[]` |
| `complete` | true only if all critical layers are `ok` |
| `notes` | human-readable coverage caveats |

## LayerCoverage

| Field | Meaning |
|---|---|
| `layer` | `source`, `metadata`, `ocr`, `trademark_text`, `copyright_text`, `logo_visual`, `reference_hash`, `vision`, `reverse`, `visual` |
| `status` | `ok`/`partial`/`skipped`/`unavailable`/`failed` |
| `detail` | engine, counts, error or note |
| `imagesChecked` | how many images this layer touched |

## ImageResult

| Field | Meaning |
|---|---|
| `index` | 1-based input order |
| `source` | URL, path or `inline:<sha10>` |
| `sourceKind` | `url`/`path`/`base64` |
| `sha256` | SHA-256 of image bytes; empty if unreadable |
| `width`/`height` | decoded pixels |
| `format` | decoded format (PNG/JPEG/...) |
| `mode` | original color mode (RGB/RGBA/...) |
| `bytes` | byte length |
| `metadata` | `ImageMetadata` |
| `ocr` | `OcrEvidence` |
| `logoMatches` | `LogoMatch[]` |
| `vision` | `VisionEvidence` |
| `reverse` | `ReverseEvidence` |
| `signals` | `ImageSignal[]` |
| `radar` | `{trademark, copyright}` |
| `status` | `pass`/`manual_review` |
| `error` | source/decode error |
| `notes` | per-image caveats |

## ImageMetadata

| Field | Meaning |
|---|---|
| `copyright` | EXIF/IPTC/XMP copyright text |
| `artist` | author/creator |
| `credit` | credit line |
| `software` | software tag |
| `description` | description/caption |
| `rightsTerms` | stock-agency terms found in metadata |
| `aiGenerated` | software/source hints at generative AI |
| `gpsPresent` | GPS metadata present |
| `fields` | bounded raw field map |

## OcrEvidence

| Field | Meaning |
|---|---|
| `status` | `ok`/`unavailable`/`failed`/`skipped` |
| `engine` | `rapidocr-onnxruntime`, `tesseract` |
| `text` | joined OCR text (max 50k) |
| `blocks` | text, confidence, 4-point box |
| `error` | why OCR did not run |

## ImageSignal

| Field | Meaning |
|---|---|
| `signalId` | stable id derived from source hash/index/kind/evidence |
| `category` | `trademark` or `copyright` |
| `kind` | see table below |
| `risk` | `high`/`medium`/`low`/`info` |
| `score` | 0–5 display/sort score |
| `evidence` | exact evidence text |
| `source` | image URL/path |
| `confidence` | layer confidence 0–1 |
| `suggestion` | next action |
| `details` | layer-specific facts |

## Signal kinds

### Trademark

| Kind | Meaning |
|---|---|
| `trademark_text_ocr` | OCR text matched a registered word mark |
| `trademark_logo_visual` | local template matched a reference logo |
| `trademark_logo_vision` | vision model reported a logo |

### Copyright

| Kind | Meaning |
|---|---|
| `stock_watermark_text` | OCR saw a stock-agency name |
| `stock_cdn_url` | source URL is a stock CDN |
| `stock_filename` | filename suggests a stock asset |
| `permissive_stock_url` | open-licence stock host; informational |
| `metadata_stock_agency` | rights/credit field names a stock agency |
| `metadata_copyright` | copyright field present |
| `metadata_credit` | credit field present |
| `ai_generated_metadata` | metadata suggests AI generation |
| `character_name` | OCR saw a named character |
| `character_visual` | vision saw a character |
| `franchise_name` | OCR saw a franchise name |
| `artwork_visual` | vision saw a potentially protected artwork |
| `watermark_visual` | vision saw a watermark |
| `recognizable_person` | vision saw a recognizable person (no name) |
| `copyright_notice` | ©/copyright notice |
| `rights_reserved` | "all rights reserved" |
| `usage_restriction` | editorial-only / not for resale |
| `royalty_free` | royalty-free label (info) |
| `open_license` | Creative Commons / public domain (info) |
| `fan_or_replica` | fan art / replica / unofficial |
| `cosplay` | cosplay context |
| `authenticity_claim` | official/genuine/licensed claim |
| `watermark_word` | literal "watermark"/"preview" text |
| `reverse_exact_stock` | exact match on a stock domain |
| `reverse_exact_match` | exact match elsewhere |
| `reverse_stock_candidate` | non-exact stock match |
| `reference_image_match` | pHash near-duplicate |

## LogoMatch

| Field | Meaning |
|---|---|
| `referenceId` | manifest id |
| `brand` | brand label |
| `holder` | rights holder from the manifest |
| `score` | masked NCC 0–1 |
| `box` | `[x, y, width, height]` in the resized query |
| `sourceUrl` | reference source |
| `license` | reference licence |
| `threshold` | per-reference threshold |

## VisionObservation

| Field | Meaning |
|---|---|
| `kind` | `logo`/`character`/`artwork`/`watermark`/`person`/`text` |
| `name` | brand/character/description |
| `franchise` | character franchise |
| `confidence` | model confidence |
| `appearsOn` | product/packaging/background/watermark |
| `isCompatibility` | model judged compatibility context |
| `notes` | model note |

## ReverseMatch

| Field | Meaning |
|---|---|
| `url` | matched page |
| `domain` | host |
| `title` | page title |
| `exact` | provider says exact |
| `source` | provider |
| `thumbnail` | provider thumbnail |
