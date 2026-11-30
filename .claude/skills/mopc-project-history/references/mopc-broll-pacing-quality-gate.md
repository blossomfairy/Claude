---
name: mopc-broll-pacing-quality-gate
description: "Hard quality gate for MOPC testimonial edits — the mandatory Technician Install Arc b-roll tracks, plus audio cut/crossfade rules. A cut is NOT on-spec without these."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 3949a079-eb7b-479f-a679-eb7c2bfdfe56
  modified: 2026-09-07T16:47:32.500Z
---

User-enforced quality gate, stated 2026-09-07. A MOPC narrative/testimonial video may
**not** be called "complete" or "on-spec" if its b-roll is only venue + rally footage.
This matches the femudesign b-roll playbook derived from V1/V2/V3 + the general spots.

## 1. B-roll variety — the mandatory "Technician Install Arc"

Every narrative cut must inject all four tracks:
- **Track 1 — arrival:** MOPC truck / technician arriving.
- **Track 2 — hardware hero:** close-up of the white cylindrical mesh router and/or the
  MOPC-branded ONT box. *(Caveat: Sharon's own 45-clip b-roll set does NOT appear to
  contain a clean router/ONT hero shot — check the cross-subject b-roll or flag as a gap
  for her cuts specifically.)*
- **Track 3 — practical install detail:** tool belts, wire/cable carry, ladder carry,
  wall / roof / soffit mounts. *(Sharon HAS these: clips 2948-2956, 2962-2966.)*
- **Track 4 — resident interaction:** the local subject actively using the device, or the
  technician-with-subject exchange at the door. *(Sharon: 2943 phone/scheduler, 2952/2957/
  2958 tech + Sharon at the clubhouse door.)*

## 2. Audio cut + crossfade rules

- **No abrupt timeline cuts.** Visual jump-cuts only land on a verified silence from
  `transcript/silences.txt` (the 638 mapped pauses > 0.5s, noise floor -30 dB).
- **Audio source:** map explicitly to streams **`0:a:2` and `0:a:3`** (the primary mic;
  a:0/a:1 are quieter boom/ambient at -35 dB, a:4-a:7 are dead at -91 dB — verified
  2026-09-07). `amerge` a:2 (+optionally a:0) → `loudnorm=I=-14:TP=-1.5:LRA=11` → limiter.
- **5-frame audio cross-fade at every edit boundary** to kill digital clicks and vocal
  truncation.

**Why:** the shipped Sharon v1 failed exactly this gate (generic rally b-roll only, one
door shot, abrupt cuts). See [[mopc-footage-and-style]]. Apply to every re-cut.
