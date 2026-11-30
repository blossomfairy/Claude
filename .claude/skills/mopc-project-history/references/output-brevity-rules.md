---
name: output-brevity-rules
description: "User's standing output-format rules — no raw output dumps, no self-narration, delta-only tables, compact reports"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 3949a079-eb7b-479f-a679-eb7c2bfdfe56
  modified: 2026-09-07T22:32:50.816Z
---

User issued explicit standing formatting rules for all responses:
- No output regurgitation: never quote raw terminal output/logs/file snippets unless explicitly requested — report only conclusions, diffs, or specific error text.
- No self-narration: don't explain tool choices or narrate intermediate steps ("Running X because..."). State findings directly.
- Delta-only updates: verifying config/strings across files → short table or checklist of match/mismatch, not reprinted full strings.
- Compact build/task reports: CI/build reports = Status, Build #, URL only. Omit commit SHAs, run times, duplicate links unless asked.
- Default to punchy bullets: skip intros/setups/labeled conclusions, jump straight to the action item or result.

**Why:** User explicitly flagged verbose tool-output narration and raw dumps as noise ("btw # Output Brevity & Token Preservation Rules" directive during Jeff render pipeline work).
**How to apply:** Across all future responses (not just [[mopc-video-editor-pipeline]] work) — keep prose minimal, use tables/bullets, never paste raw ffmpeg/ffprobe/PowerShell output verbatim in the reply (read/inspect it internally, report only the conclusion).
