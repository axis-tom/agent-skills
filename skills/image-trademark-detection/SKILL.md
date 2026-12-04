---
name: image-trademark-detection
version: 0.1.1
description: Screen e-commerce images for trademark and copyright risk. Use when the user asks for 图片商标检测, 图像侵权筛查, logo 检测, 版权图片检测, 盗图检测, 图片合规, image trademark check, logo detection, copyright image screening, or "is this product image safe to publish". Runs real OCR text trademark matching, stock-watermark and rights-metadata checks, a local logo reference pack, perceptual-hash reference matching, and optional vision / reverse-image providers. Every missing layer degrades to manual review; it never invents a clearance result.
---

# Image Trademark / Copyright Detection

## What this skill does

It answers a narrow, checkable question:

> Does this image contain visible evidence that needs a trademark or copyright
> review before it is published?

It returns evidence, not a legal conclusion:

- OCR text that matches a registered US word mark (real USPTO snapshot);
- a visual match against a curated local **logo reference pack**;
- stock-agency watermarks and usage restrictions;
- recognizable character / franchise names in the image text;
- rights metadata (EXIF/IPTC/XMP) and stock CDN provenance;
- near-duplicate matches against a **reference image library** (pHash);
- optional vision-model observations (logos, characters, artwork, watermarks);
- optional reverse-image matches (TinEye / SerpAPI Google Lens).

The final status is `pass` or `manual_review`. There is no auto-`block`: a
register hit or a logo match is not an infringement finding. A `pass` means
"the requested critical layers ran and returned no medium/high signal"; it is
not a licence or a legal opinion.

## When to use

Use it when the user wants to:

- check a main image, gallery image, A+ image or packaging photo before publishing;
- find whether a product photo contains a brand logo or a registered word mark;
- detect stock-site watermarks, preview images or "editorial use only" assets;
- screen for recognizable characters (Disney, Pokémon, Hello Kitty, etc.);
- check whether a supplier image is reused from another listing or a stock site;
- batch-screen a catalog's image URLs.

Do **not** use it for:

- a final infringement, fair-use, ownership or clearance opinion;
- patent screening, TRO, customs or marketplace appeal decisions;
- images you cannot legally fetch or inspect;
- proving that an image is licensed. Absence of a signal is not a licence.

## Quick start

From the `novacomply` project root:

```bash
# one local image, offline OCR + trademark snapshot + local logo pack
python -m novacomply.imagecheck detect \
  --image product.jpg \
  --title "Wireless earbuds" \
  --logo-index data/images/logos/manifest.json \
  --pretty

# remote URLs, smart mode (optional vision / reverse providers if configured)
python -m novacomply.imagecheck detect \
  --url https://cdn.example.com/main.jpg \
  --title "Nike running shoes" \
  --pretty

# only deterministic local layers, no external model/search
python -m novacomply.imagecheck detect --image product.jpg --mode fast --pretty

# show available layers
python -m novacomply.imagecheck meta --pretty
```

Skill wrapper:

```bash
python skills/image-trademark-detection/scripts/detect.py detect \
  --image product.jpg --logo-index data/images/logos/manifest.json --pretty
```

HTTP:

```bash
curl -X POST http://127.0.0.1:8000/v1/images/detect \
  -H "Content-Type: application/json" \
  -d '{"imageUrls":["https://cdn.example.com/main.jpg"],"regions":["US"]}'
```

The HTTP route accepts only `imageUrls` and `imageBase64`; it rejects server
paths and caller-chosen index paths.

## Runtime prerequisite

The skill is a thin adapter over the `novacomply` package and its data files.
Run it from the repository root, or install the package
(`pip install -e /path/to/novacomply`) and set
`NOVACOMPLY_ROOT=/path/to/novacomply`.

For OCR and local logo matching:

```bash
pip install -e ".[image]"
```

`.[image]` installs RapidOCR (offline ONNX models) and OpenCV. If you cannot
install them, the report explicitly marks `ocr` / `logo_visual` as unavailable
and **will not pass** the image. If `data/images/logos/manifest.json` exists,
the local logo pack is used by default; `--logo-index` overrides it.

The zip does not bundle the USPTO snapshot or the logo pack. Without the
repo/package it cannot detect anything.

## Workflow

1. **Collect real images.** Use the main image plus gallery images. Do not
   screenshot a compressed preview and call it the original; compression hides
   watermarks and small logos.
2. **Set context.** Put the listing title and seller/brand in `productTitle` /
   `brand`. Context is used only by optional vision/reverse layers.
3. **Run the local layers first.** OCR, metadata, stock-watermark terms, the
   logo pack and the reference library are deterministic and offline.
4. **Add optional layers when configured.**
   - Vision: `NOVACOMPLY_VISION_MODEL` (and key/base URL if different).
   - Reverse image: `TINEYE_API_KEY` or `SERPAPI_API_KEY`.
5. **Read coverage before reading status.** `coverage.complete=false` means a
   critical layer did not run. `status=manual_review` is then mandatory even
   when there are zero signals.
6. **Read each signal.** Check `kind`, `risk`, `evidence`, `source`,
   `confidence`, `details`. A visual-model or reverse-search signal is a lead,
   not a fact.
7. **Escalate.** High/medium signals, missing OCR, missing visual coverage,
   live trademark fallback, or a failed provider all require a human.

## Layers

| Layer | What it proves | Default |
|---|---|---|
| `source` | The bytes were fetched and decoded within limits | on |
| `metadata` | EXIF/IPTC/XMP rights, credit, software, GPS | on |
| `ocr` | Text visible in the image | on (needs engine) |
| `trademark_text` | OCR text matched a US registered word mark | on (US only) |
| `copyright_text` | Stock watermarks, character names, rights phrases | on |
| `logo_visual` | Local template match against a logo reference pack | needs pack + OpenCV |
| `reference_hash` | Near-duplicate match against a known image library | needs manifest |
| `vision` | Model-reported logos / characters / artwork / watermarks | optional |
| `reverse` | The same/near image appears elsewhere | optional |
| `visual` | Aggregate: logo pack or vision must have run | computed |

## How to read the result

| Field | Meaning |
|---|---|
| `status` | `pass` only when critical layers ran and no medium/high signal |
| `review_reason` | Why the status was chosen |
| `degraded_reason` | `coverage_gap: ...` when a critical layer is missing |
| `trademarkRadar` | `2` high, `1` medium, `0` low/none |
| `copyrightRadar` | `2` high, `1` medium, `0` low/none |
| `coverage.complete` | All critical layers ran successfully |
| `coverage.layers` | Per-layer status, detail, images checked |
| `summary` | Counts by risk/category |
| `signals` | Flattened evidence, sorted high → low |
| `images[].ocr` | Engine, text, blocks, error |
| `images[].logoMatches` | Local visual matches with box/score/licence |
| `images[].vision` | Model observations and failure reason |
| `images[].reverse` | Provider matches |
| `images[].metadata` | Rights fields and AI/GPS flags |

Risk calibration: see [risk-calibration](references/risk-calibration.md).
Field-by-field: see [field-dictionary](references/field-dictionary.md).

## Hard guardrails

1. **Never say "no copyright" or "no risk".** Say "no medium/high signal in the
   layers that ran" and cite coverage.
2. **Never treat a logo match as infringement.** A logo can be used nominatively
   (compatibility, resale of genuine goods, editorial context). A human must
   check the goods, the use and the authorization.
3. **Never treat OCR text as the product's brand.** A competitor's name may be
   in a compatibility phrase, a review quote or a comparison chart.
4. **Never hide a missing layer.** No OCR, no visual layer, no reverse search,
   live trademark fallback, failed model — all degrade to `manual_review`.
5. **Never claim a license.** A stock watermark is evidence of a preview; its
   absence is not evidence of a license.
6. **Never identify people.** Vision is instructed to report "recognizable
   person" only; do not attach names. Likeness is a separate right-of-publicity
   issue, not copyright.
7. **Never fetch private hosts.** The URL fetcher blocks loopback/private/
   link-local addresses and enforces byte/pixel limits. Do not bypass this for
   user-supplied URLs.
8. **Never bundle unlicensed references.** The built-in logo pack only contains
   public-domain Wikimedia files; do not add copyrighted characters or stock
   previews to a public pack.

## Data and coverage

- Word marks: `data/trademarks/us_marks.jsonl` (USPTO public search snapshot);
  text coverage is **US only**. `EU`/`EM` text marks are not covered.
- Logo pack: `data/images/logos/manifest.json`; 12 public-domain logos
  (adidas, McDonald's, Amazon, Apple, BMW, Google, Intel, Microsoft, Pepsi,
  Samsung, Sony, Toyota). See [logo-pack](references/logo-pack.md).
- Reference library: user-supplied JSON/JSONL manifest; no copyrighted images
  are bundled.
- Optional providers: see [providers](references/providers.md).

## Example output (abridged)

```json
{
  "status": "manual_review",
  "trademarkRadar": 2,
  "copyrightRadar": 0,
  "coverage": {"complete": true},
  "signals": [
    {
      "category": "trademark",
      "kind": "trademark_text_ocr",
      "risk": "high",
      "evidence": "OCR 文字命中注册商标：NIKE（NIKE）",
      "source": "product.jpg",
      "confidence": 0.99
    }
  ]
}
```

Clean but incomplete (must not be reported as pass):

```json
{
  "status": "manual_review",
  "degradedReason": "coverage_gap: visual",
  "coverage": {"complete": false},
  "signals": []
}
```

## Files

- `references/api.md` — input/output contract and HTTP route.
- `references/coverage.md` — layers, providers and failure semantics.
- `references/risk-calibration.md` — score/radar rules.
- `references/legal-boundaries.md` — what a signal does and does not mean.
- `references/field-dictionary.md` — every output field.
- `references/providers.md` — vision / reverse-search environment variables.
- `references/logo-pack.md` — built-in pack and how to add your own.
- `references/reference-index.md` — pHash library format and limits.
- `scripts/detect.py` — thin wrapper around the project CLI.
