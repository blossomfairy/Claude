# Agent 5: "Start With Your Problem"
- Idea: clarity-first B2B page that leads with the visitor's situation, not the company. Hero headline names three common problems; a "What do you need?" selector maps 6 real situations to brief services, each with plain-words answer + prefilled mailto ("Talk to us about this").
- Selector: ARIA tabs with arrow/Home/End keys; without JS all 6 answers show as stacked sections. Mobile: swipeable tab strip.
- Then: About (facts timeline 2023/2024/24+ yrs/team, mentorship), full service index (native <details>), FAQ (only brief-answerable), contact with both offices, hours, phones, fax, email.
- Style: calm Swiss/Nordic. 12-col grid, 1px hairlines, no shadows/gradients/cards/icons/rounded corners.
- Fonts: Hanken Grotesk (text, 1.25 scale) + IBM Plex Mono (labels, numbers, phones).
- Palette: white / #f4f5f7, ink #0f1e33, logo navy #133664 as the only accent.
- Media: hero video 224922534 in a framed panel beside the headline (not behind text); photos 474989378, 1875110596, 733933432, 167682966, 286622406, 329693781 (selector), 1244517052, 650270831 (About). Logo in header.
- Different because: the page is organised around the buyer's question ("what's my problem?") rather than a brand showcase; restrained, document-like, no full-bleed hero.

## Multi-page site (2026-12-19)
- Pages: `index.html` (Home: hero, what/who/where, "What do you need?" selector, 7 service-area links, About teaser, contact CTA), `about.html` (story, vision & mission, values, team roles, history 2023/2024, quality & safety, 24+ yrs experience), `services.html` (7 sections: #mechanical #piping #install #project-management #maintenance #construction #consulting), `contact.html` (form, offices, phones, fax, hours, FAQ).
- Shared: `styles.css`, `site.js` (selector tabs; contact form preselects service from `?topic=<id>`; submit is blocked and shows an "email info@tripleaec.com" message: form NOT connected yet).
- Selector "Talk to us about this" → `contact.html?topic=<service id>`. FAQ moved to Contact.
- Extra photos: 208120293, 1869476040, 294087621, 168775500, 715342917, 577107042, 524359974.
- Screenshots: `shots/<page>-desktop.jpg`.
