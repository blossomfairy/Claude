# Agent 3 — "Plant Floor"
- Idea: talks like a site supervisor. Short, verb-first lines ("We design it. We install it. We keep it running."), contractor tone, phone number always one tap away.
- Layout: sticky black bar (nav + email + yellow tap-to-call), full-screen welding video hero, big-numeral fact strip, services as numbered equipment tags, yellow "Breakdown? Call us." band, 6-step "How a job runs", values, About, offices.
- Services: 7 tags (incl. business consulting); each has a plain "What this means for you" line, then the full brief equipment/task list as chips.
- Fonts: Barlow Condensed 600–800 (headings, numerals), Barlow 400–700 (body). Google Fonts only.
- Palette: charcoal #1d2023 / #16181a, steel #272b2f, hi-vis yellow #ffd100, off-white #f3f3f0, muted grey #b4b9be. No gradients except a thin hazard-stripe rule.
- Video: 503084134 (hero, with poster), 480122487 lathe loop (values split).
- Images: 294087621 vibration tester (breakdown band), 1897341721, 577107042, 650270831 (About), 348206801 pipeline trench (strip).
- Logo set in type ("Triple AEC" with yellow AEC) since the black wordmark doesn't read on dark.
- Facts only from BRIEF: 24+ yrs, potash/uranium/bauxite, SK 2023 / JM 2024, both offices, 3 phones, fax, email, Mon–Fri 8:30–4:30. No 24/7 claim; hours shown under breakdown numbers.
- Different: dark industrial tag/lockout-label system, yellow-on-black safety signage feel, call-first UX rather than a brochure.

## Multi-page site (2026-12-19)
- Pages: `index.html` (Home: video hero, fact strip, what/who/where, 7 service cards → services.html anchors, breakdown band, About teaser, CTA), `about.html` (story, 24+ yrs sectors, vision/mission, values, team roles, history 2023/2024, quality & safety), `services.html` (#mechanical #piping #install #project-management #maintenance #construction #consulting, breakdown band, 6-step job sequence), `contact.html` (offices, hours, phones, fax, email, form).
- Shared: `styles.css`; `site.js` only for the contact form (not connected: submit shows "email info@tripleaec.com" message). Pages are generated from one script, so header/footer are identical; current page marked with aria-current.
- Screenshots: `shots/<page>-desktop.jpg` (1440 wide, full page).

## Full site (13 pages, 2026-12-19)
- Original 4: index, about, services, contact.
- Service pages: mechanical-engineering, piping-engineering, design-install-commission, project-management, maintenance, construction, business-consulting. Each: breadcrumb, service sub-nav (current tag yellow), "In plain words" + "When you need it", full verified list, "How we work" (quality & safety system, urgency, every job matters, mentoring), related services, call/email CTA. Maintenance also has the breakdown band.
- industries.html: construction / commercial / industrial, mineral processing (bauxite/alumina, potash, uranium; cone-crusher video 683142399), plant equipment chips, Saskatchewan & Jamaica bases.
- 404.html: "Nothing on this belt." with links home / services / contact / each service.
- Nav adds Industries; service pages highlight Services. Footer gains a Services column. Home cards and services.html sections link to the service pages.
- Generator: scratchpad q3/build.py + more.py (not in repo). Shots: shots/<new page>-desktop.jpg (first screen).
