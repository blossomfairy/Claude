# Switch Kit QA (2026-11-30)

## Claims lint (`mopc_claims_lint.py`) on the COPY_DECK captions
| Piece | Result | Note |
|---|---|---|
| P1 Before you buy a dish | PASS | |
| P2 Got Starlink? Fair enough. | PASS, 1 WARN | Starlink is named. It makes no factual claim about Starlink, but needs written client OK to name it |
| P3 Switch Kit explained | PASS | `[TBC]` credit and trial terms |
| P4 Looking for new internet? | PASS | No competitor named |
| P5 Grandkids video calls | PASS | |
| P6 Affordable Access Plan | **FAIL until signed off** | $34.99 and 1 Gbps need client sign-off; then lint with `--signed-off`. Income limit is `[TBC]` |
| P7 Proof of life | PASS | |
| P8 Fibre Night | PASS | Venue and date `[TBC]` |
| Meta variant B | PASS | |

Not linted automatically:
- **Google RSA headlines** are fragments: run `--no-cta` before upload. They contain no "Starlink".
- **Radio** is checked by hand: no competitor name, no price, no speed.

## Hook screen (`mopc_hook_spec.py`, keyword scorer: a guide, not audience data)
| Hook | Score | Verdict band |
|---|---|---|
| The grandkids are calling this Christmas. Is your home internet ready? | 7 | SHIP |
| Looking for a new internet provider this winter? | 7 | SHIP |
| Thinking about a satellite dish? | 6 | REVISE (fine as the first super in a video) |
| Before you buy a dish, check your address. | 6 | REVISE |
| Check your address first. | 6 | REVISE |
| Got Starlink? Fair enough. | 5 | REVISE (the Starlink WARN costs 1 point) |
| Switching internet shouldn't be a chore. | 5 | REVISE |

## Video checks
**Motion reels:** `mopc_house_check.py --format motion` exits 0 on all six:
- before_you_buy, in 9x16, 16x9 and 1x1
- fair_enough, in 9x16, 16x9 and 1x1

**People spot (stock), "Before you buy a dish":**
- 17.7 s, in 9x16 and 16x9.
- `mopc_house_check.py --format motion` exits 0 on both.
- Contact sheet reviewed: every caption matches its action, and every shot is winter and rural.
- Open items:
  - The captions use Montserrat until the Onest font is added.
  - The 16:9 captions are on the small side (52 px); consider 60 px for TV.
  - Actors must never be captioned as subscribers.
