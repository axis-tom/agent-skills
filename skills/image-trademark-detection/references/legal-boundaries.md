# Legal boundaries

This skill is an **advisory image screening tool**, not a legal opinion.

## What a signal means

| Signal | It means | It does not mean |
|---|---|---|
| OCR text matches a US mark | the same word/phrase appears in a register slice | the use is infringing; the mark is valid in your goods class; you lack a licence |
| Local logo template matches | a reference logo is visually similar in this image | the logo is used as a source identifier; the use is unlicensed |
| Character name/visual | a recognizable character/franchise appears | the image is unlicensed; a fan-art exception applies |
| Stock watermark | the file looks like a preview | the seller has no licence |
| Rights metadata | the file carries a copyright/credit field | the named owner has not authorised the seller |
| Reverse image match | the image appears elsewhere | the seller copied it; the other page is the original |
| pHash reference match | the image is nearly identical to a known asset | the reference owner has not licensed it |

## What the absence of a signal means

Nothing about authorization. It means:

- the layers that ran did not return a medium/high signal;
- the image may still be unlicensed, misattributed, or infringe in a way the
  layers cannot see;
- the register snapshot is a curated slice, not the full register;
- the logo pack covers 12 brands, not every brand;
- OCR may have missed small/stylized text;
- reverse search may have no index coverage;
- the vision model may have missed or hallucinated a logo.

Never write "this image is safe", "no copyright", "cleared", or "licensed".
Use "no medium/high signal in the covered layers; manual verification required".

## Trademark specifics

- A trademark is a source identifier, not a copyright. The same image can raise
  both issues independently.
- Compatibility/resale/editorial uses can be nominative. The goods, channel,
  prominence and likelihood of confusion matter.
- A registered word mark may be descriptive, generic, dead, or registered in an
  unrelated Nice class. The text matcher reports the class and status; a human
  must weigh them.
- A logo can be protected by copyright and trademark simultaneously.
- Trade dress (product shape, colour, packaging) is not modelled.

## Copyright specifics

- Copyright protects the expression, not the idea. A character's visual design,
  artwork, photo and text can each be protected.
- A stock watermark is not proof of ownership; it is a strong sign the file is a
  preview. The licensed original is still required.
- Public domain status depends on the work, author, publication date and
  jurisdiction. The built-in logo pack only uses files marked public domain on
  Wikimedia Commons, but that does not grant trademark rights.
- A model release / right of publicity is separate from copyright. The skill
  only flags "recognizable person" and does not identify anyone.
- AI-generated images can raise training-data, style-imitation and platform
  disclosure issues that this tool does not resolve.

## Jurisdiction

- Text trademark coverage: **US only**.
- Copyright and image layers are not jurisdiction-specific; the legal analysis
  is.
- Marketplace policies (Amazon, eBay, Etsy, TikTok Shop, etc.) are not modelled
  here. Check the seller centre for the current image policy.

## Privacy and security

- Remote URLs pass an SSRF guard (no loopback/private/link-local hosts).
- Content is bounded by byte and pixel limits.
- EXIF GPS is surfaced as a privacy note; strip it before publishing.
- Do not send confidential product images to an external vision/reverse provider
  without checking the provider's data-retention terms.
- The skill does not persist image bytes; reports contain hashes and evidence.

## Escalation

Escalate to a human when:

- any high/medium signal appears;
- coverage is incomplete;
- a provider fails;
- the image is a supplier asset without a written licence;
- the image contains a character, celebrity or artwork;
- the product is branded, certified or sold in a regulated category.

A lawyer, the brand owner, the marketplace or a notified body may be needed. The
skill cannot make that decision.
