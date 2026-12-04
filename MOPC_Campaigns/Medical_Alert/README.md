# TELUS Medical Alert: January 2027 relaunch Reels (DRAFTS for client sign-off)
User 2026-12-04: "create reels for telus medical device ... stock videos ... formulas that work after long research"; "this is for January campaign".
Status: drafts for the January relaunch. Do not post before client sign-off.
Build: `python3 build_ma_reel.py STOCK_DIR OUT_DIR --font Onest.ttf --logo mopc_logo_keyed_from_sep28.png [--set family|independence|local|all]`
All stock is new (no ID appears in earlier MOPC work); Adobe Stock free tier, licensed 2026-12-04. Actors illustrate scenes only.
Pendant: the real TELUS Medical Alert pendant is composited onto the stock actors' necks on a navy lanyard (`add_pendant.py`), tracked with optical flow so it moves with the wearer. Cut-out from the product render on mopcnetwork.ca/telus-medical-alert/ (UI-EN-02_2x.webp, body crop 370,244-538,581, clip replaced by a lanyard connector), saved as `pendant.png` next to the stock.
| Clip | in s | dur | --cx | --top | --w | --neck | --soft |
|---|---|---|---|---|---|---|---|
| 1938553758_p2 | 2.0 | 3.6 | 690 | 1150 | 96 | 575,1000,805,995 | |
| 1938553758_p14 | 14.0 | 4.2 | 700 | 1150 | 96 | 590,1000,815,995 | |
| 507539668_p5 | 5.0 | 3.6 | 605 | 1305 | 108 | 348,1105,775,1105 | 1.6 |
| 770771672_ai | 6.0 | 3.8 | 482 | 1225 | 88 | 372,1010,596,1010 | |
Actors are models, not subscribers or real users. Replace with filmed footage of the real pendant once TELUS/MOPC can supply it.

## Research
- Formulas and evidence: `MOPC_Strategy/Medical_Alert_Reel_Formulas_2026-12-04.md`
- Product facts, safe/unsafe wording, client questions: `MOPC_Strategy/Medical_Alert_Facts_2026-12-04.md`

## 1. "Family" (formula: adult child's worry, then reassurance), 15.0 s. Music: Adobe Stock 511566838 "Thinking of You" (from 2 s)
| # | Adobe ID | In-out (s) | Caption |
|---|---|---|---|
| 1 | 512562586 woman frowning at her phone | 0.5-4.1 | Mom lives alone, / down a country road? |
| 2 | 1938553758 older woman painting at home, pendant composited (1938553758_p2) | 2.0-5.6 | More independence, / less worry. |
| 3 | 1938553758 (later), pendant composited (1938553758_p14) | 14.0-18.2 | 24/7 access to help / from a trained TELUS operator. |
| 4 | end card | 3.6 | TELUS Medical Alert / For eligible MOPC subscribers. / Ask our local team / 1-833-727-2256 |

## 2. "Independence" (formula: day in the life, capability not frailty), 15.2 s. Music: 500898333 "A Promise In The Air"
| 1 | 931681599 older couple cooking | 1.0-4.8 | New year. Same home. / Still your way. |
| 2 | 1757441847 family hug, Christmas gift | 3.0-7.2 | The caregiver app is included, / so family stays in the loop. |
| 3 | 507539668 smiling older woman, pendant composited (507539668_p5) | 5.0-8.6 | 24/7 access to help, / one press away. |
| 4 | end card | 3.6 | as above |

## 3. "Local team" (formula: local human installer), 15.2 s. Music: 1082063870 "El rio (piano)"
| 1 | 2060569823 helper explaining to homeowner | 1.0-4.8 | Who helps you set it up? / Our local team. |
| 2 | 1801852596 young woman helping older man | 2.0-6.0 | Senior Valet: / in-home setup help, step by step. |
| 3 | 770771672 smiling older woman, pendant composited (770771672_p6) | 6.0-9.8 | Wear it around your neck. |
| 4 | end card | 3.6 | as above |

## Checks
- Claims lint: 0 FAIL, 0 WARN (end card says "For eligible MOPC subscribers" per the Medical Alert rule).
- Wording only from mopcnetwork.ca/telus-medical-alert/ and /svs/ (2026-12-04). Left out on purpose: price ($55/$65), "before December 31", fall detection, battery, coverage, "free", "TELUS Health", TELUS logo, fear or fall scenes.
- House check exit 0 on all 3; loudness about -15.5 LUFS, true peak at or below -1.5 dBTP.
- Captions placed clear of faces and hands, checked on frames.

## Open before posting (client)
1. Client sign-off; TELUS written approval to name "TELUS Medical Alert" in co-marketing.
2. Eligibility wording: existing subscribers only, or the public waitlist?
3. January offer: does the $55 rate or a deadline carry into January? (none shown now)
4. Stock is generic: no Pictou winter exteriors in these indoor scenes; swap in local footage once demos or lunch-and-learns are filmed.

## AI pendant edit (Local shot 3)
`770771672_ai` = Adobe Stock 770771672 with the pendant added by Higgsfield Seedance 2.5 `video_edit` (source clip + pendant reference image). On screen: "Models shown. Made with AI." Turn on the platform AI label when posting. The other `_p` shots still use the add_pendant.py composite.
