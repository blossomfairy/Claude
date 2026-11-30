---
name: mopc-source-trust-hierarchy
description: "Which MOPC Network sources are authoritative vs. need verification, for the video-editor pipeline and any MOPC social/marketing work"
metadata: 
  node_type: memory
  type: project
  originSessionId: fdf9ba8e-0889-4509-adca-68eacb1d735a
  modified: 2026-09-06T00:42:31.461Z
---

For the MOPC Network project (Pictou County rural internet provider; social media
campaign + AI video-editing pipeline at `~/video-editor` in WSL Ubuntu):

- **femudesign@gmail.com-owned files in Google Drive are high-confidence / authoritative.**
  The user confirmed femudesign is provided by / represents the company itself, so their
  content (calendars, the Audience Playbook, Brand Style Guide, radio scripts, paid
  media plans, GA4/Ads reports, the Reel Cut Plan) should be treated as source-of-truth,
  not agency work product to second-guess.
  - **One exception:** `MOPC_Logo_Colour_Black.svg` (the solid black/mono logo variant)
    was made by femudesign itself, not handed over by the company — treat it as a
    derivative convenience asset, lower authority than the colour/white logo files,
    which *are* company-provided. See [[mopc-brand-facts]] for the full logo/colour
    provenance detail.
- **Loose "for Claude" research `.txt` files the user drops in `C:\Users\diaba\Downloads`
  are lower-confidence.** These are ad-hoc AI-research summaries (some with citation
  brackets like `[1]`), not femudesign-authored. They've contained real errors before
  (a wrong "33% of Pictou County are seniors" stat contradicting the verified 26%
  census figure; an unverified "Senior Valet is completely free" claim). Always
  cross-check anything from these files against femudesign's Drive content or the
  user's direct confirmation before treating it as fact.

**Why this matters:** don't apply blanket skepticism to femudesign's Drive files the
way early exploration did — they are the trusted baseline. Reserve verification effort
for the Downloads research `.txt` files instead.

- **A third tier exists: the user's own "Claude research" subfolder**, nested *inside*
  femudesign's shared `MOPC Network` folder (`MOPC Network → Claude research`). These are
  five docs — three competing AI drafts (Gemini, Grok, a Claude analysis) plus the user's
  own verdict doc and a phased paid-media plan — commissioned by the user, not
  femudesign-authored. The verdict doc itself already rates them: the Claude analysis is
  "the only one built on verified site data," Grok has "the strongest strategic thinking
  ... but 6 unverified/incorrect facts," Gemini is "generic ... no audit." Treat this
  folder's factual claims (pricing, site UX bugs, social stats) as verified-against-the-
  live-site-at-the-time only where the verdict doc says so — see [[mopc-paid-media-strategy]]
  for what's actually load-bearing from it.

- **Resolved 2026-09-05: two different September content calendars existed, both under
  `MOPC Network`** — the user confirmed femudesign's is the correct one:
  - `September/MOPC_September_2026_WORKING` (femudesign-owned, in the dated `September`
    subfolder) — **this is the live, correct September plan.** Covers only days 17, 18,
    21, 22, 24, 25, 28, 30; day 21 is captioned "MOPC General video," day 28 is a
    "Testimonial / Sharon" post, day 30 covers the National Day for Truth and
    Reconciliation.
  - `updated _Copy of MOPC_September_2026_FOR_REVIEW.xlsx` (user-owned, sits loose at
    Drive root, not inside the dated folder) — **superseded/not current**, per the user.
    Covered the full month (days 1–30) with different content on overlapping days and
    different reel-file prefixes (`MOPC_S4_`, `MOPC_S7_`, `MOPC_R4_`, `MOPC_R6_`,
    `MOPC_O4_`, `MOPC_O6_`, `MOPC_S6_`) — don't build against this version.
  - **General rule this confirms:** on any future WORKING-vs-user's-own-copy conflict for
    MOPC content, default to femudesign's version as current unless the user says
    otherwise — consistent with the broader authority rule above.
