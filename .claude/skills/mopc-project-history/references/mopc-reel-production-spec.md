---
name: mopc-reel-production-spec
description: "Technical/production spec for cutting the MOPC testimonial interviews into short-form reels, per femudesign's Reel Cut Plan"
metadata: 
  node_type: memory
  type: project
  originSessionId: 7e65846a-0377-4160-963d-3071d45af11b
  modified: 2026-09-06T10:34:01.019Z
---

Source: `MOPC Network → September → MOPC_Reel_Cut_Plan` (femudesign-owned, authoritative —
see [[mopc-source-trust-hierarchy]]). This is the spec the WSL video-editor pipeline
([[mopc-video-editor-pipeline]]) should follow when cutting the raw interviews into
short-form reels.

**Nine planned reels, cut from 3 source interviews:**
- V1 "THE SWITCH" (Olivia/Bob) → R1.1 (30s flagship), R1.2 (15s pain-point), R1.3 (15s
  local-support)
- V2 "LOCAL PHARMACY BUSINESS" (Sam/Chris) → R2.1 (30s), R2.2 (15s cost-of-downtime),
  R2.3 (15s community/brand)
- V3 "SENIOR VALET / LOCAL SUPPORT" (Bob) → R3.1 (30s), R3.2 (15s warmest-moment),
  R3.3 (20s, bridges into TELUS Health Medical Alert — **testimonial must not appear to
  endorse the product unless they actually say it**)

**Hard technical requirements:**
- Frame: 1080×1920, 9:16 vertical, 30fps. Source is 16:9 — reframe/track the speaker
  (punch in), don't letterbox; blurred-fill background only if reframing loses the subject.
- Safe area: no text in top 250px or bottom 400px (platform UI covers it).
- **Captions burned in on every reel, always** — most of this audience watches muted;
  older personas need them regardless. Style: Montserrat, white with dark scrim/outline,
  max 2 lines on screen.
- Headlines: Josefin Sans, all caps, navy `#284078` or white. CTA colour: green `#99C15C`
  only (brand's "go" colour, reserved for CTAs).
- End card: 2–4s, navy background, logo, green CTA — same end card across all nine reels
  for recognition.

**Correction 2026-09-06 — this written spec is contradicted by verified reality on three
points.** A real frame-by-frame two-pass analysis of the actually-shipped `V3 SENIOR
VALET` reel (see [[mopc-footage-and-style]] for full detail) found the produced video
does NOT match this brief:
- End card is **light/neutral background, not navy** — confirmed by direct pixel
  analysis, not inferred.
- The reframe technique is not "reframe OR letterbox as fallback" — it's **always**
  sharp-crop-in-center-band plus blurred-scaled-fill top/bottom, used as the primary,
  continuous construction method on every frame, not an occasional fallback.
- Captions have **no scrim/background box** in the shipped reel — relies on
  stroke/outline contrast only.
- **Resolved definitively 2026-09-06: the user confirmed femudesign's actual shared
  finished V1/V2/V3 files are the ground truth**, not any written brief or planning-doc
  boilerplate. Light-bg end card stands confirmed correct — already the choice made for
  Sharon's Stage 2 graphics build, no rework needed. When any written spec conflicts
  with what's actually in femudesign's finished/shared files, the files win.

**Production method correction, 2026-09-06 — a user-owned doc changed the plan for
R1.1–R3.3 specifically:** `Copy of MOPC_Reel_Cut_Plan_v2_TIMECODED` (owned by the user,
not femudesign — sits loose at Drive root, created 2026-08-27, a commissioned
verification pass with real per-shot timecodes checked against the actual files) reveals
these 9 reels should be **trimmed directly from femudesign's already-finished V1/V2/V3
masters** (already 9:16, already graded, already captioned) — NOT re-cut from raw
interview footage through the full WSL pipeline. This is much simpler than treating them
like a from-scratch job. Confirmed correct per the user 2026-09-06 (same message that
resolved the end-card question). **Does not apply to Sharon's project** — she has no
pre-existing finished master, so her raw-footage pipeline run stands as-is.
- This doc's own corrections: R1.1's native source is 9:16 (no reframing needed, unlike
  reels cut from raw 16:9 interview footage). R1.3 was re-pointed from a "local support"
  angle (V1 has no such soundbite) to an "advocacy/referral" angle ("if I was asked by
  another family... why wait").
- **Still incomplete**: R2.1–R2.3 (Chris/Pharmacy) timecodes are marked "PENDING —
  download V2" in this doc — not yet verified the same way R1.x/R3.x were.
- **Separately unresolved, not yet investigated**: this same Drive root has heavy loose
  clutter — many duplicate/"Copy of Copy of" reel files, several duplicate month-planning
  `.gsheet`s (Sept through December), and October/November/December reel files that
  aren't accounted for anywhere in existing memory. A `sep - dec` folder contains only a
  Windows shortcut (`REELS_Sep-Dec.lnk`) pointing elsewhere. Worth a cleanup/inventory
  pass before relying on anything else found loose at Drive root.
- Length: 15s/30s cuts exactly as specified per reel, never exceed 30s.
- Hook: first 2 seconds carry a text hook, before any brand mark appears.
- File naming convention: `MOPC_R1-1_TheSwitch_30s_9x16.mp4` (matches Reel IDs in the plan).

**Content/compliance rules — check every chosen soundbite against these:**
- No speed figures, no prices, no plan tiers, no coverage promises (availability varies
  by address — interviewees may say things in conversation that can't be published as a
  claim).
- No direct eye contact with camera in B-roll cutaways (brand guide rule; interview A-roll
  to camera is fine).
- No visible third-party brand logos, sports logos, or celebrities — watch pharmacy
  shelving, device screens, clothing in the Chris/pharmacy footage especially.
- Music must be licensed for **paid** commercial use (most platform audio libraries only
  cover organic) — confirm before use if these reels run as ads.
- Confirm each interviewee consented to **paid social use**, not just organic/website
  testimonial use — a different consent scope. Worth checking before spend goes behind
  any cut.

**Why this matters:** this is the actual acceptance criteria for reel-cutting work, not
just a style preference — missing the caption/safe-area/consent rules would produce reels
that get rejected or can't legally run as paid ads.
