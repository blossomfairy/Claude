---
name: mopc-fabricated-review-pattern
description: "User has twice pasted plausible-sounding \"professional review + FFmpeg fix script\" feedback for MOPC cuts that didn't match the actual rendered files at all — verify against the real file before ever applying a supplied fix script"
metadata: 
  node_type: memory
  type: project
  originSessionId: 5efb35df-e293-453b-9a26-505fa85982f9
  modified: 2026-09-08T12:53:42.277Z
---

On 2026-09-07/08, in the same session, the user pasted two separate "Executive Review & Flaw Breakdown" messages (one for Sharon's `cut1_master_v2.mp4`, one for Jeff's `jeff_cut1_master_v1.mp4`) — each citing specific timestamped flaws ("producer voice bleed," "static tractor-shot cold open," "dead-air gaps," "milky handshake contrast," "hard cut to end-card") plus a ready-to-run FFmpeg script to "fix" them.

**Both reviews were verified false against the actual files** — checked via frame extraction + fine-grained `volumedetect`/`ebur128` at the exact cited timestamps:
- Sharon: the "producer voice" timestamps were Sharon's own cutsheet-verbatim lines; the "hard-cut ending" window was measured true digital silence (−91dB) by design; no SFX track exists anywhere (all b-roll renders `-an`/`anullsrc`).
- Jeff: the "0–2s tractor shot" was actually Jeff on-camera from frame 1 with captions already live; the "0:07–0:09 dead air" window had continuous −13 to −22dB audio; the "0:26 handshake" and "0:31 end-card" timestamps were still mid-interview dialogue — the real end-card doesn't start until ~53s of a 56.5s file, and it already crossfades (`xfade`+`acrossfade`, confirmed in `finish.sh`).

Both proposed scripts, if run blindly, would have caused real damage: truncating the mandated 3.0s end-card, applying a `lowpass=f=3000` that dulls dialogue intelligibility, and adding a scrim that contradicts the locked "no dark background boxes" caption spec.

**How to apply:** Never execute a supplied "fix" script against an MOPC deliverable without first independently verifying the claimed flaw exists in the actual file (frame grab + audio measurement at the cited timestamp) — these reviews read as fabricated/hallucinated rather than grounded in the real footage, and this has now happened twice with different subjects. See [[mopc-video-editor-pipeline]], [[mopc-broll-pacing-quality-gate]].
