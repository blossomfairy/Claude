# MOPC vs Starlink: strategy (draft for client review, 2026-11-30)

**Status:** strategy only. No creative has been produced. Needs client and legal clearance (see the end of this doc).

**Reviewed by:**
- Claude agents: research, creative director, alternative-strategy, a simulated 3-person focus group, and a legal/municipal red-team.
- Google Gemini 3.5 Flash and Gemma 4 31B (reviews in this folder).
- Not available: Gemini Pro (the API key has no paid quota), Grok and local Qwen (both blocked by the network).

## Verdict
**Lead with the offer. Voice it with empathy and a named local team. Back it with dated, all-in facts. Use humour only about situations, never about Starlink or its users.**

Every reviewer ranked the approaches the same way: offer-led > empathy/local > community/events > facts > facts+humour > humour.

Why: people stay with Starlink because of lock-in (a 12-month commitment and a prorated fee of about $499), sunk cost in the dish, and the hassle and fear of switching. They don't stay because they've been out-argued. Humour about Starlink insults neighbours who had no other choice, and MOPC's own fixed wireless uses antennas, so any dish joke backfires.

## Two tracks
- **Track 1: Deter new sign-ups.** Reach people at the decision point, before they buy a dish (see the next section).
- **Track 2: Win switchers back.** Use the Switch Kit campaign (see "Track 2 campaign" below).

## Track 1: Deter new Starlink sign-ups
All deterrents must be true, dated and sourced. Under Canadian law, scare claims and mockery hurt MOPC more than Starlink.

| Lever | How it deters | Status |
|---|---|---|
| **"Before you buy a dish, check your address."** | Puts the address check at the decision point. Buyers may not know fibre reaches them. | Ready; makes no claims |
| **Rebate rule** | The NS $1,000 satellite rebate is for addresses fibre or fixed wireless can't reach. If MOPC serves your address, you likely pay full hardware cost. | **Verifying** (current program terms) |
| **2-year total cost, side by side** | Starlink hardware + monthly fee + any one-time charges + 12-month commitment, against MOPC's all-in price | Needs verified prices for both |
| **"What you're signing" explainer** | Commitment length, prorated cancel fee, deprioritised plans, quoted from Starlink's own terms | **Verifying** |
| **Local vs remote help** | "Your installer lives here. Your support line is local." Never say "no support". | Ready |
| **Business: upload + uptime** | Parallel-run trial; MOPC's measured upload speeds | Needs MOPC specs |
| **Search + social intercept** | Google ads on Starlink-intent searches and Meta ads to Starlink-interest audiences, limited to fibre-served areas, landing on the address check. Past competitor-term search ads cost about $139 per conversion with generic copy; retest with an intercept-specific landing page. | Client decision; **verifying** trademark-keyword rules |
| **Social proof** | Neighbours saying "I checked first" | Needs releases |

## Track 2 campaign
| Element | Detail | Source of the idea |
|---|---|---|
| **Switch Kit** | Done-for-you install (a local tech moves your devices); money-back trial with plain terms; a cancel/return checklist for Starlink | Alternative-strategy agent; all reviewers |
| Fee relief | Give an **upfront credit at install**, not a credit spread over months; Starlink's cancel fee itself is not paid by MOPC | Legal red-team (a taxpayer-funded buyout needs council approval); Gemini (cash flow for seniors) |
| **TV setup included** | Stream MSC setup and a show-me session at install | Gemini (TV switching anxiety in 65+) |
| Keep your dish | Business customers keep it as failover; families take it to the camp **only after verifying Starlink's move/plan rules** | Focus group (business owner); Gemma (misleading risk) |
| Check your contract end date | Message aimed at Jan 2027, when 12-month free-hardware deals expire | Focus group (young parent) |
| Business track | Run both services side by side before cutover, so no downtime; give upload speeds and a response time | Focus group (business owner) |
| Video calls with the grandkids | Sell stability (no freezing), not Mbps | Gemma; Gemini |
| Storm power | Explain how long internet runs on a UPS or generator. **Verify** the ONT and router power draw versus Starlink's 75–100 W first | Gemini; legal (keep the message brand-neutral) |
| Reach | Canada Post route mail to fibre-served routes; Fibre Nights at halls and Legions (book backup dates for storms); invite adult children; referral credit; yard signs on private property | Several reviewers |
| In person | **Opt-in "book a free fibre check" visits** instead of cold door-knocking | Gemini wanted visits; the focus group and legal advised against cold knocks |
| Money stays local / you helped build this | Only with a substantiated figure | Gemini; Gemma; legal |

## Hook shortlist (0–3 s, muted)
Screened 2026-11-30 two ways: by Gemma 4 31B as a Jev-style judge (single pass, not real Jev; hosted Jev needs `AI_GATEWAY_API_KEY`), and by `mopc_hook_spec.py`.

| Hook | Track | P(stop) | P(offend) | Status |
|---|---|---|---|---|
| "Fibre just reached your road. What happens to your Starlink?" (Gemini) | 2 | 0.85 | 0.05 | Use |
| "Before you buy a dish, check your address." | 1 | not scored | — | Use; no claims |
| "Love your Starlink? Keep it for the camp. Fibre at home." (Gemini) | 2 | 0.80 | 0.05 | Use once the move rules are verified |
| "Got Starlink? Fair enough. Fibre may have reached your road." | 2 | 0.75 | 0.05 | Use |
| "Is your Starlink deal ending? Check your date." | 2 | 0.90* | 0.10 | Use. Reworded from "ends in January" because claim risk was 0.80 |
| "Video calls with the grandkids, clear as day." | 1+2 | 0.80* | 0.00 | Reworded from "without the freeze", a performance claim (HOLD) |
| "We'll do the switch for you…" | 2 | 0.40 | 0.00 | Not a hook; use it as the offer line |

\* Score is for the original wording. Rescore after rewording.

Rejected, with reasons (P(offend) for "Anyone up there?" was 0.30, the highest of all):
- "Hello? Anyone up there?": the highest offend risk.
- "Ready to ditch the dish?": mocks the dish, and MOPC uses antennas too.
- "Reliable even in a Nova Scotia winter": an unsubstantiated weather claim.
- "Stop worrying about your data cap": Starlink's residential plans don't use caps in that way. Unverified.
- "Paying $140+/mo?": an unverified price.

## Never
- The Starlink logo or mark in graphics.
- Saying "no phone support" (Starlink has had 24/7 support since Feb 2026).
- Undated prices, or "up to" speeds.
- Weather or dish jokes.
- Putting "Starlink" next to Jeff. He said "satellite", and his provider is unknown.
- Mailing from municipal tax or billing address lists.

## Must clear before launch
1. Written client OK to name Starlink, covering both organic and paid. Confirm whether radio is still excluded.
2. A substantiation file: MOPC upload speed, latency, uptime and ONT power; an all-in price comparison; the "money stays local" figure. All dated.
3. Offer terms: trial length, credit amount and funding, and council approval if needed.
4. Releases and paid-use consent from switchers. Recruit 2–3 real Starlink switchers.
5. Comment moderation policy for political/Musk comments, plus a plan for responding to a cease-and-desist.
6. A short review by an advertising lawyer before any paid ad.
7. Test the hooks with 6–8 real Starlink users. The focus group was simulated.
