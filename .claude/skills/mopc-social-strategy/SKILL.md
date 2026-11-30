---
name: mopc-social-strategy
description: "MOPC Network social strategy: pillars, personas, platform roles, cadence, Dec-Feb hooks, CTA and claim rules, claims lint. Use for 'what should MOPC post', 'MOPC content plan', 'check this claim'."
---

# MOPC Network social strategy

Sits above `mopc-content`. This skill decides **what to post, for whom, where and why**; `mopc-content`
holds voice, brand architecture, visual system and the persona table, and writes the copy. Do not repeat its
rules here; read it when writing.

Sources (trust order per `mopc-project-history/references/mopc-source-trust-hierarchy.md`): femudesign Drive files >
user confirmations > user's "Claude research" folder > loose research .txt. Facts below cite their source.
**UNVERIFIED** marks anything not confirmed by one of those.

## Goal stack
1. Availability-check completions at mopcnetwork.ca, judged as cost per installed subscriber toward the CAO's
   40 % take-rate of ~12,000 homes (paid-media-strategy). Not likes, not clicks.
2. Proof of life: real installs, real neighbours, the local team. CBC reported over-time/over-budget, so claims
   alone do not land (paid-media-strategy).
3. Retention/upsell for existing subscribers: Senior Valet, TELUS Health Medical Alert, referral, Stream MSC.

## Pillars (rotate; tag every post with one pillar + one persona)
| Pillar | What it shows | Main personas |
|---|---|---|
| Local team / install arc | Truck arrival, tech at the door, hands-on work, connected moment | Bob, Olivia, Family |
| Fibre or wireless, by address | "Every address is different", check yours | all; neighbour-got-fibre doubters |
| Neighbours on camera | Testimonials (face first, own words) | Bob, Paul, Sam |
| Seniors, existing subscribers | Senior Valet (included, not "free"); Medical Alert for eligible existing subscribers | Bob, adult children |
| Stream MSC (TV) | Hands-only living room + screen capture; official wording below | Bob, Olivia, Family |
| Community + season | County moments, holidays, weather, Heritage Day | all |
| Referral | mopcnetwork.ca/referral, $50 Amazon.ca gift card each (site, 2026-09-05: recheck) | existing subscribers |

**Gap: Stream MSC has zero content so far.** Plan it first (shoot via `mopc-shoot-planner` / `mopc-tv-demo`).

Stream MSC official wording (user-confirmed; use verbatim or trimmed, never paraphrase into claims):
"live channels, streaming apps, and on-demand entertainment through Stream MSC, brought to you by MOPC Network and
featuring the TiVo experience. With TiVo's universal search and voice remote, it's easier to find what you want to
watch." No channel counts or prices (unverified). Eastlink also runs TiVo (project-history 11-30): differentiate on
local team and MOPC's network, never by naming them.

## Personas (names verified in mopc-content + brand guide Apr 2024)
Backyard Boomer Bob 65 · Old Town Road Olivia 50 · Down to Earth Diane 45 · Professional Paul 35 ·
Tech-Savvy Family (parents 40-50, kids 10-15) · Small Business Owner Sam 40 · Student Sarah 20.
Bob, Olivia and Family carry most content. Sam: LinkedIn/business pushes. Sarah: September only.
Audience reality: older, Facebook-first, watching **muted**. Screen every hook with `mopc-hook-screen`.

## Platform roles
| Platform | Role | Notes |
|---|---|---|
| Facebook (primary) | Bob + Olivia organic and paid; community replies | Page ~621 likes (Aug 2026); captions burned in |
| Instagram | Family + Paul (Reels/Stories) | IG metrics unverifiable by automation |
| YouTube | 6 s bumpers, 15/30 s in-stream, longform | Logo + CTA + "Pictou County" within 5 s |
| LinkedIn | Sam / Paul, company news, build milestones | Business tiers need sign-off before any price |
| TikTok | Low priority; repurpose only | Audience fit UNVERIFIED |

Scheduling is done **natively** by the user: Meta Business Suite Planner, YouTube Studio, TikTok Studio,
LinkedIn. Buffer and Metricool are **not used**: never schedule through them; deliver files + copy + times.
Paid budget split to start: Meta 45 / Google Search 30 / YouTube 25 (paid-media-strategy); skip Performance Max.

## Cadence (starting recommendation, UNVERIFIED against MOPC data: adjust with `mopc-performance-loop`)
- Facebook 3 posts/week (1 video, 1 neighbour/team, 1 community/season); Instagram mirrors 2.
- YouTube: 1 bumper + 1 in-stream per flight. LinkedIn: 2/month.
- Paid: three variants per prospecting audience; rotate when monthly frequency passes 3-4 (Oct ads workbook).
- Never two acquisition asks in a row without a proof-of-life post between them.

## Seasonal hooks, Dec 2026 to Feb 2027
Default hook frame (brand-facts): "Is your home internet ready for [moment]?" / "Is your home keeping up with [moment]?"
| Month | Moments | Pillar fit |
|---|---|---|
| Dec | Holiday video calls with family away; grandkids home streaming; gifting a device + Senior Valet setup; year-end thanks from the local team | Neighbours, Seniors, Stream MSC |
| Jan | Snow days, everyone home online; long evenings in; New Year "check your address"; techs out in winter | Local team, Family, Stream MSC |
| Feb | **NS Heritage Day Mon Feb 15 2027** (third Monday; 2027 honoree UNVERIFIED, check novascotia.ca); Valentine's calls; winter TV nights | Community, Stream MSC, Bob |

Weather rule: show the team working in winter; never claim service survives storms or power cuts.

## CTA rules
- Acquisition: "See what's available at your address at mopcnetwork.ca" (Oct ads + Install Shoot Guide).
- Referral: mopcnetwork.ca/referral. Support/replies: **1-833-727-2256** (user-confirmed) or message the page.
- Medical Alert: "eligible existing subscribers", ask the local team. No urgency words, no exclamation marks.
- Every caption ends with a CTA, hashtags and a location tag; no dashes as punctuation (mopc-content).
- Note: `/check-availability/` showed no address checker as of 2026-09-05 (paid-media-strategy). Recheck before spend.

## Claim rules + known audit flags (enforced by the lint)
- Prices/speeds ($65 1.0 Gbps, $115 2.5 Gbps, wireless tiers): live-site verified 2026-09-05 but **need client
  sign-off per piece**. Default: none in content.
- Fibre install fee contradictory on the live site ($99 card vs free first 150 m): keep install cost out of ads.
- "FibreMax", "The Way Internet Should Be", "FibreFirst Pro": unconfirmed; never use until the client confirms.
- Never name competitors (Eastlink, Bell, Xplore, Rogers/Seaside, TekSavvy). **Exception (user, 2026-11-30): Starlink may be named** — dated source for every Starlink claim, no Starlink logo/mark graphics, no mocking Starlink or its users, all-in price comparisons, legal review before paid ads. All Starlink facts live in `references/starlink-facts.md` (dated, with sources).
- **October "Towns" Google ad group** targets New Glasgow, Stellarton, Westville, Trenton, Pictou (keywords +
  headlines), and the workbook Overview lists them as geography, while paid-media-strategy says those towns are
  outside the service area. Confirm with the client before the group runs again.
- No guarantees: "never drops", "100 %", "guaranteed", "unlimited", "lag-free".
- Testimonials: never imply a subject endorses a product they did not mention (e.g. TELUS Health Medical Alert).
  Paid use needs paid-use consent (reel-production-spec).
- AI-generated shots need disclosure in copy and the platform AI label.
- "Subscribers", not "customers" (brand-facts). Pictou County population stat: 26 % seniors, not 33 %.

## Claims lint
```
python scripts/mopc_claims_lint.py "caption text"          # FAIL exits 1
python scripts/mopc_claims_lint.py --file cap.txt --ai       # piece has AI shots
python scripts/mopc_claims_lint.py --signed-off "..."        # client approved prices/speeds for this piece
python scripts/mopc_claims_lint.py --no-cta "headline"       # fragments
python scripts/mopc_claims_lint.py --xlsx MOPC_October_2026_ADS_FOR_REVIEW.xlsx
```
Rules: price, speed, install-fee, competitor, unconfirmed-name, naming, out-of-area, guarantee, voice, dashes,
medical-alert, endorsement, senior-valet, stream-msc, phone, terminology, ai-disclosure, cta.
Heuristic: a PASS is not approval. Headline cells fail medical-alert framing on their own even when the primary
text carries it; judge per ad.

## Hand-offs
| Need | Skill |
|---|---|
| Write captions, ad copy, email in voice | `mopc-content` |
| Build the monthly FOR_REVIEW calendar workbook | `mopc-calendar-v2` |
| Shot list, consent, footage inventory | `mopc-shoot-planner` |
| Screen hooks / first 3 s | `mopc-hook-screen` |
| Edit/cut video | `mopc-video-editor` (ratios: `mopc-ad-cutdowns`; TV demos: `mopc-tv-demo`) |
| Comment/review replies | `mopc-community-replies` |
| Google/YouTube campaign build | `mopc-google-youtube-planner` |
| Results and next month | `mopc-performance-loop` |
