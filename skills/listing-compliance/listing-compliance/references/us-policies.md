# US policy map

Market pack: `US-Amazon` (`data/markets/us-amazon.json`).

Policy files: `data/markets/us-amazon/policies/*.md`.
Rules: `data/rules/consumer_electronics_us.json`.

| Policy ID | Source | Risk action | Catches |
|---|---|---|---|
| `FTC-ACT-5` | 15 U.S.C. § 45(a)(1) | `block` | Deceptive or unsubstantiated claims; absolute claims; empty promises. |
| `FTC-GREEN-GUIDES` | 16 CFR Part 260 | `block` | "Eco-friendly", "carbon neutral", "100% recyclable", "zero pollution" without a reasonable basis. |
| `FTC-MADE-IN-USA` | 16 CFR Part 323 | `block` | "Made in USA" / "美国制造" without the origin test. |
| `FDA-DEVICE-CLAIM` | 21 U.S.C. § 321(h) | `block` | Treat/cure/prevent disease, "medical grade", insomnia claims, fake FDA registration. |
| `FCC-RF-DEVICE` | 47 CFR 15.19 | `review` | Missing or misleading Part 15 statement; "FCC approved". |
| `CA-PROP65` | Cal. Health & Safety Code § 25249.6 | `review` | Missing chemical exposure warning. |
| `USPTO-TRADEMARK` | 15 U.S.C. § 1114 | `review` | Registered-mark match; likelihood of confusion is for a human. |
| `AMZ-LISTING-STANDARDS` | Amazon Seller Central (paraphrased) | `review` | Required fields, length, enum, URL format, off-platform contact, cross-field consistency. |

## Key excerpts

- **FTC Act:** "Unfair methods of competition in or affecting commerce, and
  unfair or deceptive acts or practices in or affecting commerce, are hereby
  declared unlawful."
- **Green Guides:** "It is deceptive to misrepresent, directly or by
  implication, that a product, package, or service offers a general
  environmental benefit."
- **Made in USA:** "to label any product as Made in the United States unless the
  final assembly or processing of the product occurs in the United States, all
  significant processing that goes into the product occurs in the United States,
  and all or virtually all ingredients or components of the product are made and
  sourced in the United States."
- **FDA device:** "intended for use in the diagnosis of disease or other
  conditions, or in the cure, mitigation, treatment, or prevention of disease,
  in man or other animals"
- **FCC Part 15:** "This device complies with part 15 of the FCC Rules.
  Operation is subject to the condition that this device does not cause harmful
  interference."
- **Prop 65:** "No person in the course of doing business shall knowingly and
  intentionally expose any individual to a chemical known to the state to cause
  cancer or reproductive toxicity without first giving clear and reasonable
  warning to such individual..."

## Notes

- The quotes are excerpts, not the full legal text. Read the `source_url` before
  relying on a policy in a dispute.
- `AMZ-LISTING-STANDARDS` is a paraphrase of platform guidance, not a verbatim
  copy. Field limits can change.
- This pack covers consumer electronics / Bluetooth earbuds. It does not cover
  food, drugs, cosmetics, children's products or batteries as separate regimes.
