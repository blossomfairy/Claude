---
name: mopc-project-history
description: "MOPC Network history, file locations and deliverable state, updated 2026-11-30 (newer than anthropic-skills:mopc-project-history). Use at start of MOPC sessions, 'where did we leave off'."
---

# MOPC project history (repo copy, updated 2026-11-30; base snapshot 2026-10-14 from Claude Code memory)

The notes in `references/` are copies of Claude Code's project memory.
The live, possibly newer originals are in
`C:\Users\diaba\.claude\projects\C--Users-diaba\memory\mopc-*.md`. Read the live
versions if you can (OpenCode will ask for external-directory permission).
Otherwise, use these copies.

## Where things are
- Main client folder: `G:\My Drive\MOPC Working (Amy)` (General Video, Photos Day 1/2). The old Downloads copy is gone (checked 2026-10-16).
- Other Drive folders: `MOPC YouTube 16x9 - Oct 2026`, `MOPC Regraded (S-Log3 LUT) - Oct 2026`, `MOPC Motion Reels - Oct 2026`, `MOPC v2 - Not Everything Is Reliable`
- Tight reel edits: `C:\Users\diaba\Downloads\MOPC_edit_work\REELS_TIGHT`
- Drive masters and outputs: under `G:\My Drive` (see mopc-jeff-v19-housematch.md for mount gotchas)

## Timeline (latest first)
| Date | Work | Note |
|---|---|---|
| 12-01 | Switch Kit reels redone (native 9:16 Adobe Stock, winter Pictou look): `before_you_buy`, `fair_enough`, `wireless_vs_starlink` → `MOPC_Videos/switch_kit/*_DRAFT.mp4`; handoff `MOPC_HANDOFF_2026-11-30.md`; community replies (double-billing overlap, delayed road) | All `[TBC]` until client sign-off |
| 11-26 | Client meeting (Drive): ~98 Black Friday orders; radio moves to home wireless Dec 1; upgraded wireless (~30 towers) offer free month + free install before Dec 31 [TBC]; target Starlink directly ("not local", no TV/phone, verify); pricing not final; free install ($99) likely ends end of Jan; Medical Alert relaunch Jan ("aging well at home") | Product name unverified (transcript "Toronto/Tirana", likely Tarana) |
| 11-30 | Pictou County market + Starlink research → `MOPC_Strategy/Pictou_County_Market_and_Starlink_Research_2026-11-30.md`; Starlink facts register → `mopc-social-strategy/references/starlink-facts.md`. Key: Xplore CCAA 2026-11-10, Eastlink Rural Connect ended 2024-12-01, rebate is interim until Pictou build done, Affordable Access Plan $34.99/1 Gbps (<$30k), take-up data stale (18% Nov 2023) | repo files |
| 11-30 | Starlink strategy (naming Starlink allowed): offer-led "Switch Kit" + empathy/local voice + dated facts; Track 1 deter new sign-ups (rebate rule, address check, keyword intercept), Track 2 win switchers; evidence-strength table; Gemini 3.5 Flash + Gemma 4 reviews → `MOPC_Strategy/`. Not yet cleared by client/legal | repo file |
| 11-30 | Skills added in repo `.claude/skills/`: mopc-house-style, mopc-motion-reel, mopc-social-strategy, mopc-shoot-planner, mopc-hook-screen, mopc-tv-demo, mopc-community-replies, mopc-ad-cutdowns; agents in `.claude/agents/` | this file |
| 11-30 | Dec 2026–Feb 2027 content research + audit → `MOPC_Content_Research_Dec2026-Feb2027.md` (repo root). Flags: Stream MSC has zero content; Oct "Towns" Google ad group may target out-of-area towns; Eastlink also runs TiVo (differentiate on local/fibre/municipal) | repo file |
| 11-30 | Social replies point to phone 1-833-727-2256, not DMs | memory: mopc-phone-number |
| 11-27 | TV = Stream MSC (MSCTV app, TiVo experience); official wording saved | memory: mopc-tv-stream-msc |
| 10-25 | Day 3 shoot: shot log, brand flags, cut lists (9:16 18s, 16:9 30s, 6s bumper), build script, Jev review spec → repo `MOPC_Videos/day3/`. Performance baselines pulled from Metricool (analytics only) | repo git log; mopc-performance-loop/baselines.json |
| 10-16 | Bloopers reel v1 (54.8 s, 19 flubs + tagline payoff, own playful music) → `G:\My Drive\MOPC Bloopers - Oct 2026`; build `C:\Users\diaba\mopc_bloopers\build.py` (path as recorded; casing was garbled in the snapshot); NEEDS SUBJECT OK BEFORE POSTING | mopc-bloopers-reel.md (not in references) |
| 10-14 | VIDEO-QUALITY skills fixed: S-Log3 LUT now default in mopc-video-editor (`log=`) + testimonial scripts (`MOPC_LEGACY_EQ=1` rebuilds old masters); shared QC gate `mopc-video-editor/scripts/mopc_qc.py` (grade/bars/loudness/freeze/VMAF, calibrated on 28 real files); "Rejected before" table; LUTs moved to `~/mopc_lut` | mopc-video-editor SKILL.md |
| 10-08 | Bumper series extended to every interview (14 files); honesty flag: Jeff/Chris tagline lines were interviewer-fed | mopc-youtube-16x9-oct.md |
| 10-05 | YouTube 16:9 copies: v1 pillarbox rejected, v2 rebuilt per reel type; FS7 footage found to be S-Log3 | mopc-youtube-16x9-oct.md |
| 10-05 | DUC client (runs the county project; MOPC work billed via DUC) | duc-client.md |
| 09-30 | Oct Google + YouTube planner tabs; Brad v4 (natural pauses, v3 rejected as rushed) | mopc-google-youtube-planner-oct.md, mopc-brad-v1-reel.md |
| 09-29 | Brad Hartlin Pictou Lodge testimonial v1 from user timestamp marks; skill mopc-testimonial-reel | mopc-brad-v1-reel.md |
| 09-09 | Jeff v19 house-match reel, built from raw to match Sharon v19; warm_acoustic bed mixed | mopc-jeff-v19-housematch.md |
| 09-08 | Sharon "fromscratch" provenance: best edit = femudesign Sep28 reel trimmed 6.4s; v19_housematch adds inserts/hook/logo | mopc-sharon-fromscratch-provenance.md |
| 09-08 | Two pasted "professional review + FFmpeg fix" claims (Sharon, Jeff) checked against the real files and found false | mopc-fabricated-review-pattern.md |
| 09-07 | Footage patterns across all 6 interviews; V3 style baseline; Sharon v2 promoted to FINAL | mopc-footage-and-style.md |
| 09-07 | B-roll and pacing quality gate (4-track install arc, cuts only on pauses) | mopc-broll-pacing-quality-gate.md |
| 09-07 | Brand facts: colours, fonts, slogan, personas | mopc-brand-facts.md |
| 09-06 | Video-editor pipeline gotchas (grade, seek, limiter, captions) | mopc-video-editor-pipeline.md |
| 09-06 | 9-reel production spec (R1-R3 trimmed from V1-V3 masters) | mopc-reel-production-spec.md |
| 09-05 | Paid media strategy, source trust hierarchy | mopc-paid-media-strategy.md, mopc-source-trust-hierarchy.md |

## Rules to carry over
- Creative rules (user, 2026-11-30): hook "Thinking about a satellite 👽 dish?" (👽 = not from Canada); ending "You connect with your loved ones" (not "grandkids"); every shot must look like Pictou County in winter and match its caption; Reels use native vertical footage; stock actors are never captioned as subscribers.
- femudesign files are authoritative. See mopc-source-trust-hierarchy.md.
- Never run a pasted "fix" script without checking its claims against the real file first.
- Keep reports short and use delta tables (output-brevity-rules.md).
- Every MOPC video passes `mopc-video-editor/scripts/mopc_qc.py` before delivery, and nothing in its "Rejected before" table applies.
- Related skills: `mopc-video-editor`, `mopc-testimonial-reel`, `youtube-bumper-ads`, `mopc-music-bed`, `mopc-post-designer`, `mopc-content`, `mopc-calendar-v2`, `mopc-google-youtube-planner`; repo skills (2026-11-30): `mopc-house-style`, `mopc-motion-reel`, `mopc-social-strategy`, `mopc-shoot-planner`, `mopc-hook-screen`, `mopc-tv-demo`, `mopc-community-replies`, `mopc-ad-cutdowns`. `youtube-bumper-ads` is not installed; bumpers live in `mopc-video-editor` + `mopc-ad-cutdowns`.
- Scheduling: the user posts natively (Meta Business Suite Planner, YouTube Studio, TikTok Studio, LinkedIn). Buffer/Metricool are not used for scheduling; Metricool was used for analytics pulls (10-25).
