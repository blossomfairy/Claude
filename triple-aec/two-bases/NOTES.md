# Agent 4: "Two Bases, One Standard"
- Idea: geography + minerals. Split hero (Saskatoon river at sunrise | Jamaica coast) with live local clocks, one plain headline card across both: "Mechanical engineering and plant maintenance for mining and industry, from Saskatchewan to Jamaica."
- Flow: at-a-glance (what/who/where) → factual timeline (24+ yrs experience, Mar 2023 SK, Jun 2024 JA) → "Minerals we know" (potash, uranium, bauxite/alumina; only the brief's experience claim) → 6 services + business consulting → mentorship/values → two office cards.
- Contact: side-by-side Saskatoon (306 numbers, fax) and Clarendon (876) cards, each with live time (Intl, America/Regina / America/Jamaica) and an "Open now / Closed now" badge from the shared Mon–Fri 8:30–4:30 hours.
- Fonts: Zilla Slab (headings), Source Sans 3 (body).
- Palette: potash brick #8f3b2b, bauxite ochre #b8672f, prairie wheat #f4ecdc / #e6d8bb, forest #1f3a2e, ink #23201c. Flat colour, no gradients.
- Texture: hand-drawn topographic contour SVG at 13% in the minerals band.
- Images: 236504466, 297186057 (hero); 192252387 (potash); 717855172, 526721716, 577148841 (people); 168775500, 715342917 (office cards). Video: 683142399 crusher aerial loop in minerals section. Logo: ../brand/logo-original.png.
- Different: place-first, not trade-first; the site is organised around the two regions and their ores, with working clocks that tell a caller which office is open.

## Full site (multi-page)
- `index.html` Home: split Saskatoon/Jamaica hero with clocks, what/who/where, 6 services + consulting linking to `services.html#mechanical|piping|install|project-management|maintenance|construction|consulting`, About teaser, contact band with live office times.
- `about.html`: story (lost tacit knowledge, mentorship), vision, mission, values, timeline (24+ yrs, Mar 2023 SK, Jun 2024 JA), "Minerals we know" + crusher video, team roles (no names), quality & safety.
- `services.html`: index + one section per service with full brief lists, plain intro line and photo.
- `contact.html`: two office cards (live time, open/closed), hours/email/fax band, enquiry form (name, company, email, phone, service, office chooser with local times, message). Form NOT connected: `site.js` prevents submit and asks people to email info@tripleaec.com.
- Shared `styles.css` and `site.js` (clocks, mobile menu, form stub). Screenshots in `shots/<page>-desktop.jpg`.
- Added images: 650270831, 329693781, 1244517052, 1897341721, 733933432, 236137150, 208120293, 1875110596, 1869476040, 167682966, 294087621, 286622406, 524359974.

## Full website (13 pages)
- Existing: `index.html`, `about.html`, `services.html` (each section now links to its page), `contact.html` (`?topic=<key>` preselects the service via `site.js`).
- Service pages: `mechanical-engineering.html`, `piping-engineering.html`, `design-install-commission.html`, `project-management.html`, `maintenance.html`, `construction.html`, `business-consulting.html`. Each: photo head + breadcrumb, all-services sub-nav (current marked), what it is / when you need it, full brief list, "How we work" (QSMS, urgency, no job too small, mentoring), 3 related services, CTA band with live office clocks linking `contact.html?topic=<key>#enquiry`.
- `industries.html`: split Saskatoon/Falmouth hero with clocks, construction/commercial/industrial sectors, minerals band (potash, uranium, bauxite/alumina), two-base timeline, two base cards with live time + open/closed.
- `404.html` (noindex): links to Home, Services, Contact.
- Nav: Home / About / Services / Industries / Contact + Get in touch (identical on all pages). Footer: Site, Services, Follow columns.
- Added images: 356133952, 474989378, 577107042, 733933432, 524359974, 537718542, 139707336, 145966400, 450942442, 290427227, 650270831, 1236611716, 101369543. Videos: 511392349 (install), 213458434 (construction), 683142399 (industries).
