# Coverage and data provenance

## Text coverage

| Region | Code | Status |
|---|---|---|
| United States | `US` | Text detection supported. |
| European Union | `EM` (`EU` alias) | **Not supported for text detection yet.** Returned as uncovered. |
| Russia | `RU` | Register-profile only in the provider contract; not implemented here. |

Anything else is returned in `uncoveredRegions`. `covered` is true only when at
least one requested region is in `supportedRegions`.

**Never treat `covered: false` as a pass.** It means "we did not check".

## Data sources

The US snapshot is built from the public USPTO Trademark Search backend:

- UI: `https://tmsearch.uspto.gov/search/search-results`
- Query endpoint used by the UI: `https://tmsearch.uspto.gov/prod-stage-v1-0-0/tmsearch`
- No API key is required for this read path.
- It is an internal, undocumented endpoint. It can change or rate-limit without
  notice. The adapter treats HTTP 403/429/5xx and timeouts as
  `UpstreamUnavailable`, never as "no matches".

Each record keeps the real serial number, registration number, owner, status,
Nice class and mark type. The snapshot manifest records:

- `fetched_at`
- `records`
- `sha256`
- `data_version`
- source URL and a note that the snapshot is curated, not complete.

## Snapshot vs live

**Snapshot** (`live=false`, default in tests and offline use)

- Fast and deterministic.
- Covers the curated consumer-electronics slice in
  `data/trademarks/us_marks.jsonl`.
- A miss means "not in this slice", not "not registered".

**Live** (`live=true` or `NOVACOMPLY_TRADEMARK_LIVE=1`)

- Extracts candidate phrases from the listing, queries USPTO for terms not
  already covered, and caches results in SQLite.
- Still bounded: it queries a limited number of phrases per request, not the
  whole register.
- If the live call fails, `fallbackReason` is set and `mode` becomes `fast`. The
  review pipeline turns that into `manual_review`, not `pass`.

## Refresh

```bash
# full rebuild (respect the site; 1-2s between requests)
python scripts/build_trademark_seed.py --per-brand 6 --delay 2.0 --no-merge

# add new records without dropping existing ones
python scripts/build_trademark_seed.py --per-brand 6 --delay 2.0
```

The builder merges by serial number and rewrites the manifest. Commit the JSONL
and manifest together so `dataVersion` changes atomically.

## Why not a full register dump

- The full USPTO register is millions of records and changes daily.
- Bulk files require an account / API key and a non-trivial ingestion pipeline.
- A curated slice plus live lookup gives useful, honest coverage for a listing
  screening workflow without pretending to be a clearance database.

If you need full coverage, plug an official bulk source or a licensed provider
into `MarkRecord` and keep the matcher unchanged.
