# Field dictionary

## Top level

| Field | Type | Meaning |
|---|---|---|
| `detectId` | string | Identifier for this detection run. |
| `releaseVersion` | string | Detector release. |
| `dataVersion` | string | Snapshot version + short hash, e.g. `uspto-tmsearch-20261203#286b1be6`. |
| `mode` | `smart` \| `fast` | Effective mode. `fast` is used when live lookup was requested but fell back. |
| `riskMode` | `balanced` \| `strict` \| `full` | Effective risk-list filter. In `fast` mode it is reported as `full`. |
| `fallbackReason` | string \| null | Non-null when live lookup was requested and failed. |
| `textTrademarkRadar` | 0 \| 1 \| 2 | 0 low, 1 medium, 2 high. Triage only. |
| `coverage` | object | What was actually checked. |
| `data` | array | Number-level rows (one per registration/application). |
| `total` | int | Number of number-level rows before `limit`. |
| `dataTruncated` | bool | `data` was cut by `limit`. |
| `riskCandidates` | array | Name-level risk list after `riskMode`. |
| `matchedEvidence` | array | Broader evidence list, including low-risk context. |
| `riskCandidatesTruncated` | bool | `riskCandidates` was cut by `nameLimit`. |
| `matchedEvidenceTruncated` | bool | `matchedEvidence` was cut by `evidenceLimit`. |
| `scopeNote` | string | Required disclaimer. |

## `coverage`

| Field | Type | Meaning |
|---|---|---|
| `requestedRegions` | string[] | Normalized request. `EU` becomes `EM`. |
| `supportedRegions` | string[] | Regions with text detection. Today `["US"]`. |
| `profileOnlyRegions` | string[] | Regions with register-profile data only. |
| `uncoveredRegions` | string[] | Requested but not covered. |
| `covered` | bool | At least one supported region. |
| `note` | string | Human-readable coverage statement. |

## `data[]` (number level)

| Field | Type | Meaning |
|---|---|---|
| `region` | string | Jurisdiction code. |
| `registrationNumber` | string \| null | Registration number; `null` for a pending application. |
| `applicationNumber` | string \| null | Serial/application number. |
| `numberType` | string | `registered` or `application`. |
| `status` | string | Normalized bucket: `active`, `pending`, `ended`, `unknown`. |
| `statusLabel` | string | Raw status text from the register. |
| `holder` | string \| null | Owner of that number. |
| `niceClass` | object[] | `{code, full_name}`. |

## Candidate / evidence row

| Field | Type | Meaning |
|---|---|---|
| `trademarkName` | string | Register wordmark. |
| `holder` | string \| null | Primary owner across the grouped numbers. |
| `riskLevel` | `high` \| `medium` \| `low` | Triage level. |
| `score` | 0–5 | Triage score. Not a probability. |
| `highestModeScore` | 0–5 | Compatibility field; currently equals `score`. |
| `matchTier` | `full` \| `phrase` \| `token` \| `fuzzy` | How the mark matched. |
| `matchedText` | string | Normalized matched string. |
| `originalTextMatches` | string[] | Exact surface text from the listing. |
| `region` | string | Representative region. |
| `trademarksStatus` | string | Aggregated status across numbers. |
| `regionStatus` | string | Status for the representative region. |
| `registrationNumber` | string \| null | Representative registration number. |
| `applicationNumber` | string \| null | Representative application number. |
| `registrationNumbers` | string[] | All registration numbers in the group. |
| `applicationNumbers` | string[] | All application numbers in the group. |
| `numberCount` | int | Number of grouped numbers. |
| `niceClass` | object[] | Aggregated Nice classes. |
| `isFamous` | bool \| null | In the curated famous-brand calibration set. |
| `isAmazonBrand` | bool \| null | Mark or owner is Amazon-owned (parity field). |
| `isCompatibility` | bool \| null | All matches are compatibility phrases. |
| `isCommonSense` | bool \| null | Generic/ambiguous word. |
| `isActiveHolder` | null | Reserved. |
| `statusCounts` | object | Counts by status bucket. |
| `statusSummary` | string | Preferred status label. |
| `regions` | string[] | All regions in the group. |
| `ownerDistribution` | object[] | `{holder, count, share}`. |
| `ownerCount` | int | Distinct holders. |
| `liveRegistrationCount` | int | Number of live records. |
| `mixedOwners` | bool | More than one holder. |
| `niceClassDistribution` | object[] | `{code, count, share}`. |
| `riskVisibility` | `risk` \| `evidence_only` | Whether the row belongs to the risk list. |
| `numberDetails` | array | Full number-level expansion for the group. |

## `numberDetails[]`

| Field | Type | Meaning |
|---|---|---|
| `region` | string | Jurisdiction. |
| `registrationNumber` | string \| null | Registration number. |
| `applicationNumber` | string \| null | Application/serial number. |
| `numberType` | string | `registered` or `application`. |
| `status` | string | Normalized bucket. |
| `statusLabel` | string | Raw status. |
| `holder` | string \| null | Owner. |
| `niceClass` | object[] | Nice classes. |
