# Legal and operational boundaries

## What this skill verifies

- the document type matches the requirement;
- the issuer **role** matches the required role (manufacturer, importer, US
  responsible party, accredited lab, TCB, rights owner, insurer);
- issue/expiry/max-age and version;
- the document covers the SKU's model and site;
- the document text is consistent with the listing and required sections.

## What it cannot verify

- whether a certificate is genuine;
- whether a lab/TCB/notified body is currently accredited (NANDO, CPSC, FCC,
  FDA databases need separate checks);
- whether the brand authorization chain is valid;
- whether the product is legally compliant;
- whether the marketplace will accept the document.

## Regulatory change

The requirement catalog is a draft. CPSC e-filing, FCC lab recognition, UFLPA
guidance, Amazon template requirements and EU responsible-person rules change.
Every requirement carries `source_note`; re-check the official source and
effective date before using it operationally.

## Synthetic documents

`--generate` writes clearly watermarked files:

```text
SYNTHETIC TEST FIXTURE — NOT A REAL CERTIFICATE —
NOT VALID FOR PLATFORM SUBMISSION
```

They are only for testing. Do not submit them to a marketplace, a laboratory, a
customs broker, or a customer. Do not replace the watermark or the synthetic
issuer name.

## Responsibility

The seller/importer remains responsible for the accuracy and validity of the
documents. This skill is an evidence checklist and formal verifier, not a
lawyer, laboratory, notified body or marketplace.
