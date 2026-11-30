---
name: mopc-paid-media-strategy
description: "Verified market/business facts and paid-media strategy for MOPC Network, from the user's commissioned site-audit research and femudesign's own reports"
metadata: 
  node_type: memory
  type: project
  originSessionId: 7e65846a-0377-4160-963d-3071d45af11b
  modified: 2026-09-06T00:45:35.498Z
---

Facts below are drawn mainly from the user's own commissioned research (`MOPC Network →
Claude research`, three-way AI comparison — see [[mopc-source-trust-hierarchy]] for the
tier note) plus femudesign's GA4/Ads dashboard PDFs in `Reports`. Treat pricing/site-UX
claims as "verified against the live site as of late Aug 2026," not eternally fixed —
recheck before quoting in new ad copy.

**Products & verified pricing** (re-verified directly against the live site 2026-09-05,
superseding the earlier third-tier research draft):
- MOPC FibreFirst: **1.0 Gbps $65/mo, 2.5 Gbps $115/mo**, both symmetrical. The user said
  the earlier-flagged install-fee "contradiction" wasn't a real bug, but direct
  verification the same day found it still is one, on three different live pages:
  - `/mopc-fibrefirst/` product page: both plan cards explicitly list "+ $99 installation
    fee" as a line item.
  - `/faq/` page: fibre install "comes at no extra cost to you for the first 150 meters."
  - Homepage: a dedicated "Fibre Installation" blurb says "comes at no extra cost to
    you" (as distinct from a separate "Wireless Installation... $99" blurb).
  - **Net: genuinely unresolved even after verification** — could be "free up to 150m,
    $99 beyond that" (FAQ's wording would support this reading) with the product-page
    card just poorly worded, or the product page could be the current truth and FAQ/
    homepage are stale copy. Don't state a fibre install price in ad copy without
    checking with femudesign/the client directly first.
- MOPC FirstHome Wireless: confirmed 4 tiers on `/mopc-firsthome-wireless/`, $99 install
  flat across all of them — **FirstHome 25** $49/mo, **FirstHome 50** $79/mo,
  **FirstHome 150** $75/mo, **FirstHome 350** $99/mo. The 50 Mbps > 150 Mbps price
  inversion is real and live, verified directly — not a research-draft error. Per the
  user, don't call this a "bug" (e.g. legacy/grandfathered pricing is a plausible
  reason) — but still lead ad copy with 150 Mbps/$75 as the objectively better offer at
  that price point.
- Business: Pro 150 $79.95/mo, Pro Gigabit $149.95/mo, Static Pro 150 $149.95/mo — all
  3-year terms.
- Affordable Access Plan: $34.99/mo for eligible low-income households (council-set rate;
  eligibility = primary residence in serviced area, property taxes not in arrears, income
  below a threshold — ads must carry these conditions, not just the price).
- Referral: $50 Amazon.ca gift card to each party (not "$50/$25 credits" as one AI draft
  guessed).

**Market context:**
- Addressable market ~21,000 rural residents in Pictou County, NS — excludes the towns of
  New Glasgow, Stellarton, Pictou, Westville, Trenton (those aren't in MOPC's service
  area). This is a small market: Google search volume caps quickly, Meta carries reach.
- CAO Brian Cullen's stated goal: **≥40% take-rate of the 12,000 homes in the service
  area** (~4,800 subscribers). As of Nov 2023, adoption was ~18% of the first 4,700 homes
  passed. Network could eventually reach 9,000 homes with fibre, 3,000 with wireless.
  **Campaign KPI should be cost-per-installed-customer toward this take-rate target, not
  raw lead volume.**
- Competitors/switcher opportunities: Bell, Xplore, EastLink/Rogers-Seaside, TekSavvy,
  Starlink. EastLink discontinued "Rural Connect" effective Dec 1, 2024 — a switcher
  opportunity window.
- Trust headwind: CBC reported the project running over time and over budget; ads need to
  show proof-of-life (real installs, real neighbours), not just claims.
- Social proof: Facebook 621 likes (~50 "talking about this"); the Municipality of Pictou
  County's own FB page has 8,323 likes — worth pursuing partnership-ads/branded-content
  permission to run ads from that larger handle. Instagram is unverifiable (blocks
  automated access).

**Site UX problems on record (fix before sending paid traffic):**
- Primary CTA dead-ends: most buttons point to `/check-availability/`, which renders only
  a news feed (six press releases), no actual address-checker widget. **Reconfirmed by
  direct fetch 2026-09-05** — still true, not a stale research claim. Page does show a
  live notice: "We are experiencing increased demand for services... installation times
  are currently longer than usual."
- Lead form (`/fibrefirst-sign-up/`) is a Zoho webform exposing an internal "Lead Source"
  dropdown to the public, no city/postal qualifying field, no visible CASL consent, no
  thank-you URL for conversion tracking.
- Homepage trust counters render as literal zeros ("SATISFIED CUSTOMERS 0 K+") and the
  testimonials section has no actual testimonials in it.
- Naming drift: brand guide says "MOPC Fibre First / First Home Wireless"; live site says
  "FibreFirst / FirstHome Wireless" — standardize on the site spelling for new work.

**Recommended channel strategy** (from the "Claude approach to socials" doc — the
research verdict rated this the most-verified of the three drafts):
- Budget split to start: Meta 45% / Google Search 30% / YouTube 25% (an earlier, simpler
  two-channel version used 60/40 Meta/Google — the three-channel split supersedes it).
- Skip Performance Max initially — county-scale geo is too small, risks spend leakage
  against the municipality's own "MOPC" branding.
- A file named `MOPC_Paid_Media_Plan_6k_Sept2026` exists (`Marketing → Paid Campaigns →
  Meta`, as a Drive shortcut) whose filename implies a **~$6,000 September 2026 paid
  media budget** — the shortcut couldn't be resolved to read its actual content this
  session, so treat the $6k figure as an inferred/unconfirmed hint, not a fact, until
  read directly or confirmed with the user.

**Why this matters:** this is the business/strategy context behind any ad-copy, targeting,
or campaign-structure work for MOPC — pulling from here avoids re-deriving verified facts
(and their caveats) from scratch each session.
