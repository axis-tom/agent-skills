# Coverage and failure semantics

The report is fail-closed: a missing layer cannot become a pass.

## Critical layers

These must all be `ok` for `coverage.complete=true`:

| Layer | Why critical |
|---|---|
| `source` | every requested image must be fetched and decoded |
| `metadata` | rights/credit fields are part of the evidence |
| `ocr` | without OCR, visible word marks and watermarks are unread |
| `trademark_text` | OCR text must be checked against the register slice |
| `copyright_text` | OCR text must be checked for characters/watermarks/rules |
| `visual` | at least one of `logo_visual` or `vision` must have run |

`visual` is computed, not a provider. It is `ok` when either the local logo
pack or the vision model completed. It is `unavailable` when neither is
configured, and `failed` when the only configured visual layer failed.

## Optional layers

| Layer | Effect when missing |
|---|---|
| `reference_hash` | note only, unless a reference index was configured |
| `vision` | note if `auto`; critical if `vision=on` |
| `reverse` | note if `auto`; critical if `reverse=on` |

If you explicitly request `vision=on` or `reverse=on`, a missing provider or a
provider error makes `coverage.complete=false`.

## Layer statuses

| Status | Meaning |
|---|---|
| `ok` | layer ran for every checked image |
| `partial` | layer ran but some evidence was unavailable (live fallback, multi-region) |
| `skipped` | deliberately not requested (fast mode, `off`, no reference index) |
| `unavailable` | dependency missing (no OCR engine, no logo pack, no provider key) |
| `failed` | dependency present but the call/decode failed |

`status=manual_review` is forced by any critical layer that is not `ok`.

## Text trademark coverage

- Only `US` has text matching today.
- `EM`/`EU` is returned as `EM` but no text coverage exists. A request for only
  `EM` makes `trademark_text` unavailable and the report stays `manual_review`.
- A request with `US` + `EM` runs US but marks `trademark_text=partial` because
  EM was not checked.
- The snapshot is a curated consumer-electronics slice, not the full USPTO
  register. Live mode can fill gaps but can be rate-limited; a live failure is
  reported as `partial`, never hidden.

## OCR coverage

Engines:

1. `rapidocr-onnxruntime` — preferred, offline, ships ONNX models.
2. `tesseract` / `pytesseract` — fallback if the binary is installed.

`NOVACOMPLY_OCR_ENGINE` can be `auto`, `off`, `rapidocr`, `tesseract`, or a
comma-separated list. When OCR is off or unavailable, the image text is unread;
the report cannot pass.

OCR limitations:

- stylized/very small/rotated text may be missed;
- text baked into a photo with low contrast may be missed;
- OCR text is not proof of who owns the mark or whether use is licensed;
- a logo without text (e.g. a swoosh) is not covered by OCR.

## Visual logo coverage

The local matcher needs:

- OpenCV (`opencv-python-headless`);
- a manifest of reference images;
- a logo that is reasonably visible and not heavily rotated/warped.

The built-in pack has 12 public-domain logos. It cannot recognize a brand that
is not in the pack. Add your own authorized logo assets (or a licensed
reference library) for production coverage. See `logo-pack.md`.

The matcher is conservative: multi-scale masked NCC, flat-patch rejection,
overlap suppression, per-reference threshold. It can still miss a logo that is
partially occluded or photographed at an angle.

## Reference image coverage

The pHash layer detects exact/near-duplicate full images, not a character
embedded in a new scene. It is useful for:

- a seller's own catalog / prior listings;
- known stock previews;
- a curated list of works that must not be reused.

A match is strong evidence of reuse, not proof of who owns the copyright or
whether a licence exists.

## Vision coverage

Vision is opt-in and only enabled when `NOVACOMPLY_VISION_MODEL` is set. It is
probabilistic. Its observations are capped and marked with confidence. It is
instructed not to identify people. A vision failure is visible in
`images[].vision.error` and degrades the report.

## Reverse image coverage

- TinEye supports upload and therefore local images.
- SerpAPI Google Lens requires a public image URL; local images are marked
  `skipped` rather than failed.
- A reverse match to a stock domain is high risk; an exact match elsewhere is
  medium. No match does not mean licensed.

## What is never covered

- unregistered/common-law trademarks outside the snapshot;
- trade dress, product shape, colour and packaging overall;
- copyright ownership, fair use, licence scope or territory;
- model releases, privacy, right of publicity;
- patents, TRO, customs, marketplace appeals;
- image rendering, white-background, resolution or platform image specs.

Use the `listing-compliance` skill for text/field rules and the
`text-trademark-detection` skill for a deeper text-only register check.
