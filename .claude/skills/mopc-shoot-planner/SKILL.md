---
name: mopc-shoot-planner
description: "Plans MOPC Network shoots and indexes footage: install-arc shot lists, router/ONT hero, Stream MSC, winter b-roll, releases incl. paid use, ffprobe inventory. Use for 'MOPC shot list', 'release', 'ingest'."
---

# MOPC shoot planner

Plan what to film before a MOPC shoot, get the right consent, and inventory footage after. Editing belongs to
`mopc-video-editor`; strategy (what the footage is for) to `mopc-social-strategy`.

Ground rules (Install Shoot Ad Guide, Oct 8 2026, Matt Dunlop shoot; brand guide via reel-production-spec):
- **Face first.** Every spot opens on the person talking, in their own sound. B-roll only after we have seen them.
- **Eye line** to the interviewer beside the lens; no direct eye contact in b-roll. Interview A-roll to camera is fine.
- **Questions, not lines.** Ask, never feed. Keep what people actually say.
- A face and "Pictou County" in the first 3 s (Meta) / 5 s (YouTube), spoken or as a name tag.
- Shoot both **9:16 and 16:9** (Oct 8 guide). Recommended (not a MOPC rule): clips 5 s+, hold 2 s either side of the action.
- Keep out of frame: house numbers, street signs, personal details, third-party logos, sports logos, TV-screen
  brands, celebrities.
- Soundbites with speeds, prices, plan tiers or coverage promises cannot be used as claims, however natural.

## 1. Technician Install Arc (mandatory: all 4 tracks in every narrative cut; broll-pacing-quality-gate)
| Track | Shots |
|---|---|
| 1 Arrival | MOPC truck pulling in (wide, then door logo detail); tech stepping out; walk to the door |
| 2 Hardware hero | See section 2 |
| 3 Install detail | Tool belt, cable carry, ladder carry, wall/roof/soffit mount, drill, cable clip run, splice/patch (hands) |
| 4 Resident interaction | Door greeting; tech explaining; resident first use (video call, music, TV); goodbye wave |
Plus a lit **inside** pass of dark install spots: past wall-mount/doorway shots needed a lift in grade.

## 2. Router / ONT hero (known gap)
Sharon's 45-clip set had no clean router/ONT hero. The only fill so far is `Carly_2844.MXF` (~22-24 s, a hand-off
of a small MOPC-branded ONT/modem unit; footage-and-style). There is still **no dedicated, clean hero shot**:
- White cylindrical mesh router on a shelf/table: locked-off 10 s; slow push-in 10 s; rack-focus from a family
  photo to the router; status light coming on.
- MOPC-branded ONT on the wall: straight-on, 3/4 angle, hand plugging in the cable, light turning green (UNVERIFIED:
  check the real LED colours on the day).
- Unboxing hands, no faces. Clean background, no other brands, no serial-number labels readable.

## 3. Stream MSC (TV): zero content so far, highest priority
Hands-only living room + screen capture (`mopc-tv-demo` builds the edit):
- Hands with remote on a couch arm; thumb on the voice button; lips out of frame or over-shoulder.
- Over-the-shoulder TV, warm lamp, blanket, mug (winter evening feel). TV screen: blank or our own capture only.
- **Screen capture** of the Stream MSC/TiVo UI: home screen, universal search, voice search result, an app row.
  Capture the UI directly (HDMI capture or the app's own recording). Do not film live broadcast content or channel
  logos: rights UNVERIFIED; ask the client what may be shown.
- Copy for the edit uses the official wording in `mopc-social-strategy`; no channel counts or prices.

## 4. Winter b-roll (Dec-Feb)
- MOPC truck in snow; tech in winter gear at a door; boots on a snowy step; ladder on a cleared wall.
- Rural Pictou County homes at dusk with warm windows; snow on a mailbox (no house number); plow pass (wide).
- Inside: kitchen-table video call (screen faces away or is our own call), kids' homework, TV night, woodstove.
- Heritage Day (Feb 15 2027) and community moments: only at public events with organiser permission.
- Cold-weather: batteries in an inside pocket; let lenses warm before going indoors to avoid fog.

## 5. Interview questions that worked (Oct 8 guide)
"Who do you call the most?" · "What were you expecting today? How did it go?" · "What's the first thing you'll use
it for?" · "What do people ask when a neighbour got fibre and they didn't?" · "Walk me through what you're checking."

## 6. Release and consent checklist (before anyone is identifiable)
- [ ] Signed photo **and** video release from everyone on camera (Oct 8 guide).
- [ ] Scope ticked separately: organic social, website, **paid advertising** (paid use is a different consent scope;
      reel-production-spec) and any period limit.
- [ ] Minors: parent/guardian signature; no surname, school, or location detail. No kids without it (Family B rule).
- [ ] Property release for the home interior/exterior if recognisable.
- [ ] Staff on camera also sign (paid ads use them too).
- [ ] Testimonial scope: subject only endorses what they said. Do not cut them next to a product they did not
      mention (e.g. TELUS Health Medical Alert) unless they used it and agreed.
- [ ] Bystanders: blur or reframe; no consent, no face.
- [ ] Music licensed for paid use if the cut runs as an ad.
- [ ] AI-generated or AI-altered shots logged so copy can disclose them (`mopc_claims_lint.py --ai`).
- [ ] Log each release: date, first name, scope, clip names (location: ask the user; none on record).

## 7. After the shoot: ingest
```
python scripts/mopc_ingest.py --root <footage dir> --out inventory.csv [--measure] [--sheets <dir>] [--since YYYY-MM-DD]
```
CSV columns: file, kind, duration_s, width, height, orientation, fps, codec, profile, pix_fmt, bit_depth,
color_transfer/primaries/space, audio_streams, created, luma_min/max, sat_avg, log_gamma_guess, sheet.
- `log_gamma_guess` order: HLG/PQ tag > "log" in metadata or filename > 10-bit flat frame (needs `--measure`) >
  SDR. It is a guess: confirm the camera picture profile with the shooter before grading (`mopc-color-grade`).
- Known source facts: interview masters are 4K 23.976 fps with the primary mic on `0:a:2`/`0:a:3`
  (footage-and-style); finish at native frame rate.
- Reads files in place, never copies. Then tag Track 1-4 per clip by eye from the contact sheets.
