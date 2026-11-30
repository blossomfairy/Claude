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
| **Rebate rule** | The NS rebate (up to $1,000, hardware/shipping/install/tax only) is "available to homes and businesses that can't feasibly be reached by a fibre or fixed wireless solution", or as an interim option in unfinished project areas. Copy: "If fibre can reach you, the province's satellite rebate likely doesn't apply. Check your address." Point people to the official checker; don't decide eligibility for them. | Snippet of the buildns.ca FAQ, undated. Confirm the live page before use |
| **2-year total cost, side by side** | Starlink hardware + monthly fee + any one-time charges + 12-month commitment, against MOPC's all-in price | Needs verified prices for both |
| **"What you're signing" explainer** | **Billing update (search, 2026-11-30): current plans reportedly month-to-month with no early-cancel fee; the 12-month commitment is closed to new customers but older accounts may still carry a prorated change fee. Kit is often a rental (~$10/mo) that must be returned within 30 days of cancelling; billed in advance, mid-cycle cancellation reportedly not prorated (CRTC 2016 rule says prorated refunds are owed when billed in advance — unresolved); prices exclude tax (NS HST 14%).** 100/200 Mbps plans are deprioritised below Max at busy times; the 30-day trial is a hardware refund, not a free month; Residential is tied to one service address. The cancel-fee amount ("from $499, dropping ~$42/month") is **unverified**. | Snippets, medium confidence. Don't print prices or fees: they change monthly (half price on 2026-11-30) |
| **Local vs remote help** | "Your installer lives here. Your support line is local." Never say "no support". | Ready |
| **Business: upload + uptime** | Parallel-run trial; MOPC's measured upload speeds | Needs MOPC specs |
| **Search + social intercept** | Bid on "Starlink" keywords (low legal risk per VCC v. Vancouver Career College, 2017 BCCA 41), but keep "Starlink" **out of ad text and headlines**: Google removes it there on the trademark owner's complaint. Make "MOPC Network" and municipal ownership obvious at first glance so nobody is confused. Meta ads to Starlink-interest audiences; fibre-served areas only. Past competitor-term ads cost about $139 per conversion with generic copy; retest with an intercept landing page. | Client decision + legal sign-off |
| **Social proof** | Neighbours saying "I checked first" | Needs releases |

## Track 2 campaign
| Element | Detail | Source of the idea |
|---|---|---|
| **Switch Kit** | Done-for-you install (a local tech moves your devices); money-back trial with plain terms; a cancel/return checklist for Starlink | Alternative-strategy agent; all reviewers |
| Fee relief | Give an **upfront credit at install**, not a credit spread over months; Starlink's cancel fee itself is not paid by MOPC | Legal red-team (a taxpayer-funded buyout needs council approval); Gemini (cash flow for seniors) |
| **TV setup included** | Stream MSC setup and a show-me session at install | Gemini (TV switching anxiety in 65+) |
| Keep your dish | Business customers keep it as failover; Starlink offers a paid **Standby Mode** (Canadian price unverified, about $7–10/month). Camp use: Residential is tied to one address, and moving needs the Roam plan or may fail where capacity is full. **Drop the camp angle from copy.** | Focus group (business owner); research 2026-11-30 |
| Check your contract end date | **Weakened:** only older 12-month accounts have an end date; new plans are reportedly month-to-month. Target older accounts only, or drop | Focus group (young parent) |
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
| "Love your Starlink? Keep it for the camp. Fibre at home." (Gemini) | 2 | 0.80 | 0.05 | **Dropped.** Residential is tied to one address, so the line would mislead |
| "Keep Starlink as your backup. Make fibre your main line." | 2 (business) | not scored | — | Candidate; mention Standby Mode only once its price is verified |
| "Got Starlink? Fair enough. Fibre may have reached your road." | 2 | 0.75 | 0.05 | Use |
| "Is your Starlink deal ending? Check your date." | 2 | 0.90* | 0.10 | **HOLD** — most new Starlink plans have no end date (billing update). Reworded from "ends in January" because claim risk was 0.80 |
| "Video calls with the grandkids, clear as day." | 1+2 | 0.80* | 0.00 | Reworded from "without the freeze", a performance claim (HOLD) |
| "We'll do the switch for you…" | 2 | 0.40 | 0.00 | Not a hook; use it as the offer line |

\* Score is for the original wording. Rescore after rewording.

Rejected, with reasons (P(offend) for "Anyone up there?" was 0.30, the highest of all):
- "Hello? Anyone up there?": the highest offend risk.
- "Ready to ditch the dish?": mocks the dish, and MOPC uses antennas too.
- "Reliable even in a Nova Scotia winter": an unsubstantiated weather claim.
- "Stop worrying about your data cap": Starlink's residential plans don't use caps in that way. Unverified.
- "Paying $140+/mo?": an unverified price.

## Evidence strength: what this plan rests on
All Starlink and rebate facts come from **web-search snippets**. The network blocked starlink.com, buildns.ca, support.google.com and other source pages. Confirm the live pages before any fact goes into copy.

### A. Backed by published sources
| Claim | Source | Strength |
|---|---|---|
| Comparative ads raise attention and purchase intent but lower credibility | Grewal et al. 1997, *Journal of Marketing* (meta-analysis of 77 studies) | Strong |
| Negative or disparaging comparisons cause counter-arguing | *Marketing Letters* 1993 (citation only moderately certain) | Moderate |
| Older adults prefer rational over emotional appeals | UK study, *Journal of Advertising Research* (exact citation not confirmed) | Moderate–weak |
| Underdog brand stories raise purchase intent and loyalty | Paharia et al. 2011, *Journal of Consumer Research* | Strong |
| Top switching barriers are hassle, fear of problems after switching, and confusion | Ofcom (UK regulator) research | Strong (UK, not Canada) |
| Community pride alone stalls; community groups plus digital help scale | Olds AB (~50% take-up, sold to Telus); Chattanooga EPB (70%) | Moderate (second-hand figures) |
| Starlink: weather and tree dropouts, 75–100 W draw, July 2025 outage, 24/7 phone support, 12-month commitment, deprioritised tiers, Standby Mode, Residential tied to one address | Starlink support pages and news, via snippets | Moderate; re-verify live |
| NS rebate is only for addresses fibre or fixed wireless can't feasibly reach | buildns.ca FAQ, via snippet, undated | Moderate; re-verify live |
| Keyword bidding on a competitor's mark is not unlawful by itself; confusing ad text is the risk | *VCC v. Vancouver Career College*, 2017 BCCA 41, as summarised by law firms | Strong (not legal advice) |
| s.22 trademark risk from graphic use of a mark; prior testing for performance claims; all-in pricing; private Competition Tribunal access since 2025 | Law-firm summaries; Competition Bureau | Moderate (not legal advice) |

### B. Judgment or simulation, not evidence
| Item | What it actually is |
|---|---|
| Ranking: offer > empathy/local > community > facts > humour | Team judgment built on section A. Gemini 3.5 Flash and Gemma 4 agreed, but AI agreement is opinion, not proof |
| Focus group (Marg, Dave, Kayla) | **Role-play by an AI agent.** No real people were asked |
| Hook scores (P(stop), P(offend)) | One model's estimate (Gemma 4, single pass), not measured audience behaviour |
| Offline hook-scorer verdicts | Keyword rules with hand-set weights |
| Switch Kit, upfront credit, backup angle, contract-date message | Strategic ideas; no study shows they work for MOPC |
| Legal red-team | An AI agent, not a lawyer. Items marked "(?)" were uncertain |
| Promo deals expiring around Jan 2027 | An inference from when the 2026 promotions ran |
| ~$139 per conversion on competitor search terms | MOPC's earlier internal notes, not new research |

### C. Not verified yet
- Current Starlink prices and cancel fee in Pictou County.
- Price of Starlink Standby Mode in Canada.
- MOPC's own current prices, upload speed, latency, uptime, and ONT/router power draw.
- Whether the rebate program is still running in its current form.

### D. How to turn this into real evidence
1. Interview 6–8 real Starlink users in fibre-served areas. This replaces the simulated focus group.
2. Run a small paid A/B test of the top 3 hooks on Facebook, about $100–200 each, measuring 3-second view rate and clicks. This replaces the model scores.
3. Build a substantiation file: MOPC's measured speeds, uptime and power draw, plus dated screenshots of Starlink's terms and the rebate FAQ.
4. Get a short review by an advertising lawyer before any paid ad names Starlink.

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
