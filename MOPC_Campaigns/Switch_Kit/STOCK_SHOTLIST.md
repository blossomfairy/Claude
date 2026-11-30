# Switch Kit: people from licensed stock (2026-11-30)

**Why stock:** no switcher interviews are available.
- All clips are Adobe Stock **free-tier** items, licensed to the user's Adobe account on 2026-11-30. Music is Adobe Stock 511566836, "Acoustic Guitar Happy" (free tier, licensed the same day).
- The people are actors. **Never caption them as MOPC subscribers, never give them quotes, and never present them as testimonials.** They illustrate scenes only.

**Pictou County rule (user, 2026-11-30): every shot must read as rural Pictou County in winter.** I checked each clip frame by frame on a timestamped contact sheet for:
- landscape and houses
- season and clothing
- signage
- whether the action matches the caption

## Spot: "Before you buy a dish" (9:16 + 16:9, 17.7 s)
Build: `build_stock_spot.py STOCK_DIR OUT_DIR`. Layout: in 9:16 the footage sits in a sharp centre band with a blurred fill above and below (house style); 16:9 is full frame. Captions use the purple pill.

| # | Adobe ID | In–out (s) | Caption | Why it fits |
|---|---|---|---|---|
| 1 | 411359779 | 0.0–3.0 | Thinking about a satellite dish? | Rolling snowy farmland with a mixed treeline and a small farm cluster at golden hour. Reads as rural Maritime. |
| 2 | 497291776 | 0.3–3.2 | Check your address first. | Senior woman alone at a window with heavy snow outside, mustard sweater. Cut before a second person enters at 3.3 s. |
| 3 | 431439508 | 2.9–6.0 | Call our local team: 1-833-727-2256 | Older couple in a home kitchen: she's on the phone, he points at the laptop. The action matches the caption. |
| 4 | 239313811 | 3.4–6.6 | Fibre is reaching roads across Pictou County. | Top-down snowy spruce forest with a two-lane road. Spruce/fir cover is typical of Pictou County. |
| 5 | 332597106 | 2.6–5.6 | We do the switch. You call the grandkids. | Senior man waving at a tablet on a winter evening. The screen faces away, so it shows no fake interface. |
| 6 | (motion render) | last 2.5 s | Logo + "Check your address." | The reel's own end card (`mopc-motion-reel`). |

## Licensed but rejected (not used, and why)
| Adobe ID | Problem |
|---|---|
| 411355774 | Flat land with several tall silos reads as US Midwest, not Pictou County |
| 2060575321 | European-style flat, marble wall, summer clothing in a winter campaign |
| 273275661 | Green-screen TV is useful, but the man looks bored, and the room is a modern city apartment |
| 763453035 | Green-screen phone. Young hands; not needed |
| 531286984 | Lineworker against a summer sky with green foliage |
| 1874984962 | Lakeside suburban houses from above; kept as a spare |
| 396288750 | Christmas dinner video call; younger urban couple. Spare for a Family-persona post |

## Rejected at preview (not licensed)
- EV charger, HVAC and smoke-detector technician clips: wrong trade.
- A Kyiv rooftop satellite dish: foreign.
- A European road sign in a snow scene.
- An upscale suburban house with a pool.
- An Asian-architecture interior that reads as tropical.
- A hospital/wheelchair video call.
- A man in a city loft office.

## Still missing (stock can't supply it believably)
- **An installer at a Pictou County door** and **a real fibre install**. Stock only has other trades or summer pole work. Use MOPC's own Day 3 crew footage (FX9 1451 arrival, 1453 crew + homeowner briefing, 1514 install). Those are real people already filmed, and the files are on the client Drive.
- **A Stream MSC screen**: needs a real screen capture (see `mopc-tv-demo`).
- **The Onest font**: not installed here. Captions use Montserrat Bold until `Onest-Bold.ttf` is added.
