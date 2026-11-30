---
name: mopc-tv-demo
description: "Stream MSC (MSCTV/TiVo) feature demo videos for MOPC: screen capture + hands-only living-room shots → captioned 9:16/16:9/1:1. Use for 'Stream MSC video', 'TV demo', 'TiVo reel'."
---

# MOPC Stream MSC demo videos

Stream MSC is MOPC's TV product and, as of 2026-11-30, has **no content at all**. This skill covers the gap.

## Verified product wording (user-supplied 2026-11-27, memory `mopc-tv-stream-msc`)
> "live channels, streaming apps, and on-demand entertainment through Stream MSC, brought to you by MOPC Network and featuring the TiVo experience. With TiVo's universal search and voice remote, it's easier to find what you want to watch."

Claims you can make without more sign-off: live channels, streaming apps, on-demand, TiVo universal search, voice remote.

These features were found only in app-store snippets (research 2026-11-30). **Confirm each one on the MOPC setup before claiming it:**
- Restart
- Watch up to 30 h after airing
- 2 streams
- 5 h cloud recording

These need client sign-off: pricing, channel lineup, bundles, and whether TV is sold to every subscriber.

**Differentiation:** Eastlink also runs TiVo, so the TiVo features alone are not a differentiator. Pair every demo with local, municipal and fibre proof, for example "Your local team sets it up" or "Owned by the county".

## Hard rules
- No third-party app logos (Netflix, etc.), league or team logos, or recognisable programme frames without rights. Blur the tiles, or use generic/own-channel screens.
- Screen captures must not show account names, emails, PINs or purchase history. Check every frame.
- Use hands-only talent unless you have a release (see `mopc-shoot-planner`). With a senior on camera, get paid-use consent.
- Burn in captions. Use Onest Bold and the MOPC palette, and pass `mopc-house-style` + `mopc_qc.py` before delivery.
- CTA: "Check your address" (availability) or call **1-833-727-2256**.

## Capture
1. **Screen.** HDMI capture of the set-top or app at native resolution and 30/60 fps, saved losslessly (`-c:v ffv1` or ProRes). On a phone or tablet, use the OS screen recorder with notifications off.
2. **Voice remote.** Film a close-up of a thumb pressing the mic button on the remote, then a cut to the UI responding. Record room tone and the spoken query clean (lav or shotgun).
3. **Living room.** Warm practical lighting, a TV wide shot (screen replaced in post with the clean capture), the couch reaction, and a winter cue (blanket, mug, snow at the window). No brand logos in shot.

## Build (ffmpeg)
- **Screen replace.** Corner-pin the clean capture onto the TV in the wide shot with `perspective`, or `overlay` when the TV faces the camera square-on. Add a slight glow and grain so it sits in the shot.
- **UI zoom.** Punch in on the search results with `zoompan` or `crop` keyframes, 1.0→1.25 over 1.5 s. Keep UI text at least 48 px tall at 1080 wide.
- **Callout pills.** Purple `#794E9E` pill with white Onest text and the green `#99C15C` CTA. Generate PNGs with the `mopc-motion-reel` helpers or PIL.
- **Audio.** Keep the spoken query audible, put a music bed under it with `mopc-music-bed`, and finish at −15 LUFS / ≤ −1 dBTP.
- **Ratios.** Hand the master to `mopc-ad-cutdowns` for 9:16, 16:9 and 1:1, and a 6 s bumper.

## Concept bank (Dec 2026 – Feb 2027)
| Concept | Hook (0–3 s) | Length |
|---|---|---|
| "Say it. Find it." | Thumb on the voice remote, then "find It's a Wonderful Life" | 15 s 9:16 + 3-card carousel |
| Holiday movie night with a grandparent | A senior asks the remote, the result pops up, they smile | 20–30 s |
| Missed the puck drop? | "Boxing Day, missed the first period?" then Restart (**verify Restart first**) | 15 s + 6 s bumper (World Juniors Dec 26 – Jan 5) |
| Game + rom-com | "One stream for the game, one for the movie" (**verify 2 streams**) | 15 s (Super Bowl / Valentine's, Feb 14 2027) |
| One search, everything | Live → app → on-demand in one search | 3-card carousel |

Do not name the leagues or events in ads. Say "the big game" and "holiday hockey".
