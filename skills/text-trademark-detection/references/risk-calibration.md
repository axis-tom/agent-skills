# Risk calibration

The score is a **triage score**, not an infringement probability. It orders
candidates so a human reads the most relevant rows first. Do not turn it into a
percentage.

## Match tiers

| Tier | Condition | Base |
|---|---|---:|
| `full` | Single-word mark equals a token in the text. | 5 |
| `phrase` | Multi-word mark appears as a contiguous phrase. | 4 |
| `token` | Every token of the mark appears, but not contiguously. | 3 |
| `fuzzy` | Single token similarity ≥ 0.86, or every token has a near neighbour ≥ 0.88. | 2 |

Comparison is on NFKC-normalized, case-folded text with punctuation folded to
spaces. `USB-C` and `USB C` compare equal.

## Adjustments

| Factor | Effect |
|---|---:|
| Mark is in the curated famous-brand set | +1 |
| Mark's Nice class intersects the listing category (9/35/28/42 for electronics) | +1 |
| Mark is alive and has a registration number | +1 |
| Mark is dead | −2 |
| Mark is generic / all tokens generic | −4 |
| Mark is a single-word ambiguous term (`apple`, `orange`, `shell`, `target`, ...) | cap at 3 |
| Mark is a certification mark (`BLUETOOTH`, `USB-C`, `WI-FI`, `HDMI`, `QI`, ...) | cap at 1 |
| Every match is in a compatibility phrase ("compatible with", "for", "适用于") | cap at 1 |

Final score is clamped to 0–5.

## Risk levels

| Level | Condition |
|---|---|
| `high` | score ≥ 4, mark alive, not common, not compatibility |
| `medium` | score ≥ 2 and not a generic word below 3 |
| `low` | everything else |

`textTrademarkRadar`:

- `2` if any risk candidate is high;
- `1` if any is medium;
- `0` otherwise.

## Why the caps exist

- **Generic words.** `WIRELESS`, `EARBUDS`, `CASE` are product vocabulary. They
  may appear in a register (often as part of a composite mark), but they cannot
  carry a high-risk finding alone.
- **Ambiguous famous words.** `APPLE` is both a fruit and a famous mark. Alone it
  is capped at medium. `APPLE AIRPODS` and `AIRPODS` still score high.
- **Certification marks.** `BLUETOOTH SIG` licenses compliant use. The word
  `Bluetooth` in a compliant listing is not a brand infringement signal. The
  stylised logo is a different question and is out of scope for text detection.
- **Compatibility.** "Compatible with AirPods" is nominative use. It is capped
  low, but the listing must not use the other party's logo or imply endorsement.

## What the score does not include

- Actual confusion evidence, survey data or court decisions.
- Whether the goods/services are related beyond Nice class.
- Whether the mark is inherently distinctive or merely descriptive.
- Whether the seller has a licence, distributor agreement or first-sale right.
- Unregistered common-law rights, trade dress or design marks.

Those require a lawyer and the actual business facts.
