# EU policy map

Market pack: `EU-Amazon` (`data/markets/eu-amazon.json`).

Policy files: `data/markets/eu-amazon/policies/*.md` plus the shared US
platform file `AMZ-LISTING-STANDARDS.md`.
Rules: `data/rules/consumer_electronics_us.json` + `data/markets/eu-amazon/rules.json`.

| Policy ID | Source | Risk action | Catches |
|---|---|---|---|
| `EU-GPSR` | Regulation (EU) 2023/988, Art. 5 & 9 | `review` | Unsafe product; missing risk analysis / technical file; unsupported safety claims. |
| `EU-GPSR-DISTANCE` | Regulation (EU) 2023/988, Art. 19 | `review` | Online listing missing manufacturer / EU responsible person, product identification or warnings. |
| `EU-RED` | Directive 2014/53/EU, Art. 3(1) | `review` | Radio equipment safety, EMC and spectrum claims without conformity evidence. |
| `EU-ROHS` | Directive 2011/65/EU, Art. 4(1) | `review` | Restricted substances; "lead-free" / "eco material" without test evidence. |
| `EU-WEEE` | Directive 2012/19/EU, Art. 5(2) | `review` | Producer registration, free take-back, "WEEE registered" claims. |
| `EU-ENERGY-LABEL` | Regulation (EU) 2017/1369, Art. 3(1) | `review` | Missing/incorrect energy label or EPREL data; invented A+++ class. |
| `EU-CE-MARKING` | Regulation (EC) 765/2008, Art. 30 | `block` | CE affixed by the wrong party, on the wrong product, or with no conformity evidence. |
| `EU-GREEN-CLAIMS` | Directive (EU) 2024/825, Annex I | `block` | Generic environmental claims; whole-product claims for one green aspect; offset-only "climate neutral". |

## Key excerpts

- **GPSR Art. 5:** "Economic operators shall place or make available on the
  market only safe products."
- **GPSR Art. 9(1):** "When placing their products on the market, manufacturers
  shall ensure that those products have been designed and manufactured in
  accordance with the general safety requirement laid down in Article 5."
- **GPSR Art. 19:** "Where economic operators make products available on the
  market online or through other means of distance sales, the offer of those
  products shall clearly and visibly indicate at least the following
  information: (a) name, registered trade name or registered trade mark of the
  manufacturer, as well as the postal and electronic address at which they can
  be contacted;"
- **RED Art. 3(1):** "Radio equipment shall be constructed so as to ensure: (a)
  the protection of health and safety of persons and of domestic animals and the
  protection of property..."
- **RoHS Art. 4(1):** "Member States shall ensure that EEE placed on the market,
  including cables and spare parts for its repair, its reuse, updating of its
  functionalities or upgrading of its capacity, does not contain the substances
  listed in Annex II."
- **WEEE Art. 5(2):** "For WEEE from private households, Member States shall
  ensure that: (a) systems are set up allowing final holders and distributors to
  return such waste at least free of charge."
- **Energy labelling Art. 3(1):** "The supplier shall ensure that products that
  are placed on the market are accompanied, for each individual unit, free of
  charge, with accurate printed labels and with product information sheets..."
- **CE marking Art. 30(1):** "The CE marking shall be affixed only by the
  manufacturer or his authorised representative."
- **Green claims Annex I 4a:** "Making a generic environmental claim for which
  the trader is not able to demonstrate recognised excellent environmental
  performance relevant to the claim."

## Notes

- GPSR applies from 13 December 2024.
- Member-state transposition can add national requirements (WEEE, packaging,
  language). This pack does not model every member state.
- CE is not a "certification" issued by an authority; it is a manufacturer's
  declaration backed by conformity assessment.
- The EU green-claims directive amends the Unfair Commercial Practices
  Directive; enforcement and guidance are still developing.
