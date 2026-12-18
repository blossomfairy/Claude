# Femudesign website: round 2 brief (shared by all agents)

Femudesign is a studio offering three services: **Marketing**, **App Development** and **Specialized AI**.

## Client feedback on round 1
"It looks too much AI." Round 1 relied on purple/blue gradients, neon on dark, glassy cards, code-snippet heroes, neural-network particle backgrounds, SVG phone mockups and generic SaaS layouts. Do NOT use any of these. The site must feel made by human designers for a real studio, built around **real photography and video from Adobe Stock**.

## Adobe Stock (required)
- First run ToolSearch with `select:mcp__Adobe_for_creativity__adobe_mandatory_init,mcp__Adobe_for_creativity__asset_search,mcp__Adobe_for_creativity__asset_license_and_download_stock`, then call `adobe_mandatory_init` once.
- Search with `asset_search` using `entityScope: "StockAsset"` and **always `filters.pricing: "free"`**. Never license non-free assets. If a license call returns `confirmationRequired`, skip that asset and NEVER pass a confirmationToken (it would spend money).
- Avoid assets with `isGenTech: true` (AI-generated). Pick authentic, candid, diverse real people and real work. Avoid cheesy handshake or "pointing at a laptop" stock clichés.
- License with `asset_license_and_download_stock` (size "1600" for photos, "720" for video), then download the presigned URL right away with curl into `media/` inside your folder. Name files `AdobeStock_<id>.<ext>`.
- Optimise: photos at most 1600px wide, JPEG quality around 78 (use PIL), target under 350 KB each, 4–8 photos. At most one video, 720p, under 10 s, muted and looping, H.264 via ffmpeg, under 6 MB, with a poster image. Respect `prefers-reduced-motion` by showing the poster instead.
- List every asset you used in `media/CREDITS.md` (id and title).

## Hard rules
- Write only inside your own folder `femudesign/agent-X/`. Replace whatever round-1 files are there. Do not commit or push.
- Deliver `index.html` (inline CSS and JS; it loads images and video from relative `media/` paths only, with no CDNs and no remote URLs), `PITCH.md` (at most 5 bullets) and screenshots.
- Required sections: nav with a Femudesign wordmark; hero; Services (Marketing, App Development, Specialized AI, each with what's included); how we work; why Femudesign; FAQ; a contact form (no backend: on submit, preventDefault, show an inline confirmation, and also show the email address as text); footer.
- NO fabricated facts: no fake testimonials, clients, stats, awards, years, team names, prices, addresses or phone numbers. Use clearly marked placeholders such as `[contact@femudesign.com — confirm]`, or omit them. Stock photos must not be captioned as Femudesign's team or clients.
- Responsive at 375, 768 and 1440 px; semantic, accessible (alt text, labels, contrast of at least 4.5:1, focus states, reduced motion); include a `<title>` and meta description, and right after `<title>` add `<meta name="claude:search" content="...">` with 2–3 plain sentences describing the page.
- Verify with Playwright (`require('playwright')`; `chromium.launch()` needs no options). Use a uniquely named test script (`scratchpad/agent-X-test.js`) because the scratchpad is shared. Check for no console errors, no horizontal overflow and that every image and video loads. Save full-page screenshots at deviceScaleFactor 1 as `shot-mobile.png` (375 px wide) and `shot-desktop.png` (1440 px wide).
- Five agents are competing. Your concept must look clearly different from the others (see your own direction). Compete on quality.

Final report (at most 6 lines): files, verification result, number of stock assets and total media size, and a one-line pitch.
