# Carousels (2026-12-01): 4:5, 1080x1350, house style
User: "Create some carousels". All photos new (none used in earlier MOPC pieces), Adobe Stock free tier, licensed 2026-12-01. Actors illustrate scenes only; never captioned as subscribers. No TV screen visible.
Build: `python3 build_carousel.py STOCK_DIR OUT_DIR --font Onest.ttf --logo mopc_logo_keyed_from_sep28.png --faces MODELS_DIR` (exit 1 if a pill covers a detected face). Output: `MOPC_Images/carousels/`.

## A. "Before you buy a satellite dish, check these 4 things" (6 slides)
| # | Adobe ID | Copy |
|---|---|---|
| 1 | 130651905 snowy rural road | Before you buy a satellite dish, / check these 4 things. |
| 2 | 199383224 red barn in snow | 1. Is fibre on your road? / Check your address at mopcnetwork.ca |
| 3 | 411418590 red houses, rail fence, snow | 2. No fibre yet? / FirstHome Wireless reaches homes beyond fibre. |
| 4 | 299937294 couple with remote (screen out of shot) | 3. TV and home phone too. |
| 5 | 417197129 senior woman on the phone | 4. A local team. / Call 1-833-727-2256 |
| 6 | CTA card | Built by us. For us. + Check your address, mopcnetwork.ca, 1-833-727-2256 |

## B. "Fibre not at your road yet?" FirstHome Wireless (5 slides)
| # | Adobe ID | Copy |
|---|---|---|
| 1 | 302469070 lit cabin under stars, snow | Fibre not at your road yet? |
| 2 | 423216285 old red barn in snow | FirstHome Wireless, / from our community-owned towers. |
| 3 | 688460737 grandparents on a Christmas video call | No data caps. |
| 4 | 1891731394 woman on sofa with phone | TV and home phone add-ons too. |
| 5 | CTA card | FirstHome Wireless / You connect with your loved ones. + Check your address |

## Checks
- Claims lint: 0 FAIL, 1 WARN ("data caps": substantiated by the Municipality's 2026-11-26 release, plans "unlimited data"). No prices, no tower count, no town names, no "new", no Starlink name.
- Face map (Haar) on every people slide: 0 overlaps; pills also moved off hands, popcorn and the tablet by eye. Safe zones: pills inside 8% sides / 8% top / bottom 14%.
- No tower images (none of MOPC's own winter tower shots exist on the Drive).
- Slide 1891731394 is an indoor non-winter room; swap if a cosier winter interior is preferred.
