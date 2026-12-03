---
name: text-trademark-detection
version: 1.0.2
description: Screen e-commerce listing text (title, bullets, description, backend keywords) against real registered trademark records. Use when the user asks for 商标检测, 商标风险, 品牌侵权筛查, 文字商标查询, listing 合规, trademark check, brand infringement, or "is this product name safe". Returns matched marks with registration numbers, holders, status, Nice classes, match evidence and a triage risk. It is a screening tool, not a legal opinion, and it never invents a clearance result.
---

# Text Trademark Detection

## What this skill does

It answers a narrow, checkable question:

> Does this listing text contain a word or phrase that is registered as a
> trademark in a jurisdiction we actually cover?

It does **not** answer "is this safe to sell". It returns real register facts
(serial/registration number, holder, status, Nice class), the exact text that
matched, a match tier and a 0–5 triage score. A human decides.

The detector is deterministic: same text + same snapshot → same result. There is
no LLM in the matching loop, so results are reproducible and auditable.

## When to use

Use it when the user wants to:

- scan a product title, five bullets or description before publishing;
- check whether a brand word or phrase is registered in the US;
- triage a listing that was flagged for brand infringement;
- compare a proposed product name with existing marks;
- batch-screen a catalog export.

Do **not** use it for:

- design/logo (graphic) trademarks — this skill is text only;
- patents, copyright or TRO;
- a final infringement or clearance opinion;
- jurisdictions marked as uncovered (today only `US` has text coverage).

## Quick start

From the `novacomply` project root:

```bash
# offline snapshot (fast, deterministic, no network)
python -m novacomply.trademark detect \
  --title "Apple AirPods Pro 2 wireless earbuds" \
  --regions US --no-live --pretty

# add a live USPTO lookup for terms not in the snapshot
python -m novacomply.trademark detect \
  --title "Apple AirPods Pro 2 wireless earbuds" \
  --regions US --live --pretty

# scan a full listing text from a file
python -m novacomply.trademark detect --file listing.txt --regions US --live
```

HTTP:

```bash
curl -X POST http://127.0.0.1:8000/v1/trademarks/detect \
  -H "Content-Type: application/json" \
  -d '{"productTitle":"Apple AirPods Pro","regions":["US"],"live":false}'
```

## Runtime prerequisite

The skill is a thin adapter over the `novacomply` package and its data files.
Run it from the repository root, or install the package
(`pip install -e /path/to/novacomply`) and set
`NOVACOMPLY_ROOT=/path/to/novacomply`. The zip does not bundle the register
snapshot; without the repo/package it cannot detect anything.

## Workflow

1. **Normalize input.** Put the title in `productTitle`; put bullets,
   description and backend search terms in `productText`. Do not rewrite the
   listing — the detector must see the real text.
2. **Choose coverage.** Pass `regions: ["US"]`. `EU` is accepted as an alias for
   `EM`, but text coverage for `EM` is not implemented yet; the response will say
   `covered: false` and `uncoveredRegions: ["EM"]`. Never report an uncovered
   region as clean.
3. **Read the radar first.** `textTrademarkRadar`: `2` high, `1` medium, `0` low.
4. **Read each candidate.** Check `riskLevel`, `score`, `matchTier`,
   `registrationNumbers`, `holder`, `trademarksStatus`, `niceClass`.
5. **Check the evidence.** `originalTextMatches` shows the exact surface text
   that matched. If it is a compatibility phrase ("compatible with X", "for X"),
   `isCompatibility` should be true and the score is capped low.
6. **Decide.** High/medium candidates go to a human. Low candidates are context,
   not clearance.

## How to read the result

| Field | Meaning |
|---|---|
| `textTrademarkRadar` | `2` high, `1` medium, `0` low. Not a probability. |
| `riskCandidates` | Name-level list after risk-mode filtering. |
| `matchedEvidence` | Broader evidence rows, including low-risk context. |
| `data` | Number-level expansion (one row per registration/application). |
| `coverage.covered` | Whether any requested region actually has text coverage. |
| `fallbackReason` | Non-null when a live lookup was requested and failed. Treat the result as partial and fail closed. |
| `score` | 0–5 triage score. See [risk-calibration](references/risk-calibration.md). |
| `matchTier` | `full`, `phrase`, `token`, `fuzzy`. |
| `isFamous` | Mark is in the curated famous-brand calibration set. |
| `isCommonSense` | Generic/ambiguous word; cannot be high risk alone. |
| `isCompatibility` | All matches are in a compatibility phrase. |

Risk mode:

- `balanced` (default): drop low candidates from `riskCandidates`, keep them in
  `matchedEvidence`.
- `strict`: keep only high candidates in `riskCandidates`.
- `full`: keep everything.

Detection mode:

- `smart` (default): local snapshot + live lookup when enabled + context
  calibration. It does **not** run an LLM re-rank; the score stays deterministic.
- `fast`: local snapshot only; forces `riskMode=full` in the response, matching
  the provider convention.

## Hard guardrails

1. **Never say "no risk".** Say "no match in the covered slice" and cite the
   coverage note. Absence from a curated snapshot is not evidence of
   registrability.
2. **Never say "infringement".** A register match is one factor. Likelihood of
   confusion depends on goods/services, similarity, fame, channels and actual
   use.
3. **Never hide coverage gaps.** If `covered` is false, stop and tell the user
   which regions were not checked.
4. **Never hide a live failure.** If `fallbackReason` is non-null, the result is
   partial; escalate to manual review.
5. **Never treat a certification mark as a normal brand.** `BLUETOOTH`, `USB-C`,
   `WI-FI`, `HDMI` and `QI` are certification/standards marks. Compliant use is
   licensed; bare appearance is not automatically a violation.
6. **Never treat "compatible with X" as a brand use.** It is nominative
   compatibility language, capped low, but the listing still must not use the
   other party's logo or imply endorsement.

## Data and refresh

- Source: USPTO Trademark Search public backend (`tmsearch.uspto.gov`), queried
  through `https://tmsearch.uspto.gov/prod-stage-v1-0-0/tmsearch`.
- Snapshot: `data/trademarks/us_marks.jsonl` + `.manifest.json` (SHA-256,
  fetch date, record count).
- Rebuild: `python scripts/build_trademark_seed.py --per-brand 6` (respect rate
  limits; use `--delay`).
- The snapshot is a curated slice for consumer-electronics listings, not a full
  register dump. Live mode fills gaps for the phrases it queries.

See [coverage](references/coverage.md) and [api](references/api.md).

## Example outputs

High:

```json
{
  "trademarkName": "AIRPODS",
  "riskLevel": "high",
  "score": 5,
  "matchTier": "full",
  "registrationNumbers": ["5268740"],
  "holder": "APPLE INC. (CORPORATION; CALIFORNIA, USA)",
  "trademarksStatus": "active",
  "originalTextMatches": ["AirPods"]
}
```

Compatibility (low, evidence only):

```json
{
  "trademarkName": "AIRPODS",
  "riskLevel": "low",
  "score": 1,
  "isCompatibility": true,
  "originalTextMatches": ["AirPods"]
}
```

## Files

- `references/api.md` — input/output contract.
- `references/risk-calibration.md` — scoring and adjustments.
- `references/coverage.md` — regions, source and refresh.
- `references/legal-boundaries.md` — what a match does and does not mean.
- `references/field-dictionary.md` — every output field.
- `scripts/detect.py` — thin wrapper that calls the project CLI.
