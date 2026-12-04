# Optional providers

All providers are evidence layers. They cannot turn an incomplete report into a
pass.

## Vision model

The endpoint must be OpenAI-compatible and support image content.

```bash
set NOVACOMPLY_VISION_MODEL=gpt-4o-mini
set NOVACOMPLY_VISION_API_KEY=...            # optional; falls back to LLM key
set NOVACOMPLY_VISION_BASE_URL=https://api.openai.com/v1
set NOVACOMPLY_VISION_TIMEOUT=45
set NOVACOMPLY_VISION_MAX_RETRIES=1
```

`NOVACOMPLY_VISION_MODEL` is required. Without it, vision stays disabled even
if a text LLM key exists. This prevents a text-only model from being sent an
image and producing a misleading result.

The model is asked for strict JSON:

```json
{
  "visible_text": [{"text": "...", "confidence": 0.0}],
  "logos": [{"brand": "...", "confidence": 0.0, "appears_on": "product", "is_compatibility": false}],
  "characters": [{"name": "...", "franchise": "...", "confidence": 0.0}],
  "artwork": [{"description": "...", "confidence": 0.0, "is_stock_or_watermark": false}],
  "watermarks": [{"text": "...", "confidence": 0.0}],
  "people": [{"recognizable": true, "confidence": 0.0, "context": "..."}],
  "notes": "..."
}
```

Observations below 0.55 confidence are dropped. People are never named.

If you use a third-party provider, confirm that sending the image is allowed by
your data-processing agreement.

## Reverse image search

### TinEye (supports local upload)

```bash
set NOVACOMPLY_REVERSE_PROVIDER=tineye
set TINEYE_API_KEY=...
```

The skill uploads the image to the TinEye API and parses the first backlink per
match. Score ≥ 90 is treated as exact.

### SerpAPI Google Lens (needs public URL)

```bash
set NOVACOMPLY_REVERSE_PROVIDER=serpapi
set SERPAPI_API_KEY=...
```

Only `imageUrls` are supported. Local/base64 images are marked `skipped` with
a note; use TinEye for those.

### Disable

```bash
set NOVACOMPLY_REVERSE_PROVIDER=off
```

Even with a key present, `off` disables the layer.

## OCR

```bash
set NOVACOMPLY_OCR_ENGINE=auto            # rapidocr -> tesseract
set NOVACOMPLY_OCR_ENGINE=rapidocr
set NOVACOMPLY_OCR_ENGINE=tesseract
set NOVACOMPLY_OCR_ENGINE=off
set NOVACOMPLY_OCR_LANG=eng               # tesseract only
```

RapidOCR is installed by `pip install -e ".[image]"`. Tesseract also needs the
system binary.

## Live text trademark lookup

```bash
set NOVACOMPLY_IMAGE_TRADEMARK_LIVE=1
```

This queries the public USPTO search backend for OCR phrases not in the local
snapshot. It is rate-limited; a failure is reported as `partial` and the report
degrades to manual review. Default is `0` (snapshot only).

## Server-side indexes

```bash
set NOVACOMPLY_LOGO_INDEX=data/images/logos/manifest.json
set NOVACOMPLY_REFERENCE_INDEX=data/images/references.json
```

These are read on the server. The HTTP request cannot choose a path.
