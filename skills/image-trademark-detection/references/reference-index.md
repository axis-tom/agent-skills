# Reference image library (pHash)

This layer detects **exact or near-duplicate full images** against a library you
control. It is not a general copyright detector. Use it for:

- your own catalog and prior listings (detect a competitor reusing your image);
- known stock previews or purchased assets;
- a curated list of works that must not be reused.

## Manifest

JSON array or JSONL. Relative paths resolve from the manifest directory.

```json
[
  {
    "id": "catalog-001",
    "title": "NovaSound Pro main image",
    "path": "images/catalog-001.jpg",
    "rights_holder": "NovaSound",
    "category": "own-catalog",
    "license": "owned",
    "source_url": "https://example.com/catalog-001"
  }
]
```

| Field | Required | Meaning |
|---|---|---|
| `id` | no | stable id (defaults to filename) |
| `title` | no | human label |
| `path` | yes | image file |
| `rights_holder` | no | owner/claimant |
| `category` | no | `own-catalog`, `stock`, `artwork`, ... |
| `license` | no | licence note |
| `source_url` | no | source page |

Run:

```bash
python -m novacomply.imagecheck detect \
  --image supplier.jpg \
  --reference-index data/images/references.json \
  --logo-index data/images/logos/manifest.json
```

or set `NOVACOMPLY_REFERENCE_INDEX`.

## How it works

- 32×32 grayscale DCT pHash (64-bit).
- Aspect ratio within ~20% (log ratio) is required.
- Hamming distance ≤ 4 → high; 5–10 → medium.
- The match reports the reference id/title/rights holder and distance.

## Limits

- A character or logo pasted into a new scene will not match the full-image
  hash unless you add a cropped reference.
- A crop, rotation, heavy edit or strong color change may miss.
- A pHash match proves similarity, not ownership. Check the reference source,
  distance and licence.
- Do not add copyrighted references to a public pack without permission.
