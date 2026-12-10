# Document requirement catalog (draft)

> Source: `data/documents/document_requirements.json`.
>
> This is a discussion draft for formal screening, not a legal opinion. Trigger
> conditions, effective dates, issuer qualification and platform acceptance
> change; verify against the current official text and the seller's backend.

| ID | Document | Usually issued by | Trigger | Key checks |
|---|---|---|---|---|
| CPC | Children's Product Certificate | Importer or manufacturer | children product | each applicable rule, manufacture/test date, lab, contact |
| GCC | General Certificate of Conformity | Importer or manufacturer | general consumer product under CPSC rules | rules, manufacture/test date |
| FCC_SDOC | FCC Supplier's Declaration of Conformity | US responsible party | unintentional radiator | US responsible party, compliance statement |
| FCC_ID | FCC Certification | Accredited lab + TCB | intentional radiator (Bluetooth/Wi-Fi) | FCC ID, grantee, lab/TCB |
| SDS | Safety Data Sheet | Manufacturer | chemical/hazardous product | 16 sections, GHS, revision date, listing match |
| UN38_3 | UN38.3 summary/report | Battery manufacturer/distributor | lithium battery | T1–T8, battery model |
| TEST_REPORT | Product test report | Accredited lab | performance/safety claim | standard, sample, test date, result |
| BRAND_AUTHORIZATION | Brand/asset authorization | Rights owner | non-owned brand / third-party asset | owner, licensee, scope, territory |
| UFLPA | Supply-chain traceability pack | Supplier/importer | high-risk material/origin | supplier chain, invoice, BOL, production records |
| BATTERY_EXEMPTION | Battery/no harmful chemicals exemption | Seller/supplier | battery/chemical | current platform template, eligibility |
| LABEL_MANUAL | Label, warning, manual | Seller/manufacturer | warning/language requirement | warnings, language, importer |
| PURCHASE_INVOICE | Purchase invoice / supply proof | Supplier | authenticity/authorized reseller | date, quantity, product identity |
| INSURANCE | Product liability insurance | Insurer | sales threshold/category | insured, coverage, territory, validity |
| FDA_REGISTRATION | FDA registration / 510(k) | FDA/manufacturer | medical/food/cosmetic | registration number, establishment |
| CE_DOC | EU Declaration of Conformity | Manufacturer/authorized representative | EU market | directives, standards, EU responsible person |

## Five gates

1. Type;
2. issuer role;
3. validity/version;
4. model/site scope;
5. content consistency with the listing.

## Status semantics

- `missing`: no document registered.
- `registered_unverified`: document exists but has warnings/unknowns.
- `verified`: formal five-gate pass only.
- `failed`: type/scope/content/required field failure.
- `expired`: expiry or max-age failure.

A `verified` result does **not** mean the certificate is authentic, the lab is
accredited, or the product is legally compliant.
