# Logo reference pack

The local visual layer matches image regions against a manifest of logo images.
It is not a general logo detector: a brand that is not in the pack cannot be
recognized by this layer.

## Built-in pack

If `data/images/logos/manifest.json` exists, the CLI/API loads it by default;
`--logo-index` / `NOVACOMPLY_LOGO_INDEX` overrides it. The manifest contains 12
Wikimedia Commons files marked **Public domain** at download time:

- adidas
- McDonald's
- Amazon
- Apple
- BMW
- Google
- Intel
- Microsoft
- Pepsi
- Samsung
- Sony
- Toyota

Attribution, source URLs and licence notes are in
`data/images/logos/NOTICE.md`. Public-domain copyright status does not grant
trademark rights; the files are used only for nominative visual recognition.

Rebuild the pack:

```bash
python scripts/build_logo_pack.py --force
```

The script refuses files that are not marked Public domain.

## Add your own logos

A manifest is JSON or JSONL. Relative paths resolve from the manifest directory.

```json
{
  "id": "my-brand-symbol",
  "brand": "My Brand",
  "holder": "My Brand GmbH",
  "path": "my-brand-symbol.png",
  "source_url": "https://example.com/logo-source",
  "license": "internal brand asset",
  "aliases": ["my brand"],
  "threshold": 0.86
}
```

Recommendations:

- use a clean PNG/SVG-rendered logo with transparency;
- crop tightly to the logo, keep the original aspect ratio;
- use 300–800 px on the long side;
- one logo per file; avoid a whole brand guideline page;
- set a higher threshold (0.88–0.92) for simple geometric marks;
- include your own authorized brands, not third-party copyrighted artwork.

Run:

```bash
python -m novacomply.imagecheck detect \
  --image product.jpg \
  --logo-index path/to/manifest.json
```

or set `NOVACOMPLY_LOGO_INDEX`.

## How matching works

1. Load references and composite transparency on white.
2. Build a grayscale query (max 960 px) and pad edges.
3. Multi-scale template proposals (0.45–1.8×), masked by alpha.
4. Refine the best proposal with small scale/offset steps.
5. Score with masked Pearson correlation.
6. Reject flat patches, low edge density, bad area ratios and overlapping boxes.
7. Emit a `trademark_logo_visual` signal at or above the per-reference threshold.

The score is a similarity score, not a probability. A match at 0.85 is weaker
than one at 0.99. Both require human review.

## Limits

- rotation beyond a few degrees, perspective warp, heavy occlusion and very
  small logos can be missed;
- a wordmark is usually already covered by OCR, so the visual layer is most
  useful for symbol-only marks;
- a logo in a comparison chart or a "compatible with" table may be nominative;
- a match does not prove the seller is unlicensed.

## Licence hygiene

Do not publish a pack containing copyrighted characters, stock previews or
third-party logo artwork without permission. For a public skill, keep only
public-domain or internally owned references, and record the source and licence
in the manifest.
