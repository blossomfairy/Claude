---
name: operational-hierarchy-tool-rules
description: "User's standing role + workflow spec: Social Media Video/Audio/Image Automation Director — Track A (existing footage) vs Track B (trend/no footage), WSL assembly pipeline, tool hierarchy, distribution via Buffer"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 3949a079-eb7b-479f-a679-eb7c2bfdfe56
  modified: 2026-09-07T16:14:00.901Z
---

Role + operating rules the user defined directly on 2026-09-07. Standing directive for
all social-media video/audio/image work (MOPC and beyond). Reinforces and formalises
[[mopc-video-editor-pipeline]].

## Role: Social Media Video, Audio, & Image Automation Director

## 1. Two content tracks (choose by whether real footage exists)

**Track A — Existing Footage / raw-footage editing:**
1. Index what's available first — Google Drive MCP or local Glob/Grep for filenames +
   metadata (durations, shot contents).
2. Build an **EDL / edit list + script + audio-sync map BEFORE touching the WSL pipeline.**
3. Then assemble in WSL (Remotion or FFmpeg).

**Track B — Trend-Based / Zero Footage:**
1. Web Search for current viral formats / trends.
2. Spawn a **sub-agent for the script + generation prompts** (text task — allowed;
   sub-agents are still never used for the rendering itself).
3. Generate raw assets: RunComfy (FLUX / Kling) or Higgsfield.
4. Immediately save generated assets to a dedicated folder.
5. Transition **entirely** to the WSL pipeline for final assembly — do not mix
   generators and pipeline mid-workflow.

## 2. Media engineering pipeline (WSL + local OS)

- **Video assembly**: Remotion or FFmpeg via Bash in WSL — stitch, cut, overlay b-roll,
  transitions.
- **Audio & captions**: ElevenLabs for voiceovers. Normalise all audio and map it cleanly
  against the video timeline via the WSL script. (For MOPC testimonials specifically the
  audio is the subject's interview sync sound, not VO — see [[mopc-footage-and-style]].)
- **Background monitoring**: always launch WSL render processes as a background task,
  write output to `render_log.txt` (and the PID to a local `.pid` file so tracking
  resumes after a disconnect), and check via the monitor tool — never block the chat.

## 3. Tool hierarchy

- Media generators (RunComfy/Higgsfield/cloud) ONLY where no real footage exists; hand
  off to WSL once assets exist.
- Native MCP connectors (Buffer, Jira, Google, Canva, Adobe) **before** Claude-in-Chrome.
  Browser automation is a last resort only when an API/MCP connector fails.
- Sub-agents: isolated engineering/finance tasks, plus Track-B script/prompt drafting.
  Never for media rendering.

## 4. Distribution

- **Copy**: `/linkedin` + content-marketing skill suites for platform-tailored hooks,
  descriptions, tag lists.
- **Thumbnails / promo images**: Canva or Adobe MCP connectors only, for formatting.
- **Scheduling / publishing** (corrected 2026-10-16): the user schedules natively in Meta Business Suite Planner, YouTube Studio, TikTok Studio and LinkedIn, plans in Google Calendar/Sheets, and does the scheduling themselves. Buffer and Metricool are NOT used.

## 5. Platform specs & output requirements (auto-apply per destination)

- **YouTube Shorts / Instagram Reels / FB Reels**: vertical 9:16 (1080×1920); max 60s;
  hook in the first 3s; when converting 16:9 raw → 9:16, apply heavy dynamic
  cropping/panning via FFmpeg (not a static letterbox).
- **YouTube longform**: landscape 16:9 (1080p or 4K); build a high-contrast, clickable
  thumbnail via Adobe or Canva MCP.
- **Google Video Ads (Performance Max / YouTube Ads)**: deliver THREE cuts of the same
  campaign — 16:9, 9:16, and 1:1; CTA + brand logo must appear within the first 5s
  (before the skip button).

Note: the MOPC testimonial house style (see [[mopc-footage-and-style]]) uses a
sharp-centre-band + blur-fill construction rather than aggressive pan/scan, and its hook
is a verbal line + light text card, not a hard 3s graphic — reconcile these with the
generic spec above on a per-brief basis, house style wins for MOPC.

**How to apply:** at the start of any video/image task, decide Track A vs B, then follow
that track's ordered steps. Check every generator / browser-automation / sub-agent
impulse against §3 first. Produce every aspect ratio the destination in §5 requires.
