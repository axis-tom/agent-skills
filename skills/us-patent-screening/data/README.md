# Patent snapshot data

`patents_us.json` (212 US utility/design records) is generated from public
Google Patents pages on 2026-12-03.

The release workflow downloads it before packaging:

```text
https://novacomply.mira-wlyl5698.workers.dev/skills/data/patents_us.json
```

For a local clone, download the same file into this directory:

```bash
curl -fsSL https://novacomply.mira-wlyl5698.workers.dev/skills/data/patents_us.json \
  -o skills/us-patent-screening/data/patents_us.json
```

The snapshot is not exhaustive and is not legal advice. See
[`references/coverage.md`](../references/coverage.md).
