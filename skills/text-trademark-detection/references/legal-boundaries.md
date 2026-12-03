# Legal boundaries

This skill is a screening aid. It is not legal advice and does not create a
lawyer-client relationship.

## What a match means

A match means: the text contains a word or phrase that appears in a real
trademark record in the covered register slice. That is a fact.

A match does **not** by itself mean infringement. Under US law, the core test is
whether use in commerce is likely to cause confusion, mistake or deception
(15 U.S.C. § 1114). Courts look at factors such as:

- similarity of the marks in appearance, sound and meaning;
- relatedness of the goods or services;
- strength / fame of the earlier mark;
- channels of trade and likely buyers;
- intent;
- actual confusion;
- cost and care of the purchase.

None of those factors is computed by this skill. The score only orders
candidates for human review.

## What a miss means

A miss means: no match in the covered slice, or the region is not covered. It is
**not** a clearance. Reasons a miss can still be risky:

- the mark is not in the curated snapshot and live lookup was not run;
- the mark is registered in a region we do not cover;
- the mark is unregistered but protected by common-law use;
- the risk is a design/logo mark, trade dress, patent or copyright;
- the listing uses a confusingly similar variant that the fuzzy matcher did not
  reach;
- the relevant goods/services are outside the Nice classes we score.

Always report the coverage note with the result.

## Compatibility and nominative use

Phrases such as "compatible with X", "replacement for X" or "for X" can be
nominative fair use. The detector caps them low, but that is not a safe harbour
by itself. A listing should:

- use the other brand only as much as needed to identify the compatible product;
- not use the other party's logo or stylised mark;
- not suggest sponsorship, endorsement or official compatibility certification;
- not make the other brand the most prominent element of the title.

## Certification marks

`BLUETOOTH`, `USB-C`, `WI-FI`, `HDMI` and `QI` are certification or standards
marks. Their owners license compliant use. A bare word in a compliant listing is
not automatically a violation, but the logo, the specification and the
authorised-use rules are separate questions. This skill only sees text.

## Human review

Escalate to a human (ideally IP counsel) when:

- a high-risk candidate is alive and in a relevant class;
- the listing uses a famous mark in the title;
- the mark is a house brand of a marketplace or a direct competitor;
- the seller claims a licence but cannot produce it;
- the listing is already subject to a complaint or TRO.

## Required disclaimer

When reporting results to a user, include:

> 这是基于已覆盖法域的商标注册簿初筛，不是侵权认定或法律意见。
> 命中不代表必然侵权，未命中也不代表可以安全使用。
