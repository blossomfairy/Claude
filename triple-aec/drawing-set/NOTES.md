# Agent 1 — "The Drawing Set"
- Idea: the site is an engineering drawing package. Drafting-paper grid, double sheet border with zone numbers/letters, sheet numbers per section (G-001 Cover, G-002 About, S-100 index, M-101, P-201, E-250, PM-301, MT-401, C-501, A-601 Contact), title blocks, drawing index, equipment schedule, revision table (Rev A 2023-03 Saskatchewan, Rev B 2024-06 Jamaica, with an orange revision cloud).
- Photos sit in framed "detail" boxes with detail bubbles, orange leader-line callouts; grayscale, full colour on hover/focus.
- Fonts: Barlow Semi Condensed (headings/body), IBM Plex Mono (labels, tags, tables). Google Fonts.
- Palette: paper #F2EFE7, graphite #1D1E1C, one accent: safety orange #E8590C (text shade #B5440A for contrast).
- Media (stills only, no video): hero 1864364961 (silos); details 650270831, 717855172, 577107042, 1869476040, 167682966, 294087621, 348206801; offices 168775500 (Saskatoon), 715342917 (Jamaica); logo ../brand/logo-original.png.
- Copy: plain-language headline + "in plain words" column for every service; all claims from BRIEF facts. "Drawn/Checked: TAEC" = company initials, no invented people. Social links are # placeholders (commented).
- Different: no hero video, no cards; the whole page reads like a real drawing set a plant engineer would recognise.
- JS (`site.js`): draws the revision cloud, sets the footer year, and stops the contact form submit (form NOT connected; shows "email info@tripleaec.com" notice).

## Pages (multi-page build, 2026-12-19)
Shared `styles.css` + `site.js`; same header (Home/About/Services/Contact, aria-current on current page) and footer on all pages.
- `index.html` — G-001 Home: cover/hero (silos), what/who/where key plan, 7-service index linking to services.html anchors, About teaser (329693781), contact CTA.
- `about.html` — G-002 About: story/mentorship, 24+ years + bauxite/alumina, potash, uranium (192252387), vision, mission statement, values, team roles (crew schedule, roles only), history Rev A 2023-03 / Rev B 2024-06 (236504466, 297186057), quality & safety (733933432).
- `services.html` — S-100 Services: index + sections #mechanical M-101, #piping P-201, #install E-250, #project-management PM-301, #maintenance MT-401, #construction C-501, #consulting BC-701 (474989378); hero 524359974.
- `contact.html` — A-601 Contact: phones/fax/email/hours (text + links), both offices, form (name, company, email, phone, service, message) marked for later hookup.
- Screenshots: `shots/<page>-desktop.jpg` (1440 wide, full page). Build/check scripts lived in scratch only.

## Full site (13 pages, 2026-12-19)
Nav now Home G-001 / About G-002 / Services S-100 / Industries G-003 / Contact A-601 (identical on all pages; current item highlighted). Footer identical everywhere; sheet number filled from `<body data-sheet>` by site.js; footer row lists all 7 service sheets.
- Service pages (3 sheets each: overview, scope schedule, how we work + related + CTA to `contact.html?topic=`):
  `mechanical-engineering.html` M-101–103 (356133952, 1244517052) · `piping-engineering.html` P-201–203 (1875110596, 271112819) · `design-install-commission.html` E-250–252 (236137150, 1897341721) · `project-management.html` PM-301–303 (139707336, 208120293) · `maintenance.html` MT-401–403 (579069995, 450942442) · `construction.html` C-501–503 (286622406, 619503244) · `business-consulting.html` BC-701–703 (650270831, 498471228)
- `industries.html` G-003–005: sectors, mineral processing (192252387), two bases (168775500, 101369543); hero 145966400.
- `404.html` G-404 "This sheet is not in the set" (537718542).
- services.html + index.html service index now link to the new pages; each services.html section has "Open full sheet".
- contact.html?topic=mechanical|piping|install|project-management|maintenance|construction|consulting preselects the service.
