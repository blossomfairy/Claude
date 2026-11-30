---
name: mopc-brad-v1-reel
description: "Brad Hartlin (Pictou Lodge) testimonial reel v1, built 2026-09-29 from the user's timestamp marks in Jeff v22 style; where everything lives and the C:-disk trap"
metadata:
  node_type: memory
  type: project
  originSessionId: 71dd7a00-ff49-4758-9dc1-18c217e4438b
  modified: 2026-09-30T02:05:18.186Z
---

**Ask (2026-09-29):** "edit brad video, use brad 1of1 [= Interview - Brad 1of2.MXF]." The user gave these marks: 0:03 "I am Brad", 0:09 "Pictou",
1:25 "lots of changes", 1:58 "at first I didn't", and 3:51 "fantastic". No interviewer lines. B-roll inserts should be "a little
longer than Jeff's", and it "needs to be perfect". The user also said to learn any skill needed, and that became the [[mopc-testimonial-reel]] skill
(`~/.claude/skills/mopc-testimonial-reel`, scripts included).

**Build:** WSL `~/brad_v1` (plan.py / build_segs.py / mkcaps.py / build_brad.py; inserts.py + sub/ subclips in
the 71dd7a00 session scratchpad and copied into the skill). 72.5 s = 69.2 s body + Sep28 end card, 10 voice pieces
from a:0 (Brad's lav; interviewer +20 dB on a:2 vs a:0), 13 inserts of 2.2-2.4 s. The opener is drone DJI_0071 (a lodge orbit).
There's a hidden splice in "So by having a | high internet speed service provider", covered by insert 2908. The stutter
"I really, I" is dropped. Captions: "Hartlin", "Pictou", "the MOPC Network", "they delivered" (multi-model vote).
QC: -15.0 LUFS / -2.9 dBTP, 33 cuts, 0 duplicate frames. The Under Armour logo on Brad's shirt is unavoidable (flagged).

**Footage paths:** the client drive is at `G:\.shortcut-targets-by-id\1uhJdtOHGNbD0DsHKm8UKuczi1VcLG0q4\MOPC Network\...`
(RAW/Interviews, RAW/B-rolls/<Subject>, RAW/Drone). Brad b-roll is 437_2890-2925. 2921 has a Coca-Cola fridge and 2898
has a boom mic, so don't use either. Good clips: 2913/2911/2908 (MOPC hoodie), 2900@28s (conduit), 2925@85s (laptop on the MOPC site).

**v2 (2026-09-30), `~/brad_v2`:** the user flagged the bare "Fantastic." (it answered an off-mic "how would you rate reliability?"). The 3:41 line "I would rate MOPC's reliability as awesome" is the INTERVIEWER demoing (21 dB hotter on a:2), so it can't be used. P5a was replaced with Brad's own 7:31 line "Anyone that asked me about MOPC Network, I would say from the start to the finish, it's been a great experience" (450.745-456.685). That makes it 77.6 s, and i11/i12 moved +5.09 s. It was delivered in 4 music versions (warm/folk/rhythmic/percussive) to the Brad Drive folder, The user picked WARM on 2026-09-30, and it was copied to client Drive `Marketing/Social Media/October/24/brad_hartlin_pictou_lodge_v2_78s_9x16.mp4` (MD5 verified). That's the Day 24 'Subscriber Story (Brad)' slot in MOPC_October_2026_FOR_REVIEW. Sheet row 13 (Day 24) was updated 2026-09-30 through Chrome and verified via the Drive API. E13 has the new caption (Small Business Owner Sam, Brad's quotes only), F13 has the Drive link (file id 1vjLa7EcimHqSC97fTtUb0Yw-vut56RIK), and H13 has the notes (no hook card). Sheets gotcha: alt+Enter typing drops line breaks and froze the renderer, so enter the cell as a =".."&CHAR(10)&".." formula, then Ctrl+C / Ctrl+Shift+V it to values. Also, Enter moves the cursor down, so re-anchor with the Name Box before each cell. Music tooling: [[mopc-music-bed]] skill. Lyria is blocked (free-tier quota 0), RunComfy isn't installed, and ACE-Step waits on Colab.

**Why:** WSL's ext4.vhdx is on C:, so copying 15 GB of interview into WSL ate real C: space (it dropped 18 → 11 GB) before I
caught it. Read the MXFs in place and stream-copy subclips only. See [[claude-colab-reconnect-gotchas]] for GPU work instead.
**How to apply:** for any MOPC subject, start from the skill; never bulk-copy footage into WSL.

**v3 (2026-09-30), `~/brad_v3`:** the user asked for a smaller file and a low-skip length. It's 56.7 s (cut the repeated / secondary lines, kept every caption quote), with warm bed fitted and 10 inserts. The CRF 20 delivery is 45 MB, VMAF 97.5. It's in Production/Brad and October/24 as `brad_hartlin_pictou_lodge_v3_57s_9x16.mp4` (Oct/24 Drive id 1guJPmuTaSIvhRG5EVPNzQigqZTzNrxfH). Sheet F13/H13 now point to v3, and the caption is unchanged. The October/24 v2 copy was trashed via the Drive API on user OK (2026-09-30). The v2 master is kept in Production/Brad.

**v4 (2026-09-30), `~/brad_v4`: CURRENT.** The user rejected v3: "because you removed the pause it doesn't flow naturally". v3 joins had 0.06-0.39 s of heard pause; Brad's natural pause after a sentence is 0.48 s (p25 0.25). v4 uses the same lines plus pause_pad.py, so the sentence joins are 0.40-0.47 s (P5a->P5b 0.27, source-limited) and the P4c/P4d splice is kept at 0.18. It's 58.35 s, 46 MB (CRF 20, VMAF 97.5), -15.0 LUFS, and 10 inserts. It's in Production/Brad and October/24 (id 1Zt_Rn9_IkxvmiWsvT0MQVoIHTWBDviBg). Sheet F13/H13 now point to v4 (verified via CSV export); the caption is unchanged. The October/24 v3 copy was trashed on user OK; only v4 remains there. The v3 master is kept in Production/Brad. The method is saved in the mopc-testimonial-reel skill, section 9.
