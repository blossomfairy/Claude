# Triple AEC Ltd. website redesign: shared brief

Current site: https://www.tripleaec.com/ (Squarespace; Home, About Us, Services, Contact Us). Five agents each build a clearly different redesign as a friendly competition.

## Hard rules (all agents)
- **Must not look AI-generated.** No purple/blue gradients, no glassmorphism, no glowing orbs, no neural-network backgrounds, no generic "SaaS" hero with a centered headline over a gradient, no emoji icons, no sparkles. No stock "AI" phrases ("unlock", "elevate", "seamless", "cutting-edge", "empower", "revolutionize", "harness").
- Use real photography and video from `triple-aec/stock/` (Adobe Stock, licensed). Reference with relative paths from your folder, e.g. `../stock/images/AdobeStock_290427227.jpg`. Do not hotlink anything external except Google Fonts.
- Do not use the photos from the current site (they look AI-generated). The logo is at `../brand/logo-original.png` (1080x1080 transparent PNG: blue swoosh + black "Triple AEC" wordmark). You may use it, or set the name in type, or both.
- **No fabricated facts.** No invented clients, project names, testimonials, statistics, certifications (no "ISO", "COR" etc.), years beyond what's below, team member names, or awards. Placeholders for missing items must be visibly labelled e.g. "[Project photo from Triple AEC]" only if needed; prefer layouts that don't need them.
- **Clearer public wording is allowed and wanted.** Rewrite copy in plain language so a plant manager, mine owner or procurement person understands in 5 seconds what Triple AEC does, where, and for whom. Keep every claim traceable to the facts below.
- Mobile responsive, accessible (contrast, alt text, real `<button>`/`<a>`, focus states), fast (videos `muted playsinline loop autoplay` with `poster`, `preload="metadata"`; lazy-load images).
- Self-contained: one `index.html` with inline CSS (and minimal inline JS if needed) in `triple-aec/agent-N/`. Single long page with anchor nav (Home / About / Services / Contact) is fine; a contact form may be a `mailto:` or a non-submitting form clearly marked for later hookup.

## Verified facts (from the live site, 2026-12-19)
- Name: Triple AEC Limited (Triple AEC Ltd.). Tagline: "Determined. Innovative. Practical."
- Incorporated in Saskatchewan, Canada, March 2023; in Jamaica, June 2024.
- Offers: engineering, consulting, project management, maintenance and construction services for construction, commercial and industrial sectors. Also business consulting: strategy and goal deployment, quality and lean management systems, problem solving and kaizen events, tailor-made applications.
- Over 24 years of engineering experience designing, installing, commissioning and maintaining mechanical equipment for mineral processing: bauxite/alumina, potash and uranium.
- Mission theme: engineers and tradespeople have lost the tacit knowledge once passed down between generations; Triple AEC mentors and develops engineers and trades people to keep learning and take pride in their work, so jobs exceed client requirements. Follows its quality and safety management system for high-quality, safe, cost-effective results.
- Team: project managers, engineers, construction managers, trades persons, technicians, support staff.
- Values: urgency on every task, large or small; every job treated with importance regardless of size; problems seen as an opportunity to provide a solution.
- Vision: superior engineering, management, scientific and technical consulting services with quality that exceeds customer expectations.
- Mission statement: timely, comprehensive consulting to any industry through innovation and practicality; act with integrity and urgency; professional, trustworthy, accurate, quality-focused, timely; consulting at international standards.

### Services (detail)
- **Mechanical engineering:** engineering calculations; technical specifications; 3D modeling; 2D drawings; design reviews; equipment sizing; plant layout; mechanical equipment lists; construction scope of work.
- **Piping engineering:** piping hydraulic calculations; P&IDs (piping and instrumentation diagrams); line designation tables; tie-in lists; manual valve lists; specialty item lists; piping material take-off.
- **Design, installation & commissioning of:** mechanical systems; slurry pumping and piping; cooling water systems; compressed air systems; material handling equipment; crystallizers, rakes and agitators; centrifuges; vibrating screens; compactors and crushers; flotation cells; noise reduction systems; site layout for greenfield and brownfield plants.
- **Project & construction management:** initiating, planning, organizing, controlling, change management, closing; job task planning; scheduling; progress reporting; client management and interface; site support engineering.
- **Maintenance:** preventive maintenance; vibration analysis; equipment alignment; fan balancing; troubleshooting and repairs on pumps, compressors, blowers, boilers, turbines, agitators, rakes, crystallizers, thickeners, classifiers, clarifiers, furnaces, belt conveyors, pan feeders, scrubbers, rod mills, heat exchangers, tanks.
- **Construction:** equipment installation; pipe fitting; welding; fabrication.

### Contact
- Saskatoon: PO Box 33083, Saskatoon PRO Confed Park, Saskatchewan S7L 1J2, Canada
- Jamaica: P.O. Box 66, Hayes, Clarendon, Jamaica
- Hours: Monday–Friday, 8:30am–4:30pm
- Phone: +1 (306) 203-6476 · +1 (306) 979-9558 · +1 (876) 594-5396
- Fax: +1 (306) 954-8232
- Email: info@tripleaec.com
- Social: Facebook, Instagram, LinkedIn (URLs not verified; use `#` placeholders labelled in a comment)

## Stock media (Adobe Stock, licensed 2026-12-19). Path prefix `../stock/`
Images (`images/AdobeStock_<id>.jpg`, ~2400px, landscape unless noted):
| id | shows |
|---|---|
| 290427227 | welders, steel pipe parts, blue arc light, dark |
| 325942289 | welder with sparks, steel structure, warm |
| 286622406 | welder in mask welding pipe, blue arc |
| 619503244 | masked welder, sparks fly, workshop |
| 865604137 | welder close-up, helmet, torch, sparks |
| 348206801 | welder on pipeline in trench, earth walls |
| 1875110596 | worker in orange hi-vis inspecting plant piping (back view) |
| 1244517052 | heavy-industry engineer portrait, blue jumpsuit, by machine |
| 356133952 | worker with notebook, large turbine |
| 474989378 | engineer in hi-vis inspecting machinery, tablet |
| 1897341721 | diverse team in hard hats inspecting tunnel/plant, flashlight |
| 577107042 | maintenance tech with hearing protection, colourful pipe room |
| 717855172 | young mechanical engineer with tablet at pipe rack (Black man, hi-vis) |
| 733933432 | person in PPE with folder checking pump room |
| 294087621 | hand-held vibration tester on motor bearing |
| 579069995 | calibration of pressure gauges, gear wheels |
| 450942442 | mechanic hand repairing equipment |
| 236137150 | sand/aggregate processing plant, conveyors, cloudy sky |
| 524359974 | panoramic rusty conveyors at open-pit plant (very wide 2400x960) |
| 537718542 | empty conveyor belt at mining site |
| 1869476040 | vibrating screen / crusher machine |
| 145966400 | coal conveyor gallery, morning light |
| 1864364961 | two large silos with ladders, low angle (PORTRAIT) |
| 271112819 | chemical plant with tanks and stacks |
| 192252387 | potash mine, Saskatchewan (headframe/plant exterior) |
| 168775500 | Saskatoon skyline, South Saskatchewan River |
| 236504466 | aerial bridge over Saskatchewan River, autumn sunrise |
| 715342917 | Jamaica blue-green river in tropical forest |
| 297186057 | Montego Bay, Jamaica: trees and ocean view (wide) |
| 101369543 | Falmouth, Jamaica: coastal aerial |
| 650270831 | older trainer teaching young apprentices at CNC machine (mentorship) |
| 329693781 | older engineer with young female colleague, tablet, factory (mentorship) |
| 498471228 | Black engineer portrait, arms crossed, red helmet, factory |
| 1236611716 | Black engineer portrait, orange helmet, factory |
| 577148841 | Black worker in hi-vis, arms crossed, heavy-industry machinery |
| 526721716 | Black engineer close-up smiling outdoors, hi-vis |
| 167682966 | engineers and builder reviewing blueprint on site |
| 139707336 | engineers and workers at construction site with blueprint |
| 208120293 | engineer and worker with drawings and laptop on site table |

Videos (`videos/AdobeStock_<id>_1080p.mp4`, 15s, muted, 1920 wide; poster at `videos/posters/AdobeStock_<id>.jpg`):
| id | shows |
|---|---|
| 213458434 | welder at shop, slow motion |
| 504863777 | welding sparks close-up, very bright |
| 503084134 | welder in safety gear, factory, sparks |
| 80499855 | welder working in a dark environment (moody, blue) |
| 224922534 | two workers in hard hats walking through industrial building (rear view) |
| 480122487 | experienced technician on lathe, hard hat |
| 501253304 | two engineers talking by stamping machine, explaining (mentorship) |
| 683142399 | cone crusher conveying crushed stone, quarry (aerial) |
| 511392349 | construction equipment at quarry (aerial) |
| 210329647 | aerial of farmer in wide green field (prairie feel) |

Each agent should pick its own subset that fits its concept; try not to make the same hero choice as another agent's concept (hero assignments are suggested per agent).
