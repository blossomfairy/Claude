---
name: mopc-brand-facts
description: "Confirmed MOPC Network brand facts (colours, fonts, slogan, terminology, Senior Valet vs TELUS Health) verified against primary sources"
metadata: 
  node_type: memory
  type: project
  originSessionId: fdf9ba8e-0889-4509-adca-68eacb1d735a
  modified: 2026-09-29T01:58:41.634Z
---

Verified brand facts for MOPC Network (Pictou County rural ISP), cross-checked against
primary sources — see [[mopc-source-trust-hierarchy]] for source trust rules.

**Colours** (verified against labeled swatches on p.6 of `MOPC Brand and Style Guide.pdf`,
Apr 2024 — not the gradient in the logo ring, which has no single flat value):
- Navy `#284078` (dark title text / "ink")
- Green `#99C15C` (the one loud/CTA colour — confirmed by reel-plan convention "Navy
  background, green CTA")
- Purple `#794E9E` (secondary/decorative — "accent-soft")
- An earlier hand-sampled readout (`#1B4486`/`#70B943`/`#6F4294`) was superseded by
  these official values.

**Video/caption font (user directive 2026-09-28): Onest Bold.** femudesign's shared drive has
`MOPC Network/Branding/Font/Onest-Bold.ttf` (Windows path under `G:\.shortcut-targets-by-id\1uhJdtOHGNbD0DsHKm8UKuczi1VcLG0q4\`,
not visible under My Drive). It's the only font femudesign ships, and their Sep28 end card ("Check your address.")
uses it. The user asked for it explicitly ("use the proper font, it's under branding"), so use Onest for on-video text,
not the Nunito the v19 builds used. The same Branding folder holds `Logo/` (Colour, White and Black SVGs), `Brand Guide/`
and `Vehicle/`.
**Fonts per the 2024 style guide:** Josefin Sans (display/headers, weights Extra Light–Bold) + Montserrat (body/
captions, weights Extra Light–Extra Bold). Real variable font files live at
`~/video-editor/assets/fonts/` (WSL), wired via `assets/fonts/fonts.css`.

**Slogan:** "Built by us. For us." — period version confirmed directly by MOPC as
canonical (a radio-script draft uses a comma variant, "Built by us, for us." — treat the
period version as authoritative for new work).

**Terminology:** call them **subscribers**, never "customers" — confirmed brand
preference.

**Senior Valet Service vs. TELUS Health Medical Alert** — partnered, not identical:
- Senior Valet = MOPC's own local human service (technicians install/configure devices,
  walk subscribers through using them). Automatically included for current subscribers
  — not an opt-in extra, not "free" (implies optional).
- Part of what Senior Valet sets up **is** the TELUS Health Medical Alert device
  specifically (wearable button, fall detection, GPS, 24/7 dispatch, caregiver app) —
  provided through TELUS hardware. The "ask our team about eligibility" framing belongs
  to enrolling in the Medical Alert program itself, not to Senior Valet's setup work.

**Default hook text** (fallback when no beat-specific hook is written): Primary — "Is
your home internet ready for [moment]?" Alternate — "Is your home keeping up with
[moment]?" `[moment]` swaps per beat (e.g. "the weekend streaming rush," "back-to-school
season," "the upcoming winter freeze").

Full detail lives in `brand.md` at the project root (`~/video-editor/brand.md` in WSL).

**Logo files** (confirmed via `MOPC Network → Branding → Logo`, all femudesign-owned):
`MOPC_Logo_White.svg`, `MOPC_Logo_Colour.svg` (both company-provided, high authority),
`MOPC_Logo_Colour_Black.svg` (femudesign's own derivative mono variant — see
[[mopc-source-trust-hierarchy]] for why this one's lower-authority than the other two).

**Brand personas** (from `MOPC Brand and Style Guide.pdf`, dated **April 16, 2024** — the
guide predates Senior Valet, Medical Alert, TV, phone, and referral, so these are extended
by later work, not exhaustive):
- Backyard Boomer Bob (65) — streaming/video calls with family, rural reliability frustration
- Old Town Road Olivia (50) — music/social, household reliability
- Down to Earth Diane (45) — values-aligned, informed living
- Professional Paul (35) — remote-work stability
- Tech-Savvy Family (parents 40–50, kids 10–15)
- Small Business Owner Sam (40)
- Student Sarah (20)

**Content angles + campaign-execution rules** (user directive, 2026-09-07 — standing):
- **Niche framing**: community-owned, ultra-fast "FibreFirst" internet built explicitly
  for rural/underserved Pictou County.
- **Voice**: local, trustworthy, transparent, neighbourly, premium tech-forward.
- **Three core content angles**:
  1. *Pain point* — buffering, slow uploads, weather outages on legacy satellite/copper.
  2. *Solution* — fast fibre (user says "1 Gbps"), seamless WFH, lag-free gaming.
  3. *Trust* — real local technicians, Senior Valet white-glove setup, zero hidden
     big-telecom fees.
- **FB / IG ads**: highly visual text-on-screen hooks anchored to county identity
  (e.g. "Tired of buffering in Pictou County?"); use RunComfy (FLUX) for sharp
  comparison graphics (snail speed vs light speed).
- **YouTube / Google Video ads**: stitch real customer testimonials or network-build
  footage in the WSL pipeline; MOPC logo + the core offer must be legible in the first
  5s (before skip). Also see [[operational-hierarchy-tool-rules]] §5.
- **PRICING CAVEAT**: the user's directive said "$79.95/mo FibreFirst Pro" — this
  conflates tiers. Per [[mopc-paid-media-strategy]] (verified against the live site):
  residential **FibreFirst 1.0 Gbps is $65/mo**; **$79.95/mo is the *Business* "Pro 150"
  tier**. There is no verified product called "FibreFirst Pro." Confirm the exact
  offer/price with the client before putting a number in any ad — do not use $79.95 for
  a residential fibre spot.

**Radio campaign claims** (from `MOPC Network → Marketing → Paid Campaigns → Radio`,
revised per weekly marketing meeting Aug 26, 2026 — femudesign-owned, authoritative):
- Footprint claim: **"over twelve thousand homes and businesses"** — must appear in every
  radio spot somewhere per the marketing meeting decision.
- "One of Canada's top-rated broadband providers" ties to a **4.4 Google rating** — keep
  comparative ("one of Canada's top-rated"), never superlative ("the best"), to stay
  defensible.
- Canadian-owned/operator-operated framing is allowed and encouraged, but must stay
  positive — never name a competitor directly. Exception (user, 2026-11-30): Starlink may be named, with sourced, dated claims only.
