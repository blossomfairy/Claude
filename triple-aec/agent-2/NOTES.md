# Agent 2 — "The Trade Journal"
- Idea: the site reads like a print trade-magazine feature about Triple AEC's real story: tacit knowledge lost between generations, and mentorship to bring craft and pride back.
- Structure: masthead with dateline "Saskatoon · Clarendon", lead story (headline + plain standfirst + CTAs), full-bleed documentary hero, fact strip, two-column About feature with drop cap and pull quote (company's own values wording), "How we work" values, inline film, "What we do" spread (contents table + six numbered services with an "In plain terms" line first, then detail lists), two-offices spread, dark contact block.
- Fonts: Newsreader (display/body serif), Public Sans (UI, lists, captions).
- Palette: newsprint #f4efe4 / #ebe4d4, ink #1b1a17, oxide red #8e2a1a (one accent). No gradients, no icon cards.
- Images: 329693781 (hero), 650270831, 356133952, 717855172, 208120293, 294087621, 286622406, 192252387, 715342917; logo from ../brand.
- Video: 501253304 once, as an inline captioned "film" with a real pause/play button (respects reduced motion).
- Every photo has a caption, marked as stock. Only facts from BRIEF.md; social links are labelled # placeholders.
- Why different: editorial asymmetric 12-col grid and magazine typography rather than a corporate hero/card template; the mentorship story leads, services stay scannable.

## Multi-page site (2026-12-19)
Shared `styles.css` + `site.js` (film pause/play, placeholder form handler). Same masthead/nav (aria-current) and footer on every page; each page is a journal "section" shown in a folio strip under the masthead.
- `index.html`: Section A, The Feature. Lead story + hero (329693781), fact strip, "In brief" (what / who for / where), contents index of 7 services linking to services.html anchors, About teaser (650270831), contact CTA.
- `about.html`: Section B, The Profile. Story with drop cap + pull quote, values, vision & mission, 24+ years (bauxite/alumina, potash, uranium; 192252387), team roles (1897341721), history Mar 2023 / Jun 2024 (168775500, 715342917), quality & safety, the inline film (501253304, only page with video).
- `services.html`: Section C, The Field Guide. Anchors #mechanical #piping #install #project-management #maintenance #construction #consulting, each with "In plain terms" line, full detail list and photo (356133952, 717855172, 1869476040, 208120293, 294087621, 286622406, 474989378).
- `contact.html`: Section D, Correspondence. Enquiry form (name, company, email, phone, service, message), not connected: submit is blocked in site.js and tells visitors to email info@tripleaec.com. Details panel with all phones, fax, email, hours, both addresses; office photos.
- Screenshots: `shots/<page>-desktop.jpg` (1440 wide, full page).
