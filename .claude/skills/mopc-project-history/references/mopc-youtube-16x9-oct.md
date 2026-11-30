---
name: mopc-youtube-16x9-oct
description: "2026-10-05 YouTube 16:9 versions of the October reels + bumper series; v1 (pillarbox) rejected, v2 rebuilt per reel type; FS7 footage is S-Log3; deliver to own My Drive folder, never femudesign's"
metadata:
  node_type: memory
  type: project
  originSessionId: 6305f8e8-be42-492b-8538-7658372f998f
  modified: 2026-10-06T03:37:18.408Z
---

**Asks (2026-10-05):** "do 2nd copy for youtube, horizontal" (all October reels) -> "bumpers are not good, learn new skills"
-> "don't add items in the femudesign folder, create a second folder" -> "these videos are not good, find a better way".
The user chose the mix plan and said ALL v1 outputs were not good (pillarboxed reels, Jeff/Brad 16:9, bumpers).

**Delivered v2** to `G:\My Drive\MOPC YouTube 16x9 - Oct 2026\` (MD5-verified): `1 Organic posts - 16x9 (v2)` (Jeff, Brad
+ .srt files, Owned by the County, Referral, Cyber, Thanksgiving/Seniors/Cozy via AI reframe) and `2 Bumper ads - 6s series
(v2)` (jeff_reliable, brad_delivered, brad_biggest_change, each 16:9 + 9:16). v1 moved to `_old v1 (replaced)`. Three empty
old folders remain (the sandbox blocks deleting under G:\My Drive).
**Open:** Small Business Week native rebuild (needs Carly + Sharon raw; pull to `~/yt169/raw2` started), and Fall in Pictou
(Higgsfield blocked it as `ip_detected`, not charged; keep it as a Short or get the licensed horizontal stock from femudesign).
Higgsfield: 830 credits left after 3 reframes (111 each).

**Key findings:**
- YouTube Help says don't add padding/bars (the player adapts), and vertical <= 3 min = a Short. So the natural YouTube
  home for the 9:16 reels is Shorts. 16:9 only for a real horizontal edit.
- **All MOPC Sony FS7 II footage is S-Log3/S-Gamut3.Cine** (Cine EI, monitor LUT tag "R709 800%", blacks at code ~95).
  Every MOPC reel so far used a guessed `eq` grade. Use the colour-science LUT (`youtube-bumper-ads/scripts/mklut.py`, EXP
  0.60 SAT 0.80; 0.45 for bright windows) for all future MOPC edits.
- femudesign's Seniors Day reel has no audio (silent track); I added the MOPC warm bed.

**Why:** the user wants their own share-ready folder, and quality was rejected twice. **How to apply:** for any MOPC
horizontal/YouTube work, start from skill `youtube-bumper-ads` (methods table + scripts); WSL work dir `~/yt169` (raw/,
raw2/ hold ~40+ GB of re-pulled MXFs; delete after approval). Related: [[mopc-google-youtube-planner-oct]],
[[google-drive-main-storage]], [[mopc-video-editor-pipeline]].

**2026-10-08 bumper series extended to every interview** (user loved Jeff/Brad bumpers): Chris, Carly, Gary & Lynn,
Sharon added (16:9 + 9:16 each, 14 files in `2 Bumper ads - 6s series (v2)`). Lines + method in skill youtube-bumper-ads.
**Open honesty flag:** Jeff's ("reliable, affordable, keeps us connected") and Chris's ("fast, reliable, keeps us
connected") lines are the interviewer-fed tagline (Jeff: interviewer read it first at 396 s; Chris: "you tell me again"
at 181 s; Sharon admitted no personal experience before being fed it). Offered swaps to own-words lines
(Jeff: "MOPC Network has improved operations greatly."). Paid-use consent per person still unconfirmed.
**2026-10-08 user: "only do interviews"** -> scope is the interview bumpers only. Small Business Week rebuild and Fall in
Pictou are DROPPED (don't resume). Still open on the interviews: the Jeff/Chris coached-line decision + paid-use consent.
**2026-10-08 Carly bumper redone** (user: "redo carly"): b-roll 2829 is 3.34 s, so in 1.1 ran out (empty field); now in 0.7, 9:16 tracking pan + 0.85x, 16:9 opener tighter. v1 moved to `_old carly v1`; MD5-verified. Drive folder holds only Jeff/Brad/Carly. Chris, G&L, Sharon exist only in WSL ~/yt169/out2 (Sharon file = very_happy_4s, not friendly_service): not uploaded yet.
