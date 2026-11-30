---
name: mopc-jeff-v19-housematch
description: "Jeff Parker (Parker's Barn) reel rebuilt 2026-09-09 to match Sharon v19 house style from raw; no femudesign Jeff reel exists; build recipe, segment/insert map, delivery paths"
metadata:
  node_type: memory
  type: project
  originSessionId: 6d89b002-7c4d-4224-b461-e212623e9384
  modified: 2026-09-29T02:40:56.707Z
---

**Ask (2026-09-09): "do jeff video exactly like sharon."** femudesign has shipped NO Jeff reel
(only Sep21/Sep24/Sep28 exist; Sep28 = Sharon), so Jeff was built from raw to the Sharon v19
look ([[mopc-sharon-fromscratch-provenance]]): tight 9:16 crop from the 4K MXF, purple-pill
Nunito captions (y-bottom 1499), "Ready for a better connection?" hook 0.3–3.2s, 300px logo bug
top-right, graded b-roll inserts 1.25–1.5s with the pill continuing over them, hard cuts, and
femudesign's own light endcard lifted straight from Sep28 (61.23s→end, silent).

**Deliverable:** `jeff_58s_v19_housematch.mp4` — 62.3s (58.3s body + 3.97s endcard), 1080x1920,
23.976fps, 23 cuts, -15.0 LUFS / -1.2 dBTP (Sep28 = -14.9/-1.2), 1.6% dup frames in body.
In Windows Downloads + Drive `MOPC Working (Amy) → Video Pipeline Outputs → Production_Workspace
→ Jeff` (next to the older `jeff_cut1/2/3_v1` files). WSL work dir:
`Production_Workspace/Jeff/graphics-build/v19-work/` (segs, inserts, cap PNGs, sheet, build logs).
Scripts: `build_jeff_v19.sh` + `mkpngs_jeff.py` in the 09-09 session scratchpad
(`…/e3f526d3-…/scratchpad/`) — copy into WSL before they get cleaned.

**Structure:** J7 tagline (raw 410.47, 3.45s, hook over it) → J1 intro (33.931, 5.109) →
J2 "I actually had an internet service…" (157.15, 11.184; dropped the redundant first sentence
like Sharon v2) → J3 Saturdays/vendors (169.014, 9.883) → J4 improved operations (190.258, 7.112)
→ J5 barn tours / urban-in-rural (204.50, 14.36; starts after the stray "it.") → J9 "phenomenal…
seamless" closer (571.852, 7.188). Framing alternates WIDE `crop=864:1536:1795:140` (J7/J2/J4/J9)
and TIGHT `crop=660:1173:1897:160` (J1/J3/J5) — femudesign alternates on Sharon; identical
framing every segment reads as jump cuts (first render only scored 17 scene cuts).
Inserts (timeline s): 2849 barn+tractor @4.95, 2887@35 interior drapes @15.0, 2853 flowers @22.87,
2887@12 FaceTime @34.52, 2887@17 pointing @39.64, 2859@2 walk-up @45.56, 2875@18 install @53.40,
2878@0.3 handshake @57.0 (soft grade — clip is already bright).
Grades: TH `eq=contrast=1.6:brightness=0.08:saturation=1.8` (barn interior is flat/warm);
b-roll = the v19 fitted `eq=contrast=1.8:brightness=0.12:saturation=2.0`.
Captions: hand-chunked clause pills from `_transcribe-inbox/out_jeff/jeff.json` word timings
("burn"→"Barn", "dome"→"Domes"). Hook text needed a heavy stroke+shadow — white text over Jeff's
white shirt was illegible with Sharon's light shadow.

**Music (2026-09-09, user said "go ahead"):** Sep28 carries a continuous music bed (no silence
until 64.5s of 65.2), so Jeff got one too: `~/video-editor/assets/audio/mopc_bed_warm_acoustic_v1.wav`
(one of six AI beds generated 09-07/08 in that folder; picked as closest to Sep28's outro by
spectral centroid, ~1.2 kHz vs Sep28 ~1.3 kHz — americana/rhythmic/percussive were far brighter).
Delivered `jeff_58s_v19_housematch_music.mp4` (Downloads + Drive Jeff folder, alongside the
no-music `jeff_58s_v19_housematch.mp4`). Recipe in `v19-work/mix_music_jeff.sh`: bed pre-gained to
-22 LUFS, fade-in 0.8s, static duck x0.36 under dialogue (bed -30.8 LUFS body), swell to x2.0
over 1.5s once dialogue ends, fade-out 60.8–61.8 so it ends ~0.5s before picture (Sep28 ends
0.7s early). Result -15.1 LUFS / -1.2 dBTP; endcard region -23.7 LUFS vs Sep28 -21.4. Sharon v19
still has femudesign's original bed; the same script can bed Sharon or any future cut.

**v20 (2026-09-28), rebuilt from scratch on the user's OpenCode brief:** work dir `~/jeff_v20` (WSL):
`plan.py` (voice windows, cut points snapped to the quietest 10 ms of a:0), `build_segs.py`, `mkassets.py`,
`build_v20.py`, `qc.sh`. **Jeff's lav is track a:0**: on a:0 the interviewer sits 16.6 dB under Jeff, but on
a:2/a:3 it's only 1.4 dB (a room mic). v19 used a:2/a:3, which leaked the interviewer. The user's raw-interview marks
2:33/3:10/4:02/5:02 land exactly on Jeff's answers. "1:33" is the tail of the founding answer ("six weddings…
eight"). The intro take used is the one at 62.8s, which runs straight into "created in 2015". The black dog is visible bottom-left
in the WIDE crop during that intro. The full b-roll set (40 clips, 437_2849-2889) is in the Downloads Drive-export zips;
extracted to `~/jeff_v20/broll_full`. Best finds: 2850 barn parking sign, 2880 dome exterior, 2881 tech mounting
antenna + dish close-up, 2889 FaceTime tour OTS, 2879 handshake with both dogs. 2878's handshake has a
camera operator in frame, so don't use it.

**v21 (2026-09-28), user feedback on v20:** no corner logo (end card only), no hook text at the start, captions in
**Onest-Bold** (femudesign Branding/Font, see [[mopc-brand-facts]]), wider framing because "too close, can't see the dogs; they
are part of his life". The user chose option A: full-height 1215x2160 crops alternating DOG side x=1330 (black lab) and
CEN side x=1660. It ends on Jeff's own tagline take at 416.33-420.25 ("MOPC Network, it's reliable, affordable, it keeps us
connected."). The 396-400 take is the INTERVIEWER reading the line (median -51 dB on a:0). The warm_acoustic bed's
outro fades to about -40 LUFS from 59 s, so for a 63 s cut, loop one bar (92.3 BPM = 2.60 s) at 30 s with an 0.8 s crossfade. The
end card is then -21.9 LUFS. Drive `…/Production_Workspace/Jeff/jeff_parker_v21_63s_9x16.mp4`, id 1Nwt4QLX_G82KtPqg9V6skTZT892-iIYj.
**v22 (2026-09-28):** the user asked why the first frame and the frame before the end card were there. (1) The static opener crop showed
an empty barn wall while Jeff walked in, so 2859 now starts at 0.6 s with a straight crop pan from centre 0.22 to 0.44 over 2.2 s
(an eased pan lagged and clipped him). (2) femudesign's Sep28 end card fades its logo up out of white (their own reel
hard-cuts to it), which reads as a white flash. The end card now starts at Sep28 61.62 s (logo solid, button still popping in),
with a 0.3 s alpha dissolve over Jeff's last frames. Total 62.5 s. Drive id 1FsfWMyEtTvE-o3N9einb2uC9LNrwMBW3.
Gotcha: `pkill -f <name>` inside `bash -lc "..."` matches its own command line and kills the caller. Use `pkill -f '[n]ame'`.
On 2026-09-28 the user asked for v22 to be moved into `MOPC Network/Marketing/Social Media/October`, replacing v20. Done
server-side with rclone (the ID is kept), and v20 went to the Drive trash. The October folder also holds day folders (1, 5, 8…27) and
`MOPC_October_2026_FOR_REVIEW_v8_testimonials.xlsx`, which may still reference v20. rclone's remote `diabamy` uses the shared
client_id, which is being retired during 2026 (it prints a NOTICE on every call).
Earlier, someone had moved v20 into `MOPC Network/Marketing/Social Media/October` (it has the same ID), so the team files posting copies there.

**Gotchas (durable):** `alimiter` defaults to `level=true`, which re-normalises output to 0 dBFS
and silently defeats the true-peak ceiling — always `alimiter=limit=X:level=false`. Google Drive
desktop is mounted at `G:\My Drive` — copy renders there with PowerShell `Copy-Item`; the Chrome
`file_upload` tool caps at 10 MB and Drive MCP `create_file` needs base64, both useless for video.
