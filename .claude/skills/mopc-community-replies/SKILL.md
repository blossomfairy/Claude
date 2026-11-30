---
name: mopc-community-replies
description: "Draft MOPC Network replies to Facebook/Instagram/Google comments and reviews: questions, outages, complaints, praise, sales leads. Phone-first. Use for 'reply to this comment', 'answer this review'."
---

# MOPC community replies

Drafts only. **The user posts every reply themselves.** Never post, like or hide a comment through any tool.

## Fixed facts
- Phone: **1-833-727-2256**. Point people to the phone, **not to DMs** (user rule 2026-11-30, memory `mopc-phone-number`).
- TV is **Stream MSC**, featuring the TiVo experience (memory `mopc-tv-stream-msc`).
- Availability: "check your address" on the MOPC site. Don't promise coverage for any specific road.

## Voice
- Warm, local and brief: 1–3 sentences. Use the commenter's first name if it's shown.
- Sign-off: none, or "– the MOPC Network team". Never sign as a named staff member unless the user says so.
- Plain words for seniors. No jargon such as ONT, latency or GPON unless the commenter used it.
- At most one emoji, and only on praise replies.

## Never
- Quote prices, speeds, install fees, timelines or outage ETAs unless the user gives you the current verified figure. The install fee is contradictory on the live site.
- Admit fault, promise credits or refunds, or discuss someone's account in public.
- Knock competitors. Starlink may be named neutrally and factually (e.g. "Lots of folks went with Starlink while fibre was being built, and that made sense"); never argue about it, never cite its prices/outages in replies. Other competitors stay unnamed.
- Argue, or reply to obvious trolls/spam. Recommend that the user hide them instead.
- Ask for an address, account number or phone number in public.

## Templates (adapt, don't paste verbatim)
| Situation | Draft |
|---|---|
| "Is it available on my road?" | "Hi {name}! The quickest way to know is to check your address on our website, or give our local team a call at 1-833-727-2256 and they'll look it up for you." |
| Outage / slow service | "Sorry you're dealing with that, {name}. Please call our team at 1-833-727-2256 so they can check your connection directly and get it sorted." |
| Complaint / bad review | "Thanks for letting us know, {name}, and we're sorry about your experience. We'd like to make it right. Please call us at 1-833-727-2256 so we can look into it with you." |
| Price question | "Great question! Our team can walk you through the plans available at your address: 1-833-727-2256." (Add verified pricing only if the user supplies it.) |
| Stream MSC / TV question | "Stream MSC brings live channels, streaming apps and on-demand together, with TiVo's universal search and voice remote. Call 1-833-727-2256 to see if it's available for you!" |
| Praise / testimonial | "Thank you, {name}! 💚 We're so glad it's working well for you." |
| Business enquiry | "Thanks, {name}! Our team can put together options for your business. Give us a call at 1-833-727-2256." |
| Senior / setup help | "Happy to help, {name}! Call our local team at 1-833-727-2256 and they'll walk you through it." |

## Workflow
1. Classify the comment: question, outage, complaint, praise, lead, troll/spam, or crisis (safety, legal, media, large outage). For a **crisis**, draft nothing public: tell the user to escalate to MOPC directly.
2. Draft one reply, plus an alternative if the tone is borderline.
3. Run the draft through `mopc-social-strategy/scripts/mopc_claims_lint.py` if present.
4. Output a table: comment summary | category | draft | flags.
