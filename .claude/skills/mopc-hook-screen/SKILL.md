---
name: mopc-hook-screen
description: "Scores MOPC hooks, first-3s supers and captions for an older, muted Facebook audience: muted clarity, local cue, stop-scroll, tone, claim safety. Use for 'screen these hooks', 'which MOPC hook'."
---

# MOPC hook screen

A fast first filter for MOPC hooks before they go to the client or into an edit. MOPC's core audience is older
(Bob 65, Olivia 50), Facebook-first, and watches **muted** (captions are burned into every Meta cut because feeds
start muted: Install Shoot Ad Guide). A hook has to read in silence, feel local, and stay inside the claim rules.

Ported from `kidvy-jev` (`kidvy_hook_spec.py` + `system_one.py`). The original scores with a local HF model
(torch + transformers, Qwen2.5-1.5B). That stack is **not installed here**, so the default path is a deterministic
heuristic scorer; the model path is optional.

## Run
```
python scripts/mopc_hook_spec.py "Is your home internet ready for the holidays?" "..."
python scripts/mopc_hook_spec.py --file hooks.txt            # one hook per line, markdown table
python scripts/mopc_hook_spec.py --file hooks.txt --json     # machine-readable
```
Exit 1 if any hook FAILs the claims lint (`mopc-social-strategy/scripts/mopc_claims_lint.py`, imported).

## What it scores (heuristic, total /10)
| Axis | Range | Up | Down |
|---|---|---|---|
| clarity_muted | 0-4 | short (12 words or fewer), plain words | jargon (Gbps, Mbps, ONT, latency, bandwidth, mesh), "listen/hear/sound on", long words |
| stop_scroll | 0-4 | question, "you/your", concrete moment (video call, loved ones, grandkids, supper, snow, TV night), 3-10 words | ad-speak ("introducing", "solutions", "premium", "seamless") |
| local_cue | 0-2 | 2 = named place (Pictou County, River John, Nova Scotia); 1 = local/neighbour/rural/our team | none |
| tone | label | warm | hype (exclamation, "blazing", "act now") or anxious (falls, emergency, alone, "what if") cost 2; generic flagged |
| claims | PASS/WARN/FAIL | | WARN costs 1; FAIL = CUT regardless of score |

Verdict: **SHIP** 7+, **REVISE** 5-6, **CUT** under 5 or any claims FAIL, **HOLD** = would ship but carries a performance claim (reliable, winter/storm, no freeze/lag, data cap, faster than) with no substantiation file yet. Each hook gets fix notes.
Out-of-area towns (New Glasgow, Stellarton, Westville, Trenton, town of Pictou) count as a claims WARN.

## Writing hooks that pass
- Lead with a moment, not the product: "Pictou County, does your video call freeze at supper?"
- Default brand frame (brand-facts): "Is your home internet ready for [moment]?"; add a place for the local point.
- Face first on video: the hook line is the speaker's own words plus a name tag with "Pictou County".
- Medical Alert / seniors: reassure, never scare. "Peace of mind for living independently" beats "What if Mom falls".
- Stream MSC: lead with the evening (couch, remote, search by voice), not specs; wording per `mopc-social-strategy`.
- No speeds, prices, install cost, guarantees, competitor names (Starlink allowed: lint WARN, needs a dated source), or unconfirmed names (FibreMax).

## Test set (2026-11-30, heuristic)
| Hook | Score | Verdict |
|---|---|---|
| Pictou County, does your video call freeze at supper? | 10 | SHIP |
| Snow day in Pictou County. Is everyone online? | 9 | SHIP |
| Is your home internet ready for the holidays? | 8 | SHIP (add a local cue) |
| Christmas calls with your loved ones, from our local team in River John | 7 | SHIP |
| Internet that never drops, guaranteed | 6 | CUT (guarantee FAIL) |
| What if Mom falls and nobody knows? | 4 | CUT (anxious) |
| Introducing premium high-speed internet solutions | 4 | CUT (generic) |
| Turn the sound on to hear what Bob says about us | 2 | CUT (needs audio) |
| Better than Eastlink, ask your neighbours | 8 | CUT (competitor FAIL) |
| Blazing fast 2.5 Gbps fibre for $115! Act now! | 1 | CUT (price, speed, hype) |

## Optional model path (System One judgments)
```
python scripts/mopc_hook_spec.py --file hooks.txt --spec spec.json
python <synced>/kidvy-jev/scripts/system_one.py spec.json --model Qwen/Qwen2.5-1.5B-Instruct
```
Needs `pip install torch transformers` and a downloaded model. Questions: clarity_muted (score), local_cue (noul),
stop_scroll (score), promise (noul: speed/price/never-fail), tone (choice). The model has not been calibrated
against MOPC panel data: treat its output as a second opinion, never as approval.

## Limits
- Keyword heuristics: they reward the listed patterns and can be gamed. A human still reads every hook.
- No audience data behind the weights (UNVERIFIED); recalibrate from `mopc-performance-loop` results
  (3-second view rate, thumb-stop) once there are 4+ weeks of Meta numbers.
- Screens text only. On-screen visuals (eye contact, logos, AI shots) are checked in `mopc-shoot-planner` and the edit.
